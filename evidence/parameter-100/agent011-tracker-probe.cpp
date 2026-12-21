// Component-only diagnostic: include the immutable built C010 Tracker unchanged.
#include <fstream>
#include <iomanip>
#include <iostream>
#include <vector>
#include "/private/tmp/voxshift-p100-models/C010/project/src/LegacyEngine.h"

int main(int argc,char**argv){
    if(argc!=2)return 2;
    std::ifstream in(argv[1],std::ios::binary);
    std::vector<float> x;
    float value;
    while(in.read(reinterpret_cast<char*>(&value),sizeof value))x.push_back(value);
    if(!in.eof()||x.size()!=156000)return 3;
    vox::Tracker tracker;tracker.prepare(48000);
    std::uint64_t voiced=0,first=0,last=0;
    float minHz=1.e30f,maxHz=0;
    // This independent ring duplicates only this plugin's exact prefilter policy
    // to expose a diagnostic CMND snapshot; it never supplies tracker decisions.
    std::array<float,512> ring{};int pos=0,decimate=0;
    float a=0,b=0,c=0,coef=1-std::exp(-2*vox::pi*1200/48000);
    std::array<float,251> snapshot{};float snapshotEnergy=0;
    for(std::size_t n=0;n<x.size();++n){
        tracker.push(x[n]);
        if(tracker.voiced){++voiced;if(!first)first=n+1;last=n+1;
            minHz=std::min(minHz,tracker.hz);maxHz=std::max(maxHz,tracker.hz);}
        a+=coef*(x[n]-a);b+=coef*(a-b);c+=coef*(b-c);
        if(++decimate==4){decimate=0;ring[pos]=c;pos=(pos+1)%512;}
        if(n+1==40960){
            float sum=0;snapshot[0]=1;
            for(int j=0;j<256;++j){float v=ring[(pos+j)%512];snapshotEnergy+=v*v;}
            for(int lag=1;lag<=250;++lag){
                float d=0;
                for(int j=0;j<256;++j){float e=ring[(pos+j)%512]-ring[(pos+j+lag)%512];d+=e*e;}
                sum+=d;snapshot[lag]=sum>1.e-20f?d*lag/sum:1;
            }
        }
    }
    std::cout<<std::setprecision(12)<<"{\"frames\":"<<x.size()
        <<",\"voiced_samples\":"<<voiced<<",\"unvoiced_samples\":"<<x.size()-voiced
        <<",\"first_voiced_frame_one_based\":"<<first<<",\"last_voiced_frame_one_based\":"<<last
        <<",\"minimum_voiced_hz\":"<<(voiced?minHz:0)<<",\"maximum_voiced_hz\":"<<maxHz
        <<",\"final_stored_hz\":"<<tracker.hz<<",\"final_voiced\":"<<(tracker.voiced?"true":"false")
        <<",\"snapshot_end_frame\":40960,\"snapshot_energy\":"<<snapshotEnergy
        <<",\"snapshot_cmnd\":[";
    for(int lag=0;lag<=250;++lag){if(lag)std::cout<<',';std::cout<<snapshot[lag];}
    std::cout<<"]}\n";
}
