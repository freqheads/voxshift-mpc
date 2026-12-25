// Reuse the unchanged lifecycle fixture's processing/reset allocation hooks.
#define main voxshift30_unused_lifecycle_main
#include "realtime_lifecycle_probe.cpp"
#undef main
#include "VoxShiftRenderer.h"
#include <iostream>
using Tracker30=vox::runtime_policy::PitchTracker;
#include <type_traits>
#include <utility>
namespace vox { struct RealtimeEngineTestAccess { using ActualTracker=decltype(std::declval<RealtimeEngine&>().pitchTracker_); }; }
using ActualMemberTracker=vox::RealtimeEngineTestAccess::ActualTracker;
static_assert(std::is_same<ActualMemberTracker,vox::runtime_policy::PitchTracker>::value,"actual engine member uses selected tracker");
static_assert(ActualMemberTracker::maximumPendingSamples==7);
int main(){
 auto engine=std::make_unique<vox::RealtimeEngine>();auto settings=voxshift_detail::rollingSettings();
 engine->prepare(44100.f,settings);vox::Controls c;c.pitch=12;c.formant=-12;reset(*engine,c);
 bool finite=true;constexpr double tau=6.283185307179586476925286766559;
 // Exact same rich220 source recipe and11025-frame support as the original render witness.
 for(std::size_t n=0;n<11025;++n){
  const double phase=tau*220.*double(n)/44100.;
  const float il=float(.18*std::sin(phase+.31)+.06*std::sin(3.*phase+.17));
  const float ir=float(.126*std::sin(phase+.31)+.042*std::sin(3.*phase+.17));
  float left=0,right=0;{RtScope scope(RtKind::tick);forcedAllocation();engine->tick(il,ir,left,right,c);}
  finite=finite&&std::isfinite(left)&&std::isfinite(right);
  if(std::fwrite(&left,sizeof left,1,stdout)!=1||std::fwrite(&right,sizeof right,1,stdout)!=1)return 3;
 }
 const auto o=engine->observation();const auto latency=engine->latencySamples();reset(*engine,c);
 const bool gains=std::isfinite(o.modelGainL)&&std::isfinite(o.modelGainR);
 const bool noAllocation=allocation[1]==0&&deallocation[1]==0&&allocation[2]==0&&deallocation[2]==0;
 const bool passed=finite&&gains&&latency==0&&o.pitchUpdates>0&&o.modelUpdates>0&&o.targetTableUpdates>0&&noAllocation;
 // Traits and actual model observations are queried only after processing stops.
 std::cerr<<"{\"schema\":\"voxshift30-actual-engine-witness-v1\",\"passed\":"<<(passed?"true":"false")
 <<",\"selector\":"<<VOXSHIFT_RESEARCH_PITCH_BACKEND<<",\"requested\":"<<int(Tracker30::requestedBackend)
 <<",\"compiled\":"<<int(Tracker30::compiledBackend())<<",\"storage\":"<<int(Tracker30::lagStoragePolicy)
 <<",\"update\":"<<int(Tracker30::lagUpdatePolicy)<<",\"startup\":"<<int(Tracker30::startupLagUpdatePolicy)
 <<",\"actual_member_tracker_size\":"<<sizeof(ActualMemberTracker)<<",\"actual_member_tracker_align\":"<<alignof(ActualMemberTracker)<<",\"maximum_pending\":"<<ActualMemberTracker::maximumPendingSamples
 <<",\"replay_requested\":"<<int(Tracker30::requestedReplayOrder)<<",\"replay_compiled\":"<<int(Tracker30::compiledReplayOrder())
 <<",\"RealtimeEngine_size\":"<<sizeof(vox::RealtimeEngine)<<",\"RealtimeEngine_align\":"<<alignof(vox::RealtimeEngine)
 <<",\"frames\":11025,\"rate\":44100,\"latency_samples\":"<<latency
 <<",\"finite_output\":"<<(finite?"true":"false")<<",\"pitch_updates\":"<<o.pitchUpdates
 <<",\"model_updates\":"<<o.modelUpdates<<",\"target_updates\":"<<o.targetTableUpdates
 <<",\"model_gain_l\":"<<o.modelGainL<<",\"model_gain_r\":"<<o.modelGainR
 <<",\"model_failures\":"<<o.modelFailures<<",\"filter_failures\":"<<o.filterFailures
 <<",\"future_reads\":"<<o.futureReadAttempts<<",\"stale_reads\":"<<o.staleReadAttempts
 <<",\"tick_allocations\":"<<allocation[1]<<",\"tick_frees\":"<<deallocation[1]
 <<",\"reset_allocations\":"<<allocation[2]<<",\"reset_frees\":"<<deallocation[2]
 <<",\"forced_allocation_control\":"<<(VOXSHIFT_LIFECYCLE_FORCE_ALLOCATION?"true":"false")<<"}\n";
 return passed?0:23;
}
