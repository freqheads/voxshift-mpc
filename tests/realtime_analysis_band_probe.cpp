// Actual engine analysis-band and full-band history regression. Synthetic only.
#include <LowLatencyVoiceEngine.h>
#include <array>
#include <cmath>
#include <complex>
#include <cstdio>
#include <cstring>
#include <memory>
#include <tuple>
#include <type_traits>
#include <vector>

namespace vox {
struct RealtimeEngineTestAccess {
    using Coefficients=std::array<double,5>;
    static constexpr double Pi=3.141592653589793238462643383279502884;
    static Coefficients coefficients(const RealtimeEngine::Section& s) {
        return {s.b0,s.b1,s.b2,s.a1,s.a2};
    }
    static double magnitude(const RealtimeEngine::Section& s,double rate,double hz) {
        const auto z=std::exp(std::complex<double>(0.,-2.*Pi*hz/rate));
        return std::abs((s.b0+s.b1*z+s.b2*z*z)/(1.+s.a1*z+s.a2*z*z));
    }
    static bool same(float a,float b) {return std::memcmp(&a,&b,sizeof(float))==0;}
    static bool same(const Coefficients& a,const Coefficients& b) {
        return std::memcmp(a.data(),b.data(),sizeof(a))==0;
    }
    static bool filtersReset(const RealtimeEngine& e) {
        bool result=e.pitchHighpass_.z1==0.&&e.pitchHighpass_.z2==0.
            &&e.pitchLowpass_.z1==0.&&e.pitchLowpass_.z2==0.;
        for(const auto& s:e.referenceHighpass_)result=result&&s.z1==0.&&s.z2==0.;
        for(const auto& s:e.referenceLowpass_)result=result&&s.z1==0.&&s.z2==0.;
        return result;
    }
    static bool rawWindow(const RealtimeEngine& e,std::size_t channel,std::size_t count,
                          const std::vector<std::array<float,2>>& input,std::size_t stop) {
        using Window=dsp_lab::runtime::DelayLine<float>::RawIntegralWindow;
        using Span=dsp_lab::runtime::DelayLine<float>::ReverseSpan;
        Window window;Span span;std::size_t read=0;
        if(!e.channels_[channel].raw.underlying().rawIntegralWindow(1,count,window))return false;
        while(window.readNextSpan(span))for(std::size_t i=span.size;i>0;--i){
            if(read>=count||!same(span.data[i-1],input[stop-read][channel]))return false;
            ++read;
        }
        return read==count;
    }
    static bool silentRaw(const RealtimeEngine& e) {
        for(std::size_t channel=0;channel<2;++channel){
            using Window=dsp_lab::runtime::DelayLine<float>::RawIntegralWindow;
            using Span=dsp_lab::runtime::DelayLine<float>::ReverseSpan;
            Window window;Span span;
            if(!e.channels_[channel].raw.underlying().rawIntegralWindow(1,32,window))return false;
            while(window.readNextSpan(span))for(std::size_t i=0;i<span.size;++i)if(span.data[i]!=0.f)return false;
        }
        return true;
    }
    static bool response(int rate) {
        auto e=std::make_unique<RealtimeEngine>();RealtimeSettings setup;
        // The selected blocked backend requires the established aligned
        // one-low-note-period window, including its unused legacy tracker.
        setup.minimumPitchWindowPeriods=1.;e->prepare(float(rate),setup);
        static_assert(std::tuple_size<decltype(e->referenceHighpass_)>::value==2,"Exactly one HP section per stereo side");
        static_assert(std::tuple_size<decltype(e->referenceLowpass_)>::value==2,"Exactly one LP section per stereo side");
        static_assert(std::is_same<decltype(e->pitchHighpass_),RealtimeEngine::Section>::value,"One mono HP section");
        static_assert(std::is_same<decltype(e->pitchLowpass_),RealtimeEngine::Section>::value,"One mono LP section");
        const double hp=magnitude(e->pitchHighpass_,rate,70.);
        const double cutoff=std::min(15000.,rate*.475),lp=magnitude(e->pitchLowpass_,rate,cutoff);
        const double below=magnitude(e->pitchHighpass_,rate,17.5);
        const double above=magnitude(e->pitchLowpass_,rate,std::min(2.*cutoff,rate*.499));
        const double hpPass=magnitude(e->pitchHighpass_,rate,700.);
        const double lpPass=magnitude(e->pitchLowpass_,rate,cutoff*.1);
        bool banks=true;
        for(std::size_t channel=0;channel<2;++channel)
            banks=banks&&same(coefficients(e->pitchHighpass_),coefficients(e->referenceHighpass_[channel]))
                &&same(coefficients(e->pitchLowpass_),coefficients(e->referenceLowpass_[channel]));
        // The established engine coefficient law uses double(float pi).
        // Keep that arithmetic intact. Declare its corner-amplitude allowance
        // prospectively, rather than silently substituting binary64 pi in DSP.
        constexpr double cornerAmplitudeTolerance=2.e-6;
        const bool passed=std::abs(hp-std::sqrt(.5))<cornerAmplitudeTolerance&&std::abs(lp-std::sqrt(.5))<cornerAmplitudeTolerance
            &&below<.07&&above<.3&&hpPass>.99&&lpPass>.999&&banks&&filtersReset(*e);
        std::printf("{\"rate\":%d,\"highpass_hz\":70,\"lowpass_hz\":%.17g,\"hp_corner_magnitude\":%.17g,\"lp_corner_magnitude\":%.17g,\"corner_amplitude_tolerance\":2e-6,\"below_band_magnitude\":%.17g,\"above_band_magnitude\":%.17g,\"mono_stereo_coefficients_exact\":%s,\"two_sections_per_active_chain\":true,\"passed\":%s}",
            rate,cutoff,hp,lp,below,above,banks?"true":"false",passed?"true":"false");
        return passed;
    }
    static bool transport(int rate,VoiceAnalysisReferencePolicy policy,int semitones) {
        // Allocation is setup-only. Asymmetric stereo includes a sub-band tone
        // and, where representable, an audible component above15kHz. No input
        // normalization/filtering is used for the raw-history/output oracle.
        const std::size_t frames=std::size_t(std::ceil(rate*.05));
        std::vector<std::array<float,2>> input(frames);
        const double high=std::min(18000.,rate*.4);
        for(std::size_t n=0;n<frames;++n){
            const double p=2.*Pi*double(n)/rate;
            input[n]={float(.02*std::sin(20.*p)+.015*std::sin(high*p)+.12*std::sin(220.*p)),
                float(.016*std::cos(20.*p)-.011*std::sin(high*p)+.10*std::cos(220.*p)+.02*std::sin(660.*p))};
        }
        auto e=std::make_unique<RealtimeEngine>();RealtimeSettings settings;
        settings.analysisReference=policy;settings.adaptivePitchAnalysis=true;
        settings.minimumPitchWindowPeriods=1.;
        settings.cycleTransformMode=CycleTransformMode::adaptiveSourceOversampled;
        settings.initializePitchFromFirstEstimate=true;settings.invalidateModelOnUnvoiced=true;
        e->prepare(float(rate),settings);Controls controls;
        controls.pitch=controls.formant=double(semitones);controls.gain=controls.mix=1.;controls.drive=0.;controls.bypass=false;
        e->reset(controls);
        bool raw=true,finite=true,identity=true,zeroQueue=true;double periodicPeak=0.;
        for(std::size_t n=0;n<frames;++n){
            float left=0,right=0;e->tick(input[n][0],input[n][1],left,right,controls);
            raw=raw&&rawWindow(*e,0,1,input,n)&&rawWindow(*e,1,1,input,n);
            finite=finite&&std::isfinite(left)&&std::isfinite(right);
            periodicPeak=std::max({periodicPeak,std::abs(double(e->stems().periodicL)),std::abs(double(e->stems().periodicR))});
            if(semitones==0)identity=identity&&same(left,input[n][0])&&same(right,input[n][1]);
            zeroQueue=zeroQueue&&e->latencySamples()==0;
        }
        raw=raw&&rawWindow(*e,0,std::min<std::size_t>(frames,128),input,frames-1)
            &&rawWindow(*e,1,std::min<std::size_t>(frames,128),input,frames-1);
        const auto beforeReset=e->observation();
        const bool shifted=semitones==0||(beforeReset.modelUpdates>0&&periodicPeak>1.e-6);
        const bool monoUnused=e->pitchHighpass_.z1==0.&&e->pitchHighpass_.z2==0.&&e->pitchLowpass_.z1==0.&&e->pitchLowpass_.z2==0.;
        bool stereoUnused=true;
        for(std::size_t channel=0;channel<2;++channel)
            stereoUnused=stereoUnused&&e->referenceHighpass_[channel].z1==0.&&e->referenceHighpass_[channel].z2==0.
                &&e->referenceLowpass_[channel].z1==0.&&e->referenceLowpass_[channel].z2==0.;
        const bool onePolicy=policy==VoiceAnalysisReferencePolicy::legacyMid?(!monoUnused&&stereoUnused):(monoUnused&&!stereoUnused);
        // Prepared control reset must clear both analysis policies' existing
        // filter state and raw samples. No additional section is introduced.
        e->reset(controls);bool reset=filtersReset(*e)&&silentRaw(*e)&&e->observation().samples==0;
        bool silence=true;
        for(int n=0;n<128;++n){float left=1,right=1;e->tick(0.f,0.f,left,right,controls);silence=silence&&left==0.f&&right==0.f;}
        e->reset(controls);float firstLeft=0,firstRight=0;
        e->tick(input[0][0],input[0][1],firstLeft,firstRight,controls);
        const bool restartCurrent=semitones!=0||(same(firstLeft,input[0][0])&&same(firstRight,input[0][1]));
        const bool safe=!beforeReset.futureReadAttempts&&!beforeReset.staleReadAttempts&&!beforeReset.filterFailures&&!beforeReset.modelFailures;
        const bool passed=raw&&finite&&identity&&zeroQueue&&reset&&silence&&restartCurrent&&safe&&shifted&&onePolicy;
        std::printf("{\"rate\":%d,\"policy\":\"%s\",\"pitch_formant_semitones\":%d,\"frames\":%zu,\"raw_fullband_bits_exact\":%s,\"identity_current_output_exact\":%s,\"identity_applicable\":%s,\"zero_output_queue\":%s,\"reset_clears_filters_history\":%s,\"reset_silence_exact\":%s,\"restart_current_sample\":%s,\"finite_safe\":%s,\"nonidentity_model_exercised\":%s,\"active_analysis_policy_only\":%s,\"periodic_peak\":%.17g,\"passed\":%s}",
            rate,policy==VoiceAnalysisReferencePolicy::legacyMid?"legacyMid":"stableEnergyChannel",semitones,frames,
            raw?"true":"false",identity?"true":"false",semitones==0?"true":"false",zeroQueue?"true":"false",
            reset?"true":"false",silence?"true":"false",restartCurrent?"true":"false",finite&&safe?"true":"false",shifted?"true":"false",onePolicy?"true":"false",periodicPeak,passed?"true":"false");
        return passed;
    }
};
}

int main() {
    bool passed=true;bool comma=false;
    std::printf("{\"schema\":\"voxshift-actual-analysis-band-probe-v1\",\"response\":[");
    for(int rate:{8000,44100,48000,96000,192000}){if(comma)std::putchar(',');comma=true;passed=vox::RealtimeEngineTestAccess::response(rate)&&passed;}
    std::printf("],\"transport\":[");comma=false;
    for(int rate:{8000,44100,48000,96000,192000})
        for(auto policy:{vox::VoiceAnalysisReferencePolicy::legacyMid,vox::VoiceAnalysisReferencePolicy::stableEnergyChannel})
            for(int semitones:{0,-12,12}){if(comma)std::putchar(',');comma=true;passed=vox::RealtimeEngineTestAccess::transport(rate,policy,semitones)&&passed;}
    std::printf("],\"passed\":%s}\n",passed?"true":"false");
    return passed?0:1;
}
