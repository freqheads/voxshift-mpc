// Detached cycle-transform contracts; no engine, audio capture or CPU timing.
#include "CycleTransformPolicy.h"
#include "CyclePhasePolicy.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <new>

namespace { bool tracking = false; std::size_t allocations = 0, deallocations = 0; }
void* operator new(std::size_t n) { if (tracking) ++allocations; if (auto p = std::malloc(n ? n : 1)) return p; throw std::bad_alloc(); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete(void* p) noexcept { if (p && tracking) ++deallocations; std::free(p); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }
void* operator new(std::size_t n, std::align_val_t a) { if (tracking) ++allocations; void* p = nullptr; if (posix_memalign(&p, std::size_t(a), n ? n : std::size_t(a))) throw std::bad_alloc(); return p; }
void* operator new[](std::size_t n, std::align_val_t a) { return ::operator new(n, a); }
void operator delete(void* p, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete(void* p, std::size_t, std::align_val_t) noexcept { ::operator delete(p); }
void operator delete[](void* p, std::size_t, std::align_val_t) noexcept { ::operator delete(p); }

namespace {
using Policy = vox::CycleTransformPolicy;
using Mode = vox::CycleTransformMode;
using Complex = Policy::Complex;
using Array = Policy::MaxArray;
constexpr auto adaptiveMode = Mode::adaptiveSourceOversampled;
constexpr double tau = 6.283185307179586476925286766559;
constexpr Complex sentinel{12345.25, -54321.75};
constexpr std::array<std::size_t, 8> sizes{64, 128, 256, 512, 1024, 2048, 4096, 8192};
Policy adaptive, fixed, unprepared;
Array input{}, output{}, spectrum{}, restored{}, expected{};

const char* boolean(bool x) { return x ? "true" : "false"; }
bool same(const Array& a, const Array& b) { return std::memcmp(a.data(), b.data(), sizeof(a)) == 0; }
bool suffix(const Array& a, std::size_t n) {
    for (std::size_t i = n; i < a.size(); ++i) if (a[i] != sentinel) return false;
    return true;
}
double difference(const Complex& a, const Complex& b) { return std::abs(a - b); }

bool sizing() {
    struct Case { double rate, hz; std::size_t n; };
    constexpr Case cases[]{{8000,1000,64}, {8000,65,256}, {44100,65,2048},
        {48000,1000,128}, {48000,220,512}, {48000,65,2048},
        {96000,65,4096}, {192000,1000,512}, {192000,93.75,4096}, {192000,65,8192}};
    bool known = true, boundaries = true, coverage = true, errors = true, fixedChoice = true;
    std::size_t checks = 0, selected = 0;
    for (const auto& c : cases) {
        known &= Policy::chooseSize(c.rate, c.hz, adaptiveMode, selected) && selected == c.n;
        fixedChoice &= Policy::chooseSize(c.rate, c.hz, Mode::fixed2048, selected) && selected == 2048;
        ++checks;
    }
    for (auto n : sizes) if (n < Policy::maximumSize) {
        const double hz = n == 64 ? 300. : n <= 2048 ? 150. : 65.;
        const double rate = double(n) * hz * .5;
        for (int side : {-1, 0, 1}) {
            const double fs = side < 0 ? std::nextafter(rate, 0.) :
                side > 0 ? std::nextafter(rate, std::numeric_limits<double>::infinity()) : rate;
            boundaries &= Policy::chooseSize(fs, hz, adaptiveMode, selected) && selected == (side > 0 ? 2*n : n);
            ++checks;
        }
    }
    for (double rate : {8000., 44100., 48000., 96000., 192000.}) {
        for (int h = 65; h <= 1000; ++h) {
            coverage &= Policy::chooseSize(rate, double(h), adaptiveMode, selected);
            coverage &= selected >= 64 && selected <= 8192 && (selected & (selected - 1)) == 0;
            coverage &= double(selected) * h >= 2. * rate;
            // Strictly sub-input-Nyquist harmonics all fit below phase Nyquist.
            const int highest = int(std::ceil(rate / (2. * h))) - 1;
            coverage &= highest < int(selected / 2);
            ++checks;
        }
    }
    const double infinity = std::numeric_limits<double>::infinity(), nan = std::numeric_limits<double>::quiet_NaN();
    for (double rate : {-1., 0., std::nextafter(8000., 0.), std::nextafter(192000., infinity), infinity, -infinity, nan}) {
        selected = 777;
        errors &= !Policy::chooseSize(rate, 220., adaptiveMode, selected) && selected == 777;
    }
    for (double hz : {-1., 0., std::nextafter(65., 0.), std::nextafter(1000., infinity), infinity, -infinity, nan}) {
        selected = 777;
        errors &= !Policy::chooseSize(48000., hz, adaptiveMode, selected) && selected == 777;
    }
    selected = 777;
    errors &= !Policy::chooseSize(48000., 220., static_cast<Mode>(99), selected) && selected == 777;
    std::printf("\"sizing\":{\"known_sizes\":%s,\"threshold_neighbors\":%s,\"full_source_band_and_2x_phase_coverage\":%s,\"fixed_choice_2048\":%s,\"invalid_preserves_output\":%s,\"valid_checks\":%zu},",
        boolean(known), boolean(boundaries), boolean(coverage), boolean(fixedChoice), boolean(errors), checks);
    return known && boundaries && coverage && fixedChoice && errors;
}

bool amplitudes() {
    bool known = true, metadata = true, retained = true, tails = true;
    double maxError = 0., maxC1Difference = 0., maxPeakDifference = 0.;
    vox::CyclePhasePolicy::StereoC1 first{};
    for (auto n : sizes) {
        input.fill(sentinel); output.fill(sentinel);
        for (std::size_t i = 0; i < n; ++i) {
            const double phase = tau * double(i) / double(n);
            input[i] = {.125 + .37*std::cos(phase+.21) + .62*std::cos(5.*phase-.73) + .15*std::sin(11.*phase), 0.};
        }
        const auto before = input;
        known &= adaptive.forwardCommon(input, output, n);
        retained &= same(before, input);
        tails &= suffix(output, n);
        const Complex c1 = std::polar(1024.*.37, .21), c5 = std::polar(1024.*.62, -.73);
        maxError = std::max({maxError, difference(output[0], {256., 0.}), difference(output[1], c1),
            difference(output[n-1], std::conj(c1)), difference(output[5], c5),
            difference(output[11], {0., -1024.*.15})});
        double peak = 0.;
        for (std::size_t h = 1; h < n/2; ++h) peak = std::max(peak, std::abs(output[h]));
        vox::CyclePhasePolicy::StereoC1 now{{output[1], output[1]}, {peak, peak}};
        if (n == sizes.front()) first = now;
        maxC1Difference = std::max(maxC1Difference, difference(first.coefficient[0], now.coefficient[0]));
        maxPeakDifference = std::max(maxPeakDifference, std::abs(first.peakMagnitude[0] - now.peakMagnitude[0]));
        const auto aligned = vox::CyclePhasePolicy::align(first, now);
        metadata &= aligned.qualified() && aligned.coherence > .999999999999;
        metadata &= std::abs(std::remainder(aligned.targetOffset, 1.)) < 1.e-12;
        vox::CyclePhasePolicy::StereoC1 audible{};
        metadata &= vox::CyclePhasePolicy::audible({first,0.,true}, {now,0.,true}, .5, audible);
        metadata &= difference(audible.coefficient[0], c1) < 1.e-9 && std::abs(audible.peakMagnitude[0]-1024.*.62) < 1.e-9;
    }
    known &= maxError < 1.e-9;
    metadata &= maxC1Difference < 1.e-9 && maxPeakDifference < 1.e-9;

    // Analytical source-table witnesses only: no sinc/history/render claim.
    // At192kHz/65Hz these input lines exceed old N2048 phase Nyquist.
    std::size_t n = 0;
    bool highBand = Policy::chooseSize(192000.,65.,adaptiveMode,n) && n == 8192;
    input.fill(sentinel); output.fill(sentinel);
    for (std::size_t i = 0; i < n; ++i) {
        const double phase = tau * double(i) / double(n);
        input[i] = {.1*std::cos(phase) + .3*std::cos(1200.*phase+.17) + .2*std::cos(1476.*phase-.31), 0.};
    }
    highBand &= adaptive.forwardCommon(input, output, n);
    const double highError = std::max(difference(output[1200],std::polar(1024.*.3,.17)),
        difference(output[1476],std::polar(1024.*.2,-.31)));
    const double folded = std::max(std::abs(output[848]),std::abs(output[572]));
    highBand &= highError < 1.e-8 && folded < 1.e-8 && suffix(output,n);
    std::printf("\"common_scale\":{\"known_cosine_coefficients\":%s,\"C1_and_peak_cross_size_coherent\":%s,\"input_retained\":%s,\"suffix_preserved\":%s,\"high_source_harmonics_retained_without_old_fold\":%s,\"max_known_coefficient_error\":%.17g,\"max_cross_size_C1_error\":%.17g,\"max_cross_size_peak_error\":%.17g,\"high_harmonic_error\":%.17g,\"old_folded_bin_magnitude\":%.17g},",
        boolean(known),boolean(metadata),boolean(retained),boolean(tails),boolean(highBand),maxError,maxC1Difference,maxPeakDifference,highError,folded);
    return known && metadata && retained && tails && highBand;
}

bool roundtrips() {
    bool roundtrip = true, sourceRetained = true, tails = true, overlap = true;
    double maxError = 0.;
    for (auto n : sizes) for (int fixture = 0; fixture < 3; ++fixture) {
        input.fill(sentinel); spectrum.fill(sentinel); restored.fill(sentinel);
        std::uint32_t state = 0x963adb17U;
        for (std::size_t i = 0; i < n; ++i) {
            state = state * 1664525U + 1013904223U;
            const double real = (double(state >> 8) / 16777216. - .5) * .7;
            state = state * 1664525U + 1013904223U;
            const double imag = (double(state >> 8) / 16777216. - .5) * .4;
            input[i] = fixture == 0 ? Complex(real,imag) : fixture == 1 ? Complex(.25,-.375) :
                i == n/3 ? Complex(1.,-.5) : Complex{};
        }
        const auto before = input;
        roundtrip &= adaptive.forwardCommon(input, spectrum, n);
        sourceRetained &= same(before,input);
        const auto coefficients = spectrum;
        roundtrip &= adaptive.inverseCommon(spectrum, restored, n);
        sourceRetained &= same(coefficients,spectrum);
        tails &= suffix(spectrum,n) && suffix(restored,n);
        for (std::size_t i = 0; i < n; ++i) maxError = std::max(maxError,difference(restored[i],input[i]));
        output = input;
        roundtrip &= adaptive.forwardCommon(output,n) && adaptive.inverseCommon(output,n);
        for (std::size_t i = 0; i < n; ++i) maxError = std::max(maxError,difference(output[i],input[i]));
        tails &= suffix(output,n);
    }
    roundtrip &= maxError < 1.e-12;
    std::array<Complex, Policy::maximumSize+1> aliased{};
    for (auto n : sizes) {
        input.fill(sentinel); expected.fill(sentinel); aliased.fill(sentinel);
        for (std::size_t i = 0; i < n; ++i) input[i] = aliased[i] = {double(i%17)/32.-.2,double(i%13)/32.-.1};
        overlap &= adaptive.forwardCommon(input,expected,n);
        overlap &= adaptive.forwardCommon(aliased.data(),aliased.size(),aliased.data()+1,aliased.size()-1,n);
        overlap &= std::memcmp(expected.data(),aliased.data()+1,n*sizeof(Complex)) == 0;
        for (std::size_t i = n+1; i < aliased.size(); ++i) overlap &= aliased[i] == sentinel;
        overlap &= adaptive.inverseCommon(aliased.data()+1,aliased.size()-1,aliased.data(),aliased.size(),n);
        for (std::size_t i = 0; i < n; ++i) overlap &= difference(aliased[i],input[i]) < 1.e-12;
    }
    std::printf("\"roundtrip\":{\"complex_DC_impulse_all_sizes\":%s,\"separate_inputs_retained\":%s,\"suffix_preserved\":%s,\"overlapping_buffers\":%s,\"max_absolute_error\":%.17g,\"fixtures\":24},",
        boolean(roundtrip),boolean(sourceRetained),boolean(tails),boolean(overlap),maxError);
    return roundtrip && sourceRetained && tails && overlap;
}

bool fixedParity() {
    dsp_lab::runtime::Radix2FFT<2048,double> oracle;
    std::array<Complex,2048> reference{};
    bool exact = true, tails = true, retained = true;
    std::size_t comparisons = 0;
    for (int fixture = 0; fixture < 5; ++fixture) for (bool inverse : {false,true}) {
        input.fill(sentinel); output.fill(sentinel);
        for (std::size_t i = 0; i < reference.size(); ++i) {
            const double x = double(int((i*37+11)%997)-498)/512.;
            const double y = double(int((i*19+7)%991)-495)/512.;
            reference[i] = fixture == 0 ? Complex(x,y) : fixture == 1 ? Complex(x,0.) :
                fixture == 2 ? (i == 0 ? Complex(1.,-.5) : Complex{}) : fixture == 3 ? Complex(.25,-.375) :
                Complex((i%2 ? -1. : 1.)*std::numeric_limits<double>::denorm_min(),i%2 ? -0. : 0.);
            input[i] = reference[i];
        }
        const auto before = input;
        oracle.run(reference,inverse);
        exact &= inverse ? fixed.inverseCommon(input,output,2048) : fixed.forwardCommon(input,output,2048);
        exact &= std::memcmp(reference.data(),output.data(),sizeof(reference)) == 0;
        retained &= same(input,before); tails &= suffix(output,2048);
        output = input;
        exact &= inverse ? fixed.inverseCommon(output,2048) : fixed.forwardCommon(output,2048);
        exact &= std::memcmp(reference.data(),output.data(),sizeof(reference)) == 0;
        tails &= suffix(output,2048);
        comparisons += 2;
    }
    std::printf("\"fixed_R4_plan\":{\"exact_bytes\":%s,\"input_retained\":%s,\"suffix_preserved\":%s,\"comparisons\":%zu},",
        boolean(exact),boolean(retained),boolean(tails),comparisons);
    return exact && retained && tails;
}

bool invalidCalls() {
    input.fill(sentinel); output.fill(sentinel);
    const auto beforeInput = input, beforeOutput = output;
    bool noWrite = true, rejects = true;
    auto rejected = [&](bool result) {
        rejects &= !result;
        noWrite &= same(input,beforeInput) && same(output,beforeOutput);
    };
    rejected(unprepared.forwardCommon(input,output,2048));
    rejected(unprepared.inverseCommon(input,output,2048));
    for (auto n : {std::size_t(0),std::size_t(1),std::size_t(2),std::size_t(32),std::size_t(63),
                   std::size_t(65),std::size_t(127),std::size_t(8193),std::size_t(16384),std::numeric_limits<std::size_t>::max()}) {
        rejected(adaptive.forwardCommon(input,output,n));
        rejected(adaptive.inverseCommon(input,output,n));
    }
    for (auto n : sizes) if (n != 2048) {
        rejected(fixed.forwardCommon(input,output,n));
        rejected(fixed.inverseCommon(input,output,n));
    }
    rejected(adaptive.forwardCommon(nullptr,8192,output.data(),output.size(),64));
    rejected(adaptive.inverseCommon(nullptr,8192,output.data(),output.size(),64));
    rejected(adaptive.forwardCommon(input.data(),input.size(),nullptr,8192,64));
    rejected(adaptive.inverseCommon(input.data(),input.size(),nullptr,8192,64));
    rejected(adaptive.forwardCommon(input.data(),63,output.data(),output.size(),64));
    rejected(adaptive.inverseCommon(input.data(),63,output.data(),output.size(),64));
    rejected(adaptive.forwardCommon(input.data(),input.size(),output.data(),63,64));
    rejected(adaptive.inverseCommon(input.data(),input.size(),output.data(),63,64));
    std::array<unsigned char,sizeof(Policy)> snapshot{};
    std::memcpy(snapshot.data(),&adaptive,sizeof(adaptive));
    const bool invalidPrepare = !adaptive.prepare(static_cast<Mode>(99)) &&
        std::memcmp(snapshot.data(),&adaptive,sizeof(adaptive)) == 0;
    fixed.reset();
    rejected(fixed.forwardCommon(input,output,2048));
    rejected(fixed.inverseCommon(input,output,2048));
    const bool reset = !fixed.prepared() && fixed.prepare();
    const bool recovery = adaptive.prepared() && adaptive.forwardCommon(input,output,64) &&
        fixed.forwardCommon(input,output,2048);
    std::printf("\"errors\":{\"all_preconditions_rejected\":%s,\"both_caller_buffers_unchanged\":%s,\"invalid_prepare_preserves_plan\":%s,\"reset_reprepare\":%s,\"valid_call_recovers\":%s},",
        boolean(rejects),boolean(noWrite),boolean(invalidPrepare),boolean(reset),boolean(recovery));
    return rejects && noWrite && invalidPrepare && reset && recovery;
}

bool allocationChecks() {
    allocations = deallocations = 0; tracking = true;
    void* volatile p = ::operator new(32); ::operator delete(p);
    tracking = false;
    const bool positive = allocations == 1 && deallocations == 1;
    for (std::size_t i = 0; i < input.size(); ++i) input[i] = {double(i%17)/32.-.25,double(i%13)/32.-.125};
    allocations = deallocations = 0; tracking = true;
    bool operations = adaptive.prepare(adaptiveMode) && fixed.prepare();
    for (int generation = 0; generation < 8; ++generation) for (auto n : sizes) {
        std::size_t selected = 0;
        operations &= Policy::chooseSize(192000.,65.,adaptiveMode,selected) && selected == 8192;
        operations &= adaptive.forwardCommon(input,output,n) && adaptive.inverseCommon(output,n);
        operations &= !adaptive.inverseCommon(output.data(),n-1,n);
        operations &= fixed.forwardCommon(input,output,2048) && fixed.inverseCommon(output,2048);
    }
    tracking = false;
    const bool free = allocations == 0 && deallocations == 0;
    std::printf("\"allocation\":{\"positive_control\":%s,\"setup_and_alternating_generation_runs\":%s,\"zero_cpp_allocations\":%s,\"allocations\":%zu,\"deallocations\":%zu}",
        boolean(positive),boolean(operations),boolean(free),allocations,deallocations);
    return positive && operations && free;
}
}

int main() {
    bool ok = adaptive.prepare(adaptiveMode) && fixed.prepare();
    std::printf("{\"schema\":\"voxshift-cycle-transform-policy-probe-v1\",\"object_bytes\":%zu,",sizeof(Policy));
    ok = sizing() && ok;
    ok = amplitudes() && ok;
    ok = roundtrips() && ok;
    ok = fixedParity() && ok;
    ok = invalidCalls() && ok;
    ok = allocationChecks() && ok;
    std::puts("}");
    return ok ? 0 : 1;
}
