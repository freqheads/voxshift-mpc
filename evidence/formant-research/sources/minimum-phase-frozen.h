// Original VoxShift DSP. SPDX-License-Identifier: MIT
// STFT pitch shifting, spectral-envelope compensation, identity phase locking, YIN.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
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
    int pos_=0,decimate_=0,clock_=0,decimation_=4;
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
            // Isolated-formant research: convert the envelope ratio into a
            // minimum-phase complex filter. Phase follows its measured envelope
            // rather than retaining the input phase. This is an approximation,
            // not an identified LittleAlterBoy algorithm; pitch/mode paths above
            // and the exact neutral reconstruction remain unchanged.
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
    static constexpr int latency=N;
    void prepare(float sr){
        sr_=bound(sr,8000,192000);coef_=1-std::exp(-1/(0.01f*sr_));frameCoef_=1-std::exp(-H/(0.01f*sr_));dcCoef_=std::exp(-2*pi*10/sr_);
        for(int j=0;j<N;++j)win_[j]=0.5f-0.5f*std::cos(2*pi*j/N);
        tracker_.prepare(sr_);reset();
    }
    void reset(const Controls& c=Controls{}){
        for(auto& s:ch_)s=Channel{};
        tracker_.reset();pos_=outPos_=hop_=0;first_=true;
        pitch_=c.pitch;formant_=c.formant+(c.link?c.pitch:0);mix_=c.mix;gain_=c.gain;drive_=c.drive;bypass_=c.bypass?1:0;
    }
    float trackedHz()const{return tracker_.hz;}bool voiced()const{return tracker_.voiced;}
    void tick(float left,float right,float& outL,float& outR,const Controls& c){
        left=std::isfinite(left)?bound(left,-8,8):0;right=std::isfinite(right)?bound(right,-8,8):0;
        tracker_.push((left+right)*0.5f);
        mix_+=coef_*(c.mix-mix_);gain_+=coef_*(c.gain-gain_);drive_+=coef_*(c.drive-drive_);bypass_+=coef_*((c.bypass?1.f:0)-bypass_);
        const float in[2]={left,right};float out[2];
        for(int ch=0;ch<2;++ch){auto& s=ch_[ch];float dry=s.dry[pos_];s.dry[pos_]=in[ch];s.input[pos_]=in[ch];
            float wet=s.ola[outPos_];s.ola[outPos_]=0;float driven=saturate(wet,drive_);
            float dc=driven-s.dcX+dcCoef_*s.dcY;s.dcX=driven;s.dcY=dc;wet+=(dc-wet)*drive_;
            float effect=(dry+(wet-dry)*mix_)*gain_;out[ch]=effect+(dry-effect)*bypass_;}
        outL=out[0];outR=out[1];pos_=(pos_+1)%N;outPos_=(outPos_+1)%(N*2);if(++hop_==H){hop_=0;frame(c);}
    }
};
}
