// Source-only blocked34 port of the frozen087 probe; DSP Lab owns transport/scratch.
// CLI: pitchSt formantSt rate block inPlace stemsPath observationsPath inputPath
//      [exactAcceptedLinearGain]. Input/output are raw interleaved stereo f32.
// Stems are output-aligned interleaved rows in the documented order below;
// observations are sparse f64 rows in current-model time, not stem time.
#include <VoxShiftRenderer.h>
#include <memory>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <cfenv>
#include <type_traits>
#if defined(__SSE__)
#include <xmmintrin.h>
#endif
static_assert(std::is_same<voxshift_detail::SelectedEngine,vox::RealtimeEngine>::value,
              "This probe qualifies actual common rolling, not guided stereo");
static_assert(VOXSHIFT_RESEARCH_PITCH_BACKEND==6,"Actual backend6 required");
static_assert(VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT==1,"Actual full28 snapshot1 required");
static std::uint64_t controlWord(){
#if defined(__aarch64__) || defined(__arm64__)
    std::uint64_t value;asm volatile("mrs %0, fpcr":"=r"(value));return value;
#elif defined(__SSE__)
    return std::uint64_t(_mm_getcsr()&~0x3fU);
#else
    return std::uint64_t(std::fegetround());
#endif
}

using ObservationRow=std::array<double,35>;
using StemRow=std::array<float,10>;

static ObservationRow observe(int frame,const vox::RealtimeObservation& d){
    return {{double(frame),double(d.samples),double(d.modelUpdates),double(d.modelFailures),
        double(d.pitchUpdates),double(d.voicedSamples),double(d.unmodelledSamples),
        double(d.templateUpdates),double(d.futureReadAttempts),d.sourceHz,d.confidence,
        d.pitchRatio,d.formantRatio,d.warp,d.templateAgeSamples,d.maximumTemplateAgeSamples,
        d.coefficientAgeSamples,double(d.pitchReady),double(d.voiced),double(d.modelValid),
        double(d.templateValid),double(d.latencySamples),double(d.modelOrder),
        double(d.modelWindow),double(d.pitchWindow),double(d.staleReadAttempts),double(d.filterFailures),
        d.periodicExcitationL,d.periodicExcitationR,d.innovationExcitationL,d.innovationExcitationR,
        d.analysisModelErrorL,d.analysisModelErrorR,d.modelGainL,d.modelGainR}};
}

template<class Row> static bool save(const char* path,const std::vector<Row>& rows){
    auto* file=std::fopen(path,"wb");if(!file)return false;
    const auto count=std::fwrite(rows.data(),sizeof(Row),rows.size(),file);
    return std::fclose(file)==0&&count==rows.size();
}

int main(int argc,char** argv){
    if(argc!=9&&argc!=10&&argc!=13&&argc!=16)return 2;
    const auto beforeControl=controlWord();
    if(std::fegetround()!=FE_TONEAREST)return 21;
    vox::Controls controls;
    controls.pitch=std::strtof(argv[1],nullptr);controls.formant=std::strtof(argv[2],nullptr);
    const int rate=std::atoi(argv[3]),block=std::atoi(argv[4]);
    const bool inPlace=std::atoi(argv[5])!=0;
    controls.gain=argc>=10?std::strtof(argv[9],nullptr):1.f;
    const int controlFrame=argc>=13?std::atoi(argv[10]):-1;
    const float afterPitch=argc>=13?std::strtof(argv[11],nullptr):controls.pitch;
    const float afterFormant=argc>=13?std::strtof(argv[12],nullptr):controls.formant;
    const int initialMode=argc==16?std::atoi(argv[13]):0;
    const int afterMode=argc==16?std::atoi(argv[14]):initialMode;
    const int resetFrame=argc==16?std::atoi(argv[15]):-1;
    if(initialMode<0||initialMode>2||afterMode<0||afterMode>2)return 22;
    controls.mix=1.f;controls.drive=0.f;controls.mode=initialMode;controls.link=false;controls.bypass=false;
    if(!std::isfinite(controls.pitch)||!std::isfinite(controls.formant)
       ||!std::isfinite(controls.gain)||controls.gain<=0||rate<8000||rate>192000||block<1)return 3;
    auto* file=std::strcmp(argv[8],"-")?std::fopen(argv[8],"rb"):stdin;
    if(!file)return 4;
    std::vector<float> input;std::array<float,4096> buffer{};
    while(const auto n=std::fread(buffer.data(),sizeof(float),buffer.size(),file))
        input.insert(input.end(),buffer.begin(),buffer.begin()+n);
    if(file!=stdin)std::fclose(file);
    if(input.empty()||input.size()%2)return 5;
    const int frames=int(input.size()/2);
    std::vector<float> output(input.size());
    std::vector<StemRow> stems(std::size_t(frames),StemRow{});
    std::vector<ObservationRow> observations;observations.reserve(std::size_t(frames/16+2));
    using NodeRow=std::array<double,48>;std::vector<NodeRow> nodes;
    auto storage=std::make_unique<voxshift_detail::SelectedEngine>();
    auto& engine=*storage;
    const auto settings=voxshift_detail::rollingSettings();
    if(settings.minimumRenderPitchHz!=110.||!settings.adaptivePitchAnalysis)return 23;
    voxshift_detail::prepareSelectedEngine(engine,float(rate));
    engine.reset(controls);
    ObservationRow previous{};double reconstructionError=0,outputStemError=0;
    for(int start=0;start<frames;start+=block)for(int i=start;i<std::min(frames,start+block);++i){
        if(i==controlFrame){controls.pitch=afterPitch;controls.formant=afterFormant;controls.mode=afterMode;}
        if(i==resetFrame)engine.reset(controls);
        const float left=input[2*i],right=input[2*i+1];
        if(inPlace){engine.tick(left,right,input[2*i],input[2*i+1],controls);
            output[2*i]=input[2*i];output[2*i+1]=input[2*i+1];}
        else engine.tick(left,right,output[2*i],output[2*i+1],controls);
        const auto s=engine.stems();
        stems[std::size_t(i)]={{s.periodicL,s.periodicR,s.innovationL,s.innovationR,
            s.wetL,s.wetR,s.dryL,s.dryR,s.outputL,s.outputR}};
        for(float v:stems[std::size_t(i)])if(!std::isfinite(v))return 6;
        reconstructionError=std::max(reconstructionError,double(std::max(
            std::fabs((s.periodicL+s.innovationL)-s.wetL),std::fabs((s.periodicR+s.innovationR)-s.wetR))));
        outputStemError=std::max(outputStemError,double(std::max(
            std::fabs(s.outputL-output[2*i]),std::fabs(s.outputR-output[2*i+1]))));
        const auto row=observe(i,engine.observation());
        for(double v:row)if(!std::isfinite(v))return 7;
        bool changed=i==0||i==frames-1||i%128==0;
        for(int k:{2,3,4,7,8,17,18,19,20,25,26})changed=changed||row[k]!=previous[k];
        if(changed){observations.push_back(row);previous=row;
            const std::array<vox::RealtimeObservation,1> values{{engine.observation()}};
            for(std::size_t node=0;node<values.size();++node){
                NodeRow full{};full[0]=double(node);const auto old=observe(i,values[node]);
                std::copy(old.begin(),old.end(),full.begin()+1);const auto& d=values[node];
                const std::array<double,12> extra{{double(d.pitchEvidenceAgeSamples),double(d.pitchEvidenceOldestAgeSamples),double(d.pitchEvidenceNewestAgeSamples),double(d.pitchProvisional),double(d.pitchConfirmedAvailable),double(d.pitchCrossingYinConflict),double(d.pitchConflictOverrides),double(d.analysisReferenceSwitches),double(d.sourceSupportOldestAgeSamples),double(d.sourceSupportNewestAgeSamples),double(d.phaseTableSize),double(d.pitchConfirmedDespiteCrossingConflict)}};
                std::copy(extra.begin(),extra.end(),full.begin()+36);nodes.push_back(full);}
        }
    }
    if(!save(argv[6],stems)||!save(argv[7],observations)||!save((std::string(argv[7])+".nodes.f64").c_str(),nodes))return 8;
    const auto finalObservation=engine.observation();
    const std::string path=std::string(argv[6])+".json";
    file=std::fopen(path.c_str(),"w");if(!file)return 9;
    std::fprintf(file,"{\"schema\":\"voxshift-realtime-probe-v1\",\"frames\":%d,\"rate\":%d,"
        "\"block\":%d,\"in_place\":%s,\"pitch_st\":%.9g,\"formant_st\":%.9g,"
        "\"latency_samples\":%d,\"accepted_gain_override\":%s,\"accepted_linear_gain\":%.9g,"
        "\"wet_reconstruction_max_absolute_error\":%.17g,\"output_stem_max_absolute_error\":%.17g,"
        "\"target_phase_alignments\":%llu,\"target_phase_unqualified\":%llu,"
        "\"initial_mode\":%d,\"after_mode\":%d,\"reset_frame\":%d,"
        "\"snapshot_flag\":%d,\"fp_control_before\":%llu,\"fp_control_after\":%llu,"
        "\"round_to_nearest_preserved\":%s}\n",
        frames,rate,block,inPlace?"true":"false",double(controls.pitch),double(controls.formant),
        engine.latencySamples(),argc>=10?"true":"false",double(controls.gain),reconstructionError,outputStemError,
        static_cast<unsigned long long>(finalObservation.targetPhaseAlignments),
        static_cast<unsigned long long>(finalObservation.targetPhaseUnqualified),
        initialMode,afterMode,resetFrame,VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT,
        static_cast<unsigned long long>(beforeControl),static_cast<unsigned long long>(controlWord()),
        std::fegetround()==FE_TONEAREST&&controlWord()==beforeControl?"true":"false");
    if(std::fclose(file))return 10;
    // Frozen numerical stem contracts: raw final output is exact; wet addition
    // permits only four float epsilons at unit magnitude, never signal fitting.
    if(outputStemError!=0||reconstructionError>4*1.1920928955078125e-7)return 11;
    if(std::fegetround()!=FE_TONEAREST||controlWord()!=beforeControl)return 24;
    return std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size()?0:12;
}
