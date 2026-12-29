// Algebraic/private-policy boundary controls; no audio samples or callbacks.
#include <LowLatencyVoiceEngine.h>
#include "VoxShiftRenderer.h"
#include <cfenv>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <stdexcept>
#if !defined(BOUNDARY59_SOURCE) || !defined(BOUNDARY59_SELECTOR)
#error Explicit_boundary59_source_and_selector_required
#endif
#if BOUNDARY59_SELECTOR == 2 && !BOUNDARY59_SOURCE
#error Selector2_requires_actual59_source
#endif

namespace vox {
struct RealtimeEngineTestAccess {
    static int run(){
        if(std::fegetround()!=FE_TONEAREST)throw std::runtime_error("RNE required");
#if BOUNDARY59_SOURCE
        static_assert(VOXSHIFT_TARGET_POWER59_DIAGNOSTIC_SCHEMA==1,"Actual59 source marker required");
        static_assert(std::size_t(TargetAcPowerReason58::count)==11,"11 reasons required");
#else
        static_assert(std::size_t(TargetAcPowerReason58::count)==10,"Independent frozen58 expected");
#endif
        auto settings=voxshift_detail::rollingSettings();
        if(settings.stabilizeTargetPhase||settings.scaleSourcePhaseResiduals)throw std::runtime_error("False/false phase scope required");
#if BOUNDARY59_SELECTOR == 2
        settings.targetAcPower58=TargetAcPowerPolicy58::boundedCarrierStereoMax2;
#else
        settings.targetAcPower58=static_cast<TargetAcPowerPolicy58>(BOUNDARY59_SELECTOR);
#endif
        auto engine=std::make_unique<RealtimeEngine>();engine->prepare(44100.f,settings);
        if(int(engine->settings_.targetAcPower58)!=BOUNDARY59_SELECTOR)throw std::runtime_error("Actual prepared selector differs");
        using R=TargetAcPowerReason58;bool passed=true;std::size_t count=0,continuityFailures=0,dcFailures=0;
        std::cout<<std::setprecision(17)<<"{\"schema\":\"voxshift-boundary59-properties-v1\",\"source59\":"<<(BOUNDARY59_SOURCE?"true":"false")
            <<",\"actual_selector\":"<<int(engine->settings_.targetAcPower58)<<",\"audio_callbacks\":0,\"rows\":[";
        struct Vector {int group;double nominal,source,target;};
        const Vector vectors[]={
#include "boundary59_vectors.inc"
        };
        double previousRequested=0.,previousApplied=0.;int previousGroup=-1;
        for(const auto& v:vectors){
            const auto p=engine->finishTargetAcPower58(.5,1.,v.source,v.target,v.source);
            bool valid=true;const double desired=std::sqrt(v.source/v.target);
            if(BOUNDARY59_SELECTOR==0)valid=p.reason==R::disabled&&p.appliedScale==1.&&!p.measured;
            else if(desired<=2.)valid=p.reason==R::matched&&p.qualified&&p.appliedScale==desired;
            else {
#if BOUNDARY59_SELECTOR == 2
                valid=int(p.reason)==10&&!p.qualified&&p.appliedScale==2.;
#else
                valid=p.reason==R::boostBound&&!p.qualified&&p.appliedScale==1.;
#endif
            }
            if(BOUNDARY59_SELECTOR!=0){
                valid=valid&&p.measured&&p.requestedScale==desired;
                if(previousGroup==v.group){
                    const double tolerance=16.*std::numeric_limits<double>::epsilon()*std::max({1.,std::abs(desired),std::abs(previousRequested)});
                    const bool nonexpansive=std::abs(p.appliedScale-previousApplied)<=std::abs(desired-previousRequested)+tolerance;
                    const bool monotone=(desired>=previousRequested)?p.appliedScale+tolerance>=previousApplied:p.appliedScale<=previousApplied+tolerance;
                    if(!nonexpansive||!monotone)++continuityFailures;
                }
            }
            previousRequested=desired;previousApplied=p.appliedScale;previousGroup=v.group;
            if(count++)std::cout<<',';
            std::cout<<"{\"kind\":\"normal-boundary\",\"group\":"<<v.group<<",\"nominal\":"<<v.nominal
                <<",\"source_ac\":"<<v.source<<",\"target_ac\":"<<v.target<<",\"actual_requested\":"<<p.requestedScale
                <<",\"applied\":"<<p.appliedScale<<",\"reason\":"<<int(p.reason)<<",\"qualified\":"<<(p.qualified?"true":"false")
                <<",\"passed\":"<<(valid?"true":"false")<<'}';passed=valid&&passed;
            // Independent direct-coefficient/DC checks at five stereo balances.
            for(const auto balance:std::array<std::array<double,2>,5>{{{{1.,1.}},{{1.,0.}},{{0.,1.}},{{1.,.7}},{{1.,-.7}}}}){
                for(int channel=0;channel<2;++channel){std::array<RealtimeEngine::Complex,8> values{};
                    values[0]={.125+channel*.125,0.};
                    for(std::size_t i=1;i<values.size();++i)values[i]={balance[std::size_t(channel)]*(.1+double(i)*.01),balance[std::size_t(channel)]*(-.03*double(i))};
                    const auto before=values;engine->applyTargetAcPower58(values.data(),8,p.appliedScale);
                    bool exact=std::memcmp(&before[0],&values[0],sizeof(values[0]))==0;
                    for(std::size_t i=1;i<values.size();++i)exact=exact&&values[i]==before[i]*p.appliedScale;
                    if(!exact)++dcFailures;
                }
            }
        }
        const auto corner=[&](const char* name,double es,double et,double full,R expected,bool qualified,double P=.5,double F=1.){
            const auto p=engine->finishTargetAcPower58(P,F,es,et,full);
            const bool valid=p.appliedScale==1.&&(BOUNDARY59_SELECTOR==0?(p.reason==R::disabled&&!p.measured):p.reason==expected&&p.qualified==qualified);
            if(count++)std::cout<<',';std::cout<<"{\"kind\":\"safe-corner\",\"id\":\""<<name<<"\",\"applied\":"<<p.appliedScale
                <<",\"reason\":"<<int(p.reason)<<",\"qualified\":"<<(p.qualified?"true":"false")<<",\"passed\":"<<(valid?"true":"false")<<'}';passed=valid&&passed;
        };
        corner("quiet",0.,0.,0.,R::quiet,true);corner("source-zero",0.,1.,1.,R::sourceZero,false);
        corner("target-zero",1.,0.,1.,R::targetZero,false);corner("negative",-1.,1.,1.,R::nonfinite,false);
        corner("nonfinite",std::numeric_limits<double>::infinity(),1.,1.,R::nonfinite,false);
        corner("subnormal-energy",std::numeric_limits<double>::min()*.5,1.,1.,R::subnormalEnergy,false);
        corner("ratio-overflow",1.e300,1.e-300,1.e300,R::invalidRatio,false);
        corner("ratio-underflow",1.e-300,1.e300,1.e-300,R::invalidRatio,false);
        corner("subnormal-ratio",1.e-300,1.e20,1.e-300,R::invalidRatio,false);
        for(double ratio:{.5,1.,2.})corner("proportional",9.,1.,9.,R::proportional,true,ratio,ratio);
        const bool continuityExpected=BOUNDARY59_SELECTOR==2?continuityFailures==0:BOUNDARY59_SELECTOR==1?continuityFailures>0:true;
        passed=passed&&dcFailures==0&&continuityExpected;
        std::cout<<"],\"row_count\":"<<count<<",\"normal_vector_count\":"<<std::size(vectors)
            <<",\"continuity_failures\":"<<continuityFailures<<",\"negative_discontinuity_expected\":"<<(BOUNDARY59_SELECTOR==1?"true":"false")
            <<",\"DC_or_scalar_failures\":"<<dcFailures<<",\"passed\":"<<(passed?"true":"false")<<"}\n";
        return passed?0:1;
    }
};
}
int main(){try{return vox::RealtimeEngineTestAccess::run();}catch(const std::exception& error){std::cerr<<"boundary59: "<<error.what()<<'\n';return 2;}}
