"""Text-only current2cd birth-C1 experiment; never compiles or renders."""
from pathlib import Path
import difflib,hashlib,json,sys
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
LIVE=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
BASE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
MACRO='VOXSHIFT_TEST_BIRTH_C1_PHASE61'
GUARD=r'''// Isolated target-offset-only birth diagnostic. Normal settings remain false.
#ifndef VOXSHIFT_TEST_BIRTH_C1_PHASE61
#define VOXSHIFT_TEST_BIRTH_C1_PHASE61 0
#endif
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 0 && VOXSHIFT_TEST_BIRTH_C1_PHASE61 != 1
#error Birth_C1_phase61_requires_explicit0_or1
#endif
#define VOXSHIFT_BIRTH_C1_PHASE61_OBSERVER_SCHEMA 1
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
#if !defined(VOXSHIFT_REALTIME_TEST_ACCESS) || VOXSHIFT_REALTIME_TEST_ACCESS != 1
#error Birth_C1_phase61_requires_explicit_test_access
#endif
#if VOXSHIFT_RUNTIME_PROFILE != 3 || VOXSHIFT_RESEARCH_PITCH_BACKEND != 6 || VOXSHIFT_HYBRID_ANALYSIS_WORKER || \
    !defined(VOXSHIFT_STUDIO_RENDERER) || VOXSHIFT_STUDIO_RENDERER || \
    !defined(VOXSHIFT_GUIDED_STEREO_RENDERER) || VOXSHIFT_GUIDED_STEREO_RENDERER || \
    !defined(VOXSHIFT_RESEARCH_PAIRED_REAL_FFT) || VOXSHIFT_RESEARCH_PAIRED_REAL_FFT != 1 || \
    !VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP
#error Birth_C1_phase61_requires_common_rolling_profile3_backend6_paired1_heap1_nohybrid
#endif
#if (defined(VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) && VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC) || \
    (defined(VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS) && VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS)
#error Birth_C1_phase61_requires_ordinary_tables_and_generation_reads
#endif
#endif

'''
OBSERVATION=r'''#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
    // Test-only detached evidence; no shadow predictor or additional DSP clock.
    struct BirthC1Phase61Observation {
        std::uint64_t sample=0,generation=0;
        bool attempted=false,accepted=false,fullyReleased=false,partialRelease=false;
        bool referenceExamined=false,referenceRequested=false,referenceAvailable=false;
        bool alignmentAttempted=false;
        double priorVoicedWeight=0.,referenceWeight=0.,seedOffset=0.,appliedOffset=0.;
        CyclePhasePolicy::StereoC1 reference{},candidate{};
        CyclePhasePolicy::Alignment alignment{};
    };
    BirthC1Phase61Observation birthC1Phase61_{};
#endif
'''

def ident(p):
    p=Path(p).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)

def build(original):
    if hashlib.sha256(original.encode()).hexdigest()!=BASE:raise ValueError('Exact current2cd required')
    text=original;edits=[]
    def change(old,new,count=1):
        nonlocal text
        if text.count(old)!=count:raise ValueError('Unexpected maintained source anchor: '+old[:100])
        text=text.replace(old,new);edits.append((old,new,count))
    change('// Optional exact reuse of bit-identical pure control-ratio calculations.\n',GUARD+'// Optional exact reuse of bit-identical pure control-ratio calculations.\n')
    change('    static constexpr int Delay=0,Size=2048,MaximumSize=int(CycleTransformPolicy::maximumSize),',OBSERVATION+'    static constexpr int Delay=0,Size=2048,MaximumSize=int(CycleTransformPolicy::maximumSize),')
    change('        const bool fullyReleasedEntry=!cycleValid_&&voicedWeight_==0.;',
'''        const bool fullyReleasedEntry=!cycleValid_&&voicedWeight_==0.;
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        birthC1Phase61_={};birthC1Phase61_.sample=clock_;birthC1Phase61_.attempted=true;
        birthC1Phase61_.fullyReleased=fullyReleasedEntry;
        birthC1Phase61_.partialRelease=!cycleValid_&&voicedWeight_>0.;
        birthC1Phase61_.priorVoicedWeight=voicedWeight_;
#endif''')
    old='''        if(settings_.stabilizeTargetPhase&&!residualPhaseEnabled()&&cycleValid_){
            const auto& old=generations_[std::size_t(previous_)];
            const auto& now=generations_[std::size_t(current_)];
            // Last audible blend weight, before reusing the inactive storage.
            const double oldWeight=std::min(1.,double(blendPosition_)/blendLength_);
            haveOldAudible=CyclePhasePolicy::audible({old.targetC1,old.targetPhaseOffset,old.valid},
                {now.targetC1,now.targetPhaseOffset,now.valid},oldWeight,oldAudible);
        }'''
    change(old,'''#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        birthC1Phase61_.referenceExamined=true;
        birthC1Phase61_.referenceRequested=voicedWeight_>0.;
        birthC1Phase61_.referenceWeight=blendWeight();
        if(voicedWeight_>0.){
            const auto& old=generations_[std::size_t(previous_)];
            const auto& now=generations_[std::size_t(current_)];
            // Would-be old render on THIS tick, before inactive-slot overwrite.
            // The common global h1 carrier cancels; offsets enter exactly once.
            haveOldAudible=CyclePhasePolicy::audible({old.targetC1,old.targetPhaseOffset,old.valid},
                {now.targetC1,now.targetPhaseOffset,now.valid},blendWeight(),oldAudible);
        }
        birthC1Phase61_.referenceAvailable=haveOldAudible;
        birthC1Phase61_.reference=oldAudible;
#else
'''+old+'''
#endif''')
    change('        if(settings_.stabilizeTargetPhase&&!residualPhaseEnabled()&&haveOldAudible){\n            const auto alignment=CyclePhasePolicy::align(oldAudible,generation.targetC1);',
'''#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        birthC1Phase61_.candidate=generation.targetC1;
        birthC1Phase61_.seedOffset=generation.phaseOffset;
        if(haveOldAudible){
#else
        if(settings_.stabilizeTargetPhase&&!residualPhaseEnabled()&&haveOldAudible){
#endif
            const auto alignment=CyclePhasePolicy::align(oldAudible,generation.targetC1);
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
            birthC1Phase61_.alignmentAttempted=true;birthC1Phase61_.alignment=alignment;
#endif''')
    change('        generation.valid=true;generation.id=++nextGeneration_;',
'''        generation.valid=true;generation.id=++nextGeneration_;
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        birthC1Phase61_.accepted=true;birthC1Phase61_.generation=generation.id;
        birthC1Phase61_.appliedOffset=generation.targetPhaseOffset;
#endif''')
    old='        const double offset=target&&settings_.stabilizeTargetPhase?generation.targetPhaseOffset:generation.phaseOffset;'
    change(old,'''#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        const double offset=target?generation.targetPhaseOffset:generation.phaseOffset;
#else
'''+old+'''
#endif''',2)
    change('    void prepare(float sampleRate,const RealtimeSettings& settings={}){',
'''    void prepare(float sampleRate,const RealtimeSettings& settings={}){
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        if(settings.stabilizeTargetPhase||settings.scaleSourcePhaseResiduals)
            throw std::invalid_argument("Birth C1 phase61 requires both existing phase settings false");
#endif''')
    change('    void reset(const Controls& controls=Controls{})noexcept{',
'''    void reset(const Controls& controls=Controls{})noexcept{
#if VOXSHIFT_TEST_BIRTH_C1_PHASE61
        birthC1Phase61_={};
#endif''')
    restored=text
    for old,new,count in reversed(edits):
        if restored.count(new)!=count:raise ValueError('Exact reverse anchor changed')
        restored=restored.replace(new,old)
    if restored!=original:raise ValueError('Exact source reversal failed')
    return text,len(edits)

def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use-I-B')
    original=LIVE.read_text();candidate,sites=build(original);(HERE/'src').mkdir(exist_ok=True)
    target=HERE/'src/LowLatencyVoiceEngine.h';target.write_text(candidate)
    (HERE/'birth-c1-phase61.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile='literal2cd/LowLatencyVoiceEngine.h',tofile='birth-c1-phase61/LowLatencyVoiceEngine.h')))
    plan=dict(schema='voxshift-birth-c1-phase61-source-v1',status='source_only_no_compile_render_audio_or_promotion',baseline=ident(LIVE),candidate=ident(target),generator=ident(__file__),patch=ident(HERE/'birth-c1-phase61.patch'),
        maintained_policy=ident(ROOT/'plugins/VoxShift/src/CyclePhasePolicy.h'),contract=ident(HERE/'CONTRACT.md'),control_plan=ident(HERE/'CONTROL_PLAN.md'),macro=MACRO,default=0,policies={'0':'literal maintained path','1':'birth-only common-h1 target offset'},text_reversal_exact=True,edit_sites=sites,
        old_reference='Would-be current-tick blendWeight after global advance before storage reuse; W>0 includes partial release; W0 has no old anchor',
        target_only=True,new_solver=False,new_shared_dependency=False,new_generation_clock=False,new_capture_basis=False,new_gain_or_voicing_law=False,new_capture_scheduling=False,
        observer=dict(schema=1,available_only_when_active=True,private_field='birthC1Phase61_',alignment_status_valid_only_if_alignmentAttempted=True,preoverwrite_C1_reference=True,no_preinverse_full_coefficient_hook=True),
        unchanged=['analysis70-15k','current original selector/admission','released56 exact predicate and previous rule','source/target table bytes and geometry','all source reads and inModel','gain and voicing trajectories when safety remains unchanged','global clocks and capture/retune schedule','original predictor/innovation','Float/output chain','zero queue'],
        expected_changes=['new target offset and target reads','outModel and periodic/wet/output','phase alignment counters and detached test metadata'],
        separate_lifecycle_issue='Partial !cycleValid capture can bypass canReplace; no schedule fix included; actual04/06 interruption unproved',
        source_preparation_only=True,execution_requires_reviewed_executor_and_parent_instruction=True)
    write_json(HERE/'source-plan.json',plan);print(json.dumps(ident(HERE/'source-plan.json')))
if __name__=='__main__':main()
