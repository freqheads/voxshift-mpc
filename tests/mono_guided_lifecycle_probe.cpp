// Synthetic, read-only lifecycle diagnosis/regression for guided layout changes.
#include "GuidedStereoRealtimeEngine.h"
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>

namespace {
constexpr double tau=6.283185307179586476925286766559;
float left(unsigned n,float rate){const double p=tau*220.*n/rate;return float(.12*std::sin(p)+.04*std::sin(2*p)+.02*std::sin(3*p));}
float right(unsigned n,float rate){return float(.071*std::sin(tau*329.6275569128699*n/rate)+.023*std::cos(tau*113.*n/rate));}
bool same(float a,float b){return std::memcmp(&a,&b,sizeof(float))==0;}
bool safe(const vox::GuidedStereoRealtimeEngine& e){const auto o=e.observation();return !o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts;}
void epochs(const vox::GuidedStereoRealtimeEngine& e){
    std::printf("[%llu,%llu,%llu]",static_cast<unsigned long long>(e.common().pitchGuidance().resetEpoch),
        static_cast<unsigned long long>(e.lane(0).pitchGuidance().resetEpoch),static_cast<unsigned long long>(e.lane(1).pitchGuidance().resetEpoch));
}
}
int main(){
    try{
        bool pass=true;unsigned cases=0;std::printf("{\"schema\":\"voxshift-guided-layout-lifecycle-v1\",\"cases\":[");
        for(float rate:{44100.f,48000.f}){
            auto reused=std::make_unique<vox::GuidedStereoRealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();
            reused->prepare(rate,settings,1);vox::Controls c;c.pitch=-5;c.formant=3;c.gain=.75f;
            for(unsigned channels:{2u,1u}){
                auto fresh=std::make_unique<vox::GuidedStereoRealtimeEngine>();
                reused->prepare(rate,settings,channels);fresh->prepare(rate,settings,channels);reused->reset(c);fresh->reset(c);
                long first=-1;unsigned differences=0;double maximum=0.;float firstA=0,firstB=0,firstX=0,firstY=0;bool finite=true;
                if(cases++)std::putchar(',');std::printf("{\"rate\":%.0f,\"channels\":%u",double(rate),channels);
                for(unsigned n=0;n<8192;++n){
                    float a,b,x,y;const float l=left(n,rate),r=right(n,rate);reused->tick(l,r,a,b,c);fresh->tick(l,r,x,y,c);
                    finite=finite&&std::isfinite(a)&&std::isfinite(b)&&std::isfinite(x)&&std::isfinite(y);
                    if(n==0){std::printf(",\"reused_first_tick_epochs\":");epochs(*reused);std::printf(",\"fresh_first_tick_epochs\":");epochs(*fresh);}
                    if(!same(a,x)||!same(b,y)){if(first<0){first=long(n);firstA=a;firstB=b;firstX=x;firstY=y;}++differences;}
                    maximum=std::max(maximum,std::max(std::abs(double(a)-x),std::abs(double(b)-y)));
                }
                const bool row=first<0&&finite&&safe(*reused)&&safe(*fresh);pass=pass&&row;
                std::printf(",\"first_different_frame\":%ld,\"different_frames\":%u,\"maximum_unfitted_error\":%.17g,\"first_reused\":[%.17g,%.17g],\"first_fresh\":[%.17g,%.17g],\"reused_guidance_rejected\":[%llu,%llu],\"fresh_guidance_rejected\":[%llu,%llu],\"finite_safe\":%s,\"passed\":%s}",
                    first,differences,maximum,double(firstA),double(firstB),double(firstX),double(firstY),
                    static_cast<unsigned long long>(reused->lane(0).guidanceRejected()),static_cast<unsigned long long>(reused->lane(1).guidanceRejected()),
                    static_cast<unsigned long long>(fresh->lane(0).guidanceRejected()),static_cast<unsigned long long>(fresh->lane(1).guidanceRejected()),finite&&safe(*reused)&&safe(*fresh)?"true":"false",row?"true":"false");
            }
        }
        std::printf("],\"case_count\":%u,\"passed\":%s,\"audio_written\":false,\"CPU_timing_scored\":false}\n",cases,pass?"true":"false");return pass?0:1;
    }catch(const std::exception& error){std::fprintf(stderr,"guided lifecycle: %s\n",error.what());return 2;}
}
