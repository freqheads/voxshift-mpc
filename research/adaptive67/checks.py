"""Exact aggregate-evidence cache qualification, using DSP Lab processes/workspaces.

Preparation freezes inputs only. Execution requires the reviewed plan hash.
No generic compiler, process, byte-comparison or audio transport is copied here.
"""
from pathlib import Path
import argparse
import json
import platform
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.cpp import compare_programs
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import stereo, time_axis
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[2]
OWN = ROOT / 'evidence/adaptive67'
ANCESTRY = ROOT / 'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
BASE = ROOT / 'evidence/blocked-pitch/dropout42/evidence-cache66-natural-plan01/freeze/source'
CURRENT = ROOT / 'plugins/VoxShift/src'
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
MACRO = 'VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE'
PROBES = ['tests/evidence_aggregate_cache_probe.cpp', 'tests/agreement_cents_memo_probe.cpp',
          'tests/evidence_aggregate_cache_engine_probe.cpp', 'tests/hybrid_engine_probe.cpp']


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def synthetic():
    n = np.arange(16384)
    t = time_axis(44100, len(n))
    hz = np.where(n < 4096, 220., np.where(n < 8192, 110.5,
        np.where(n < 12288, 440., 220. + 4. * np.sin(2. * np.pi * 5. * t))))
    phase = np.cumsum(hz / 44100.)
    x = .12 * np.sin(2. * np.pi * phase) + .035 * np.sin(4. * np.pi * phase + .2)
    x[:128] = 0.; x[5500:6500] = 0.; x[15360:] = 0.
    return np.ascontiguousarray(stereo(x, .8 * x), dtype='<f4')


def prepare(args):
    need(toolchain()['source_commit'] == TOOLS, 'Exact tools316 required')
    ancestor = json.loads(ANCESTRY.read_text())
    runtime = Path(ancestor['include'])
    need(len(ancestor['flags']) == 32, 'Existing full32 composition required')
    need(bundle_hashes(runtime)=={name:item['sha256'] for name,item in ancestor['header_inventory'].items()}, 'Exact archived runtime58 headers required')
    need(sha256(BASE / 'AdaptiveVoiceTracker.h') == 'a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf', 'Pre-edit baseline required')
    need(sha256(CURRENT / 'AdaptiveVoiceTracker.h') == '6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e', 'Reviewed candidate required')
    output = args.output.resolve()
    need(output.is_relative_to(OWN) and not output.exists(), 'Fresh owned plan root required')
    output.mkdir(parents=True)
    freeze = output / 'freeze'
    for name, folder in [('baseline', BASE), ('candidate', CURRENT), ('framework', ROOT/'framework'), ('runtime', runtime)]:
        shutil.copytree(folder, freeze/name)
        need(bundle_hashes(folder) == bundle_hashes(freeze/name), 'Frozen source copy differs')
    for name in PROBES:
        target = freeze/'probes'/Path(name).name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
    data = synthetic()
    modes = ['fz0', 'fz1'] if platform.machine().lower() in ('arm64', 'aarch64') else ['fz0']
    plan = dict(schema='voxshift-evidence-cache67-plan-v1', status='prepared_no_compile_or_capture',
        recipe=identity(__file__), tools=toolchain(), runtime_pin=RUNTIME,
        compiler=ancestor['compiler'], system_include=ancestor['compiler_system_include'],
        ancestor=identity(ANCESTRY), full32_flags=ancestor['flags'], selector=MACRO,
        freeze=str(freeze), frozen={name:bundle_hashes(freeze/name) for name in ('baseline','candidate','framework','runtime','probes')},
        live_candidate=dict(path=str(CURRENT), files=bundle_hashes(CURRENT)),
        probes=[identity(ROOT/name) for name in PROBES],
        FP=[dict(id='production',flags=[]),dict(id='off',flags=['-ffp-contract=off'])], denormal_modes=modes,
        contrasts=[dict(id='literal-default-off',reference='baseline',candidate='candidate',reference_macro=0,candidate_macro=0),
                   dict(id='off-on',reference='candidate',candidate='candidate',reference_macro=0,candidate_macro=1)],
        tracker=dict(probe='evidence_aggregate_cache_probe.cpp',
            inherited='Existing agreement_cents_memo_probe.cpp complete explicit AdaptiveVoiceResult fields, all curve values, reset/invalid/tone-change/silence/expiry/cents controls',
            additions='Two injected fixed candidate expiry controls at integer ages51/101, exact dynamic ages, crossing-conflict precedence and reset; these are policy seams, not acquired-F0 quality evidence',
            expected_inherited_frames=27655, injected_frames=206, injected_cases=2,
            on_requires='Positive cache-eligible nonpublication frames and exactly4 forced expiry events; literal reports zero cache observations'),
        engine=dict(probe='evidence_aggregate_cache_engine_probe.cpp',
            inherited='Existing hybrid_engine_probe.cpp synchronous actual RealtimeEngine, complete PCM and explicit fieldwise observer/stem/phase hashes; no padding memcmp',
            cases=14,frames_per_case=len(data), rates=[44100,48000],partitions=[1,37,128,511],
            scenarios=['fixed','neutral','dry','bypass','automation','reset','nonfinite','reprepare','suspend-restart'],
            input_shape=list(data.shape),input_sha256=__import__('hashlib').sha256(data.tobytes()).hexdigest()),
        assertions=['Exact complete stdout bytes for every contrast; shared comparison retains first differing byte',
            'Exact per-case complete engine metadata, including explicit observation/stem/phase hashes and all safety counters',
            'All recorded engine finite/safety/caller-FP gates pass; dry and bypass reconstruct sanitized input exactly',
            'Original policy thresholds, source clocks, estimate/expiry/updated fields and complete startup/tails preserved',
            'Invalid selector2 is rejected by candidate header'],
        bounds=dict(outer_seconds=600,shared_compile_or_process_seconds=120,serial=True),
        scope='Native synthetic preservation only; no CPU/listening/hardware/native-wrapper/VST3/default-promotion claim',
        metadata_note='compare_programs runtime_headers_sha256 lists its installed tools bootstrap; the actual compiled headers are separately frozen runtime58 and explicit include paths',
        private_audio=False,device=False,CPU_timing=False,installed=False,
        cleanup='Shared DSP Lab contexts remove binaries, raw streams, synthetic PCM and compiler scratch on success/failure; retain immutable source plans and scalar/hash receipts')
    write_json(output/'plan.json',plan)
    print(json.dumps(identity(output/'plan.json')))


def execute(args):
    p = json.loads(args.plan.read_text())
    need(sha256(args.plan)==args.reviewed_plan_sha and identity(__file__)==p['recipe'], 'Exact reviewed plan required')
    need(toolchain()==p['tools'], 'Bound tools changed')
    for item in p['probes']+[p['compiler'],p['ancestor']]:
        need(identity(item['path'])==item, 'Bound source/compiler changed')
    freeze = Path(p['freeze'])
    for name, expected in p['frozen'].items():
        need(bundle_hashes(freeze/name)==expected, 'Frozen source/runtime changed')
    need(bundle_hashes(CURRENT)==p['live_candidate']['files'], 'Live candidate changed')
    output = args.output.resolve()
    need(output.is_relative_to(OWN) and not output.exists(), 'Fresh owned run root required')
    output.mkdir(parents=True)
    report = dict(schema='voxshift-evidence-cache67-result-v1',status='started',plan=identity(args.plan),
        comparisons=[],checks=[],failures=[],private_audio=False,device=False,CPU_timing=False)
    save=lambda:write_json(output/'result.json',report)
    def check(ok, label, **context):
        row=dict(passed=bool(ok),label=label,**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    started=time.monotonic();deadline=started+p['bounds']['outer_seconds'];work=None
    old=signal.getsignal(signal.SIGALRM)
    def expire(signum,frame):
        raise TimeoutError('Declared aggregate-cache600second bound exhausted')
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds']['outer_seconds'])
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);save()
            data=synthetic();input_file=work/'synthetic.f32';data.tofile(input_file)
            need(sha256(input_file)==p['engine']['input_sha256'], 'Fixed synthetic input changed')
            for fp in p['FP']:
                for kind, probe, modes in [('tracker',p['tracker']['probe'],p['denormal_modes']),('engine',p['engine']['probe'],['production'])]:
                    for mode in modes:
                        for contrast in p['contrasts']:
                            row=dict(id='-'.join((fp['id'],kind,mode,contrast['id'])),kind=kind,FP=fp['id'],mode=mode,contrast=contrast['id'],status='started')
                            report['comparisons'].append(row);save()
                            flags=['-std=c++17','-O2','-fno-fast-math','-pthread',*p['full32_flags'],*fp['flags'],'-isystem',p['system_include']]
                            includes=lambda role:[freeze/role,freeze/'framework',freeze/'runtime']
                            arguments=[mode] if kind=='tracker' else [str(input_file)]
                            remaining=deadline-time.monotonic()-2.
                            need(remaining>0., 'Declared bound exhausted')
                            result=compare_programs(freeze/'probes'/probe,includes(contrast['reference']),includes(contrast['candidate']),
                                compiler=p['compiler']['path'],flags=flags+['-D'+MACRO+'='+str(contrast['reference_macro'])],
                                candidate_flags=flags+['-D'+MACRO+'='+str(contrast['candidate_macro'])],arguments=arguments,
                                timeout=min(p['bounds']['shared_compile_or_process_seconds'],remaining))
                            row.update(status='completed',comparison=result)
                            check(result['equal'],'Complete stream exact',id=row['id'],first_differing_byte=result['first_differing_byte'])
                            if kind=='tracker':
                                metadata=[]
                                for variant in result['variants']:
                                    entries=[json.loads(line) for line in variant['stderr'].splitlines()]
                                    inherited,boundaries=entries
                                    check(inherited['passed'] and inherited['frames']==p['tracker']['expected_inherited_frames'],'Inherited complete tracker cohort',id=row['id'],variant=variant['variant'])
                                    check(boundaries['passed'] and boundaries['injected_frames']==206,'Injected fixed expiry boundary cohort',id=row['id'],variant=variant['variant'])
                                    is_on=variant['variant']=='candidate' and contrast['candidate_macro']==1
                                    check((boundaries['cache_eligible_frames']>0)==is_on and boundaries['cache_expiry_frames']==(4 if is_on else 0),'Nonvacuous cache/expiry controls',id=row['id'],variant=variant['variant'])
                                    metadata.append(entries)
                                row['metadata']=metadata
                            else:
                                metadata=[json.loads(variant['stderr']) for variant in result['variants']]
                                check(metadata[0]==metadata[1],'Complete engine metadata exact',id=row['id'])
                                for variant,cases in zip(result['variants'],metadata):
                                    check(len(cases)==14 and all(c['frames']==16384 for c in cases),'Complete fixed engine cohort',id=row['id'],variant=variant['variant'])
                                    for case in cases:
                                        safety=all(case[key]==0 for key in ('maximum_future_reads','maximum_stale_reads','maximum_filter_failures','maximum_model_failures','nonfinite_output_samples'))
                                        check(safety and case['fp_environment']['processing_fp_preserved'] and case['fp_environment']['caller_fp_restored'],'Engine safety/FP context',id=row['id'],variant=variant['variant'],scenario=case['scenario'],partition=case['partition'],rate=case['rate'])
                                        if case['scenario'] in ('dry','bypass'):
                                            check(case['output_minus_sanitized_input_rms']==[0.,0.],'Independent raw null route',id=row['id'],variant=variant['variant'],scenario=case['scenario'])
                                row['metadata']=metadata
                            save()
            guard=work/'guard.cpp';guard.write_text('#include "AdaptiveVoiceTracker.h"\nint main(){}\n')
            argv=[p['compiler']['path'],'-std=c++17',*p['full32_flags'],'-D'+MACRO+'=2','-isystem',p['system_include'],
                '-I'+str(freeze/'candidate'),'-I'+str(freeze/'runtime'),'-fsyntax-only',str(guard)]
            child=run_case(argv,capture_output=True,text=True,timeout=30)
            report['invalid_guard']=dict(argv=argv,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
            check(child.returncode!=0 and 'Evidence_aggregate_cache_requires_0_or_1' in child.stderr,'Invalid macro rejected')
            expected=2*len(p['contrasts'])*(len(p['denormal_modes'])+1)
            check(len(report['comparisons'])==expected,'Complete prospective comparison grid',expected=expected)
            need(bundle_hashes(CURRENT)==p['live_candidate']['files'],'Live source changed during qualification')
            report.update(status='complete_all_outcomes_retained',passed=not report['failures'])
    except BaseException as error:
        report.update(status='failed_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    prepare_parser=sub.add_parser('prepare');prepare_parser.add_argument('--output',type=Path,required=True)
    execute_parser=sub.add_parser('execute');execute_parser.add_argument('--plan',type=Path,required=True)
    execute_parser.add_argument('--reviewed-plan-sha',required=True);execute_parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':
    main()
