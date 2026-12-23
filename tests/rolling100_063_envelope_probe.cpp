#include "CycleEnvelopePolicy.h"
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>

namespace { bool watch=false;std::size_t allocs=0,frees=0; }
void* operator new(std::size_t n){if(watch)++allocs;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(watch&&p)++frees;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
int main(){
 using P=vox::BasicCycleEnvelopePolicy<64>;using C=P::Complex;
 watch=true;void* positive=::operator new(13);::operator delete(positive);watch=false;
 const bool hook=allocs==1&&frees==1;allocs=frees=0;
 bool exact=true,invalid=true,targets=true,silent=true;
 std::cout<<std::setprecision(17)<<"{\"cases\":[";
 for(int fixture=0;fixture<3;++fixture){
  std::array<C,128> bins{};
  if(fixture==0)for(int h=1;h<=32;++h)bins[std::size_t(h)]=std::polar(std::exp(-.1*h)*(1.+.3*std::cos(.2*h)),.07*h);
  if(fixture==1)for(int h:{1,4,9,21})bins[std::size_t(h)]=std::polar(h==1?1.:h==4?.5:h==9?.8:.01,.13*h);
  if(fixture==2)bins[7]=std::polar(.8,.3);
  P natural,linear;
  watch=true;
  exact&=natural.prepare(vox::CycleEnvelopeProfile::sourceLineNaturalCubic)&&linear.prepare();
  exact&=natural.analyse(bins.data(),bins.size(),32,110.)&&linear.analyse(bins.data(),bins.size(),32,110.);
  for(int h=1;h<=32;++h)if(std::abs(bins[std::size_t(h)])>=natural.magnitudeFloor())
   exact&=natural.logEnvelope(h)==std::log(std::abs(bins[std::size_t(h)]));
  const double old=natural.logEnvelope(7.25);
  invalid&=!natural.analyse(nullptr,bins.size(),32,110.)&&natural.logEnvelope(7.25)==old;
  const auto saved=bins[3];bins[3]={NAN,0.};
  invalid&=!natural.analyse(bins.data(),bins.size(),32,110.)&&natural.logEnvelope(7.25)==old;bins[3]=saved;
  for(double p:{.125,.5,1.,2.,8.})for(double f:{.25,.5,1.,2.,4.})for(int h=1;h<=32;++h){
   C output{77.,88.};targets&=natural.targetCoefficient(bins[std::size_t(h)],h,p,f,output)&&std::isfinite(output.real())&&std::isfinite(output.imag());
   if(std::abs(bins[std::size_t(h)])<natural.magnitudeFloor())targets&=output==C{};
  }
  watch=false;
  if(fixture)std::cout<<',';
  std::cout<<"{\"id\":"<<fixture<<",\"source_magnitudes\":[";
  for(int h=1;h<=32;++h){if(h>1)std::cout<<',';std::cout<<std::abs(bins[std::size_t(h)]);}
  std::cout<<"],\"floor\":"<<natural.magnitudeFloor()<<",\"queries\":[";
  for(int i=0;i<=544;++i){if(i)std::cout<<',';const double q=-1.+i/16.;std::cout<<'['<<q<<','<<natural.logEnvelope(q)<<']';}
  std::cout<<"]}";
  bins.fill(C{});watch=true;silent&=natural.analyse(bins.data(),bins.size(),32,110.)&&!natural.valid();C z{1.,2.};
  silent&=natural.targetCoefficient(C{},3,2.,.5,z)&&z==C{};natural.reset();silent&=!natural.valid();watch=false;
 }
 const bool passed=hook&&exact&&invalid&&targets&&silent&&allocs==0&&frees==0;
 std::cout<<"],\"passed\":"<<(passed?"true":"false")<<",\"exact_source_knots\":"<<(exact?"true":"false")
 <<",\"invalid_input_preserves\":"<<(invalid?"true":"false")<<",\"targets_finite_and_gate\":"<<(targets?"true":"false")
 <<",\"silence_reset\":"<<(silent?"true":"false")<<",\"allocation_positive_control\":"<<(hook?"true":"false")
 <<",\"cpp_allocations\":"<<allocs<<",\"cpp_deallocations\":"<<frees<<"}\n";
 return passed?0:1;
}
