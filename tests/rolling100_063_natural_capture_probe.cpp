// Actual engine integration contracts. Synthetic audio only; no host/device.
#define VOXSHIFT_REALTIME_TEST_ACCESS 1
#include "LowLatencyVoiceEngine.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <new>

namespace {bool watch=false;std::size_t allocations=0,deallocations=0;constexpr double tau=6.283185307179586476925286766559;}
void* operator new(std::size_t n){if(watch)++allocations;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(watch&&p)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void* operator new(std::size_t n,std::align_val_t a){if(watch)++allocations;void* p=nullptr;if(posix_memalign(&p,std::size_t(a),n?n:std::size_t(a)))throw std::bad_alloc();return p;}
void* operator new[](std::size_t n,std::align_val_t a){return ::operator new(n,a);}
void operator delete(void* p,std::align_val_t)noexcept{if(watch&&p)++deallocations;std::free(p);}
void operator delete[](void* p,std::align_val_t a)noexcept{::operator delete(p,a);}
namespace vox {struct RealtimeEngineTestAccess {
 static void holdPitch(RealtimeEngine& e,double hz){e.hz_=hz;e.pitchCoefficient_=0.;}
 static bool capture(RealtimeEngine& e,double hz,int harmonic=0,bool anti=false){
  e.clock_+=std::uint64_t(e.historyCapacity_+100);e.hz_=hz;e.inputPhase_=std::fmod(e.clock_*hz/e.rate_,1.);
  for(auto& c:e.channels_)c.raw.reset();
  for(std::size_t age=e.historyCapacity_;age>0;--age){
   const double n=double(e.clock_)-double(age)+1.;
   const double x=.2*std::sin(tau*hz*n/e.rate_+.31)+(harmonic?.02*std::sin(tau*hz*harmonic*n/e.rate_+.71):0.);
   e.channels_[0].raw.write(x);e.channels_[1].raw.write(anti?-x:.7*x);
  }
  return e.captureCycle(.5,.5);
 }
 static int size(RealtimeEngine& e,bool previous=false){return e.generations_[std::size_t(previous?e.previous_:e.current_)].tableSize;}
 static int maxHarmonic(RealtimeEngine& e){return e.generations_[std::size_t(e.current_)].maximumHarmonic;}
 static double amplitude(RealtimeEngine& e,int h){return std::abs(e.generations_[std::size_t(e.current_)].channel[0].spectrum[std::size_t(h)])*2./2048.;}
 static bool sourceStereo(RealtimeEngine& e,bool anti=false){
  const auto& g=e.generations_[std::size_t(e.current_)];
  for(int i=0;i<g.tableSize;++i)if(std::abs(g.channel[1].source[std::size_t(i)]-(anti?-1.:.7)*g.channel[0].source[std::size_t(i)])>1e-12)return false;
  return true;
 }
 static bool retuneFault(RealtimeEngine& e,int channel){
  auto& g=e.generations_[std::size_t(e.current_)];const auto old=g.channel[std::size_t(channel)].spectrum[0];
  g.channel[std::size_t(channel)].spectrum[0]={NAN,0.};
  auto before=std::make_unique<std::remove_reference_t<decltype(g)>>(g);
  const auto updates=e.observation_.targetTableUpdates;
  watch=true;const bool accepted=e.tuneTarget(g,.75,1.25);watch=false;
  const bool unchanged=std::memcmp(before.get(),&g,sizeof(g))==0&&e.observation_.targetTableUpdates==updates;
  g.channel[std::size_t(channel)].spectrum[0]=old;
  watch=true;const bool recovered=e.tuneTarget(g,.5,.5);watch=false;
  return !accepted&&unchanged&&recovered;
 }
 static bool tablesFinite(RealtimeEngine& e){
  for(const auto& g:e.generations_)if(g.valid)for(const auto& c:g.channel)for(int i=0;i<g.tableSize;++i)
   if(!std::isfinite(c.source[std::size_t(i)])||!std::isfinite(c.target[std::size_t(i)]))return false;
  return true;
 }
 static bool sampleGenerations(RealtimeEngine& e){
  for(const auto& g:e.generations_)if(g.valid)for(int c=0;c<2;++c)for(double phase:{0.,.1,.499,.75,.9999}){
   const double a=e.tableSample(g,c,phase,false),b=e.tableSample(g,c,phase,true);
   if(!std::isfinite(a)||!std::isfinite(b))return false;
  }
  return true;
 }
};}
int main(int argc,char** argv){
 using A=vox::RealtimeEngineTestAccess;using M=vox::CycleTransformMode;
 if(argc==3&&std::strcmp(argv[1],"render")==0){
  const bool adaptive=std::strcmp(argv[2],"adaptive")==0;
  auto e=std::make_unique<vox::RealtimeEngine>();vox::RealtimeSettings s;s.cycleTransformMode=adaptive?M::adaptiveSourceOversampled:M::fixed2048;
  s.minimumPitchWindowPeriods=1.;s.maxCaptureIntervalMs=5.;s.initializePitchFromFirstEstimate=true;
  vox::Controls c;c.pitch=c.formant=-12.f;e->prepare(192000.f,s);e->reset(c);
  for(int n=0;n<153600;++n){
   A::holdPitch(*e,65.);const float x=float(.2*std::sin(tau*65.*n/192000.+.31)+.02*std::sin(tau*78000.*n/192000.+.71));
   float l,r;e->tick(x,.7f*x,l,r,c);const auto stem=e->stems();
   const float row[]={x,l,stem.periodicL,stem.innovationL};if(std::fwrite(row,sizeof(float),4,stdout)!=4)return 3;
  }return 0;
 }
 watch=true;void* hook=::operator new(17);::operator delete(hook);watch=false;
 const bool allocationHook=allocations==1&&deallocations==1;allocations=deallocations=0;
 bool passed=true,sizes=true,generations=true,stereo=true,finite=true,fault=true,reset=true,invalid=false;
 int cases=0;double fixedHigh=0,adaptiveHigh=0,fixedFold=0,adaptiveFold=0;
 for(double rate:{8000.,44100.,48000.,96000.,192000.})for(auto envelope:{vox::CycleEnvelopeProfile::r4SignificantLines,vox::CycleEnvelopeProfile::vocal180Hz2F0,vox::CycleEnvelopeProfile::vocal300Hz3F0,vox::CycleEnvelopeProfile::sourceLineNaturalCubic}){
  auto e=std::make_unique<vox::RealtimeEngine>();vox::RealtimeSettings s;s.cycleTransformMode=M::adaptiveSourceOversampled;s.envelopeProfile=envelope;
  e->prepare(float(rate),s);vox::Controls c;c.pitch=c.formant=-12.f;e->reset(c);
  for(double hz:{1000.,65.,800.,100.}){
   const int previous=A::size(*e);std::size_t expected=0;vox::CycleTransformPolicy::chooseSize(rate,hz,s.cycleTransformMode,expected);
   watch=true;const bool captured=A::capture(*e,hz,0,true);const bool readings=A::sampleGenerations(*e);watch=false;
   sizes&=captured&&A::size(*e)==int(expected);if(cases%4)generations&=A::size(*e,true)==previous;
   stereo&=A::sourceStereo(*e,true);finite&=A::tablesFinite(*e)&&readings;
   for(int ch=0;ch<2;++ch)fault&=A::retuneFault(*e,ch);
   ++cases;
  }
  watch=true;e->reset(c);watch=false;reset&=!e->observation().modelValid&&e->latencySamples()==0;
 }
 for(auto mode:{M::fixed2048,M::adaptiveSourceOversampled}){
  auto e=std::make_unique<vox::RealtimeEngine>();vox::RealtimeSettings s;s.cycleTransformMode=mode;e->prepare(192000.f,s);
  watch=true;const bool ok=A::capture(*e,65.,1200);watch=false;finite&=ok&&A::tablesFinite(*e);
  if(mode==M::fixed2048){fixedHigh=A::amplitude(*e,1200);fixedFold=A::amplitude(*e,848);}
  else{adaptiveHigh=A::amplitude(*e,1200);adaptiveFold=A::amplitude(*e,848);sizes&=A::size(*e)==8192&&A::maxHarmonic(*e)==1476;}
 }
 {auto e=std::make_unique<vox::RealtimeEngine>();vox::RealtimeSettings s;s.cycleTransformMode=static_cast<M>(77);try{e->prepare(48000.f,s);}catch(const std::invalid_argument&){invalid=true;}}
 const bool alias=adaptiveHigh>.018&&adaptiveHigh<.022&&adaptiveFold<.0002&&fixedFold>.018&&fixedHigh>.018;
 const bool allocationFree=allocations==0&&deallocations==0;
 passed=sizes&&generations&&stereo&&finite&&fault&&reset&&invalid&&alias&&allocationFree&&allocationHook;
 std::cout<<std::setprecision(17)<<"{\"passed\":"<<(passed?"true":"false")<<",\"cases\":"<<cases<<",\"per_generation_sizes\":"<<(sizes&&generations?"true":"false")
 <<",\"stereo\":"<<(stereo?"true":"false")<<",\"finite\":"<<(finite?"true":"false")<<",\"transactional_target_rejection\":"<<(fault?"true":"false")
 <<",\"allocation_hook_positive_control\":"<<(allocationHook?"true":"false")<<",\"reset\":"<<(reset?"true":"false")<<",\"invalid_mode\":"<<(invalid?"true":"false")<<",\"cpp_allocations\":"<<allocations<<",\"cpp_deallocations\":"<<deallocations
 <<",\"source_alias_witness\":{\"passed\":"<<(alias?"true":"false")<<",\"fixed_h1200_mirror\":"<<fixedHigh<<",\"fixed_h848_fold\":"<<fixedFold<<",\"adaptive_h1200\":"<<adaptiveHigh<<",\"adaptive_h848\":"<<adaptiveFold<<"},\"engine_bytes\":"<<sizeof(vox::RealtimeEngine)<<"}\n";
 return passed?0:1;
}
