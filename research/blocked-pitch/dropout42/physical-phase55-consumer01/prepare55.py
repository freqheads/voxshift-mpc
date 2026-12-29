"""Source-only integrated clock revision; never invokes a compiler or renderer."""
from pathlib import Path
import difflib
import shutil

from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'physical-phase54-consumer01'
BASE_ENGINE_SHA = '24466f6ad6a448e05a4b7f61986823aef68bb1c11d60f015ea5502004318beb7'
BASE_POLICY_SHA = '06c867b920c11ad749cfb7e4d42cf9a26490cbf1e2a2f9c954f1b3a193ac5462'


def main():
    target = HERE / 'src'
    target.mkdir(parents=True, exist_ok=True)
    if (target / 'LowLatencyVoiceEngine.h').exists():
        raise FileExistsError('Fresh derivative outputs required')
    assert sha256(BASE / 'src/LowLatencyVoiceEngine.h') == BASE_ENGINE_SHA
    assert sha256(BASE / 'src/PhysicalPhaseBirth54.h') == BASE_POLICY_SHA
    original = (BASE / 'src/LowLatencyVoiceEngine.h').read_text()
    engine = original
    edits = []

    def change(before, after, count=1):
        nonlocal engine
        assert engine.count(before) == count, before[:100]
        engine = engine.replace(before, after)
        edits.append((before, after, count))

    change('#include "PhysicalPhaseBirth54.h"', '#include "PhysicalPhaseBirth55.h"')
    change('        PhysicalPhaseBirth54::Lines targetLines54{};', '''        PhysicalPhaseBirth54::Lines targetLines54{};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        unsigned targetMaximumSignificant55=0;
        bool birthReleasedEntry55=false,birthPartialRelease55=false;
#endif''')
    # Keep the54 observation ABI/flags, while requiring explicit selection of
    # this integrated source revision. Its baseline/OBS roles remain unaltered.
    marker = '// SOURCE-ONLY physical-phase54 increment to capture50 + source51.'
    change(marker, '''// SOURCE-ONLY integrated55: capture50/source51 + released53 + physical54 clocks.
#ifndef VOXSHIFT_TEST_INTEGRATED_PHASE55
#define VOXSHIFT_TEST_INTEGRATED_PHASE55 0
#endif
#ifndef VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
#define VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 0
#endif
#if VOXSHIFT_TEST_INTEGRATED_PHASE55 != 0 && VOXSHIFT_TEST_INTEGRATED_PHASE55 != 1
#error Integrated_phase55_requires_0_or_1
#endif
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 != 0 && VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 != 1
#error Integrated_phase55_observation_requires_0_or_1
#endif
#if VOXSHIFT_TEST_INTEGRATED_PHASE55 && (!VOXSHIFT_TEST_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_INTEGRATED_PHASE55)
#error Integrated_phase55_requires_physical54_clocks_and_observation
#endif
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55 && (!VOXSHIFT_TEST_PHYSICAL_PHASE54 || !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54)
#error Integrated_phase55_observation_requires_physical54_clocks_and_observation
#endif
''' + marker)
    # The current generation's actual captured/clamped target carrier owns
    # alias exclusion. Source bandwidth/support and envelope mapping stay local.
    change('                if(h*P*hz_>=rate_*.5)break;', '''#if VOXSHIFT_TEST_INTEGRATED_PHASE55
                if(h*PhysicalPhaseBirth54::playbackHz(generation.sourceHz,P,rate_)>=rate_*.5)break;
#else
                if(h*P*hz_>=rate_*.5)break;
#endif''', 2)
    change('        CyclePhasePolicy::StereoC1 nextC1{};', '''        CyclePhasePolicy::StereoC1 nextC1{};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        unsigned nextMaximumSignificant55=0;
#endif''', 2)
    marker = '                transformed[std::size_t(h)]=value;transformed[std::size_t(n-h)]=std::conj(value);\n            }'
    change(marker, marker + '''
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            // The complete accepted coefficient array is still present here.
            // A full scan is required: the64-bin observation cache is truncated.
            const double floor55=std::fmax(PhysicalPhaseBirth54::minimumMagnitude,
                nextC1.peakMagnitude[std::size_t(channel)]*PhysicalPhaseBirth54::significantSourceFraction);
            for(int h55=1;h55<=generation.maximumHarmonic;++h55)
                if(std::abs(transformed[std::size_t(h55)])>floor55)
                    nextMaximumSignificant55=std::max(nextMaximumSignificant55,unsigned(h55));
#endif''', 2)
    change('        generation.targetLines54=targetLinesScratch54_;', '''        generation.targetLines54=targetLinesScratch54_;
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        generation.targetMaximumSignificant55=nextMaximumSignificant55;
#endif''', 2)
    change('            generation.targetPhase54+generation.phaseOffset,generation.sourceLattice54,generation.valid};', '''            generation.targetPhase54+generation.phaseOffset,generation.sourceLattice54,generation.valid
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            ,generation.targetMaximumSignificant55
#endif
        };''')
    change('            generation.birth54={};', '''            generation.birth54={};
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
            generation.targetMaximumSignificant55=0;
            generation.birthReleasedEntry55=generation.birthPartialRelease55=false;
#endif''')
    change('    bool captureCycle(double P,double F)noexcept{', '''    bool captureCycle(double P,double F)noexcept{
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        // EXACT released53 condition. Partial release retains the old crossfade.
        const bool releasedEntry55=!cycleValid_&&voicedWeight_==0.;
        const bool partialRelease55=!cycleValid_&&voicedWeight_>0.;
#endif''')
    change('        generation.birth54=PhysicalPhaseBirth54::align(reference54,candidate54);', '''        generation.birth54=PhysicalPhaseBirth54::align(reference54,candidate54);
#if VOXSHIFT_OBSERVE_INTEGRATED_PHASE55
        generation.birthReleasedEntry55=releasedEntry55;
        generation.birthPartialRelease55=partialRelease55;
#endif''')
    change('            cycleValid_&&voicedWeight_>0.);', '''#if VOXSHIFT_TEST_INTEGRATED_PHASE55
            voicedWeight_>0.,true);
#else
            cycleValid_&&voicedWeight_>0.);
#endif''')
    change('        previous_=current_;current_=next;blendPosition_=0;', '''#if VOXSHIFT_TEST_INTEGRATED_PHASE55
        previous_=releasedEntry55?next:current_;current_=next;blendPosition_=0;
#else
        previous_=current_;current_=next;blendPosition_=0;
#endif''')
    restored = engine
    for before, after, count in reversed(edits):
        assert restored.count(after) == count
        restored = restored.replace(after, before)
    assert restored == original
    (target / 'LowLatencyVoiceEngine.h').write_text(engine)
    shutil.copyfile(BASE / 'src/AdaptiveVoiceTracker.h', target / 'AdaptiveVoiceTracker.h')
    (HERE / 'physical-phase55.patch').write_text(''.join(difflib.unified_diff(
        original.splitlines(True), engine.splitlines(True),
        fromfile='a/src/LowLatencyVoiceEngine.h', tofile='b/src/LowLatencyVoiceEngine.h')))
    def identity(path):
        return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)
    write_json(HERE / 'source-draft.json', dict(
        schema='voxshift-integrated-phase55-source-draft-v1',
        status='source_only_no_compilation_or_rendering',
        baseline=identity(BASE / 'src/LowLatencyVoiceEngine.h'),
        engine=identity(target / 'LowLatencyVoiceEngine.h'),
        tracker=identity(target / 'AdaptiveVoiceTracker.h'),
        policy=identity(target / 'PhysicalPhaseBirth55.h'),
        engine_patch=identity(HERE / 'physical-phase55.patch'),
        generator=identity(Path(__file__)),
        text_reversal_exact=True, edit_sites=len(edits),
        shared_pure_solver_unchanged=True, frozen54_preserved=True,
        analysis_cutoffs_preserved_hz=[80, 10000],
        source_only=True, compiler_renderer_audio_device_Git_defaults_changed=False))


if __name__ == '__main__':
    main()
