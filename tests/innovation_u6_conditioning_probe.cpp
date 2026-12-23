#define VOXSHIFT_INNOVATION_TEST_ACCESS 1
#include <InnovationFormantPolicy.h>
#include <array>
#include <cmath>
#include <cstdio>
#include <limits>

namespace vox {
struct InnovationFormantTestAccess {
    static void radius(InnovationFormantPolicy& e,double value){e.bandwidthPoleRadiusScale_=value;}
};
}

static vox::InnovationFormantSettings settings(double hz){
    vox::InnovationFormantSettings s;s.windowSamples=512;s.order=24;
    s.hopSamples=64;s.replaySamples=1024;s.crossfadeSamples=64;
    s.relativeDiagonalLoad=0.;s.reflectionLimit=.9995;s.addedBandwidthHz=hz;return s;
}
static float sample(int n){return float(.1*std::sin(.10471975511965977*n)+.06*std::sin(.20943951023931953*n)+.03*std::sin(.41887902047863906*n)+.009*std::sin(.731913*n));}
int main(){
    constexpr double pi=3.1415926535897932384626433832795;
    bool mapping=true,coefficients=true,fitDiagnostic=true,detached=true,reset=true;
    int models=0;
    for(double rate:{8000.,44100.,48000.,96000.,192000.}){
        vox::InnovationFormantPolicy original;original.prepare(rate,settings(0.));
        std::array<vox::InnovationFormantPolicy,3> candidate;
        const std::array<double,3> extra={50.,100.,200.};
        for(std::size_t j=0;j<candidate.size();++j){
            auto setup=settings(extra[j]);candidate[j].prepare(rate,setup);setup.addedBandwidthHz=1234.;
            const auto o=candidate[j].observation();
            mapping=mapping&&o.addedBandwidthHz==extra[j]&&o.bandwidthPoleRadiusScale==std::exp(-pi*extra[j]/rate);
            detached=detached&&candidate[j].settings().addedBandwidthHz==extra[j];
        }
        for(int n=0;n<2048;++n){
            const float input=sample(n);original.tick(input,1.);
            for(auto& engine:candidate)engine.tick(input,1.);
        }
        const auto raw=original.model();
        for(auto& engine:candidate){
            const auto conditioned=engine.model();const auto observation=engine.observation();
            coefficients=coefficients&&raw.valid&&conditioned.valid&&raw.order==conditioned.order;
            coefficients=coefficients&&original.observation().generation==observation.generation;
            for(std::size_t k=0;k<=raw.order;++k){
                double expected=raw.a[k];for(std::size_t j=0;j<k;++j)expected*=observation.bandwidthPoleRadiusScale;
                coefficients=coefficients&&conditioned.a[k]==expected;
            }
            fitDiagnostic=fitDiagnostic&&conditioned.predictionError==raw.predictionError;
            fitDiagnostic=fitDiagnostic&&observation.burgLastReflection==original.observation().burgLastReflection;
            ++models;
            const double scale=observation.bandwidthPoleRadiusScale;engine.reset();
            reset=reset&&engine.observation().conditionedModels==0&&engine.observation().conditioningFailures==0;
            reset=reset&&engine.observation().bandwidthPoleRadiusScale==scale&&engine.settings().addedBandwidthHz>0.;
        }
    }
    vox::InnovationFormantPolicy e;e.prepare(48000.,settings(50.));
    for(int n=0;n<2048;++n)e.tick(sample(n),1.);
    const auto before=e.observation();const auto beforeModel=e.model();bool invalid=true;
    int rejected=0;
    for(double extra:{-1.,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::infinity(),std::numeric_limits<double>::max()}){
        auto bad=settings(extra);
        try{e.prepare(48000.,bad);invalid=false;}catch(const std::invalid_argument&){++rejected;}
        invalid=invalid&&e.observation().generation==before.generation&&e.observation().samples==before.samples;
        invalid=invalid&&e.model().a==beforeModel.a&&e.settings().addedBandwidthHz==50.;
    }
    const double scale=e.observation().bandwidthPoleRadiusScale;
    vox::InnovationFormantTestAccess::radius(e,std::numeric_limits<double>::quiet_NaN());
    for(int n=2048;n<2176;++n)e.tick(sample(n),1.);
    const auto failed=e.observation();
    const bool transactional=failed.conditioningFailures>0&&failed.generation==before.generation&&e.model().a==beforeModel.a&&failed.modelValid;
    vox::InnovationFormantTestAccess::radius(e,scale);
    for(int n=2176;n<2304;++n)e.tick(sample(n),1.);
    const bool recovery=e.observation().generation>failed.generation&&e.observation().conditioningFailures==failed.conditioningFailures;
    const bool passed=mapping&&coefficients&&fitDiagnostic&&detached&&reset&&invalid&&rejected==4&&transactional&&recovery;
    std::printf("{\"passed\":%s,\"rate_and_hz_mapping_exact\":%s,\"actual_conditioned_coefficients_exact\":%s,\"original_fit_diagnostics_retained\":%s,\"settings_copy_detached\":%s,\"reset_retains_prepared_mapping\":%s,\"invalid_setup_transactional\":%s,\"invalid_settings_rejected\":%d,\"injected_conditioning_failure_holds_model\":%s,\"later_conditioning_recovers\":%s,\"actual_models_compared\":%d}\n",passed?"true":"false",mapping?"true":"false",coefficients?"true":"false",fitDiagnostic?"true":"false",detached?"true":"false",reset?"true":"false",invalid?"true":"false",rejected,transactional?"true":"false",recovery?"true":"false",models);
    return passed?0:1;
}
