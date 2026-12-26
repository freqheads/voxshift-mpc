"""Consumer-only exact resolver experiment; keeps all shared source read-only."""
from pathlib import Path
import difflib
import hashlib
import json
import shutil

ROOT = Path('/private/tmp/voxshift-budget36/consumer-exact36')
FROZEN = Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/src')
PROBE = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/tests/adaptive_voice_tracker_probe.cpp')
WORKER = Path('/private/tmp/voxshift-budget36/worker36.cpp')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    shutil.copytree(FROZEN, ROOT/'src')
    header = ROOT/'src/AdaptiveVoiceTracker.h'
    original = header.read_text()
    old = '''        result_.yinGlobalMinimum = minimum;
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = fullRange_.normalizedDifferenceAtLag(lag - 1);
            const double b = fullRange_.normalizedDifferenceAtLag(lag);
            const double c = fullRange_.normalizedDifferenceAtLag(lag + 1);
'''
    new = '''        result_.yinGlobalMinimum = minimum;
        // Keep the original confidence subtraction and its rounding boundary.
        // Every finite selectable value is >= minimum, so none can pass here.
        if (1. - minimum < settings_.minimumYinConfidence) return;
        double previous = fullRange_.normalizedDifferenceAtLag(first - 1);
        double current = fullRange_.normalizedDifferenceAtLag(first);
        for (std::size_t lag = first; lag <= last; ++lag) {
            const double a = previous;
            const double b = current;
            const double c = fullRange_.normalizedDifferenceAtLag(lag + 1);
            // Advance before either continue; all qualifying troughs are counted.
            previous = b;
            current = c;
'''
    assert original.count(old) == 1
    candidate = original.replace(old, new)
    header.write_text(candidate)
    (ROOT/'resolver-exact36.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), candidate.splitlines(True),
        fromfile='frozen/AdaptiveVoiceTracker.h', tofile='candidate/AdaptiveVoiceTracker.h')))

    probe = PROBE.read_text()
    (ROOT/'adaptive_voice_tracker_probe.original.cpp').write_text(probe)
    # Reuse the existing fixture generator and the root's exhaustive named-field
    # serializer. The latter emits exact semantic bytes here, never padding/hash.
    worker = WORKER.read_text()
    serializer = worker[worker.index('struct Hash {'):worker.index('\nvoid require(bool condition')]
    start = serializer.index('struct Hash {')
    end = serializer.index('\n#define H(field)')
    serializer = serializer[:start] + '''struct Hash {
    unsigned char bytes[2048]{};
    std::size_t used = 0;
    template<class T> void add(const T& x) {
        if (used + sizeof(T) > sizeof(bytes)) std::abort();
        std::memcpy(bytes + used, &x, sizeof(T)); used += sizeof(T);
    }
};
''' + serializer[end:]
    serializer = serializer.replace('std::uint64_t semanticHash(', 'void emitResult(')
    serializer = serializer.replace('    return h.value;', '    if (std::fwrite(h.bytes, 1, h.used, stdout) != h.used) std::abort();')
    probe = probe.replace('#include <vector>', '#include <vector>\n#include <cstdio>\n#include <cfenv>')
    probe = probe.replace('using Result = vox::AdaptiveVoiceResult;', 'using Result = vox::AdaptiveVoiceResult;\n' + serializer)
    probe = probe.replace('double lastSelectedHz=0,lastConfirmedHz=0,lastError=0;',
                          'double lastSelectedHz=0,lastConfirmedHz=0,lastError=0,lastMinimum=std::numeric_limits<double>::quiet_NaN();')
    probe = probe.replace('    void add(const Result& r,std::size_t n,double target) {',
                          '    void add(const Result& r,std::size_t n,double target) {\n        emitResult(r);\n        if (std::isfinite(r.yinGlobalMinimum)) lastMinimum=r.yinGlobalMinimum;')
    probe = probe.replace('transition,reacquisition};', 'transition,reacquisition,mixed};')
    probe = probe.replace('Summary run(const Fixture& fixture,std::size_t block=37) {',
                          'Summary run(const Fixture& fixture,std::size_t block=37,double confidence=.9,vox::VoiceYinSelection selection=vox::VoiceYinSelection::earliestNearGlobalMinimum) {')
    probe = probe.replace('settings.sampleRate=fixture.rate;tracker.prepare(settings);',
                          'settings.sampleRate=fixture.rate;settings.minimumYinConfidence=confidence;settings.yinSelection=selection;tracker.prepare(settings);')
    probe = probe.replace('        case Kind::noise:',
                          '        case Kind::mixed:rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;x=.8*std::sin(angle)+.2*(double(rng)/2147483648.-1.);break;\n        case Kind::noise:')
    needle = '        const auto& r=tracker.tick(filter.tick(x));'
    replacement = needle + '''
        if (r.fullRange.updated || n==0) {
            for (std::size_t lag=0;lag<=tracker.maximumYinLag()+2;++lag) {
                const double value=tracker.normalizedDifferenceAtLag(lag);
                if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::abort();
            }
        }
'''
    assert probe.count(needle) == 1
    probe = probe.replace(needle, replacement)
    probe = probe[:probe.index('int main() {')] + r'''
int main() {
    std::fenv_t saved;
    if (std::feholdexcept(&saved)!=0 || std::fesetround(FE_TONEAREST)!=0) return 2;
#if defined(__aarch64__)
    std::uint64_t original=0;
    __asm__ volatile("mrs %0,fpcr":"=r"(original));
    constexpr unsigned modes=2;
#else
    constexpr unsigned modes=1;
#endif
    unsigned cases=0, boundaries=0;
    for(unsigned fz=0;fz<modes;++fz) {
#if defined(__aarch64__)
        const auto active=(original&~((std::uint64_t(3)<<22)|(std::uint64_t(1)<<24)))|(std::uint64_t(fz)<<24);
        __asm__ volatile("msr fpcr,%0\n\tisb"::"r"(active):"memory");
#endif
        for(double rate:{8000.,44100.,48000.,96000.,192000.}) {
            for(const Fixture& fixture:std::vector<Fixture>{
                {"noise",Kind::noise,rate},
                {"quiet",Kind::sine,rate,220.,1.e-6},
                {"zero",Kind::dc,rate,220.,0.},
                {"transition",Kind::transition,rate,110.},
                {"reacquisition",Kind::reacquisition,rate,220.},
                {"harmonic",Kind::harmonic,rate,110.},
                {"endpoint-low",Kind::sine,rate,65.},
                {"endpoint-high",Kind::sine,rate,1000.}}) {
                run(fixture); ++cases;
            }
            Fixture mixed{"near-confidence-boundary",Kind::mixed,rate,220.};
            const auto base=run(mixed); ++cases;
            const double confidence=1.-base.lastMinimum;
            if(!(confidence>0.&&confidence<1.)) return 3;
            for(double value:{std::nextafter(confidence,0.),confidence,std::nextafter(confidence,1.)}) {
                run(mixed,37,value); ++cases; ++boundaries;
            }
            run(mixed,128,.9,vox::VoiceYinSelection::firstThreshold); ++cases;
            Tracker tracker; vox::AdaptiveVoiceSettings settings; settings.sampleRate=rate;tracker.prepare(settings);
            for(std::size_t n=0;n<settings.sampleRate*.04;++n) emitResult(tracker.tick(.2*std::sin(tau*220.*double(n)/rate)));
            tracker.reset(); emitResult(tracker.result());
            for(double invalid:{std::numeric_limits<double>::quiet_NaN(),17.,std::numeric_limits<double>::infinity()}) {
                emitResult(tracker.tick(.1)); emitResult(tracker.tick(invalid));
                for(std::size_t lag=0;lag<=tracker.maximumYinLag()+2;++lag) {
                    const double value=tracker.normalizedDifferenceAtLag(lag);
                    if(std::fwrite(&value,sizeof value,1,stdout)!=1)std::abort();
                }
            }
        }
#if defined(__aarch64__)
        std::uint64_t after=0;__asm__ volatile("mrs %0,fpcr":"=r"(after));
        if(after!=active) return 4;
#endif
    }
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr,%0\n\tisb"::"r"(original):"memory");
#endif
    if(std::fesetenv(&saved)!=0) return 5;
    std::fprintf(stderr,"{\"schema\":\"consumer-exact36-tracker-probe-v1\",\"cases\":%u,\"confidence_boundary_cases\":%u,\"fz_modes\":%u,\"rates\":[8000,44100,48000,96000,192000],\"result\":\"every_named_field_serialized_every_tick\",\"curve\":\"all_query_lags_0_through_maxplus2_on_each_publication_and_reset\",\"cpu_timing\":false}\n",cases,boundaries,modes);
    return std::ferror(stdout)?6:0;
}
'''
    # The test FENV wrapper changes caller policy explicitly, independently of
    # the unmodified tracker. Raw string keeps assembler escape sequences.
    probe = probe.replace('\\n\\tisb', '\\n\\tisb')
    (ROOT/'adaptive_voice_tracker_probe.exact36.cpp').write_text(probe)
    inputs = {'source14':{str(p.relative_to(FROZEN)):sha(p) for p in sorted(FROZEN.rglob('*')) if p.is_file()},
              'candidate_source14':{str(p.relative_to(ROOT/'src')):sha(p) for p in sorted((ROOT/'src').rglob('*')) if p.is_file()},
              'original_probe_sha256':sha(PROBE),'named_field_serializer_source_sha256':sha(WORKER),
              'probe_sha256':sha(ROOT/'adaptive_voice_tracker_probe.exact36.cpp'),'patch_sha256':sha(ROOT/'resolver-exact36.patch')}
    (ROOT/'source-provenance.json').write_text(json.dumps(inputs,indent=2)+'\n')

if __name__=='__main__':main()
