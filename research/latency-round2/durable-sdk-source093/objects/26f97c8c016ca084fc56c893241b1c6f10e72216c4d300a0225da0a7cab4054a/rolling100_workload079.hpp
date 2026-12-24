// VoxShift-owned synthetic workload recipes and native control events only.
// Include after the frozen076 fixture, knobs and SDK host declarations.
// No clocks, transport, plugin DSP, source normalization or acceptance metrics.
#pragma once
#include <sstream>

namespace voxshift_workload079 {
constexpr const char* Schema="voxshift-throughput100-workload079-v1";
struct Declaration {bool added=false;double hz=110;Knobs initial={0,7,-3,0,0,0,100,0};};
inline int semitone(const std::string& token){
    if(token=="m12")return -12;if(token=="z0")return 0;if(token=="p12")return 12;
    throw std::invalid_argument("Unknown079 semitone token");
}
inline Declaration declaration(const std::string& name){
    Declaration d;
    if(name.rfind("v079-grid-",0)==0){
        std::istringstream fields(name.substr(10));std::string h,p,f,extra;
        if(!std::getline(fields,h,'-')||!std::getline(fields,p,'-')||!std::getline(fields,f,'-')||std::getline(fields,extra,'-'))
            throw std::invalid_argument("Malformed079 grid case");
        if(h!="65"&&h!="110"&&h!="220"&&h!="800")throw std::invalid_argument("Unknown079 grid frequency");
        if(p.size()<2||p[0]!='p'||f.size()<2||f[0]!='f')throw std::invalid_argument("Malformed079 grid controls");
        d.added=true;d.hz=std::stod(h);d.initial[1]=float(semitone(p.substr(1)));d.initial[2]=float(semitone(f.substr(1)));return d;
    }
    const std::array<std::string,15> added={"v079-stereo-equal","v079-stereo-phase07","v079-stereo-antiphase","v079-stereo-left","v079-stereo-right",
        "v079-mode-quantize","v079-mode-robot","v079-dry","v079-bypass","v079-glide","v079-restart","v079-transient",
        "v079-mode-events","v079-preset-events","v079-link-events"};
    d.added=std::find(added.begin(),added.end(),name)!=added.end();
    if(!d.added)return d;
    if(name.rfind("v079-stereo-",0)==0){d.hz=220;d.initial[1]=12;d.initial[2]=12;d.initial[3]=1;}
    if(name=="v079-mode-quantize")d.initial[4]=1;
    if(name=="v079-mode-robot")d.initial[4]=2;
    if(name=="v079-dry")d.initial[6]=0;
    if(name=="v079-bypass"){d.initial[0]=-24;d.initial[4]=2;d.initial[5]=100;d.initial[6]=17;d.initial[7]=1;}
    return d;
}

// The original rich fixture is used literally wherever its recipe applies.
// Only glide and phase07 need a new plugin-specific harmonic composition.
inline std::vector<Frame> source(const std::string& name,int rate,const Declaration& d){
    if(!d.added)throw std::invalid_argument("079 source called for original case");
    auto data=fixture(rate,d.hz,"shift");
    if(name=="v079-restart"){
        const auto high=fixture(rate,220,"shift");
        data.assign(std::size_t(std::lround(2.8*rate)),Frame{});
        const auto low=fixture(rate,110,"shift");
        std::copy(low.begin(),low.end(),data.begin());
        // Second note has its original100ms lead silence: actual restart1.8s.
        std::copy(high.begin(),high.end(),data.begin()+std::lround(1.7*rate));
    }else if(name=="v079-transient"){
        const auto n=std::size_t(std::lround(.35*rate));data.at(n)[0]+=.05f;data.at(n)[1]+=.035f;
    }else if(name=="v079-glide"||name=="v079-stereo-phase07"){
        // Fixed110->220->110Hz phase-continuous triangle sweep, or fixed220Hz
        // with +0.7rad on every right-channel harmonic. Analytic input-only
        // -18dB RMS gain is recomputed from the declared instantaneous source
        // envelope; this never reads/normalizes a plugin output.
        const int count=int(std::floor(.45*rate/(name=="v079-glide"?220.:d.hz)));
        double cycles=0;
        for(std::size_t n=0;n<data.size();++n){
            const double t=double(n)/rate;
            const double hz=name=="v079-glide"?(t<.2?110.:t<.35?110.+110.*(t-.2)/.15:t<.5?220.-110.*(t-.35)/.15:110.):d.hz;
            const double phase=name=="v079-glide"?Tau*cycles:Tau*d.hz*t;cycles+=hz/rate;
            if(t<.1||t>=.6){data[n]={0,0};continue;}
            double l=0,r=0,squares=0;
            for(int h=1;h<=count;++h){const double w=envelope(h*hz);squares+=w*w;l+=w*std::cos(h*phase);r+=w*std::cos(h*phase+(name=="v079-stereo-phase07"?.7:0));}
            const double gain=std::pow(10.,-18./20.)/std::sqrt(.5*squares);
            const double fade=std::max(0.,std::min({1.,(t-.1)/.005,(.6-t)/.005}));
            data[n]={float(l*gain*fade),float(.7*r*gain*fade)};
        }
    }
    for(auto& f:data){
        if(name=="v079-stereo-equal")f[1]=f[0];
        if(name=="v079-stereo-antiphase")f[1]=-f[0];
        if(name=="v079-stereo-left")f[1]=0;
        if(name=="v079-stereo-right"){f[1]=f[0];f[0]=0;}
    }
    return data;
}

enum class Kind {Set=0,Program=1,EchoAccepted=2};
struct Event {std::size_t callback=0;Kind kind=Kind::Set;int parameter=0;float normalized=0;};
inline float normalized(int parameter,float physical){
    constexpr float lo[]={-24,-12,-12,0,0,0,0,0};constexpr float hi[]={12,12,12,1,2,100,100,1};
    return (physical-lo[parameter])/(hi[parameter]-lo[parameter]);
}
inline std::vector<Event> events(const std::string& name,std::size_t measured){
    std::vector<Event> e;const auto at=[&](std::size_t eighth){return measured*eighth/8;};
    const auto set=[&](std::size_t eighth,int p,float value){e.push_back({at(eighth),Kind::Set,p,normalized(p,value)});};
    if(name=="v079-mode-events"){set(0,4,0);set(2,4,1);set(4,4,2);set(6,4,0);}
    if(name=="v079-preset-events")for(int p=0;p<8;++p)e.push_back({at(std::size_t(p)),Kind::Program,p%7,0});
    if(name=="v079-link-events"){
        set(0,3,1);set(1,1,-12);e.push_back({at(2),Kind::EchoAccepted,1,0});set(3,2,12);
        set(4,3,0);set(5,2,-12);set(6,3,1);e.push_back({at(7),Kind::EchoAccepted,2,0});
    }
    return e;
}
inline std::uint32_t bits(float value){std::uint32_t b=0;std::memcpy(&b,&value,sizeof b);return b;}
struct Snapshot {std::size_t callback=0;int kind=-1,parameter=-1,program=0,latency=0;std::uint32_t requested=0;std::array<std::uint32_t,13> accepted{};};
inline Snapshot snapshot(AEffect* effect,std::size_t callback,int kind=-1,int parameter=-1,float requested=0){
    Snapshot s;s.callback=callback;s.kind=kind;s.parameter=parameter;s.requested=bits(requested);
    s.program=int(disp(effect,effGetProgram));s.latency=effect->initialDelay;
    for(int p=0;p<13;++p)s.accepted[std::size_t(p)]=bits(getParam(effect,p));return s;
}
inline Snapshot apply(AEffect* effect,const Event& e,std::size_t absolute){
    float requested=e.normalized;
    if(e.kind==Kind::Program)disp(effect,effSetProgram,0,e.parameter);
    else{if(e.kind==Kind::EchoAccepted)requested=getParam(effect,e.parameter);setParam(effect,e.parameter,requested);}
    auto s=snapshot(effect,absolute,int(e.kind),e.parameter,requested);
    // Same-value interactive Link is an exact accepted-Float contract.
    if(getParam(effect,3)>=.5f&&s.accepted[1]!=s.accepted[2])throw std::runtime_error("079 same-value Link readback failed");
    return s;
}
inline std::string stateHex(AEffect* effect){
    void* memory=nullptr;const auto size=disp(effect,effGetChunk,0,0,&memory);
    if(size<=0||size>1048576||!memory)throw std::runtime_error("079 state readback failed");
    constexpr char hex[]="0123456789abcdef";std::string result;result.reserve(std::size_t(size)*2);
    for(VstIntPtr n=0;n<size;++n){const auto b=static_cast<const unsigned char*>(memory)[n];result.push_back(hex[b>>4]);result.push_back(hex[b&15]);}return result;
}
inline void verifyIdentity(const Plug& plugin){
    const std::vector<std::string> programs={"Neutral","Deep House","High Double","Dark Formant","Hard Tune","Robot C5","Linked Tape"};
    if(plugin.e->numPrograms!=7||plugin.programs!=programs||plugin.paramNames.size()!=13)throw std::runtime_error("079 parameter/program identity failed");
}
inline void printMetadata(const std::vector<Snapshot>& trace,const std::string& before,const std::string& after){
    std::printf(",\"workload079\":{\"schema\":\"%s\",\"expected_queue_samples\":0,\"state_before_prepare_hex\":\"%s\",\"state_after_process_hex\":\"%s\",\"control_trace\":[",Schema,before.c_str(),after.c_str());
    for(std::size_t n=0;n<trace.size();++n){const auto& s=trace[n];std::printf("%s{\"absolute_callback\":%zu,\"kind\":%d,\"parameter_or_program\":%d,\"requested_float_bits\":%u,\"program\":%d,\"reported_latency_samples\":%d,\"all13_accepted_float_bits\":[",n?",":"",s.callback,s.kind,s.parameter,unsigned(s.requested),s.program,s.latency);
        for(std::size_t p=0;p<s.accepted.size();++p)std::printf("%s%u",p?",":"",unsigned(s.accepted[p]));std::printf("]}");}
    std::printf("]}");
}
} // namespace voxshift_workload079
