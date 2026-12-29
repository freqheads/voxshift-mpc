// VoxShift automatic-correction policy. SPDX-License-Identifier: MIT
#pragma once
#ifndef VOXSHIFT_PITCH_GUARD_PROFILE
// Qualification compares all profiles before changing the released default.
#define VOXSHIFT_PITCH_GUARD_PROFILE 0
#endif
#if VOXSHIFT_PITCH_GUARD_PROFILE < 0 || VOXSHIFT_PITCH_GUARD_PROFILE > 2
#error Unsupported VOXSHIFT_PITCH_GUARD_PROFILE
#endif
#ifndef VOXSHIFT_PITCH_GUARD_VOICE_BAND
#define VOXSHIFT_PITCH_GUARD_VOICE_BAND 1
#endif
#if VOXSHIFT_PITCH_GUARD_VOICE_BAND != 0 && VOXSHIFT_PITCH_GUARD_VOICE_BAND != 1
#error Unsupported VOXSHIFT_PITCH_GUARD_VOICE_BAND
#endif
#include <cstdint>

namespace vox {
struct PitchCorrectionDiagnostics {
    int profile=VOXSHIFT_PITCH_GUARD_PROFILE,analysisStride=0,estimateCadence=0,windowSamples=0,frameLookbackSamples=0;
    double analysisRate=0,analysisFilterDelaySamples=0;
    std::uint64_t inputSamples=0,analysisSamples=0,estimateUpdates=0,noveltyEvents=0,innovationEvents=0,acceptedPitches=0,frameDecisionSample=0;
    float observedHz=0,confidence=0,trustedHz=0,pendingHz=0,noveltyRatio=0,guardWeight=0;
    float appliedHz=0,appliedMidi=0,targetMidi=0,appliedWeight=0,targetCorrectionSt=0,appliedCorrectionSt=0;
    bool trackerReady=false,trackerVoiced=false,trusted=false,unstable=true,frameTrusted=false;
    bool voiceBandEnabled=VOXSHIFT_PITCH_GUARD_VOICE_BAND!=0,correctionAvailable=false;
    // Estimated comparison-pair center clocks; not a phase/group-delay proof.
    double observedEvidenceSample=0,trustedEvidenceSample=0,appliedEvidenceSample=0,controlAgeSamples=0;
    int frameCenterLookbackSamples=0;
    std::uint64_t frameWeightDecisionSample=0;
};
}

#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
#include <dsp_lab/runtime_pitch.hpp>
#include <dsp_lab/runtime_fir.hpp>
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <vector>

namespace vox {
// Analysis/control only. Audio never passes through these filters or histories.
// Coefficients, trust/novelty thresholds and note laws are VoxShift policy;
// shared FIR, YIN, biquad, smoothing and fractional-history mechanisms stay in
// DSP Lab. prepare allocates; push/frame/reset do not allocate or notify a host.
class PitchCorrectionGuard {
    static constexpr double Pi=3.1415926535897932384626433832795;
    static constexpr int DecisionHistory=2048,Cadence=16,Window=256;
    struct Section {
        double b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
        double tick(double x)noexcept{
            return dsp_lab::runtime::biquadTransposed(x,b0,b1,b2,a1,a2,z1,z2,1.e-28);
        }
        void reset()noexcept{z1=z2=0;}
    };
    struct Decision {
        float rawMidi=0,trustedMidi=0,quantizedTarget=0,rawWeight=0,guardWeight=0;
        double rawEvidenceSample=0,trustedEvidenceSample=0;
        bool rawValid=false,trustedValid=false,stable=false;
        std::uint64_t sample=0;
    };
    dsp_lab::runtime::RollingYin tracker_;
    dsp_lab::runtime::FirF64 antiAlias_;
    dsp_lab::runtime::DelayLine<double> periodHistory_{0.};
    Section highpass_,lowpass_;
    std::array<double,8> decimatorInput_{};
    std::array<Decision,DecisionHistory> decisions_{};
    PitchCorrectionDiagnostics diagnostics_{};
    double sampleRate_=48000,analysisRate_=24000;
    double fastCoefficient_=0,slowCoefficient_=0,residualCoefficient_=0;
    double dropCoefficient_=0,riseCoefficient_=0,noteCoefficient_=0;
    double fastEnergy_=0,slowEnergy_=0,residualEnergy_=0,referenceEnergy_=0;
    double noveltyRatio_=0,rawMidi_=0,trustedMidi_=0,pendingMidi_=0,quantizedTarget_=0;
    double rawEvidenceSample_=0,trustedEvidenceSample_=0,pendingEvidenceSample_=0;
    double previousObservationMidi_=0,previousObservationSample_=0,noteVelocity_=0,velocityCoefficient_=0;
    double rawWeight_=0,guardWeight_=0;
    int stride_=2,decimatorPosition_=0,pendingCount_=0,alertHold_=0,advisoryWarmup_=0;
    int pendingMinimumSamples_=240;
    std::uint64_t pendingStartSample_=0;
    bool rawValid_=false,hasTrusted_=false,stable_=false,noveltyActive_=false;
    bool hasPreviousObservation_=false;

    static double hzToMidi(double hz)noexcept{return 69.+12.*std::log2(hz/440.);}
    static double midiToHz(double midi)noexcept{return 440.*std::exp2((midi-69.)/12.);}
    static double coefficient(double seconds,double rate)noexcept{return 1.-std::exp(-1./(seconds*rate));}
    static Section designSection(double rate,double frequency,bool highpass){
        const double omega=2.*Pi*frequency/rate,c=std::cos(omega),alpha=std::sin(omega)/std::sqrt(2.);
        const double inverse=1./(1.+alpha);
        Section s;
        if(highpass){s.b0=(1.+c)*.5*inverse;s.b1=-(1.+c)*inverse;s.b2=s.b0;}
        else{s.b0=(1.-c)*.5*inverse;s.b1=(1.-c)*inverse;s.b2=s.b0;}
        s.a1=-2.*c*inverse;s.a2=(1.-alpha)*inverse;return s;
    }
    void markNovelty()noexcept{
        if(noveltyActive_)return;
        ++diagnostics_.noveltyEvents;
        noveltyActive_=true;stable_=false;pendingCount_=0;
        alertHold_=std::max(alertHold_,int(std::ceil(.004*sampleRate_)));
    }
    void observe(const dsp_lab::runtime::RollingYinResult& result)noexcept{
        ++diagnostics_.estimateUpdates;
        diagnostics_.trackerReady=result.ready;diagnostics_.trackerVoiced=result.voiced;
        diagnostics_.observedHz=float(result.frequencyHz);diagnostics_.confidence=float(result.confidence);
        const bool valid=result.ready&&result.voiced&&std::isfinite(result.frequencyHz)&&result.frequencyHz>=65.&&result.frequencyHz<=1000.;
        if(!valid){rawValid_=false;stable_=false;pendingCount_=0;diagnostics_.pendingHz=0;hasPreviousObservation_=false;noteVelocity_=0;return;}
        const double note=hzToMidi(result.frequencyHz);
        // D_tau compares newest W samples with a tau-older window. Its
        // comparison-pair midpoint is W/2+tau/2 behind the analysis endpoint.
        // This is an explicit source-time model, not a fitted acoustic delay.
        const double evidence=double(diagnostics_.inputSamples)-diagnostics_.analysisFilterDelaySamples-
            stride_*.5*(Window-1+result.periodSamples);
        diagnostics_.observedEvidenceSample=evidence;
        rawEvidenceSample_=rawValid_?dsp_lab::runtime::smooth(rawEvidenceSample_,evidence,noteCoefficient_):evidence;
        rawMidi_=rawValid_?dsp_lab::runtime::smooth(rawMidi_,note,noteCoefficient_):note;
        rawValid_=true;
#if VOXSHIFT_PITCH_GUARD_PROFILE == 1
        return; // Estimator/smoothing control: no trust or advisory policy.
#else
        if(hasPreviousObservation_&&evidence>previousObservationSample_){
            const double velocity=std::clamp((note-previousObservationMidi_)/(evidence-previousObservationSample_),
                                            -48./sampleRate_,48./sampleRate_);
            noteVelocity_=dsp_lab::runtime::smooth(noteVelocity_,velocity,velocityCoefficient_);
        }
        previousObservationMidi_=note;previousObservationSample_=evidence;hasPreviousObservation_=true;
        const double innovation=hasTrusted_?std::abs(note-trustedMidi_):0.;
        if(stable_&&innovation>.75){
            ++diagnostics_.innovationEvents;stable_=false;pendingCount_=0;
            alertHold_=std::max(alertHold_,int(std::ceil(.004*sampleRate_)));
        }
        if(stable_&&!noveltyActive_&&result.confidence>=.88&&innovation<=.75){
            trustedMidi_=dsp_lab::runtime::smooth(trustedMidi_,note,noteCoefficient_);
            trustedEvidenceSample_=dsp_lab::runtime::smooth(trustedEvidenceSample_,evidence,noteCoefficient_);
            if(std::abs(trustedMidi_-quantizedTarget_)>.6)quantizedTarget_=std::round(trustedMidi_);
            pendingCount_=0;diagnostics_.pendingHz=0;
        }else{
            stable_=false;
            if(result.confidence<.93||alertHold_>0||
                (noveltyActive_&&hasTrusted_&&innovation<.75&&noveltyRatio_>.12)){
                pendingCount_=0;diagnostics_.pendingHz=0;return;
            }
            if(pendingCount_&&std::abs(note-pendingMidi_)<=.25){
                pendingMidi_+=(note-pendingMidi_)/double(++pendingCount_);
                pendingEvidenceSample_+=(evidence-pendingEvidenceSample_)/double(pendingCount_);
            }else{
                pendingMidi_=note;pendingEvidenceSample_=evidence;pendingCount_=1;
                pendingStartSample_=diagnostics_.inputSamples;
            }
            diagnostics_.pendingHz=float(midiToHz(pendingMidi_));
            // A new pitch family needs time, not just adjacent estimates of
            // one contaminated window. Brief uncertainty on an established,
            // nearby pitch can instead resume its original three-update gate.
            const bool needsPersistence=!hasTrusted_||innovation>.75;
            if(pendingCount_>=3&&(!needsPersistence||
                diagnostics_.inputSamples-pendingStartSample_>=std::uint64_t(pendingMinimumSamples_))){
                trustedMidi_=pendingMidi_;quantizedTarget_=std::round(trustedMidi_);
                trustedEvidenceSample_=pendingEvidenceSample_;
                hasTrusted_=stable_=true;noveltyActive_=false;pendingCount_=0;
                advisoryWarmup_=int(std::ceil(.003*sampleRate_));
                residualEnergy_=referenceEnergy_=0.;
                ++diagnostics_.acceptedPitches;diagnostics_.pendingHz=0;
            }
        }
        if(hasTrusted_){
            diagnostics_.trustedHz=float(midiToHz(trustedMidi_));
            diagnostics_.trustedEvidenceSample=trustedEvidenceSample_;
        }
#endif
    }

  public:
    void prepare(double sampleRate){
        sampleRate_=std::clamp(sampleRate,8000.,192000.);
        // The common44.1/48/88.2/96/176.4/192k rates become22.05/24k.
        // Lower/unusual rates retain their available bandwidth; stride<=8.
        stride_=std::clamp(int(std::floor(sampleRate_/22050.)),1,8);
        analysisRate_=sampleRate_/stride_;
        highpass_=designSection(sampleRate_,80.,true);
        lowpass_=designSection(sampleRate_,std::min(10000.,.475*sampleRate_),false);
        if(stride_>1){
            // Sound-specific bounded anti-alias design: Blackman-windowed sinc,
            // unity DC, passband endpoint10k, stopband endpoint analysis Nyquist.
            // Unlike optional voice shaping, this stage cannot be switched off.
            const int taps=128*stride_+1,center=(taps-1)/2;
            const double cutoff=.5*(10000.+analysisRate_*.5),normalized=cutoff/sampleRate_;
            std::vector<double> coefficients(std::size_t(taps),0.);
            double total=0;
            for(int i=0;i<taps;++i){
                const int distance=i-center;
                const double sinc=distance?std::sin(2.*Pi*normalized*distance)/(Pi*distance):2.*normalized;
                const double phase=2.*Pi*i/(taps-1),window=.42-.5*std::cos(phase)+.08*std::cos(2.*phase);
                coefficients[std::size_t(i)]=sinc*window;total+=sinc*window;
            }
            for(auto& value:coefficients)value/=total;
            antiAlias_.configure(coefficients,std::size_t(stride_),unsigned(stride_));
        }
        dsp_lab::runtime::RollingYinConfig config;
        config.sampleRate=analysisRate_;config.minHz=65.;config.maxHz=1000.;
        config.windowSamples=Window;config.threshold=.15;config.silenceRms=1.e-5;config.estimateCadence=Cadence;
        tracker_.prepare(config);
        periodHistory_.prepare(std::size_t(std::ceil(sampleRate_/65.))+8);
        fastCoefficient_=coefficient(.00035,sampleRate_);slowCoefficient_=coefficient(.008,sampleRate_);
        residualCoefficient_=coefficient(.0005,sampleRate_);
        dropCoefficient_=coefficient(.0005,sampleRate_);riseCoefficient_=coefficient(.003,sampleRate_);
        noteCoefficient_=1.-std::exp(-Cadence/(.002*analysisRate_));
        velocityCoefficient_=1.-std::exp(-Cadence/(.010*analysisRate_));
        pendingMinimumSamples_=std::max(1,int(std::ceil(.005*sampleRate_)));
        reset();
    }
    void reset()noexcept{
        tracker_.reset();antiAlias_.reset();periodHistory_.reset();highpass_.reset();lowpass_.reset();
        decimatorInput_.fill(0);decisions_.fill(Decision{});
        fastEnergy_=slowEnergy_=residualEnergy_=referenceEnergy_=noveltyRatio_=0;
        rawMidi_=trustedMidi_=pendingMidi_=quantizedTarget_=rawWeight_=guardWeight_=0;
        rawEvidenceSample_=trustedEvidenceSample_=pendingEvidenceSample_=0;
        previousObservationMidi_=previousObservationSample_=noteVelocity_=0;
        decimatorPosition_=pendingCount_=alertHold_=advisoryWarmup_=0;
        pendingStartSample_=0;
        rawValid_=hasTrusted_=stable_=noveltyActive_=false;
        hasPreviousObservation_=false;
        diagnostics_={};diagnostics_.analysisStride=stride_;diagnostics_.analysisRate=analysisRate_;
        diagnostics_.estimateCadence=Cadence;diagnostics_.windowSamples=Window;
        // FIR linear-phase delay plus phase-zero decimator delivery age only;
        // optional biquad phase is frequency-dependent and not included here.
        diagnostics_.analysisFilterDelaySamples=stride_>1?64*stride_+(stride_-1):0;
    }
    void push(float mono)noexcept{
        const double input=std::isfinite(mono)?double(mono):0.;
        double band=input;
#if VOXSHIFT_PITCH_GUARD_VOICE_BAND
        band=lowpass_.tick(highpass_.tick(band));
#endif
        ++diagnostics_.inputSamples;
#if VOXSHIFT_PITCH_GUARD_PROFILE == 2
        if(alertHold_>0)--alertHold_;
        if(advisoryWarmup_>0)--advisoryWarmup_;
        const double square=band*band;
        fastEnergy_=dsp_lab::runtime::smooth(fastEnergy_,square,fastCoefficient_);
        slowEnergy_=dsp_lab::runtime::smooth(slowEnergy_,square,slowCoefficient_);
        if(hasTrusted_){
            // Compare the preceding cycle at its midpoint. A gradual pitch
            // slope naturally makes that period differ from the older YIN
            // estimate; extrapolate only this advisory, never the audio target.
            double period=sampleRate_/midiToHz(trustedMidi_);
            const double midpoint=double(diagnostics_.inputSamples)-.5*period;
            const double forecast=std::clamp(noteVelocity_*(midpoint-trustedEvidenceSample_),-1.,1.);
            period=sampleRate_/midiToHz(trustedMidi_+forecast);
            if(diagnostics_.inputSamples>std::uint64_t(std::ceil(period))+2){
                const double previous=periodHistory_.read(period),error=band-previous;
                residualEnergy_=dsp_lab::runtime::smooth(residualEnergy_,error*error,residualCoefficient_);
                referenceEnergy_=dsp_lab::runtime::smooth(referenceEnergy_,square+previous*previous,residualCoefficient_);
                noveltyRatio_=residualEnergy_/(referenceEnergy_+1.e-12);
                const bool rise=slowEnergy_>1.e-8&&fastEnergy_>8.*slowEnergy_;
                // A glottal pulse can have a large crest factor every period.
                // Energy alone is not novelty when the waveform still repeats.
                if(advisoryWarmup_==0&&referenceEnergy_>1.e-8&&
                    (noveltyRatio_>.4||(rise&&noveltyRatio_>.12)))markNovelty();
                if(noveltyActive_&&alertHold_==0&&noveltyRatio_<.12)noveltyActive_=false;
            }
        }
        periodHistory_.write(band);
#endif
        double analysis=band;bool delivered=stride_==1;
        if(stride_>1){
            decimatorInput_[std::size_t(decimatorPosition_++)]=band;
            if(decimatorPosition_==stride_){
                decimatorPosition_=0;
                delivered=antiAlias_.process(decimatorInput_.data(),&analysis,std::size_t(stride_));
            }
        }
        if(delivered){
            ++diagnostics_.analysisSamples;
            const auto estimate=tracker_.push(analysis);
            diagnostics_.trackerReady=estimate.ready;
            if(estimate.updated)observe(estimate);
        }
#if VOXSHIFT_PITCH_GUARD_PROFILE == 2
        if(fastEnergy_<1.e-10&&slowEnergy_<1.e-10){stable_=false;pendingCount_=0;}
#endif
        rawWeight_=dsp_lab::runtime::smooth(rawWeight_,rawValid_?1.:0.,rawValid_?riseCoefficient_:dropCoefficient_);
        guardWeight_=dsp_lab::runtime::smooth(guardWeight_,stable_?1.:0.,stable_?riseCoefficient_:dropCoefficient_);
        diagnostics_.trusted=stable_;diagnostics_.unstable=!stable_;
        diagnostics_.guardWeight=float(guardWeight_);diagnostics_.noveltyRatio=float(noveltyRatio_);
        Decision decision;
        decision.rawMidi=float(rawMidi_);decision.trustedMidi=float(trustedMidi_);decision.quantizedTarget=float(quantizedTarget_);
        decision.rawEvidenceSample=rawEvidenceSample_;decision.trustedEvidenceSample=trustedEvidenceSample_;
        decision.rawWeight=float(rawWeight_);decision.guardWeight=float(guardWeight_);
        decision.rawValid=rawValid_;decision.trustedValid=hasTrusted_;decision.stable=stable_;
        decision.sample=diagnostics_.inputSamples;
        decisions_[std::size_t((decision.sample-1)%DecisionHistory)]=decision;
    }
    float frameCorrection(int mode,int lookbackSamples)noexcept{
        diagnostics_.correctionAvailable=true;diagnostics_.frameCenterLookbackSamples=lookbackSamples;
        diagnostics_.frameLookbackSamples=0;diagnostics_.frameWeightDecisionSample=0;
        diagnostics_.appliedEvidenceSample=diagnostics_.controlAgeSamples=0;
        diagnostics_.frameDecisionSample=0;diagnostics_.frameTrusted=false;
        diagnostics_.appliedHz=diagnostics_.appliedMidi=diagnostics_.targetMidi=0;
        diagnostics_.appliedWeight=diagnostics_.targetCorrectionSt=diagnostics_.appliedCorrectionSt=0;
        if(mode<=0||lookbackSamples<0||lookbackSamples>=DecisionHistory||diagnostics_.inputSamples<=std::uint64_t(lookbackSamples))return 0;
        const auto center=diagnostics_.inputSamples-std::uint64_t(lookbackSamples);
        const Decision* selected=nullptr;
        for(int age=0;age<DecisionHistory&&std::uint64_t(age)<diagnostics_.inputSamples;++age){
            const auto wanted=diagnostics_.inputSamples-std::uint64_t(age);
            const auto& candidate=decisions_[std::size_t((wanted-1)%DecisionHistory)];
#if VOXSHIFT_PITCH_GUARD_PROFILE == 1
            const double evidence=candidate.rawEvidenceSample;
#else
            const double evidence=candidate.trustedEvidenceSample;
#endif
            if(candidate.sample==wanted&&evidence>0&&evidence<=double(center)){
                selected=&candidate;diagnostics_.frameLookbackSamples=age;break;
            }
        }
        if(!selected)return 0;
        const auto& decision=*selected;
        diagnostics_.frameDecisionSample=decision.sample;
#if VOXSHIFT_PITCH_GUARD_PROFILE == 1
        const bool valid=decision.rawValid;
        const float note=decision.rawMidi,weight=decision.rawWeight;
        const float target=mode==1?std::round(note):60.f;
        diagnostics_.appliedEvidenceSample=decision.rawEvidenceSample;
        diagnostics_.frameTrusted=valid;
#else
        const bool valid=decision.trustedValid;
        const auto& centerDecision=decisions_[std::size_t((center-1)%DecisionHistory)];
        if(centerDecision.sample!=center)return 0;
        const float note=decision.trustedMidi,weight=centerDecision.guardWeight;
        const float target=mode==1?decision.quantizedTarget:60.f;
        diagnostics_.frameWeightDecisionSample=center;
        diagnostics_.appliedEvidenceSample=decision.trustedEvidenceSample;
        diagnostics_.frameTrusted=decision.stable&&centerDecision.stable;
#endif
        if(!valid)return 0;
        diagnostics_.controlAgeSamples=double(diagnostics_.inputSamples)-diagnostics_.appliedEvidenceSample;
        diagnostics_.appliedMidi=note;diagnostics_.targetMidi=target;
        diagnostics_.appliedHz=float(midiToHz(note));diagnostics_.appliedWeight=weight;
        diagnostics_.targetCorrectionSt=target-note;
        diagnostics_.appliedCorrectionSt=(target-note)*weight;
        return diagnostics_.appliedCorrectionSt;
    }
    PitchCorrectionDiagnostics diagnostics()const noexcept{return diagnostics_;}
};
}
#endif
