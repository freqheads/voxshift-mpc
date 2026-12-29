// Mono/stereo native-wrapper contract. Synthetic input; no file/host fitting.
#include "mpc_plugin.h"
#undef MPC_PLUGIN_ENTRY
#define MPC_PLUGIN_ENTRY(PluginClass)
#include "VoxShift.cpp"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

#ifndef VOXSHIFT_MONO_FEATURE
#define VOXSHIFT_MONO_FEATURE 1
#endif
namespace {
constexpr int Frames=8192;
constexpr double Tau=6.283185307179586476925286766559;
void need(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
bool exact(float a,float b){return std::memcmp(&a,&b,sizeof(float))==0;}
void prepare(VoxShift& engine,int rate,unsigned channels){
#if VOXSHIFT_MONO_FEATURE
    engine.prepareForChannels(rate,511,channels);
    need(engine.processingChannels()==channels,"Actual configured native channel count differs");
#else
    need(channels==2,"Frozen native processor supports stereo baseline only");engine.prepare(rate,511);
#endif
}
void controls(VoxShift& engine,int kind){
    if(kind<7){engine.setProgram(kind);return;}
    engine.setProgram(kind==9?0:1);
    if(kind==7)engine.set(6,0.f);
    if(kind==8)engine.set(7,1.f);
    if(kind==9)engine.set(13,1.f);
}
float sample(int index,int rate,int channel){
    if(index<32||index>=4096)return 0.f;
    const double hz=channel==0?(index<2048?220.:330.):277.;
    const double phase=Tau*hz*double(index)/rate;
    return float(.13*std::sin(phase)+.035*std::sin(2.*phase)+.018*std::cos(3.*phase));
}
void process(VoxShift& source,int rate,int frames,const float* const* input,int inputs,float* const* output,int outputs){
    mpc::ProcessContext context;context.inputs=input;context.outputs=output;context.numInputs=inputs;
    context.numOutputs=outputs;context.numFrames=frames;context.sampleRate=rate;
    mpc::ScopedDenormalsOff noDenormals;source.process(context);
}
void ids(VoxShift& source){
    const std::array<const char*,14> expected{{"output","pitch","formant","link","mode","drive","mix","bypass",
        "meter_left","meter_right","preset","clip_left","clip_right","live"}};
    need(source.numParams()==14&&source.numPrograms()==7,"Native control/program count changed");
    for(int index=0;index<14;++index)need(source.param(index).id==expected[size_t(index)],"Native parameter order changed");
    need(source.info().numInputs==2&&source.info().numOutputs==2,"Native registration must retain stereo compatibility");
}
bool run(const std::string& directory,int rate,unsigned channels,int kind){
    auto a=std::make_unique<VoxShift>(),b=std::make_unique<VoxShift>();ids(*a);controls(*a,kind);controls(*b,kind);
    prepare(*a,rate,channels);prepare(*b,rate,channels);
    const auto state=a->internalSaveState();
    auto restored=std::make_unique<VoxShift>();prepare(*restored,rate,channels);
    need(restored->internalLoadState(state.data(),state.size()),"Native state restore rejected");
    for(int p=0;p<8;++p)need(restored->getNormalised(p)==a->getNormalised(p),"Native state lost a sound control");
#if VOXSHIFT_MONO_FEATURE
    need(restored->processingChannels()==channels,"State restore changed the host-owned mono layout");
#endif
    const std::string name="native-"+std::to_string(rate)+"-"+std::to_string(channels)+"-"+std::to_string(kind)+".f32";
    auto file=std::fopen((directory+"/"+name).c_str(),"wb");need(file,"Cannot create owned native output");
    std::array<std::array<float,511>,2> input{},out{},inplace{};
    double energy=0.,different=0.;unsigned blocks=0,invalids=0;bool allFinite=true;
    for(int cursor=0;cursor<Frames;){
        const int count=std::min(Frames-cursor,std::array<int,4>{{1,37,128,511}}[blocks%4]);
        for(int ch=0;ch<2;++ch)for(int n=0;n<count;++n)input[size_t(ch)][size_t(n)]=inplace[size_t(ch)][size_t(n)]=sample(cursor+n,rate,ch);
        const float* inputs[]{input[0].data(),channels==2?input[1].data():nullptr};
        const float* inPlaceInputs[]{inplace[0].data(),channels==2?inplace[1].data():nullptr};
        float* outputs[]{out[0].data(),channels==2?out[1].data():nullptr};
        float* inPlaceOutputs[]{inplace[0].data(),channels==2?inplace[1].data():nullptr};
#if VOXSHIFT_MONO_FEATURE
        if(cursor>1024&&invalids==0){
            for(unsigned bad:{0u,3u}){
                bool rejected=false;try{b->prepareForChannels(rate,511,bad);}catch(const std::invalid_argument&){rejected=true;}
                need(rejected&&b->processingChannels()==channels,"Invalid count was accepted or mutated layout");++invalids;
            }
        }
#endif
        process(*a,rate,count,inputs,int(channels),outputs,int(channels));
        process(*b,rate,count,inPlaceInputs,int(channels),inPlaceOutputs,int(channels));
        for(int n=0;n<count;++n){
            const float l=out[0][size_t(n)],r=channels==1?l:out[1][size_t(n)];
            for(unsigned ch=0;ch<channels;++ch)need(exact(out[ch][size_t(n)],inplace[ch][size_t(n)]),"In-place or invalid-count call changed native DSP history");
            allFinite=allFinite&&std::isfinite(l)&&std::isfinite(r);energy+=double(l)*l+double(r)*r;different+=std::abs(double(l)-r);
            const std::array<float,2> frame{{l,r}};need(std::fwrite(frame.data(),sizeof(float),2,file)==2,"Native output write failed");
        }
        cursor+=count;++blocks;
    }
    need(std::fclose(file)==0,"Native output close failed");
    need(allFinite&&energy>1.e-10,"Native output is nonfinite or unexpectedly silent");
    if(channels==2&&kind==1)need(different>1.e-5,"Stereo shifted input was collapsed to one identical output");
    const float meterLeft=a->get(8),meterRight=a->get(9);
    if(channels==1)need(exact(meterLeft,meterRight)&&meterLeft>0.f,"Mono meters did not mirror actual nonzero output");
#if VOXSHIFT_MONO_FEATURE
    need(invalids==2,"Both invalid channel counts were not exercised");
    a->prepare(rate,511);need(a->processingChannels()==channels,"SDK rate reprepare lost explicit mono layout");
#endif
    std::printf("{\"rate\":%d,\"channels\":%u,\"artifact_channels\":2,\"control\":%d,\"frames\":%d,\"blocks\":%u,\"file\":\"%s\",\"finite\":%s,\"energy\":%.17g,\"stereo_difference_sum\":%.17g,\"actual_gain\":%.17g,\"applied_latency\":%d,\"meter_lr\":[%.17g,%.17g],\"inplace_exact\":true,\"invalid_count_rejections\":%u,\"state_controls_equal\":true}",
        rate,channels,kind,Frames,blocks,name.c_str(),allFinite?"true":"false",energy,different,double(std::pow(10.f,a->get(0)/20)),a->appliedLatencySamples(),double(meterLeft),double(meterRight),invalids);
    return true;
}
#if VOXSHIFT_MONO_FEATURE
bool boundaries(int rate){
    auto mono=std::make_unique<VoxShift>(),reference=std::make_unique<VoxShift>();mono->setProgram(1);reference->setProgram(1);
    prepare(*mono,rate,1);prepare(*reference,rate,1);
    std::array<float,128> left{},right{},a{},ar{},b{};
    const float* arbitraryR[]{left.data(),right.data()};const float* monoInput[]{left.data()};
    float* dualOutput[]{a.data(),ar.data()};float* monoOutput[]{b.data()};
    double warmEnergy=0.;
    for(int block=0;block<64;++block){
        for(int i=0;i<128;++i){left[size_t(i)]=sample((block*128+i)%4032+32,rate,0);right[size_t(i)]=sample((block*128+i)%4032+32,rate,1);}
        process(*mono,rate,128,arbitraryR,2,dualOutput,2);process(*reference,rate,128,monoInput,1,monoOutput,1);
        for(int n=0;n<128;++n){
            need(exact(a[size_t(n)],b[size_t(n)])&&exact(ar[size_t(n)],a[size_t(n)]),"Configured mono used extra right input or failed mirrored output");
            warmEnergy+=double(a[size_t(n)])*a[size_t(n)];
        }
    }
    need(warmEnergy>1.e-8,"Extra-right mono control lacked nonzero post-latency output");
    // Null arrays are valid missing ports, not a layout negotiation.
    process(*mono,rate,128,nullptr,0,nullptr,0);
    std::array<float,128> zeros{},discard{};const float* zeroInput[]{zeros.data()};float* discardOutput[]{discard.data()};
    process(*reference,rate,128,zeroInput,1,discardOutput,1);
    process(*mono,rate,128,arbitraryR,2,dualOutput,2);process(*reference,rate,128,monoInput,1,monoOutput,1);
    for(int n=0;n<128;++n)need(exact(a[size_t(n)],b[size_t(n)])&&exact(ar[size_t(n)],a[size_t(n)]),"Null input/output failed to advance the same mono state");
    for(unsigned channels:{2u,1u}){
        auto fresh=std::make_unique<VoxShift>();fresh->setProgram(1);prepare(*fresh,rate,channels);prepare(*mono,rate,channels);
        const float* sources[]{left.data(),right.data()};float* freshOutput[]{b.data(),discard.data()};
        process(*mono,rate,128,sources,int(channels),dualOutput,int(channels));process(*fresh,rate,128,sources,int(channels),freshOutput,int(channels));
        for(unsigned ch=0;ch<channels;++ch)for(int n=0;n<128;++n)need(exact(dualOutput[ch][n],freshOutput[ch][n]),"Mono/stereo/mono reprepare retained old channel history");
    }
    mono->setProgram(0);mono->set(6,0.f);prepare(*mono,rate,1);
    left.fill(2.f);right.fill(-2.f);
    for(int block=0;block<32;++block)process(*mono,rate,128,arbitraryR,2,dualOutput,2);
    need(mono->get(8)>.99f&&exact(mono->get(8),mono->get(9))&&mono->get(11)==1.f&&mono->get(12)==1.f,
        "Mono output meter/clip telemetry did not mirror the actual positive clip");
    return true;
}
#endif
}
int main(int argc,char** argv){
    try{
        need(argc==2,"Owned output directory required");unsigned cases=0;std::printf("{\"schema\":\"voxshift-mono-native-contract-v1\",\"mono_feature\":%s,\"renderer\":\"%s\",\"cases\":[",VOXSHIFT_MONO_FEATURE?"true":"false",voxshift_detail::rendererName);
        for(int rate:{44100,48000})for(unsigned channels:{1u,2u})for(int kind=0;kind<10;++kind){
#if !VOXSHIFT_MONO_FEATURE
            if(channels==1)continue;
#endif
            if(cases++)std::putchar(',');run(argv[1],rate,channels,kind);
        }
#if VOXSHIFT_MONO_FEATURE
        const bool boundary=boundaries(44100)&&boundaries(48000);
#else
        const bool boundary=true;
#endif
        std::printf("],\"case_count\":%u,\"native_parameter_count\":14,\"program_count\":7,\"boundary_null_and_reprepare_passed\":%s,\"passed\":true}\n",cases,boundary?"true":"false");return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"mono native probe: %s\n",error.what());return 2;}
}
