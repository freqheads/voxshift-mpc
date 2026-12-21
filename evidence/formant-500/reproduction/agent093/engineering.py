#!/usr/bin/env python3
"""F500 finalist-only metadata adaptation of the exact inherited native gates.

prepare writes explicit plugin-owned manifests and narrowly derived ABI/rate/
neutral drivers. run-family uses DSP Lab run_case, never copied process plumbing.
No baseline processor is rendered. Missing/mismatched evidence is explicit.
"""
import sys
sys.dont_write_bytecode=True
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import traceback

from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import run_case
import native75
from engineering_support import checked

HERE=Path(__file__).resolve().parent
ROOT=native75.ROOT
OLD=Path('/private/tmp')
SCRIPTS={
 'neutral':OLD/'voxshift-f400-agent089/functional_gates.py',
 'abi':OLD/'voxshift-f400-agent090/audit.py',
 'stereo':OLD/'voxshift-f400-agent091/stereo_gates.py',
 'reset':OLD/'voxshift-f400-agent092/gate.py',
 'rates':OLD/'voxshift-f400-agent093/audit.py',
 'levels':OLD/'voxshift-f400-agent094/levels_tails.py'}
REPORTS={
 'neutral':OLD/'voxshift-f400-agent089/finalists-once/summary.json',
 'abi':OLD/'voxshift-f400-agent090/finalists-once/report.json',
 'stereo':OLD/'voxshift-f400-agent091/preflight-v1/summary.json',
 'reset':OLD/'voxshift-f400-agent092/preflight-002/report.json',
 'rates':OLD/'voxshift-f400-agent093/finalists-once/report.json',
 'levels':OLD/'voxshift-f400-agent094/preflight-original-B088/summary.json'}
EXTRA_RESET=OLD/'voxshift-f400-agent092/preflight-001/report.json'

def record(path): return {'path':str(Path(path).resolve(strict=True)),'sha256':sha256(path)}

def replace(source,before,after):
    if source.count(before)!=1: raise ValueError('Inherited source anchor differs: '+before[:100])
    return source.replace(before,after)


def derived(family,source):
    """Only named roster/baseline/report plumbing changes; DSP recipes intact."""
    if family=='abi':
        source=replace(source,"    entries = dict(config['comparators'])\n    if set(entries) != {'original', 'B088'}:",
            "    entries = {}  # F500: baseline rows are reused, never rendered.\n    if set(config['comparators']) != {'original', 'B088'}:")
        source=replace(source,"'source_identity': {}, 'plugins': {}, 'attempt_policy':",
            "'source_identity': historical_abi_sources(), 'plugins': historical_abi_plugins(), 'attempt_policy':")
        source='from engineering_support import historical_abi_sources, historical_abi_plugins\n'+source
        # Keep future imports legally first in this historical module.
        source=source.replace('from __future__ import annotations\n','')
    elif family=='rates':
        source=replace(source,'    assert roles.count("original") == 1 and roles.count("B088") == 1',
            '    assert roles and all(role == "finalist" for role in roles)  # F500: historical comparators reused')
    elif family=='neutral':
        source=replace(source,"                baseline = self.capture('known-source-B088', B088, probe, mode)\n                if captured is None or baseline is None:\n                    continue\n                audio, _ = captured\n                base, _ = baseline\n                preservation = delta(base, audio)",
            "                if captured is None:\n                    continue\n                audio, _ = captured\n                preservation = historical_preservation(self, probe, mode, audio)")
        source=replace(source,"                preserved = (preservation['byte_equal'] and preservation['sample_array_equal']) if mode == 'neutral' else preservation['max_abs_error'] <= TRANSPARENT_ATOL",
            "                preserved = preservation['comparison_available'] and ((preservation['byte_equal'] and preservation['sample_array_equal']) if mode == 'neutral' else preservation['max_abs_error'] <= TRANSPARENT_ATOL)")
        source=replace(source,"                if probe != 'silence' and offset is not None:",
            "                if False:  # F500: old B088 waveforms disposed; no invented comparison metrics.")
        source=replace(source,"        baseline_calibration = runner.calibrate('known-source-B088', B088)",
            "        baseline_calibration = historical_calibration()")
        source='from engineering_support import historical_preservation, historical_calibration\n'+source
    else: raise ValueError('Only three explicitly named metadata adaptations')
    return source


def baseline_identity(family,report,label):
    if family=='neutral':
        if label=='B088': return report['provenance']['known_source_B088']['sha256']
        # Neutral recipe's comparator is B088; original is covered in other gates.
        return None
    if family=='abi': return report['source_identity'][label]['binary_sha256']
    if family=='stereo': return report['processor_identity_before'][label]['binary_sha256']
    if family=='reset': return report['processors'][label]['identity']['binary_sha256']
    if family=='rates': return next(x['sha256'] for x in report['binaries'] if x['id']==label)
    return report['processors'][label]['identity']['binary_sha256']


def bind_baselines(comparators, reports=None):
    """Require exact current binary hashes; preserve strict prior failures.

    The historical original reset campaign was interrupted after two captures;
    retain that explicit incomplete baseline rather than rerender it. Finalist
    reset captures are independent and may execute, but global coverage is false.
    """
    reports=REPORTS if reports is None else reports
    families={}
    for family,path in reports.items():
        report=json.loads(Path(path).read_text())
        identities={}
        for label in ('original','B088'):
            if family=='neutral' and label=='original': continue
            data=report
            source_path=path
            if family=='reset' and label=='original':
                source_path=EXTRA_RESET;data=json.loads(source_path.read_text())
            actual=baseline_identity(family,data,label)
            if actual!=comparators[label]['binary_sha256']:
                raise ValueError('Historical comparator binary mismatch: '+family+'/'+label)
            checked({'path':comparators[label]['binary'],'sha256':actual})
            identities[label]={'binary_sha256':actual,'report':record(source_path),
                               'complete':not(family=='reset' and label=='original')}
        families[family]={'report':record(path),'processors':identities,
                          'prior_failures_retained':True,
                          'baseline_capture_count':0}
    return {'schema':'voxshift-f500-inherited-baselines-v1','families':families,
            'original_reset_incomplete':True,'all_historical_baselines_complete':False,
            'new_comparator_captures':0}


def prepare(args):
    sealed,runtime,records=native75.preflight(args)
    comparators=sealed['comparators']
    if set(comparators)!={'original','B088'}: raise ValueError('Require both exact historical comparator identities')
    bindings=bind_baselines(comparators)
    args.output.mkdir(parents=True,exist_ok=False)
    binding_path=args.output/'baselines.json';write_json(binding_path,bindings)
    commands={}
    source_proof={}
    common=[{'id':c['candidate_id'],'role':'finalist','binary':c['binary'],
             'binary_sha256':c['binary_sha256'],'source_sha256':c['source_sha256']} for c in sealed['candidates']]
    for family,script in SCRIPTS.items():
        script=script.resolve(strict=True)
        path=script
        source_proof[family]={'original':record(script),'recipe_change':False,'threshold_change':False}
        if family in ('neutral','abi','rates'):
            folder=args.output/'drivers'/family;folder.mkdir(parents=True)
            path=folder/script.name
            path.write_text(derived(family,script.read_text()))
            source_proof[family]['derived']=record(path)
            for filename in {'abi':['PLAN.md'],'rates':['native_worker.py','predeclared-protocol.json']}.get(family,[]):
                shutil.copy2(script.with_name(filename),folder/filename)
            shutil.copy2(HERE/'engineering_support.py',folder/'engineering_support.py')
        manifest=args.output/(family+'-manifest.json')
        output=args.output/(family+'-results')
        command=[sys.executable,'-B',str(path)]
        if family=='neutral':
            for candidate in sealed['candidates']:
                command+=['--candidate',candidate['candidate_id']+'='+candidate['binary'],
                          '--expected-sha',candidate['candidate_id']+'='+candidate['binary_sha256']]
        elif family=='abi':
            write_json(manifest,{'comparators':comparators,'candidates':sealed['candidates'],
                'frozen_seal':{'path':str(args.seal),'sha256':args.seal_sha},
                'compiler_attestation':sealed['compiler_attestation'],
                'metadata_adapter_amendment':record(HERE/'engineering.py')})
            command+=['--manifest',str(manifest)]
        elif family=='stereo':
            targets=[]
            for c in sealed['candidates']:
                build=json.loads(checked(c['build_provenance']).read_text())
                targets.append({'label':c['candidate_id'],'binary':c['binary'],
                    'source_project':build['build_argv'][0],'source_archive':c['source_archive']['path'],
                    'build_identity':c['build_provenance']['path']})
            write_json(manifest,{'targets':targets});command+=['--targets',str(manifest)]
        elif family=='rates':
            write_json(manifest,{'binaries':[{'id':c['id'],'role':'finalist','path':c['binary'],
                          'sha256':c['binary_sha256']} for c in common]});command+=['--manifest',str(manifest)]
        else:
            write_json(manifest,{'processors':common});command+=['--manifest',str(manifest)]
        command+=['--output',str(output)]
        commands[family]={'command':command,'output':str(output),'baseline_renders':0,'finalist_only':True}
    tracked=[*records,record(HERE/'engineering.py'),record(HERE/'engineering_support.py'),record(binding_path),
             *[record(p) for p in args.output.rglob('*') if p.is_file()]]
    for candidate in comparators.values():
        tracked.extend([{'path':candidate['binary'],'sha256':candidate['binary_sha256']},
                        candidate['build_provenance']])
        tracked.extend({'path':p,'sha256':h} for p,h in candidate['source_sha256'].items())
    for row in source_proof.values():tracked.append(row['original'])
    for path in (OLD/'voxshift-f400-agent092/PLAN.md',OLD/'voxshift-f400-agent094/PLAN.md',
                 OLD/'voxshift-f400-agent094/PREDECLARATION.json',
                 OLD/'voxshift-formant-400/comparison/candidate_host.py',
                 OLD/'voxshift-formant-400/mpc-skin/tests/test_concept_ui.py',
                 OLD/'voxshift-formant-400/tests/fixtures/voxshift-0.1.0-state.json'):
        tracked.append(record(path))
    for family in bindings['families'].values():
        tracked.append(family['report'])
        tracked.extend(r['report'] for r in family['processors'].values())
    plan={'schema':'voxshift-f500-finalist-only-engineering-v1','status':'prepared_no_native_capture',
          'commands':commands,'source_proof':source_proof,'tracked_files':tracked,
          'baselines':record(binding_path),'baseline_limitations':bindings,
          'all_requested_functional_properties_pass':False}
    write_json(args.output/'engineering-plan.json',plan)
    return plan


def run_family(plan_path,family):
    """Execute one exact named native gate once through DSP Lab's owned runner."""
    plan=json.loads(Path(plan_path).read_text())
    for row in plan['tracked_files']: checked(row)
    item=plan['commands'][family]
    output=Path(item['output'])
    if output.exists():raise FileExistsError('Engineering output must be new; no retry')
    state_path=Path(plan_path).with_name(family+'-execution.json')
    if state_path.exists():raise FileExistsError('Engineering family was already attempted')
    state={'family':family,'status':'running','command':item['command'],'baseline_renders':0,
           'plan':record(plan_path),'all_requested_functional_properties_pass':False}
    write_json(state_path,state)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',
        VOXSHIFT_F500_BASELINE_BINDINGS=plan['baselines']['path'],
        VOXSHIFT_F500_BASELINE_BINDINGS_SHA256=plan['baselines']['sha256'])
    try:
        result=run_case(item['command'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        state.update(status='completed_with_gate_result',returncode=result.returncode,
            stdout=result.stdout.decode(errors='replace'),stderr=result.stderr.decode(errors='replace'))
        # Exit2 is a preserved inherited strict failure, never success by ancestry.
        state['gate_process_succeeded']=result.returncode==0
        for row in plan['tracked_files']:checked(row)
        state['frozen_artifacts_unchanged']=True
    except BaseException as error:
        state.update(status='failed_no_retry',error=str(error),traceback=traceback.format_exc())
        write_json(state_path,state);raise
    write_json(state_path,state)
    return state


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    prep=sub.add_parser('prepare')
    for key in ('seal','runtime-record','output'):prep.add_argument('--'+key,type=Path,required=True)
    prep.add_argument('--seal-sha',required=True)
    run=sub.add_parser('run-family');run.add_argument('--plan',type=Path,required=True)
    run.add_argument('--family',choices=tuple(SCRIPTS),required=True)
    args=parser.parse_args()
    if args.action=='prepare':prepare(args)
    else:run_family(args.plan,args.family)

if __name__=='__main__':main()
