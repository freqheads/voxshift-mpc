// Source-only Dropout42 observer. No callback timing or device transport.
// The complete SDK PCM must match this engine before interpreting its trace.
// Build only with the recipe's explicit frozen support/source include roots.
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#include <array>
#include <cfenv>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <limits>
#include <locale>
#include <memory>
#include <stdexcept>
#include <vector>

#ifndef VOXSHIFT_DROPOUT42_TRACE
#error Define_VOXSHIFT_DROPOUT42_TRACE_explicitly
#endif
#if VOXSHIFT_DROPOUT42_TRACE != 0 && VOXSHIFT_DROPOUT42_TRACE != 1
#error VOXSHIFT_DROPOUT42_TRACE_requires_0_or_1
#endif
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER || VOXSHIFT_HYBRID_ANALYSIS_WORKER || VOXSHIFT_HOST_PROFILE
#error Dropout42_requires_the_installed_synchronous_common_rolling_role
#endif

namespace dropout42 {
constexpr std::size_t Block=128;
void require(bool ok,const char* message){if(!ok)throw std::runtime_error(message);}
struct Fp {int rounding=-1;std::uint64_t control=0;bool available=false;};
Fp fp()noexcept{
    Fp value;value.rounding=std::fegetround();
#if defined(__aarch64__)
    __asm__ __volatile__("mrs %0, fpcr":"=r"(value.control));value.available=true;
#elif defined(__arm__)
    std::uint32_t control=0;__asm__ __volatile__("vmrs %0, fpscr":"=r"(control));
    // Exclude cumulative exception/QC and NZCV status, retain control bits.
    value.control=control&~std::uint64_t(0xf800009f);value.available=true;
#elif defined(__SSE__)
    std::uint32_t control=0;__asm__ __volatile__("stmxcsr %0":"=m"(control));
    value.control=control&~std::uint64_t(63);value.available=true;
#endif
    return value;
}
bool same(Fp a,Fp b)noexcept{
    return a.available&&b.available&&a.rounding==FE_TONEAREST&&b.rounding==FE_TONEAREST&&a.control==b.control;
}
void writeFp(std::ostream& out,Fp value){
    out<<"{\"rounding\":"<<value.rounding<<",\"control\":"<<value.control
       <<",\"available\":"<<(value.available?"true":"false")<<'}';
}
std::array<mpc::Param,8> parameters(){
    // Exact constructor factories from the installed VoxShift source. Drive
    // and Mix are Float parameters even though their display has no decimals.
    return {mpc::floatParam("output","Output",-24,12,0,"dB",1),
        mpc::floatParam("pitch","Pitch",-12,12,0,"st",2),
        mpc::floatParam("formant","Formant",-12,12,0,"st",2),
        mpc::boolParam("link","Link",false),
        mpc::choiceParam("mode","Mode",{"Transpose","Quantize","Robot"}),
        mpc::floatParam("drive","Drive",0,100,0,"%",1),
        mpc::floatParam("mix","Mix",0,100,100,"%",1),
        mpc::boolParam("bypass","Bypass",false)};
}
vox::Controls controls(const std::array<mpc::Param,8>& params,const std::array<float,8>& normalized){
    auto get=[&](std::size_t i){return params[i].toPlain(normalized[i]);};
    vox::Controls result;
    result.gain=std::pow(10.f,get(0)/20);
    result.pitch=params[1].toPlain(normalized[1]);
    result.formant=params[2].toPlain(normalized[2]);
    result.link=get(3)>=.5f;
    // This targeted fixture has Link off and no migrated hidden offset.
    require(!result.link,"Dropout42 requires actual accepted Link off");
    result.mode=int(std::lround(get(4)));
    result.drive=get(5)*.01f;result.mix=get(6)*.01f;result.bypass=get(7)>=.5f;
    return result;
}

// One row follows one serialized tick(). Guidance phases describe that
// sample's carrier advance, before capture; observation/stems are post-tick.
// Counter values are cumulative, never per-callback timing measurements.
#define DROPOUT42_FIELDS(X) \
 X("frame",double(frame)) \
 X("callback",double(frame/Block)) \
 X("callback_offset",double(frame%Block)) \
 X("observation_samples",double(ob.samples)) \
 X("source_hz",ob.sourceHz) \
 X("confidence",ob.confidence) \
 X("pitch_ratio",ob.pitchRatio) \
 X("formant_ratio",ob.formantRatio) \
 X("pitch_ready",double(ob.pitchReady)) \
 X("pitch_voiced",double(ob.voiced)) \
 X("pitch_source",double(ob.pitchSource)) \
 X("pitch_provisional",double(ob.pitchProvisional)) \
 X("pitch_evidence_age_samples",double(ob.pitchEvidenceAgeSamples)) \
 X("pitch_evidence_oldest_age_samples",ob.pitchEvidenceOldestAgeSamples) \
 X("pitch_yin_confidence",ob.pitchYinConfidence) \
 X("pitch_crossing_consistency",ob.pitchCrossingConsistency) \
 X("pitch_waveform_agreement",ob.pitchWaveformAgreement) \
 X("pitch_integer_multiple_ambiguity",double(ob.pitchIntegerMultipleAmbiguity)) \
 X("pitch_lower_fundamental_unexcluded",double(ob.pitchLowerFundamentalUnexcluded)) \
 X("pitch_crossing_yin_conflict",double(ob.pitchCrossingYinConflict)) \
 X("pitch_confirmed_despite_crossing_conflict",double(ob.pitchConfirmedDespiteCrossingConflict)) \
 X("analysis_reference_channel",double(ob.analysisReferenceChannel)) \
 X("analysis_reference_switches",double(ob.analysisReferenceSwitches)) \
 X("analysis_reference_invalid_frames",double(ob.analysisReferenceInvalidFrames)) \
 X("local_updated",double(local.updated)) \
 X("full_range_hz",local.fullRange.frequencyHz) \
 X("full_range_confidence",local.fullRange.confidence) \
 X("full_range_ready",double(local.fullRange.ready)) \
 X("full_range_voiced",double(local.fullRange.voiced)) \
 X("full_range_updated",double(local.fullRange.updated)) \
 X("full_range_rms",local.fullRange.rms) \
 X("full_range_estimate_sample",double(local.fullRange.estimateSample)) \
 X("selection_hz",local.fullRangeSelection.frequencyHz) \
 X("selection_confidence",local.fullRangeSelection.confidence) \
 X("selection_voiced",double(local.fullRangeSelection.voiced)) \
 X("selection_updated",double(local.fullRangeSelection.updated)) \
 X("stable_yin_estimates",double(local.stableYinEstimates)) \
 X("confirmed_available",double(local.confirmed.available)) \
 X("confirmed_hz",local.confirmed.frequencyHz) \
 X("provisional_available",double(local.provisional.available)) \
 X("provisional_hz",local.provisional.frequencyHz) \
 X("selected_available",double(local.selected.available)) \
 X("selected_hz",local.selected.frequencyHz) \
 X("render_minimum_hz",route.minimumPitchHz) \
 X("render_evidence_hz",route.evidenceHz) \
 X("render_confirmed",double(route.confirmed)) \
 X("render_eligible",double(route.eligible)) \
 X("render_active",double(route.active)) \
 X("voiced_weight",route.wetWeight) \
 X("model_valid",double(ob.modelValid)) \
 X("template_valid",double(ob.templateValid)) \
 X("model_gain_l",ob.modelGainL) \
 X("model_gain_r",ob.modelGainR) \
 X("input_phase",guidance.inputPhase) \
 X("output_phase",guidance.outputPhase) \
 X("carrier_crossing",double(guidance.crossing)) \
 X("canonical_capture_due",double(guidance.capture.due)) \
 X("canonical_capture_serial",double(guidance.capture.serial)) \
 X("table_generation",double(ob.tableGeneration)) \
 X("table_blend_weight",ob.tableBlendWeight) \
 X("phase_table_size",double(ob.phaseTableSize)) \
 X("source_table_age_samples",ob.sourceTableAgeSamples) \
 X("target_table_age_samples",ob.targetTableAgeSamples) \
 X("source_support_oldest_age_samples",ob.sourceSupportOldestAgeSamples) \
 X("source_support_newest_age_samples",ob.sourceSupportNewestAgeSamples) \
 X("model_updates",double(ob.modelUpdates)) \
 X("model_failures",double(ob.modelFailures)) \
 X("pitch_updates",double(ob.pitchUpdates)) \
 X("target_table_updates",double(ob.targetTableUpdates)) \
 X("voiced_samples",double(ob.voicedSamples)) \
 X("unmodelled_samples",double(ob.unmodelledSamples)) \
 X("filter_failures",double(ob.filterFailures)) \
 X("future_read_attempts",double(ob.futureReadAttempts)) \
 X("stale_read_attempts",double(ob.staleReadAttempts)) \
 X("capture_schedule_attempts",double(schedule.attempts)) \
 X("capture_schedule_commits",double(schedule.commits)) \
 X("capture_schedule_failures",double(schedule.failures)) \
 X("capture_schedule_missed_busy",double(schedule.missedBusy)) \
 X("last_capture_sample",double(schedule.lastCaptureSample)) \
 X("blend_position",double(schedule.blendPosition)) \
 X("blend_length",double(schedule.blendLength)) \
 X("periodic_l",double(st.periodicL)) \
 X("periodic_r",double(st.periodicR)) \
 X("innovation_l",double(st.innovationL)) \
 X("innovation_r",double(st.innovationR)) \
 X("wet_l",double(st.wetL)) \
 X("wet_r",double(st.wetR)) \
 X("dry_l",double(st.dryL)) \
 X("dry_r",double(st.dryR)) \
 X("output_l",double(st.outputL)) \
 X("output_r",double(st.outputR))
#define DROPOUT42_NAME(name,value) name,
constexpr const char* TraceColumns[]{DROPOUT42_FIELDS(DROPOUT42_NAME)};
#undef DROPOUT42_NAME
constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(TraceColumns[0]);
#if VOXSHIFT_DROPOUT42_TRACE
void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination){
    const auto ob=engine.observation();const auto st=engine.stems();const auto route=engine.renderRoute();
    const auto guidance=engine.pitchGuidance();const auto local=engine.lastLocalPitchEvidence();
    const auto schedule=engine.captureSchedule();
#define DROPOUT42_VALUE(name,value) value,
    const std::array<double,Columns> row{DROPOUT42_FIELDS(DROPOUT42_VALUE)};
#undef DROPOUT42_VALUE
    std::memcpy(destination,row.data(),sizeof(row));
}
#endif
}

int main(int argc,char** argv){
    using namespace dropout42;
    try{
        require(argc==15,"RATE BLOCK TRACE_PATH META_PATH N0 N1 N2 N3 N4 N5 N6 N7 GATE_HZ AM_SECONDS required");
        const int rate=std::stoi(argv[1]);const auto block=std::stoul(argv[2]);
        require((rate==44100||rate==48000)&&block==Block,"Only explicit44100/48000 with fixed128 is in this plan");
        const std::string tracePath=argv[3],metaPath=argv[4];
        require((VOXSHIFT_DROPOUT42_TRACE&&tracePath!="-")||(!VOXSHIFT_DROPOUT42_TRACE&&tracePath=="-"),"Trace flag/path mismatch");
        std::array<float,8> normalized{};
        for(std::size_t i=0;i<normalized.size();++i){
            normalized[i]=std::stof(argv[5+i]);
            require(std::isfinite(normalized[i])&&normalized[i]>=0.f&&normalized[i]<=1.f,"Invalid accepted normalized control");
        }
        const double gate=std::stod(argv[13]),am=std::stod(argv[14]);
        require((gate==110.||gate==65.)&&(am==.00035||am==.002),"Unplanned setup override");
        const auto params=parameters();const auto initial=controls(params,normalized);
        std::vector<float> source;std::array<float,4096> buffer{};
        while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))
            source.insert(source.end(),buffer.begin(),buffer.begin()+std::ptrdiff_t(count));
        require(!std::ferror(stdin)&&!source.empty()&&source.size()%(2*Block)==0,"Complete128-frame stereo float32 input required");
        for(float value:source)require(std::isfinite(value),"Nonfinite input is outside this diagnostic cohort");
        const auto frames=source.size()/2;
        require(frames<(std::uint64_t(1)<<40),"Trace integer exactness limit");
        std::vector<float> output(source.size());
        std::vector<double> trace;
#if VOXSHIFT_DROPOUT42_TRACE
        require(frames<=trace.max_size()/Columns,"Trace size overflow");trace.resize(frames*Columns);
#endif
        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");
        auto engine=std::make_unique<vox::RealtimeEngine>();
        auto settings=voxshift_detail::rollingSettings();
        settings.minimumRenderPitchHz=gate;settings.modelGainTimeSeconds=am;
        engine->prepare(float(rate),settings);
        // VoxShift::prepare resets accepted controls, then internalResume
        // resets them again. The probe's prior effSetProgram0 also leaves the
        // SDK pending-state reset for the first callback; mirror it below.
        engine->reset(initial);engine->reset(initial);
        const auto preloopFp=fp();require(same(setupFp,preloopFp),"Preparation changed caller FP controls");
        Fp callbackFp{};bool callbackFpStable=true;
        for(std::size_t begin=0;begin<frames;begin+=Block){
            // Reuse the actual SDK's scope, once per128-frame callback.
            mpc::ScopedDenormalsOff denormalsOff;
            const auto inside=fp();
            if(begin==0)callbackFp=inside;else callbackFpStable=callbackFpStable&&same(callbackFp,inside);
            const auto current=controls(params,normalized);
            if(begin==0)engine->reset(current);
            for(std::size_t offset=0;offset<Block;++offset){
                const auto frame=begin+offset;
                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);
#if VOXSHIFT_DROPOUT42_TRACE
                observe(*engine,frame,trace.data()+frame*Columns);
#endif
            }
            callbackFpStable=callbackFpStable&&same(callbackFp,fp());
        }
        const auto postloopFp=fp();
        require(callbackFpStable&&same(setupFp,postloopFp),"Processing changed FP controls");
        require(engine->latencySamples()==0,"Unexpected engine output queue");
        for(float value:output)require(std::isfinite(value),"Nonfinite output");
#if VOXSHIFT_DROPOUT42_TRACE
        {std::ofstream out(tracePath,std::ios::binary);require(bool(out),"Cannot open disposable trace");
         out.write(reinterpret_cast<const char*>(trace.data()),std::streamsize(trace.size()*sizeof(double)));
         out.close();require(bool(out),"Cannot complete disposable trace");}
#endif
        std::ofstream meta(metaPath);require(bool(meta),"Cannot open metadata");
        meta.imbue(std::locale::classic());meta<<std::setprecision(17);
        meta<<"{\"schema\":\"voxshift-dropout42-engine-trace-v1\",\"rate\":"<<rate<<",\"block\":"<<Block
            <<",\"frames\":"<<frames<<",\"callbacks\":"<<frames/Block<<",\"latency_samples\":0,\"timed\":false"
            <<",\"trace_enabled\":"<<(VOXSHIFT_DROPOUT42_TRACE?"true":"false")
            <<",\"trace_dtype\":\"native_float64\",\"trace_byte_order\":\"native\",\"trace_rows\":"<<(VOXSHIFT_DROPOUT42_TRACE?frames:0)
            <<",\"trace_column_count\":"<<Columns<<",\"trace_columns\":[";
        for(std::size_t i=0;i<Columns;++i)meta<<(i?",":"")<<'\"'<<TraceColumns[i]<<'\"';
        meta<<"],\"normalized_controls\":[";
        for(std::size_t i=0;i<normalized.size();++i)meta<<(i?",":"")<<double(normalized[i]);
        meta<<"],\"plain_controls\":[";
        for(std::size_t i=0;i<normalized.size();++i)meta<<(i?",":"")<<double(params[i].toPlain(normalized[i]));
        meta<<"],\"engine_controls\":{\"gain\":"<<initial.gain<<",\"pitch\":"<<initial.pitch
            <<",\"formant\":"<<initial.formant<<",\"link\":false,\"mode\":"<<initial.mode
            <<",\"drive\":"<<initial.drive<<",\"mix\":"<<initial.mix<<",\"bypass\":"<<(initial.bypass?"true":"false")
            <<"},\"settings_overrides\":{\"minimum_render_pitch_hz\":"<<gate<<",\"model_gain_time_seconds\":"<<am
            <<"},\"default_installed_settings\":"<<((gate==110.&&am==.00035)?"true":"false")
            <<",\"fp_environment\":{\"setup\":";writeFp(meta,setupFp);
        meta<<",\"preloop\":";writeFp(meta,preloopFp);meta<<",\"inside_callback\":";writeFp(meta,callbackFp);
        meta<<",\"postloop\":";writeFp(meta,postloopFp);
        meta<<",\"caller_controls_preserved\":true,\"callback_controls_stable\":true}"
            <<",\"reset_policy\":\"Engine prepare/default reset, two accepted resets before loop, first callback pending-program accepted reset inside actual SDK denormal scope.\""
            <<",\"scope\":\"Direct synchronous engine; fixed accepted SDK controls; no preroll/tail/resampling/queue; post-tick serialized observers; full trace is audio-equivalent scratch; no SDK/ARM/device/CPU/listening equivalence inferred.\"}\n";
        meta.close();require(bool(meta),"Metadata close failed");
        require(std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size(),"PCM write failed");
        return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"diagnostic42_probe: %s\n",error.what());return 2;}
}
