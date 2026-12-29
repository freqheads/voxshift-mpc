// Source-prepared analytic vectors. NOT compiled or executed by source author.
#include "src/PhysicalPhaseBirth55.h"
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
    unsigned lattice=0,fullMaximum=0;
    void partial(unsigned h,double phase,bool antiphase=false){
        for(unsigned ch=0;ch<2;++ch){
            const auto value=line(phase)*(ch&&antiphase?-1.:1.);
            source[ch][h]=value;lines[ch][h]=value;
        }
        fullMaximum=std::max(fullMaximum,h);
        lattice=Policy::sourceLattice({source[0].data(),source[1].data()},peak,64);
    }
    Policy::View view()const{return {&lines,peak,hz,coordinate,lattice,true,fullMaximum};}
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
    // New ordinary-drift route: no widening of the frozen2-cent rational gate.
    Fixture driftOld,driftNew;driftOld.partial(1,.31);driftNew.partial(1,-.17);
    driftNew.hz=222.;
    reference=Policy::reference({},driftOld.view(),1.,driftNew.hz,.5,44100.,true);
    assert(reference.status==Policy::Status::unrelatedBasis);
    reference=Policy::reference({},driftOld.view(),1.,driftNew.hz,.5,44100.,true,true);
    auto drift=Policy::align(reference,driftNew.view());
    assert(drift.qualified()&&drift.ordinaryDrift);
    assert(drift.correspondenceMaximumOrder==1&&drift.separationMarginHz>0.);
    assert(error(driftOld.lines[0][1]*std::polar(1.,tau*driftOld.coordinate),
                 driftNew.lines[0][1]*std::polar(1.,tau*(driftNew.coordinate+drift.deltaCoordinate)))<tolerance);
    // The accepted new frequency is retained. This handoff does NOT prove the
    // two bases describe the same musical note, nor a true fundamental.
    assert(Policy::playbackHz(driftNew.hz,.5,44100.)==111.);
    // Above-cache significant content must constrain correspondence, even
    // though it does not supply a64-bin phase anchor.
    auto highOld=driftOld.view(),highNew=driftNew.view();
    highOld.fullTargetMaximumSignificantOrder=highNew.fullTargetMaximumSignificantOrder=100;
    reference=Policy::reference({},highOld,1.,driftNew.hz,.5,44100.,true,true);
    assert(reference.status==Policy::Status::ambiguousCorrespondence);
    // A rejected reference retains its diagnostic evidence while remaining
    // rejected. In particular no phase root/delta can be manufactured.
    {
        const auto rejected=Policy::align(reference,highNew);
        assert(rejected.status==reference.status);
        assert(rejected.ordinaryDrift==reference.ordinaryDrift);
        assert(rejected.correspondenceMaximumOrder==reference.correspondenceMaximumOrder);
        assert(rejected.separationMarginHz==reference.separationMarginHz);
        assert(rejected.ordinaryDrift&&rejected.correspondenceMaximumOrder==100);
        assert(rejected.separationMarginHz<0.);
        assert(!rejected.qualified()&&rejected.deltaCoordinate==0.);
        assert(rejected.newHarmonic==0&&rejected.referenceHarmonic==0);
    }
    // If only the new model has the high order, candidate recheck must reject.
    reference=Policy::reference({},driftOld.view(),1.,driftNew.hz,.5,44100.,true,true);
    assert(Policy::align(reference,highNew).status==Policy::Status::ambiguousCorrespondence);
    auto unknown=driftNew.view();unknown.fullTargetMaximumSignificantOrder=0;
    assert(Policy::align(reference,unknown).status==Policy::Status::ambiguousCorrespondence);
    // Half-audible old contributions ALL constrain the correspondence.
    Fixture third;third.hz=223.;third.partial(1,.05);third.fullMaximum=100;
    reference=Policy::reference(third.view(),driftOld.view(),.5,driftNew.hz,.5,44100.,true,true);
    assert(reference.status==Policy::Status::ambiguousCorrespondence);
    // A rejected reference retains its diagnostic evidence while remaining
    // rejected. In particular no phase root/delta can be manufactured.
    {
        const auto rejected=Policy::align(reference,highNew);
        assert(rejected.status==reference.status);
        assert(rejected.ordinaryDrift==reference.ordinaryDrift);
        assert(rejected.correspondenceMaximumOrder==reference.correspondenceMaximumOrder);
        assert(rejected.separationMarginHz==reference.separationMarginHz);
        assert(rejected.ordinaryDrift&&rejected.correspondenceMaximumOrder==100);
        assert(rejected.separationMarginHz<0.);
        assert(!rejected.qualified()&&rejected.deltaCoordinate==0.);
        assert(rejected.newHarmonic==0&&rejected.referenceHarmonic==0);
    }
    // Missing, incoherent and fully released references are never rescued by
    // the new branch. An exact ratio keeps the original strict route.
    reference=Policy::reference({},driftOld.view(),1.,driftNew.hz,.5,44100.,false,true);
    assert(reference.status==Policy::Status::noAudibleReference);
    driftNew.lines[1][1]*=std::polar(1.,tau*.25);
    reference=Policy::reference({},driftOld.view(),1.,driftNew.hz,.5,44100.,true,true);
    assert(!Policy::align(reference,driftNew.view()).qualified());
    // The same clamped law supplies Nyquist and carrier increments.
    assert(Policy::playbackHz(1000.,8.,8000.)==3600.);
    assert(1.*Policy::playbackHz(1000.,8.,8000.)<4000.);
    assert(2.*Policy::playbackHz(1000.,8.,8000.)>=4000.);
    assert(64.*Policy::playbackHz(220.,.5,44100.)<22050.);
    return 0;
}
