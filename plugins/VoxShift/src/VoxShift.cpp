// VoxShift: input -> pitch/formant -> drive -> aligned dry/wet -> output.
// Original implementation by FreqHeads. SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "VoiceEngine.h"
class VoxShift:public mpc::Plugin {
    enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass,MeterL,MeterR,Preset,ClipL,ClipR};vox::Engine engine_;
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
        i.version=200;i.numInputs=2;i.numOutputs=2;i.latencySamples=vox::N;i.tailSamples=vox::N;return i;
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
        addProgram("Neutral",{0,0,0,0,0,0,100,0});
        addProgram("Deep House",{-3,-12,-3,0,0,15,55,0});
        addProgram("High Double",{-3,12,2,0,0,5,35,0});
        addProgram("Dark Formant",{0,0,-3,0,0,10,100,0});
        addProgram("Hard Tune",{-3,0,0,0,1,35,100,0});
        addProgram("Robot C5",{-3,0,0,0,2,25,100,0});
        addProgram("Linked Tape",{-3,-5,-5,1,0,10,100,0});
        refreshLinkedControls();
    }
    void prepare(double sr,int)override{
        engine_.prepare(float(sr));meterRelease_=std::exp(-1.f/(.25f*float(sr)));
        meterInterval_=std::max(1,int(std::lround(sr/30)));reset();
    }
    void reset()override{engine_.reset(controls());meterL_=meterR_=0;meterClipL_=meterClipR_=false;meterClock_=0;publishMeters();}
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
        out.push_back(3);out.push_back(uint8_t(getInt(Preset)));
        const float offset=linkedEngineOffset();uint32_t bits;std::memcpy(&bits,&offset,4);
        for(int i=0;i<4;++i)out.push_back(uint8_t(bits>>(8*i)));
    }
    void loadExtraState(const uint8_t* data,size_t size)override{
        const bool legacyEmpty=size==0;
        const bool legacyV1=size==2&&data&&data[0]==1&&data[1]<7;
        const bool withOffset=size==6&&data&&(data[0]==2||data[0]==3)&&data[1]<7;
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
        auto c=controls();c.bypass=c.bypass||forceBypass;
        for(int i=0;i<ctx.numFrames;++i){
            const float l=ctx.inputs&&ctx.numInputs>0&&ctx.inputs[0]?ctx.inputs[0][i]:0;
            const float r=ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:l;
            float a,b;engine_.tick(l,r,a,b,c);
            if(ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=a;
            if(ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=b;
            meterL_=std::max(std::fabs(a),meterL_*meterRelease_);
            meterR_=std::max(std::fabs(b),meterR_*meterRelease_);
            meterClipL_=meterClipL_||std::fabs(a)>=1.f;
            meterClipR_=meterClipR_||std::fabs(b)>=1.f;
            if(++meterClock_>=meterInterval_){meterClock_=0;publishMeters();}
        }
    }
};
MPC_PLUGIN_ENTRY(VoxShift)
