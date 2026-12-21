// Isolate the shared FFT from synthesis/control scheduling in exact source probes.
#include <VoiceEngine.h>
#include <array>
#include <complex>
#include <cmath>
#include <cstdio>
int main(){
    vox::FFT fft;
    std::array<std::complex<float>,vox::N> samples{};
    for(int epoch=0;epoch<4;++epoch){
        for(int i=0;i<vox::N;++i)samples[i]={float(.17*std::sin(i*.123+epoch)),float(.11*std::cos(i*.235-epoch))};
        fft.run(samples);
        for(auto value:samples){const float data[]{value.real(),value.imag()};std::fwrite(data,sizeof(float),2,stdout);}
        fft.run(samples,true);
        for(auto value:samples){const float data[]{value.real(),value.imag()};std::fwrite(data,sizeof(float),2,stdout);}
    }
}
