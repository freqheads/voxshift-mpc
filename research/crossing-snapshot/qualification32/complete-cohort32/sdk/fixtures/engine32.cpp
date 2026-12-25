// Prospective actual-member source32 witness; not compiled/executed in preparation.
// Reuse the frozen30 lifecycle allocation hooks, not a second implementation.
#define main voxshift32_unused_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include "VoxShiftRenderer.h"
#include <iostream>
#include <type_traits>
#include <utility>
#ifndef VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
#define VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT 0
#endif
#ifndef VOXSHIFT_SNAPSHOT32_EXPECT_FLAG
#error Explicit_snapshot32_role_expectation_required
#endif
using Tracker32=vox::runtime_policy::PitchTracker;
namespace vox {
struct RealtimeEngineTestAccess {
    using ActualTracker=decltype(std::declval<RealtimeEngine&>().pitchTracker_);
    using ActualAdaptive=decltype(std::declval<RealtimeEngine&>().adaptivePitchTracker_);
};
}
using ActualMemberTracker=vox::RealtimeEngineTestAccess::ActualTracker;
static_assert(std::is_same<ActualMemberTracker,Tracker32>::value,"Actual selected tracker member");
static_assert(std::is_same<vox::RealtimeEngineTestAccess::ActualAdaptive,vox::AdaptiveVoiceTracker>::value,
              "Actual canonical adaptive owner member");
static_assert(VOXSHIFT_RESEARCH_PITCH_BACKEND==5,"Both snapshot partners use selector5");
static_assert(VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT==VOXSHIFT_SNAPSHOT32_EXPECT_FLAG,
              "Actual role snapshot macro must equal explicit expected role");
static_assert(ActualMemberTracker::maximumPendingSamples==7);
static_assert(sizeof(vox::RealtimeEngine)==3012384&&alignof(vox::RealtimeEngine)==8,
              "Unchanged bound30 complete-engine layout");
int main(){
 auto engine=std::make_unique<vox::RealtimeEngine>();auto settings=voxshift_detail::rollingSettings();
 engine->prepare(44100.f,settings);vox::Controls c;c.pitch=12;c.formant=-12;reset(*engine,c);
 bool finite=true;constexpr double tau=6.283185307179586476925286766559;
 for(std::size_t n=0;n<11025;++n){
  const double phase=tau*220.*double(n)/44100.;
  const float il=float(.18*std::sin(phase+.31)+.06*std::sin(3.*phase+.17));
  const float ir=float(.126*std::sin(phase+.31)+.042*std::sin(3.*phase+.17));
  float left=0,right=0;{RtScope scope(RtKind::tick);forcedAllocation();engine->tick(il,ir,left,right,c);}
  const auto s=engine->stems();
  const std::array<float,10> output{{s.periodicL,s.periodicR,s.innovationL,s.innovationR,
      s.wetL,s.wetR,s.dryL,s.dryR,left,right}};
  for(float value:output)finite=finite&&std::isfinite(value);
  if(std::fwrite(output.data(),sizeof(float),output.size(),stdout)!=output.size())return 3;
 }
 const auto o=engine->observation();const auto adaptive=engine->lastLocalPitchEvidence();
 const auto latency=engine->latencySamples();reset(*engine,c);
 const bool gains=std::isfinite(o.modelGainL)&&std::isfinite(o.modelGainR);
 const bool noAllocation=allocation[1]==0&&deallocation[1]==0&&allocation[2]==0&&deallocation[2]==0;
 const bool adaptiveActive=settings.adaptivePitchAnalysis&&adaptive.samplesSeen==11025&&
     adaptive.crossings.samplesSeen==11025&&adaptive.fullRange.samplesSeen==11025&&
     adaptive.fullRange.estimateSample>0&&adaptive.confirmed.available;
 const bool passed=finite&&gains&&latency==0&&o.pitchUpdates>0&&o.modelUpdates>0&&
     o.targetTableUpdates>0&&noAllocation&&adaptiveActive&&o.modelFailures==0&&
     o.filterFailures==0&&o.futureReadAttempts==0&&o.staleReadAttempts==0;
 std::cerr<<"{\"schema\":\"voxshift32-actual-engine-witness-v1\",\"passed\":"<<(passed?"true":"false")
 <<",\"snapshot_flag\":"<<VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT
 <<",\"expected_snapshot_flag\":"<<VOXSHIFT_SNAPSHOT32_EXPECT_FLAG
 <<",\"selector\":"<<VOXSHIFT_RESEARCH_PITCH_BACKEND<<",\"requested\":"<<int(Tracker32::requestedBackend)
 <<",\"compiled\":"<<int(Tracker32::compiledBackend())<<",\"storage\":"<<int(Tracker32::lagStoragePolicy)
 <<",\"update\":"<<int(Tracker32::lagUpdatePolicy)<<",\"startup\":"<<int(Tracker32::startupLagUpdatePolicy)
 <<",\"actual_member_tracker_size\":"<<sizeof(ActualMemberTracker)<<",\"actual_member_tracker_align\":"<<alignof(ActualMemberTracker)
 <<",\"maximum_pending\":"<<ActualMemberTracker::maximumPendingSamples
 <<",\"replay_requested\":"<<int(Tracker32::requestedReplayOrder)<<",\"replay_compiled\":"<<int(Tracker32::compiledReplayOrder())
 <<",\"RealtimeEngine_size\":"<<sizeof(vox::RealtimeEngine)<<",\"RealtimeEngine_align\":"<<alignof(vox::RealtimeEngine)
 <<",\"frames\":11025,\"rate\":44100,\"floats_per_frame\":10,\"output_and_eight_stems_bytes\":441000"
 <<",\"latency_samples\":"<<latency<<",\"finite_output\":"<<(finite?"true":"false")
 <<",\"adaptive_active\":"<<(adaptiveActive?"true":"false")
 <<",\"adaptive_samples\":"<<adaptive.samplesSeen<<",\"crossing_samples\":"<<adaptive.crossings.samplesSeen
 <<",\"yin_samples\":"<<adaptive.fullRange.samplesSeen<<",\"yin_estimate_sample\":"<<adaptive.fullRange.estimateSample
 <<",\"pitch_updates\":"<<o.pitchUpdates<<",\"model_updates\":"<<o.modelUpdates<<",\"target_updates\":"<<o.targetTableUpdates
 <<",\"model_gain_l\":"<<o.modelGainL<<",\"model_gain_r\":"<<o.modelGainR
 <<",\"model_failures\":"<<o.modelFailures<<",\"filter_failures\":"<<o.filterFailures
 <<",\"future_reads\":"<<o.futureReadAttempts<<",\"stale_reads\":"<<o.staleReadAttempts
 <<",\"tick_allocations\":"<<allocation[1]<<",\"tick_frees\":"<<deallocation[1]
 <<",\"reset_allocations\":"<<allocation[2]<<",\"reset_frees\":"<<deallocation[2]
 <<",\"forced_allocation_control\":"<<(VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION?"true":"false")<<"}\n";
 return passed?0:23;
}
