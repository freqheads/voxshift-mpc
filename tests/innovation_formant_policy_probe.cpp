#define VOXSHIFT_INNOVATION_TEST_ACCESS 1
#include <InnovationFormantPolicy.h>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>

// VoxShift-specific, opt-in study adapter. Shared LPC, filter and history
// implementations are included by InnovationFormantPolicy, never copied here.
static vox::InnovationFormantSettings studySettings(const char* name){
    vox::InnovationFormantSettings s;
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
    std::size_t candidateOrder=24;
#if VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
    if(std::strcmp(name,"u6-burg-bw0")==0)s.addedBandwidthHz=0.;
    else if(std::strcmp(name,"u6-burg-bw50")==0)s.addedBandwidthHz=50.;
    else if(std::strcmp(name,"u6-burg-bw100")==0)s.addedBandwidthHz=100.;
    else if(std::strcmp(name,"u6-burg-bw200")==0)s.addedBandwidthHz=200.;
    else throw std::invalid_argument("Conditioning build accepts only frozen U6 profiles");
#else
    if(std::strcmp(name,"u5-burg-raw-activity")==0){}
    else if(std::strcmp(name,"u7-burg-order6")==0)candidateOrder=6;
    else if(std::strcmp(name,"u7-burg-order8")==0)candidateOrder=8;
    else if(std::strcmp(name,"u7-burg-order10")==0)candidateOrder=10;
    else if(std::strcmp(name,"u7-burg-order12")==0)candidateOrder=12;
    else throw std::invalid_argument("Raw-activity build accepts only frozen U5/U7 profiles");
#endif
#else
    if(std::strcmp(name,"u4-burg-w512-d0-r9995")!=0)
        throw std::invalid_argument("Burg build accepts only the frozen U4 profile");
#endif
    s.windowSamples=512;s.order=candidateOrder;s.hopSamples=64;
    s.replaySamples=1024;s.crossfadeSamples=64;
    s.relativeDiagonalLoad=0.;s.reflectionLimit=.9995;return s;
#else
    if(std::strcmp(name,"u1")==0)return s;
    if(std::strcmp(name,"u2-w512")==0||std::strcmp(name,"u3-w512-d0-r9995")==0){
        s.windowSamples=512;s.order=24;s.hopSamples=64;
        s.replaySamples=1024;s.crossfadeSamples=64;
        if(std::strcmp(name,"u3-w512-d0-r9995")==0){s.relativeDiagonalLoad=0.;s.reflectionLimit=.9995;}
        return s;
    }
    throw std::invalid_argument("Unknown frozen innovation study profile");
#endif
}

namespace {bool tracking=false;std::uint64_t allocations=0,deallocations=0;}
void* operator new(std::size_t n){if(tracking)++allocations;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(p&&tracking)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t a){if(tracking)++allocations;void* p=nullptr;if(posix_memalign(&p,std::size_t(a),n?n:std::size_t(a)))throw std::bad_alloc();return p;}
void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::align_val_t)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t,std::align_val_t)noexcept{::operator delete(p);}

namespace vox {
struct InnovationFormantTestAccess {
    static void models(FILE* f,const InnovationFormantPolicy& e){
        std::fprintf(f,"{\"current\":%d,\"previous\":%d,\"blend_position\":%zu,\"blending\":%s,\"banks\":[",e.current_,e.previous_,e.blendPosition_,e.blending_?"true":"false");
        for(std::size_t n=0;n<2;++n){
            const auto& b=e.banks_[n];
            std::fprintf(f,"%s{\"valid\":%s,\"capture_sample\":%llu,\"generation\":%llu,\"lambda\":%.17g,\"order\":%zu,\"a\":[",n?",":"",b.valid?"true":"false",(unsigned long long)b.captureSample,(unsigned long long)b.generation,b.lambda,b.model.order);
            for(std::size_t k=0;k<=b.model.order;++k)std::fprintf(f,"%s%.17g",k?",":"",b.model.a[k]);
            std::fputs("]}",f);
        }
        std::fputs("]}",f);
    }
    // Force synthesis rejection AFTER a successful inverse operation.
    static void corrupt(InnovationFormantPolicy& e){e.banks_[std::size_t(e.current_)].lambda=1.;}
    static void held(InnovationFormantPolicy& e,const dsp_lab::runtime::LpcModel& m,double ratio){
        auto& b=e.banks_[0];b={};b.model=m;b.valid=true;b.ratio=ratio;b.lambda=(1.-ratio)/(1.+ratio);b.generation=1;
        e.current_=0;e.previous_=1;e.blending_=false;
        // Hold the independently specified source model. Analysis rejection
        // exercises hold-old-model, rather than replacing the fixed oracle case.
        e.settings_.minimumAnalysisEnergy=std::numeric_limits<double>::max();
    }
};
}

static float sample(int n){return float(.1*std::sin(.10471975511965977*n)+.06*std::sin(.20943951023931953*n)+.03*std::sin(.41887902047863906*n)+.009*std::sin(.731913*n));}
static void stats(FILE* f,const vox::InnovationFormantObservation& o){
    std::fprintf(f,"{\"samples\":%llu,\"accepted_models\":%llu,\"rejected_models\":%llu,\"quiet_models\":%llu,\"replay_failures\":%llu,\"audio_failures\":%llu,\"raw_fallback_samples\":%llu,\"neutral_samples\":%llu,\"processed_model_samples\":%llu,\"generation\":%llu,\"model_age_samples\":%llu,\"last_replay_samples\":%zu,\"model_valid\":%s,\"lambda\":%.17g,\"held_ratio\":%.17g,\"analysis_energy\":%.17g,\"prediction_error\":%.17g,\"observed_residual_mse\":%.17g,\"input_peak\":%.17g,\"output_peak\":%.17g,\"candidate_peak\":%.17g",
        (unsigned long long)o.samples,(unsigned long long)o.acceptedModels,(unsigned long long)o.rejectedModels,(unsigned long long)o.quietModels,(unsigned long long)o.replayFailures,(unsigned long long)o.audioFailures,(unsigned long long)o.rawFallbackSamples,(unsigned long long)o.neutralSamples,(unsigned long long)o.processedModelSamples,(unsigned long long)o.generation,(unsigned long long)o.modelAgeSamples,o.lastReplaySamples,o.modelValid?"true":"false",o.lambda,o.heldRatio,o.analysisEnergy,o.predictionError,o.observedResidualMse,o.inputPeak,o.outputPeak,o.filterCandidatePeak);
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
    std::fprintf(f,",\"burg\":{\"fits\":%llu,\"fit_failures\":%llu,\"clipped_stages\":%llu,\"last_clipped_stages\":%zu,\"maximum_absolute_raw_reflection\":%.17g,\"last_initial_mean_square\":%.17g,\"last_reflection\":[",
        (unsigned long long)o.burgFits,(unsigned long long)o.burgFitFailures,
        (unsigned long long)o.burgClippedStages,o.burgLastClippedStages,
        o.burgMaximumAbsoluteRawReflection,o.burgLastInitialMeanSquare);
    for(std::size_t i=0;i<o.burgLastReflection.size();++i)
        std::fprintf(f,"%s%.17g",i?",":"",o.burgLastReflection[i]);
    std::fputs("]}",f);
#endif
#if VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE
    std::fprintf(f,",\"raw_window_energy\":%.17g,\"raw_quiet_models\":%llu",o.rawWindowEnergy,(unsigned long long)o.rawQuietModels);
#endif
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
    std::fprintf(f,",\"conditioning\":{\"models\":%llu,\"failures\":%llu,\"added_bandwidth_hz\":%.17g,\"pole_radius_scale\":%.17g}",(unsigned long long)o.conditionedModels,(unsigned long long)o.conditioningFailures,o.addedBandwidthHz,o.bandwidthPoleRadiusScale);
#endif
    std::fputc('}',f);
}
static int lifecycle(const vox::InnovationFormantSettings& settings){
    tracking=true;void* volatile p=::operator new(32);::operator delete(p);tracking=false;
    const bool positive=allocations==1&&deallocations==1;
    vox::InnovationFormantPolicy a,b,c,zero;
    a.prepare(48000,settings);b.prepare(48000,settings);c.prepare(48000,settings);zero.prepare(48000,settings);
    bool setup=true;int rejected=0;
    for(double rate:{0.,7999.,192001.,std::numeric_limits<double>::quiet_NaN()})try{a.prepare(rate);setup=false;}catch(const std::invalid_argument&){++rejected;}
    for(int i=0;i<9;++i){auto s=settings;
        if(i==0)s.order=0;if(i==1)s.order=25;if(i==2)s.windowSamples=settings.order;if(i==3)s.windowSamples=513;
        if(i==4)s.replaySamples=2049;if(i==5)s.crossfadeSamples=s.hopSamples+1;if(i==6)s.relativeDiagonalLoad=-1;
        if(i==7)s.reflectionLimit=1;if(i==8)s.minimumAnalysisEnergy=0;
        try{a.prepare(44100,s);setup=false;}catch(const std::invalid_argument&){++rejected;}
    }
    setup=setup&&rejected==13&&a.observation().sampleRate==48000;
    bool neutral=true,antisymmetric=true,oneSided=true,finite=true,reset=true,detached=true,partition=true;
    allocations=deallocations=0;tracking=true;
    for(int i=0;i<12000;++i){const float x=sample(i),y=a.tick(x,1.);neutral=neutral&&std::memcmp(&x,&y,sizeof(float))==0;}
    a.reset();b.reset();
    for(int i=0;i<18000;++i){const float x=i<12000?sample(i):0.f;const float y=a.tick(x,.5),z=b.tick(-x,.5);antisymmetric=antisymmetric&&(y==-z);oneSided=oneSided&&(zero.tick(0.f,.5)==0.f);finite=finite&&std::isfinite(y)&&std::isfinite(z);}
    const auto quietBefore=a.observation();const auto heldModel=a.model();
    for(int i=0;i<128;++i)a.tick(0.f,2.);
    const bool quietHolds=a.observation().modelValid&&a.observation().quietModels>quietBefore.quietModels&&a.observation().modelAgeSamples>1000
        &&a.observation().generation==quietBefore.generation&&a.model().a==heldModel.a&&a.observation().heldRatio==.5;
    a.reset();b.reset();
    // Different caller partitions cannot change this sample-clocked policy.
    int n=0;for(int block:{1,37,128,511,37,511,128,37,1})for(int j=0;j<block;++j,++n){const float x=sample(n);partition=partition&&(a.tick(x,2.)==b.tick(x,2.));}
    const auto saved=a.observation();auto model=a.model();model.a[1]=123.;auto copiedSettings=a.settings();copiedSettings.order=1;
    detached=a.model().a[1]!=model.a[1]&&a.settings().order==settings.order&&a.observation().generation==saved.generation;
    a.reset();b.reset();
    for(int i=0;i<4000;++i)reset=reset&&(a.tick(sample(i),2.)==b.tick(sample(i),2.));
    const auto failures=a.observation().audioFailures;vox::InnovationFormantTestAccess::corrupt(a);
    const float faultInput=.17f,fault=a.tick(faultInput,2.);
    const bool failure=fault==faultInput&&!a.observation().modelValid&&a.observation().audioFailures==failures+1&&a.observation().generation==0;
    for(int i=0;i<500;++i)a.tick(sample(i),2.);
    const auto nan=a.tick(std::numeric_limits<float>::quiet_NaN(),2.);
    const bool sanitation=nan==0.f&&!a.observation().modelValid&&a.observation().nonfiniteInputs==1&&a.observation().generation==0;
    bool invalidRatio=true;for(double r:{.49,2.01,std::numeric_limits<double>::infinity()})invalidRatio=invalidRatio&&(a.tick(.13f,r)==.13f);
    invalidRatio=invalidRatio&&a.observation().invalidRatios==3;
    a.reset();for(int i=0;i<4000;++i)a.tick(sample(i),2.);a.reset();c.reset();
    for(int i=0;i<4000;++i)reset=reset&&(a.tick(sample(i),2.)==c.tick(sample(i),2.));
    const bool noalloc=allocations==0&&deallocations==0;tracking=false;
    const bool ok=positive&&setup&&neutral&&antisymmetric&&oneSided&&finite&&quietHolds&&partition&&detached&&reset&&failure&&sanitation&&invalidRatio&&noalloc;
    std::printf("{\"passed\":%s,\"allocation_positive_control\":%s,\"invalid_setup_preserves_state\":%s,\"neutral_float_exact\":%s,\"antisymmetry_exact\":%s,\"one_sided_zero_exact\":%s,\"finite_tails\":%s,\"quiet_rejection_holds_model\":%s,\"partition_exact\":%s,\"detached_snapshots\":%s,\"reset_exact\":%s,\"audio_fault_pair_recovery\":%s,\"nonfinite_reset\":%s,\"invalid_ratio_raw\":%s,\"no_processing_cpp_allocations\":%s,\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu}\n",ok?"true":"false",positive?"true":"false",setup?"true":"false",neutral?"true":"false",antisymmetric?"true":"false",oneSided?"true":"false",finite?"true":"false",quietHolds?"true":"false",partition?"true":"false",detached?"true":"false",reset?"true":"false",failure?"true":"false",sanitation?"true":"false",invalidRatio?"true":"false",noalloc?"true":"false",(unsigned long long)allocations,(unsigned long long)deallocations);
    return ok?0:1;
}
static int safety(const vox::InnovationFormantSettings& settings){
    bool finite=true,partition=true,oneSided=true,neutral=true,latency=true,reset=true;
    std::uint64_t failureCount=0,sanitized=0;
    // These are sample adapter checks, not a native/VST3/device host claim.
    for(double rate:{8000.,44100.,48000.,96000.,192000.}){
        vox::InnovationFormantPolicy a,b,z,control;
        a.prepare(rate,settings);b.prepare(rate,settings);z.prepare(rate,settings);control.prepare(rate,settings);
        latency=latency&&a.latencySamples()==0&&a.observation().latencySamples==0;
        allocations=deallocations=0;tracking=true;
        int n=0;
        for(int block:{1,37,128,511,1,37,128,511,511,128,37,1,511,128,37,1,511,511,511,511}){
            for(int i=0;i<block;++i,++n){
                const float x=n<2048?sample(n)*.25f:0.f;
                const double r=n<700?.5:(n<1400?2.:1.);
                const float y=a.tick(x,r),other=b.tick(x,r);
                finite=finite&&std::isfinite(y)&&std::isfinite(other);
                partition=partition&&y==other;oneSided=oneSided&&z.tick(0.f,r)==0.f;
                if(r==1.)neutral=neutral&&std::memcmp(&x,&y,sizeof(float))==0;
            }
        }
        for(float invalid:{std::numeric_limits<float>::infinity(),-std::numeric_limits<float>::infinity(),std::numeric_limits<float>::quiet_NaN()}){
            const float y=a.tick(invalid,2.);
            finite=finite&&y==0.f&&!a.observation().modelValid&&a.observation().generation==0;
        }
        sanitized+=a.observation().nonfiniteInputs;
        a.reset();control.reset();
        for(int i=0;i<2048;++i)reset=reset&&a.tick(sample(i)*.25f,.5)==control.tick(sample(i)*.25f,.5);
        failureCount+=a.observation().audioFailures+b.observation().audioFailures;
        const bool noalloc=allocations==0&&deallocations==0;
        tracking=false;if(!noalloc)return 1;
    }
    const bool ok=finite&&partition&&oneSided&&neutral&&latency&&reset&&failureCount==0&&sanitized==15;
    std::printf("{\"passed\":%s,\"finite_automation_and_tails\":%s,\"caller_partition_exact\":%s,\"opposite_channel_zero_exact\":%s,\"neutral_automation_exact\":%s,\"zero_output_queue_readback\":%s,\"reset_output_exact\":%s,\"ordinary_audio_failures\":%llu,\"sanitized_inputs\":%llu,\"no_processing_cpp_allocations\":true,\"rates_hz\":[8000,44100,48000,96000,192000]}\n",ok?"true":"false",finite?"true":"false",partition?"true":"false",oneSided?"true":"false",neutral?"true":"false",latency?"true":"false",reset?"true":"false",(unsigned long long)failureCount,(unsigned long long)sanitized);
    return ok?0:1;
}
int main(int argc,char** argv){
    if(argc<3)return 2;
    vox::InnovationFormantSettings settings;
    try{settings=studySettings(argv[2]);}catch(const std::invalid_argument&){return 2;}
    if(std::strcmp(argv[1],"settings")==0){
        std::printf("{\"window_samples\":%zu,\"order\":%zu,\"hop_samples\":%zu,\"replay_samples\":%zu,\"crossfade_samples\":%zu}\n",settings.windowSamples,settings.order,settings.hopSamples,settings.replaySamples,settings.crossfadeSamples);return 0;
    }
    if(std::strcmp(argv[1],"model-settings")==0){
        std::printf("{\"relative_diagonal_load\":%.17g,\"reflection_limit\":%.17g,\"minimum_windowed_energy\":%.17g,\"maximum_filter_magnitude\":%.17g}\n",settings.relativeDiagonalLoad,settings.reflectionLimit,settings.minimumAnalysisEnergy,settings.maximumFilterMagnitude);return 0;
    }
    if(std::strcmp(argv[1],"analyzer")==0){
#if VOXSHIFT_INNOVATION_BURG_ANALYSIS
        std::printf("{\"strategy\":\"burg\",\"VOXSHIFT_INNOVATION_BURG_ANALYSIS\":1,\"relative_diagonal_load_policy\":\"unused; zero declared\",\"scratch_capacity\":512,\"long_double_digits\":%d,\"long_double_bytes\":%zu}\n",std::numeric_limits<long double>::digits,sizeof(long double));
#else
        std::puts("{\"strategy\":\"autocorrelation-yule-walker\",\"VOXSHIFT_INNOVATION_BURG_ANALYSIS\":0}");
#endif
        return 0;
    }
    if(std::strcmp(argv[1],"eligibility")==0){
        std::printf("{\"VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE\":%d,\"minimum_raw_window_energy\":%.17g}\n",VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE,settings.minimumAnalysisEnergy);return 0;
    }
    if(std::strcmp(argv[1],"conditioning")==0){
#if VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING
        const double gamma=std::exp(-3.1415926535897932384626433832795*settings.addedBandwidthHz/48000.);
        std::printf("{\"VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING\":1,\"added_bandwidth_hz\":%.17g,\"pole_radius_scale\":%.17g}\n",settings.addedBandwidthHz,gamma);
#else
        std::puts("{\"VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING\":0}");
#endif
        return 0;
    }
    if(std::strcmp(argv[1],"lifecycle")==0)return lifecycle(settings);
    if(std::strcmp(argv[1],"safety")==0)return safety(settings);
    if(argc<4)return 2;
    const double ratio=std::strtod(argv[3],nullptr);
    vox::InnovationFormantPolicy left,right;left.prepare(48000,settings);right.prepare(48000,settings);
    if(std::strcmp(argv[1],"fixed")==0){
        if(argc<5||argc>6)return 2;FILE* f=std::fopen(argv[4],"r");if(!f)return 2;
        dsp_lab::runtime::LpcModel m;m.valid=true;m.predictionError=1;
        if(std::fscanf(f,"%zu",&m.order)!=1||m.order>m.maxOrder){std::fclose(f);return 2;}
        for(std::size_t i=0;i<=m.order;++i)if(std::fscanf(f,"%lf",&m.a[i])!=1){std::fclose(f);return 2;}
        std::fclose(f);vox::InnovationFormantTestAccess::held(left,m,ratio);vox::InnovationFormantTestAccess::held(right,m,ratio);
    }
    std::array<float,2> in{},out{};
    FILE* models=nullptr;std::uint64_t frame=0;
    if(std::strcmp(argv[1],"models")==0){if(argc!=6)return 2;models=std::fopen(argv[5],"w");if(!models)return 4;std::fputc('[',models);}
    bool comma=false;
    while(std::fread(in.data(),sizeof(float),2,stdin)==2){
        out[0]=left.tick(in[0],ratio);out[1]=right.tick(in[1],ratio);if(std::fwrite(out.data(),sizeof(float),2,stdout)!=2)return 3;
        ++frame;
        if(models&&(frame==95936||frame==96000||frame==96004||frame==96005||frame==96010)){
            std::fprintf(models,"%s{\"frame_one_based\":%llu,\"left\":",comma?",":"",(unsigned long long)frame);comma=true;
            vox::InnovationFormantTestAccess::models(models,left);std::fputs(",\"right\":",models);vox::InnovationFormantTestAccess::models(models,right);std::fputc('}',models);
        }
    }
    if(models){std::fputs("]\n",models);std::fclose(models);}
    const int statsArgument=std::strcmp(argv[1],"fixed")==0?5:4;
    FILE* diagnostic=argc>statsArgument?std::fopen(argv[statsArgument],"w"):stderr;
    if(!diagnostic)return 4;
    std::fputs("{\"left\":",diagnostic);stats(diagnostic,left.observation());std::fputs(",\"right\":",diagnostic);stats(diagnostic,right.observation());std::fputs("}\n",diagnostic);
    if(diagnostic!=stderr)std::fclose(diagnostic);return 0;
}
