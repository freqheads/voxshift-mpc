// VoxShift: input -> pitch/formant -> drive -> aligned dry/wet -> output.
// Original implementation by FreqHeads. SPDX-License-Identifier: MIT
#include "mpc_plugin.h"
#include "VoiceEngine.h"
class VoxShift:public mpc::Plugin {
    enum{Output,Pitch,Formant,Link,Mode,Drive,Mix,Bypass};vox::Engine engine_;
    vox::Controls controls()const{
        vox::Controls c;c.gain=std::pow(10.f,get(Output)/20);c.pitch=get(Pitch);c.formant=get(Formant);
        c.link=getBool(Link);c.mode=getInt(Mode);c.drive=get(Drive)*0.01f;c.mix=get(Mix)*0.01f;c.bypass=getBool(Bypass);return c;
    }
    static mpc::PluginInfo makeInfo(){
        mpc::PluginInfo i;i.name="VoxShift";i.vendor="FreqHeads";i.uniqueId=MPC_FOURCC('F','z','h','R');
        i.version=100;i.numInputs=2;i.numOutputs=2;i.latencySamples=vox::N;i.tailSamples=vox::N;return i;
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
        addProgram("Neutral",{0,0,0,0,0,0,100,0});
        addProgram("Deep House",{-3,-12,-3,0,0,15,55,0});
        addProgram("High Double",{-3,12,2,0,0,5,35,0});
        addProgram("Dark Formant",{0,0,-3,0,0,10,100,0});
        addProgram("Hard Tune",{-3,0,0,0,1,35,100,0});
        addProgram("Robot C5",{-3,0,0,0,2,25,100,0});
        addProgram("Linked Tape",{-3,-5,0,1,0,10,100,0});
    }
    void prepare(double sr,int)override{engine_.prepare(float(sr));reset();}
    void reset()override{engine_.reset(controls());}
    void process(mpc::ProcessContext& ctx)override{
        const auto c=controls();for(int i=0;i<ctx.numFrames;++i){
            const float l=ctx.inputs&&ctx.numInputs>0&&ctx.inputs[0]?ctx.inputs[0][i]:0;
            const float r=ctx.inputs&&ctx.numInputs>1&&ctx.inputs[1]?ctx.inputs[1][i]:l;
            float a,b;engine_.tick(l,r,a,b,c);
            if(ctx.numOutputs>0&&ctx.outputs[0])ctx.outputs[0][i]=a;
            if(ctx.numOutputs>1&&ctx.outputs[1])ctx.outputs[1][i]=b;
        }
    }
};
MPC_PLUGIN_ENTRY(VoxShift)
