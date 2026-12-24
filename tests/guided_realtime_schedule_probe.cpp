#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "GuidedStereoRealtimeEngine.h"
#include <cstdio>
#include <memory>
#include <cstring>
#include <new>
#include <cstdlib>
static bool watch=false;static unsigned long long allocations=0,deallocations=0;
void* operator new(std::size_t n){if(watch)++allocations;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{if(watch&&p)++deallocations;std::free(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new[](std::size_t n){return ::operator new(n);}void operator delete[](void* p)noexcept{::operator delete(p);}
namespace vox{struct RealtimeEngineTestAccess{
 static void busy(RealtimeEngine& e){e.blendPosition_=0;e.blendLength_=32;}
 static void fail(RealtimeEngine& e,bool yes){e.settings_.envelopeProfile=yes?static_cast<CycleEnvelopeProfile>(999):CycleEnvelopeProfile::sourceLineNaturalCubic;}
 static auto snapshot(RealtimeEngine& e){return std::make_unique<RealtimeEngine::Generation>(e.generations_[std::size_t(e.current_)]);}
 template<class G> static bool unchanged(RealtimeEngine& e,const G& g){return !std::memcmp(&e.generations_[std::size_t(e.current_)],&g,sizeof(g));}
};}
static vox::RealtimeSettings settings(){vox::RealtimeSettings s;s.maxCaptureIntervalMs=1;s.modelGainTimeSeconds=.00035;s.minimumPitchWindowPeriods=1;s.maximumFormantSemitones=24;s.initializePitchFromFirstEstimate=true;s.invalidateModelOnUnvoiced=true;s.adaptivePitchAnalysis=true;s.allowProvisionalPitch=true;s.preferStableYinOnCrossingConflict=true;s.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;s.envelopeProfile=vox::CycleEnvelopeProfile::sourceLineNaturalCubic;s.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;return s;}
int main(){
 using A=vox::RealtimeEngineTestAccess;vox::Controls c;c.pitch=c.formant=12;c.mix=c.gain=1;c.link=false;
 bool scheduleExact=true,noTables=true,epochExact=true,busySafe=true,faultSafe=true,missingSafe=true,recovery=true,reset=true;
 unsigned long long events=0,busyGap=0,faultGap=0,missingGap=0;
 watch=true;void* positive=::operator new(8);::operator delete(positive);watch=false;const bool allocationHook=allocations==1&&deallocations==1;allocations=deallocations=0;
 for(float rate:{8000.f,44100.f,48000.f,96000.f,192000.f}){
  auto common=std::make_unique<vox::RealtimeEngine>();auto real=std::make_unique<vox::RealtimeEngine>();auto lane=std::make_unique<vox::RealtimeEngine>();
  common->prepare(rate,settings());real->prepare(rate,settings());lane->prepare(rate,settings());common->reset(c);real->reset(c);lane->reset(c);
  unsigned long long lastUpdates=0;vox::RealtimePitchGuidance saved{};
  for(unsigned n=0;n<unsigned(rate*.12);++n){const float x=float(.15*std::sin(6.2831853071795864769*330*n/rate+.17));float l,r;
   watch=true;common->analyze(x,x,c);auto g=common->pitchGuidance();real->tick(x,x,l,r,c);lane->tick(x,x,l,r,c,&g);watch=false;
   const auto obs=real->observation();const bool captured=obs.modelUpdates!=lastUpdates;lastUpdates=obs.modelUpdates;
   scheduleExact&=g.capture.due==captured;events+=g.capture.due;
   noTables&=common->observation().modelUpdates==0&&common->observation().targetTableUpdates==0;
   if(n==0)saved=g;
  }
  watch=true;common->reset(c);real->reset(c);lane->reset(c);watch=false;
  float l,r,a,b;const float x=.031f;watch=true;real->tick(x,x,a,b,c);lane->tick(x,x,l,r,c,&saved);watch=false;
  epochExact&=a==l&&b==r&&lane->guidanceRejected()==1;reset&=lane->captureSchedule().attempts==0;
 }
 auto common=std::make_unique<vox::RealtimeEngine>();auto busy=std::make_unique<vox::RealtimeEngine>();auto fault=std::make_unique<vox::RealtimeEngine>();auto missing=std::make_unique<vox::RealtimeEngine>();
 for(auto* e:{common.get(),busy.get(),fault.get(),missing.get()}){e->prepare(48000,settings());e->reset(c);}
 bool injected=false,busyRecovered=false,faultRecovered=false,missingRecovered=false;unsigned long long failedAt=0,missedCapture=0;
 for(unsigned n=0;n<8000;++n){const float x=float(.15*std::sin(6.2831853071795864769*330*n/48000.+.17));float l,r;
  watch=true;common->analyze(x,x,c);watch=false;auto g=common->pitchGuidance();const bool inject=!injected&&n>2400&&g.capture.due;
  auto beforeBusy=busy->captureSchedule(),beforeFault=fault->captureSchedule(),beforeMissing=missing->captureSchedule();
  std::unique_ptr<decltype(A::snapshot(*fault))::element_type> snapshot;
  if(inject){injected=true;failedAt=n;missedCapture=beforeMissing.lastCaptureSample;A::busy(*busy);A::fail(*fault,true);snapshot=A::snapshot(*fault);}
  auto dropped=g;if(inject)dropped.capture.due=false;
  watch=true;busy->tick(x,x,l,r,c,&g);fault->tick(x,x,l,r,c,&g);missing->tick(x,x,l,r,c,&dropped);watch=false;
  if(inject){
   busySafe&=busy->captureSchedule().lastCaptureSample==beforeBusy.lastCaptureSample&&busy->captureSchedule().missedBusy==beforeBusy.missedBusy+1;
   faultSafe&=fault->captureSchedule().lastCaptureSample==beforeFault.lastCaptureSample&&fault->captureSchedule().failures==beforeFault.failures+1&&A::unchanged(*fault,*snapshot);
   missingSafe&=missing->captureSchedule().lastCaptureSample==beforeMissing.lastCaptureSample;A::fail(*fault,false);
  }else if(injected){
   if(!busyRecovered&&busy->captureSchedule().lastCaptureSample>beforeBusy.lastCaptureSample){busyRecovered=true;busyGap=n-failedAt;}
   if(!faultRecovered&&fault->captureSchedule().lastCaptureSample>beforeFault.lastCaptureSample){faultRecovered=true;faultGap=n-failedAt;}
   if(!missingRecovered&&missing->captureSchedule().lastCaptureSample>missedCapture){missingRecovered=true;missingGap=n-failedAt;}
   if(!g.capture.due)missingSafe&=missing->captureSchedule().lastCaptureSample==beforeMissing.lastCaptureSample;
  }
 }
 recovery=injected&&busyRecovered&&faultRecovered&&missingRecovered&&busyGap<=48&&faultGap<=48&&missingGap<=48;
 const bool allocationFree=allocations==0&&deallocations==0;
 const bool passed=scheduleExact&&noTables&&epochExact&&busySafe&&faultSafe&&missingSafe&&recovery&&reset&&allocationFree&&allocationHook;
 std::printf("{\"passed\":%s,\"canonical_due_equals_actual_null_capture_five_rates\":%s,\"common_no_tables\":%s,\"prior_epoch_rejection_exact\":%s,\"busy_preserves_capture\":%s,\"failed_generation_preserves_active_bytes_and_clocks\":%s,\"missed_event_no_replay\":%s,\"recovery_next_event\":%s,\"recovery_gaps_samples\":[%llu,%llu,%llu],\"canonical_events\":%llu,\"allocation_hook_positive\":%s,\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu}\n",passed?"true":"false",scheduleExact?"true":"false",noTables?"true":"false",epochExact?"true":"false",busySafe?"true":"false",faultSafe?"true":"false",missingSafe?"true":"false",recovery?"true":"false",busyGap,faultGap,missingGap,events,allocationHook?"true":"false",allocations,deallocations);
 return passed?0:1;
}
