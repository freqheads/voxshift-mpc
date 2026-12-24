#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "GuidedStereoRealtimeEngine.h"
#include <cstdio>
#include <memory>
#include <new>
#include <cstdlib>
static bool watch=false;static unsigned long long alloc=0,dealloc=0;
void* operator new(std::size_t n){if(watch)++alloc;if(auto p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p)noexcept{if(watch&&p)++dealloc;std::free(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void* operator new[](std::size_t n){return ::operator new(n);}void operator delete[](void* p)noexcept{::operator delete(p);}
namespace vox{struct RealtimeEngineTestAccess{static void countFailures(RealtimeEngine& e,unsigned n){e.observation_.modelFailures=n;e.observation_.filterFailures=2*n;e.observation_.futureReadAttempts=3*n;e.observation_.staleReadAttempts=4*n;e.observation_.sourcePhaseFailures=5*n;e.observation_.analysisReferenceInvalidFrames=6*n;}};}
int main(){
 auto e=std::make_unique<vox::GuidedStereoRealtimeEngine>();vox::RealtimeSettings s;s.maxCaptureIntervalMs=1;s.modelGainTimeSeconds=.00035;s.minimumPitchWindowPeriods=1;s.maximumFormantSemitones=24;s.initializePitchFromFirstEstimate=true;s.invalidateModelOnUnvoiced=true;s.adaptivePitchAnalysis=true;s.allowProvisionalPitch=true;s.preferStableYinOnCrossingConflict=true;s.analysisReference=vox::VoiceAnalysisReferencePolicy::stableEnergyChannel;s.envelopeProfile=vox::CycleEnvelopeProfile::sourceLineNaturalCubic;s.cycleTransformMode=vox::CycleTransformMode::adaptiveSourceOversampled;
 vox::Controls c;c.pitch=12;c.formant=12;c.gain=1.0000001192092896f;e->prepare(48000,s);s.maxCaptureIntervalMs=5;bool copied=e->settings().maxCaptureIntervalMs==1&&e->lane(0).settings().maxCaptureIntervalMs==1&&e->lane(1).settings().maxCaptureIntervalMs==1;
 watch=true;void* p=::operator new(1);::operator delete(p);watch=false;bool positive=alloc==1&&dealloc==1;alloc=dealloc=0;
 watch=true;e->reset(c);bool stems=true,clock=true;for(int n=0;n<12000;++n){float l,r;float a=float(.15*std::sin(6.2831853071795864769*800*n/48000.));e->tick(a,-a,l,r,c);const auto st=e->stems();const auto o=e->observation();stems&=st.outputL==l&&st.outputR==r;for(const auto* v:{&e->common(),&e->lane(0),&e->lane(1)})clock&=v->observation().samples==std::uint64_t(n+1)&&v->pitchGuidance().sampleIndex==std::uint64_t(n);clock&=o.samples==std::uint64_t(n+1);}
 watch=false;
 for(unsigned n=0;n<3;++n)vox::RealtimeEngineTestAccess::countFailures(const_cast<vox::RealtimeEngine&>(n==0?e->common():e->lane(n-1)),n+1);
 watch=true;const auto aggregate=e->observation();const bool complete=aggregate.modelFailures==6&&aggregate.filterFailures==12&&aggregate.futureReadAttempts==18&&aggregate.staleReadAttempts==24&&aggregate.sourcePhaseFailures==30&&aggregate.analysisReferenceInvalidFrames==36;
 const auto epoch=e->common().pitchGuidance().resetEpoch;e->reset(c);float l,r;e->tick(.1f,-.1f,l,r,c);const auto a=e->common().pitchGuidance(),b=e->lane(0).pitchGuidance(),d=e->lane(1).pitchGuidance();const bool reset=a.resetEpoch==epoch+1&&a.resetEpoch==b.resetEpoch&&b.resetEpoch==d.resetEpoch&&a.sampleIndex==0&&b.sampleIndex==0&&d.sampleIndex==0;watch=false;
 const bool passed=copied&&positive&&stems&&clock&&complete&&reset&&alloc==0&&dealloc==0;
 std::printf("{\"passed\":%s,\"settings_detached_all_three\":%s,\"allocation_hook_positive\":%s,\"stems_actual_channels\":%s,\"all_sample_clocks\":%s,\"aggregate_counts_includes_all_three_faults\":%s,\"synchronized_epoch_reset\":%s,\"cpp_allocations\":%llu,\"cpp_deallocations\":%llu,\"guided_bytes\":%zu}\n",passed?"true":"false",copied?"true":"false",positive?"true":"false",stems?"true":"false",clock?"true":"false",complete?"true":"false",reset?"true":"false",alloc,dealloc,sizeof(*e));return passed?0:1;
}
