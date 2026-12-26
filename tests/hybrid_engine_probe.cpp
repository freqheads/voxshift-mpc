// Actual complete RealtimeEngine functional/replay probe. No benchmark clocks.
// Plugin-specific lifecycle/controls/observations; DSP Lab owns stream transport,
// optional absolute callback pacing, numerical metrics and provenance externally.
// CLI: RATE PARTITION SCENARIO METADATA [INPUT|-]
//      [PITCH FORMANT MODE DRIVE MIX GAIN LINK BYPASS]
// SCENARIO: fixed|neutral|dry|bypass|automation|reset|nonfinite|reprepare|
//           suspend-restart ; append -paced for actual delivery opportunity,
//           or -oracle for the deterministic same-sample TEST-ONLY YIN stage.
// Controls use engine units: semitones, mode0..2, Drive/Mix/Gain linear.
// stdout is complete stereo interleaved float32 audio; JSON goes to METADATA.
#include "VoxShiftRenderer.h"
#include "mpc_plugin.h"
#include <dsp_lab/callback_cadence.hpp>
#include <dsp_lab/runtime_profile.hpp> // Shared JSON string escaping, outside processing.
#include <algorithm>
#include <array>
#include <cmath>
#include <cfenv>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <fstream>
#include <iomanip>
#include <memory>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER
#error Hybrid_engine_probe_requires_common_rolling_renderer
#endif
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER && (!defined(VOXSHIFT_HYBRID_TEST_ACCESS) || !VOXSHIFT_HYBRID_TEST_ACCESS)
#error Hybrid_engine_probe_requires_explicit_test_access
#endif

namespace {
using Engine=vox::RealtimeEngine;
constexpr std::uint64_t hashSeed=1469598103934665603ULL;
void hashWord(std::uint64_t& h,std::uint64_t v)noexcept{h^=v;h*=1099511628211ULL;}
// Readback only; the production framework scope owns the denormal policy.
std::uint64_t fpControl()noexcept{
#if defined(__aarch64__)
    std::uint64_t v=0;__asm__ __volatile__("mrs %0, fpcr":"=r"(v));return v;
#elif defined(__arm__)
    std::uint32_t v=0;__asm__ __volatile__("vmrs %0, fpscr":"=r"(v));return v&~std::uint32_t(0x9f);
#elif defined(__SSE__) || defined(__x86_64__)
    std::uint32_t v=0;__asm__ __volatile__("stmxcsr %0":"=m"(v));return v&~std::uint32_t(0x3f);
#else
    return 0;
#endif
}
constexpr bool fpControlSupported=
#if defined(__aarch64__) || defined(__arm__) || defined(__SSE__) || defined(__x86_64__)
    true;
#else
    false;
#endif
struct ScopedNearest{
    int saved=std::fegetround();
    ScopedNearest(){if(saved==-1||std::fesetround(FE_TONEAREST))throw std::runtime_error("Cannot establish probe RNE");}
    ~ScopedNearest(){if(saved!=-1)(void)std::fesetround(saved);}
};
struct ProductionFpScope{ScopedNearest nearest;mpc::ScopedDenormalsOff denormals;};
template<class T>std::uint64_t bits(T value)noexcept{
    if constexpr(std::is_same<T,double>::value){std::uint64_t v=0;std::memcpy(&v,&value,sizeof v);return v;}
    else if constexpr(std::is_same<T,float>::value){std::uint32_t v=0;std::memcpy(&v,&value,sizeof v);return v;}
    else return std::uint64_t(value);
}
// Explicit fields avoid unspecified struct padding. Add new observer fields here
// when the detached public observation contract changes. Unused words are zero.
using ObservationBits=std::array<std::uint64_t,128>;
ObservationBits observationBits(const vox::RealtimeObservation& o)noexcept{
    ObservationBits b{};std::size_t n=0;
    const auto add=[&](auto value)noexcept{b[n++]=bits(value);};
#define FIELD(name) add(o.name)
    FIELD(samples);FIELD(modelUpdates);FIELD(modelFailures);FIELD(pitchUpdates);
    FIELD(voicedSamples);FIELD(unmodelledSamples);FIELD(templateUpdates);
    FIELD(futureReadAttempts);FIELD(staleReadAttempts);FIELD(filterFailures);
    FIELD(sourceHz);FIELD(confidence);FIELD(pitchRatio);FIELD(formantRatio);FIELD(warp);FIELD(analysisAlpha);
    FIELD(templateAgeSamples);FIELD(maximumTemplateAgeSamples);FIELD(coefficientAgeSamples);FIELD(analysisWindowEvidenceAgeSamples);
    FIELD(periodicExcitationL);FIELD(periodicExcitationR);FIELD(innovationExcitationL);FIELD(innovationExcitationR);
    FIELD(analysisModelErrorL);FIELD(analysisModelErrorR);FIELD(modelGainL);FIELD(modelGainR);
    FIELD(tableGeneration);FIELD(targetTableUpdates);FIELD(targetPhaseAlignments);FIELD(targetPhaseUnqualified);
    FIELD(sourcePhaseStatus);
    for(std::size_t c=0;c<2;++c){add(o.sourcePhaseC1.coefficient[c].real());add(o.sourcePhaseC1.coefficient[c].imag());add(o.sourcePhaseC1.peakMagnitude[c]);}
    FIELD(sourcePhaseSeeds);FIELD(sourcePhaseAdvances);FIELD(sourcePhaseReseeds);
    FIELD(sourcePhaseFailures);FIELD(sourcePhaseFallbacks);FIELD(sourcePhaseTargetFailures);
    FIELD(sourcePhaseGapFailures);FIELD(sourcePhaseIncrementFailures);FIELD(sourcePhaseClockFailures);
    FIELD(sourcePhaseMissingFundamental);FIELD(sourcePhaseIncoherent);FIELD(sourcePhaseUnvoicedBreaks);FIELD(sourcePhaseCappedSamples);
    FIELD(sourcePhaseCaptureSample);FIELD(sourcePhaseIntervalSamples);
    FIELD(sourcePhaseOffset);FIELD(sourcePhaseTargetOffset);FIELD(sourcePhaseLogicalKappaCycles);
    FIELD(sourcePhaseDeltaBetaCycles);FIELD(sourcePhaseIntervalMeanScale);FIELD(sourcePhaseCoherence);
    FIELD(sourcePhaseContributingChannels);FIELD(sourcePhaseEnabled);FIELD(sourcePhaseQualified);FIELD(sourcePhaseRecoveryRequired);
    FIELD(sourcePhaseTargetQualified);FIELD(sourcePhaseClockUncapped);
    FIELD(sourceTableAgeSamples);FIELD(targetTableAgeSamples);FIELD(controlTableAgeSamples);
    FIELD(sourceSupportOldestAgeSamples);FIELD(sourceSupportNewestAgeSamples);FIELD(tableBlendWeight);
    FIELD(pitchSource);FIELD(pitchEvidenceAgeSamples);FIELD(pitchEvidenceOldestAgeSamples);FIELD(pitchEvidenceNewestAgeSamples);
    FIELD(pitchYinConfidence);FIELD(pitchCrossingConsistency);FIELD(pitchWaveformAgreement);
    FIELD(pitchProvisional);FIELD(pitchIntegerMultipleAmbiguity);FIELD(pitchLowerFundamentalUnexcluded);
    FIELD(pitchProvisionalAvailable);FIELD(pitchConfirmedAvailable);FIELD(pitchCrossingYinConflict);
    FIELD(pitchConfirmedDespiteCrossingConflict);FIELD(pitchConflictOverrides);
    FIELD(analysisReferenceChannel);FIELD(analysisReferenceSwitches);FIELD(analysisReferenceInvalidFrames);
    FIELD(pitchReady);FIELD(voiced);FIELD(modelValid);FIELD(templateValid);
    FIELD(latencySamples);FIELD(modelOrder);FIELD(modelWindow);FIELD(pitchWindow);FIELD(phaseTableSize);
#undef FIELD
    b.back()=n;return b;
}
std::array<std::uint64_t,10> stemBits(const vox::RealtimeStems& s)noexcept{
    return {{bits(s.periodicL),bits(s.periodicR),bits(s.innovationL),bits(s.innovationR),
             bits(s.wetL),bits(s.wetR),bits(s.dryL),bits(s.dryR),bits(s.outputL),bits(s.outputR)}};
}
struct Summary{
    std::uint64_t observationHash=hashSeed,stemsHash=hashSeed,outputHash=hashSeed;
    std::uint64_t phaseHash=hashSeed,callbackPhaseHash=hashSeed,callbackPhaseRows=0;
    std::uint64_t confirmed=0,provisional=0,unavailable=0,modelled=0,firstProvisional=0,firstConfirmed=0,firstModel=0;
    std::uint64_t maxEvidenceAge=0,future=0,stale=0,filter=0,modelFailures=0,nonfinite=0,epochMismatch=0;
    double maxPitchSupport=0,maxSourceSupport=0,maxSourceTableAge=0,maxTargetTableAge=0;
    std::array<double,2> peak{},energy{},dryDifferenceEnergy{};
    struct PhasePoint{std::uint64_t sourceSample=0;double sourceHz=0,input=0,output=0;};
    PhasePoint firstConfirmedPhase{},firstModelPhase{},lastPhase{};
    double minimumSourceHz=std::numeric_limits<double>::infinity(),maximumSourceHz=0;
    double minimumInputPhase=1,maximumInputPhase=0,minimumOutputPhase=1,maximumOutputPhase=0;
    void phase(const Engine& engine,bool callback=false)noexcept{
        const auto p=engine.pitchGuidance();auto& h=callback?callbackPhaseHash:phaseHash;
        hashWord(h,p.sampleIndex);hashWord(h,bits(p.sourceHz));hashWord(h,bits(p.inputPhase));hashWord(h,bits(p.outputPhase));
        hashWord(h,p.capture.serial);hashWord(h,p.capture.due);if(callback){++callbackPhaseRows;return;}
        lastPhase={p.sampleIndex,p.sourceHz,p.inputPhase,p.outputPhase};
        minimumSourceHz=std::min(minimumSourceHz,p.sourceHz);maximumSourceHz=std::max(maximumSourceHz,p.sourceHz);
        minimumInputPhase=std::min(minimumInputPhase,p.inputPhase);maximumInputPhase=std::max(maximumInputPhase,p.inputPhase);
        minimumOutputPhase=std::min(minimumOutputPhase,p.outputPhase);maximumOutputPhase=std::max(maximumOutputPhase,p.outputPhase);
    }
    void collect(std::size_t frame,const Engine& engine,const std::array<float,2>& output,float left,float right)noexcept{
        const auto o=engine.observation();const auto encoded=observationBits(o);
        phase(engine);
        for(auto v:encoded)hashWord(observationHash,v);for(auto v:stemBits(engine.stems()))hashWord(stemsHash,v);
        confirmed+=o.pitchConfirmedAvailable;provisional+=o.pitchProvisionalAvailable;unavailable+=!o.pitchConfirmedAvailable&&!o.pitchProvisionalAvailable;
        modelled+=o.modelValid;if(o.pitchProvisionalAvailable&&!firstProvisional)firstProvisional=frame+1;
        if(o.pitchConfirmedAvailable&&!firstConfirmed){firstConfirmed=frame+1;firstConfirmedPhase=lastPhase;}
        if(o.modelValid&&!firstModel){firstModel=frame+1;firstModelPhase=lastPhase;}
        maxEvidenceAge=std::max(maxEvidenceAge,o.pitchEvidenceAgeSamples);maxPitchSupport=std::max(maxPitchSupport,o.pitchEvidenceOldestAgeSamples);
        maxSourceSupport=std::max(maxSourceSupport,o.sourceSupportOldestAgeSamples);maxSourceTableAge=std::max(maxSourceTableAge,o.sourceTableAgeSamples);
        maxTargetTableAge=std::max(maxTargetTableAge,o.targetTableAgeSamples);future=std::max(future,o.futureReadAttempts);
        stale=std::max(stale,o.staleReadAttempts);filter=std::max(filter,o.filterFailures);modelFailures=std::max(modelFailures,o.modelFailures);
        const float inputs[2]={left,right};
        for(std::size_t c=0;c<2;++c){const auto value=output[c];hashWord(outputHash,bits(value));
            if(!std::isfinite(value)){++nonfinite;continue;}peak[c]=std::max(peak[c],std::abs(double(value)));energy[c]+=double(value)*value;
            // Exact input sanitation used by the complete engine, only for a descriptive raw residual.
            const double dry=std::isfinite(inputs[c])?std::clamp(double(inputs[c]),-8.,8.):0.;
            const double difference=double(value)-dry;dryDifferenceEnergy[c]+=difference*difference;}
    }
};
vox::Controls controls(const std::string& scenario,std::size_t frame,int rate,const vox::Controls& base){
    auto c=base;
    if(scenario=="neutral")return vox::Controls{};
    if(scenario=="dry"){c.mix=0;c.gain=1;}
    if(scenario=="bypass")c.bypass=true;
    if(scenario=="automation"){
        const auto epoch=frame/std::size_t(std::max(1,int(rate*.031)));
        constexpr float p[5]={-12,-5,0,7,12},f[5]={12,5,0,-3,-12};
        c.pitch=p[epoch%5];c.formant=f[(epoch/2)%5];c.mode=int((epoch/3)%3);
        c.drive=float(epoch%4)/3.f;c.mix=epoch%4==2?.35f:1.f;c.gain=epoch%3==1?.5f:1.f;
        c.link=epoch%7==4;c.bypass=epoch%9==6;
    }
    return c;
}
void inputAt(const std::vector<float>& input,std::size_t frame,const std::string& scenario,float& left,float& right){
    left=input[2*frame];right=input[2*frame+1];
    if(scenario=="nonfinite"){
        if(frame==13)left=std::numeric_limits<float>::quiet_NaN();if(frame==17)right=std::numeric_limits<float>::infinity();
        if(frame==21)left=-std::numeric_limits<float>::infinity();if(frame==25)right=1.e20f;if(frame==29)left=-1.e20f;
    }
}
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
struct Event{std::size_t frame=0;std::uint64_t sourceNow=0;vox::HybridVoiceYinResponse response{};};
struct Transcript{
    std::vector<Event> events;std::size_t used=0,frame=0;bool overflow=false;
    static void accepted(void* context,const vox::HybridVoiceYinResponse& response,std::uint64_t sourceNow)noexcept{
        auto& self=*static_cast<Transcript*>(context);
        if(self.used==self.events.size()){self.overflow=true;return;}
        self.events[self.used++]={self.frame,sourceNow,response};
    }
};
// Lossless policy-data export, only AFTER processing/stop/in-memory replay.
// This never serializes C++ object bytes, padding, samples or inactive events.
// The controller must bind the resulting file SHA256 to actual source/header,
// compiler/flags and executable SHA256 in its immutable per-run manifest.
void writeDeliveryTranscript(const std::string& path,const Transcript& transcript,
                             int rate,int block,std::size_t frames,int argc,char** argv){
    std::ofstream out(path,std::ios::binary|std::ios::trunc);
    if(!out)throw std::runtime_error("Delivery transcript open failed");
    const auto text=[&](const std::string& value){dsp_lab::profile::jsonString(out,value);};
    const auto f64=[&](double value){out<<'"'<<std::hex<<std::setw(16)<<std::setfill('0')<<bits(value)<<std::dec<<'"';};
    const auto yin=[&](const dsp_lab::runtime::RollingYinResult& r){
        out<<"{\"ready\":"<<(r.ready?"true":"false")<<",\"voiced\":"<<(r.voiced?"true":"false")
           <<",\"updated\":"<<(r.updated?"true":"false")<<",\"frequencyHz\":";f64(r.frequencyHz);
        out<<",\"periodSamples\":";f64(r.periodSamples);out<<",\"confidence\":";f64(r.confidence);
        out<<",\"rms\":";f64(r.rms);out<<",\"samplesSeen\":"<<r.samplesSeen<<",\"estimateSample\":"<<r.estimateSample<<'}';
    };
    out<<"{\"schema\":\"voxshift-hybrid37-accepted-delivery-transcript-v1\",\"record_type\":\"header\","
       <<"\"rate_hz\":"<<rate<<",\"partition_frames\":"<<block<<",\"input_frames\":"<<frames
       <<",\"accepted_response_records\":"<<transcript.used<<",\"overflow\":"<<(transcript.overflow?"true":"false")
       <<",\"accepted_only\":true,\"maximum_deliveries_per_source_sample\":4,\"event_capacity\":"<<vox::HybridVoiceYinResponse::eventCapacity
       <<",\"f64_encoding\":\"Every floating field is a string of exactly16 lowercase IEEE754 binary64 hexadecimal bits, including signedzero and NaN payloads\","
       <<"\"coordinate_units\":{\"frame\":\"zero-based complete-input frame, continues acrossreset\",\"sourceNow\":\"post-current-crossing source samplecount in responseepoch\","
       <<"\"sourceBegin_sourceEnd_origin\":\"zero-based epoch-source begin and exclusive end; origin is trackerhistory origin\","
       <<"\"yin_samplesSeen_estimateSample\":\"samplecounts since responseorigin;0 estimateSample means none\","
       <<"\"frequencyHz\":\"Hz\",\"periodSamples_selectedLag_requiredHistorySamples_windowSamples_minimumLag_maximumLag\":\"samples\","
       <<"\"rms\":\"filtered analysis sample amplitude\",\"confidence_globalMinimum\":\"dimensionless\","
       <<"\"epoch_configIdentity_discontinuitySerial_lastEstimateSerial_serial_cumulativeJobs_cumulativeFpFailures\":\"integer identities or cumulativecounts\"},"
       <<"\"inactive_event_slots\":\"default-initialize HybridVoiceYinResponse then populate active events[0:eventCount]; inactive slots are not consumed\","
       <<"\"binding\":{\"probe_source\":\"tests/hybrid_engine_probe.cpp\",\"executable_path\":";text(argv[0]);
    out<<",\"external_manifest_required\":true,\"required_manifest_bindings\":[\"transcript_sha256\",\"probe_source_sha256\",\"all_consumer_and_shared_source_sha256\",\"compiler_and_actual_flags\",\"executable_sha256\",\"input_sha256\",\"controls_and_lifecycle_recipe\"],"
       <<"\"argv\":[";
    for(int i=0;i<argc;++i){if(i)out<<',';text(argv[i]);}out<<"]}}\n";
    for(std::size_t i=0;i<transcript.used;++i){
        const auto& e=transcript.events[i];const auto& r=e.response;
        out<<"{\"record_type\":\"accepted_response\",\"sequence0\":"<<i<<",\"frame\":"<<e.frame<<",\"sourceNow\":"<<e.sourceNow
           <<",\"response\":{\"sourceBegin\":"<<r.sourceBegin<<",\"sourceEnd\":"<<r.sourceEnd<<",\"origin\":"<<r.origin
           <<",\"epoch\":"<<r.epoch<<",\"configIdentity\":"<<r.configIdentity<<",\"discontinuitySerial\":"<<r.discontinuitySerial
           <<",\"lastEstimateSerial\":"<<r.lastEstimateSerial<<",\"eventCount\":"<<r.eventCount
           <<",\"requiredHistorySamples\":"<<r.requiredHistorySamples<<",\"windowSamples\":"<<r.windowSamples
           <<",\"minimumLag\":"<<r.minimumLag<<",\"maximumLag\":"<<r.maximumLag
           <<",\"cumulativeJobs\":"<<r.cumulativeJobs<<",\"cumulativeFpFailures\":"<<r.cumulativeFpFailures
           <<",\"terminalRaw\":";yin(r.terminalRaw);out<<",\"events\":[";
        for(std::size_t j=0;j<r.eventCount;++j){const auto& v=r.events[j];if(j)out<<',';
            out<<"{\"serial\":"<<v.serial<<",\"selectedLag\":"<<v.selectedLag<<",\"nearMinimumTroughs\":"<<v.nearMinimumTroughs
               <<",\"globalMinimum\":";f64(v.globalMinimum);out<<",\"raw\":";yin(v.raw);out<<",\"selected\":";yin(v.selected);out<<'}';}
        out<<"]}}\n";
    }
    out.close();if(!out)throw std::runtime_error("Delivery transcript write failed");
}
void alignEpoch(Engine& engine,std::uint64_t wanted,const vox::Controls& c){
    for(unsigned guard=0;engine.pitchAnalysisWorkerObservation().epoch<wanted&&guard<16;++guard)engine.reset(c);
    if(engine.pitchAnalysisWorkerObservation().epoch!=wanted)throw std::runtime_error("Replay epoch cannot be aligned");
}
#endif
void lifecycle(Engine& engine,const std::string& scenario,std::size_t frame,std::size_t frames,int rate,const vox::Controls& c,bool replay){
    if(frame!=frames/2)return;
    if(scenario=="reset")engine.reset(c);
    if(scenario=="reprepare"||scenario=="suspend-restart"){
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(!replay)engine.stopPitchAnalysisWorker();
#else
        (void)replay;
#endif
        if(scenario=="reprepare"){
            engine.prepare(rate==44100?48000.f:44100.f,voxshift_detail::rollingSettings());
            engine.prepare(float(rate),voxshift_detail::rollingSettings());
        }
        engine.reset(c);
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(!replay&&!engine.startPitchAnalysisWorker())throw std::runtime_error("Worker restart failed");
#endif
    }
}
void summaryJson(FILE* file,const Summary& s,std::size_t frames){
    std::fprintf(file,"\"output_checksum_fnv64\":\"%llu\",\"stems_checksum_fnv64\":\"%llu\",\"observation_checksum_fnv64\":\"%llu\","
        "\"confirmed_samples\":%llu,\"provisional_samples\":%llu,\"unavailable_samples\":%llu,\"modelled_samples\":%llu,"
        "\"first_provisional_frame1\":%llu,\"first_confirmed_frame1\":%llu,\"first_model_frame1\":%llu,\"maximum_selected_evidence_age_samples\":%llu,"
        "\"maximum_pitch_support_age_samples\":%.17g,\"maximum_source_support_age_samples\":%.17g,\"maximum_source_table_age_samples\":%.17g,\"maximum_target_table_age_samples\":%.17g,"
        "\"maximum_future_reads\":%llu,\"maximum_stale_reads\":%llu,\"maximum_filter_failures\":%llu,\"maximum_model_failures\":%llu,\"nonfinite_output_samples\":%llu,"
        "\"output_peak\":[%.17g,%.17g],\"output_rms\":[%.17g,%.17g],\"output_minus_sanitized_input_rms\":[%.17g,%.17g]",
        (unsigned long long)s.outputHash,(unsigned long long)s.stemsHash,(unsigned long long)s.observationHash,
        (unsigned long long)s.confirmed,(unsigned long long)s.provisional,(unsigned long long)s.unavailable,(unsigned long long)s.modelled,
        (unsigned long long)s.firstProvisional,(unsigned long long)s.firstConfirmed,(unsigned long long)s.firstModel,(unsigned long long)s.maxEvidenceAge,
        s.maxPitchSupport,s.maxSourceSupport,s.maxSourceTableAge,s.maxTargetTableAge,(unsigned long long)s.future,(unsigned long long)s.stale,
        (unsigned long long)s.filter,(unsigned long long)s.modelFailures,(unsigned long long)s.nonfinite,
        s.peak[0],s.peak[1],std::sqrt(s.energy[0]/double(frames)),std::sqrt(s.energy[1]/double(frames)),
        std::sqrt(s.dryDifferenceEnergy[0]/double(frames)),std::sqrt(s.dryDifferenceEnergy[1]/double(frames)));
    const auto point=[&](const char* key,const Summary::PhasePoint& p){
        std::fprintf(file,",\"%s\":{\"source_sample0\":%llu,\"source_hz\":%.17g,\"input_phase\":%.17g,\"output_phase\":%.17g}",
            key,(unsigned long long)p.sourceSample,p.sourceHz,p.input,p.output);
    };
    std::fprintf(file,",\"phase_checksum_fnv64\":\"%llu\",\"callback_phase_checksum_fnv64\":\"%llu\",\"callback_phase_rows\":%llu,"
        "\"source_hz_range\":[%.17g,%.17g],\"input_phase_range\":[%.17g,%.17g],\"output_phase_range\":[%.17g,%.17g]",
        (unsigned long long)s.phaseHash,(unsigned long long)s.callbackPhaseHash,(unsigned long long)s.callbackPhaseRows,
        s.minimumSourceHz,s.maximumSourceHz,s.minimumInputPhase,s.maximumInputPhase,s.minimumOutputPhase,s.maximumOutputPhase);
    point("phase_at_first_confirmed",s.firstConfirmedPhase);point("phase_at_first_model",s.firstModelPhase);point("phase_at_last_sample",s.lastPhase);
}
}

int main(int argc,char** argv){
 try{
    if(argc!=5&&argc!=6&&argc!=14)throw std::invalid_argument("Expected RATE PARTITION SCENARIO METADATA [INPUT|-] [8 controls]");
    const int rate=std::atoi(argv[1]),block=std::atoi(argv[2]);std::string scenario=argv[3];const std::string metadata=argv[4];
    bool paced=false,oracle=false;
    if(scenario.size()>7&&scenario.compare(scenario.size()-7,7,"-oracle")==0){oracle=true;scenario.resize(scenario.size()-7);}
    if(scenario.size()>6&&scenario.compare(scenario.size()-6,6,"-paced")==0){paced=true;scenario.resize(scenario.size()-6);}
    if(oracle&&paced)throw std::invalid_argument("Same-sample oracle is unpaced test-only");
#if !VOXSHIFT_HYBRID_ANALYSIS_WORKER
    if(oracle)throw std::invalid_argument("Oracle requires explicit hybrid test build");
#endif
    if(rate<8000||rate>192000||(block!=1&&block!=37&&block!=128&&block!=511))throw std::invalid_argument("Unsupported rate/partition");
    if(scenario!="fixed"&&scenario!="neutral"&&scenario!="dry"&&scenario!="bypass"&&scenario!="automation"&&scenario!="reset"&&scenario!="nonfinite"&&scenario!="reprepare"&&scenario!="suspend-restart")throw std::invalid_argument("Unknown scenario");
    vox::Controls base;base.pitch=7;base.formant=-3;base.mix=1;base.gain=1;
    if(argc==14){base.pitch=std::stof(argv[6]);base.formant=std::stof(argv[7]);base.mode=std::stoi(argv[8]);base.drive=std::stof(argv[9]);base.mix=std::stof(argv[10]);base.gain=std::stof(argv[11]);base.link=std::stoi(argv[12])!=0;base.bypass=std::stoi(argv[13])!=0;}
    FILE* source=argc>=6&&std::strcmp(argv[5],"-")?std::fopen(argv[5],"rb"):stdin;if(!source)throw std::runtime_error("Input open failed");
    std::vector<float> input;std::array<float,4096> buffer{};
    while(auto n=std::fread(buffer.data(),sizeof(float),buffer.size(),source))input.insert(input.end(),buffer.begin(),buffer.begin()+n);
    if(source!=stdin)std::fclose(source);
    if(input.empty()||input.size()%2||input.size()>4000000)throw std::invalid_argument("Invalid or oversized stereo input");
    for(float v:input)if(!std::isfinite(v))throw std::invalid_argument("Input transport must be finite; use nonfinite scenario injection");
    const std::size_t frames=input.size()/2;std::vector<float> output(input.size());
    const int callerRoundBefore=std::fegetround();const auto callerControlBefore=fpControl();
    auto productionFp=std::make_unique<ProductionFpScope>();
    const int processingRound=std::fegetround();const auto processingControl=fpControl();
    if(processingRound!=FE_TONEAREST)throw std::runtime_error("Probe processing round mode is not RNE");
    auto engine=std::make_unique<Engine>();engine->prepare(float(rate),voxshift_detail::rollingSettings());engine->reset(controls(scenario,0,rate,base));
    Summary observed;std::uint64_t replayMismatchSamples=0,replayMismatchStems=0,replayMismatchObservations=0,replaySourceMismatch=0;
    std::size_t transcriptCount=0;bool transcriptOverflow=false,replayPerformed=false,replayPassed=false;
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    // At most one submitted response per128 input samples plus bounded queues;
    // extra capacity covers reset/re-entry. Overflow invalidates replay honestly.
    Transcript transcript;
    std::vector<ObservationBits> observations;std::vector<std::array<std::uint64_t,10>> stems;
    std::vector<std::uint64_t> epochs;
    vox::HybridVoiceTrackerObservation finalWorker{};
    std::uint64_t maximumWorkerProgressAge=0,maximumWorkerEvidenceAge=0;
    if(oracle){if(!engine->setPitchAnalysisSynchronousOracleForTest(true))throw std::runtime_error("Same-sample oracle setup failed");}
    else{
        const auto quantum=std::size_t(std::min(block,128));transcript.events.resize((frames+quantum-1)/quantum+64);
        observations.resize(frames);stems.resize(frames);epochs.resize(frames);
        if(!engine->startPitchAnalysisWorker())throw std::runtime_error("Worker start failed outside tick");
        engine->setPitchAnalysisDeliveryObserver(&Transcript::accepted,&transcript);
    }
#endif
    std::unique_ptr<dsp_lab::benchmark::CallbackCadence> cadence;
    if(paced){const auto ns=(std::uint64_t(block)*1000000000ULL+std::uint64_t(rate)-1)/std::uint64_t(rate);
        cadence=std::make_unique<dsp_lab::benchmark::CallbackCadence>(std::chrono::nanoseconds(ns),std::chrono::steady_clock::now()+std::chrono::milliseconds(1));}
    for(std::size_t begin=0;begin<frames;begin+=std::size_t(block)){
        if(cadence)(void)cadence->wait(); // Host experiment wait OUTSIDE all engine ticks.
        for(std::size_t i=begin;i<std::min(frames,begin+std::size_t(block));++i){
            const auto c=controls(scenario,i,rate,base);lifecycle(*engine,scenario,i,frames,rate,c,oracle);
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
            if(oracle&&i==frames/2&&scenario=="reprepare")
                if(!engine->setPitchAnalysisSynchronousOracleForTest(true))throw std::runtime_error("Oracle reprepare failed");
            if(!oracle){transcript.frame=i;epochs[i]=engine->pitchAnalysisWorkerObservation().epoch;}
#endif
            float left,right;inputAt(input,i,scenario,left,right);std::array<float,2> out{};engine->tick(left,right,out[0],out[1],c);
            output[2*i]=out[0];output[2*i+1]=out[1];observed.collect(i,*engine,out,left,right);
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
            if(!oracle){observations[i]=observationBits(engine->observation());stems[i]=stemBits(engine->stems());}
            finalWorker=engine->pitchAnalysisWorkerObservation();
            maximumWorkerProgressAge=std::max(maximumWorkerProgressAge,finalWorker.workerProgressAgeSamples);
            maximumWorkerEvidenceAge=std::max(maximumWorkerEvidenceAge,finalWorker.yinEvidenceAgeSamples);
#endif
        }
        observed.phase(*engine,true);
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
        if(!oracle)engine->endPitchAnalysisBlock();
#endif
    }
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    if(!oracle)engine->stopPitchAnalysisWorker();transcriptCount=transcript.used;transcriptOverflow=transcript.overflow;
    if(!oracle&&!transcriptOverflow){
        auto replay=std::make_unique<Engine>();replay->prepare(float(rate),voxshift_detail::rollingSettings());
        replay->reset(controls(scenario,0,rate,base));replay->setPitchAnalysisReplayMode(true);std::size_t event=0;
        for(std::size_t i=0;i<frames;++i){
            const auto c=controls(scenario,i,rate,base);lifecycle(*replay,scenario,i,frames,rate,c,true);alignEpoch(*replay,epochs[i],c);
            std::array<vox::HybridVoiceYinResponse,4> deliveries{};std::size_t count=0;
            while(event<transcript.used&&transcript.events[event].frame==i){
                if(count==deliveries.size())throw std::runtime_error("Accepted response count exceeded bounded replay4");
                if(transcript.events[event].sourceNow!=replay->lastLocalPitchEvidence().samplesSeen+1)++replaySourceMismatch;
                deliveries[count++]=transcript.events[event++].response;
            }
            if(!replay->setPitchAnalysisReplayDeliveries(deliveries.data(),count))throw std::runtime_error("Replay delivery refused");
            float left,right;inputAt(input,i,scenario,left,right);std::array<float,2> out{};replay->tick(left,right,out[0],out[1],c);
            for(std::size_t channel=0;channel<2;++channel)replayMismatchSamples+=bits(out[channel])!=bits(output[2*i+channel]);
            replayMismatchStems+=stemBits(replay->stems())!=stems[i];replayMismatchObservations+=observationBits(replay->observation())!=observations[i];
        }
        replayPerformed=true;replayPassed=event==transcript.used&&!replayMismatchSamples&&!replayMismatchStems&&!replayMismatchObservations&&!replaySourceMismatch;
    }
#endif
    const int latency=engine->latencySamples();
    const bool processingFpPreserved=std::fegetround()==processingRound&&fpControl()==processingControl;
    engine.reset();productionFp.reset();
    const int callerRoundAfter=std::fegetround();const auto callerControlAfter=fpControl();
    const bool callerFpRestored=callerRoundBefore==callerRoundAfter&&callerControlBefore==callerControlAfter;
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    if(!oracle)writeDeliveryTranscript(metadata+".deliveries.jsonl",transcript,rate,block,frames,argc,argv);
#endif
    FILE* file=std::fopen(metadata.c_str(),"w");if(!file)throw std::runtime_error("Metadata open failed");
    std::fprintf(file,"{\"schema\":\"voxshift-hybrid37-complete-engine-probe-v1\",\"scenario\":\"%s\",\"rate\":%d,\"partition\":%d,\"frames\":%zu,\"startup_included\":true,\"paced\":%s,\"oracle\":%s,\"timed\":false,\"latency_samples\":%d,\"hybrid\":%s,",
        scenario.c_str(),rate,block,frames,paced?"true":"false",oracle?"true":"false",latency,VOXSHIFT_HYBRID_ANALYSIS_WORKER?"true":"false");
    std::fprintf(file,"\"fp_environment\":{\"control_supported\":%s,\"caller_round_before\":%d,\"caller_round_after\":%d,\"caller_control_before\":%llu,\"caller_control_after\":%llu,\"processing_round\":%d,\"processing_control\":%llu,\"production_denormal_scope\":true,\"processing_fp_preserved\":%s,\"caller_fp_restored\":%s},",
        fpControlSupported?"true":"false",callerRoundBefore,callerRoundAfter,(unsigned long long)callerControlBefore,(unsigned long long)callerControlAfter,
        processingRound,(unsigned long long)processingControl,processingFpPreserved?"true":"false",callerFpRestored?"true":"false");
    summaryJson(file,observed,frames);
#if VOXSHIFT_HYBRID_ANALYSIS_WORKER
    std::fprintf(file,",\"worker_final_before_stop\":{\"local_counters_since_last_reset\":true,\"epoch\":%llu,\"source_samples\":%llu,\"config_identity\":%llu,"
        "\"accepted_responses\":%llu,\"accepted_events\":%llu,\"input_drops\":%llu,\"output_drops\":%zu,\"processor_errors\":%zu,\"rejected_epoch\":%llu,\"rejected_future\":%llu,\"rejected_order\":%llu,\"rejected_malformed\":%llu,\"rejected_stale\":%llu,"
        "\"progress_expiries\":%llu,\"evidence_expiries\":%llu,\"event_gaps\":%llu,\"observed_worker_jobs\":%llu,\"observed_worker_fp_failures\":%llu,\"processed_at_last_tick\":%zu,\"published_at_last_tick\":%zu},"
        "\"maximum_worker_progress_age_over_complete_run\":%llu,\"maximum_worker_evidence_age_over_complete_run\":%llu",
        (unsigned long long)finalWorker.epoch,(unsigned long long)finalWorker.sourceSamples,(unsigned long long)finalWorker.configIdentity,
        (unsigned long long)finalWorker.acceptedResponses,(unsigned long long)finalWorker.acceptedEvents,(unsigned long long)finalWorker.inputDrops,
        finalWorker.outputDrops,finalWorker.processorErrors,(unsigned long long)finalWorker.rejectedEpoch,(unsigned long long)finalWorker.rejectedFuture,
        (unsigned long long)finalWorker.rejectedOrder,(unsigned long long)finalWorker.rejectedMalformed,(unsigned long long)finalWorker.rejectedStale,
        (unsigned long long)finalWorker.progressExpiries,(unsigned long long)finalWorker.evidenceExpiries,(unsigned long long)finalWorker.eventGaps,
        (unsigned long long)finalWorker.observedWorkerJobs,(unsigned long long)finalWorker.observedWorkerFpFailures,finalWorker.processed,finalWorker.published,
        (unsigned long long)maximumWorkerProgressAge,(unsigned long long)maximumWorkerEvidenceAge);
#endif
    std::fprintf(file,",\"transcript_events\":%zu,\"transcript_overflow\":%s,\"delivery_transcript_exported\":%s,\"delivery_transcript_suffix\":\".deliveries.jsonl\",\"replay_performed\":%s,\"replay_passed\":%s,\"replay_mismatching_output_samples\":%llu,\"replay_mismatching_stem_frames\":%llu,\"replay_mismatching_observation_frames\":%llu,\"replay_source_coordinate_mismatches\":%llu,\"fitting\":\"none\",\"quality_verdict\":\"external_frozen_policy_required\",\"performance_verdict\":\"unmeasured\"}\n",
        transcriptCount,transcriptOverflow?"true":"false",VOXSHIFT_HYBRID_ANALYSIS_WORKER&&!oracle?"true":"false",replayPerformed?"true":"false",replayPassed?"true":"false",
        (unsigned long long)replayMismatchSamples,(unsigned long long)replayMismatchStems,(unsigned long long)replayMismatchObservations,(unsigned long long)replaySourceMismatch);
    if(std::fclose(file))throw std::runtime_error("Metadata close failed");
    if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())throw std::runtime_error("Complete audio write failed");
    return observed.nonfinite||transcriptOverflow||!processingFpPreserved||!callerFpRestored||(VOXSHIFT_HYBRID_ANALYSIS_WORKER&&!oracle&&!replayPassed)?23:0;
 }catch(const std::exception& e){std::fprintf(stderr,"hybrid_engine_probe: %s\n",e.what());return 2;}
}
