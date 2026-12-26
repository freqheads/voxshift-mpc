// Source-only actual-active-member34 witness. No product layout/API changes.
// Reuse exact existing lifecycle allocation hooks and engine32 rich220 input.
#define main voxshift34_unused_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include "VoxShiftRenderer.h"
#include <iomanip>
#include <iostream>
#include <type_traits>
#include <utility>
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS
#error Existing_RealtimeEngine_test_friend_required
#endif
#if !defined(VOXSHIFT_BLOCKED34_EXPECT_SELECTOR) || (VOXSHIFT_BLOCKED34_EXPECT_SELECTOR != 5 && VOXSHIFT_BLOCKED34_EXPECT_SELECTOR != 6)
#error Explicit_full28_selector5_or6_role_required
#endif
#if VOXSHIFT_STUDIO_RENDERER || VOXSHIFT_GUIDED_STEREO_RENDERER || VOXSHIFT_RUNTIME_PROFILE != 3
#error Actual_common_profile3_required
#endif
#if VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT != 1 || VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP != 1
#error Both_roles_require_snapshot1_and_startup_macro1
#endif
#if defined(VOXSHIFT_RESEARCH_CROSSING_VERIFICATION_SCRATCH) && VOXSHIFT_RESEARCH_CROSSING_VERIFICATION_SCRATCH
#error Cache31_combination_is_excluded
#endif
static_assert(VOXSHIFT_RESEARCH_PITCH_BACKEND==VOXSHIFT_BLOCKED34_EXPECT_SELECTOR,"Actual selector role");
using SelectedYin=vox::runtime_policy::PitchTracker;
namespace vox {
struct RealtimeEngineTestAccess {
    using ActualAdaptive=decltype(std::declval<RealtimeEngine&>().adaptivePitchTracker_);
    using ActualLegacy=decltype(std::declval<RealtimeEngine&>().pitchTracker_);
    static ActualAdaptive& adaptive(RealtimeEngine& e) noexcept {return e.adaptivePitchTracker_;}
    static ActualLegacy& legacy(RealtimeEngine& e) noexcept {return e.pitchTracker_;}
};
}
static_assert(std::is_same<vox::RealtimeEngineTestAccess::ActualAdaptive,vox::AdaptiveVoiceTracker>::value);
static_assert(std::is_same<vox::RealtimeEngineTestAccess::ActualLegacy,SelectedYin>::value);
namespace witness34 {
// Existing explicit-instantiation private-member access pattern. No friend,
// setter, counter, access-specifier edit or storage is added to product types.
template<class Tag,typename Tag::type Member>struct PrivateMember {friend typename Tag::type member(Tag) noexcept {return Member;}};
struct FullRangeTag {using type=SelectedYin vox::AdaptiveVoiceTracker::*;friend type member(FullRangeTag) noexcept;};
struct PreparedTag {using type=bool vox::AdaptiveVoiceTracker::*;friend type member(PreparedTag) noexcept;};
struct CrossingsTag {using type=dsp_lab::runtime::CrossingPeriodHints vox::AdaptiveVoiceTracker::*;friend type member(CrossingsTag) noexcept;};
template struct PrivateMember<FullRangeTag,&vox::AdaptiveVoiceTracker::fullRange_>;
template struct PrivateMember<PreparedTag,&vox::AdaptiveVoiceTracker::prepared_>;
template struct PrivateMember<CrossingsTag,&vox::AdaptiveVoiceTracker::crossings_>;
inline auto& adaptive(vox::RealtimeEngine& e) noexcept {return vox::RealtimeEngineTestAccess::adaptive(e);}
inline auto& yin(vox::RealtimeEngine& e) noexcept {return adaptive(e).*member(FullRangeTag{});}
using ActualYin=std::remove_reference_t<decltype(yin(std::declval<vox::RealtimeEngine&>()))>;
static_assert(std::is_same<ActualYin,SelectedYin>::value,"Actual active adaptive fullRange_ member type");
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
static_assert(std::is_same<ActualYin,dsp_lab::runtime::experimental::BlockedRollingYin8>::value);
static_assert(ActualYin::blockSize==8 && !ActualYin::preservesAccumulatorSequence);
#if defined(__aarch64__)
static_assert(ActualYin::compiledLaneCount()==4);
#else
static_assert(ActualYin::compiledLaneCount()==1);
#endif
#define W34_FIELD(TAG,TYPE,FIELD) struct TAG {using type=TYPE ActualYin::*;friend type member(TAG) noexcept;}; template struct PrivateMember<TAG,&ActualYin::FIELD>;
W34_FIELD(HistoryTag,std::vector<double>,history_)
W34_FIELD(HighTag,std::vector<double>,high_)
W34_FIELD(LowTag,std::vector<double>,low_)
W34_FIELD(NormalizedTag,std::vector<double>,normalized_)
W34_FIELD(NonzeroTag,std::vector<std::uint64_t>,nonzeroBlocks_)
W34_FIELD(CountTag,std::size_t,count_)
W34_FIELD(WriteTag,std::size_t,write_)
W34_FIELD(PhaseTag,std::size_t,phase_)
W34_FIELD(SinceTag,std::size_t,sinceEstimate_)
W34_FIELD(EnergyCountTag,std::size_t,nonzeroEnergy_)
#undef W34_FIELD
#else
using ExpectedReference=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoATwoSumInterleaved4,
    dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
static_assert(std::is_same<ActualYin,ExpectedReference>::value);
#endif
std::uint64_t raw(double value) noexcept {std::uint64_t out=0;std::memcpy(&out,&value,sizeof out);return out;}
bool same(const dsp_lab::runtime::RollingYinResult& a,const dsp_lab::runtime::RollingYinResult& b) noexcept {
    return a.ready==b.ready&&a.voiced==b.voiced&&a.updated==b.updated&&a.samplesSeen==b.samplesSeen&&a.estimateSample==b.estimateSample&&
        raw(a.frequencyHz)==raw(b.frequencyHz)&&raw(a.periodSamples)==raw(b.periodSamples)&&raw(a.confidence)==raw(b.confidence)&&raw(a.rms)==raw(b.rms);
}
std::uintptr_t address(const void* pointer) noexcept {return reinterpret_cast<std::uintptr_t>(pointer);}
std::size_t offset(const void* owner,const void* item) noexcept {return std::size_t(address(item)-address(owner));}
struct State {
    std::size_t count=0,write=0,phase=0,since=0,nonzeroEnergy=0;
    std::array<std::size_t,5> size{},capacity{};std::array<std::uintptr_t,5> data{};
    bool shapes=true,resetValues=true;
};
State state(ActualYin& y) {
    State out;
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    out.count=y.*member(CountTag{});out.write=y.*member(WriteTag{});out.phase=y.*member(PhaseTag{});
    out.since=y.*member(SinceTag{});out.nonzeroEnergy=y.*member(EnergyCountTag{});
    const std::array<const std::vector<double>*,4> values{{&(y.*member(HistoryTag{})),&(y.*member(HighTag{})),&(y.*member(LowTag{})),&(y.*member(NormalizedTag{}))}};
    for(std::size_t k=0;k<values.size();++k){
        const auto& v=*values[k];out.size[k]=v.size();out.capacity[k]=v.capacity();out.data[k]=address(v.data());
        for(double value:v)out.resetValues&=k==3?std::isnan(value):raw(value)==0;
    }
    const auto& counts=y.*member(NonzeroTag{});out.size[4]=counts.size();out.capacity[4]=counts.capacity();out.data[4]=address(counts.data());
    for(auto value:counts)out.resetValues&=value==0;
    out.shapes=out.size==std::array<std::size_t,5>{{1392,680,680,680,680}};
    for(std::size_t k=0;k<out.size.size();++k)out.shapes&=out.capacity[k]>=out.size[k]&&out.data[k]!=0;
#else
    (void)y;
#endif
    return out;
}
bool cleared(ActualYin& y,const State& s) {
    const auto& r=y.result();bool ok=y.prepared()&&!y.ready()&&!r.samplesSeen&&!r.estimateSample&&!r.updated&&!r.voiced&&
        raw(r.frequencyHz)==0&&raw(r.periodSamples)==0&&raw(r.confidence)==0&&raw(r.rms)==0&&std::isnan(y.differenceAtLag(1));
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    ok&=!s.count&&!s.write&&!s.phase&&!s.since&&!s.nonzeroEnergy&&s.shapes&&s.resetValues&&y.blockPhase()==0;
#else
    (void)s;
#endif
    return ok;
}
void emitState(std::ostream& out,const State& s) {
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    out<<"{\"ring_count\":"<<s.count<<",\"ring_write\":"<<s.write<<",\"phase\":"<<s.phase<<",\"since_estimate\":"<<s.since
       <<",\"nonzero_energy_terms\":"<<s.nonzeroEnergy<<",\"expected_shapes\":"<<s.shapes<<",\"reset_vector_values\":"<<s.resetValues<<",\"vectors\":[";
    for(std::size_t k=0;k<s.size.size();++k){if(k)out<<',';out<<"{\"size\":"<<s.size[k]<<",\"capacity\":"<<s.capacity[k]<<",\"data_address\":"<<s.data[k]<<'}';}out<<"]}";
#else
    (void)s;out<<"null";
#endif
}
}

int main() {
    using namespace witness34;
    auto engine=std::make_unique<vox::RealtimeEngine>();auto settings=voxshift_detail::rollingSettings();
    engine->prepare(44100.f,settings);vox::Controls c;c.pitch=12;c.formant=-12;reset(*engine,c);
    auto& a=adaptive(*engine);auto& y=yin(*engine);auto& legacy=vox::RealtimeEngineTestAccess::legacy(*engine);
    const auto initial=state(y);bool stateOK=cleared(y,initial),clockOK=true,publishedOK=true,phaseOK=true,finite=true;
    const std::size_t required=y.requiredHistorySamples();std::size_t queries=0;constexpr double tau=6.283185307179586476925286766559;
    for(std::size_t n=0;n<11025;++n){
        const double phase=tau*220.*double(n)/44100.;
        const float il=float(.18*std::sin(phase+.31)+.06*std::sin(3.*phase+.17));
        const float ir=float(.126*std::sin(phase+.31)+.042*std::sin(3.*phase+.17));
        float left=0,right=0;{RtScope scope(RtKind::tick);forcedAllocation();engine->tick(il,ir,left,right,c);}
        const auto& r=y.result();const bool ready=n+1>=required;
        const bool updated=ready&&((n+1-required)%29==0);
        clockOK&=r.samplesSeen==n+1&&r.ready==ready&&r.updated==updated;
        publishedOK&=same(r,a.result().fullRange);queries+=r.updated;
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
        phaseOK&=y.blockPhase()==(n+1)%ActualYin::blockSize;
#endif
        const auto s=engine->stems();const std::array<float,10> output{{s.periodicL,s.periodicR,s.innovationL,s.innovationR,s.wetL,s.wetR,s.dryL,s.dryR,left,right}};
        for(float value:output)finite&=std::isfinite(value);
        if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 3;
    }
    const auto active=state(y);const auto r=y.result();const auto o=engine->observation();const auto evidence=a.result();
    const bool adaptiveActive=settings.adaptivePitchAnalysis&&(a.*member(PreparedTag{}))&&evidence.samplesSeen==11025&&
        evidence.crossings.samplesSeen==11025&&r.samplesSeen==11025&&evidence.confirmed.available&&legacy.result().samplesSeen==0;
    const auto& crossings=a.*member(CrossingsTag{});
    const auto adaptiveOffset=offset(engine.get(),&a),yinOffset=offset(&a,&y),crossingsOffset=offset(&a,&crossings);
    const bool layout=adaptiveOffset+sizeof(a)<=sizeof(*engine)&&yinOffset+sizeof(y)<=sizeof(a)&&crossingsOffset+sizeof(crossings)<=sizeof(a)&&
        address(&a)%alignof(vox::AdaptiveVoiceTracker)==0&&address(&y)%alignof(ActualYin)==0;
    stateOK&=required==1383&&y.minimumLag()==45&&y.maximumLag()==678&&evidence.fullRangeWindowSamples==704;
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    stateOK&=active.shapes&&active.count==1392&&active.write==11025%1392&&active.phase==1&&active.since==14;
#endif
    reset(*engine,c);const auto final=state(y);stateOK&=cleared(y,final);
    const bool storage=initial.size==final.size&&initial.capacity==final.capacity&&initial.data==final.data;
    const bool noAllocation=allocation[1]==0&&deallocation[1]==0&&allocation[2]==0&&deallocation[2]==0;
    const bool passed=finite&&stateOK&&clockOK&&publishedOK&&phaseOK&&adaptiveActive&&layout&&storage&&noAllocation&&
        r.estimateSample==11011&&queries==333&&engine->latencySamples()==0&&o.pitchUpdates>0&&o.modelUpdates>0&&o.targetTableUpdates>0&&
        std::isfinite(o.modelGainL)&&std::isfinite(o.modelGainR)&&!o.modelFailures&&!o.filterFailures&&!o.futureReadAttempts&&!o.staleReadAttempts;
    std::cerr<<std::boolalpha<<std::setprecision(17);
    std::cerr<<"{\"schema\":\"voxshift34-actual-active-member-witness-v1\",\"passed\":"<<passed
      <<",\"selector\":"<<VOXSHIFT_RESEARCH_PITCH_BACKEND<<",\"snapshot\":1,\"startup_macro\":1,\"profile\":3,\"cache31_combination\":false,\"actual_active_type_exact\":true";
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    std::cerr<<",\"actual_active_type\":\"dsp_lab::runtime::experimental::BlockedRollingYin8\",\"block_size\":"<<ActualYin::blockSize
      <<",\"compiled_lanes\":"<<ActualYin::compiledLaneCount()<<",\"preservesAccumulatorSequence\":"<<ActualYin::preservesAccumulatorSequence
      <<",\"shared_backend_encoding\":null";
#else
    std::cerr<<",\"actual_active_type\":\"NeumaierRollingYin<neon4SoATwoSumInterleaved4,deferred8,deferred8>\",\"block_size\":null,\"compiled_lanes\":null,\"preservesAccumulatorSequence\":null,\"shared_backend_encoding\":null";
#endif
    std::cerr<<",\"engine_bytes\":"<<sizeof(*engine)<<",\"engine_align\":"<<alignof(vox::RealtimeEngine)
      <<",\"adaptive_bytes\":"<<sizeof(a)<<",\"adaptive_align\":"<<alignof(vox::AdaptiveVoiceTracker)<<",\"adaptive_member_offset\":"<<adaptiveOffset
      <<",\"active_yin_bytes\":"<<sizeof(y)<<",\"active_yin_align\":"<<alignof(ActualYin)<<",\"yin_member_offset\":"<<yinOffset<<",\"crossings_member_offset\":"<<crossingsOffset
      <<",\"frames\":11025,\"rate\":44100,\"floats_per_frame\":10,\"output_and_eight_stems_bytes\":441000,\"layout\":[\"periodicL\",\"periodicR\",\"innovationL\",\"innovationR\",\"wetL\",\"wetR\",\"dryL\",\"dryR\",\"left\",\"right\"]"
      <<",\"finite_output\":"<<finite<<",\"actual_adaptive_active\":"<<adaptiveActive<<",\"legacy_yin_samples\":"<<legacy.result().samplesSeen
      <<",\"yin_samples\":"<<r.samplesSeen<<",\"yin_estimate_sample\":"<<r.estimateSample<<",\"yin_queries\":"<<queries
      <<",\"required_history\":"<<required<<",\"window\":"<<evidence.fullRangeWindowSamples<<",\"minimum_lag\":"<<y.minimumLag()<<",\"maximum_lag\":"<<y.maximumLag()
      <<",\"actual_clock_exact\":"<<clockOK<<",\"actual_published_result_bits_exact\":"<<publishedOK;
#if VOXSHIFT_BLOCKED34_EXPECT_SELECTOR == 6
    std::cerr<<",\"state_scope\":\"public_result_and_listed_private_members\",\"actual_phase_exact\":"<<phaseOK<<",\"member_storage_stable_across_reset\":"<<storage;
#else
    std::cerr<<",\"state_scope\":\"public_result_only\",\"actual_phase_exact\":null,\"member_storage_stable_across_reset\":null";
#endif
    std::cerr<<",\"member_state_reset_valid\":"<<stateOK<<",\"layout_in_owner_bounds\":"<<layout
      <<",\"latency_samples\":"<<engine->latencySamples()<<",\"pitch_updates\":"<<o.pitchUpdates<<",\"model_updates\":"<<o.modelUpdates<<",\"target_updates\":"<<o.targetTableUpdates
      <<",\"model_failures\":"<<o.modelFailures<<",\"filter_failures\":"<<o.filterFailures<<",\"future_reads\":"<<o.futureReadAttempts<<",\"stale_reads\":"<<o.staleReadAttempts
      <<",\"tick_allocations\":"<<allocation[1]<<",\"tick_frees\":"<<deallocation[1]<<",\"reset_allocations\":"<<allocation[2]<<",\"reset_frees\":"<<deallocation[2]
      <<",\"forced_allocation_control\":"<<(VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION!=0)<<",\"initial_state\":";emitState(std::cerr,initial);
    std::cerr<<",\"active_state\":";emitState(std::cerr,active);std::cerr<<",\"reset_state\":";emitState(std::cerr,final);std::cerr<<"}\n";
    return passed?0:23;
}
