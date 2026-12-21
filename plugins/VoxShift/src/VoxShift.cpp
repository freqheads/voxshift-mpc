// VoxShift: input -> pitch/formant -> drive -> aligned dry/wet -> output.
// Original implementation by FreqHeads. SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "VoiceEngine.h"
class VoxShift:public mpc::Plugin {
    enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass,MeterL,MeterR,Preset};vox::Engine engine_;
    std::atomic<bool> syncingPreset_{false};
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
        vox::Controls c;c.gain=std::pow(10.f,get(Output)/20);c.pitch=get(Pitch);c.formant=get(Formant);
        c.link=getBool(Link);c.mode=getInt(Mode);c.drive=get(Drive)*0.01f;c.mix=get(Mix)*0.01f;c.bypass=getBool(Bypass);return c;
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
        addProgram("Linked Tape",{-3,-5,0,1,0,10,100,0});
    }
    void prepare(double sr,int)override{
        engine_.prepare(float(sr));meterRelease_=std::exp(-1.f/(.25f*float(sr)));
        meterInterval_=std::max(1,int(std::lround(sr/30)));reset();
    }
    void reset()override{engine_.reset(controls());meterL_=meterR_=0;meterClipL_=meterClipR_=false;meterClock_=0;publishMeters();}
    void parameterChanged(int index,float value)override{
        if(index==Preset&&!syncingPreset_.load(std::memory_order_relaxed)&&!isRestoringState()){
            setProgram(int(std::lround(value)));
            for(int i=0;i<8;++i)notifyHostParameterChanged(i);
            requestDisplayUpdate();
        }
    }
    void programChanged(int index)override{
        syncingPreset_.store(true,std::memory_order_relaxed);
        set(Preset,float(index));
        syncingPreset_.store(false,std::memory_order_relaxed);
        notifyHostParameterChanged(Preset);requestDisplayUpdate();
    }
    void saveExtraState(std::vector<uint8_t>& out)override{
        out.push_back(1);out.push_back(uint8_t(getInt(Preset)));
    }
    void loadExtraState(const uint8_t* data,size_t size)override{
        if(size!=2||data[0]!=1||data[1]>=7)return;
        std::array<float,8> edited{};for(int i=0;i<8;++i)edited[size_t(i)]=getNormalised(i);
        setProgram(data[1]);
        for(int i=0;i<8;++i)setNormalised(i,edited[size_t(i)]);
        requestDisplayUpdate();
    }
    bool formatValue(int index,float value,std::string& out)override{
        char text[64];
        if(index==Drive||index==Mix)std::snprintf(text,sizeof(text),"%.0f",double(value));
        else return false;
        out=text;return true;
    }
    void process(mpc::ProcessContext& ctx)override{
        const auto c=controls();for(int i=0;i<ctx.numFrames;++i){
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
