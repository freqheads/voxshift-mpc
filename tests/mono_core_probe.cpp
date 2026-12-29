// Actual selected-engine mono execution checks. Synthetic input only.
// The external DSP Lab runner owns compilation, execution bounds and cleanup.
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
constexpr double tau=6.283185307179586476925286766559;
void need(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
bool same(float a,float b){return std::memcmp(&a,&b,sizeof(float))==0;}
template<class Array> bool zero(const Array& values){for(const auto& value:values)if(value!=typename Array::value_type{})return false;return true;}
float source(unsigned frame,float rate){const double phase=tau*220.*double(frame)/rate;return float(.12*std::sin(phase)+.04*std::sin(2*phase)+.02*std::sin(3*phase));}
float other(unsigned frame,float rate){return float(.071*std::sin(tau*329.6275569128699*double(frame)/rate)+.023*std::cos(tau*113.*double(frame)/rate));}
using Selected=voxshift_detail::SelectedEngine;
void prepare(Selected& engine,float rate,unsigned channels){
#if VOXSHIFT_STUDIO_RENDERER
    engine.prepare(rate,channels);
#else
    engine.prepare(rate,voxshift_detail::rollingSettings(),channels);
#endif
}
struct Engines {
    std::unique_ptr<Selected> mono=std::make_unique<Selected>(),stereo=std::make_unique<Selected>(),
        ignored=std::make_unique<Selected>(),independent=std::make_unique<Selected>();
    explicit Engines(float rate){prepare(*mono,rate,1);prepare(*stereo,rate,2);prepare(*ignored,rate,1);prepare(*independent,rate,2);}
};
}

namespace vox {
struct MonoEngineTestAccess {
    static bool dormant(const Engine& e){
        const auto& s=e.ch_[1];
        return zero(s.input)&&zero(s.dry)&&zero(s.ola)&&zero(s.last)&&zero(s.phase)&&
            zero(s.mag)&&zero(s.angle)&&zero(s.freq)&&zero(s.env)&&zero(s.tmp)&&zero(s.prefix)&&
            zero(s.peak)&&zero(s.spectrum)&&zero(s.synth)&&s.dcX==0&&s.dcY==0&&
            e.immediateDcX_[1]==0&&e.immediateDcY_[1]==0;
    }
    static bool active(const Engine& e){return !zero(e.ch_[0].spectrum);}
    static bool stereoRightActive(const Engine& e){return !zero(e.ch_[1].spectrum);}
};
#if !VOXSHIFT_STUDIO_RENDERER
struct RealtimeEngineTestAccess {
    static bool dormant(const RealtimeEngine& e){
        const auto& c=e.channels_[1];
        bool empty=c.correlation==0&&c.reference==0&&c.modelGain==1&&c.dcX==0&&c.dcY==0;
        for(const auto& g:e.generations_)empty=empty&&zero(g.channel[1].spectrum);
#if VOXSHIFT_RUNTIME_PROFILE != 0
        empty=empty&&c.raw.epoch()==0&&!c.raw.prepared();
#endif
        return empty;
    }
    static bool active(const RealtimeEngine& e){return e.observation_.modelUpdates>0;}
    static bool stereoRightActive(const RealtimeEngine& e){
        return !zero(e.generations_[0].channel[1].spectrum)||!zero(e.generations_[1].channel[1].spectrum);
    }
    static bool cacheBroadcast(const RealtimeEngine& e){
#if VOXSHIFT_RUNTIME_PROFILE >= 3
        const auto histories=e.sourceHistories();
        if(histories[0]!=histories[1]||histories[0]!=&e.channels_[0].raw||histories[0]->activeBorrows()!=0)return false;
        const auto session=e.cachedSource_.beginReadSession(histories);
        std::array<double,2> values{};
        return bool(session)&&session.tryReadTentative(40.25,values)&&session.validate()&&
            std::memcmp(&values[0],&values[1],sizeof(double))==0&&histories[0]->activeBorrows()==0;
#else
        (void)e;return true;
#endif
    }
};
#endif
}

namespace {
struct Work {bool dormant=false,active=false,stereoRight=false,cache=true,oneRenderer=true;};
Work work(const Selected& e,bool mono){
#if VOXSHIFT_STUDIO_RENDERER
    (void)mono;return {vox::MonoEngineTestAccess::dormant(e),vox::MonoEngineTestAccess::active(e),vox::MonoEngineTestAccess::stereoRightActive(e),true,true};
#elif VOXSHIFT_GUIDED_STEREO_RENDERER
    if(mono){const auto& common=e.common();return {vox::RealtimeEngineTestAccess::dormant(common),vox::RealtimeEngineTestAccess::active(common),false,
        vox::RealtimeEngineTestAccess::cacheBroadcast(common),e.lane(0).observation().samples==0&&e.lane(1).observation().samples==0};}
    return {false,e.observation().modelUpdates>0,vox::RealtimeEngineTestAccess::stereoRightActive(e.lane(1)),true,true};
#else
    return {vox::RealtimeEngineTestAccess::dormant(e),vox::RealtimeEngineTestAccess::active(e),vox::RealtimeEngineTestAccess::stereoRightActive(e),
        !mono||vox::RealtimeEngineTestAccess::cacheBroadcast(e),true};
#endif
}
bool safe(const Selected& e){
#if VOXSHIFT_STUDIO_RENDERER
    (void)e;return true;
#else
    const auto o=e.observation();return o.filterFailures==0&&o.modelFailures==0&&o.futureReadAttempts==0&&o.staleReadAttempts==0;
#endif
}
bool counters(const Selected& mono,const Selected& stereo){
#if VOXSHIFT_STUDIO_RENDERER
    (void)mono;(void)stereo;return true;
#elif VOXSHIFT_GUIDED_STEREO_RENDERER
    const auto o=mono.common().observation();return o.modelUpdates==o.templateUpdates&&o.targetTableUpdates>=o.modelUpdates;
#else
    const auto a=mono.observation(),b=stereo.observation();
    return a.modelUpdates==a.templateUpdates&&b.modelUpdates==2*b.templateUpdates&&
        a.templateUpdates==b.templateUpdates&&a.modelUpdates*2==b.modelUpdates&&a.targetTableUpdates*2==b.targetTableUpdates;
#endif
}
bool reject(Selected& e,float rate,unsigned count){
    const auto before=e.processingChannels();
    try{prepare(e,rate,count);}catch(const std::invalid_argument&){return e.processingChannels()==before;}
    return false;
}
bool layoutChanges(float rate){
    auto reused=std::make_unique<Selected>();prepare(*reused,rate,1);
    vox::Controls c;c.pitch=-5;c.formant=3;c.gain=.75f;
    for(unsigned count:{2u,1u}){
        auto fresh=std::make_unique<Selected>();prepare(*reused,rate,count);prepare(*fresh,rate,count);reused->reset(c);fresh->reset(c);
        for(unsigned n=0;n<8192;++n){float a,b,x,y;const float l=source(n,rate),r=other(n,rate);
            reused->tick(l,r,a,b,c);fresh->tick(l,r,x,y,c);if(!same(a,x)||!same(b,y))return false;}
        if(reused->processingChannels()!=count||!safe(*reused))return false;
    }
    return true;
}
bool run(float rate,const char* label,const vox::Controls& controls,Engines& engines,const char* outputDirectory){
    auto& mono=engines.mono;auto& stereo=engines.stereo;auto& ignored=engines.ignored;auto& independent=engines.independent;
    for(auto* e:{mono.get(),stereo.get(),ignored.get(),independent.get()})e->reset(controls);
    bool exact=true,duplicate=true,rightIgnored=true,stereoDifferent=false,rejected=true,finite=true;
    const bool retained=outputDirectory&&rate==44100.f&&(!std::strcmp(label,"identity")||!std::strcmp(label,"down")||!std::strcmp(label,"up"));
    const unsigned frames=retained?32768u:12288u;
    const std::string filename=retained?std::string(label)+"-44100.f32":std::string{};
    std::unique_ptr<std::FILE,int(*)(std::FILE*)> audio(nullptr,std::fclose);
    if(retained){audio.reset(std::fopen((std::string(outputDirectory)+"/"+filename).c_str(),"wb"));need(bool(audio),"Cannot open owned synthetic output");}
    double maximum=0.,square=0.;
    for(unsigned n=0;n<frames;++n){
        if(n==frames/2)rejected=reject(*mono,rate,0)&&reject(*mono,rate,3);
        const float l=source(n,rate),r=other(n,rate);float a,b,x,y,i,j,u,v;
        mono->tick(l,l,a,b,controls);stereo->tick(l,l,x,y,controls);
        ignored->tick(l,n%17==0?std::numeric_limits<float>::quiet_NaN():r,i,j,controls);independent->tick(l,r,u,v,controls);
#if VOXSHIFT_STUDIO_RENDERER
        float am,bm,xm,ym,im,jm,um,vm;
        mono->immediateOutput(am,bm);stereo->immediateOutput(xm,ym);
        ignored->immediateOutput(im,jm);independent->immediateOutput(um,vm);
        duplicate=duplicate&&same(am,bm);rightIgnored=rightIgnored&&same(am,im)&&same(bm,jm);
        exact=exact&&same(am,xm);finite=finite&&std::isfinite(am)&&std::isfinite(bm)&&std::isfinite(xm)&&std::isfinite(ym)&&std::isfinite(im)&&std::isfinite(jm)&&std::isfinite(um)&&std::isfinite(vm);
#endif
        duplicate=duplicate&&same(a,b);rightIgnored=rightIgnored&&same(a,i)&&same(b,j);exact=exact&&same(a,x);
        stereoDifferent=stereoDifferent||!same(u,v);finite=finite&&std::isfinite(a)&&std::isfinite(b)&&std::isfinite(x)&&std::isfinite(y)&&std::isfinite(i)&&std::isfinite(j)&&std::isfinite(u)&&std::isfinite(v);
        const double delta=double(a)-x;maximum=std::max(maximum,std::abs(delta));square+=delta*delta;
        if(audio){const float pair[2]{a,b};need(std::fwrite(pair,sizeof(float),2,audio.get())==2,"Synthetic output write failed");}
    }
    if(audio)need(std::fclose(audio.release())==0,"Synthetic output close failed");
    const auto m=work(*mono,true),s=work(*stereo,false);const bool counted=counters(*mono,*stereo);
#if VOXSHIFT_STUDIO_RENDERER
    const bool close=exact;constexpr double bound=0.;
#else
    constexpr double bound=2.e-5;const bool close=maximum<=bound;
#endif
    const bool pass=mono->processingChannels()==1&&stereo->processingChannels()==2&&duplicate&&rightIgnored&&stereoDifferent&&rejected&&finite&&close&&
        m.dormant&&m.active&&s.stereoRight&&m.cache&&m.oneRenderer&&counted&&safe(*mono)&&safe(*stereo)&&safe(*ignored)&&safe(*independent);
    std::printf("{\"id\":\"%s\",\"rate\":%.0f,\"frames\":%u,\"passed\":%s,\"mono_right_exact\":%s,\"ignored_right_exact\":%s,\"stereo_channels_differ\":%s,\"invalid_count_rejected_without_audio_change\":%s,\"finite\":%s,\"mono_vs_duplicated_stereo_exact\":%s,\"maximum_unfitted_error\":%.17g,\"rms_unfitted_error\":%.17g,\"prospective_absolute_bound\":%.17g,\"mono_second_lane_untouched\":%s,\"stereo_second_lane_active\":%s,\"mono_cache_broadcast_valid\":%s,\"mono_single_renderer\":%s,\"model_work_counts_correct\":%s,\"synthetic_output\":\"%s\",\"output_format\":\"native_f32_interleaved_stereo\",\"known_output_hz\":%.17g,\"suggested_steady_start\":%u,\"suggested_steady_stop\":%u}",
        label,double(rate),frames,pass?"true":"false",duplicate?"true":"false",rightIgnored?"true":"false",stereoDifferent?"true":"false",rejected&&rightIgnored?"true":"false",finite?"true":"false",exact?"true":"false",maximum,std::sqrt(square/frames),bound,m.dormant?"true":"false",s.stereoRight?"true":"false",m.cache?"true":"false",m.oneRenderer?"true":"false",counted?"true":"false",filename.c_str(),retained?220.*std::exp2(double(controls.pitch)/12.):0.,retained?16384u:0u,retained?frames:0u);
    return pass;
}
}

int main(int argc,char** argv){
    try{
        need(argc<=2,"Usage: mono_core_probe [OWNED_OUTPUT_DIRECTORY]");
        const char* outputDirectory=argc==2?argv[1]:nullptr;
        bool passed=true;unsigned count=0;std::printf("{\"schema\":\"voxshift-mono-core-v1\",\"renderer\":\"%s\",\"cases\":[",voxshift_detail::rendererName);
        for(float rate:{44100.f,48000.f}){
            Engines engines(rate);
            const auto add=[&](const char* name,const vox::Controls& c){if(count++)std::putchar(',');passed=run(rate,name,c,engines,outputDirectory)&&passed;};
            vox::Controls c;add("identity",c);c.pitch=-12;c.formant=-12;add("down",c);c.pitch=12;c.formant=12;add("up",c);
            c.pitch=-12;c.formant=12;add("crossed",c);c.pitch=-12;c.formant=-3;c.drive=.15f;c.mix=.55f;c.gain=.7079457f;add("drive_mix",c);
            c.drive=0;c.mix=0;add("mix0",c);c.mix=1;c.bypass=true;add("bypass",c);c=vox::Controls{};c.mode=1;add("quantize",c);c.mode=2;add("robot",c);
            c=vox::Controls{};c.pitch=-7;c.link=true;add("link",c);
        }
        const bool layouts=layoutChanges(44100.f)&&layoutChanges(48000.f);passed=passed&&layouts;
        std::printf("],\"case_count\":%u,\"layout_reprepare_exact\":%s,\"passed\":%s,\"synthetic_audio_files\":%u,\"CPU_timing_scored\":false}\n",count,layouts?"true":"false",passed?"true":"false",outputDirectory?3u:0u);
        return passed?0:1;
    }catch(const std::exception& e){std::fprintf(stderr,"mono core probe: %s\n",e.what());return 2;}
}
