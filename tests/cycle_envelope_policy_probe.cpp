// Source-only VoxShift envelope checks; no engine or audio is rendered.
#include "CycleEnvelopePolicy.h"
#include <array>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>

namespace {
bool countAllocations = false;
std::size_t allocations = 0, deallocations = 0;
using Policy = vox::CycleEnvelopePolicy;
using Profile = vox::CycleEnvelopeProfile;
using Complex = Policy::Complex;
using Spectrum = std::array<Complex, 2048>;
constexpr std::array<Profile, 3> profiles{Profile::r4SignificantLines, Profile::vocal180Hz2F0, Profile::vocal300Hz3F0};
constexpr std::array<const char*, 3> names{"r4SignificantLines", "vocal180Hz2F0", "vocal300Hz3F0"};

double fixtureMagnitude(double hz) {
    // Established public synthetic envelope, no private-vocal coefficients.
    return .03 * std::exp(-hz / 9000.) + std::exp(-.5 * std::pow((hz - 800.) / 180., 2.)) +
        .7 * std::exp(-.5 * std::pow((hz - 1600.) / 240., 2.)) +
        .5 * std::exp(-.5 * std::pow((hz - 3200.) / 360., 2.));
}
Spectrum fixture(double f0, int maximum, bool jagged = false) {
    Spectrum values{};
    for (int h = 1; h <= maximum; ++h) {
        // Fixed phases and optional declared period4 amplitude, not audio.
        constexpr double rippleDb[4]{9., -9., -3., 3.};
        const double ripple = jagged ? std::pow(10., rippleDb[h % 4] / 20.) : 1.;
        values[std::size_t(h)] = std::polar(fixtureMagnitude(h * f0) * ripple, .17 * h + .001 * h * h);
    }
    return values;
}
// Independent frozen-R4 oracle, reproducing the original per-line policy
// rather than consulting the new class. No generic production math is copied.
struct R4Oracle {
    std::array<double,1025> logs{};
    std::array<int,1025> significant{};
    int count = 0;
    double floor = 0.;
    explicit R4Oracle(const Spectrum& source, int maximum) {
        double peak = 0.;
        for (int h=1; h<=maximum; ++h) peak = std::max(peak, std::abs(source[std::size_t(h)]));
        floor = peak * .001;
        if (peak > 1.e-12) for (int h=1; h<=maximum; ++h) {
            const double magnitude=std::abs(source[std::size_t(h)]);
            if (magnitude>=floor) {logs[std::size_t(h)]=std::log(magnitude);significant[std::size_t(count++)]=h;}
        }
    }
    double log(double harmonic) const {
        if (count<=0) return 0.;
        const int first=significant[0],last=significant[std::size_t(count-1)];
        if (harmonic<=first) return logs[std::size_t(first)];
        if (harmonic>=last) return logs[std::size_t(last)];
        int low=0,high=count-1;
        while(high-low>1){const int middle=(low+high)/2;if(significant[std::size_t(middle)]<=harmonic)low=middle;else high=middle;}
        const int a=significant[std::size_t(low)],b=significant[std::size_t(high)];
        const double fraction=(harmonic-a)/double(b-a);
        return logs[std::size_t(a)]+fraction*(logs[std::size_t(b)]-logs[std::size_t(a)]);
    }
    Complex target(const Complex& c, int h, double P, double F) const {
        if (std::abs(c)<floor || !(floor>0.)) return {};
        const double source=std::max(std::exp(log(h)),floor),target=std::exp(log(h*P/F));
        return (c/source)*target;
    }
};

int contracts() {
    bool r4Exact = true, identity = true, phase = true, zeros = true, finite = true;
    bool scale = true, boundary = true, rejection = true, floorContinuous = true;
    auto source=fixture(110.,217,true);
    source[1]={};source[2]={1.e-8,0.};source[31]={};
    Policy model;
    const R4Oracle oracle(source,217);
    r4Exact &= model.profile()==Profile::r4SignificantLines && model.prepare();
    r4Exact &= model.analyse(source.data(),source.size(),217,110.);
    for(int i=0;i<2000;++i) r4Exact &= model.logEnvelope(i*.237)==oracle.log(i*.237);
    for(double P : {.5,1.,2.})for(double F:{.5,1.,2.})for(int h=1;h<=217;++h){
        Complex out;
        r4Exact &= model.targetCoefficient(source[std::size_t(h)],h,P,F,out) && out==oracle.target(source[std::size_t(h)],h,P,F);
    }
    double remoteSensitivities[3]{};
    for(std::size_t p=0;p<profiles.size();++p){
        model.prepare(profiles[p]);
        // A flat envelope makes the remote line's exact central log weight
        // observable without fixture fitting: h7 queries h28 for P2/F.5.
        Spectrum flat{};for(int h=1;h<=100;++h)flat[std::size_t(h)]={1.,.5};
        model.analyse(flat.data(),flat.size(),100,110.);
        Complex before,after;model.targetCoefficient(flat[7],7,2.,.5,before);
        flat[28]*=10.;model.analyse(flat.data(),flat.size(),100,110.);
        model.targetCoefficient(flat[7],7,2.,.5,after);
        remoteSensitivities[p]=std::abs(after)/std::abs(before);
    }
    for(std::size_t p=1;p<profiles.size();++p){
        model.prepare(profiles[p]);model.analyse(source.data(),source.size(),217,110.);
        for(double P:{.5,1.,2.})for(double F:{.5,1.,2.})for(int h=1;h<=217;++h){
            Complex out;
            finite &= model.targetCoefficient(source[std::size_t(h)],h,P,F,out);
            finite &= std::isfinite(out.real())&&std::isfinite(out.imag());
            if(P==F)identity &= std::memcmp(&out,&source[std::size_t(h)],sizeof(Complex))==0;
            if(std::abs(source[std::size_t(h)])==0.)zeros &= out==Complex{};
            else {
                const Complex ratio=out/source[std::size_t(h)];
                phase &= ratio.real()>0. && std::abs(ratio.imag())<=1.e-12*ratio.real();
            }
        }
        const double last=model.logEnvelope(217.);
        const double end=217.+model.radiusHz()/model.sourceHz();
        boundary &= model.logEnvelope(1.)==model.logEnvelope(0.);
        boundary &= std::abs(model.logEnvelope(217.+1.e-8)-last)<1.e-6;
        boundary &= std::abs(model.logEnvelope(end)-std::log(model.magnitudeFloor()))<1.e-12;
        boundary &= model.logEnvelope(end+100.)==std::log(model.magnitudeFloor());
        std::array<unsigned char,sizeof(model)> snapshot{};
        std::memcpy(snapshot.data(),&model,sizeof(model));
        auto broken=source;broken[20]={std::numeric_limits<double>::quiet_NaN(),0.};
        rejection &= !model.analyse(broken.data(),broken.size(),217,110.);
        rejection &= std::memcmp(snapshot.data(),&model,sizeof(model))==0;
        rejection &= !model.analyse(source.data(),20,217,110.);
        rejection &= !model.analyse(source.data(),source.size(),1024,110.);
        rejection &= !model.analyse(source.data(),source.size(),217,64.);
        rejection &= !model.prepare(static_cast<Profile>(99));
        Complex untouched{3.,4.};
        rejection &= !model.targetCoefficient(source[7],7,0.,1.,untouched)&&untouched==Complex(3.,4.);
        auto scaled=source;for(auto& value:scaled)value*=.03125;
        Policy other;other.prepare(profiles[p]);other.analyse(scaled.data(),scaled.size(),217,110.);
        for(int h=1;h<=217;++h){
            Complex a,b;model.targetCoefficient(source[std::size_t(h)],h,2.,.5,a);
            other.targetCoefficient(scaled[std::size_t(h)],h,2.,.5,b);
            scale &= std::abs(b-a*.03125)<=1.e-12*std::max(1.,std::abs(a*.03125));
        }
        // Cross a tiny source harmonic through the log floor. It remains a
        // nonzero carrier on both sides, with continuous target coefficient.
        Spectrum low{};for(int h=1;h<=100;++h)low[std::size_t(h)]={1.,0.};
        low[7]={.0001*(1.-1.e-6),0.};model.analyse(low.data(),low.size(),100,110.);
        Complex a,b;model.targetCoefficient(low[7],7,2.,.5,a);
        low[7]={.0001*(1.+1.e-6),0.};model.analyse(low.data(),low.size(),100,110.);
        model.targetCoefficient(low[7],7,2.,.5,b);
        floorContinuous &= std::abs(a)>0. && std::abs(b-a)<1.e-5*std::abs(a);
        Spectrum silence{};rejection &= model.analyse(silence.data(),silence.size(),100,110.)&&!model.valid();
        Complex silent{1.,1.};rejection &= model.targetCoefficient({0.,0.},7,2.,.5,silent)&&silent==Complex{};
    }
    // Bounds, reset, analysis and coefficient processing are exercised under
    // explicit C++ new/delete hooks. This says nothing about libc internals.
    Policy prepared;prepared.prepare(Profile::vocal300Hz3F0);
    const auto all=fixture(65.,Policy::maximumHarmonics);
    countAllocations=true;
    for(double f0:{65.,110.,1000.}){
        finite &= prepared.analyse(all.data(),all.size(),Policy::maximumHarmonics,f0);
        for(int h=1;h<=Policy::maximumHarmonics;++h){Complex out;finite &= prepared.targetCoefficient(all[std::size_t(h)],h,2.,.5,out);}
        prepared.reset();
    }
    countAllocations=false;
    // Positive control validates the allocation hooks without audio work.
    countAllocations=true;auto* allocated=::operator new(16);::operator delete(allocated);countAllocations=false;
    const bool allocationControl=allocations==1&&deallocations==1;
    const bool allocationFree=allocations-1==0&&deallocations-1==0;
    std::cout<<std::boolalpha<<"{\"r4_exact\":"<<r4Exact<<",\"neutral_carrier_exact\":"<<identity
        <<",\"phase_retained\":"<<phase<<",\"zero_harmonics_remain_zero\":"<<zeros<<",\"finite\":"<<finite
        <<",\"scale_covariant\":"<<scale<<",\"support_continuous\":"<<boundary<<",\"invalid_preserves_model\":"<<rejection
        <<",\"floor_continuous_nonzero_carrier\":"<<floorContinuous<<",\"allocation_free\":"<<allocationFree
        <<",\"allocation_positive_control\":"<<allocationControl<<",\"object_bytes\":"<<sizeof(Policy)
        <<",\"remote_line_x10_target_h7_ratios\":["<<remoteSensitivities[0]<<","<<remoteSensitivities[1]<<","<<remoteSensitivities[2]<<"]}\n";
    return r4Exact&&identity&&phase&&zeros&&finite&&scale&&boundary&&rejection&&floorContinuous&&allocationFree&&allocationControl?0:1;
}

int fixtures() {
    std::cout<<"{\"cases\":[";
    bool comma=false;
    for(bool jagged:{false,true})for(std::size_t p=0;p<profiles.size();++p){
        constexpr double f0=110.;constexpr int maximum=217;
        const auto source=fixture(f0,maximum,jagged);
        Policy model;model.prepare(profiles[p]);if(!model.analyse(source.data(),source.size(),maximum,f0))return 2;
        for(double P:{.5,1.,2.})for(double F:{.5,1.,2.}){
            if(comma)std::cout<<",";comma=true;
            std::cout<<"{\"jagged\":"<<(jagged?"true":"false")<<",\"profile\":\""<<names[p]<<"\",\"f0_hz\":"<<f0
                <<",\"P\":"<<P<<",\"F\":"<<F<<",\"radius_hz\":"<<model.radiusHz()<<",\"floor\":"<<model.magnitudeFloor()
                <<",\"magnitudes\":[";
            for(int h=1;h<=maximum;++h){
                if(h>1)std::cout<<",";
                Complex target;if(!model.targetCoefficient(source[std::size_t(h)],h,P,F,target))return 3;
                // Physical output Nyquist belongs to the engine, applied here
                // to label the source-only target design at 48kHz explicitly.
                std::cout<<(h*P*f0<24000.?std::abs(target):0.);
            }
            std::cout<<"],\"source_magnitudes\":[";
            for(int h=1;h<=maximum;++h){if(h>1)std::cout<<",";std::cout<<std::abs(source[std::size_t(h)]);}
            std::cout<<"],\"envelope_magnitudes\":[";
            for(int h=1;h<=maximum;++h){if(h>1)std::cout<<",";std::cout<<std::exp(model.logEnvelope(h));}
            std::cout<<"]}";
        }
    }
    std::cout<<"]}\n";return 0;
}

int fullControls() {
    // Independent control-law inputs at the two sides of a Quantize half-note
    // boundary, and the source-F0 extremes for Robot's MIDI60 target. These
    // extend the contract without changing the established fixture cohort.
    const auto note = [](double hz) { return 69. + 12. * std::log2(hz / 440.); };
    const auto pitch = [&note](double hz, double nominal, int mode) {
        const double midi = note(hz);
        const double correction = (mode == 1 ? std::round(midi) : 60.) - midi;
        return std::exp2(std::clamp(nominal + correction, -36., 36.) / 12.);
    };
    double quantizeLowHz = 440. * std::exp2((60.5 - 69.) / 12.);
    while (note(quantizeLowHz) >= 60.5) quantizeLowHz = std::nextafter(quantizeLowHz, 0.);
    double quantizeHighHz = 440. * std::exp2((60.5 - 69.) / 12.);
    while (note(quantizeHighHz) < 60.5)
        quantizeHighHz = std::nextafter(quantizeHighHz, std::numeric_limits<double>::infinity());
    struct ControlCase { const char* name; double sourceHz, P; };
    const std::array<ControlCase,6> cases{{
        {"quantize_min", quantizeLowHz, pitch(quantizeLowHz, -12., 1)},
        {"quantize_max", quantizeHighHz, pitch(quantizeHighHz, 12., 1)},
        {"robot_min", 1000., pitch(1000., -12., 2)},
        {"robot_max", 65., pitch(65., 12., 2)},
        {"core_min", 110., .125}, {"core_max", 110., 8.}
    }};
    const auto maximumForSource = [](double hz) {
        // A real 48kHz source contributes only lines strictly below Nyquist.
        return std::min(Policy::maximumHarmonics, int(std::ceil(24000. / hz)) - 1);
    };
    bool accepted = true, finite = true, sourceQualified = true, originalLaw = true;
    bool identity = true, zeros = true, phase = true, rejection = true, overflow = true;
    std::size_t checked = 0, aboveOutputNyquist = 0;
    double largestQuery = 0.;
    for (const auto& control : cases) {
        const int maximum = maximumForSource(control.sourceHz);
        auto source = fixture(control.sourceHz, maximum, true);
        source[2] = {}; source[3] *= 1.e-9;
        const R4Oracle oracle(source, maximum);
        for (const auto profile : profiles) {
            Policy model; accepted &= model.prepare(profile);
            accepted &= model.analyse(source.data(), source.size(), maximum, control.sourceHz);
            for (double F : {.25, .5, 1., 2., 4.}) for (int h = 1; h <= maximum; ++h) {
                const auto& carrier = source[std::size_t(h)];
                sourceQualified &= h * control.sourceHz < 24000.;
                Complex out{3.,4.};
                const bool ok = model.targetCoefficient(carrier, h, control.P, F, out);
                accepted &= ok;
                finite &= std::isfinite(out.real()) && std::isfinite(out.imag());
                if (profile == Profile::r4SignificantLines)
                    originalLaw &= ok && out == oracle.target(carrier, h, control.P, F);
                if (carrier == Complex{}) zeros &= out == Complex{};
                else if (profile != Profile::r4SignificantLines) {
                    const auto ratio = out / carrier;
                    phase &= ratio.real() > 0. && std::abs(ratio.imag()) <= 1.e-12 * ratio.real();
                }
                // The policy still returns a coefficient above OUTPUT Nyquist;
                // only the caller decides which output harmonics to pack.
                if (ok && h * control.P * control.sourceHz >= 24000.) ++aboveOutputNyquist;
                largestQuery = std::max(largestQuery, h * control.P / F);
                ++checked;
            }
            for (double ratio : {.25, .5, 1., 2., 4.}) for (int h = 1; h <= maximum; ++h) {
                Complex out;
                identity &= model.targetCoefficient(source[std::size_t(h)], h, ratio, ratio, out);
                if (profile == Profile::r4SignificantLines)
                    identity &= out == oracle.target(source[std::size_t(h)], h, ratio, ratio);
                else identity &= std::memcmp(&out, &source[std::size_t(h)], sizeof(Complex)) == 0;
            }
            const double infinity = std::numeric_limits<double>::infinity();
            const double nan = std::numeric_limits<double>::quiet_NaN();
            const auto rejects = [&model](const Complex& carrier, int h, double P, double F) {
                Complex out{3.,4.};
                return !model.targetCoefficient(carrier, h, P, F, out) && out == Complex(3.,4.);
            };
            std::array<unsigned char,sizeof(model)> snapshot{};
            std::memcpy(snapshot.data(), &model, sizeof(model));
            for (double P : {std::nextafter(.125, 0.), std::nextafter(8., infinity), 0., -1., nan, infinity})
                rejection &= rejects(source[1], 1, P, 1.);
            for (double F : {std::nextafter(.25, 0.), std::nextafter(4., infinity), 0., -1., nan, infinity})
                rejection &= rejects(source[1], 1, 1., F);
            rejection &= rejects({nan, 0.}, 1, 1., 1.) && rejects({0., infinity}, 1, 1., 1.);
            rejection &= rejects(source[1], 0, 1., 1.) && rejects(source[1], maximum + 1, 1., 1.);
            const double largest = std::numeric_limits<double>::max();
            rejection &= rejects({largest, largest}, 1, 1., 1.); // Finite components, overflowing magnitude.
            rejection &= std::memcmp(snapshot.data(), &model, sizeof(model)) == 0;
        }
    }
    for (const auto profile : profiles) {
        Spectrum source{};
        for (int h = 1; h <= 100; ++h) source[std::size_t(h)] = {1.,0.};
        source[32] = {1000.,0.};
        Policy model; model.prepare(profile); model.analyse(source.data(), source.size(), 100, 110.);
        std::array<unsigned char,sizeof(model)> snapshot{};
        std::memcpy(snapshot.data(), &model, sizeof(model));
        // A finite incoming carrier can still overflow during gain application.
        // Reject transactionally rather than normalizing, clipping or committing it.
        Complex out{3.,4.};
        overflow &= !model.targetCoefficient({std::numeric_limits<double>::max() / 2., 0.}, 1, 8., .25, out);
        overflow &= out == Complex(3.,4.) && std::memcmp(snapshot.data(), &model, sizeof(model)) == 0;
        model.reset();
        out = {3.,4.};
        zeros &= model.targetCoefficient({1.,1.}, 1, .125, 4., out) && out == Complex{};
        out = {3.,4.};
        zeros &= model.targetCoefficient({1.,1.}, 1, 8., .25, out) && out == Complex{};
    }
    const bool callerNyquist = aboveOutputNyquist > 0;
    std::cout << std::boolalpha << "{\"accepted_full_controls\":" << accepted
        << ",\"finite\":" << finite << ",\"source_qualified_bins\":" << sourceQualified
        << ",\"r4_original_law_exact\":" << originalLaw << ",\"identity_cases_exact\":" << identity
        << ",\"zero_harmonics_remain_zero\":" << zeros << ",\"phase_retained\":" << phase
        << ",\"invalid_controls_transactional\":" << rejection << ",\"overflow_transactional\":" << overflow
        << ",\"output_nyquist_owned_by_caller\":" << callerNyquist << ",\"coefficient_checks\":" << checked
        << ",\"above_output_nyquist_checks\":" << aboveOutputNyquist << ",\"largest_source_envelope_query\":" << largestQuery
        << ",\"F_ratios\":[0.25,0.5,1,2,4],\"cases\":[";
    bool comma = false;
    for (const auto& control : cases) {
        if (comma) std::cout << ",";
        comma = true;
        std::cout << "{\"name\":\"" << control.name << "\",\"source_hz\":" << control.sourceHz
            << ",\"P\":" << control.P << ",\"maximum_source_harmonic\":" << maximumForSource(control.sourceHz) << "}";
    }
    std::cout << "]}\n";
    return accepted && finite && sourceQualified && originalLaw && identity && zeros && phase && rejection && overflow && callerNyquist ? 0 : 1;
}
}
void* operator new(std::size_t n){if(countAllocations)++allocations;if(void* p=std::malloc(n?n:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p)noexcept{if(countAllocations&&p)++deallocations;std::free(p);}
void operator delete[](void* p)noexcept{::operator delete(p);}
void operator delete(void* p,std::size_t)noexcept{::operator delete(p);}
void operator delete[](void* p,std::size_t)noexcept{::operator delete(p);}
int main(int argc,char** argv){
    std::cout<<std::setprecision(17);
    if(argc==2&&std::strcmp(argv[1],"contracts")==0)return contracts();
    if(argc==2&&std::strcmp(argv[1],"fixtures")==0)return fixtures();
    if(argc==2&&std::strcmp(argv[1],"full-controls")==0)return fullControls();
    return 64;
}
