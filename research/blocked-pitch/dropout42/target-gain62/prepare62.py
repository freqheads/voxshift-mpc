"""Freeze a tiny current2cd target-only unity source/observer proposal.

Source/JSON only: reuse existing pinned source/runtime/fixture proofs without
copying large SDK or runtime snapshots. No compile, decode, render or key read.
"""
from pathlib import Path
import argparse,difflib,importlib.util,json,sys
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
LIVE=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
BASE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
BASE_PLAN=ROOT/'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
PLAN_SHA='7c551aa25c1ee0e006f41219210adda676c8754b538a8a59ad40abdd1fab3bc6'
ALLOWED=[stem+'_'+channel for stem in ('periodic','wet','output') for channel in ('l','r')]


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def once(text,old,new):
    if text.count(old)!=1:raise ValueError('One exact maintained source site required: '+old[:90])
    return text.replace(old,new,1)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use -I -B')
    if sha256(LIVE)!=BASE_SHA or sha256(BASE_PLAN)!=PLAN_SHA:raise ValueError('Exact current2cd/completed60 bindings required')
    plan=json.loads(BASE_PLAN.read_text());prior=load(HERE.parent/'prediction60/prepare60.py','target62_source60_guard')
    guard=prior.GUARD.replace('VOXSHIFT_TEST_INNOVATION_PREDICTOR','VOXSHIFT_TEST_TARGET_GAIN')
    guard=guard.replace('> 2','> 1').replace('requires_0_1_or2','requires_0_or1')
    guard=guard.replace('Innovation_predictor','Target_gain').replace('Diagnostic output-only source predictor','Diagnostic target-only unity applied gain')
    original=LIVE.read_text();candidate=once(original,'// Optional exact reuse of bit-identical pure control-ratio calculations.\n',
        guard+'// Optional exact reuse of bit-identical pure control-ratio calculations.\n')
    candidate=once(candidate,'            double periodic=voicedWeight_*state.modelGain*outModel,innovation=input[channel]-predicted;',
'''#if VOXSHIFT_TEST_TARGET_GAIN == 1
            double periodic=voicedWeight_*outModel,innovation=input[channel]-predicted;
#else
            double periodic=voicedWeight_*state.modelGain*outModel,innovation=input[channel]-predicted;
#endif''')
    if candidate.count('const double predicted=voicedWeight_*state.modelGain*inModel;')!=1:
        raise ValueError('The literal source predictor must remain unique and unchanged')
    observer=load(HERE/'observer62.py','target62_observer')
    probe=observer.build((HERE.parent/'transient57/observer57.cpp').read_text())
    (HERE/'src').mkdir(exist_ok=True);(HERE/'src/LowLatencyVoiceEngine.h').write_text(candidate)
    (HERE/'observer62.cpp').write_text(probe)
    (HERE/'target-only-unity.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),
        fromfile='literal2cd/LowLatencyVoiceEngine.h',tofile='target-only-unity/LowLatencyVoiceEngine.h')))
    out=args.output.resolve();own=ROOT/'evidence/blocked-pitch/dropout42'
    if not out.is_relative_to(own) or out.exists():raise ValueError('Fresh owned source plan required')
    out.mkdir();record=dict(schema='voxshift-target-only-unity62-source-plan-v1',status='prepared_not_compiled_rendered_or_audio_read',
        recipe=ident(__file__),baseline=ident(LIVE),candidate=ident(HERE/'src/LowLatencyVoiceEngine.h'),
        observer=ident(HERE/'observer62.cpp'),observer_generator=ident(HERE/'observer62.py'),
        inherited_observer60=ident(HERE.parent/'prediction60/observer60.py'),inherited_guard60=ident(HERE.parent/'prediction60/prepare60.py'),
        contract=ident(HERE/'CONTRACT.md'),patch=ident(HERE/'target-only-unity.patch'),
        existing_source_proof=ident(BASE_PLAN),runtime_source_commit=plan['runtime_source_commit'],tools=plan['tools'],
        source_snapshot=plan['source_snapshot'],baseline_inventory=plan['baseline_inventory'],include=plan['include'],header_inventory=plan['header_inventory'],
        flags=plan['flags'],compiler=plan['compiler'],compiler_system_include=plan['compiler_system_include'],
        base_sdk=plan['base_sdk'],support_inventory=plan['support_inventory'],
        columns=plan['columns'],allowed_old169_fields=ALLOWED,
        exact_old163_fields=[name for name in plan['columns'] if name not in ALLOWED],
        must_be_exact=['innovation_l','innovation_r','model_gain_l','model_gain_r','h56_correlation_l','h56_reference_l','h56_correlation_r','h56_reference_r'],
        selector=dict(macro='VOXSHIFT_TEST_TARGET_GAIN',default=0,values={'0':'literal W*g*outModel','1':'W*outModel'}),
        predictor='Literal W*g*inModel in both roles; all calculated gain recurrence state exact',
        sidecar=dict(suffix='.targetgain62',fields=observer.FIELDS,columns=5,prediction_original_used_exact_both_roles=True),
        metadata_additions=['target_gain_selector','predictor_sidecar_columns'],
        proposed_execution=dict(status='UNRELEASED_NO_EXECUTOR_RUN',roles=['literal2cd','targetOnlyUnity'],FP='production',
            fixtures=plan['fixtures'],primary_TRACE=[0,1],primary_captures=8,builds=4,
            synthetic=plan['synthetic'],synthetic_TRACE=[1],synthetic_captures=4,
            contract_controls=plan['contract_controls'],contract_TRACE=[0],contract_captures=6,
            total_captures=18,outer_seconds=300,
            required='Actual engine Float captures and exact invariants; do not substitute an offline sum of exported components',
            shared='Existing DSP Lab Float transport/workspace/process/provenance; existing60 source/fixture/control proofs; no new ABI host or framework'),
        execution_held_for_root_release_and_component_feedback=True,no_release_candidate=True,no_keys=True,no_device_action=True)
    write_json(out/'plan.json',record);print(json.dumps(ident(out/'plan.json')))


if __name__=='__main__':main()
