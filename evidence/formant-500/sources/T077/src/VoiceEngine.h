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
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
#include "ReferenceWet.h"
#endif
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <cstdint>
namespace vox {
constexpr float pi=3.14159265358979323846f;
constexpr int N=2048,H=256,B=N/2+1;
inline float bound(float x,float a,float b){return std::max(a,std::min(b,x));}
inline float wrap(float x){return x-2*pi*std::floor((x+pi)/(2*pi));}
class FFT {
    std::array<int,N> rev_{};
    std::array<std::complex<float>,N/2> roots_{};
public:
    FFT(){
        for(int i=0;i<N;++i){int a=i,r=0;for(int b=0;b<11;++b){r=(r<<1)|(a&1);a>>=1;}rev_[i]=r;}
        for(int k=0;k<N/2;++k)roots_[k]={std::cos(-2*pi*k/N),std::sin(-2*pi*k/N)};
    }
    void run(std::array<std::complex<float>,N>& a,bool inverse=false)const{
        for(int i=0;i<N;++i)if(i<rev_[i])std::swap(a[i],a[rev_[i]]);
        for(int len=2;len<=N;len*=2)for(int i=0;i<N;i+=len)for(int j=0;j<len/2;++j){
            const auto w=inverse?std::conj(roots_[j*N/len]):roots_[j*N/len];
            const auto u=a[i+j],v=a[i+j+len/2]*w;a[i+j]=u+v;a[i+j+len/2]=u-v;
        }
        if(inverse)for(auto& v:a)v*=1.0f/N;
    }
};
class Tracker {
    std::array<float,512> ring_{};
    std::array<float,256> diff_{};
    int pos_=0,decimate_=0,clock_=0,decimation_=4,analysisHop_=256;
    float a_=0,b_=0,c_=0,coef_=0.5f,sr_=44100;
    void analyse(){
        const int hi=std::min(250,int(sr_/(decimation_*65))),lo=std::max(2,int(sr_/(decimation_*1000)));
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
    void prepare(float sr,int analysisHop=256){analysisHop_=std::max(1,analysisHop);sr_=sr;decimation_=std::max(1,int(sr/12000+0.5f));coef_=1-std::exp(-2*pi*1200/sr);reset();}
    void reset(){ring_.fill(0);pos_=decimate_=clock_=0;a_=b_=c_=0;hz=220;voiced=false;}
    void push(float x){
        a_+=coef_*(x-a_);b_+=coef_*(a_-b_);c_+=coef_*(b_-c_);
        if(++decimate_!=decimation_)return;
        decimate_=0;ring_[pos_]=c_;pos_=(pos_+1)%512;
        if(++clock_>=analysisHop_){clock_=0;analyse();}
    }
};
struct Controls{float pitch=0,formant=0,drive=0,mix=1,gain=1;int mode=0;bool link=false,bypass=false;};
class Engine {
    struct Channel{
        std::array<float,N> input{},dry{};
        std::array<float,N*2> ola{};
        std::array<float,B> last{},phase{},mag{},angle{},freq{},env{},tmp{},prefix{};
        std::array<int,B> peak{};
        std::array<std::complex<float>,N> spectrum{},synth{};
        float dcX=0,dcY=0;
    };
    std::array<Channel,2> ch_{};std::array<float,N> win_{};
    FFT fft_;Tracker tracker_;
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
    ReferenceWet referenceWet_;
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
    // Experimental voiced-only pitch-synchronous waveform grains. This is an
    // independent candidate, not a claim about the reference implementation.
    static constexpr int History=16384, Marks=1024;
    struct Mark { double at=-1,source=-1,period=200,pitch=1; };
    std::array<std::array<float,History>,2> history_{};
    std::array<std::array<Mark,Marks>,2> marks_{};
    std::array<int,2> markIndex_{},markCount_{};
    std::array<Tracker,2> grainTrackers_{};
    std::int64_t clock_=0;
    std::array<float,2> grainMix_{};
    std::array<double,2> f400Period_{},f400Phase_{};
    std::array<int,2> f400Hold_{};
    std::array<bool,2> f400Voiced_{},f400PreviousVoiced_{},f400Seeded_{};
    double f400PeriodCoef_=1;
    int f400HoldFrames_=0;
    struct AnalysisEpoch { double at=-1,period=200; };
    static constexpr int AnalysisMarks=512;
    std::array<std::array<AnalysisEpoch,AnalysisMarks>,2> analysisMarks_{};
    std::array<int,2> analysisIndex_{},analysisCount_{};
    std::array<std::array<double,History>,2> phaseHistory_{};
    std::array<double,2> analysisPhase_{},synthesisPhase_{},baseFrequency_{},targetFrequency_{},phaseCorrection_{};
    std::array<double,2> observationAt_{},previousObservedAt_{},energySum_{};
    std::array<int,2> energyWindow_{};
    std::array<std::int64_t,2> seedSample_{},lastAcceptedSample_{};
    std::array<bool,2> phaseSeeded_{},phasePairValid_{},unityClocks_{},waveActive_{};
    double f500FrequencyCoef_=1;
    // Cumulative testable observations are private DSP state, outside the ABI.
    std::array<std::uint64_t,2> acceptedObservations_{},rejectedObservations_{},phaseInnovations_{},rejectedPhasePairs_{},seedCount_{};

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
    void updateF400Tracking(int ch){
        const auto& tracker=grainTrackers_[ch];
        const bool previous=f400Voiced_[ch];
        if(tracker.voiced){
            const double target=sr_/std::max(65.f,tracker.hz);
            if(!previous)f400Period_[ch]=target;
            else f400Period_[ch]+=f400PeriodCoef_*(target-f400Period_[ch]);
            f400Hold_[ch]=f400HoldFrames_;
            f400Voiced_[ch]=true;
        }else if(f400Hold_[ch]>0){
            --f400Hold_[ch];f400Voiced_[ch]=true;
        }else f400Voiced_[ch]=false;
    }

    static double cycleWrap(double p){return p-std::floor(p);}
    static double halfWrap(double p){return p-std::floor(p+.5);}
    double coarsePeriod(int ch)const{
        return sr_/std::max(65.,std::min(1000.,static_cast<double>(grainTrackers_[ch].hz)));
    }
    bool retainedAudio(std::int64_t at)const{
        return at>=0&&at<=clock_&&at>=clock_-History+2;
    }
    bool observedPhase(int ch,double at,double& phase)const{
        const auto i=static_cast<std::int64_t>(std::floor(at));
        if(!phaseSeeded_[ch]||i<seedSample_[ch]||i+1>clock_||i<clock_-History+2)return false;
        const double p=phaseHistory_[ch][i%History],q=phaseHistory_[ch][(i+1)%History];
        phase=cycleWrap(p+(at-i)*halfWrap(q-p));return true;
    }
    void resetF500(){
        for(auto& h:phaseHistory_)h.fill(0);
        for(auto& ch:analysisMarks_)for(auto& a:ch)a=AnalysisEpoch{};
        analysisIndex_.fill(0);analysisCount_.fill(0);analysisPhase_.fill(0);synthesisPhase_.fill(0);
        baseFrequency_.fill(220);targetFrequency_.fill(220);phaseCorrection_.fill(0);
        observationAt_.fill(-1);previousObservedAt_.fill(-1);energySum_.fill(0);energyWindow_.fill(0);
        seedSample_.fill(-1);lastAcceptedSample_.fill(-1);phaseSeeded_.fill(false);
        phasePairValid_.fill(false);unityClocks_.fill(true);waveActive_.fill(false);
        acceptedObservations_.fill(0);rejectedObservations_.fill(0);phaseInnovations_.fill(0);
        rejectedPhasePairs_.fill(0);seedCount_.fill(0);
    }
    void pruneF500(int ch){
        const double maximum=sr_/65.;
        while(markCount_[ch]>0){
            const int oldest=(markIndex_[ch]+Marks-markCount_[ch])%Marks;
            if(marks_[ch][oldest].at>=clock_-N-2*maximum-4)break;
            --markCount_[ch];
        }
        while(analysisCount_[ch]>0){
            const int oldest=(analysisIndex_[ch]+AnalysisMarks-analysisCount_[ch])%AnalysisMarks;
            if(analysisMarks_[ch][oldest].at>=clock_-N-3*maximum-4)break;
            --analysisCount_[ch];
        }
    }
    void addAnalysis(int ch,double at,double period){
        analysisMarks_[ch][analysisIndex_[ch]]={at,period};
        analysisIndex_[ch]=(analysisIndex_[ch]+1)%AnalysisMarks;
        analysisCount_[ch]=std::min(AnalysisMarks,analysisCount_[ch]+1);
    }
    void addSynthesis(int ch,double at,double pitch,const AnalysisEpoch* identical=nullptr){
        const AnalysisEpoch* source=identical;
        if(!source)for(int j=0;j<analysisCount_[ch];++j){
            const auto& a=analysisMarks_[ch][(analysisIndex_[ch]+AnalysisMarks-1-j)%AnalysisMarks];
            if(a.at<=at){source=&a;break;}
        }
        if(!source||source->at>at||at-source->at>sr_/65.||source->period<sr_/1000.||source->period>sr_/65.)return;
        marks_[ch][markIndex_[ch]]={at,source->at,source->period,pitch};
        markIndex_[ch]=(markIndex_[ch]+1)%Marks;markCount_[ch]=std::min(Marks,markCount_[ch]+1);
    }
    bool updateWaveGate(int ch,double period){
        const int window=std::max(1,std::min(static_cast<int>(std::ceil(sr_/65.)),static_cast<int>(std::round(period))));
        if(window!=energyWindow_[ch]){
            energySum_[ch]=0;
            for(int j=0;j<window;++j){const auto at=clock_-j;if(!retainedAudio(at))continue;
                const double x=history_[ch][at%History];energySum_[ch]+=x*x;}
            energyWindow_[ch]=window;
        }else{
            const double x=history_[ch][clock_%History];energySum_[ch]+=x*x;
            const auto at=clock_-window;
            if(retainedAudio(at)){const double old=history_[ch][at%History];energySum_[ch]-=old*old;}
            energySum_[ch]=std::max(0.,energySum_[ch]);
        }
        return grainTrackers_[ch].voiced&&energySum_[ch]/window>=1.e-8;
    }
    bool maximumObservation(int ch,double period,double& at,double& previous){
        previous=observationAt_[ch];
        if(previous>=0&&clock_<previous+1.3*period)return false;
        const double start=previous>=0?previous+.7*period:clock_-period;
        const double end=previous>=0?previous+1.3*period:clock_-1;
        const auto lo=static_cast<std::int64_t>(std::ceil(start)),hi=static_cast<std::int64_t>(std::floor(end));
        if(lo>hi||!retainedAudio(lo)||!retainedAudio(hi))return false;
        auto bestAt=lo;float best=history_[ch][lo%History];
        for(auto i=lo+1;i<=hi;++i){const float x=history_[ch][i%History];if(x>best){best=x;bestAt=i;}}
        at=static_cast<double>(bestAt);
        if(bestAt>lo&&bestAt<hi&&retainedAudio(bestAt-1)&&retainedAudio(bestAt+1)){
            const double a=history_[ch][(bestAt-1)%History],b=best,c=history_[ch][(bestAt+1)%History];
            const double den=a-2*b+c;
            if(den< -1.e-20)at+=std::max(-.5,std::min(.5,.5*(a-c)/den));
        }
        observationAt_[ch]=at;return true;
    }
    bool autocorrelationPeriod(int ch,double coarse,double& period)const{
        const int length=std::max(2,static_cast<int>(std::ceil(2*coarse)));
        const int lo=std::max(static_cast<int>(std::ceil(sr_/1000.)),static_cast<int>(std::ceil(coarse*.9375)));
        const int hi=std::min(static_cast<int>(std::floor(sr_/65.)),static_cast<int>(std::floor(coarse*1.0625)));
        if(lo>hi||!retainedAudio(clock_-length+1-hi))return false;
        const auto score=[&](int lag){
            double numerator=0,denominator=0;
            for(int j=0;j<length;++j){
                const double a=history_[ch][(clock_-j)%History],b=history_[ch][(clock_-j-lag)%History];
                numerator+=(a-b)*(a-b);denominator+=a*a+b*b;
            }
            return denominator/(2*length)>=1.e-8?numerator/denominator:2.;
        };
        int bestAt=lo;double best=score(lo);
        for(int lag=lo+1;lag<=hi;++lag){const double d=score(lag);if(d<best){best=d;bestAt=lag;}}
        if(!(best<.3))return false;
        period=bestAt;
        if(bestAt>lo&&bestAt<hi){
            const double a=score(bestAt-1),c=score(bestAt+1),den=a-2*best+c;
            if(den>1.e-20)period+=std::max(-.5,std::min(.5,.5*(a-c)/den));
        }
        return true;
    }
    void seedF500(int ch,double at,double period,double pitch){
        const double elapsed=clock_-at;
        if(!(elapsed>=0&&elapsed<period))return;
        phaseSeeded_[ch]=true;++seedCount_[ch];seedSample_[ch]=clock_;
        baseFrequency_[ch]=targetFrequency_[ch]=sr_/period;phaseCorrection_[ch]=0;
        analysisPhase_[ch]=elapsed/period;synthesisPhase_[ch]=cycleWrap(pitch*elapsed/period);
        unityClocks_[ch]=pitch==1.;
        addAnalysis(ch,at,period);
        const auto& a=analysisMarks_[ch][(analysisIndex_[ch]+AnalysisMarks-1)%AnalysisMarks];
        if(unityClocks_[ch])addSynthesis(ch,at,1.,&a);
        else for(int k=0;k<=1;++k){const double s=at+k*period/pitch;if(s<=clock_)addSynthesis(ch,s,pitch);}
        phaseHistory_[ch][clock_%History]=analysisPhase_[ch];
    }
    void pitchMarks(int ch,double pitch){
        pruneF500(ch);
        const double coarse=coarsePeriod(ch);
        const bool active=updateWaveGate(ch,coarse);waveActive_[ch]=active;
        const bool onset=f400Voiced_[ch]&&!f400PreviousVoiced_[ch];f400PreviousVoiced_[ch]=f400Voiced_[ch];
        if(onset){markIndex_[ch]=0;markCount_[ch]=0;analysisIndex_[ch]=0;analysisCount_[ch]=0;}
        if(!active){observationAt_[ch]=-1;phasePairValid_[ch]=false;phaseCorrection_[ch]=0;}
        if(phaseSeeded_[ch]){
            if(active){
                if(clock_-lastAcceptedSample_[ch]>3*coarse){targetFrequency_[ch]=sr_/coarse;phaseCorrection_[ch]=0;}
                baseFrequency_[ch]+=f500FrequencyCoef_*(targetFrequency_[ch]-baseFrequency_[ch]);
            }
            const double frequency=std::max(65.,std::min(1000.,baseFrequency_[ch]+phaseCorrection_[ch]));
            const double increment=frequency/sr_;
            if(pitch!=1.)unityClocks_[ch]=false;
            if(active||true){
                analysisPhase_[ch]+=increment;const bool analysisCrossed=analysisPhase_[ch]>=1;
                if(analysisCrossed)analysisPhase_[ch]-=1;
                const double analysisAt=clock_-analysisPhase_[ch]/increment;
                AnalysisEpoch same{analysisAt,sr_/frequency};
                if(analysisCrossed&&f400Voiced_[ch])addAnalysis(ch,same.at,same.period);
                if(unityClocks_[ch]){
                    synthesisPhase_[ch]=analysisPhase_[ch];
                    if(analysisCrossed&&f400Voiced_[ch])addSynthesis(ch,same.at,1.,&same);
                }else{
                    const double synthesisIncrement=pitch*increment;
                    synthesisPhase_[ch]+=synthesisIncrement;const bool crossed=synthesisPhase_[ch]>=1;
                    if(crossed)synthesisPhase_[ch]-=1;
                    if(crossed&&f400Voiced_[ch])addSynthesis(ch,clock_-synthesisPhase_[ch]/synthesisIncrement,pitch);
                }
            }
            phaseHistory_[ch][clock_%History]=analysisPhase_[ch];
        }
        if(!active)return;
        double at=0,previous=0;if(!maximumObservation(ch,coarse,at,previous))return;
        double period=at-previous;
        const bool valid=autocorrelationPeriod(ch,coarse,period);
        if(!valid||!std::isfinite(period)||period<sr_/1000.||period>sr_/65.
            ||period<.7*coarse||period>1.3*coarse){++rejectedObservations_[ch];return;}
        ++acceptedObservations_[ch];lastAcceptedSample_[ch]=clock_;
        if(!phaseSeeded_[ch])seedF500(ch,at,period,pitch);
        targetFrequency_[ch]=sr_/period;
        double phase=0;
        if(observedPhase(ch,at,phase)){
            double previousPhase=0;
            if(phasePairValid_[ch]&&observedPhase(ch,previousObservedAt_[ch],previousPhase)){
                const double error=halfWrap(-(phase-previousPhase));
                phaseCorrection_[ch]=0.25*error*(sr_/period);++phaseInnovations_[ch];
            }
            previousObservedAt_[ch]=at;phasePairValid_[ch]=true;
        }else{phasePairValid_[ch]=false;++rejectedPhasePairs_[ch];}
    }
    bool grainAvailable(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;bool found=false;
        for(int j=0;j<markCount_[ch];++j){
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+j)%Marks];
            const double distance=delayed-mark.at;if(std::fabs(ratio*distance/mark.period)>=1)continue;
            const double at=mark.source+ratio*distance+(ratio-1)*mark.period+8.75*std::min(1.f,std::fabs(formant_));
            const auto i=static_cast<std::int64_t>(std::floor(at));
            if(!(i>=1&&i+2<=clock_&&i-1>=clock_-History+2))return false;found=true;
        }
        return found;
    }
    float grainSample(int ch,float ratio)const{
        const double delayed=static_cast<double>(clock_)-N;float sum=0;
        for(int i=0;i<markCount_[ch];++i){
            const auto& mark=marks_[ch][(markIndex_[ch]+Marks-markCount_[ch]+i)%Marks];
            const double distance=delayed-mark.at,u=ratio*distance/mark.period;
            if(std::fabs(u)>=1)continue;
            const float w=1.f-static_cast<float>(std::fabs(u));
            sum+=w*historySample(ch,mark.source+ratio*distance+(ratio-1)*mark.period+8.75*std::min(1.f,std::fabs(formant_)))/static_cast<float>(mark.pitch);
        }
        return sum*std::pow(ratio,0.5f);
    }
#endif
    int pos_=0,outPos_=0,hop_=0;
    float sr_=44100,coef_=0.01f,frameCoef_=0.5f,dcCoef_=0.999f;
    float pitch_=0,formant_=0,mix_=1,gain_=1,drive_=0,bypass_=0;bool first_=true;
    static float sample(const std::array<float,B>& a,float x){
        x=bound(x,0,B-1);int i=int(x);return a[i]+(a[std::min(i+1,B-1)]-a[i])*(x-i);
    }
    static void blur(const std::array<float,B>& in,std::array<float,B>& out,std::array<float,B>& prefix,int r){
        float sum=0;for(int k=0;k<B;++k){sum+=in[k];prefix[k]=sum;}
        for(int k=0;k<B;++k){int a=std::max(0,k-r),b=std::min(B-1,k+r);out[k]=(prefix[b]-(a?prefix[a-1]:0))/(b-a+1);}
    }
    void frame(const Controls& c){
        pitch_+=frameCoef_*(c.pitch-pitch_);
        formant_+=frameCoef_*((c.formant+(c.link?pitch_:0))-formant_);
        float shift=pitch_;
        if(tracker_.voiced&&c.mode){float note=69+12*std::log2(tracker_.hz/440);shift+=(c.mode==1?std::round(note):72)-note;}
        float ratio=std::pow(2.f,bound(shift,-36,36)/12),fr=std::pow(2.f,bound(formant_,-24,24)/12);
        int radius=std::max(4,std::min(60,int((tracker_.voiced?tracker_.hz:180)*N/sr_*0.7f)));
        for(auto& s:ch_){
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
    static float saturate(float x,float amount){
        float bias=0.12f*amount,v=x*(1+amount*24)+bias;
        float clipped=(v/(1+std::fabs(v))-bias/(1+bias))/(1+amount*2);
        return x+(clipped-x)*amount;
    }
public:
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
    // Host-reported vendor latency; measured neutral wet peak is 2419.
    static constexpr int latency=2417;
#else
    static constexpr int latency=N;
#endif
    void prepare(float sr){
        sr_=bound(sr,8000,192000);coef_=1-std::exp(-1/(0.01f*sr_));frameCoef_=1-std::exp(-H/(0.01f*sr_));dcCoef_=std::exp(-2*pi*10/sr_);
        for(int j=0;j<N;++j)win_[j]=0.5f-0.5f*std::cos(2*pi*j/N);
        tracker_.prepare(sr_);
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        for(auto& tracker:grainTrackers_)tracker.prepare(sr_,64);
        f400HoldFrames_=static_cast<int>(std::ceil(100*0.001*sr_));
        f400PeriodCoef_=1.0;
        f500FrequencyCoef_=1.0;
#endif
        reset();
    }
    void reset(const Controls& c=Controls{}){
        for(auto& s:ch_)s=Channel{};
        tracker_.reset();pos_=outPos_=hop_=0;first_=true;
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        for(auto& h:history_)h.fill(0);for(auto& channel:marks_)for(auto& m:channel)m=Mark{};
        for(auto& tracker:grainTrackers_)tracker.reset();
        clock_=0;markIndex_.fill(0);markCount_.fill(0);grainMix_.fill(0);
        f400Period_.fill(sr_/220.);f400Phase_.fill(0);f400Hold_.fill(0);
        f400Voiced_.fill(false);f400PreviousVoiced_.fill(false);f400Seeded_.fill(false);
        resetF500();
        referenceWet_.reset();
#if F100_EPOCH >= 2
        epochPhase_.fill(0);epochVoiced_.fill(false);
#endif
#endif
        pitch_=c.pitch;formant_=c.formant+(c.link?c.pitch:0);mix_=c.mix;gain_=c.gain;drive_=c.drive;bypass_=c.bypass?1:0;
    }
    float trackedHz()const{return tracker_.hz;}bool voiced()const{return tracker_.voiced;}
    void tick(float left,float right,float& outL,float& outR,const Controls& c){
        left=std::isfinite(left)?bound(left,-8,8):0;right=std::isfinite(right)?bound(right,-8,8):0;
        const float rawDry[2]={left,right};
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        // Preserve original raw dry; color only wet input before grains/STFT.
        if(ReferenceWet::pre){left=referenceWet_.color(0,left);right=referenceWet_.color(1,right);}
#endif
        tracker_.push((left+right)*0.5f);
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        history_[0][clock_%History]=left;history_[1][clock_%History]=right;
        grainTrackers_[0].push(left);grainTrackers_[1].push(right);
        updateF400Tracking(0);updateF400Tracking(1);
        const double pitchRatio=std::pow(2.,bound(pitch_,-12,12)/12.);
        pitchMarks(0,pitchRatio);pitchMarks(1,pitchRatio);
        float ratio=std::pow(2.f,bound(formant_,-12,12)/12);
        const bool grainAvailableNow[2]={grainAvailable(0,ratio),grainAvailable(1,ratio)};
        for(int ch=0;ch<2;++ch){
            const auto& tracker=grainTrackers_[ch];
            const float period=sr_/std::max(65.f,tracker.hz);
            // Uniform bound covers every stored mark period, not just current tracking.
            const float maximumPeriod=sr_/65.f;
            const float excursion=maximumPeriod+std::fabs(ratio-1)*(1.f+1.f/ratio)*maximumPeriod+8.75f;
            const bool sourceBounded=excursion+3.f<N&&N+excursion+3.f<History;
            const bool grainActive=c.mode==0&&!c.link
                &&(std::fabs(c.pitch)>1.e-5f||std::fabs(c.formant)>1.e-5f)&&f400Voiced_[ch]&&sourceBounded&&markCount_[ch]>=3;
            grainMix_[ch]+=coef_*((grainActive?1.f:0.f)-grainMix_[ch]);
        }
#endif
        mix_+=coef_*(c.mix-mix_);gain_+=coef_*(c.gain-gain_);drive_+=coef_*(c.drive-drive_);bypass_+=coef_*((c.bypass?1.f:0)-bypass_);
        const float in[2]={left,right};float out[2];
        for(int ch=0;ch<2;++ch){auto& s=ch_[ch];float dry=s.dry[pos_];s.dry[pos_]=rawDry[ch];s.input[pos_]=in[ch];
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            dry=referenceWet_.dryDelay(ch,dry);
#endif
            float wet=s.ola[outPos_];s.ola[outPos_]=0;
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            if(grainMix_[ch]>1.e-7f)wet+=(grainSample(ch,ratio)-wet)*grainMix_[ch];
#endif
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
            if(!ReferenceWet::pre)wet=referenceWet_.color(ch,wet);
            // One shared generative additive startup after all wet DSP, before drive/mix.
            wet+=referenceWet_.startup();
#endif
            float driven=saturate(wet,drive_);
            float dc=driven-s.dcX+dcCoef_*s.dcY;s.dcX=driven;s.dcY=dc;wet+=(dc-wet)*drive_;
            float effect=(dry+(wet-dry)*mix_)*gain_;out[ch]=effect+(dry-effect)*bypass_;}
        outL=out[0];outR=out[1];
#if VOXSHIFT_EXPERIMENTAL_FORMANT == 2
        ++clock_;referenceWet_.advance();
#endif
        pos_=(pos_+1)%N;outPos_=(outPos_+1)%(N*2);if(++hop_==H){hop_=0;frame(c);}
    }
};
}
