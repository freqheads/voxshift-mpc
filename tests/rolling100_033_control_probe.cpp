// Agent033 actual-core control adapter. Reuses existing lifecycle instrumentation.
// CLI: rate pitch formant drive mix gain bypass mode link block meta profile
// Shared DSP Lab owns input/output float transport in the Python caller.
#define main voxshift_existing_lifecycle_probe_main
#include "realtime_lifecycle_probe.cpp"
#undef main

int main(int argc,char** argv){
    if(argc!=13)return 2;
    const int rate=std::atoi(argv[1]),block=std::atoi(argv[10]),profile=std::atoi(argv[12]);
    if(rate<8000||rate>192000||block<1||(profile!=0&&profile!=1))return 3;
    vox::Controls c;
    c.pitch=std::strtof(argv[2],nullptr);c.formant=std::strtof(argv[3],nullptr);
    c.drive=std::strtof(argv[4],nullptr);c.mix=std::strtof(argv[5],nullptr);c.gain=std::strtof(argv[6],nullptr);
    c.bypass=std::atoi(argv[7])!=0;c.mode=std::atoi(argv[8]);c.link=std::atoi(argv[9])!=0;
    for(float v:{c.pitch,c.formant,c.drive,c.mix,c.gain})if(!std::isfinite(v))return 4;
    std::vector<float> input;std::array<float,4096> buffer{};
    while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))input.insert(input.end(),buffer.begin(),buffer.begin()+count);
    if(input.empty()||input.size()%2)return 5;
    const std::size_t frames=input.size()/2;
    std::vector<float> output(input.size());
    auto engine=std::make_unique<vox::RealtimeEngine>();
    vox::RealtimeSettings s;
    if(profile==1){
        s.maxCaptureIntervalMs=1.;s.modelGainTimeSeconds=.00035;s.minimumPitchWindowPeriods=1.;
        s.maximumFormantSemitones=24.;s.envelopeProfile=vox::CycleEnvelopeProfile::vocal180Hz2F0;
        s.stabilizeTargetPhase=true;s.initializePitchFromFirstEstimate=true;s.invalidateModelOnUnvoiced=true;
    }
    engine->prepare(float(rate),s);reset(*engine,c);
    std::uint64_t nonfinite=0,maxModelFailure=0,maxFilterFailure=0,maxFuture=0,maxStale=0;
    for(std::size_t start=0;start<frames;start+=std::size_t(block)){
        for(std::size_t i=start;i<std::min(frames,start+std::size_t(block));++i){
            {RtScope rt(RtKind::tick);if(i==0)forcedAllocation();engine->tick(input[2*i],input[2*i+1],output[2*i],output[2*i+1],c);}
            const auto o=engine->observation();
            maxModelFailure=std::max(maxModelFailure,o.modelFailures);maxFilterFailure=std::max(maxFilterFailure,o.filterFailures);
            maxFuture=std::max(maxFuture,o.futureReadAttempts);maxStale=std::max(maxStale,o.staleReadAttempts);
            if(!std::isfinite(output[2*i])||!std::isfinite(output[2*i+1]))++nonfinite;
        }
    }
    const auto final=engine->observation();
    // A second reset exercises initialized/hot histories; no more output follows.
    reset(*engine,c);
    auto* file=std::fopen(argv[11],"w");if(!file)return 6;
    std::fprintf(file,"{\"schema\":\"voxshift-rolling100-agent033-control-probe-v1\",\"frames\":%zu,\"rate\":%d,\"block\":%d,\"profile\":%d,\"latency_samples\":%d,"
        "\"tick_cpp_allocations\":%llu,\"tick_cpp_deallocations\":%llu,\"reset_cpp_allocations\":%llu,\"reset_cpp_deallocations\":%llu,"
        "\"nonfinite_output_frames\":%llu,\"maximum_model_failures\":%llu,\"maximum_filter_failures\":%llu,\"maximum_future_reads\":%llu,\"maximum_stale_reads\":%llu,\"model_updates\":%llu,\"voiced_samples\":%llu,"
        "\"controls\":{\"pitch\":%.17g,\"formant\":%.17g,\"drive\":%.17g,\"mix\":%.17g,\"gain\":%.17g,\"bypass\":%s,\"mode\":%d,\"link\":%s},\"forced_allocation_control\":%s}\n",
        frames,rate,block,profile,engine->latencySamples(),
        (unsigned long long)allocation[1],(unsigned long long)deallocation[1],(unsigned long long)allocation[2],(unsigned long long)deallocation[2],
        (unsigned long long)nonfinite,(unsigned long long)maxModelFailure,(unsigned long long)maxFilterFailure,(unsigned long long)maxFuture,(unsigned long long)maxStale,
        (unsigned long long)final.modelUpdates,(unsigned long long)final.voicedSamples,
        double(c.pitch),double(c.formant),double(c.drive),double(c.mix),double(c.gain),c.bypass?"true":"false",c.mode,c.link?"true":"false",
        VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION?"true":"false");std::fclose(file);
    return std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size()?0:7;
}
