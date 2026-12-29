// VoxShift physical-harmonic birth policy experiment. SPDX-License-Identifier: MIT
#pragma once
#include <dsp_lab/runtime_harmonic_phase_alignment.hpp>
#include <array>
#include <cmath>
#include <complex>
#include <cstddef>
#include <numeric>

namespace vox {
// Voice-specific correspondence policy. Shared DSP Lab solves only the pure
// stereo phase/root problem; this policy owns supported representation ratios,
// significant source lattice, retained target band and unavailable branches.
struct PhysicalPhaseBirth54 {
    using Complex=std::complex<double>;
    using Solver=dsp_lab::runtime::HarmonicPhaseAlignment<2>;
    static constexpr unsigned maximumHarmonic=64,maximumBasisFactor=4;
    static constexpr double maximumFrequencyErrorCents=2.;
    static constexpr double significantSourceFraction=.001;
    static constexpr double minimumMagnitude=1.e-12;
    using Lines=std::array<std::array<Complex,maximumHarmonic+1>,2>;
    enum class Status {
        qualified,noAudibleReference,invalidReference,outputClockCapped,
        unrelatedBasis,noCommonLattice,noCommonPartial,incoherentStereo
    };
    struct View {
        const Lines* lines=nullptr;
        std::array<double,2> peak{};
        double sourceHz=0.,coordinate=0.;
        unsigned lattice=0;
        bool valid=false;
    };
    struct Reference {
        Lines audible{};
        std::array<double,2> peak{};
        std::array<bool,maximumHarmonic+1> available{};
        unsigned newFactor=0,referenceFactor=0;
        double physicalBaseHz=0.,frequencyErrorCents=0.;
        Status status=Status::noAudibleReference;
    };
    struct Alignment {
        Status status=Status::noCommonPartial;
        unsigned newHarmonic=0,referenceHarmonic=0,contributingChannels=0;
        double physicalHz=0.,deltaCoordinate=0.,coherence=0.,strength=0.;
        bool qualified()const noexcept{return status==Status::qualified;}
    };
    // A scalar input spectrum's supported lattice is the gcd of every bin above
    // a declared fraction of its own channel peak. It is NOT a true-F0 label.
    // For h>1 this forbids silently rotating significant nonmultiples of h.
    static unsigned sourceLattice(const std::array<const Complex*,2>& spectra,
                                  const std::array<double,2>& peaks,int maximum)noexcept{
        unsigned lattice=0;
        if(maximum<1||!spectra[0]||!spectra[1])return 0;
        for(std::size_t ch=0;ch<2;++ch){
            if(!std::isfinite(peaks[ch])||peaks[ch]<0.)return 0;
            if(peaks[ch]<=minimumMagnitude)continue;
            const double floor=std::fmax(minimumMagnitude,peaks[ch]*significantSourceFraction);
            for(int h=1;h<=maximum;++h){
                const double magnitude=std::abs(spectra[ch][std::size_t(h)]);
                if(!std::isfinite(magnitude))return 0;
                if(magnitude>floor)lattice=std::gcd(lattice,unsigned(h));
            }
        }
        return lattice;
    }
    static Reference reference(const View& previous,const View& current,double currentWeight,
                               double newHz,double P,double rate,bool audible)noexcept{
        Reference result;
        if(!audible)return result;
        if(!std::isfinite(currentWeight)||currentWeight<0.||currentWeight>1.
            ||!std::isfinite(newHz)||newHz<65.||newHz>1000.||!std::isfinite(P)||P<=0.
            ||!std::isfinite(rate)||rate<=0.){result.status=Status::invalidReference;return result;}
        const View* views[]{&previous,&current};const double weights[]{1.-currentWeight,currentWeight};
        const View& anchor=currentWeight>0.?current:previous;
        for(unsigned g=0;g<2;++g)if(weights[g]>0.&&!valid(*views[g])){
            result.status=Status::invalidReference;return result;
        }
        if(P*newHz/rate>.45){result.status=Status::outputClockCapped;return result;}
        unsigned oldFactor=0,newFactor=0;
        if(!basis(anchor.sourceHz,newHz,oldFactor,newFactor,result.frequencyErrorCents)){
            result.status=Status::unrelatedBasis;return result;
        }
        result.referenceFactor=oldFactor;result.newFactor=newFactor;
        result.physicalBaseHz=anchor.sourceHz*oldFactor;
        unsigned factors[2]{};
        for(unsigned g=0;g<2;++g)if(weights[g]>0.){
            const auto& view=*views[g];
            if(P*view.sourceHz/rate>.45){result.status=Status::outputClockCapped;return result;}
            const double ratio=result.physicalBaseHz/view.sourceHz;
            const auto factor=unsigned(std::llround(ratio));
            if(!factor||factor>maximumBasisFactor||!sameFrequency(result.physicalBaseHz,view.sourceHz*factor)){
                result.status=Status::unrelatedBasis;return result;
            }
            factors[g]=factor;
            for(std::size_t ch=0;ch<2;++ch)result.peak[ch]+=weights[g]*view.peak[ch];
        }
        bool any=false;
        for(unsigned multiple=1;multiple*newFactor<=maximumHarmonic;++multiple){
            bool available=true;
            for(unsigned g=0;g<2;++g)if(weights[g]>0.){
                const unsigned harmonic=multiple*factors[g];
                if(harmonic>maximumHarmonic||views[g]->lattice%harmonic!=0){available=false;break;}
            }
            if(!available)continue;
            result.available[multiple]=true;any=true;
            for(unsigned g=0;g<2;++g)if(weights[g]>0.){
                const auto& view=*views[g];const unsigned harmonic=multiple*factors[g];
                const Complex rotation=std::polar(1.,Solver::tau*harmonic*view.coordinate);
                for(std::size_t ch=0;ch<2;++ch)
                    result.audible[ch][multiple]+=(*view.lines)[ch][harmonic]*rotation*weights[g];
            }
        }
        result.status=any?Status::qualified:Status::noCommonLattice;return result;
    }
    static Alignment align(const Reference& old,const View& candidate)noexcept{
        Alignment result;result.status=old.status;
        if(old.status!=Status::qualified)return result;
        if(!valid(candidate)){result.status=Status::invalidReference;return result;}
        result.status=Status::noCommonPartial;
        for(unsigned multiple=1;multiple*old.newFactor<=maximumHarmonic;++multiple){
            const unsigned harmonic=multiple*old.newFactor;
            if(!old.available[multiple]||candidate.lattice%harmonic!=0)continue;
            std::array<Complex,2> reference{},raw{};
            for(std::size_t ch=0;ch<2;++ch){reference[ch]=old.audible[ch][multiple];raw[ch]=(*candidate.lines)[ch][harmonic];}
            const auto alignment=Solver::align(reference,old.peak,raw,candidate.peak,harmonic,candidate.coordinate,Solver::Bounds{});
            if(alignment.status==Solver::Status::incoherent&&!result.qualified())result.status=Status::incoherentStereo;
            if(!alignment.qualified()||(result.qualified()&&alignment.strength<=result.strength))continue;
            result.status=Status::qualified;result.newHarmonic=harmonic;
            result.referenceHarmonic=multiple*old.referenceFactor;
            result.physicalHz=multiple*old.physicalBaseHz;
            result.deltaCoordinate=alignment.deltaCoordinate;result.coherence=alignment.coherence;
            result.strength=alignment.strength;result.contributingChannels=alignment.contributingChannels;
        }
        return result;
    }
private:
    static bool valid(const View& v)noexcept{
        if(!v.valid||!v.lines||!v.lattice||!std::isfinite(v.sourceHz)||v.sourceHz<65.||v.sourceHz>1000.
            ||!std::isfinite(v.coordinate))return false;
        for(double p:v.peak)if(!std::isfinite(p)||p<0.)return false;
        return true;
    }
    static bool sameFrequency(double a,double b)noexcept{
        return std::isfinite(a)&&std::isfinite(b)&&a>0.&&b>0.
            &&std::abs(1200.*std::log2(a/b))<=maximumFrequencyErrorCents;
    }
    static bool basis(double oldHz,double newHz,unsigned& oldFactor,unsigned& newFactor,double& error)noexcept{
        unsigned cost=2*maximumBasisFactor+1;
        for(unsigned a=1;a<=maximumBasisFactor;++a)for(unsigned b=1;b<=maximumBasisFactor;++b){
            if(a+b>=cost||std::gcd(a,b)!=1)continue;
            if(!sameFrequency(oldHz*a,newHz*b))continue;
            oldFactor=a;newFactor=b;cost=a+b;error=1200.*std::log2((oldHz*a)/(newHz*b));
        }
        return oldFactor&&newFactor;
    }
};
} // namespace vox
