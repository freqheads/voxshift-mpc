// Original VoxShift DSP. SPDX-License-Identifier: MIT
// STFT pitch shifting, spectral-envelope compensation, identity phase locking, YIN.
#pragma once
// Research algorithms remain opt-in until reference and listening gates pass.
// 0: released envelope path; 1: minimum-phase envelope; 2: voiced waveform grains.
#ifndef VOXSHIFT_EXPERIMENTAL_FORMANT
#define VOXSHIFT_EXPERIMENTAL_FORMANT 0
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT < 0 || VOXSHIFT_EXPERIMENTAL_FORMANT > 2
#error Unsupported VOXSHIFT_EXPERIMENTAL_FORMANT
#endif
// Track A research grid: 4 epochs x 3 tapers x 3 supports x 2 kernels = 72.
// These plugin-specific switches affect model 2 only; all-zero is frozen PSOLA.
#ifndef F100_EPOCH
#define F100_EPOCH 0
#endif
#ifndef F100_TAPER
#define F100_TAPER 0
#endif
#ifndef F100_SUPPORT
#define F100_SUPPORT 0
#endif
#ifndef F100_INTERPOLATION
#define F100_INTERPOLATION 0
#endif
#if F100_EPOCH < 0 || F100_EPOCH > 3 || F100_TAPER < 0 || F100_TAPER > 2 || F100_SUPPORT < 0 || F100_SUPPORT > 2 || F100_INTERPOLATION < 0 || F100_INTERPOLATION > 1
#error Unsupported F100 grain research variant
#endif
#include <dsp_lab/runtime_fft.hpp>
#include <dsp_lab/runtime_dynamics.hpp>
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_delay.hpp>
#include "PitchCorrectionGuard.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstdint>
#include <limits>
#include <stdexcept>
namespace vox {
constexpr float pi=3.14159265358979323846f;
constexpr int N=2048,H=256,B=N/2+1;
inline float bound(float x,float a,float b){return std::max(a,std::min(b,x));}
inline float wrap(float x){return x-2*pi*std::floor((x+pi)/(2*pi));}
// The shared fixed-size plan retains the original combined FFT call boundary.
using FFT = dsp_lab::runtime::Radix2FFT<N,float>;
class Tracker {
    std::array<float,512> ring_{};
    std::array<float,256> diff_{};
    int pos_=0,decimate_=0,clock_=0,decimation_=4;
    float a_=0,b_=0,c_=0,coef_=0.5f,sr_=44100;
    void analyse(){
        // Include the 65 Hz threshold crossing and its parabolic neighbour.
        const int hi=std::min(250,int(std::ceil(sr_/(decimation_*65)))+1),lo=std::max(2,int(sr_/(decimation_*1000)));
        float energy=0;
        for(int j=0;j<256;++j){float v=ring_[(pos_+j)%512];energy+=v*v;}
        if(energy<256*1.e-8f){voiced=false;return;}
        float sum=0;diff_[0]=1;
        for(int lag=1;lag<=hi;++lag){
            float d=0;for(int j=0;j<256;++j){float e=ring_[(pos_+j)%512]-ring_[(pos_+j+lag)%512];d+=e*e;}
            sum+=d;diff_[lag]=sum>1.e-20f?d*lag/sum:1;
        }
        int best=-1;
        for(int lag=lo;lag<hi;++lag)if(diff_[lag]<0.15f){
            while(lag+1<=hi&&diff_[lag+1]<diff_[lag])++lag;
            best=lag;break;
        }
        if(best<0){voiced=false;return;}
        float delta=0;
        if(best>1&&best<hi){float d=diff_[best-1]-2*diff_[best]+diff_[best+1];
            if(std::fabs(d)>1.e-9f)delta=bound(0.5f*(diff_[best-1]-diff_[best+1])/d,-0.5f,0.5f);}
        hz=sr_/(decimation_*(best+delta));voiced=true;
    }
public:
    float hz=220;bool voiced=false;
    void prepare(float sr){sr_=sr;decimation_=std::max(1,int(sr/12000+0.5f));coef_=1-std::exp(-2*pi*1200/sr);reset();}
    void reset(){ring_.fill(0);pos_=decimate_=clock_=0;a_=b_=c_=0;hz=220;voiced=false;}
    void push(float x){
        a_+=coef_*(x-a_);b_+=coef_*(a_-b_);c_+=coef_*(b_-c_);
        if(++decimate_!=decimation_)return;
        decimate_=0;ring_[pos_]=c_;pos_=(pos_+1)%512;
        if(++clock_>=256){clock_=0;analyse();}
    }
};
struct Controls{float pitch=0,formant=0,drive=0,mix=1,gain=1;int mode=0;bool link=false,bypass=false;};
class Engine {
#if defined(VOXSHIFT_MONO_TEST_ACCESS) && VOXSHIFT_MONO_TEST_ACCESS
    friend struct MonoEngineTestAccess;
#endif
    struct Channel{
        std::array<float,N> input{},dry{};
        std::array<float,N*2> ola{};
        std::array<float,B> last{},phase{},mag{},angle{},freq{},env{},tmp{},prefix{};
        std::array<int,B> peak{};
        std::array<std::complex<float>,N> spectrum{},synth{};
        float dcX=0,dcY=0;
    };
    std::array<Channel,2> ch_{};std::array<float,N> win_{};
    std::array<float,2> immediateDcX_{},immediateDcY_{};
    FFT fft_;Tracker tracker_;
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
    PitchCorrectionGuard correctionGuard_;
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
    // Experimental voiced-only pitch-synchronous waveform grains. This is an
    // independent candidate, not a claim about the reference implementation.
    static constexpr int History=16384, Marks=64;
    struct Mark { double at=-1,period=200; };
    std::array<std::array<float,History>,2> history_{};
    std::array<std::array<Mark,Marks>,2> marks_{};
    std::array<int,2> markIndex_{},markCount_{};
    std::array<Tracker,2> grainTrackers_{};
    std::int64_t clock_=0;
    std::array<float,2> grainMix_{};
#if F100_EPOCH >= 2
    std::array<double,2> epochPhase_{};
    std::array<bool,2> epochVoiced_{};
#endif
    float historySample(int ch,double at)const{
        auto i=static_cast<std::int64_t>(std::floor(at));
#if F100_INTERPOLATION == 1
        // Four-point Catmull-Rom interpolation; reject reads without the full
        // causal stencil. No extrapolation across a ring overwrite is allowed.
        if(i<1||i+2>clock_||i-1<clock_-History+2)return 0;
        float f=static_cast<float>(at-i);
        const float a=history_[ch][(i-1)%History],b=history_[ch][i%History];
        const float c=history_[ch][(i+1)%History],d=history_[ch][(i+2)%History];
        return b+.5f*f*(c-a+f*(2*a-5*b+4*c-d+f*(3*(b-c)+d-a)));
#else
        if(i<0||i+1>clock_||i<clock_-History+2)return 0;
        float f=static_cast<float>(at-i);
        return history_[ch][i%History]*(1-f)+history_[ch][(i+1)%History]*f;
#endif
    }
    void addMark(int ch,double at,double period){
        marks_[ch][markIndex_[ch]]={at,period};markIndex_[ch]=(markIndex_[ch]+1)%Marks;
        markCount_[ch]=std::min(Marks,markCount_[ch]+1);
    }
    void pitchMarks(int ch){
        const auto& tracker=grainTrackers_[ch];
        double period=sr_/std::max(65.f,tracker.hz);
#if F100_EPOCH >= 2
        // Integrate frequency each sample. Global phase runs through unvoiced
        // gaps; onset phase restarts at each detected voiced onset. The crossing
        // time is fractional and its mark period is the instantaneous 1/f.
        const bool onset=tracker.voiced&&!epochVoiced_[ch];
        epochVoiced_[ch]=tracker.voiced;
#if F100_EPOCH == 3
        if(onset)epochPhase_[ch]=0;
#endif
        const double increment=1.0/period;
        epochPhase_[ch]+=increment;
        const bool crossed=epochPhase_[ch]>=1;
        if(crossed)epochPhase_[ch]-=1;
        if(!tracker.voiced)return;
#else
        if(!tracker.voiced)return;
#endif
        double previous=markCount_[ch]?marks_[ch][(markIndex_[ch]+Marks-1)%Marks].at:-1;
        // Never interpret overwritten ring-buffer samples as old pitch epochs.
        // Re-seed after a long unvoiced gap instead of chasing stale marks.
        if(previous>=0 && previous<clock_-History+2){
            markIndex_[ch]=0;markCount_[ch]=0;previous=-1;
        }
#if F100_EPOCH >= 2
#if F100_EPOCH == 3
        if(onset){addMark(ch,static_cast<double>(clock_),period);return;}
#else
        (void)onset;
#endif
        if(crossed){
            const double at=static_cast<double>(clock_)-epochPhase_[ch]/increment;
            if(at>=0)addMark(ch,at,period);
        }
        return;
#else
        if(previous>=0&&clock_<previous+period*1.3)return;
        double start=previous>=0?previous+period*.7:clock_-period;
        double end=previous>=0?previous+period*1.3:clock_-1;
        if(start<0||end>clock_)return;
        double bestAt=start;float best=-100;
        for(auto at=static_cast<std::int64_t>(std::ceil(start));at<=static_cast<std::int64_t>(end);++at){
            float value=history_[ch][at%History];
            if(value>best){best=value;bestAt=static_cast<double>(at);}
        }
#if F100_EPOCH == 1
        // Parabolic peak refinement and local inter-epoch period. Limit the
        // refinement to half a sample and retain the tracker's search bounds.
        const auto peak=static_cast<std::int64_t>(bestAt);
        if(peak>=1&&peak+1<=clock_&&peak-1>=clock_-History+2){
            const float a=history_[ch][(peak-1)%History],b=history_[ch][peak%History];
            const float c=history_[ch][(peak+1)%History],den=a-2*b+c;
            if(den< -1.e-9f)bestAt+=bound(.5f*(a-c)/den,-.5f,.5f);
        }
        if(previous>=0)period=std::max(period*.7,std::min(period*1.3,bestAt-previous));
#endif
        addMark(ch,bestAt,period);
#endif
    }
    float grainSample(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;
        float sum=0;
        for(int i=0;i<markCount_[ch];++i){
            const auto& mark=marks_[ch][i];
            // Half-support S is T/r (legacy), T, or T*min(r,1/r).
            // Sampling remains m+r*(t-m)+(r-1)*T (fixed phase offset 1).
#if F100_SUPPORT == 0
            double distance=delayed-mark.at,u=ratio*distance/mark.period;
#elif F100_SUPPORT == 1
            double distance=delayed-mark.at,u=distance/mark.period;
#else
            double distance=delayed-mark.at,u=distance/(mark.period*std::min(ratio,1.f/ratio));
#endif
            if(std::fabs(u)>=1)continue;
#if F100_TAPER == 2
            float w=1.f-static_cast<float>(std::fabs(u));
#else
            float w=.5f+.5f*std::cos(static_cast<float>(pi*u));
#if F100_TAPER == 1
            w*=w;
#endif
#endif
            sum+=w*historySample(ch,mark.at+ratio*distance+1.0f*(ratio-1)*mark.period);
        }
        // Constant overlap-density compensation preserves the Hann taper;
        // do not divide by instantaneous weights, which erases the pulse window.
        return sum*std::pow(ratio,0.5f);
    }
#endif
    int pos_=0,outPos_=0,hop_=0;
    float sr_=44100,coef_=0.01f,frameCoef_=0.5f,dcCoef_=0.999f;
    float pitch_=0,formant_=0,mix_=1,gain_=1,drive_=0,bypass_=0;bool first_=true;
    // Keep the established FFT/tracker/state offsets for stereo numerical
    // preservation. The validated 1/2 layout selector fits the tail padding.
    std::uint8_t processingChannels_=2;
    static float sample(const std::array<float,B>& a,float x){
        x=bound(x,0,B-1);int i=int(x);return a[i]+(a[std::min(i+1,B-1)]-a[i])*(x-i);
    }
    static void blur(const std::array<float,B>& in,std::array<float,B>& out,std::array<float,B>& prefix,int r){
        float sum=0;for(int k=0;k<B;++k){sum+=in[k];prefix[k]=sum;}
        for(int k=0;k<B;++k){int a=std::max(0,k-r),b=std::min(B-1,k+r);out[k]=(prefix[b]-(a?prefix[a-1]:0))/(b-a+1);}
    }
    // GCC's minimum-phase profile depends on the original complete frame body
    // for exact contraction behavior. Keep that numerical context intact.
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 1 && !defined(__clang__)
    void frame(const Controls& c){
        pitch_=dsp_lab::runtime::smooth(pitch_,float(c.pitch),frameCoef_);
        formant_=dsp_lab::runtime::smooth(formant_,float((c.formant+(c.link?pitch_:0))),frameCoef_);
        float shift=pitch_;
        // Robot holds MIDI 60 (middle C), then applies the Pitch offset.
#if VOXSHIFT_PITCH_GUARD_PROFILE == 0
        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):60)-note;}
#else
        if(c.mode)shift+=correctionGuard_.frameCorrection(c.mode,N/2);
#endif
        float ratio=std::pow(2.f,bound(shift,-36,36)/12),fr=std::pow(2.f,bound(formant_,-24,24)/12);
        int radius=std::max(4,std::min(60,int((tracker_.voiced?tracker_.hz:180)*N/sr_*0.7f)));
        for(unsigned channel=0;channel<processingChannels_;++channel){auto& s=ch_[channel];
            for(int j=0;j<N;++j)s.spectrum[j]={s.input[(pos_+j)%N]*win_[j],0};
            fft_.run(s.spectrum);
            for(int k=0;k<B;++k){
                s.mag[k]=std::abs(s.spectrum[k]);s.angle[k]=std::arg(s.spectrum[k]);
                float expected=2*pi*k*H/N;s.freq[k]=(expected+wrap(s.angle[k]-s.last[k]-expected))/H;s.last[k]=s.angle[k];
            }
            blur(s.mag,s.tmp,s.prefix,radius);blur(s.tmp,s.env,s.prefix,radius);
            int last=0;
            for(int k=0;k<B;++k){if(k>0&&k<B-1&&s.mag[k]>s.mag[k-1]&&s.mag[k]>=s.mag[k+1])last=k;s.peak[k]=last;}
            int next=B-1;
            for(int k=B-1;k>=0;--k){
                if(k>0&&k<B-1&&s.mag[k]>s.mag[k-1]&&s.mag[k]>=s.mag[k+1])next=k;
                if(next-k<k-s.peak[k])s.peak[k]=next;
                s.phase[k]=first_?s.angle[k]:wrap(s.phase[k]+s.freq[k]*ratio*H);
            }
            s.synth.fill({0,0});
            for(int k=1;k<B-1;++k){
                float dest=k*ratio;if(dest>=B-1)break;
                float correction=bound(sample(s.env,dest/fr)/std::max(1.e-5f,s.env[k]),0.05f,20);
                float amplitude=s.mag[k]*correction;int peak=s.peak[k];float phase=s.phase[peak]+s.angle[k]-s.angle[peak];
                std::complex<float> z(amplitude*std::cos(phase),amplitude*std::sin(phase));int j=int(dest);float f=dest-j;
                s.synth[j]+=z*(1-f);s.synth[j+1]+=z*f;
            }
            if(std::fabs(shift)<1.e-5f&&std::fabs(formant_)<1.e-5f)s.synth=s.spectrum;
            else{ s.synth[0]={s.synth[0].real(),0};s.synth[N/2]={s.synth[N/2].real(),0};for(int k=1;k<N/2;++k)s.synth[N-k]=std::conj(s.synth[k]);}
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 1
            // Complex envelope candidate: preserve the measured magnitude ratio
            // and derive its minimum-phase response by causal cepstral liftering.
            // Research only: measured regressions prevent default activation.
            if(c.mode==0 && std::fabs(shift)<1.e-5f && std::fabs(formant_)>=1.e-5f){
                for(int k=0;k<B;++k){
                    const float correction=bound(sample(s.env,k/fr)/std::max(1.e-5f,s.env[k]),0.05f,20);
                    s.synth[k]={std::log(correction),0};
                }
                for(int k=1;k<N/2;++k)s.synth[N-k]=s.synth[k];
                fft_.run(s.synth,true);
                for(int q=1;q<N/2;++q)s.synth[q]*=2;
                for(int q=N/2+1;q<N;++q)s.synth[q]={0,0};
                fft_.run(s.synth);
                for(int k=0;k<N;++k){
                    const auto response=s.synth[k];
                    s.synth[k]=s.spectrum[k]*std::polar(std::exp(bound(response.real(),-3.f,3.f)),response.imag());
                }
            }
#endif
            fft_.run(s.synth,true);
            for(int j=0;j<N;++j)s.ola[(outPos_+j)%(N*2)]+=s.synth[j].real()*win_[j]/3;
        }
        first_=false;
    }
#else
    void frame(const Controls& c){
        pitch_=dsp_lab::runtime::smooth(pitch_,float(c.pitch),frameCoef_);
        formant_=dsp_lab::runtime::smooth(formant_,float((c.formant+(c.link?pitch_:0))),frameCoef_);
        float shift=pitch_;
        // Robot holds MIDI 60 (middle C), then applies the Pitch offset.
#if VOXSHIFT_PITCH_GUARD_PROFILE == 0
        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):60)-note;}
#else
        if(c.mode)shift+=correctionGuard_.frameCorrection(c.mode,N/2);
#endif
        float ratio=std::pow(2.f,bound(shift,-36,36)/12),fr=std::pow(2.f,bound(formant_,-24,24)/12);
        int radius=std::max(4,std::min(60,int((tracker_.voiced?tracker_.hz:180)*N/sr_*0.7f)));
        const bool identity=std::fabs(shift)<1.e-5f&&std::fabs(formant_)<1.e-5f;
        for(unsigned channel=0;channel<processingChannels_;++channel){auto& s=ch_[channel];
            for(int j=0;j<N;++j)s.spectrum[j]={s.input[(pos_+j)%N]*win_[j],0};
            fft_.run(s.spectrum);
            for(int k=0;k<B;++k){
                if(!identity)s.mag[k]=std::abs(s.spectrum[k]);
                s.angle[k]=std::arg(s.spectrum[k]);
                float expected=2*pi*k*H/N;s.freq[k]=(expected+wrap(s.angle[k]-s.last[k]-expected))/H;s.last[k]=s.angle[k];
            }
            // These arrays are per-frame scratch; the next non-neutral frame
            // overwrites them before reading them. Phase/last remain live below.
            if(!identity){
                blur(s.mag,s.tmp,s.prefix,radius);blur(s.tmp,s.env,s.prefix,radius);
                int last=0;
                for(int k=0;k<B;++k){if(k>0&&k<B-1&&s.mag[k]>s.mag[k-1]&&s.mag[k]>=s.mag[k+1])last=k;s.peak[k]=last;}
            }
            int next=B-1;
            for(int k=B-1;k>=0;--k){
                if(!identity){
                    if(k>0&&k<B-1&&s.mag[k]>s.mag[k-1]&&s.mag[k]>=s.mag[k+1])next=k;
                    if(next-k<k-s.peak[k])s.peak[k]=next;
                }
                s.phase[k]=first_?s.angle[k]:wrap(s.phase[k]+s.freq[k]*ratio*H);
            }
            // Neutral synthesis would be overwritten by the original spectrum.
            // Analysis and phase history above still run for later automation.
            if(identity)s.synth=s.spectrum;
            else{
                s.synth.fill({0,0});
                for(int k=1;k<B-1;++k){
                    float dest=k*ratio;if(dest>=B-1)break;
                    float correction=bound(sample(s.env,dest/fr)/std::max(1.e-5f,s.env[k]),0.05f,20);
                    float amplitude=s.mag[k]*correction;int peak=s.peak[k];float phase=s.phase[peak]+s.angle[k]-s.angle[peak];
                    std::complex<float> z(amplitude*std::cos(phase),amplitude*std::sin(phase));int j=int(dest);float f=dest-j;
                    s.synth[j]+=z*(1-f);s.synth[j+1]+=z*f;
                }
                s.synth[0]={s.synth[0].real(),0};s.synth[N/2]={s.synth[N/2].real(),0};for(int k=1;k<N/2;++k)s.synth[N-k]=std::conj(s.synth[k]);
            }
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 1
            // Complex envelope candidate: preserve the measured magnitude ratio
            // and derive its minimum-phase response by causal cepstral liftering.
            // Research only: measured regressions prevent default activation.
            if(c.mode==0 && std::fabs(shift)<1.e-5f && std::fabs(formant_)>=1.e-5f){
                for(int k=0;k<B;++k){
                    const float correction=bound(sample(s.env,k/fr)/std::max(1.e-5f,s.env[k]),0.05f,20);
                    s.synth[k]={std::log(correction),0};
                }
                for(int k=1;k<N/2;++k)s.synth[N-k]=s.synth[k];
                fft_.run(s.synth,true);
                for(int q=1;q<N/2;++q)s.synth[q]*=2;
                for(int q=N/2+1;q<N;++q)s.synth[q]={0,0};
                fft_.run(s.synth);
                for(int k=0;k<N;++k){
                    const auto response=s.synth[k];
                    s.synth[k]=s.spectrum[k]*std::polar(std::exp(bound(response.real(),-3.f,3.f)),response.imag());
                }
            }
#endif
            fft_.run(s.synth,true);
            for(int j=0;j<N;++j)s.ola[(outPos_+j)%(N*2)]+=s.synth[j].real()*win_[j]/3;
        }
        first_=false;
    }
#endif
    static float saturate(float x,float amount){
        return dsp_lab::runtime::rationalDrive(x,amount,0.12f,24.f,2.f);
    }
public:
    static constexpr int latency=N;
    // Select the host layout at setup. Mono consumes left only and runs one
    // spectral/output lane; the second storage slot is retained for reprepare.
    void prepare(float sr,unsigned channels=2){
        if(channels!=1&&channels!=2)throw std::invalid_argument("VoxShift requires one or two processing channels");
        processingChannels_=channels;
        sr_=bound(sr,8000,192000);coef_=1-std::exp(-1/(0.01f*sr_));frameCoef_=1-std::exp(-H/(0.01f*sr_));dcCoef_=std::exp(-2*pi*10/sr_);
        for(int j=0;j<N;++j)win_[j]=0.5f-0.5f*std::cos(2*pi*j/N);
        tracker_.prepare(sr_);
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
        correctionGuard_.prepare(sr_);
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        for(auto& tracker:grainTrackers_)tracker.prepare(sr_);
#endif
        reset();
    }
    void reset(const Controls& c=Controls{}){
        for(auto& s:ch_)s=Channel{};
        tracker_.reset();pos_=outPos_=hop_=0;first_=true;
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
        correctionGuard_.reset();
#endif
        immediateDcX_.fill(0);immediateDcY_.fill(0);
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        for(auto& h:history_)h.fill(0);for(auto& channel:marks_)for(auto& m:channel)m=Mark{};
        for(auto& tracker:grainTrackers_)tracker.reset();
        clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);
#if F100_EPOCH >= 2
        epochPhase_.fill(0);epochVoiced_.fill(false);
#endif
#endif
        pitch_=c.pitch;formant_=c.formant+(c.link?c.pitch:0);mix_=c.mix;gain_=c.gain;drive_=c.drive;bypass_=c.bypass?1:0;
    }
    unsigned processingChannels()const noexcept{return processingChannels_;}
    float trackedHz()const{return tracker_.hz;}bool voiced()const{return tracker_.voiced;}
    static constexpr int pitchCorrectionProfile()noexcept{return VOXSHIFT_PITCH_GUARD_PROFILE;}
    PitchCorrectionDiagnostics pitchCorrectionDiagnostics()const noexcept{
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
        return correctionGuard_.diagnostics();
#else
        PitchCorrectionDiagnostics result;result.observedHz=tracker_.hz;result.trackerVoiced=tracker_.voiced;return result;
#endif
    }
    void tick(float left,float right,float& outL,float& outR,const Controls& c){
        left=std::isfinite(left)?bound(left,-8,8):0;right=processingChannels_==1?left:(std::isfinite(right)?bound(right,-8,8):0);
        tracker_.push((left+right)*0.5f);
#if VOXSHIFT_PITCH_GUARD_PROFILE > 0
        correctionGuard_.push((left+right)*0.5f);
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        history_[0][clock_%History]=left;if(processingChannels_==2)history_[1][clock_%History]=right;
        grainTrackers_[0].push(left);if(processingChannels_==2)grainTrackers_[1].push(right);
        pitchMarks(0);if(processingChannels_==2)pitchMarks(1);
        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);
        for(unsigned ch=0;ch<processingChannels_;++ch){
            const auto& tracker=grainTrackers_[ch];
            const float period=sr_/std::max(65.f,tracker.hz);
#if F100_SUPPORT == 0 && F100_INTERPOLATION == 0 && F100_EPOCH == 0
            const float required=std::max(1.f/ratio+1.3f,std::fabs(ratio-1)*(1.f+1.f/ratio))*period;
#else
            // Fixed N-sample latency must cover mark lookahead S+1.3T and
            // source excursion |r-1|*(S+T), plus the interpolation stencil.
            // Local-period refinement allows T up to 1.3 tracker periods.
            const float support=F100_SUPPORT==0?1.f/ratio:
                (F100_SUPPORT==1?1.f:std::min(ratio,1.f/ratio));
            const float periodBound=period*(F100_EPOCH==1?1.3f:1.f);
            const float required=std::max(support+1.3f,std::fabs(ratio-1)*(1.f+support))*periodBound+2.f;
#endif
            const bool grainActive=std::fabs(c.pitch)<1.e-5f&&c.mode==0&&!c.link
                &&std::fabs(c.formant)>1.e-5f&&tracker.voiced&&required<N&&markCount_[ch]>=3;
            grainMix_[ch]+=coef_*((grainActive?1.f:0.f)-grainMix_[ch]);
        }
#endif
        mix_=dsp_lab::runtime::smooth(mix_,float(c.mix),coef_);gain_=dsp_lab::runtime::smooth(gain_,float(c.gain),coef_);drive_=dsp_lab::runtime::smooth(drive_,float(c.drive),coef_);bypass_=dsp_lab::runtime::smooth(bypass_,float((c.bypass?1.f:0)),coef_);
        const float in[2]={left,right};float out[2];
        for(unsigned ch=0;ch<processingChannels_;++ch){auto& s=ch_[ch];float dry=dsp_lab::runtime::exchangeDelay(s.dry,std::size_t(pos_),in[ch]);s.input[pos_]=in[ch];
            float wet=s.ola[outPos_];s.ola[outPos_]=0;
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            if(grainMix_[ch]>1.e-7f)wet+=(grainSample(ch,ratio)-wet)*grainMix_[ch];
#endif
            float driven=saturate(wet,drive_);
            float dc=dsp_lab::runtime::dcBlock(driven,s.dcX,s.dcY,dcCoef_);wet+=(dc-wet)*drive_;
            float effect=(dry+(wet-dry)*mix_)*gain_;out[ch]=effect+(dry-effect)*bypass_;}
        outL=out[0];outR=processingChannels_==1?out[0]:out[1];
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        ++clock_;
#endif
        pos_=(pos_+1)%N;outPos_=(outPos_+1)%(N*2);if(++hop_==H){hop_=0;frame(c);}
    }
    // A direct neutral path is compatible only with genuinely neutral
    // Transpose targets. Quantize/Robot may shift at zero knob positions;
    // linked legacy offsets also remain non-neutral. These queries do not
    // select a route, change latency, or establish that old OLA tails are gone.
    static bool neutralTransposeTargets(const Controls& c) noexcept {
        return c.mode==0&&c.pitch==0.f&&c.formant+(c.link?c.pitch:0.f)==0.f;
    }
    bool neutralTransposeSettled(const Controls& c) const noexcept {
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        // Grain history can outlive the visible/raw Formant target and OLA.
        // Match tick()'s actual >1e-7 active test before allowing a handoff.
        for(unsigned channel=0;channel<processingChannels_;++channel){const float mix=grainMix_[channel];if(!std::isfinite(mix)||mix>1.e-7f)return false;}
#endif
        return neutralTransposeTargets(c)&&std::fabs(pitch_)<1.e-5f&&std::fabs(formant_)<1.e-5f;
    }
    // Call exactly once immediately after EVERY tick(), including while this
    // output is inactive. It reads that tick's conditioned input and already
    // updated smoothers; no input/control smoothing is repeated. Separate DC
    // history stays warm without touching the original delayed state. The
    // caller owns eligibility, transition policy and host latency reporting.
    // Instance access must be serialized with tick/reset/prepare.
    void immediateOutput(float& left,float& right) noexcept {
        const int current=(pos_+N-1)%N;
        float result[2];
        for(unsigned channel=0;channel<processingChannels_;++channel){
            const float dry=ch_[channel].input[current];
            float wet=dry;
            const float driven=saturate(wet,drive_);
            const float dc=dsp_lab::runtime::dcBlock(driven,immediateDcX_[channel],immediateDcY_[channel],dcCoef_);
            wet+=(dc-wet)*drive_;
            const float effect=(dry+(wet-dry)*mix_)*gain_;
            result[channel]=effect+(dry-effect)*bypass_;
        }
        left=result[0];right=processingChannels_==1?result[0]:result[1];
    }
    // Conservative peak across queued analysis input, future overlap/add and
    // active post-DSP DC histories, in their pre-output amplitude units. This
    // O(N) scan allocates nothing; call only at a candidate quiet handoff,
    // serialized with processing. Any nonfinite state prevents a quiet result.
    // Thresholds/cadence and the required quiet duration remain caller policy.
    float queuedAudioPeak() const noexcept {
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        // Do not infer safety from an empty input/OLA ring while old grain
        // history is still mixed. Conservatively defer until it is inactive.
        for(unsigned channel=0;channel<processingChannels_;++channel){const float mix=grainMix_[channel];if(!std::isfinite(mix)||mix>1.e-7f)return std::numeric_limits<float>::infinity();}
#endif
        float peak=0;
        const auto include=[&peak](float value){
            if(!std::isfinite(value))peak=std::numeric_limits<float>::infinity();
            else peak=std::max(peak,std::fabs(value));
        };
        for(unsigned index=0;index<processingChannels_;++index){const auto& channel=ch_[index];
            for(float value:channel.input)include(value);
            for(float value:channel.ola)include(value);
            include(channel.dcX);include(channel.dcY);
        }
        for(unsigned channel=0;channel<processingChannels_;++channel)include(immediateDcX_[channel]);
        for(unsigned channel=0;channel<processingChannels_;++channel)include(immediateDcY_[channel]);
        return peak;
    }
};
}
