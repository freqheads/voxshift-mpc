// Source-prepared analytic vectors. NOT compiled or executed by source author.
#include "src/PhysicalPhaseBirth54.h"
#include <array>
#include <cassert>
#include <cmath>
#include <complex>

namespace {
using Policy=vox::PhysicalPhaseBirth54;
using Complex=Policy::Complex;
constexpr double tau=Policy::Solver::tau;
constexpr double tolerance=2.e-12;
Complex line(double cycles,double magnitude=10.){return std::polar(magnitude,tau*cycles);}
double error(Complex a,Complex b){return std::abs(std::arg(a*std::conj(b))/tau);}
struct Fixture {
    Policy::Lines lines{};
    std::array<std::array<Complex,65>,2> source{};
    std::array<double,2> peak{10.,10.};
    double hz=220.,coordinate=.13;
    unsigned lattice=0;
    void partial(unsigned h,double phase,bool antiphase=false){
        for(unsigned ch=0;ch<2;++ch){
            const auto value=line(phase)*(ch&&antiphase?-1.:1.);
            source[ch][h]=value;lines[ch][h]=value;
        }
        lattice=Policy::sourceLattice({source[0].data(),source[1].data()},peak,64);
    }
    Policy::View view()const{return {&lines,peak,hz,coordinate,lattice,true};}
};
void coherent(unsigned oldH,unsigned newH,bool antiphase){
    Fixture old,newer;old.hz=220./oldH;newer.hz=220./newH;
    old.partial(oldH,.31,antiphase);newer.partial(newH,-.17,antiphase);
    newer.coordinate=.22;
    const auto reference=Policy::reference({},old.view(),1.,newer.hz,.5,44100.,true);
    const auto result=Policy::align(reference,newer.view());
    assert(result.qualified());assert(result.newHarmonic==newH);
    assert(std::abs(result.physicalHz-220.)<tolerance);
    assert(std::abs(double(oldH)*.5*old.hz-110.)<tolerance);
    assert(std::abs(double(newH)*.5*newer.hz-110.)<tolerance);
    assert(std::abs(result.deltaCoordinate)<=.5/newH+tolerance);
    for(unsigned ch=0;ch<2;++ch){
        const auto a=old.lines[ch][oldH]*std::polar(1.,tau*oldH*old.coordinate);
        const auto b=newer.lines[ch][newH]*std::polar(1.,tau*newH*(newer.coordinate+result.deltaCoordinate));
        assert(error(a,b)<tolerance);
    }
}
} // namespace

int main(){
    // Same physical 220 Hz component, intended physical 110 Hz output, with
    // representation changes 1T->2T and 2T->1T and coherent antiphase stereo.
    coherent(1,1,false);coherent(1,2,false);coherent(2,1,false);
    coherent(1,2,true);coherent(2,1,true);
    Fixture old,newer;old.partial(1,.31);newer.partial(2,-.17);newer.hz=110.;
    // Fully released/stale valid models must not supply an audible phase anchor.
    auto reference=Policy::reference({},old.view(),1.,110.,.5,44100.,false);
    assert(reference.status==Policy::Status::noAudibleReference);
    // A real unrelated note cannot be relabelled as a representation change.
    reference=Policy::reference({},old.view(),1.,247.,.5,44100.,true);
    assert(reference.status==Policy::Status::unrelatedBasis);
    // A genuine new 110 Hz fundamental plus its 220 Hz harmonic is not a pure
    // two-cycle representation of the old 220 Hz source. Keep it unqualified.
    newer.partial(1,.07);
    reference=Policy::reference({},old.view(),1.,110.,.5,44100.,true);
    assert(!Policy::align(reference,newer.view()).qualified());
    // Missing target partial and conflicting stereo phase deltas remain failures.
    Fixture missing;missing.hz=110.;missing.partial(2,.1);
    missing.lines[0][2]=missing.lines[1][2]=Complex{};
    assert(!Policy::align(reference,missing.view()).qualified());
    Fixture conflict;conflict.partial(1,-.17);
    conflict.lines[1][1]*=std::polar(1.,tau*.25);
    reference=Policy::reference({},old.view(),1.,220.,.5,44100.,true);
    const auto incoherent=Policy::align(reference,conflict.view());
    assert(!incoherent.qualified());
    // Output-clock cap is not silently treated as an uncapped frequency match.
    reference=Policy::reference({},old.view(),1.,1000.,8.,8000.,true);
    assert(reference.status==Policy::Status::outputClockCapped);
    return 0;
}
