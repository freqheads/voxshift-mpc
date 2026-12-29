// Target-builder controls only; no host, samples, callback timing or device.
// Source prepared for root review. Uses actual ordinary/packed engine methods.
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

#if !VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 || !VOXSHIFT_RESEARCH_PAIRED_REAL_FFT
#error Nyquist55_requires_observation_and_actual_packed_builder
#endif

namespace vox {
struct RealtimeEngineTestAccess {
    struct Case {
        const char* name;
        double rate,sourceHz,liveHz,P,F;
        bool acceptedPublicExtremes;
    };
    static void run(const Case& test,bool packed){
        // Deliberate direct-builder setup, not fullprepare or a realtime host.
        // Heap ownership avoids repeating the old device-loading stack hazard.
        auto owner=std::make_unique<RealtimeEngine>();auto& e=*owner;
        e.rate_=test.rate;e.hz_=test.liveHz;
        e.settings_.cycleTransformMode=packed?CycleTransformMode::adaptiveSourceOversampled:CycleTransformMode::fixed2048;
        e.settings_.envelopeProfile=CycleEnvelopeProfile::r4SignificantLines;
        if(!e.adaptiveTransform_.prepare(CycleTransformMode::adaptiveSourceOversampled))
            throw std::runtime_error("Cannot prepare actual target transform");
        auto& g=e.generations_[0];g.valid=true;g.sourceHz=test.sourceHz;g.period=test.rate/test.sourceHz;
        std::size_t n=2048;
        if(!CycleTransformPolicy::chooseSize(test.rate,test.sourceHz,e.settings_.cycleTransformMode,n))
            throw std::runtime_error("Cannot select actual target table size");
        g.tableSize=int(n);g.maximumHarmonic=std::min(int(n/2)-1,int(std::floor(test.rate*.5/test.sourceHz)));
        while(g.maximumHarmonic>0&&g.maximumHarmonic*test.sourceHz>=test.rate*.5)--g.maximumHarmonic;
        constexpr std::array<unsigned,7> probes{1,2,3,49,50,51,100};
        auto original=std::make_unique<std::array<RealtimeEngine::WideSpectrum,2>>();
        for(unsigned ch=0;ch<2;++ch){
            auto& model=g.channel[ch];model.spectrum.fill({});
            // Flat R4 envelope leaves accepted source coefficients unchanged,
            // including publicP/F extremes: this isolates output alias bounds.
            model.magnitudeFloor=1.e-6;model.significantCount=0;
            for(unsigned h:probes)if(h<=unsigned(g.maximumHarmonic)){
                const auto value=std::polar(.1,.17*double(h)+.23*ch);
                model.spectrum[h]=value;model.spectrum[n-h]=std::conj(value);
            }
            (*original)[ch]=model.spectrum;
        }
        const bool accepted=e.tuneTarget(g,test.P,test.F);
        bool preserved=true,finite=true;double peak=0.;
        for(unsigned ch=0;ch<2;++ch){
            preserved=preserved&&std::memcmp((*original)[ch].data(),g.channel[ch].spectrum.data(),sizeof(RealtimeEngine::WideSpectrum))==0;
            for(std::size_t i=0;i<n;++i){const double value=g.channel[ch].target[i];finite=finite&&std::isfinite(value);peak=std::fmax(peak,std::abs(value));}
        }
        auto measurement=std::make_unique<CycleTransformPolicy>();
        if(!measurement->prepare(CycleTransformMode::adaptiveSourceOversampled))throw std::runtime_error("Cannot prepare coefficient observation");
        auto recovered=std::make_unique<std::array<RealtimeEngine::WideSpectrum,2>>();
        for(unsigned ch=0;ch<2;++ch){
            (*recovered)[ch].fill({});
            for(std::size_t i=0;i<n;++i)(*recovered)[ch][i]=double(g.channel[ch].target[i]);
            if(!measurement->forwardCommon((*recovered)[ch],n))throw std::runtime_error("Cannot observe actual materialized table");
        }
        const double playback=std::fmin(.45,test.P*test.sourceHz/test.rate)*test.rate;
        unsigned expectedMaximum=0;bool activeLawPassed=accepted&&preserved&&finite;
        std::cout<<std::setprecision(17)<<std::boolalpha
            <<"{\"id\":\""<<test.name<<"\",\"builder\":\""<<(packed?"packed-adaptive":"ordinary-fixed2048")
            <<"\",\"rate\":"<<test.rate<<",\"source_hz\":"<<test.sourceHz<<",\"live_hz\":"<<test.liveHz
            <<",\"P\":"<<test.P<<",\"F\":"<<test.F<<",\"accepted_public_extremes\":"<<test.acceptedPublicExtremes
            <<",\"table_size\":"<<n<<",\"source_maximum_harmonic\":"<<g.maximumHarmonic
            <<",\"captured_clamped_playback_hz\":"<<playback<<",\"builder_accepted\":"<<accepted
            <<",\"source_coefficients_byte_exact\":"<<preserved<<",\"target_finite\":"<<finite<<",\"raw_target_peak\":"<<peak<<",\"bins\":[";
        bool first=true;
        for(unsigned h:probes){
            const bool supported=h<=unsigned(g.maximumHarmonic);
            const bool expected=supported&&h*playback<test.rate*.5;
            const bool legacy=supported&&h*test.P*test.liveHz<test.rate*.5;
            if(expected)expectedMaximum=std::max(expectedMaximum,h);
            for(unsigned ch=0;ch<2;++ch){
                const auto input=supported?(*original)[ch][h]:RealtimeEngine::Complex{};
                const auto desired=expected?input:RealtimeEngine::Complex{};
                const auto materialized=(*recovered)[ch][h];
                // Fixed unfit coefficient guard:1e-5 of the original.1 line.
                const double error=std::abs(materialized-desired);
                bool cachePassed=true;
                if(h<=64)cachePassed=g.targetLines54[ch][h]==desired;
                const bool passed=error<=1.e-6&&cachePassed;activeLawPassed=activeLawPassed&&passed;
                if(!first)std::cout<<',';first=false;
                std::cout<<"{\"h\":"<<h<<",\"channel\":"<<ch<<",\"source_supported\":"<<supported
                    <<",\"expected_allowed\":"<<expected<<",\"legacy_live_allowed\":"<<legacy
                    <<",\"input\":["<<input.real()<<','<<input.imag()<<"],\"materialized\":["<<materialized.real()<<','<<materialized.imag()
                    <<"],\"absolute_unfitted_error\":"<<error<<",\"cache_within64_exact\":"<<cachePassed<<",\"passed\":"<<passed<<'}';
            }
        }
        activeLawPassed=activeLawPassed&&g.targetMaximumSignificant55==expectedMaximum;
        std::cout<<"],\"full_maximum_significant_order\":"<<g.targetMaximumSignificant55
            <<",\"expected_full_maximum_significant_order\":"<<expectedMaximum
            <<",\"captured_clamped_law_passed\":"<<activeLawPassed
            <<",\"integrated55_compile_enabled\":"<<VOXSHIFT_TEST_INTEGRATED_PHASE55<<"}\n";
        if(!accepted||!preserved||!finite)throw std::runtime_error("Target construction or source safety failed");
    }
};
}

int main(){
    try{
        using Access=vox::RealtimeEngineTestAccess;
        for(bool packed:{false,true}){
            Access::run({"captured220_live110_pitchup",44100.,220.,110.,2.,1.,false},packed);
            Access::run({"captured220_live880_pitchdown",44100.,220.,880.,.5,1.,false},packed);
            Access::run({"exact_nyquist220p5_h50",44100.,220.5,110.,2.,1.,false},packed);
            Access::run({"clamped_output3600_h1_h2",8000.,1000.,65.,8.,1.,false},packed);
            for(double rate:{44100.,48000.,96000.})for(double P:{.5,2.})for(double F:{.5,2.})
                Access::run({"accepted_public_pitch_formant_extremes",rate,220.,220.,P,F,true},packed);
        }
        return 0;
    }catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 2;}
}
