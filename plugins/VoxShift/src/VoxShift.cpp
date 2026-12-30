// VoxShift: input -> pitch/formant -> drive -> aligned dry/wet -> output.
// Original implementation by FreqHeads. SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#include "VoxShiftLiveEngine.h"
#if VOXSHIFT_HOST_PROFILE
#include "VoxShiftHostProfile.h"
#endif
#include <chrono>
#include <limits>
#include <stdexcept>
#include <thread>
#include <type_traits>
#include <utility>

namespace voxshift_detail {
// Frozen research engines may implement only prepare/reset/tick. They retain
// their existing fixed policy rather than acquiring a false direct-path claim.
template<class Engine,class=void>struct HasImmediateOutput:std::false_type{};
template<class Engine>struct HasImmediateOutput<Engine,std::void_t<
    decltype(Engine::neutralTransposeTargets(std::declval<const vox::Controls&>())),
    decltype(std::declval<const Engine&>().neutralTransposeSettled(std::declval<const vox::Controls&>())),
    decltype(std::declval<Engine&>().immediateOutput(std::declval<float&>(),std::declval<float&>())),
    decltype(std::declval<const Engine&>().queuedAudioPeak())>>:std::true_type{};
template<class Engine>bool neutralTargets(const vox::Controls& controls){
    if constexpr(HasImmediateOutput<Engine>::value)return Engine::neutralTransposeTargets(controls);
    return false;
}
template<class Engine>bool neutralSettled(const Engine& engine,const vox::Controls& controls){
    if constexpr(HasImmediateOutput<Engine>::value)return engine.neutralTransposeSettled(controls);
    return false;
}
template<class Engine>void immediate(Engine& engine,float& left,float& right){
    if constexpr(HasImmediateOutput<Engine>::value)engine.immediateOutput(left,right);
}
template<class Engine>float queuedPeak(const Engine& engine){
    if constexpr(HasImmediateOutput<Engine>::value)return engine.queuedAudioPeak();
    return std::numeric_limits<float>::infinity();
}
}

class VoxShift:public mpc::Plugin {
public:
    enum class LatencyPolicy:int{FixedStudio=0,AdaptiveRolling=1,AdaptiveNeutral=AdaptiveRolling};
    // effVendorSpecific/index='VxLt': value0 version,1 policy,2 set(opt0/1),
    // 3 applied samples,4 capability,5 applied engine (v2:0Studio/1rolling).
    // API v1's selector1 meant neutral-only monitoring; v2 selects rolling DSP.
    // Vendor policy changes require suspended audio; the Live UI is sampled
    // at the next callback boundary without thread/setup work there.
    static constexpr int latencyPolicyMagic=MPC_FOURCC('V','x','L','t');
#if VOXSHIFT_HOST_PROFILE
    static constexpr int hostProfileMagic=MPC_FOURCC('V','x','H','p');
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    enum class PitchAnalysisLifecycleStatus:unsigned {
        notStarted,ready,suspended,callbackActive,lifecycleActive,notPrepared,
        missingResume,configurationChanged,unsupportedConfiguration,
        workerStartFailed,workerStopFailed,workerUnavailable,prepareInsideCallback,
        concurrentCallback
    };
    // Read-only research diagnostics: value0 API version,1 ready,2 status,
    // 3 lifetime violation publications (saturated to native signed int range).
    // This is neither a sound parameter nor part of either saved-state format.
    static constexpr int pitchAnalysisWorkerMagic=MPC_FOURCC('V','x','P','w');
#endif
private:
    enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass,MeterL,MeterR,Preset,ClipL,ClipR,Live};voxshift_detail::SelectedEngine engine_;
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
    // Both large engines are heap-owned with the plugin, never a small local
    // callback/setup object. Prepare both before audio; run only the selected
    // engine. A Live gesture never constructs or prepares this owner.
    std::unique_ptr<vox::RealtimeEngine> liveEngine_=std::make_unique<vox::RealtimeEngine>();
    bool liveEngineActive_=false; // Single audio owner; setup/reset serialized.
#endif
    // Serialized host setup, not a sound parameter or saved-state field.
    // Native MPC advertises stereo; explicit mono hosts prepare one DSP lane.
    unsigned processingChannels_=2;
    std::atomic<int> latencyPolicy_{int(LatencyPolicy::FixedStudio)};
    std::atomic<int> appliedLatency_{voxshift_detail::initialLatencySamples},publishedLatency_{voxshift_detail::initialLatencySamples};
    std::atomic<bool> suspended_{true},processing_{false},nativeOpened_{false},stopLatencyWorker_{false};
    std::atomic_flag publishingLatency_=ATOMIC_FLAG_INIT;
    std::thread latencyWorker_;
#if VOXSHIFT_HOST_PROFILE
    voxshift_detail::NativeHostProfile hostProfile_;
    AEffectProcessProc originalProfileProcess_=nullptr,originalProfileReplacing_=nullptr;
    bool profileEntriesAttached_=false;
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    enum class PitchAnalysisRole:unsigned{closed,idle,callback,lifecycle};
    static_assert(std::atomic<unsigned>::is_always_lock_free,"Hybrid callback admission must remain lock-free");
    std::atomic<unsigned> pitchAnalysisRole_{unsigned(PitchAnalysisRole::closed)};
    std::atomic<unsigned> pitchAnalysisStatus_{unsigned(PitchAnalysisLifecycleStatus::notStarted)};
    std::atomic<bool> pitchAnalysisActivated_{false};
    std::atomic<unsigned> pitchAnalysisViolations_{0};
    std::atomic<bool> pitchAnalysisViolationsOverflowed_{false};
    // Only prepared while admission is closed, then read by its one callback.
    double pitchAnalysisPreparedRate_=0.;
    int pitchAnalysisPreparedBlock_=0;
    bool pitchAnalysisPrepared_=false;
    void failPitchAnalysis(PitchAnalysisLifecycleStatus status)noexcept{
        // Never cleared by successful setup/stop. A later status publication
        // cannot erase an unsupported callback/lifecycle observation.
        if(pitchAnalysisViolations_.fetch_add(1,std::memory_order_relaxed)==std::numeric_limits<unsigned>::max())
            pitchAnalysisViolationsOverflowed_.store(true,std::memory_order_release);
        pitchAnalysisActivated_.store(false,std::memory_order_release);
        pitchAnalysisStatus_.store(unsigned(status),std::memory_order_release);
    }
    bool claimPitchAnalysisLifecycle()noexcept{
        unsigned expected=unsigned(PitchAnalysisRole::closed);
        if(pitchAnalysisRole_.compare_exchange_strong(expected,unsigned(PitchAnalysisRole::lifecycle),std::memory_order_acq_rel))return true;
        expected=unsigned(PitchAnalysisRole::idle);
        if(pitchAnalysisRole_.compare_exchange_strong(expected,unsigned(PitchAnalysisRole::lifecycle),std::memory_order_acq_rel))return true;
        failPitchAnalysis(expected==unsigned(PitchAnalysisRole::callback)?PitchAnalysisLifecycleStatus::callbackActive:
            PitchAnalysisLifecycleStatus::lifecycleActive);
        return false;
    }
#endif
    enum class Route{Direct,EnteringStudio,Studio};
    Route route_=Route::Studio;
    int fadePosition_=0,fadeSamples_=240,inputQuiet_=0,outputsQuiet_=0,neutralSettledAge_=0;
    std::uint64_t routeClock_=0,lastQuietScan_=0;

    bool adaptivePolicy()const noexcept{
        return supportsAdaptiveLatency()&&latencyPolicy_.load(std::memory_order_acquire)==int(LatencyPolicy::AdaptiveNeutral);
    }
    void resetRoute(const vox::Controls& controls){
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
        (void)controls;
        liveEngineActive_=adaptivePolicy();
        route_=Route::Studio;
        appliedLatency_.store(liveEngineActive_?0:vox::N,std::memory_order_release);
#else
        const bool direct=adaptivePolicy()&&voxshift_detail::neutralTargets<voxshift_detail::SelectedEngine>(controls);
        route_=direct?Route::Direct:Route::Studio;fadePosition_=0;
        inputQuiet_=outputsQuiet_=neutralSettledAge_=0;routeClock_=lastQuietScan_=0;
        // Custom older engines can retain a generated, rate-dependent fixed
        // latency. This wrapper must not overwrite their existing SDK value.
        const int delayed=supportsAdaptiveLatency()?vox::N:info().latencySamples;
        appliedLatency_.store(direct?0:delayed,std::memory_order_release);
#endif
    }
    void synchronizeLatencyClaimed(){
        const int latency=appliedLatency_.load(std::memory_order_acquire);
        if(publishedLatency_.load(std::memory_order_relaxed)==latency&&
           info().latencySamples==latency&&(!effect_||effect_->initialDelay==latency))return;
        // Publish first so a reentrant host query sees this completed value.
        publishedLatency_.store(latency,std::memory_order_release);
        setLatency(latency);
    }
    void synchronizeLatency(bool activeWorkerOnly=false){
        if(activeWorkerOnly&&suspended_.load(std::memory_order_acquire))return;
        if(publishingLatency_.test_and_set(std::memory_order_acquire))return;
        // Recheck after claiming publication: suspension may have begun after
        // the worker's first observation. Quiescent callers still synchronize.
        if(!activeWorkerOnly||!suspended_.load(std::memory_order_acquire))synchronizeLatencyClaimed();
        publishingLatency_.clear(std::memory_order_release);
    }
    bool stopNativeLatencyWorker(){
        stopLatencyWorker_.store(true,std::memory_order_release);
        if(!latencyWorker_.joinable())return true;
        // Synchronous destruction from inside our host callback is outside
        // the documented MPC UI-thread close contract; do not self-join.
        if(latencyWorker_.get_id()==std::this_thread::get_id())return false;
        latencyWorker_.join();return true;
    }
    bool startNativeLatencyWorker(){
        if(!supportsAdaptiveLatency()||latencyWorker_.joinable())return true;
        stopLatencyWorker_.store(false,std::memory_order_release);
        try{
            latencyWorker_=std::thread([this]{
                while(!stopLatencyWorker_.load(std::memory_order_acquire)){
                    std::this_thread::sleep_for(std::chrono::milliseconds(16));
                    if(stopLatencyWorker_.load(std::memory_order_acquire))break;
                    synchronizeLatency(true);
                }
            });
            return true;
        }catch(...){
            // Creation happens only at quiescent open/policy selection.
            // Preserve an honest delayed mode if notifications are unavailable.
            set(Live,0.f);
            latencyPolicy_.store(int(LatencyPolicy::FixedStudio),std::memory_order_release);
            resetRoute(controls());
            return false;
        }
    }
    void beginStudioIfRequested(const vox::Controls& controls){
        if(route_!=Route::Direct||(adaptivePolicy()&&voxshift_detail::neutralTargets<voxshift_detail::SelectedEngine>(controls)))return;
        // This scan runs once for this route change, before consuming any new
        // input in the callback. A queued hit must not be silently discarded.
        if(voxshift_detail::queuedPeak(engine_)<=1.e-8f){
            route_=Route::Studio;appliedLatency_.store(vox::N,std::memory_order_release);
        }else{
            route_=Route::EnteringStudio;fadePosition_=0;
        }
    }
    void tryReturnToDirect(const vox::Controls& controls){
        if(route_!=Route::Studio||neutralSettledAge_<vox::N+vox::H||
           inputQuiet_<2*vox::N||outputsQuiet_<vox::H||routeClock_-lastQuietScan_<std::uint64_t(vox::H))return;
        lastQuietScan_=routeClock_;
        if(!voxshift_detail::neutralTargets<voxshift_detail::SelectedEngine>(controls)||
           !voxshift_detail::neutralSettled(engine_,controls)||voxshift_detail::queuedPeak(engine_)>1.e-8f)return;
        route_=Route::Direct;appliedLatency_.store(0,std::memory_order_release);
    }
    std::atomic<bool> syncingPreset_{false};
    // Serialized control writers may enter from the host or UI. These atomics
    // keep control updates separate from the audio-owned Engine history.
    std::atomic<bool> couplingUpdate_{false}, bulkControls_{false}, acceptedLink_{false};
    std::atomic<float> acceptedPitch_{.5f}, acceptedFormant_{.5f}, linkedOffset_{0};
    std::atomic<uint32_t> acceptedGeneration_{0};
    struct LinkedImage {float pitch=.5f,formant=.5f,offset=0;bool linked=false;};
    mutable LinkedImage audioLinkedImage_; // audio reader only; prepare/reset are quiescent.
    LinkedImage linkedImage()const{
        const auto before=acceptedGeneration_.load(std::memory_order_acquire);
        if(!(before&1u)){
            LinkedImage image;
            image.pitch=acceptedPitch_.load(std::memory_order_relaxed);
            image.formant=acceptedFormant_.load(std::memory_order_relaxed);
            image.offset=linkedOffset_.load(std::memory_order_relaxed);
            image.linked=acceptedLink_.load(std::memory_order_relaxed);
            // Keep every payload load before the closing generation check.
            std::atomic_thread_fence(std::memory_order_acquire);
            if(before==acceptedGeneration_.load(std::memory_order_relaxed))audioLinkedImage_=image;
        }
        return audioLinkedImage_;
    }
    void commitLinkedControls(float offset){
        acceptedGeneration_.fetch_add(1,std::memory_order_acq_rel);
        acceptedPitch_.store(getNormalised(Pitch),std::memory_order_relaxed);
        acceptedFormant_.store(getNormalised(Formant),std::memory_order_relaxed);
        linkedOffset_.store(offset,std::memory_order_relaxed);
        acceptedLink_.store(getBool(Link),std::memory_order_relaxed);
        acceptedGeneration_.fetch_add(1,std::memory_order_release);
    }
    struct BulkControls {
        std::atomic<bool>& flag; bool previous;
        explicit BulkControls(std::atomic<bool>& value) : flag(value), previous(flag.exchange(true, std::memory_order_acq_rel)) {}
        ~BulkControls(){flag.store(previous,std::memory_order_release);}
    };
    void refreshLinkedControls(){
        BulkControls scope(bulkControls_);
        if(getBool(Link))setNormalised(Formant,getNormalised(Pitch));
        commitLinkedControls(0);
    }
    void publishCurrentControls(){
        // The SDK's display-update callback rebuilds the MPC page. Names,
        // ranges and choice captions are static here: publish changed values
        // without requesting a page rebuild from control/audio callbacks.
        for(int index=Output;index<=Bypass;++index)notifyHostParameterChanged(index);
        notifyHostParameterChanged(Preset);
        notifyHostParameterChanged(Live);
    }
    void coupleGesture(int index){
        // Nested native setters below must not interpret their own mirror as
        // another gesture. There is no wait, lock, allocation or retry loop.
        bool expected=false;
        if(!couplingUpdate_.compare_exchange_strong(expected,true,std::memory_order_acquire))return;
        const float requested=getNormalised(index);
        const float previous=index==Pitch?acceptedPitch_.load(std::memory_order_relaxed):acceptedFormant_.load(std::memory_order_relaxed);
        // Same-value host echoes are not new gestures and must not discard a
        // static legacy sound. An actual linked move adopts same-value Link.
        if(requested==previous){couplingUpdate_.store(false,std::memory_order_release);return;}
        setNormalised(Pitch,requested);setNormalised(Formant,requested);
        commitLinkedControls(0);
        couplingUpdate_.store(false,std::memory_order_release);
        notifyHostParameterChanged(Pitch);notifyHostParameterChanged(Formant);
    }
    float meterL_=0, meterR_=0, meterRelease_=0;
    bool meterClipL_=false, meterClipR_=false;
    int meterClock_=0, meterInterval_=1600;
    void publishMeters(){
        // Reserve 1 for an actual >=unity sample since the last publication.
        // The .999 nonclip cap keeps the native 1001-step clip gate distinct
        // even when log conversion rounds a just-below-unity peak upward.
        auto level=[](float x){return x<=.001f?0.f:vox::bound((20*std::log10(x)+60)/60,0,.999f);};
        set(MeterL,meterClipL_?1.f:level(meterL_));set(MeterR,meterClipR_?1.f:level(meterR_));
        // Dedicated boolean telemetry lets native MPC sliders reveal the clip
        // artwork without depending on derived visibility-model updates.
        // Publish the same per-window events before clearing their latches.
        set(ClipL,meterClipL_?1.f:0.f);set(ClipR,meterClipR_?1.f:0.f);
        meterClipL_=meterClipR_=false;
        notifyHostParameterChanged(MeterL);notifyHostParameterChanged(MeterR);
        notifyHostParameterChanged(ClipL);notifyHostParameterChanged(ClipR);
    }
    vox::Controls controls()const{
        const auto linked=linkedImage();
        vox::Controls c;c.gain=std::pow(10.f,get(Output)/20);
        c.pitch=param(Pitch).toPlain(linked.pitch);c.formant=param(Formant).toPlain(linked.formant);
        c.link=linked.linked;
        // Normal Link has equal visible semitone values and zero offset. A
        // migrated snapshot can retain its legacy offset in semitones until a
        // linked move or real toggle, preserving its static sound exactly.
        if(c.link)c.formant=linked.offset;
        c.mode=getInt(Mode);c.drive=get(Drive)*0.01f;c.mix=get(Mix)*0.01f;c.bypass=getBool(Bypass);return c;
    }
    static mpc::PluginInfo makeInfo(){
        mpc::PluginInfo i;i.name="VoxShift";i.vendor="FreqHeads";i.uniqueId=MPC_FOURCC('F','z','h','R');
        i.version=201;i.numInputs=2;i.numOutputs=2;i.latencySamples=voxshift_detail::initialLatencySamples;i.tailSamples=voxshift_detail::declaredTailSamples;return i;
    }
public:
    VoxShift():mpc::Plugin(makeInfo()){
        addParam(mpc::floatParam("output","Output",-24,12,0,"dB",1));
        addParam(mpc::floatParam("pitch","Pitch",-12,12,0,"st",2));
        addParam(mpc::floatParam("formant","Formant",-12,12,0,"st",2));
        addParam(mpc::boolParam("link","Link",false));
        addParam(mpc::choiceParam("mode","Mode",{"Transpose","Quantize","Robot"}));
        addParam(mpc::floatParam("drive","Drive",0,100,0,"%",1));
        addParam(mpc::floatParam("mix","Mix",0,100,100,"%",1));
        addParam(mpc::boolParam("bypass","Bypass",false));
        auto left=mpc::floatParam("meter_left","Output Meter L",0,1,0,"",3);
        left.automatable=false;addParam(left);
        auto right=left;right.id="meter_right";right.name="Output Meter R";addParam(right);
        auto preset=mpc::choiceParam("preset","Preset",{"Neutral","Deep House","High Double","Dark Formant","Hard Tune","Robot C5","Linked Tape"});
        preset.automatable=false;addParam(preset);
        // Append telemetry so all eleven released native parameter indices
        // and stable IDs keep their meanings in existing MPC projects.
        auto clipLeft=mpc::boolParam("clip_left","Output Clip L",false);
        clipLeft.automatable=false;addParam(clipLeft);
        auto clipRight=clipLeft;clipRight.id="clip_right";clipRight.name="Output Clip R";addParam(clipRight);
        // Append the switch without moving any released control or telemetry.
        auto live=mpc::boolParam("live","Live",false);live.automatable=false;addParam(live);
        addProgram("Neutral",{0,0,0,0,0,0,100,0});
        addProgram("Deep House",{-3,-12,-3,0,0,15,55,0});
        addProgram("High Double",{-3,12,2,0,0,5,35,0});
        addProgram("Dark Formant",{0,0,-3,0,0,10,100,0});
        addProgram("Hard Tune",{-3,0,0,0,1,35,100,0});
        addProgram("Robot C5",{-3,0,0,0,2,25,100,0});
        addProgram("Linked Tape",{-3,-5,-5,1,0,10,100,0});
        refreshLinkedControls();
    }
    ~VoxShift()override{
#if VOXSHIFT_HOST_PROFILE
        hostProfile_.stop();
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        // Host destruction must be serialized after every callback has returned.
        stopPitchAnalysisWorker();
#endif
        stopNativeLatencyWorker();
    }
#if VOXSHIFT_HOST_PROFILE
    auto hostProfileStatus()const noexcept{return hostProfile_.snapshot();}
    // Install only capabilities the SDK already supplied. In particular its
    // ordinarily null legacy process pointer must remain null.
    void attachHostProfileEntries(AEffect* effect)noexcept{
        if(!effect||profileEntriesAttached_)return;
        originalProfileProcess_=effect->process;originalProfileReplacing_=effect->processReplacing;
        if(originalProfileProcess_)effect->process=&VoxShift::hostProfileProcess;
        if(originalProfileReplacing_)effect->processReplacing=&VoxShift::hostProfileReplacing;
        profileEntriesAttached_=true;
    }
    static void hostProfileEntry(AEffect* effect,float** inputs,float** outputs,VstInt32 frames,bool legacy){
        auto* plugin=static_cast<VoxShift*>(mpc::detail::self(effect));if(!plugin)return;
        const auto delegate=legacy?plugin->originalProfileProcess_:plugin->originalProfileReplacing_;
        if(!delegate)return;
        voxshift_detail::NativeHostProfile::CallbackScope scope(plugin->hostProfile_,legacy,int(frames),inputs,unsigned(plugin->info().numInputs),
            [plugin]{return plugin->sampleRate();},[plugin]{
                voxshift_detail::NativeHostProfile::Values values{};
                for(int i=0;i<8;++i)values[std::size_t(i)]=double(plugin->getNormalised(i));
                return values;
            });
        // Includes SDK lazy prepare, pending reset, transport and output work.
        delegate(effect,inputs,outputs,frames);
    }
    static void hostProfileProcess(AEffect* effect,float** inputs,float** outputs,VstInt32 frames){hostProfileEntry(effect,inputs,outputs,frames,true);}
    static void hostProfileReplacing(AEffect* effect,float** inputs,float** outputs,VstInt32 frames){hostProfileEntry(effect,inputs,outputs,frames,false);}
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    PitchAnalysisLifecycleStatus pitchAnalysisLifecycleStatus()const noexcept{
        return PitchAnalysisLifecycleStatus(pitchAnalysisStatus_.load(std::memory_order_acquire));
    }
    unsigned pitchAnalysisLifecycleViolationCount()const noexcept{
        const unsigned count=pitchAnalysisViolations_.load(std::memory_order_relaxed);
        return pitchAnalysisViolationsOverflowed_.load(std::memory_order_acquire)?std::numeric_limits<unsigned>::max():count;
    }
    bool pitchAnalysisWorkerReady()const noexcept{
        // Live queries use only published adapter state, never a concurrently
        // constructed/destroyed worker owner. The callback checks the engine too.
        return pitchAnalysisActivated_.load(std::memory_order_acquire)&&
            pitchAnalysisLifecycleStatus()==PitchAnalysisLifecycleStatus::ready;
    }
    // CONTROL role only, with host callbacks suspended throughout the call.
    // Closing admission protects the queue roles; it does not authorize host
    // destruction or concurrent lifecycle writers while a callback is live.
    bool stopPitchAnalysisWorker()noexcept{
        if(!claimPitchAnalysisLifecycle())return false;
        pitchAnalysisActivated_.store(false,std::memory_order_release);
        try{engine_.stopPitchAnalysisWorker();}
        catch(...){
            pitchAnalysisStatus_.store(unsigned(PitchAnalysisLifecycleStatus::workerStopFailed),std::memory_order_release);
            pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::closed),std::memory_order_release);
            return false;
        }
        pitchAnalysisStatus_.store(unsigned(PitchAnalysisLifecycleStatus::suspended),std::memory_order_release);
        pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::closed),std::memory_order_release);
        return true;
    }
    bool startPitchAnalysisWorker()noexcept{
        if(!claimPitchAnalysisLifecycle())return false;
        if(!pitchAnalysisPrepared_){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::notPrepared);
            pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::closed),std::memory_order_release);
            return false;
        }
        bool started=false;
        try{started=engine_.startPitchAnalysisWorker()&&engine_.pitchAnalysisWorkerReady();}
        catch(...){started=false;}
        if(!started){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::workerStartFailed);
            // A failed start can still own prepared transport. Cleanup remains
            // in this suspended role, never a future callback's fallback.
            try{engine_.stopPitchAnalysisWorker();}catch(...){}
            pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::closed),std::memory_order_release);
            return false;
        }
        pitchAnalysisStatus_.store(unsigned(PitchAnalysisLifecycleStatus::ready),std::memory_order_release);
        pitchAnalysisActivated_.store(true,std::memory_order_release);
        pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::idle),std::memory_order_release);
        return true;
    }
private:
    bool beginPitchAnalysisCallbackImpl(double rate,int frames,bool nativeRate)noexcept{
        unsigned expected=unsigned(PitchAnalysisRole::idle);
        if(!pitchAnalysisRole_.compare_exchange_strong(expected,unsigned(PitchAnalysisRole::callback),std::memory_order_acq_rel)){
            if(expected==unsigned(PitchAnalysisRole::callback))failPitchAnalysis(PitchAnalysisLifecycleStatus::concurrentCallback);
            else if(expected==unsigned(PitchAnalysisRole::lifecycle))failPitchAnalysis(PitchAnalysisLifecycleStatus::lifecycleActive);
            else if(pitchAnalysisLifecycleStatus()==PitchAnalysisLifecycleStatus::notStarted||
                    pitchAnalysisLifecycleStatus()==PitchAnalysisLifecycleStatus::suspended)
                failPitchAnalysis(PitchAnalysisLifecycleStatus::missingResume);
            else failPitchAnalysis(pitchAnalysisLifecycleStatus());
            return false;
        }
        // SDK source-rate storage is plain. Native callers must acquire this
        // role before reading it, including an entry which will be rejected.
        if(nativeRate)rate=sampleRate();
        if(!pitchAnalysisWorkerReady()){
            const auto status=pitchAnalysisLifecycleStatus();
            failPitchAnalysis(status==PitchAnalysisLifecycleStatus::ready?PitchAnalysisLifecycleStatus::workerUnavailable:status);
        }else if(rate!=pitchAnalysisPreparedRate_||frames<0||frames>pitchAnalysisPreparedBlock_){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::configurationChanged);
        }else if(!engine_.pitchAnalysisWorkerReady()){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::workerUnavailable);
        }else return true;
        pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::idle),std::memory_order_release);
        return false;
    }
public:
    bool beginPitchAnalysisCallback(double rate,int frames)noexcept{
        return beginPitchAnalysisCallbackImpl(rate,frames,false);
    }
    void endPitchAnalysisCallback()noexcept{
        // Include the final owned partial analysis packet in this actual host
        // callback; no old partial chunk leaks across its delivery boundary.
        engine_.endPitchAnalysisBlock();
        pitchAnalysisRole_.store(unsigned(PitchAnalysisRole::idle),std::memory_order_release);
    }
    // Explicit failure containment only: current-time sanitized dry audio,
    // independent of unprepared DSP, worker availability and mutable controls.
    // Every use is an unqualified lifecycle failure, not a sonic/CPU pass.
    void renderUnavailablePitchAnalysis(mpc::ProcessContext& ctx)const noexcept{
        for(int i=0;i<ctx.numFrames;++i){
            const float inputL=ctx.inputs&&ctx.numInputs>0&&ctx.inputs[0]?ctx.inputs[0][i]:0.f;
            // The prepared layout remains authoritative even if a caller
            // supplies an unused second pointer during failure containment.
            const float inputR=processingChannels_==1?inputL:
                (ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:inputL);
            const float left=std::isfinite(inputL)?std::clamp(inputL,-8.f,8.f):0.f;
            const float right=std::isfinite(inputR)?std::clamp(inputR,-8.f,8.f):0.f;
            if(ctx.outputs&&ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=left;
            if(ctx.outputs&&ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=right;
        }
    }
    static void nativeProcessReplacing(AEffect* effect,float** inputs,float** outputs,VstInt32 frames){
        auto* plugin=static_cast<VoxShift*>(mpc::detail::self(effect));
        if(!plugin||frames<=0)return;
        // This scope precedes SDK lazy prepare and its pending state reset.
        if(!plugin->beginPitchAnalysisCallbackImpl(0.,int(frames),true)){
            mpc::ProcessContext ctx;ctx.inputs=inputs;ctx.outputs=outputs;
            ctx.numInputs=plugin->info().numInputs;ctx.numOutputs=plugin->info().numOutputs;ctx.numFrames=int(frames);
            plugin->renderUnavailablePitchAnalysis(ctx);return;
        }
        struct Scope{VoxShift& plugin;~Scope(){plugin.endPitchAnalysisCallback();}}scope{*plugin};
        mpc::detail::processReplacing(effect,inputs,outputs,frames);
    }
#endif
    static constexpr bool supportsAdaptiveLatency()noexcept{
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
        return true;
#else
        return voxshift_detail::HasImmediateOutput<voxshift_detail::SelectedEngine>::value;
#endif
    }
    LatencyPolicy latencyPolicy()const noexcept{
        return LatencyPolicy(latencyPolicy_.load(std::memory_order_acquire));
    }
    int appliedLatencySamples()const noexcept{return appliedLatency_.load(std::memory_order_acquire);}
    // Quiescent vendor setup. The UI switch is sampled by the audio callback;
    // every format defaults to the original FixedStudio path.
    bool selectLatencyPolicy(LatencyPolicy policy){
        if(!supportsAdaptiveLatency())return false;
        if((policy!=LatencyPolicy::FixedStudio&&policy!=LatencyPolicy::AdaptiveNeutral)||
           (policy==LatencyPolicy::AdaptiveNeutral&&!supportsAdaptiveLatency())||
           !suspended_.load(std::memory_order_acquire)||processing_.load(std::memory_order_acquire))return false;
        if(publishingLatency_.test_and_set(std::memory_order_acquire))return false;
        if(!stopNativeLatencyWorker()){
            publishingLatency_.clear(std::memory_order_release);return false;
        }
        set(Live,policy==LatencyPolicy::AdaptiveNeutral?1.f:0.f);
        latencyPolicy_.store(int(policy),std::memory_order_release);
        reset();
        bool result=true;
        if(nativeOpened_.load(std::memory_order_acquire))result=startNativeLatencyWorker();
        synchronizeLatencyClaimed();
        publishingLatency_.clear(std::memory_order_release);
        return result;
    }
    static VstIntPtr nativeDispatcher(AEffect* effect,VstInt32 opcode,VstInt32 index,VstIntPtr value,void* ptr,float opt){
        auto* plugin=static_cast<VoxShift*>(mpc::detail::self(effect));
        if(!plugin)return 0;
#if VOXSHIFT_HOST_PROFILE
        if(opcode==effVendorSpecific&&index==hostProfileMagic){
            const auto s=plugin->hostProfileStatus();
            const auto count=[](std::uint64_t v){return VstIntPtr(std::min(v,std::uint64_t(std::numeric_limits<int>::max())));};
            switch(value){case 0:return 1;case 1:return s.active?1:0;case 2:return count(s.total);case 3:return count(s.unmeasured);
                case 4:return count(s.recorded);case 5:return count(s.dropped);case 6:return count(s.invalid);case 7:return count(s.reportErrors);
                case 8:return count(s.incomplete);case 9:return count(s.tidChanges);case 10:return count(s.migrations);case 11:return count(s.sessions);
                case 12:return count(s.legacy);case 13:return count(s.replacing);case 14:return count(s.cpuClockFailures);
                case 15:return count(s.wallClockFailures);case 16:return count(s.startFailures);case 17:return count(s.lifecycleCollisions);
                case 18:return count(s.startTimeouts);default:return 0;}
        }
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(opcode==effVendorSpecific&&index==pitchAnalysisWorkerMagic){
            switch(value){case 0:return 1;case 1:return plugin->pitchAnalysisWorkerReady()?1:0;
                case 2:return int(plugin->pitchAnalysisLifecycleStatus());
                case 3:return VstIntPtr(std::min(plugin->pitchAnalysisLifecycleViolationCount(),unsigned(std::numeric_limits<int>::max())));
                default:return 0;}
        }
        if(opcode==effSetSampleRate||opcode==effSetBlockSize){
            // These SDK fields are plain values. A running/lazy change is an
            // unsupported host lifecycle, rejected before any base mutation.
            if(!plugin->suspended_.load(std::memory_order_acquire)){
                plugin->failPitchAnalysis(PitchAnalysisLifecycleStatus::configurationChanged);return 0;
            }
            if(!plugin->stopPitchAnalysisWorker())return 0;
            plugin->pitchAnalysisPrepared_=false;
            return mpc::detail::dispatcher(effect,opcode,index,value,ptr,opt);
        }
#endif
        if(supportsAdaptiveLatency()&&opcode==effVendorSpecific&&index==latencyPolicyMagic){
            switch(value){
                case 0:return VOXSHIFT_RUNTIME_LIVE_ENGINE?2:1;
                case 1:return int(plugin->latencyPolicy());
                case 2:
                    if(opt!=0.f&&opt!=1.f)return 0;
                    return plugin->selectLatencyPolicy(LatencyPolicy(int(opt)))?1:0;
                case 3:return plugin->appliedLatencySamples();
                case 4:return supportsAdaptiveLatency()?1:0;
                case 5:
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
                    return plugin->appliedLatencySamples()==0?1:0;
#else
                    return 0;
#endif
                default:return 0;
            }
        }
        if(opcode==effOpen){
#if VOXSHIFT_HOST_PROFILE
            plugin->hostProfile_.start();
#endif
            if(!plugin->nativeOpened_.exchange(true,std::memory_order_acq_rel)){
                plugin->startNativeLatencyWorker();plugin->synchronizeLatency();
            }
        }else if(opcode==effClose){
#if VOXSHIFT_HOST_PROFILE
            if(!plugin->hostProfile_.stop())return 0;
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
            if(!plugin->stopPitchAnalysisWorker())return 0;
#endif
            if(!plugin->stopNativeLatencyWorker())return 0;
            plugin->nativeOpened_.store(false,std::memory_order_release);
            return mpc::detail::dispatcher(effect,opcode,index,value,ptr,opt);
        }else if(opcode==effMainsChanged){
#if VOXSHIFT_HOST_PROFILE
            if(value==0){if(!plugin->hostProfile_.stop())return 0;}
            else plugin->hostProfile_.start();
#endif
            // The documented lifecycle is quiescent/UI-side. No setters or
            // audio callbacks call the synchronous SDK latency notification.
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
            if(!plugin->stopPitchAnalysisWorker())return 0;
#endif
            plugin->suspended_.store(true,std::memory_order_release);
            const auto result=mpc::detail::dispatcher(effect,opcode,index,value,ptr,opt);
            if(value!=0){
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
                plugin->startPitchAnalysisWorker();
#endif
                plugin->synchronizeLatency();
                plugin->suspended_.store(false,std::memory_order_release);
            }
            return result;
        }
        return mpc::detail::dispatcher(effect,opcode,index,value,ptr,opt);
    }
    unsigned processingChannels()const noexcept{return processingChannels_;}
    // Call only with processing suspended. sr is Hz; maxFrames is the host's
    // maximum callback size; channels is exactly1 or2. Invalid channel counts
    // throw before changing state. A successful call prepares/resets the DSP,
    // route and meters; callbacks never select layouts from transient pointers.
    void prepareForChannels(double sr,int maxFrames,unsigned channels){
        if(channels!=1&&channels!=2)throw std::invalid_argument("VoxShift requires one or two processing channels");
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        // SDK hosts can reach this method lazily inside internalProcess().
        // Never allocate/resize the local engine or touch thread lifecycle there.
        if(pitchAnalysisRole_.load(std::memory_order_acquire)!=unsigned(PitchAnalysisRole::closed)){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::prepareInsideCallback);return;
        }
        pitchAnalysisPrepared_=false;
        if(!std::isfinite(sr)||sr<8000.||sr>192000.||maxFrames<=0){
            failPitchAnalysis(PitchAnalysisLifecycleStatus::unsupportedConfiguration);return;
        }
#endif
        voxshift_detail::prepareSelectedEngine(engine_,float(sr),channels);
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
        liveEngine_->prepare(float(sr),voxshift_detail::rollingSettings(),channels);
#endif
        processingChannels_=channels;
#if !VOXSHIFT_STUDIO_RENDERER
        setLatency(engine_.latencySamples());
#endif
        meterRelease_=std::exp(-1.f/(.25f*float(sr)));
        meterInterval_=std::max(1,int(std::lround(sr/30)));
        fadeSamples_=std::max(1,int(std::lround(sr*.005)));reset();
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        pitchAnalysisPreparedRate_=sr;pitchAnalysisPreparedBlock_=maxFrames;pitchAnalysisPrepared_=true;
#endif
    }
    void prepare(double sr,int maxFrames)override{
        // New SDK instances retain stereo. An SDK lazy rate reprepare after
        // explicit mono preparation must retain that configured layout.
        prepareForChannels(sr,maxFrames,processingChannels_);
    }
    void reset()override{
        latencyPolicy_.store(int(supportsAdaptiveLatency()&&getBool(Live)?LatencyPolicy::AdaptiveNeutral:LatencyPolicy::FixedStudio),std::memory_order_release);
        const auto state=controls();engine_.reset(state);resetRoute(state);
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
        liveEngine_->reset(state);
#endif
        meterL_=meterR_=0;meterClipL_=meterClipR_=false;meterClock_=0;publishMeters();
    }
    void parameterChanged(int index,float value)override{
        if(couplingUpdate_.load(std::memory_order_acquire)||bulkControls_.load(std::memory_order_acquire)||isRestoringState())return;
        if(index==Pitch||index==Formant){
            if(getBool(Link))coupleGesture(index);
            else refreshLinkedControls();
        }else if(index==Link){
            // Enable snaps Formant to Pitch; disable leaves positions intact.
            // Same-value host echoes preserve a migrated static legacy offset.
            if(getBool(Link)!=acceptedLink_.load(std::memory_order_relaxed)){
                refreshLinkedControls();notifyHostParameterChanged(Formant);
            }
        }
        if(index==Preset&&!syncingPreset_.load(std::memory_order_relaxed)&&!isRestoringState()){
            setProgram(int(std::lround(value)));
        }
    }
    void programChanged(int index)override{
        const bool bulk=bulkControls_.load(std::memory_order_acquire);
        if(!bulk)refreshLinkedControls();
        syncingPreset_.store(true,std::memory_order_relaxed);
        set(Preset,float(index));
        syncingPreset_.store(false,std::memory_order_relaxed);
        // A state restore will publish its edited controls after the bulk load,
        // rather than briefly exposing this program's factory defaults.
        if(!bulk)publishCurrentControls();
    }
    // Bulk adapters restore controls together, not as interactive gestures.
    // All linked snapshots display equal normalized Pitch/Formant. A separate
    // legacy offset in semitones preserves old static sound until a new move.
    void setVisibleControlState(const std::array<float,8>& values,float engineOffset){
        BulkControls scope(bulkControls_);
        for(int i=0;i<8;++i)setNormalised(i,values[size_t(i)]);
        if(getBool(Link))setNormalised(Formant,getNormalised(Pitch));
        commitLinkedControls(getBool(Link)?vox::bound(engineOffset,-24,24):0);
    }
    float linkedEngineOffset()const{return getBool(Link)?linkedOffset_.load(std::memory_order_relaxed):0;}
    float linkedFormantTarget()const{return getBool(Link)?get(Pitch)+linkedEngineOffset():get(Formant);}
    void saveExtraState(std::vector<uint8_t>& out)override{
        out.push_back(4);out.push_back(uint8_t(getInt(Preset)));
        const float offset=linkedEngineOffset();uint32_t bits;std::memcpy(&bits,&offset,4);
        for(int i=0;i<4;++i)out.push_back(uint8_t(bits>>(8*i)));
        out.push_back(getBool(Live)?1:0);
    }
    void loadExtraState(const uint8_t* data,size_t size)override{
        const bool legacyEmpty=size==0;
        const bool legacyV1=size==2&&data&&data[0]==1&&data[1]<7;
        const bool current=size==7&&data&&data[0]==4&&data[1]<7&&data[6]<=1;
        const bool withOffset=current||(size==6&&data&&(data[0]==2||data[0]==3)&&data[1]<7);
        if(!legacyEmpty&&!legacyV1&&!withOffset){refreshLinkedControls();return;}
        std::array<float,8> edited{};for(int i=0;i<8;++i)edited[size_t(i)]=getNormalised(i);
        const float oldFormant=get(Formant);
        float offset=0;
        if(withOffset){
            uint32_t bits=0;for(int i=0;i<4;++i)bits|=uint32_t(data[2+i])<<(8*i);
            std::memcpy(&offset,&bits,4);
            if(!std::isfinite(offset)||offset< -24||offset>24){refreshLinkedControls();return;}
        }else if(getBool(Link)){
            // Old linked Formant stored an additional offset. Keep that exact
            // Float for engine behavior, including targets beyond +/-12.
            // The guarded bulk setter makes the visible linked knobs equal.
            offset=oldFormant;
        }
        BulkControls scope(bulkControls_);
        set(Live,current?float(data[6]):0.f);
        setProgram(withOffset||legacyV1?data[1]:getInt(Preset));
        setVisibleControlState(edited,offset);
        publishCurrentControls();
    }
    bool formatValue(int index,float value,std::string& out)override{
        char text[64];
        if(index==Drive||index==Mix)std::snprintf(text,sizeof(text),"%.0f",double(value));
        else return false;
        out=text;return true;
    }
    void process(mpc::ProcessContext& ctx)override{processWithBypass(ctx,false);}
    // Host bypass is temporary rendering policy, never a persistent control edit.
    void processWithBypass(mpc::ProcessContext& ctx,bool forceBypass){
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(pitchAnalysisRole_.load(std::memory_order_acquire)!=unsigned(PitchAnalysisRole::callback)||
           !pitchAnalysisWorkerReady()){
            if(pitchAnalysisLifecycleStatus()==PitchAnalysisLifecycleStatus::notStarted||
               pitchAnalysisLifecycleStatus()==PitchAnalysisLifecycleStatus::suspended)
                failPitchAnalysis(PitchAnalysisLifecycleStatus::missingResume);
            renderUnavailablePitchAnalysis(ctx);return;
        }
#endif
        struct AudioScope{
            std::atomic<bool>& active;
            explicit AudioScope(std::atomic<bool>& value):active(value){active.store(true,std::memory_order_release);}
            ~AudioScope(){active.store(false,std::memory_order_release);}
        } scope(processing_);
        auto c=controls();c.bypass=c.bypass||forceBypass;
        // Apply requested engine selection on the single audio owner. Engines
        // are already prepared; a handoff clears only the incoming history.
        latencyPolicy_.store(int(supportsAdaptiveLatency()&&getBool(Live)?LatencyPolicy::AdaptiveNeutral:LatencyPolicy::FixedStudio),std::memory_order_release);
        const bool adaptive=adaptivePolicy();
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
        if(adaptive!=liveEngineActive_){
            if(adaptive)liveEngine_->reset(c);
            else engine_.reset(c);
            liveEngineActive_=adaptive;
            appliedLatency_.store(adaptive?0:vox::N,std::memory_order_release);
        }
#else
        if(supportsAdaptiveLatency())beginStudioIfRequested(c);
#endif
        for(int i=0;i<ctx.numFrames;++i){
            const float l=ctx.inputs&&ctx.numInputs>0&&ctx.inputs[0]?ctx.inputs[0][i]:0;
            const float r=processingChannels_==1?l:
                (ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:l);
            float a,b;
#if VOXSHIFT_RUNTIME_LIVE_ENGINE
            if(liveEngineActive_)liveEngine_->tick(l,r,a,b,c);
            else engine_.tick(l,r,a,b,c);
            if(processingChannels_==1)b=a;
#else
            engine_.tick(l,r,a,b,c);
            if(processingChannels_==1)b=a;
            float directL=0,directR=0;
            if(supportsAdaptiveLatency())voxshift_detail::immediate(engine_,directL,directR);
            if(processingChannels_==1)directR=directL;
            if(supportsAdaptiveLatency()&&(adaptive||route_!=Route::Studio)){
                const float inputPeak=std::isfinite(l)&&std::isfinite(r)?std::max(std::fabs(l),std::fabs(r))
                    :std::numeric_limits<float>::infinity();
                const float outputPeak=std::max(std::max(std::fabs(a),std::fabs(b)),
                    std::max(std::fabs(directL),std::fabs(directR)));
                inputQuiet_=inputPeak<=1.e-8f?std::min(inputQuiet_+1,2*vox::N):0;
                outputsQuiet_=std::isfinite(outputPeak)&&outputPeak<=1.e-5f?std::min(outputsQuiet_+1,vox::H):0;
                neutralSettledAge_=voxshift_detail::neutralSettled(engine_,c)?std::min(neutralSettledAge_+1,vox::N+vox::H):0;
                ++routeClock_;
                if(route_==Route::Direct){a=directL;b=directR;}
                else if(route_==Route::EnteringStudio){
                    const float position=fadeSamples_==1?1.f:float(fadePosition_)/float(fadeSamples_-1);
                    const float amount=.5f-.5f*std::cos(vox::pi*position);
                    if(++fadePosition_>=fadeSamples_){
                        route_=Route::Studio;appliedLatency_.store(vox::N,std::memory_order_release);
                    }else{
                        a=directL+(a-directL)*amount;b=directR+(b-directR)*amount;
                    }
                }
            }
#endif
            if(ctx.outputs&&ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=a;
            if(ctx.outputs&&ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=b;
            meterL_=std::max(std::fabs(a),meterL_*meterRelease_);
            meterR_=std::max(std::fabs(b),meterR_*meterRelease_);
            meterClipL_=meterClipL_||std::fabs(a)>=1.f;
            meterClipR_=meterClipR_||std::fabs(b)>=1.f;
            if(++meterClock_>=meterInterval_){meterClock_=0;publishMeters();}
            // The handoff grid follows processed samples, not host callback
            // sizes. A hit after this quiet hop gets the same route at1/511.
#if !VOXSHIFT_RUNTIME_LIVE_ENGINE
            if(adaptive&&routeClock_%std::uint64_t(vox::H)==0)tryReturnToDirect(c);
#endif
        }
    }
};
namespace mpc::detail {
// Exact-match overload selected by the SDK entry macro. The SDK still owns the
// complete AEffect layout, allocation, ABI aliases and ordinary dispatch.
inline AEffect* createEffect(VoxShift* plugin,audioMasterCallback host){
    auto* effect=createEffect(static_cast<Plugin*>(plugin),host);
    if(effect)effect->dispatcher=&VoxShift::nativeDispatcher;
#if VOXSHIFT_HOST_PROFILE
    plugin->attachHostProfileEntries(effect);
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    if(effect)effect->processReplacing=&VoxShift::nativeProcessReplacing;
#endif
    return effect;
}
}
MPC_PLUGIN_ENTRY(VoxShift)
