// Source-only Dropout42 observer. No callback timing or device transport.
// The complete SDK PCM must match this engine before interpreting its trace.
// Build only with the recipe's explicit frozen support/source include roots.
#ifndef VOXSHIFT_REALTIME_TEST_ACCESS
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#endif
#if VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error handoff48_requires_explicit_friend_test_access
#endif
#ifndef VOXSHIFT_TEST_APPLIED_PITCH48
#error handoff48_requires_explicit_compile_role_0_or_1
#endif
#include "mpc_plugin.h"
#include "VoxShiftRenderer.h"
#ifndef VOXSHIFT_OBSERVE_SOURCE_FUTURE55
#define VOXSHIFT_OBSERVE_SOURCE_FUTURE55 0
#endif
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 != 0 && VOXSHIFT_OBSERVE_SOURCE_FUTURE55 != 1
#error Source_future55_requires_0_or_1
#endif
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Source_future55_requires_frozen_runtime3_backend6_test_access
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS || VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || VOXSHIFT_TEST_SOURCE_CLOCK51
#error Source_future55_requires_original_SDK_tables_reads_and_global_carrier
#endif
#if VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_PHYSICAL_PHASE54 || VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_OBSERVE_SOURCE_PROJECTION54
#error Source_future55_must_remain_isolated_from_other_interventions
#endif
#endif
#ifndef VOXSHIFT_TEST_SOURCE_CLOCK51
#error source_clock51_requires_explicit_compile_role_0_or_1
#endif
#ifndef VOXSHIFT_TEST_CAPTURE_REPRESENTATION50
#error capture50_requires_explicit_compile_role_0_or_1
#endif
#ifndef VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
#define VOXSHIFT_CAPTURE_STAGE50_AVAILABLE 0
#endif
#if VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS
#error capture50_observer_requires_ordinary_tables_and_reads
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

namespace vox {
struct RealtimeEngineTestAccess {
    static void request(RealtimeEngine& e,int arm,std::size_t frame) noexcept {
#if VOXSHIFT_TEST_APPLIED_PITCH48
        auto& request=e.appliedPitch48Request_;
        request.sampleIndex=e.clock_;request.resetEpoch=e.resetEpoch_;request.sampleRate=e.rate_;
        request.enabled=arm!=0 && frame>=11025 && frame<220500;
        request.targetHz=arm==2?110.:(arm==3&&frame>=66167&&frame<132323?110.:220.);
#else
        (void)e;(void)arm;(void)frame;
#endif
    }
    static std::array<double,99> snapshot(const RealtimeEngine& e) noexcept {
        const auto& newer=e.generations_[std::size_t(e.current_)];
        const auto& older=e.generations_[std::size_t(e.previous_)];
#if VOXSHIFT_TEST_APPLIED_PITCH48
        const auto& v=e.appliedPitch48View_;const auto& r=e.appliedPitch48Reads_;
        return {double(e.clock_),
            double(e.resetEpoch_),
            e.hz_,
            e.rate_/e.hz_,
            double(e.pitchInitialized_),
            double(e.lastAdaptivePitchUpdate_),
            double(e.lastCapture_),
            double(e.lastRetune_),
            double(e.current_),
            double(e.previous_),
            double(e.blendPosition_),
            double(e.blendLength_),
            e.gainCoefficient_,
            e.voicingCoefficient_,
            e.channels_[0].correlation,
            e.channels_[0].reference,
            e.channels_[1].correlation,
            e.channels_[1].reference,
            double(newer.valid),
            double(newer.id),
            double(newer.tableSize),
            double(newer.period),
            double(newer.sourceHz),
            double(newer.start),
            double(newer.phaseOffset),
            double(newer.targetPhaseOffset),
            double(newer.captureSample),
            double(newer.targetSample),
            double(newer.pitchRatio),
            double(newer.formantRatio),
            double(newer.maximumHarmonic),
            double(older.valid),
            double(older.id),
            double(older.tableSize),
            double(older.period),
            double(older.sourceHz),
            double(older.start),
            double(older.phaseOffset),
            double(older.targetPhaseOffset),
            double(older.captureSample),
            double(older.targetSample),
            double(older.pitchRatio),
            double(older.formantRatio),
            double(older.maximumHarmonic),
            double(v.status),
            double(v.sampleIndex),
            double(v.resetEpoch),
            v.sampleRate,
            double(v.requestEnabled),
            double(v.synthetic),
            v.targetHz,
            v.periodSamples,
            v.confidence,
            double(v.hasSyntheticPublication),
            double(v.lastSyntheticPublicationSample),
            double(v.naturalConfirmedAvailable),
            double(v.naturalProvisional),
            double(v.effectiveConfirmedAvailable),
            double(v.effectiveProvisional),
            double(v.localEstimate.frequencyHz),
            double(v.localEstimate.periodSamples),
            double(v.localEstimate.confidence),
            double(v.localEstimate.ready),
            double(v.localEstimate.voiced),
            double(v.localEstimate.updated),
            double(v.localEstimate.estimateSample),
            double(v.localEstimate.samplesSeen),
            double(v.arbitratedEstimate.frequencyHz),
            double(v.arbitratedEstimate.periodSamples),
            double(v.arbitratedEstimate.confidence),
            double(v.arbitratedEstimate.ready),
            double(v.arbitratedEstimate.voiced),
            double(v.arbitratedEstimate.updated),
            double(v.arbitratedEstimate.estimateSample),
            double(v.arbitratedEstimate.samplesSeen),
            double(v.effectiveEstimate.frequencyHz),
            double(v.effectiveEstimate.periodSamples),
            double(v.effectiveEstimate.confidence),
            double(v.effectiveEstimate.ready),
            double(v.effectiveEstimate.voiced),
            double(v.effectiveEstimate.updated),
            double(v.effectiveEstimate.estimateSample),
            double(v.effectiveEstimate.samplesSeen),
            double(r.sampleIndex),
            double(r.readTables),
            double(r.separateReadsAvailable),
            r.weight,
            r.newSource[0],
            r.newSource[1],
            r.oldSource[0],
            r.oldSource[1],
            r.newTarget[0],
            r.newTarget[1],
            r.oldTarget[0],
            r.oldTarget[1],
            r.inModel[0],
            r.inModel[1],
            r.outModel[0],
            r.outModel[1]};
#else
        return {double(e.clock_),
            double(e.resetEpoch_),
            e.hz_,
            e.rate_/e.hz_,
            double(e.pitchInitialized_),
            double(e.lastAdaptivePitchUpdate_),
            double(e.lastCapture_),
            double(e.lastRetune_),
            double(e.current_),
            double(e.previous_),
            double(e.blendPosition_),
            double(e.blendLength_),
            e.gainCoefficient_,
            e.voicingCoefficient_,
            e.channels_[0].correlation,
            e.channels_[0].reference,
            e.channels_[1].correlation,
            e.channels_[1].reference,
            double(newer.valid),
            double(newer.id),
            double(newer.tableSize),
            double(newer.period),
            double(newer.sourceHz),
            double(newer.start),
            double(newer.phaseOffset),
            double(newer.targetPhaseOffset),
            double(newer.captureSample),
            double(newer.targetSample),
            double(newer.pitchRatio),
            double(newer.formantRatio),
            double(newer.maximumHarmonic),
            double(older.valid),
            double(older.id),
            double(older.tableSize),
            double(older.period),
            double(older.sourceHz),
            double(older.start),
            double(older.phaseOffset),
            double(older.targetPhaseOffset),
            double(older.captureSample),
            double(older.targetSample),
            double(older.pitchRatio),
            double(older.formantRatio),
            double(older.maximumHarmonic),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN(),
            std::numeric_limits<double>::quiet_NaN()};
#endif
    }
    static std::array<double,44> capture50(const RealtimeEngine& e,std::size_t frame) noexcept {
        std::array<double,44> values;
        values.fill(std::numeric_limits<double>::quiet_NaN());
        values[0]=0.;
#if VOXSHIFT_CAPTURE_STAGE50_AVAILABLE
        const auto& o=e.captureRepresentation50Observation_;
        values[0]=double(o.available);
        values[1]=double(o.sampleIndex);
        values[2]=double(o.attempted);
        values[3]=double(o.attemptSerial);
        values[4]=double(o.accepted);
        values[5]=double(o.qualifiedEffective);
        values[6]=double(o.usedConfirmedEvidence);
        values[7]=double(o.legacyFallback);
        values[8]=double(o.smoothedHz);
        values[9]=double(o.effectiveHz);
        values[10]=double(o.basisHz);
        values[11]=double(o.period);
        values[12]=double(o.selectedSize);
        values[13]=double(o.beforeValid);
        values[14]=double(o.beforeGeneration);
        values[15]=double(o.afterGeneration);
        values[16]=double(o.beforeLastCapture);
        values[17]=double(o.beforePeriod);
        values[18]=double(o.beforeSize);
#endif
        const auto& newer=e.generations_[std::size_t(e.current_)];
        const auto& older=e.generations_[std::size_t(e.previous_)];
        const bool accepted=newer.valid&&newer.captureSample==frame;
        values[19]=double(accepted);
        if(!accepted)return values;
        if(newer.valid&&newer.tableSize>0&&newer.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=newer.channel[0].source;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<newer.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[36]=sumSquares/double(newer.tableSize);
            values[20]=minimum;values[22]=maximum;
        }
        if(newer.valid&&newer.tableSize>0&&newer.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=newer.channel[1].source;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<newer.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[37]=sumSquares/double(newer.tableSize);
            values[21]=minimum;values[23]=maximum;
        }
        if(newer.valid&&newer.tableSize>0&&newer.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=newer.channel[0].target;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<newer.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[38]=sumSquares/double(newer.tableSize);
            values[24]=minimum;values[26]=maximum;
        }
        if(newer.valid&&newer.tableSize>0&&newer.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=newer.channel[1].target;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<newer.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[39]=sumSquares/double(newer.tableSize);
            values[25]=minimum;values[27]=maximum;
        }
        if(older.valid&&older.tableSize>0&&older.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=older.channel[0].source;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<older.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[40]=sumSquares/double(older.tableSize);
            values[28]=minimum;values[30]=maximum;
        }
        if(older.valid&&older.tableSize>0&&older.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=older.channel[1].source;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<older.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[41]=sumSquares/double(older.tableSize);
            values[29]=minimum;values[31]=maximum;
        }
        if(older.valid&&older.tableSize>0&&older.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=older.channel[0].target;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<older.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[42]=sumSquares/double(older.tableSize);
            values[32]=minimum;values[34]=maximum;
        }
        if(older.valid&&older.tableSize>0&&older.tableSize<=RealtimeEngine::MaximumSize){
            const auto& table=older.channel[1].target;
            double minimum=double(table[0]),maximum=double(table[0]);
            double sumSquares=double(table[0])*double(table[0]);
            for(int i=1;i<older.tableSize;++i){
                const double value=double(table[std::size_t(i)]);
                minimum=std::min(minimum,value);maximum=std::max(maximum,value);
                sumSquares+=value*value;
            }
            values[43]=sumSquares/double(older.tableSize);
            values[33]=minimum;values[35]=maximum;
        }
        return values;
    }

    static std::array<double,3> source51(const RealtimeEngine& e) noexcept {
#if VOXSHIFT_TEST_SOURCE_CLOCK51
        return {e.generations_[std::size_t(e.current_)].sourcePhase51,
                e.generations_[std::size_t(e.previous_)].sourcePhase51,1.};
#else
        (void)e;
        return {std::numeric_limits<double>::quiet_NaN(),
                std::numeric_limits<double>::quiet_NaN(),0.};
#endif
    }
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
    struct Source55Snapshot {
        std::array<double,48> header{};
        std::array<double,2112> prediction{};
        int status=1;
        bool prepared=false;
    };
    static void source55Freeze(Source55Snapshot& s,const RealtimeEngine& e,std::size_t frame,std::size_t frames,int arm) {
        constexpr std::array<int,33> shifts{0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6,-7,7,-8,8,-9,9,-10,10,-11,11,-12,12,-13,13,-14,14,-15,15,-16,16};
        const double unavailable=std::numeric_limits<double>::quiet_NaN();
        s.header.fill(unavailable);s.prediction.fill(unavailable);s.prepared=true;s.status=0;
        const auto& newer=e.generations_[std::size_t(e.current_)];const auto& older=e.generations_[std::size_t(e.previous_)];
        const auto& cached=e.appliedPitch48Reads_;
        const double phase=e.inputPhase_;
        const auto support=[&](const auto& g){
            const double end=g.start+g.period*(g.tableSize-1.)/g.tableSize;
            return std::floor(double(frame)-end+1.)-RealtimeEngine::Sinc::leftSupport-1.;
        };
        const double newAge=support(newer),oldAge=support(older),newLatest=double(frame)-newAge+1.,oldLatest=double(frame)-oldAge+1.;
        s.header={55.,1.,double(frame),unavailable,unavailable,double(frames),double(arm),e.rate_,0.,0.,1.,32.,
            double(e.current_),double(e.previous_),cached.weight,e.voicedWeight_,newer.sourceHz,older.sourceHz,
            double(newer.tableSize),double(older.tableSize),phase,phase,newer.phaseOffset,older.phaseOffset,
            double(newer.captureSample),double(older.captureSample),newer.start,older.start,newer.period,older.period,
            newAge,oldAge,newLatest,oldLatest,cached.inModel[0],cached.inModel[1],unavailable,unavailable,
            double(e.stems_.dryL),double(e.stems_.dryR),unavailable,unavailable,unavailable,unavailable,0.,0.,double(frame+1),double(frame+32)};
        if(!newer.valid||!older.valid||!cached.readTables||!cached.separateReadsAvailable)s.status=1;
        else if(newer.captureSample!=frame)s.status=2;
        else if(!std::isfinite(newLatest)||!std::isfinite(oldLatest)||!(newLatest<double(frame+1))||!(oldLatest<double(frame+1)))s.status=3;
        if(s.status==0){
            // All predictions are computed at the anchor, before any input at
            // anchor+1..32 has been written. No array/prediction is recomputed.
            const auto& reader=e.selectedReader();
            for(std::size_t channel=0;channel<2&&s.status==0;++channel)
                for(std::size_t shift=0;shift<33&&s.status==0;++shift)
                    for(int future=0;future<=32&&s.status==0;++future){
                        if(future==0&&shift!=0)continue;
                        const int delta=shifts[shift]+future;
                        const double newPhase=delta==0?phase:phase+double(delta)*(newer.sourceHz/e.rate_);
                        const double oldPhase=delta==0?phase:phase+double(delta)*(older.sourceHz/e.rate_);
                        const double newCoordinate=RealtimeEngine::wrapPhase(newPhase+newer.phaseOffset)*newer.tableSize;
                        const double oldCoordinate=RealtimeEngine::wrapPhase(oldPhase+older.phaseOffset)*older.tableSize;
                        double newValue=0.,oldValue=0.;
                        if(!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                                newer.channel[channel].source.data(),std::size_t(newer.tableSize),newCoordinate,newValue)
                            ||!reader.readPeriodicWithPolicy<dsp_lab::runtime::SincMixedPrecision::float32Fma,dsp_lab::runtime::SincMixedBackend::neon4>(
                                older.channel[channel].source.data(),std::size_t(older.tableSize),oldCoordinate,oldValue)){
                            s.status=5;break;
                        }
                        const double value=oldValue+(newValue-oldValue)*cached.weight;
                        if(!std::isfinite(value)){s.status=5;break;}
                        if(future==0){
                            s.header[36+channel]=value;
                            if(std::memcmp(&value,&cached.inModel[channel],sizeof(double))!=0)s.status=4;
                        }else s.prediction[(channel*33+shift)*32+std::size_t(future-1)]=value;
                    }
        }
        s.header[45]=s.status==0?1.:0.;
    }
    static bool source55Tick(std::ostream& stream,std::array<Source55Snapshot,3>& snapshots,const RealtimeEngine& e,
                             std::size_t frame,std::size_t frames,int arm,std::size_t& recordCount) {
        if(frames!=716160||arm!=0)return true;
        constexpr std::array<std::size_t,3> anchors{17796,17922,464889};
        for(std::size_t at=0;at<anchors.size();++at){
            const auto anchor=anchors[at];auto& s=snapshots[at];
            if(frame==anchor)source55Freeze(s,e,frame,frames,arm);
            if(frame!=anchor+16&&frame!=anchor+32)continue;
            const std::size_t horizon=frame-anchor;
            std::array<double,2224> record;record.fill(std::numeric_limits<double>::quiet_NaN());
            std::copy(s.header.begin(),s.header.end(),record.begin());std::copy(s.prediction.begin(),s.prediction.end(),record.begin()+112);
            record[3]=double(frame);record[4]=double(horizon);record[10]=s.prepared?1.:0.;
            record[40]=double(e.stems_.dryL);record[41]=double(e.stems_.dryR);
            int status=s.status;
            if(!s.prepared||e.clock_<horizon)status=6;
            if(status==0){
                for(std::size_t channel=0;channel<2&&status==0;++channel){
                    using Window=dsp_lab::runtime::DelayLine<float>::RawIntegralWindow;
                    using Span=dsp_lab::runtime::DelayLine<float>::ReverseSpan;
                    Window window;Span span;std::size_t consumed=0;
                    if(!e.channels_[channel].raw.underlying().rawIntegralWindow(1,horizon,window)){status=7;break;}
                    while(window.readNextSpan(span))for(std::size_t i=span.size;i>0;--i){
                        if(consumed>=horizon){status=7;break;}
                        record[48+channel*32+(horizon-1-consumed)]=double(span.data[i-1]);++consumed;
                    }
                    if(consumed!=horizon){status=7;break;}
                    record[42+channel]=record[48+channel*32+horizon-1];
                    if(std::memcmp(&record[42+channel],&record[40+channel],sizeof(double))!=0)status=8;
                }
            }
            record[8]=status==0?1.:0.;record[9]=double(status);
            stream.write(reinterpret_cast<const char*>(record.data()),std::streamsize(record.size()*sizeof(double)));
            if(!stream)return false;
            ++recordCount;
        }
        return true;
    }
#endif

};
}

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
 X("output_r",double(st.outputR)) \
 X("yin_integer_global_minimum",local.yinGlobalMinimum) \
 X("yin_refined_global_minimum",local.yinRefinedGlobalMinimum) \
 X("yin_selected_integer_lag",double(local.yinSelectedLag)) \
 X("yin_near_minimum_troughs",double(local.yinNearMinimumTroughs)) \
 X("selection_period_samples",local.fullRangeSelection.periodSamples) \
 X("selected_period_samples",local.selected.periodSamples) \
 X("h48_clock",handoff[0]) \
 X("h48_reset_epoch",handoff[1]) \
 X("h48_actual_hz",handoff[2]) \
 X("h48_actual_period",handoff[3]) \
 X("h48_pitch_initialized",handoff[4]) \
 X("h48_last_adaptive_update",handoff[5]) \
 X("h48_last_capture",handoff[6]) \
 X("h48_last_retune",handoff[7]) \
 X("h48_current_index",handoff[8]) \
 X("h48_previous_index",handoff[9]) \
 X("h48_private_blend_position",handoff[10]) \
 X("h48_private_blend_length",handoff[11]) \
 X("h48_gain_coefficient",handoff[12]) \
 X("h48_voicing_coefficient",handoff[13]) \
 X("h48_correlation_l",handoff[14]) \
 X("h48_reference_l",handoff[15]) \
 X("h48_correlation_r",handoff[16]) \
 X("h48_reference_r",handoff[17]) \
 X("h48_new_valid",handoff[18]) \
 X("h48_new_id",handoff[19]) \
 X("h48_new_N",handoff[20]) \
 X("h48_new_period",handoff[21]) \
 X("h48_new_source_hz",handoff[22]) \
 X("h48_new_start",handoff[23]) \
 X("h48_new_phase_offset",handoff[24]) \
 X("h48_new_target_phase_offset",handoff[25]) \
 X("h48_new_capture_sample",handoff[26]) \
 X("h48_new_target_sample",handoff[27]) \
 X("h48_new_pitch_ratio",handoff[28]) \
 X("h48_new_formant_ratio",handoff[29]) \
 X("h48_new_max_harmonic",handoff[30]) \
 X("h48_old_valid",handoff[31]) \
 X("h48_old_id",handoff[32]) \
 X("h48_old_N",handoff[33]) \
 X("h48_old_period",handoff[34]) \
 X("h48_old_source_hz",handoff[35]) \
 X("h48_old_start",handoff[36]) \
 X("h48_old_phase_offset",handoff[37]) \
 X("h48_old_target_phase_offset",handoff[38]) \
 X("h48_old_capture_sample",handoff[39]) \
 X("h48_old_target_sample",handoff[40]) \
 X("h48_old_pitch_ratio",handoff[41]) \
 X("h48_old_formant_ratio",handoff[42]) \
 X("h48_old_max_harmonic",handoff[43]) \
 X("h48_view_status",handoff[44]) \
 X("h48_view_sample",handoff[45]) \
 X("h48_view_epoch",handoff[46]) \
 X("h48_view_rate",handoff[47]) \
 X("h48_view_requested",handoff[48]) \
 X("h48_view_synthetic",handoff[49]) \
 X("h48_view_target_hz",handoff[50]) \
 X("h48_view_target_period",handoff[51]) \
 X("h48_view_confidence",handoff[52]) \
 X("h48_view_has_publication",handoff[53]) \
 X("h48_view_last_publication",handoff[54]) \
 X("h48_natural_confirmed",handoff[55]) \
 X("h48_natural_provisional",handoff[56]) \
 X("h48_effective_confirmed",handoff[57]) \
 X("h48_effective_provisional",handoff[58]) \
 X("h48_local_hz",handoff[59]) \
 X("h48_local_period",handoff[60]) \
 X("h48_local_confidence",handoff[61]) \
 X("h48_local_ready",handoff[62]) \
 X("h48_local_voiced",handoff[63]) \
 X("h48_local_updated",handoff[64]) \
 X("h48_local_sample",handoff[65]) \
 X("h48_local_samples_seen",handoff[66]) \
 X("h48_arbitrated_hz",handoff[67]) \
 X("h48_arbitrated_period",handoff[68]) \
 X("h48_arbitrated_confidence",handoff[69]) \
 X("h48_arbitrated_ready",handoff[70]) \
 X("h48_arbitrated_voiced",handoff[71]) \
 X("h48_arbitrated_updated",handoff[72]) \
 X("h48_arbitrated_sample",handoff[73]) \
 X("h48_arbitrated_samples_seen",handoff[74]) \
 X("h48_effective_hz",handoff[75]) \
 X("h48_effective_period",handoff[76]) \
 X("h48_effective_confidence",handoff[77]) \
 X("h48_effective_ready",handoff[78]) \
 X("h48_effective_voiced",handoff[79]) \
 X("h48_effective_updated",handoff[80]) \
 X("h48_effective_sample",handoff[81]) \
 X("h48_effective_samples_seen",handoff[82]) \
 X("h48_read_sample",handoff[83]) \
 X("h48_read_tables",handoff[84]) \
 X("h48_separate_reads_available",handoff[85]) \
 X("h48_read_weight",handoff[86]) \
 X("h48_read_new_source_l",handoff[87]) \
 X("h48_read_new_source_r",handoff[88]) \
 X("h48_read_old_source_l",handoff[89]) \
 X("h48_read_old_source_r",handoff[90]) \
 X("h48_read_new_target_l",handoff[91]) \
 X("h48_read_new_target_r",handoff[92]) \
 X("h48_read_old_target_l",handoff[93]) \
 X("h48_read_old_target_r",handoff[94]) \
 X("h48_read_in_model_l",handoff[95]) \
 X("h48_read_in_model_r",handoff[96]) \
 X("h48_read_out_model_l",handoff[97]) \
 X("h48_read_out_model_r",handoff[98]) \
 X("h50_stage_available",capture50[0]) \
 X("h50_stage_sample",capture50[1]) \
 X("h50_stage_attempted",capture50[2]) \
 X("h50_stage_attempt_serial",capture50[3]) \
 X("h50_stage_accepted",capture50[4]) \
 X("h50_stage_qualified_effective",capture50[5]) \
 X("h50_stage_used_confirmed",capture50[6]) \
 X("h50_stage_legacy_fallback",capture50[7]) \
 X("h50_stage_smoothed_hz",capture50[8]) \
 X("h50_stage_effective_hz",capture50[9]) \
 X("h50_stage_basis_hz",capture50[10]) \
 X("h50_stage_period",capture50[11]) \
 X("h50_stage_selected_N",capture50[12]) \
 X("h50_stage_before_valid",capture50[13]) \
 X("h50_stage_before_generation",capture50[14]) \
 X("h50_stage_after_generation",capture50[15]) \
 X("h50_stage_before_last_capture",capture50[16]) \
 X("h50_stage_before_period",capture50[17]) \
 X("h50_stage_before_N",capture50[18]) \
 X("h50_capture_tables_available",capture50[19]) \
 X("h50_new_source_minimum_l",capture50[20]) \
 X("h50_new_source_minimum_r",capture50[21]) \
 X("h50_new_source_maximum_l",capture50[22]) \
 X("h50_new_source_maximum_r",capture50[23]) \
 X("h50_new_target_minimum_l",capture50[24]) \
 X("h50_new_target_minimum_r",capture50[25]) \
 X("h50_new_target_maximum_l",capture50[26]) \
 X("h50_new_target_maximum_r",capture50[27]) \
 X("h50_old_source_minimum_l",capture50[28]) \
 X("h50_old_source_minimum_r",capture50[29]) \
 X("h50_old_source_maximum_l",capture50[30]) \
 X("h50_old_source_maximum_r",capture50[31]) \
 X("h50_old_target_minimum_l",capture50[32]) \
 X("h50_old_target_minimum_r",capture50[33]) \
 X("h50_old_target_maximum_l",capture50[34]) \
 X("h50_old_target_maximum_r",capture50[35]) \
 X("h51_new_source_phase",source51[0]) \
 X("h51_old_source_phase",source51[1]) \
 X("h51_clock_available",source51[2]) \
 X("h51_new_source_mean_square_l",capture50[36]) \
 X("h51_new_source_mean_square_r",capture50[37]) \
 X("h51_new_target_mean_square_l",capture50[38]) \
 X("h51_new_target_mean_square_r",capture50[39]) \
 X("h51_old_source_mean_square_l",capture50[40]) \
 X("h51_old_source_mean_square_r",capture50[41]) \
 X("h51_old_target_mean_square_l",capture50[42]) \
 X("h51_old_target_mean_square_r",capture50[43])
#define DROPOUT42_NAME(name,value) name,
constexpr const char* TraceColumns[]{DROPOUT42_FIELDS(DROPOUT42_NAME)};
#undef DROPOUT42_NAME
constexpr std::size_t Columns=sizeof(TraceColumns)/sizeof(TraceColumns[0]);
#if VOXSHIFT_DROPOUT42_TRACE
void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination){
    const auto handoff=vox::RealtimeEngineTestAccess::snapshot(engine);
    const auto capture50=vox::RealtimeEngineTestAccess::capture50(engine,frame);
    const auto source51=vox::RealtimeEngineTestAccess::source51(engine);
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
        require(argc==16,"RATE BLOCK TRACE_PATH META_PATH N0 N1 N2 N3 N4 N5 N6 N7 GATE_HZ AM_SECONDS ARM48 required");
        const int rate=std::stoi(argv[1]);const auto block=std::stoul(argv[2]);
        require((rate==22050||rate==44100||rate==48000)&&block==Block,"Native47 explicit22050/44100/48000 with fixed128");
        const std::string tracePath=argv[3],metaPath=argv[4];
        require((VOXSHIFT_DROPOUT42_TRACE&&tracePath!="-")||(!VOXSHIFT_DROPOUT42_TRACE&&tracePath=="-"),"Trace flag/path mismatch");
        std::array<float,8> normalized{};
        for(std::size_t i=0;i<normalized.size();++i){
            normalized[i]=std::stof(argv[5+i]);
            require(std::isfinite(normalized[i])&&normalized[i]>=0.f&&normalized[i]<=1.f,"Invalid accepted normalized control");
        }
        const double gate=std::stod(argv[13]),am=std::stod(argv[14]);
        const int arm=std::stoi(argv[15]);require(arm>=0&&arm<=3,"Only off/220/110/script arms planned");
#if !VOXSHIFT_TEST_APPLIED_PITCH48
        require(arm==0,"Unmodified original/macro0 observer permits only request-off");
#endif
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
        std::size_t source55Records=0;
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 && VOXSHIFT_DROPOUT42_TRACE
        std::ofstream source55(tracePath+".future55",std::ios::binary);
        require(bool(source55),"Cannot open owned future55 dump");
        std::array<vox::RealtimeEngineTestAccess::Source55Snapshot,3> source55Snapshots{};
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
                vox::RealtimeEngineTestAccess::request(*engine,arm,frame);
                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);
#if VOXSHIFT_DROPOUT42_TRACE
                observe(*engine,frame,trace.data()+frame*Columns);
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55
                require(vox::RealtimeEngineTestAccess::source55Tick(source55,source55Snapshots,*engine,frame,frames,arm,source55Records),"Cannot write owned future55 dump");
#endif
#endif
            }
            callbackFpStable=callbackFpStable&&same(callbackFp,fp());
        }
#if VOXSHIFT_OBSERVE_SOURCE_FUTURE55 && VOXSHIFT_DROPOUT42_TRACE
        source55.close();require(bool(source55),"Cannot complete owned future55 dump");
#endif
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
            <<",\"handoff48_arm\":"<<arm<<",\"handoff48_compile_enabled\":"<<VOXSHIFT_TEST_APPLIED_PITCH48<<",\"capture_representation50_compile_enabled\":"<<VOXSHIFT_TEST_CAPTURE_REPRESENTATION50<<",\"capture_stage50_available\":"<<VOXSHIFT_CAPTURE_STAGE50_AVAILABLE<<",\"source_clock51_compile_enabled\":"<<VOXSHIFT_TEST_SOURCE_CLOCK51<<",\"source_future55_compile_enabled\":"<<VOXSHIFT_OBSERVE_SOURCE_FUTURE55<<",\"source_future55_record_doubles\":2224,\"source_future55_records\":"<<source55Records<<",\"frames\":"<<frames<<",\"callbacks\":"<<frames/Block<<",\"latency_samples\":0,\"timed\":false"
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
