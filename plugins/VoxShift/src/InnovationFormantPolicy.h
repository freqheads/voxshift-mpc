// VoxShift opt-in innovation-envelope feasibility policy. SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_delay.hpp>
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_lpc.hpp>
#ifndef VOXSHIFT_INNOVATION_BURG_ANALYSIS
#define VOXSHIFT_INNOVATION_BURG_ANALYSIS 0
#endif
#ifndef VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
#define VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE 0
#endif
#ifndef VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
#define VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING 0
#endif
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
#include <dsp_lab/runtime_lpc_conditioning.hpp>
#endif
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
#include <dsp_lab/runtime_burg_lpc.hpp>
#endif
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <stdexcept>
#include <utility>

namespace vox {

// Setup-only policy, copied by prepare(). Defaults are a 48 kHz feasibility
// point, NOT a qualified voice model at this or other supported sample rates.
// Counts remain literal samples at other rates; callers must qualify them.
struct InnovationFormantSettings {
    std::size_t windowSamples=128,order=16,hopSamples=32;
    std::size_t replaySamples=512,crossfadeSamples=32;
    double relativeDiagonalLoad=1.e-3,reflectionLimit=.98;
    double minimumAnalysisEnergy=1.e-12,maximumFilterMagnitude=64.;
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
    // U6: explicit extra pole bandwidth. Zero retains the fitted polynomial.
    // This changes the transfer; it is neither gain normalization nor a bound.
    double addedBandwidthHz=0.;
#endif
};

// Detached scalar snapshot. Failure/raw-fallback counters are outcomes, never
// successful formant transformations. A valid model is not a quality verdict.
struct InnovationFormantObservation {
    std::uint64_t samples=0,analysisAttempts=0,acceptedModels=0;
    std::uint64_t rejectedModels=0,quietModels=0,replayFailures=0;
    std::uint64_t audioFailures=0,nonfiniteInputs=0,invalidRatios=0;
    std::uint64_t rawFallbackSamples=0,neutralSamples=0,processedModelSamples=0;
    std::uint64_t generation=0,modelCaptureSample=0,modelAgeSamples=0;
    std::size_t windowSamples=0,order=0,hopSamples=0,replaySamples=0;
    std::size_t lastReplaySamples=0,crossfadeSamples=0,crossfadePosition=0;
    double sampleRate=0,analysisLowHz=0,analysisHighHz=0;
    double requestedRatio=1,heldRatio=1,lambda=0,analysisEnergy=0;
    double predictionError=0,observedResidualMse=0;
    double inputPeak=0,outputPeak=0,filterCandidatePeak=0;
    bool prepared=false,modelValid=false,blending=false;
    int latencySamples=0; // No output/audio queue. IIR phase is not bulk delay.
#if VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
    // Eligibility only: never gates audible audio or resets a held model.
    double rawWindowEnergy=0;
    std::uint64_t rawQuietModels=0;
#endif
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
    std::uint64_t conditionedModels=0,conditioningFailures=0;
    double addedBandwidthHz=0.,bandwidthPoleRadiusScale=1.;
#endif
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
    // Fitting diagnostics, including models later rejected during replay.
    std::uint64_t burgFits=0,burgFitFailures=0,burgClippedStages=0;
    std::size_t burgLastClippedStages=0;
    double burgMaximumAbsoluteRawReflection=0,burgLastInitialMeanSquare=0;
    std::array<double,dsp_lab::runtime::LpcModel::maxOrder+1> burgLastReflection{};
#endif
};

// One independent instance per innovation channel. Call tick(current full-band
// innovation, physical Formant ratio); never feed already transformed periodic
// audio here. This is A_source(z^-1)/A_source(D_lambda), using shared kernels.
// lambda=(1-F)/(1+F) gives the LOW-FREQUENCY ratio F. The exact resonance law is
// tan(w_target/2)=F*tan(w_source/2), NOT uniform frequency scaling at high Hz.
// Literal octave gates therefore remain separate from warp-law correctness.
// No normalization, limiter, pitch substitution, output queue or output LPF.
class InnovationFormantPolicy {
#if defined(VOXSHIFT_INNOVATION_TEST_ACCESS) && VOXSHIFT_INNOVATION_TEST_ACCESS
    friend struct InnovationFormantTestAccess;
#endif
    static constexpr std::size_t MaximumWindow=512,MaximumReplay=2048;
    struct Section {
        double b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
        double tick(double x)noexcept {
            return dsp_lab::runtime::biquadTransposed(x,b0,b1,b2,a1,a2,z1,z2,0.);
        }
        void reset()noexcept { z1=z2=0.; }
    };
    struct Bank {
        dsp_lab::runtime::LpcModel model{};
        dsp_lab::runtime::LpcInverse inverse{};
        dsp_lab::runtime::WarpedAllPole synthesis{};
        double ratio=1,lambda=0,residualSquares=0;
        std::uint64_t generation=0,captureSample=0,residualSamples=0;
        std::size_t replaySamples=0;
        bool valid=false;
    };
    InnovationFormantSettings settings_{};
    InnovationFormantObservation observation_{};
    dsp_lab::runtime::DelayLine<double> raw_{0.},analysis_{0.};
    std::array<double,MaximumWindow> window_{},scratch_{};
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
    dsp_lab::runtime::BurgLpcScratch<MaximumWindow> burgScratch_{};
#endif
    std::array<Bank,2> banks_{};
    Section highpass_{},lowpass_{};
    std::uint64_t historySamples_=0,nextGeneration_=0;
    std::size_t hopPosition_=0,blendPosition_=0;
    int current_=0,previous_=1;
    double rate_=48000,lastRatio_=1;
    bool prepared_=false,blending_=false;
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
    double bandwidthPoleRadiusScale_=1.;
#endif

    static Section section(double rate,double hz,bool highpass)noexcept {
        // VoxShift's analysis-only 80 Hz/10 kHz Butterworth policy. Kernel is
        // shared. These states are never placed in the audible signal path.
        constexpr double Pi=3.1415926535897932384626433832795;
        const double w=2.*Pi*hz/rate,c=std::cos(w);
        const double alpha=std::sin(w)/std::sqrt(2.),r=1./(1.+alpha);
        Section s;
        if(highpass){s.b0=(1.+c)*.5*r;s.b1=-(1.+c)*r;s.b2=s.b0;}
        else{s.b0=(1.-c)*.5*r;s.b1=(1.-c)*r;s.b2=s.b0;}
        s.a1=-2.*c*r;s.a2=(1.-alpha)*r;return s;
    }
    void invalidateBanks()noexcept {
        for(auto& bank:banks_)bank=Bank{};
        current_=0;previous_=1;blendPosition_=0;blending_=false;
        observation_.modelValid=false;observation_.blending=false;
        observation_.generation=observation_.modelCaptureSample=observation_.modelAgeSamples=0;
        observation_.heldRatio=1.;observation_.lambda=observation_.predictionError=0.;
        observation_.observedResidualMse=0.;observation_.crossfadePosition=0;
        observation_.lastReplaySamples=0;
    }
    void clearHistory()noexcept {
        raw_.reset();analysis_.reset();highpass_.reset();lowpass_.reset();
        historySamples_=0;hopPosition_=0;observation_.analysisEnergy=0.;invalidateBanks();
    }
    bool processBank(Bank& bank,double input,double& output,bool measure)noexcept {
        // The shared inverse can commit before synthesis rejects. Trial copies
        // make the PAIR transactional; no partially advanced pair is retained.
        auto inverse=bank.inverse;
        auto synthesis=bank.synthesis;
        double excitation=0.,value=0.;
        if(!inverse.process(input,bank.model,excitation)
            ||!synthesis.process(excitation,bank.model,bank.lambda,value))return false;
        observation_.filterCandidatePeak=std::max(observation_.filterCandidatePeak,std::abs(value));
        if(std::abs(value)>settings_.maximumFilterMagnitude)return false;
        bank.inverse=inverse;bank.synthesis=synthesis;output=value;
        if(measure){
            bank.residualSquares+=excitation*excitation;++bank.residualSamples;
            // A numeric diagnostic must not itself become an infinity in a
            // very long run. Restart its finite observation interval only.
            if(!std::isfinite(bank.residualSquares)){
                bank.residualSquares=excitation*excitation;bank.residualSamples=1;
            }
        }
        return true;
    }
    void attemptModel(double ratio)noexcept {
        if(historySamples_<settings_.windowSamples||blending_)return;
        ++observation_.analysisAttempts;
        double energy=0.;
        for(std::size_t i=0;i<settings_.windowSamples;++i){
            const double x=analysis_.read(double(settings_.windowSamples-i))*window_[i];
            scratch_[i]=x;energy+=x*x;
        }
        energy/=double(settings_.windowSamples);observation_.analysisEnergy=energy;
#if VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
        // U5 fits only when this same raw support is active. Analysis-only IIR
        // ringing can otherwise identify a different process over silent raw
        // input. Use the existing MSE threshold; no new audible noise gate.
        double rawEnergy=0.;
        for(std::size_t age=settings_.windowSamples;age;--age){
            const double raw=raw_.read(double(age));rawEnergy+=raw*raw;
        }
        rawEnergy/=double(settings_.windowSamples);
        observation_.rawWindowEnergy=rawEnergy;
        if(!std::isfinite(rawEnergy)||rawEnergy<settings_.minimumAnalysisEnergy){
            ++observation_.rejectedModels;++observation_.quietModels;
            ++observation_.rawQuietModels;return;
        }
#endif
        if(!std::isfinite(energy)||energy<settings_.minimumAnalysisEnergy){
            ++observation_.rejectedModels;++observation_.quietModels;return;
        }
        Bank trial;
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
        // U4 changes only identification. Burg has no diagonal-load argument;
        // the declared zero relativeDiagonalLoad is unused by this analyzer.
        dsp_lab::runtime::BurgLpcDiagnostics detail;
        ++observation_.burgFits;
        if(!dsp_lab::runtime::analyzeBurgLpc(scratch_.data(),settings_.windowSamples,
            settings_.order,settings_.reflectionLimit,burgScratch_,trial.model,&detail)){
            ++observation_.burgFitFailures;++observation_.rejectedModels;return;
        }
        observation_.burgClippedStages+=detail.clippedStages;
        observation_.burgLastClippedStages=detail.clippedStages;
        observation_.burgMaximumAbsoluteRawReflection=std::max(
            observation_.burgMaximumAbsoluteRawReflection,detail.maximumAbsoluteRawReflection);
        observation_.burgLastInitialMeanSquare=detail.initialMeanSquare;
        observation_.burgLastReflection=detail.reflection;
#else
        if(!dsp_lab::runtime::analyzeLpc(scratch_.data(),settings_.windowSamples,
            settings_.order,settings_.relativeDiagonalLoad,settings_.reflectionLimit,trial.model)){
            ++observation_.rejectedModels;return;
        }
#endif
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
        // The original Burg/fit diagnostics above deliberately describe the
        // UNCONDITIONED fit. predictionError also retains that original fit
        // diagnostic; observedResidualMse measures the actual altered model.
        if(settings_.addedBandwidthHz>0.){
            if(!dsp_lab::runtime::expandLpcBandwidth(trial.model,bandwidthPoleRadiusScale_,trial.model)){
                ++observation_.conditioningFailures;++observation_.rejectedModels;return;
            }
            ++observation_.conditionedModels;
        }
#endif
        trial.ratio=ratio;trial.lambda=(1.-ratio)/(1.+ratio);
        // Current sample is already in raw_. It is NOT replayed: both banks
        // will process it once below. Replay uses only actual retained PAST.
        const auto count=std::size_t(std::min<std::uint64_t>(historySamples_-1,settings_.replaySamples));
        for(std::size_t age=count+1;age>1;--age){
            double discarded=0.;
            if(!processBank(trial,raw_.read(double(age)),discarded,false)){
                ++observation_.rejectedModels;++observation_.replayFailures;return;
            }
        }
        trial.valid=true;trial.captureSample=observation_.samples;
        trial.generation=++nextGeneration_;trial.replaySamples=count;
        const int next=banks_[std::size_t(current_)].valid?1-current_:current_;
        // Whole-model publication after successful fit AND bounded replay.
        banks_[std::size_t(next)]=trial;previous_=current_;current_=next;
        if(previous_==current_)banks_[std::size_t(1-current_)]=Bank{};
        blendPosition_=0;blending_=true;++observation_.acceptedModels;
    }
    void observeModel()noexcept {
        const auto& bank=banks_[std::size_t(current_)];
        observation_.modelValid=bank.valid;observation_.blending=blending_;
        observation_.crossfadePosition=blendPosition_;
        if(!bank.valid)return;
        observation_.generation=bank.generation;observation_.modelCaptureSample=bank.captureSample;
        observation_.modelAgeSamples=observation_.samples-bank.captureSample;
        observation_.heldRatio=bank.ratio;observation_.lambda=bank.lambda;
        observation_.predictionError=bank.model.predictionError;
        observation_.lastReplaySamples=bank.replaySamples;
        observation_.observedResidualMse=bank.residualSamples
            ?bank.residualSquares/double(bank.residualSamples):0.;
    }

  public:
    // Only prepare allocates (shared history storage). Invalid setup settings
    // are rejected before state changes. reset retains the prepared storage.
    void prepare(double sampleRate,const InnovationFormantSettings& settings={}) {
        if(!std::isfinite(sampleRate)||sampleRate<8000.||sampleRate>192000.
            ||settings.order==0||settings.order>dsp_lab::runtime::LpcModel::maxOrder
            ||settings.windowSamples<=settings.order||settings.windowSamples>MaximumWindow
            ||settings.hopSamples==0||settings.hopSamples>MaximumWindow
            ||settings.replaySamples>MaximumReplay
            ||settings.crossfadeSamples==0||settings.crossfadeSamples>settings.hopSamples
            ||!std::isfinite(settings.relativeDiagonalLoad)||settings.relativeDiagonalLoad<0.
            ||!std::isfinite(settings.reflectionLimit)||settings.reflectionLimit<=0.||settings.reflectionLimit>=1.
            ||!std::isfinite(settings.minimumAnalysisEnergy)||settings.minimumAnalysisEnergy<=0.
            ||!std::isfinite(settings.maximumFilterMagnitude)||settings.maximumFilterMagnitude<=0.)
            throw std::invalid_argument("Invalid innovation Formant setup policy");
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
        constexpr double BandwidthPi=3.1415926535897932384626433832795;
        if(!std::isfinite(settings.addedBandwidthHz)||settings.addedBandwidthHz<0.
            ||!(std::exp(-BandwidthPi*settings.addedBandwidthHz/sampleRate)>0.))
            throw std::invalid_argument("Invalid innovation Formant extra bandwidth");
        const double radiusScale=std::exp(-BandwidthPi*settings.addedBandwidthHz/sampleRate);
#endif
        dsp_lab::runtime::DelayLine<double> raw(0.),analysis(0.);
        raw.prepare(std::max(settings.windowSamples,settings.replaySamples)+3);
        analysis.prepare(settings.windowSamples+3);
        raw_=std::move(raw);analysis_=std::move(analysis);settings_=settings;rate_=sampleRate;
        highpass_=section(rate_,80.,true);lowpass_=section(rate_,std::min(10000.,rate_*.475),false);
        constexpr double Pi=3.1415926535897932384626433832795;
        for(std::size_t i=0;i<settings_.windowSamples;++i)
            window_[i]=.5-.5*std::cos(2.*Pi*double(i)/double(settings_.windowSamples-1));
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
        bandwidthPoleRadiusScale_=radiusScale;
#endif
        prepared_=true;reset();
    }
    void reset()noexcept {
        observation_={};nextGeneration_=0;lastRatio_=1.;clearHistory();
        observation_.prepared=prepared_;observation_.sampleRate=prepared_?rate_:0.;
        observation_.windowSamples=settings_.windowSamples;observation_.order=settings_.order;
        observation_.hopSamples=settings_.hopSamples;observation_.replaySamples=settings_.replaySamples;
        observation_.crossfadeSamples=settings_.crossfadeSamples;
        observation_.analysisLowHz=prepared_?80.:0.;
        observation_.analysisHighHz=prepared_?std::min(10000.,rate_*.475):0.;
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
        observation_.addedBandwidthHz=settings_.addedBandwidthHz;
        observation_.bandwidthPoleRadiusScale=bandwidthPoleRadiusScale_;
#endif
    }
    int latencySamples()const noexcept {return 0;}
    InnovationFormantSettings settings()const noexcept {return settings_;}
    InnovationFormantObservation observation()const noexcept {return observation_;}
    dsp_lab::runtime::LpcModel model()const noexcept {return banks_[std::size_t(current_)].model;}

    float tick(float innovation,double ratio)noexcept {
        ++observation_.samples;
        if(!std::isfinite(innovation)){
            ++observation_.nonfiniteInputs;++observation_.rawFallbackSamples;
            // No contaminated analysis/history and no stale accepted metadata.
            clearHistory();return 0.f;
        }
        const double input=innovation;
        observation_.inputPeak=std::max(observation_.inputPeak,std::abs(input));
        const bool validRatio=std::isfinite(ratio)&&ratio>=.5&&ratio<=2.;
        if(validRatio)lastRatio_=ratio;else ++observation_.invalidRatios;
        observation_.requestedRatio=validRatio?ratio:1.;
        if(!prepared_){
            ++observation_.rawFallbackSamples;
            observation_.outputPeak=std::max(observation_.outputPeak,std::abs(input));return innovation;
        }
        raw_.write(input);
        const double analysis=lowpass_.tick(highpass_.tick(input));
        if(!std::isfinite(analysis)){
            ++observation_.audioFailures;++observation_.rawFallbackSamples;
            clearHistory();observation_.outputPeak=std::max(observation_.outputPeak,std::abs(input));return innovation;
        }
        analysis_.write(analysis);++historySamples_;
        if(++hopPosition_>=settings_.hopSamples){hopPosition_=0;attemptModel(lastRatio_);}
        auto& current=banks_[std::size_t(current_)];
        auto& previous=banks_[std::size_t(previous_)];
        double value=input;
        if(current.valid){
            double now=0.,old=input;
            const bool ok=processBank(current,input,now,true);
            const bool previousOk=!(blending_&&previous_!=current_&&previous.valid)
                ||processBank(previous,input,old,true);
            if(!ok||!previousOk){
                // Pair-local commits are insufficient when one bank fails:
                // invalidate BOTH banks together and resume raw until refit.
                ++observation_.audioFailures;invalidateBanks();
            }else{
                const double weight=blending_?std::min(1.,double(blendPosition_+1)/double(settings_.crossfadeSamples)):1.;
                value=old+(now-old)*weight;
                if(blending_&&++blendPosition_>=settings_.crossfadeSamples){
                    blending_=false;
                    if(previous_!=current_)banks_[std::size_t(previous_)]=Bank{};
                }
            }
        }
        observeModel();
        // Exact neutral Float routing is intentional; analysis and shadow
        // filters still advance so later activation never reuses stale input.
        if(validRatio&&ratio==1.){value=input;++observation_.neutralSamples;}
        else if(!validRatio||!observation_.modelValid){value=input;++observation_.rawFallbackSamples;}
        else ++observation_.processedModelSamples;
        observation_.outputPeak=std::max(observation_.outputPeak,std::abs(value));
        return float(value);
    }
};
} // namespace vox
