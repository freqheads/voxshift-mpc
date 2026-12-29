"""Prepare isolated physical-phase54 source, without invoking consumer code."""
from pathlib import Path
import difflib
import shutil

from dsp_lab.provenance import sha256, toolchain, write_json

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
BASE=HERE.parent/'source-clock51-consumer01/src'
BASE_SHA='3a44f5c2f31a4b2fb76e678a8e12e7cac196a7532ec00f98e55340edfdac4ae9'
TRACKER_SHA='244125e1278c1d916da1e2d544dd45f7021685f03510f5197ef568bb3a747b1d'
DSP_ROOT=Path('/private/tmp/voxshift-physical-phase54-dsp-lab-source01')
DSP_HEADER=DSP_ROOT/'src/dsp_lab/include/dsp_lab/runtime_harmonic_phase_alignment.hpp'
GUARD='''// SOURCE-ONLY physical-phase54 increment to capture50 + source51.
#ifndef VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
#define VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 0
#endif
#ifndef VOXSHIFT_TEST_PHYSICAL_PHASE54
#define VOXSHIFT_TEST_PHYSICAL_PHASE54 0
#endif
#if (VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 != 0 && VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 != 1) || (VOXSHIFT_TEST_PHYSICAL_PHASE54 != 0 && VOXSHIFT_TEST_PHYSICAL_PHASE54 != 1)
#error Physical_phase54_flags_require_0_or_1
#endif
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_TEST_PHYSICAL_PHASE54
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || !VOXSHIFT_REALTIME_TEST_ACCESS || !VOXSHIFT_TEST_APPLIED_PITCH48
#error Physical_phase54_requires_explicit_test_access_and_applied48_views
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER
#error Physical_phase54_requires_profile3_backend6_without_hybrid
#endif
#if !VOXSHIFT_TEST_CAPTURE_REPRESENTATION50 || !VOXSHIFT_TEST_SOURCE_CLOCK51
#error Physical_phase54_requires_capture50_and_source51
#endif
#if VOXSHIFT_TEST_TARGET_CLOCK49 || VOXSHIFT_TEST_FRESH_ENTRY52 || VOXSHIFT_TEST_RELEASED_ENTRY53 || VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54
#error Physical_phase54_is_separate_from_other_clock_entry_and_source_oracles
#endif
#include "PhysicalPhaseBirth54.h"
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54 && !VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
#error Physical_phase54_requires_its_actual_coefficient_observation_cache
#endif

'''


def identity(path):
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    output=HERE/'src/LowLatencyVoiceEngine.h'
    if output.exists():raise FileExistsError('Fresh source outputs required')
    if sha256(BASE/'LowLatencyVoiceEngine.h')!=BASE_SHA or sha256(BASE/'AdaptiveVoiceTracker.h')!=TRACKER_SHA:
        raise ValueError('Frozen50+51 source changed')
    original=(BASE/'LowLatencyVoiceEngine.h').read_text();text=original;edits=[]
    def change(before,after,count=1):
        nonlocal text
        if text.count(before)!=count:raise ValueError('Exact source site required: '+before[:90])
        text=text.replace(before,after);edits.append(dict(before=before,after=after,count=count))
    marker='// Read-only test instrumentation is present in both derivative roles.'
    change(marker,GUARD+marker)
    marker='#if VOXSHIFT_TEST_SOURCE_CLOCK51 && (VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)\n#error Source_clock51_requires_certified_periodic0_and_settled_generation_reads0\n#endif\n'
    change(marker,marker+'''#if (VOXSHIFT_OBSERVE_PHYSICAL_PHASE54 || VOXSHIFT_TEST_PHYSICAL_PHASE54) && (VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC || VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Physical_phase54_requires_ordinary_periodic_storage_and_generation_reads
#endif
''')
    marker='        CyclePhasePolicy::StereoC1 sourceC1{},targetC1{};'
    change(marker,'''#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        // Actual target coefficients retain CycleTransformPolicy::commonSize=2048 scale.
        PhysicalPhaseBirth54::Lines targetLines54{};
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        double targetPhase54=0.;
        std::array<double,2> sourcePeak54{};
        unsigned sourceLattice54=0;
        PhysicalPhaseBirth54::Alignment birth54{};
#endif
'''+marker)
    marker='    Spectrum scratch_{};'
    change(marker,'''#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
    PhysicalPhaseBirth54::Lines targetLinesScratch54_{};
#endif
'''+marker)
    marker='            auto& model=generation.channel[std::size_t(channel)];\n            auto& target=channel==0?wideScratch_:pairedWideScratch_;'
    change(marker,'''            auto& model=generation.channel[std::size_t(channel)];
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
            targetLinesScratch54_[std::size_t(channel)].fill(Complex{});
#endif
            auto& target=channel==0?wideScratch_:pairedWideScratch_;''')
    marker='''        Complex* transformed=adaptive?wideScratch_.data():scratch_.data();
        for(int channel=0;channel<2;++channel){
            auto& model=generation.channel[std::size_t(channel)];'''
    change(marker,marker+'''
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
            targetLinesScratch54_[std::size_t(channel)].fill(Complex{});
#endif''')
    marker='                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;\n                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;'
    change(marker,'''                if(!std::isfinite(value.real())||!std::isfinite(value.imag()))return false;
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
                if(h<=int(PhysicalPhaseBirth54::maximumHarmonic))
                    targetLinesScratch54_[std::size_t(channel)][std::size_t(h)]=value;
#endif
                if(h==1)nextC1.coefficient[std::size_t(channel)]=value;''',2)
    marker='        generation.targetC1=nextC1;'
    change(marker,marker+'''
#if VOXSHIFT_OBSERVE_PHYSICAL_PHASE54
        generation.targetLines54=targetLinesScratch54_;
#endif''',2)
    marker='    bool captureCycle(double P,double F)noexcept{'
    change(marker,'''#if VOXSHIFT_TEST_PHYSICAL_PHASE54
    PhysicalPhaseBirth54::View physicalView54(const Generation& generation)const noexcept{
        return {&generation.targetLines54,generation.targetC1.peakMagnitude,generation.sourceHz,
            generation.targetPhase54+generation.phaseOffset,generation.sourceLattice54,generation.valid};
    }
#endif
'''+marker)
    marker='        CyclePhasePolicy::StereoC1 oldAudible{};'
    change(marker,'''#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        // Snapshot the old physical partials BEFORE tentative reuse destroys a slot.
        // blendWeight() is this tick's would-be old render weight, after clocks advanced.
        const auto reference54=PhysicalPhaseBirth54::reference(
            physicalView54(generations_[std::size_t(previous_)]),
            physicalView54(generations_[std::size_t(current_)]),blendWeight(),captureHz50,P,rate_,
            cycleValid_&&voicedWeight_>0.);
#endif
'''+marker)
    marker='            model.magnitudeFloor=peak*SignificantAmplitude;model.significantCount=0;'
    change(marker,'''#if VOXSHIFT_TEST_PHYSICAL_PHASE54
            generation.sourcePeak54[std::size_t(channel)]=peak;
#endif
'''+marker)
    marker='''#if VOXSHIFT_TEST_SOURCE_CLOCK51
        // All construction/acceptance work succeeded. This tick's global input'''
    change(marker,'''#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        // All original target construction accepted. No clock seed or alignment on failure.
        generation.sourceLattice54=PhysicalPhaseBirth54::sourceLattice(
            {generation.channel[0].spectrum.data(),generation.channel[1].spectrum.data()},
            generation.sourcePeak54,generation.maximumHarmonic);
        generation.targetPhase54=outputPhase_;
        auto candidate54=physicalView54(generation);candidate54.valid=true;
        generation.birth54=PhysicalPhaseBirth54::align(reference54,candidate54);
        if(generation.birth54.qualified())
            generation.targetPhase54=wrapPhase(generation.targetPhase54+generation.birth54.deltaCoordinate);
#endif
'''+marker)
    marker='''            generation.valid=false;
#if VOXSHIFT_TEST_SOURCE_CLOCK51'''
    change(marker,'''            generation.valid=false;
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
            generation.targetPhase54=0.;generation.sourceLattice54=0;generation.sourcePeak54.fill(0.);
            generation.birth54={};
#endif
#if VOXSHIFT_TEST_SOURCE_CLOCK51''')
    marker='''            generation.sourcePhase51=wrapPhase(generation.sourcePhase51+generation.sourceHz/rate_);
#endif
        lastGuidance_.sampleIndex'''
    change(marker,'''            generation.sourcePhase51=wrapPhase(generation.sourcePhase51+generation.sourceHz/rate_);
#endif
#if VOXSHIFT_TEST_PHYSICAL_PHASE54
        for(auto& generation:generations_)if(generation.valid)
            generation.targetPhase54=wrapPhase(generation.targetPhase54+std::min(.45,P*generation.sourceHz/rate_));
#endif
        lastGuidance_.sampleIndex''')
    marker='''#else
            const double newTarget=readTables?tableSample(current,channel,outputPhase_,true):0.,
                oldTarget=readTables?tableSample(previous,channel,outputPhase_,true):0.;
#endif'''
    change(marker,'''#elif VOXSHIFT_TEST_PHYSICAL_PHASE54
            const double newTarget=readTables?tableSample(current,channel,current.targetPhase54,true):0.,
                oldTarget=readTables?tableSample(previous,channel,previous.targetPhase54,true):0.;
'''+marker)
    # No C++ selection is performed: exact textual reversal audits the codemod.
    restored=text
    for e in reversed(edits):
        if restored.count(e['after'])!=e['count']:raise ValueError('Reversal site mismatch')
        restored=restored.replace(e['after'],e['before'])
    if restored!=original:raise ValueError('Unexpected source modification')
    output.write_text(text);shutil.copyfile(BASE/'AdaptiveVoiceTracker.h',HERE/'src/AdaptiveVoiceTracker.h')
    patch=HERE/'physical-phase54.patch'
    patch.write_text(''.join(difflib.unified_diff(original.splitlines(keepends=True),text.splitlines(keepends=True),
        fromfile='a/src/LowLatencyVoiceEngine.h',tofile='b/src/LowLatencyVoiceEngine.h')))
    write_json(HERE/'source-draft.json',dict(schema='voxshift-physical-phase54-source-draft-v1',
        status='source_only_not_preprocessed_compiled_or_rendered',generator=identity(Path(__file__)),
        baseline=identity(BASE/'LowLatencyVoiceEngine.h'),engine=identity(output),patch=identity(patch),
        policy=identity(HERE/'src/PhysicalPhaseBirth54.h'),shared_header=identity(DSP_HEADER),
        shared_source_root=str(DSP_ROOT),shared_pin_unchanged=True,tools=toolchain(),
        text_reversal_exact=True,edit_sites=len(edits),no_audio_or_device=True))
    print(sha256(output),sha256(patch))


if __name__=='__main__':main()
