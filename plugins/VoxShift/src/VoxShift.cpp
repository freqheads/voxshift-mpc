// VoxShift: input -> pitch/formant -> drive -> aligned dry/wet -> output.
// Original implementation by FreqHeads. SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "VoiceEngine.h"
class VoxShift:public mpc::Plugin {
    enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass,MeterL,MeterR,Preset};vox::Engine engine_;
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
        commitLinkedControls(getBool(Link)?get(Formant)-get(Pitch):0);
    }
    void coupleGesture(int index){
        // Nested native setters below must not interpret their own mirror as
        // another gesture. There is no wait, lock, allocation or retry loop.
        bool expected=false;
        if(!couplingUpdate_.compare_exchange_strong(expected,true,std::memory_order_acquire))return;
        const float pitch=acceptedPitch_.load(std::memory_order_relaxed);
        const float formant=acceptedFormant_.load(std::memory_order_relaxed);
        const float requested=getNormalised(index);
        const float change=requested-(index==Pitch?pitch:formant);
        const float delta=vox::bound(change,std::max(-pitch,-formant),std::min(1-pitch,1-formant));
        float nextPitch=pitch+delta,nextFormant=formant+delta;
        // Preserve the requested normalized Float when no joint stop is hit.
        if(delta==change){if(index==Pitch)nextPitch=requested;else nextFormant=requested;}
        setNormalised(Pitch,nextPitch);setNormalised(Formant,nextFormant);
        commitLinkedControls(linkedOffset_.load(std::memory_order_relaxed));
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
        meterClipL_=meterClipR_=false;
        notifyHostParameterChanged(MeterL);notifyHostParameterChanged(MeterR);
    }
    vox::Controls controls()const{
        const auto linked=linkedImage();
        vox::Controls c;c.gain=std::pow(10.f,get(Output)/20);
        c.pitch=param(Pitch).toPlain(linked.pitch);c.formant=param(Formant).toPlain(linked.formant);
        c.link=linked.linked;
        // The visible linked Formant already follows Pitch. Pass its fixed
        // relative offset to the unchanged engine to avoid adding Pitch twice.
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
            // Enabling or disabling Link leaves the visible positions alone.
            // Repeated host delivery of the same Link value must not discard
            // a migrated legacy offset. Only a real toggle starts a new link.
            if(getBool(Link)!=acceptedLink_.load(std::memory_order_relaxed))refreshLinkedControls();
        }
        if(index==Preset&&!syncingPreset_.load(std::memory_order_relaxed)&&!isRestoringState()){
            setProgram(int(std::lround(value)));
            for(int i=0;i<8;++i)notifyHostParameterChanged(i);
            requestDisplayUpdate();
        }
    }
    void programChanged(int index)override{
        if(!bulkControls_.load(std::memory_order_acquire))refreshLinkedControls();
        syncingPreset_.store(true,std::memory_order_relaxed);
        set(Preset,float(index));
        syncingPreset_.store(false,std::memory_order_relaxed);
        notifyHostParameterChanged(Preset);requestDisplayUpdate();
    }
    // Bulk adapters must provide visible normalized controls together; they
    // are not eight independent linked knob gestures. Engine offset is stored
    // separately so legacy projects outside the visible range retain their sound.
    void setVisibleControlState(const std::array<float,8>& values,float engineOffset){
        BulkControls scope(bulkControls_);
        for(int i=0;i<8;++i)setNormalised(i,values[size_t(i)]);
        commitLinkedControls(getBool(Link)?vox::bound(engineOffset,-24,24):0);
    }
    float linkedEngineOffset()const{return getBool(Link)?linkedOffset_.load(std::memory_order_relaxed):0;}
    float linkedFormantTarget()const{return getBool(Link)?get(Pitch)+linkedEngineOffset():get(Formant);}
    void saveExtraState(std::vector<uint8_t>& out)override{
        out.push_back(2);out.push_back(uint8_t(getInt(Preset)));
        const float offset=linkedEngineOffset();uint32_t bits;std::memcpy(&bits,&offset,4);
        for(int i=0;i<4;++i)out.push_back(uint8_t(bits>>(8*i)));
    }
    void loadExtraState(const uint8_t* data,size_t size)override{
        const bool legacyEmpty=size==0;
        const bool legacyV1=size==2&&data&&data[0]==1&&data[1]<7;
        const bool current=size==6&&data&&data[0]==2&&data[1]<7;
        if(!legacyEmpty&&!legacyV1&&!current){refreshLinkedControls();return;}
        std::array<float,8> edited{};for(int i=0;i<8;++i)edited[size_t(i)]=getNormalised(i);
        const float pitch=get(Pitch),oldFormant=get(Formant);
        float offset=0;
        if(current){
            uint32_t bits=0;for(int i=0;i<4;++i)bits|=uint32_t(data[2+i])<<(8*i);
            std::memcpy(&offset,&bits,4);
            if(!std::isfinite(offset)||offset< -24||offset>24){refreshLinkedControls();return;}
        }else if(getBool(Link)){
            // Old linked Formant stored an additional offset. Keep that exact
            // Float for engine behavior, including targets beyond +/-12, while
            // displaying the nearest supported visible knob position.
            offset=oldFormant;
            edited[Formant]=param(Formant).toNormalised(vox::bound(pitch+oldFormant,-12,12));
        }
        BulkControls scope(bulkControls_);
        setProgram(current||legacyV1?data[1]:getInt(Preset));
        setVisibleControlState(edited,offset);
        requestDisplayUpdate();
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
