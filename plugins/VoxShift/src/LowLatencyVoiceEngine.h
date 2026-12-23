// VoxShift causal cycle-spectrum research composition. SPDX-License-Identifier: MIT
#pragma once
#include "VoiceEngine.h" // Controls only; no legacy Engine is constructed.
#include <dsp_lab/runtime_pitch.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include <dsp_lab/runtime_fft.hpp>
#include <dsp_lab/runtime_resampling.hpp>
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include <array>
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstdint>

namespace vox {
struct RealtimeStems {
    // Current output time, with no output ring. Wet stems precede Drive, Mix,
    // Output andBypass. Their sum is wet; output is the actual final signal.
    float periodicL=0,periodicR=0,innovationL=0,innovationR=0;
    float wetL=0,wetR=0,dryL=0,dryR=0,outputL=0,outputR=0;
};
struct RealtimeObservation {
    std::uint64_t samples=0,modelUpdates=0,modelFailures=0,pitchUpdates=0;
    std::uint64_t voicedSamples=0,unmodelledSamples=0,templateUpdates=0;
    std::uint64_t futureReadAttempts=0,staleReadAttempts=0,filterFailures=0;
    // LPC fields remain present for the detached development observer. R3 has
    // no LPC model, so order/window/alpha/warp and prediction errors are zero.
    double sourceHz=0,confidence=0,pitchRatio=1,formantRatio=1,warp=0,analysisAlpha=0;
    double templateAgeSamples=0,maximumTemplateAgeSamples=0,coefficientAgeSamples=0;
    double analysisWindowEvidenceAgeSamples=0;
    double periodicExcitationL=0,periodicExcitationR=0,innovationExcitationL=0,innovationExcitationR=0;
    double analysisModelErrorL=0,analysisModelErrorR=0,modelGainL=1,modelGainR=1;
    std::uint64_t tableGeneration=0,targetTableUpdates=0;
    double sourceTableAgeSamples=0,targetTableAgeSamples=0,controlTableAgeSamples=0;
    double sourceSupportOldestAgeSamples=0,sourceSupportNewestAgeSamples=0,tableBlendWeight=1;
    bool pitchReady=false,voiced=false,modelValid=false,templateValid=false;
    int latencySamples=0,modelOrder=0,modelWindow=0,pitchWindow=512,phaseTableSize=2048;
};

// R4 is VOICED feasibility, not a qualified Studio replacement. There is no
// audio/output queue. Past-cycle FFTs model waveform material; they
// are not an STFT audio queue. Current innovation is deliberately full-band and
// currently unshifted: unvoiced Formant still needs an independently qualified
// causal policy before this renderer can be promoted. Innovation-only response
// cannot demonstrate successfully transformed low-latency wet audio.
class RealtimeEngine {
    static constexpr int Delay=0,Size=2048,Bins=Size/2+1,RetuneCadence=64;
    static constexpr int HistoryGuard=34;
    static constexpr double SignificantAmplitude=.001;
    using Complex=std::complex<double>;
    using Spectrum=std::array<Complex,Size>;
    using Sinc=dsp_lab::runtime::WindowedSincReader<double,64,1024>;
    struct Section {
        double b0=1,b1=0,b2=0,a1=0,a2=0,z1=0,z2=0;
        double tick(double x)noexcept{return dsp_lab::runtime::biquadTransposed(x,b0,b1,b2,a1,a2,z1,z2,1.e-28);}
        void reset()noexcept{z1=z2=0;}
    };
    struct ModelChannel {
        std::array<double,Size> source{},target{};
        Spectrum spectrum{};
        std::array<double,Bins> logMagnitude{};
        std::array<int,Bins> significant{};
        int significantCount=0;
        double magnitudeFloor=0;
    };
    struct Generation {
        std::array<ModelChannel,2> channel;
        double start=0,period=0,phaseOffset=0,sourceHz=0,pitchRatio=1,formantRatio=1;
        std::uint64_t captureSample=0,targetSample=0,id=0;
        int maximumHarmonic=0;
        bool valid=false;
    };
    struct Channel {
        dsp_lab::runtime::DelayLine<double> raw{0.};
        double correlation=0,reference=0,modelGain=1,dcX=0,dcY=0;
    };
    std::array<Channel,2> channels_;
    std::array<Generation,2> generations_;
    Spectrum scratch_{};
    dsp_lab::runtime::Radix2FFT<Size,double> fft_;
    Sinc reader_;
    dsp_lab::runtime::RollingYin pitchTracker_;
    Section pitchHighpass_,pitchLowpass_;
    RealtimeStems stems_{};
    RealtimeObservation observation_{};
    double rate_=48000,hz_=220,confidence_=0,inputPhase_=0,outputPhase_=0;
    double pitch_=0,formant_=0,drive_=0,mix_=1,gain_=1,bypass_=0,voicedWeight_=0;
    double controlCoefficient_=0,pitchCoefficient_=0,voicingCoefficient_=0,gainCoefficient_=0,dcPole_=0;
    std::size_t historyCapacity_=0;
    std::uint64_t clock_=0,lastCapture_=0,lastRetune_=0,nextGeneration_=0;
    int pitchWindow_=512,current_=0,previous_=1,blendPosition_=0,blendLength_=1;
    bool pitchVoiced_=false,cycleValid_=false;

    static double wrapPhase(double x)noexcept{return x-std::floor(x);}
    static double coefficient(double seconds,double rate)noexcept{return 1.-std::exp(-1./(seconds*rate));}
    static Section section(double rate,double hz,bool highpass){
        const double omega=2.*double(pi)*hz/rate,c=std::cos(omega),alpha=std::sin(omega)/std::sqrt(2.),r=1./(1.+alpha);
        Section s;
        if(highpass){s.b0=(1.+c)*.5*r;s.b1=-(1.+c)*r;s.b2=s.b0;}
        else{s.b0=(1.-c)*.5*r;s.b1=(1.-c)*r;s.b2=s.b0;}
        s.a1=-2.*c*r;s.a2=(1.-alpha)*r;return s;
    }
    double historySample(int channel,double sourceSample)noexcept{
        // All raw histories include the current sample. Shared sinc refuses
        // any tap outside real past support; no DelayLine clamping is credited.
        const double age=double(clock_)-sourceSample+1.,base=std::floor(age);
        if(base<double(Sinc::rightSupport)){++observation_.futureReadAttempts;return 0.;}
        if(base>double(historyCapacity_-Sinc::leftSupport-3)){++observation_.staleReadAttempts;return 0.;}
        double value=0;
        if(!reader_.readHistory(channels_[std::size_t(channel)].raw,historyCapacity_,age,value))
            ++observation_.filterFailures;
        return value;
    }
    static double envelopeLog(const ModelChannel& model,double harmonic)noexcept{
        // VoxShift model policy: log-linear through significant source lines;
        // constant continuation at both ends. This is not an input HF cutoff.
        if(model.significantCount<=0)return 0.;
        const auto first=model.significant[0],last=model.significant[std::size_t(model.significantCount-1)];
        if(harmonic<=first)return model.logMagnitude[std::size_t(first)];
        if(harmonic>=last)return model.logMagnitude[std::size_t(last)];
        int low=0,high=model.significantCount-1;
        while(high-low>1){const int middle=(low+high)/2;if(model.significant[std::size_t(middle)]<=harmonic)low=middle;else high=middle;}
        const int a=model.significant[std::size_t(low)],b=model.significant[std::size_t(high)];
        const double fraction=(harmonic-a)/double(b-a);
        return model.logMagnitude[std::size_t(a)]+fraction*(model.logMagnitude[std::size_t(b)]-model.logMagnitude[std::size_t(a)]);
    }
    bool tuneTarget(Generation& generation,double P,double F)noexcept{
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];scratch_.fill(Complex{});
            scratch_[0]=model.spectrum[0];
            for(int h=1;h<=generation.maximumHarmonic;++h){
                // Q=0 below significance and outside the known source range.
                // Physical OUTPUT Nyquist is an independent hard alias bound.
                if(h*P*hz_>=rate_*.5)break;
                const double magnitude=std::abs(model.spectrum[std::size_t(h)]);
                if(magnitude<model.magnitudeFloor||!(model.magnitudeFloor>0.))continue;
                const double sourceEnvelope=std::max(std::exp(envelopeLog(model,h)),model.magnitudeFloor);
                const double targetEnvelope=std::exp(envelopeLog(model,h*P/F));
                const Complex value=(model.spectrum[std::size_t(h)]/sourceEnvelope)*targetEnvelope;
                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;
                scratch_[std::size_t(h)]=value;scratch_[std::size_t(Size-h)]=std::conj(value);
            }
            fft_.run(scratch_,true);
            for(int i=0;i<Size;++i){
                const double value=scratch_[std::size_t(i)].real();
                if(!std::isfinite(value)||std::abs(value)>64.)return false;
                model.target[std::size_t(i)]=value;
            }
            ++observation_.targetTableUpdates;
        }
        generation.pitchRatio=P;generation.formantRatio=F;generation.targetSample=clock_;return true;
    }
    bool captureCycle(double P,double F)noexcept{
        const double period=rate_/hz_;
        // Include ALL sinc support in the valid-written-history requirement.
        if(clock_<=std::uint64_t(std::ceil(period))+HistoryGuard+Sinc::rightSupport+2)return false;
        const int next=generations_[std::size_t(current_)].valid?1-current_:current_;
        auto& generation=generations_[std::size_t(next)];generation.valid=false;
        generation.start=double(clock_)-HistoryGuard-period;generation.period=period;
        generation.phaseOffset=wrapPhase((double(clock_)-generation.start)/period-inputPhase_);
        generation.captureSample=clock_;generation.sourceHz=hz_;
        generation.maximumHarmonic=std::min(Size/2-1,int(std::floor(rate_*.5/hz_)));
        while(generation.maximumHarmonic>0&&generation.maximumHarmonic*hz_>=rate_*.5)--generation.maximumHarmonic;
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];
            for(int i=0;i<Size;++i){
                const double value=historySample(channel,generation.start+period*i/Size);
                model.source[std::size_t(i)]=value;model.spectrum[std::size_t(i)]=Complex(value,0.);
            }
            // A complete, uniformly sampled phase cycle, not a Hann/STFT frame.
            // Shared forward is unnormalized; inverse is exactly scaled1/N.
            fft_.run(model.spectrum);
            double peak=0;
            for(int h=1;h<=generation.maximumHarmonic;++h)peak=std::max(peak,std::abs(model.spectrum[std::size_t(h)]));
            model.magnitudeFloor=peak*SignificantAmplitude;model.significantCount=0;
            model.logMagnitude.fill(0.);
            if(peak>1.e-12)for(int h=1;h<=generation.maximumHarmonic;++h){
                const double magnitude=std::abs(model.spectrum[std::size_t(h)]);
                if(magnitude>=model.magnitudeFloor){
                    model.logMagnitude[std::size_t(h)]=std::log(magnitude);
                    model.significant[std::size_t(model.significantCount++)]=h;
                }
            }
        }
        if(!tuneTarget(generation,P,F)){++observation_.modelFailures;return false;}
        generation.valid=true;generation.id=++nextGeneration_;
        previous_=current_;current_=next;blendPosition_=0;
        blendLength_=std::max(1,std::min(32,int(std::floor(period*.25))));
        lastCapture_=clock_;lastRetune_=clock_;cycleValid_=true;
        ++observation_.templateUpdates;observation_.modelUpdates+=2;return true;
    }
    double tableSample(const Generation& generation,int channel,double phase,bool target)noexcept{
        if(!generation.valid)return 0.;
        const auto& model=generation.channel[std::size_t(channel)];
        const auto& table=target?model.target:model.source;
        double value=0;
        if(!reader_.readPeriodic(table.data(),Size,wrapPhase(phase+generation.phaseOffset)*Size,value))
            ++observation_.filterFailures;
        return value;
    }
    double blendWeight()const noexcept{return std::min(1.,double(blendPosition_+1)/blendLength_);}
    void retuneChangedTables(double P,double F)noexcept{
        if(!cycleValid_||clock_-lastRetune_<RetuneCadence)return;
        auto& current=generations_[std::size_t(current_)];
        if(std::abs(current.pitchRatio-P)<=1.e-10&&std::abs(current.formantRatio-F)<=1.e-10)return;
        if(!tuneTarget(current,P,F))++observation_.modelFailures;
        if(previous_!=current_&&blendPosition_<blendLength_&&generations_[std::size_t(previous_)].valid)
            if(!tuneTarget(generations_[std::size_t(previous_)],P,F))++observation_.modelFailures;
        lastRetune_=clock_;
    }

  public:
    int latencySamples()const noexcept{return Delay;}
    void prepare(float sampleRate){
        rate_=std::clamp(double(sampleRate),8000.,192000.);
        pitchWindow_=std::max(64,int(std::lround(rate_*512./48000.)));
        historyCapacity_=std::size_t(std::ceil(2.*rate_/65.))+2*Sinc::rightSupport+32;
        reader_.prepare(1.,dsp_lab::runtime::SincPhaseInterpolation::linear);
        dsp_lab::runtime::RollingYinConfig config;
        config.sampleRate=rate_;config.minHz=65.;config.maxHz=1000.;config.windowSamples=std::size_t(pitchWindow_);
        config.threshold=.15;config.silenceRms=1.e-5;
        config.estimateCadence=std::size_t(std::max(1,int(std::lround(rate_/1500.))));
        pitchTracker_.prepare(config);
        pitchHighpass_=section(rate_,80.,true);pitchLowpass_=section(rate_,std::min(10000.,rate_*.475),false);
        controlCoefficient_=coefficient(.00025,rate_);pitchCoefficient_=1.-std::exp(-double(config.estimateCadence)/(.002*rate_));
        voicingCoefficient_=coefficient(.001,rate_);gainCoefficient_=coefficient(.00015,rate_);dcPole_=std::exp(-2.*double(pi)*10./rate_);
        for(auto& channel:channels_)channel.raw.prepare(historyCapacity_);
        reset();
    }
    void reset(const Controls& controls=Controls{})noexcept{
        pitchTracker_.reset();pitchHighpass_.reset();pitchLowpass_.reset();
        for(auto& channel:channels_){
            channel.raw.reset();
            channel.correlation=channel.reference=channel.dcX=channel.dcY=0;channel.modelGain=1;
        }
        // Fixed storage; reset does not allocate. No FFT or sinc table rebuild.
        for(auto& generation:generations_)generation.valid=false;
        clock_=lastCapture_=lastRetune_=nextGeneration_=0;
        current_=0;previous_=1;blendPosition_=0;blendLength_=1;
        hz_=220;confidence_=inputPhase_=outputPhase_=0;
        pitch_=controls.pitch;formant_=controls.formant+(controls.link?controls.pitch:0.);
        drive_=controls.drive;mix_=controls.mix;gain_=controls.gain;bypass_=controls.bypass?1.:0.;voicedWeight_=0;
        pitchVoiced_=cycleValid_=false;stems_={};observation_={};observation_.pitchWindow=pitchWindow_;
    }
    RealtimeStems stems()const noexcept{return stems_;}
    RealtimeObservation observation()const noexcept{return observation_;}
    void tick(float left,float right,float& outLeft,float& outRight,const Controls& controls)noexcept{
        const double input[2]={std::isfinite(left)?std::clamp(double(left),-8.,8.):0.,
                               std::isfinite(right)?std::clamp(double(right),-8.,8.):0.};
        ++observation_.samples;
        const auto estimate=pitchTracker_.push(pitchLowpass_.tick(pitchHighpass_.tick(.5*(input[0]+input[1]))));
        if(estimate.updated){
            ++observation_.pitchUpdates;confidence_=estimate.confidence;pitchVoiced_=estimate.voiced;
            if(estimate.voiced&&estimate.frequencyHz>=65.&&estimate.frequencyHz<=1000.){
                const double oldNote=69.+12.*std::log2(hz_/440.),newNote=69.+12.*std::log2(estimate.frequencyHz/440.);
                hz_=440.*std::exp2((dsp_lab::runtime::smooth(oldNote,newNote,pitchCoefficient_)-69.)/12.);
            }
        }
        pitch_=dsp_lab::runtime::smooth(pitch_,double(controls.pitch),controlCoefficient_);
        formant_=dsp_lab::runtime::smooth(formant_,double(controls.formant+(controls.link?controls.pitch:0.f)),controlCoefficient_);
        drive_=dsp_lab::runtime::smooth(drive_,double(controls.drive),controlCoefficient_);
        mix_=dsp_lab::runtime::smooth(mix_,double(controls.mix),controlCoefficient_);
        gain_=dsp_lab::runtime::smooth(gain_,double(controls.gain),controlCoefficient_);
        bypass_=dsp_lab::runtime::smooth(bypass_,controls.bypass?1.:0.,controlCoefficient_);
        double shift=pitch_;
        if(controls.mode&&pitchVoiced_){const double note=69.+12.*std::log2(hz_/440.);shift+=(controls.mode==1?std::round(note):60.)-note;}
        const double P=std::exp2(std::clamp(shift,-36.,36.)/12.),F=std::exp2(std::clamp(formant_,-12.,12.)/12.);
        const bool identityPitch=std::abs(shift)<1.e-5,identityFormant=std::abs(formant_)<1.e-5;
        for(int channel=0;channel<2;++channel)channels_[std::size_t(channel)].raw.write(input[channel]);
        inputPhase_+=hz_/rate_;outputPhase_+=std::min(.45,P*hz_/rate_);
        const bool crossing=inputPhase_>=1.;inputPhase_=wrapPhase(inputPhase_);outputPhase_=wrapPhase(outputPhase_);
        if(pitchVoiced_&&(!cycleValid_||crossing))captureCycle(P,F);
        if(cycleValid_&&clock_-lastCapture_>std::uint64_t(rate_*.1))cycleValid_=false;
        retuneChangedTables(P,F);
        const bool modelled=pitchVoiced_&&cycleValid_;
        voicedWeight_=dsp_lab::runtime::smooth(voicedWeight_,modelled?1.:0.,voicingCoefficient_);
        if(modelled)++observation_.voicedSamples;else ++observation_.unmodelledSamples;
        const auto& current=generations_[std::size_t(current_)];const auto& previous=generations_[std::size_t(previous_)];
        const double weight=blendWeight();
        for(int channel=0;channel<2;++channel){
            auto& state=channels_[std::size_t(channel)];
            const double newSource=tableSample(current,channel,inputPhase_,false),oldSource=tableSample(previous,channel,inputPhase_,false);
            const double inModel=oldSource+(newSource-oldSource)*weight;
            const double newTarget=tableSample(current,channel,outputPhase_,true),oldTarget=tableSample(previous,channel,outputPhase_,true);
            const double outModel=oldTarget+(newTarget-oldTarget)*weight;
            // Raw audio/reference, NOT whitened LPC residual. One scalar fast
            // AM estimate multiplies both coherent source and target models.
            state.correlation=dsp_lab::runtime::smooth(state.correlation,input[channel]*inModel,gainCoefficient_);
            state.reference=dsp_lab::runtime::smooth(state.reference,inModel*inModel,gainCoefficient_);
            if(state.reference>1.e-12)state.modelGain=std::clamp(state.correlation/state.reference,0.,4.);
            const double predicted=voicedWeight_*state.modelGain*inModel;
            double periodic=voicedWeight_*state.modelGain*outModel,innovation=input[channel]-predicted;
            if(!std::isfinite(periodic+innovation)||std::abs(periodic+innovation)>64.){
                ++observation_.filterFailures;periodic=0.;innovation=input[channel];
            }
            if(identityPitch&&identityFormant){periodic=0.;innovation=input[channel];}
            // Preserve the R3 transport's Float narrowing, but physically omit
            // all read/write rings. Model/filter/control histories are intact.
            const double periodicOut=float(periodic),innovationOut=float(innovation),dry=float(input[channel]);
            const double wet=periodicOut+innovationOut,driven=dsp_lab::runtime::rationalDrive(wet,drive_,.12,24.,2.);
            const double dc=dsp_lab::runtime::dcBlock(driven,state.dcX,state.dcY,dcPole_),wetDrive=wet+(dc-wet)*drive_;
            const double effect=(dry+(wetDrive-dry)*mix_)*gain_,output=effect+(dry-effect)*bypass_;
            if(channel==0){stems_.periodicL=float(periodicOut);stems_.innovationL=float(innovationOut);stems_.wetL=float(wet);stems_.dryL=float(dry);stems_.outputL=float(output);
                observation_.periodicExcitationL=periodic;observation_.innovationExcitationL=innovation;observation_.modelGainL=state.modelGain;}
            else{stems_.periodicR=float(periodicOut);stems_.innovationR=float(innovationOut);stems_.wetR=float(wet);stems_.dryR=float(dry);stems_.outputR=float(output);
                observation_.periodicExcitationR=periodic;observation_.innovationExcitationR=innovation;observation_.modelGainR=state.modelGain;}
        }
        if(blendPosition_<blendLength_)++blendPosition_;
        observation_.sourceHz=hz_;observation_.confidence=confidence_;observation_.pitchRatio=P;observation_.formantRatio=F;
        observation_.pitchReady=estimate.ready;observation_.voiced=pitchVoiced_;
        observation_.templateValid=observation_.modelValid=cycleValid_&&current.valid;
        observation_.templateAgeSamples=cycleValid_?double(clock_)-current.start:0.;
        observation_.maximumTemplateAgeSamples=std::max(observation_.maximumTemplateAgeSamples,observation_.templateAgeSamples);
        observation_.tableGeneration=current.valid?current.id:0;observation_.tableBlendWeight=weight;
        if(current.valid){
            const bool blending=previous.valid&&previous_!=current_&&weight<1.;
            const double oldestStart=blending?std::min(current.start,previous.start):current.start;
            const double newestEnd=current.start+current.period*(Size-1.)/Size;
            // Integer raw-support ages, rather than only nominal sinc centers.
            // DelayLine ages include the written-current convention's extra1.
            observation_.sourceSupportOldestAgeSamples=std::floor(double(clock_)-oldestStart+1.)+Sinc::rightSupport-1.;
            observation_.sourceSupportNewestAgeSamples=std::floor(double(clock_)-newestEnd+1.)-Sinc::leftSupport-1.;
            observation_.sourceTableAgeSamples=double(clock_-current.captureSample);
            observation_.targetTableAgeSamples=double(clock_-(blending?std::min(current.targetSample,previous.targetSample):current.targetSample));
            observation_.controlTableAgeSamples=observation_.targetTableAgeSamples;
            observation_.coefficientAgeSamples=observation_.targetTableAgeSamples;
            observation_.analysisWindowEvidenceAgeSamples=observation_.sourceSupportOldestAgeSamples;
        }
        outLeft=stems_.outputL;outRight=stems_.outputR;++clock_;
    }
};
}
