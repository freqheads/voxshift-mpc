// Original or one-expression derivative Tracker only; no plugin/library host.
#include <fstream>
#include <iomanip>
#include <iostream>
#include <vector>
#include TRACKER_VARIANT_HEADER

int main(int argc,char**argv){
    if(argc!=3)return 2;
    const int sr=std::stoi(argv[2]);
    std::ifstream in(argv[1],std::ios::binary);
    std::vector<float>x;float value;
    while(in.read(reinterpret_cast<char*>(&value),sizeof value))x.push_back(value);
    if(!in.eof()||x.size()!=static_cast<std::size_t>(sr*13/4))return 3;
    vox::Tracker tracker;tracker.prepare(sr);
    const int stride=std::max(1,int(sr/12000.+.5))*256;
    std::uint64_t voiced=0,eligible=0,below=0,above=0,steadyVoiced=0,steadyEligible=0;
    float minimum=1.e30f,maximum=0,steadyMinimum=1.e30f,steadyMaximum=0;
    struct Event{std::size_t end;bool voiced;float hz;};std::vector<Event>events;
    for(std::size_t n=0;n<x.size();++n){
        tracker.push(x[n]);
        const bool accepted=tracker.voiced&&tracker.hz>=65&&tracker.hz<=1000;
        const bool steady=n>=static_cast<std::size_t>(sr*3/4)&&n<static_cast<std::size_t>(sr*2);
        if(tracker.voiced){++voiced;minimum=std::min(minimum,tracker.hz);maximum=std::max(maximum,tracker.hz);
            if(tracker.hz<65)++below;if(tracker.hz>1000)++above;
            if(steady){++steadyVoiced;steadyMinimum=std::min(steadyMinimum,tracker.hz);steadyMaximum=std::max(steadyMaximum,tracker.hz);}}
        if(accepted){++eligible;if(steady)++steadyEligible;}
        if((n+1)%stride==0)events.push_back({n+1,tracker.voiced,tracker.hz});
    }
    std::cout<<std::setprecision(12)<<"{\"sample_rate\":"<<sr<<",\"frames\":"<<x.size()
        <<",\"voiced_samples\":"<<voiced<<",\"unvoiced_samples\":"<<x.size()-voiced
        <<",\"engine_strict_65_1000_eligible_samples\":"<<eligible
        <<",\"voiced_below_65_samples\":"<<below<<",\"voiced_above_1000_samples\":"<<above
        <<",\"minimum_voiced_hz\":"<<(voiced?minimum:0)<<",\"maximum_voiced_hz\":"<<maximum
        <<",\"steady_frames\":["<<sr*3/4<<','<<sr*2<<"],\"steady_total_samples\":"<<sr*5/4
        <<",\"steady_voiced_samples\":"<<steadyVoiced<<",\"steady_unvoiced_samples\":"<<sr*5/4-steadyVoiced
        <<",\"steady_engine_eligible_samples\":"<<steadyEligible
        <<",\"steady_minimum_voiced_hz\":"<<(steadyVoiced?steadyMinimum:0)
        <<",\"steady_maximum_voiced_hz\":"<<steadyMaximum
        <<",\"final_stored_hz\":"<<tracker.hz<<",\"final_voiced\":"<<(tracker.voiced?"true":"false")
        <<",\"analysis_events\":[";
    for(std::size_t j=0;j<events.size();++j){if(j)std::cout<<',';const auto&e=events[j];
        std::cout<<"{\"end_frame\":"<<e.end<<",\"voiced\":"<<(e.voiced?"true":"false")<<",\"hz\":"<<e.hz<<'}';}
    std::cout<<"]}\n";
}
