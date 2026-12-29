#if !defined(VOXSHIFT_TEST_BIRTH_C1_PHASE61) || (VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 0 && VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 1)
#error Combined_observer_requires_explicit_birth_phase0_or1
#endif
// Clean live engine observer. No production source or DSP state mutation.
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error Reentry56_requires_existing_compile_time_friend
#endif
#if !defined(VOXSHIFT_REENTRY56_TRACE) || (VOXSHIFT_REENTRY56_TRACE != 0 && VOXSHIFT_REENTRY56_TRACE != 1)
#error Reentry56_requires_explicit_TRACE0_or1
#endif
#if !defined(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK) || (VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 0 && VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK != 1)
#error Source_clock_observer_requires_explicit0_or1
#endif
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER || VOXSHIFT_HYBRID_ANALYSIS_WORKER || VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6
#error Reentry56_requires_actual_synchronous_common_profile3_backend6
#endif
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
#include <type_traits>
#include <tuple>
#include <vector>

namespace vox {
struct RealtimeEngineTestAccess {
    static std::array<double,7> before(const RealtimeEngine& e) noexcept {
        return {double(e.clock_),double(e.cycleValid_),e.voicedWeight_,double(e.current_),double(e.previous_),double(e.generations_[std::size_t(e.current_)].valid),double(e.generations_[std::size_t(e.current_)].id)};
    }
    struct Read {
        std::array<double,2> ns{},os{},nt{},ot{},im{},om{};
        double weight=1.;bool tables=false,success=true,stemsExact=true;
    };
    static Read reads(const RealtimeEngine& e) noexcept {
        Read r;
        // tick's only following blend mutation is position++ up to length.
        // Thus its actual used min(1,(prePosition+1)/length) is postPosition/length.
        r.weight=std::min(1.,double(e.blendPosition_)/e.blendLength_);
        r.tables=e.settings_.minimumRenderPitchHz==0.||e.voicedWeight_>0.;
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto& reader=e.selectedReader();
        const auto one=[&](const auto& g,std::size_t channel,double phase,bool target,double& value){
            if(!r.tables||!g.valid){value=0.;return true;}
            const auto& table=target?g.channel[channel].target:g.channel[channel].source;
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
            const double offset=target?g.targetPhaseOffset:g.phaseOffset;
#else
            const double offset=target&&e.settings_.stabilizeTargetPhase?g.targetPhaseOffset:g.phaseOffset;
#endif
#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            const double readPhase=target?phase:g.sourceReadPhase;
#else
            const double readPhase=phase;
#endif
            const double coordinate=RealtimeEngine::wrapPhase(readPhase+offset)*g.tableSize;
            return reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                table.data(),std::size_t(g.tableSize),coordinate,value);
        };
        for(std::size_t c=0;c<2;++c){
            r.success=one(newer,c,e.inputPhase_,false,r.ns[c])&&r.success;
            r.success=one(older,c,e.inputPhase_,false,r.os[c])&&r.success;
            r.success=one(newer,c,e.outputPhase_,true,r.nt[c])&&r.success;
            r.success=one(older,c,e.outputPhase_,true,r.ot[c])&&r.success;
            r.im[c]=r.os[c]+(r.ns[c]-r.os[c])*r.weight;
            r.om[c]=r.ot[c]+(r.nt[c]-r.ot[c])*r.weight;
            const double dry=c==0?double(e.stems_.dryL):double(e.stems_.dryR);
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];
            double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;
            if(!std::isfinite(periodic+innovation)||std::abs(periodic+innovation)>64.){periodic=0.;innovation=dry;}
            if(std::abs(e.pitch_)<1.e-5&&std::abs(e.formant_)<1.e-5){periodic=0.;innovation=dry;}
            const float predictedPeriodic=float(periodic),predictedInnovation=float(innovation);
            const float actualPeriodic=c==0?e.stems_.periodicL:e.stems_.periodicR;
            const float actualInnovation=c==0?e.stems_.innovationL:e.stems_.innovationR;
            r.stemsExact=r.stemsExact&&std::memcmp(&predictedPeriodic,&actualPeriodic,sizeof(float))==0
                &&std::memcmp(&predictedInnovation,&actualInnovation,sizeof(float))==0;
        }
        return r;
    }
    static std::array<double,65> snapshot(const RealtimeEngine& e) noexcept {
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto read=reads(e);
        return {double(e.clock_),double(e.resetEpoch_),double(e.cycleValid_),double(e.pitchInitialized_),double(e.lastAdaptivePitchUpdate_),double(e.lastCapture_),double(e.lastRetune_),double(e.current_),double(e.previous_),double(e.blendPosition_),double(e.blendLength_),e.gainCoefficient_,e.voicingCoefficient_,e.pitch_,e.formant_,e.drive_,e.mix_,e.gain_,e.bypass_,e.channels_[0].correlation,e.channels_[0].reference,e.channels_[1].correlation,e.channels_[1].reference,double(newer.valid),double(newer.id),double(newer.tableSize),newer.period,newer.sourceHz,newer.start,newer.phaseOffset,newer.targetPhaseOffset,double(newer.captureSample),double(newer.targetSample),newer.pitchRatio,newer.formantRatio,double(newer.maximumHarmonic),double(older.valid),double(older.id),double(older.tableSize),older.period,older.sourceHz,older.start,older.phaseOffset,older.targetPhaseOffset,double(older.captureSample),double(older.targetSample),older.pitchRatio,older.formantRatio,double(older.maximumHarmonic),read.weight,double(read.tables),read.ns[0],read.ns[1],read.os[0],read.os[1],read.nt[0],read.nt[1],read.ot[0],read.ot[1],read.im[0],read.im[1],read.om[0],read.om[1],double(read.success),double(read.stemsExact)};
    }

    static bool transient57(std::ostream& output,const RealtimeEngine& e,std::size_t frame) {
        const auto& g=e.generations_[std::size_t(e.current_)];
        if(!g.valid||g.captureSample!=frame)return true;
        std::array<double,47> row{};std::size_t at=0;
        const auto push=[&](double value){row[at++]=value;};
        push(double(frame));push(double(g.id));push(double(g.tableSize));push(g.period);push(g.start);
        const auto table=[&](const auto& values){
            const int n=g.tableSize,q=std::max(1,n/4);double energy=0.,peak=0.,q0=0.,q3=0.,absSum=0.,weightedAbs=0.;
            for(int i=0;i<n;++i){const double value=double(values[std::size_t(i)]),a=std::abs(value);
                energy+=value*value;peak=std::max(peak,a);absSum+=a;weightedAbs+=double(i)*a;
                if(i<q)q0+=value*value;if(i>=n-q)q3+=value*value;}
            const double meanIndex=.5*(n-1),denominator=double(n)*(double(n)*n-1.)/12.;
            const double rms=std::sqrt(energy/n);
            push(double(values[0]));push(double(values[std::size_t(n-1)]));
            push(double(values[0])-double(values[std::size_t(n-1)]));push(rms);push(peak);
            push(rms>0.?peak/rms:0.);push(std::sqrt(q0/q));push(std::sqrt(q3/q));
            push(denominator>0.?(weightedAbs-meanIndex*absSum)/denominator*n:0.);
        };
        for(std::size_t c=0;c<2;++c){const auto& model=g.channel[c];
            push(c?double(e.stems_.dryR):double(e.stems_.dryL));
            double energy=std::norm(model.spectrum[0]),peak=0.;
            for(int h=1;h<=g.maximumHarmonic;++h){energy+=2.*std::norm(model.spectrum[std::size_t(h)]);
                peak=std::max(peak,std::abs(model.spectrum[std::size_t(h)]));}
            push(energy/(double(g.tableSize)*g.tableSize));push(peak/g.tableSize);
            table(model.source);table(model.target);
        }
        if(at!=row.size())return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));return bool(output);
    }
    static constexpr std::size_t ClockStateColumns=14;
    static constexpr std::size_t ClockColumns=31;
    static_assert(ClockColumns==3+2*ClockStateColumns,"Clock sidecar shape mismatch");
    using ClockState=std::array<double,ClockStateColumns>;
    static ClockState sourceClock(const RealtimeEngine& e)noexcept{
        ClockState row{};std::size_t at=0;const auto push=[&](double value){row[at++]=value;};
        push(double(e.clock_));push(e.inputPhase_);push(double(e.current_));push(double(e.previous_));
        for(const auto& g:e.generations_){
            push(double(g.valid));push(double(g.id));push(g.sourceHz);
#if VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK
            push(g.sourceReadPhase);
#else
            push(std::numeric_limits<double>::quiet_NaN());
#endif
            push(double(g.captureSample));
        }
        return row;
    }
    static bool sourceClock63(std::ostream& output,const RealtimeEngine& e,std::size_t frame,const ClockState& before){
        const auto after=sourceClock(e);std::array<double,ClockColumns> row{};std::size_t at=0;
        const auto push=[&](double value){row[at++]=value;};
        push(double(frame));push(double(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK));push(double(VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK));
        for(double value:before)push(value);for(double value:after)push(value);
        if(at!=row.size())return false;
        output.write(reinterpret_cast<const char*>(row.data()),std::streamsize(sizeof(row)));return bool(output);
    }
    static bool currentTables(std::ostream& output,const RealtimeEngine& e,std::size_t frame,std::size_t& records,std::uint64_t& bytes) {
        const auto& g=e.generations_[std::size_t(e.current_)];
        if(!g.valid||g.captureSample!=frame)return true;
        if(g.tableSize<1||g.tableSize>RealtimeEngine::MaximumSize)return false;
        static_assert(std::is_same<RealtimeEngine::PeriodicSample,float>::value,"Actual profile3 Float table bytes required");
        const std::array<std::uint64_t,4> header{std::uint64_t(frame),g.id,std::uint64_t(g.tableSize),std::uint64_t(e.current_)};
        output.write(reinterpret_cast<const char*>(header.data()),std::streamsize(sizeof(header)));
        for(const auto& channel:g.channel){
            output.write(reinterpret_cast<const char*>(channel.source.data()),std::streamsize(g.tableSize*sizeof(float)));
            output.write(reinterpret_cast<const char*>(channel.target.data()),std::streamsize(g.tableSize*sizeof(float)));
        }
        ++records;bytes+=sizeof(header)+4*std::uint64_t(g.tableSize)*sizeof(float);return bool(output);
    }
};
}
namespace reentry56 {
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

#define ENTRY56_FIELDS(X) \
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
 X("output_r",double(st.outputR)) \
 X("yin_integer_global_minimum",local.yinGlobalMinimum) \
 X("yin_refined_global_minimum",std::numeric_limits<double>::quiet_NaN()) \
 X("yin_selected_integer_lag",double(local.yinSelectedLag)) \
 X("yin_near_minimum_troughs",double(local.yinNearMinimumTroughs)) \
 X("selection_period_samples",local.fullRangeSelection.periodSamples) \
 X("selected_period_samples",local.selected.periodSamples) \
 X("h56_pre_clock",before[0]) \
 X("h56_pre_cycle_valid",before[1]) \
 X("h56_pre_voiced_weight",before[2]) \
 X("h56_pre_current_index",before[3]) \
 X("h56_pre_previous_index",before[4]) \
 X("h56_pre_current_valid",before[5]) \
 X("h56_pre_current_id",before[6]) \
 X("h56_clock",state[0]) \
 X("h56_reset_epoch",state[1]) \
 X("h56_cycle_valid",state[2]) \
 X("h56_pitch_initialized",state[3]) \
 X("h56_last_adaptive_update",state[4]) \
 X("h56_last_capture",state[5]) \
 X("h56_last_retune",state[6]) \
 X("h56_current_index",state[7]) \
 X("h56_previous_index",state[8]) \
 X("h56_blend_position",state[9]) \
 X("h56_blend_length",state[10]) \
 X("h56_gain_coefficient",state[11]) \
 X("h56_voicing_coefficient",state[12]) \
 X("h56_smoothed_pitch",state[13]) \
 X("h56_smoothed_formant",state[14]) \
 X("h56_smoothed_drive",state[15]) \
 X("h56_smoothed_mix",state[16]) \
 X("h56_smoothed_gain",state[17]) \
 X("h56_smoothed_bypass",state[18]) \
 X("h56_correlation_l",state[19]) \
 X("h56_reference_l",state[20]) \
 X("h56_correlation_r",state[21]) \
 X("h56_reference_r",state[22]) \
 X("h56_new_valid",state[23]) \
 X("h56_new_id",state[24]) \
 X("h56_new_N",state[25]) \
 X("h56_new_period",state[26]) \
 X("h56_new_source_hz",state[27]) \
 X("h56_new_start",state[28]) \
 X("h56_new_phase_offset",state[29]) \
 X("h56_new_target_phase_offset",state[30]) \
 X("h56_new_capture_sample",state[31]) \
 X("h56_new_target_sample",state[32]) \
 X("h56_new_pitch_ratio",state[33]) \
 X("h56_new_formant_ratio",state[34]) \
 X("h56_new_max_harmonic",state[35]) \
 X("h56_old_valid",state[36]) \
 X("h56_old_id",state[37]) \
 X("h56_old_N",state[38]) \
 X("h56_old_period",state[39]) \
 X("h56_old_source_hz",state[40]) \
 X("h56_old_start",state[41]) \
 X("h56_old_phase_offset",state[42]) \
 X("h56_old_target_phase_offset",state[43]) \
 X("h56_old_capture_sample",state[44]) \
 X("h56_old_target_sample",state[45]) \
 X("h56_old_pitch_ratio",state[46]) \
 X("h56_old_formant_ratio",state[47]) \
 X("h56_old_max_harmonic",state[48]) \
 X("h56_read_weight",state[49]) \
 X("h56_read_tables",state[50]) \
 X("h56_read_new_source_l",state[51]) \
 X("h56_read_new_source_r",state[52]) \
 X("h56_read_old_source_l",state[53]) \
 X("h56_read_old_source_r",state[54]) \
 X("h56_read_new_target_l",state[55]) \
 X("h56_read_new_target_r",state[56]) \
 X("h56_read_old_target_l",state[57]) \
 X("h56_read_old_target_r",state[58]) \
 X("h56_read_in_model_l",state[59]) \
 X("h56_read_in_model_r",state[60]) \
 X("h56_read_out_model_l",state[61]) \
 X("h56_read_out_model_r",state[62]) \
 X("h56_reader_success",state[63]) \
 X("h56_reread_stems_exact",state[64])

#define ENTRY56_NAME(name,value) name,
constexpr const char* TraceColumns[]={ENTRY56_FIELDS(ENTRY56_NAME)};
#undef ENTRY56_NAME
constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(*TraceColumns);
static_assert(Columns==169,"Keep the original169 trace columns");
#if VOXSHIFT_REENTRY56_TRACE
void observe(const vox::RealtimeEngine& e,std::size_t frame,const std::array<double,7>& before,double* destination){
    const auto state=vox::RealtimeEngineTestAccess::snapshot(e);
    const auto ob=e.observation();const auto st=e.stems();const auto route=e.renderRoute();
    const auto guidance=e.pitchGuidance();const auto local=e.lastLocalPitchEvidence();const auto schedule=e.captureSchedule();
#define ENTRY56_VALUE(name,value) value,
    const std::array<double,Columns> row{ENTRY56_FIELDS(ENTRY56_VALUE)};
#undef ENTRY56_VALUE
    std::memcpy(destination,row.data(),sizeof(row));
}
#endif
}

int main(int argc,char** argv){
    using namespace reentry56;
    try{
        require(argc==13,"RATE BLOCK TRACE_PATH META_PATH N0 N1 N2 N3 N4 N5 N6 N7 required");
        const int rate=std::stoi(argv[1]);const auto block=std::stoul(argv[2]);
        require(rate==44100&&block==128,"Original natural56 rate44100/block128 required");
        const std::string tracePath=argv[3],metaPath=argv[4];
        require((VOXSHIFT_REENTRY56_TRACE&&tracePath!="-")||(!VOXSHIFT_REENTRY56_TRACE&&tracePath=="-"),"Trace flag/path mismatch");
        std::array<float,8> normalized{};
        for(std::size_t i=0;i<8;++i){normalized[i]=std::stof(argv[5+i]);require(std::isfinite(normalized[i])&&normalized[i]>=0.f&&normalized[i]<=1.f,"Invalid accepted control");}
        const auto params=parameters();const auto initial=controls(params,normalized);
        require(initial.mode==0&&initial.drive==0.&&!initial.link&&(initial.mix==0.||initial.mix==1.),"Phase-source diagnostic requires Transpose Drive0 Linkoff and Mix0 or Mix100");
        require((initial.pitch==-12.&&initial.formant==-3.)||(initial.pitch==0.&&initial.formant==0.),"Use fixed shifted or identity controls");
        std::vector<float> source;std::array<float,4096> buffer{};
        while(const auto count=std::fread(buffer.data(),sizeof(float),buffer.size(),stdin))source.insert(source.end(),buffer.begin(),buffer.begin()+std::ptrdiff_t(count));
        require(!std::ferror(stdin)&&!source.empty()&&source.size()%256==0,"Complete128-frame stereo input required");
        for(float x:source)require(std::isfinite(x),"Only finite original input is in this cohort");
        const std::size_t frames=source.size()/2;std::vector<float> output(source.size());
        require(frames<(std::uint64_t(1)<<40),"Exact trace integers required");
        std::vector<double> trace;std::size_t tableRecords=0;std::uint64_t tableBytes=0;
#if VOXSHIFT_REENTRY56_TRACE
        trace.resize(frames*Columns);std::ofstream clocks(tracePath+".source-clock63",std::ios::binary);require(bool(clocks),"Cannot open direct source-clock sidecar");std::ofstream transient(tracePath+".transient57",std::ios::binary);require(bool(transient),"Cannot open transient57 sidecar");std::ofstream tables(tracePath+".tables56",std::ios::binary);require(bool(tables),"Cannot open owned table dump");
#endif
        const auto setupFp=fp();require(setupFp.available&&setupFp.rounding==FE_TONEAREST,"Observed caller RNE required");
        auto engine=std::make_unique<vox::RealtimeEngine>();const auto settings=voxshift_detail::rollingSettings();
        require(settings.minimumPitchWindowPeriods==1.&&settings.minimumRenderPitchHz==110.&&settings.modelGainTimeSeconds==.00035,"Actual installed rolling settings required");
        engine->prepare(float(rate),settings);engine->reset(initial);engine->reset(initial);
        const auto preloopFp=fp();require(same(setupFp,preloopFp),"Preparation changed caller FP controls");
        Fp callbackFp{};bool stable=true;
        for(std::size_t begin=0;begin<frames;begin+=Block){
            mpc::ScopedDenormalsOff denormalsOff;const auto inside=fp();
            if(begin==0)callbackFp=inside;else stable=stable&&same(callbackFp,inside);
            const auto current=controls(params,normalized);if(begin==0)engine->reset(current);
            for(std::size_t offset=0;offset<Block;++offset){
                const auto frame=begin+offset;
#if VOXSHIFT_REENTRY56_TRACE
                const auto before=vox::RealtimeEngineTestAccess::before(*engine);
                const auto sourceClockBefore=vox::RealtimeEngineTestAccess::sourceClock(*engine);
#endif
                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);
#if VOXSHIFT_REENTRY56_TRACE
                observe(*engine,frame,before,trace.data()+frame*Columns);
                require(vox::RealtimeEngineTestAccess::currentTables(tables,*engine,frame,tableRecords,tableBytes),"Cannot write owned current table bytes");
                require(vox::RealtimeEngineTestAccess::transient57(transient,*engine,frame),"Cannot write transient57 sidecar");
                require(vox::RealtimeEngineTestAccess::sourceClock63(clocks,*engine,frame,sourceClockBefore),"Cannot write direct source-clock sidecar");
#endif
            }
            stable=stable&&same(callbackFp,fp());
        }
#if VOXSHIFT_REENTRY56_TRACE
        clocks.close();require(bool(clocks),"Direct source-clock sidecar close failed");
        transient.close();require(bool(transient),"Transient57 sidecar close failed");
        tables.close();require(bool(tables),"Current table dump close failed");
        std::ofstream dump(tracePath,std::ios::binary);require(bool(dump),"Cannot open owned trace");
        dump.write(reinterpret_cast<const char*>(trace.data()),std::streamsize(trace.size()*sizeof(double)));dump.close();require(bool(dump),"Trace close failed");
#endif
        const auto postloopFp=fp();require(stable&&same(setupFp,postloopFp),"FP lifecycle changed");
        require(engine->latencySamples()==0,"Unexpected output queue");for(float x:output)require(std::isfinite(x),"Nonfinite output");
        std::ofstream meta(metaPath);meta.imbue(std::locale::classic());meta<<std::setprecision(17);
        meta<<"{\"schema\":\"voxshift-clean-entry56-trace-v1\",\"rate\":"<<rate<<",\"block\":"<<Block<<",\"frames\":"<<frames
            <<",\"latency_samples\":0,\"timed\":false,\"generation_source_clock_enabled\":"<<VOXSHIFT_TEST_GENERATION_SOURCE_CLOCK<<",\"source_clock_sidecar_columns\":31,\"trace_enabled\":"<<(VOXSHIFT_REENTRY56_TRACE?"true":"false")
            <<",\"trace_rows\":"<<(VOXSHIFT_REENTRY56_TRACE?frames:0)<<",\"trace_dtype\":\"native_float64\",\"trace_column_count\":"<<Columns<<",\"trace_columns\":[";
        for(std::size_t i=0;i<Columns;++i)meta<<(i?",":"")<<'\"'<<TraceColumns[i]<<'\"';
        meta<<"],\"table_records\":"<<tableRecords<<",\"table_bytes\":"<<tableBytes<<",\"normalized_controls\":[";
        for(std::size_t i=0;i<8;++i)meta<<(i?",":"")<<double(normalized[i]);
        meta<<"],\"plain_controls\":[";for(std::size_t i=0;i<8;++i)meta<<(i?",":"")<<double(params[i].toPlain(normalized[i]));
        meta<<"],\"engine_controls\":{\"gain\":"<<initial.gain<<",\"pitch\":"<<initial.pitch<<",\"formant\":"<<initial.formant
            <<",\"link\":false,\"mode\":"<<initial.mode<<",\"drive\":"<<initial.drive<<",\"mix\":"<<initial.mix<<",\"bypass\":"<<(initial.bypass?"true":"false")<<"}"
            <<",\"analysis_band_hz\":[70,15000],\"minimum_pitch_window_periods\":1,\"minimum_render_pitch_hz\":110,\"model_gain_seconds\":0.00035"
            <<",\"synthetic_guidance\":false,\"production_header_instrumented\":false,\"refined_global_minimum_available\":false,\"fp_environment\":{\"caller_controls_preserved\":true,\"callback_controls_stable\":true,\"setup\":";
        writeFp(meta,setupFp);meta<<",\"preloop\":";writeFp(meta,preloopFp);meta<<",\"inside_callback\":";writeFp(meta,callbackFp);
        meta<<",\"postloop\":";writeFp(meta,postloopFp);meta<<"}}\n";meta.close();require(bool(meta),"Metadata close failed");
        require(std::fwrite(output.data(),sizeof(float),output.size(),stdout)==output.size(),"PCM write failed");return 0;
    }catch(const std::exception& error){std::fprintf(stderr,"clean_entry56: %s\n",error.what());return 2;}
}
