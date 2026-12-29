"""Complete only the six never-attempted range69 mode captures.

The original600-second run and all264 completed captures remain immutable.
This adapter reuses the reviewed consumer policies and DSP Lab mechanisms for
the fixed contraction-off Quantize/Robot suffix. It never rerenders a prefix.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT/'evidence/adaptive69'
PARENT_PLAN = OWN/'boundary-plan02/plan.json'
PARENT_RESULT = OWN/'boundary-run01/result.json'
PLAN_SHA = '6640cefa53ab46f2d0c065cb99de3d6ae59aa386783e6fd4bf4d10d0ffc4d8c3'
RESULT_SHA = 'b9425a70f37c024f88ddcb2d2bf2e09f577e215df774c80b0ed1da142fb2ce8b'
RUNNER_SHA = 'a7f8b98ffeb005f395992cd5772431e434cf4e8fd7f73fb7177ab60cfb675a6f'
SUFFIX = ('primary1000-quantize','primary1000-robot')


def require(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def baseline():
    path = HERE/'boundary69.py'
    require(sha256(path)==RUNNER_SHA,'Frozen original69 runner changed')
    spec = importlib.util.spec_from_file_location('completion69_existing_boundary',path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def prefix(plan, result):
    """Assert every counted prefix capture succeeded once, not just its count."""
    expected = [(row['id'],'production')for row in plan['fixtures']]
    expected += [(row['id'],'off')for row in plan['fixtures'][:-2]]
    completed = [row for row in result['cases'] if len(row['roles'])==3]
    require([(row['id'],row['FP'])for row in completed]==expected
        and len(completed)==88 and result['captures_completed']==264
        and len(result['builds'])==6 and not result['failures']
        and len(result['cases'])==89 and not result['cases'][-1]['roles']
        and result['cases'][-1]['id']==SUFFIX[0] and result['cases'][-1]['FP']=='off'
        and result['status']=='failure_or_incomplete_retained'
        and result['error']=='Declared69 window exhausted'
        and result['error_type']=='ValueError' and result['complete_cohort'] is False,
        'Expected complete45production+43off prefix and never-attempted two-case suffix required')
    for row in completed:
        require([item['role']for item in row['roles']]==[v['id']for v in plan['roles']]
            and all(item.get('metadata',{}).get('frames')==row['input']['frames']for item in row['roles']),
            'Prefix contains a failed/incomplete capture')
    paths = [result['owned_workspace']]+[row['owned_workspace']for row in result['cases']]
    require(all(not Path(path).exists()for path in paths),'Original owned workspace still exists')
    return dict(complete_cases=88,completed_captures=264,production_cases=45,contraction_off_cases=43,
        completed_case_order=[dict(id=name,FP=fp)for name,fp in expected],
        all_completed_prefix_kept=True,all90_recorded_owned_roots_absent=True,
        stop='Harness600s wall limit before next process launch; not a callback miss or failed audio capture.',
        zero_role_stub_preserved=True,
        active_capture_is_prelaunch_metadata='Quantize OFF-TRACE1 was recorded as intended next work; remaining() rejected before render_float32 launched it.',
        never_attempted=[dict(id=name,FP='off',roles=[v['id']for v in plan['roles']])for name in SUFFIX])


def prepare(args):
    require(sha256(PARENT_PLAN)==PLAN_SHA and sha256(PARENT_RESULT)==RESULT_SHA,
        'Immutable original69 plan/result required')
    b = baseline()
    p = json.loads(PARENT_PLAN.read_text())
    result = json.loads(PARENT_RESULT.read_text())
    ledger = prefix(p,result)
    for item in p['inputs']+[p['compiler']]:
        require(identity(item['path'])==item,'Original bound69 source changed')
    require(toolchain()==p['tools'],'Immutable tools316 required')
    _,fixtures,_,_,m,_ = b.modules()
    require(m['inv'].inventory(Path(p['source_snapshot']))==p['candidate_inventory']
        and m['inv'].inventory(Path(p['include']))==p['header_inventory'],
        'Original source/runtime snapshot changed')
    recipes = [row for row in p['fixtures']if row['id']in SUFFIX]
    require(tuple(row['id']for row in recipes)==SUFFIX,'Fixed suffix order changed')
    for recipe in recipes:
        spec = next(row for row in fixtures.SPECS if row['id']==recipe['id'])
        require(fixtures.generate(spec)[2]==recipe,'Never-attempted source/control bytes changed')
    out = args.output.resolve()
    require(out.is_relative_to(OWN) and not out.exists(),'Fresh suffix plan required')
    out.mkdir(parents=True)
    result_plan = dict(schema='voxshift-adaptive69-never-attempted-completion-plan-v1',
        status='prepared_synthetic_hashes_only_no_compile_or_capture',recipe=identity(__file__),
        parent_plan=identity(PARENT_PLAN),parent_result=identity(PARENT_RESULT),
        existing_runner=identity(HERE/'boundary69.py'),prefix=ledger,
        tools=toolchain(),inputs=p['inputs']+[identity(__file__),identity(PARENT_PLAN),identity(PARENT_RESULT)],
        source_snapshot=p['source_snapshot'],candidate_inventory=p['candidate_inventory'],
        include=p['include'],header_inventory=p['header_inventory'],runtime_source_commit=p['runtime_source_commit'],
        flags=p['flags'],compiler=p['compiler'],compiler_system_include=p['compiler_system_include'],
        base_sdk=p['base_sdk'],support_inventory=p['support_inventory'],observer=p['observer'],
        observer_schema=p['observer_schema'],columns=p['columns'],protected_columns=p['protected_columns'],
        accepted_gain_by_FP=p['accepted_gain_by_FP'],FP=[next(row for row in p['FP']if row['id']=='off')],
        roles=p['roles'],fixtures=recipes,builds=3,captures=6,cases=2,rate=44100,block=128,
        correctness=p['correctness'],output_pitch=p['output_pitch'],
        preprocessor=dict(p['preprocessor'],FP=['off'],completed_production_CPP_remains_in_parent=True),
        unchanged_thresholds_and_169_diagnostics=True,no_completed_capture_repeated=True,
        output_yin_retention='After unchanged independent YIN, retain all scalar/analysis/candidate fields; replace only dense lags_samples/difference/normalized_difference arrays by typed count+SHA256. No estimator input or outcome changes.',
        bounds=dict(outer_seconds=300,compile_seconds=90,capture_seconds=60,preprocess_seconds=20,serial=True),
        private_audio=False,device=False,CPU_timing=False,production_edited=False,
        cleanup='Same DSP Lab contexts; exact-owned binaries/source/audio/traces/tables/sidecar removed on success/failure. Retain scalar results, all quality failures and original immutable prefix.')
    shutil.copyfile(__file__,out/'completion69.used.py')
    write_json(out/'plan.json',result_plan)
    print(json.dumps(identity(out/'plan.json')))


def compact_output_pitch(b, output, rate, expected):
    rows = b.output_pitch(output,rate,expected)
    for row in rows:
        measured = row['measurement']
        dense = {}
        for key in ('lags_samples','difference','normalized_difference'):
            values = np.asarray(measured.pop(key),dtype='<i8'if key=='lags_samples'else'<f8')
            dense[key] = dict(count=len(values),dtype=values.dtype.str,
                sha256=hashlib.sha256(values.tobytes()).hexdigest(),retained=False)
        measured['dense_curve_provenance'] = dense
    return rows


def execute(args):
    require(sha256(args.plan)==args.reviewed_plan_sha,'Exact root-reviewed suffix plan required')
    p = json.loads(args.plan.read_text())
    require(p['recipe']==identity(__file__) and p['tools']==toolchain(),'Bound suffix recipe/tools changed')
    for item in p['inputs']+[p['compiler']]:
        require(identity(item['path'])==item,'Bound suffix input changed: '+item['path'])
    b = baseline()
    old,fixtures,metrics,policy,m,hash_helper = b.modules()
    parent = json.loads(PARENT_PLAN.read_text())
    require(prefix(parent,json.loads(PARENT_RESULT.read_text()))==p['prefix'],'Original prefix changed')
    require(p['builds']==3 and p['captures']==6 and p['cases']==2 and p['FP']==[dict(id='off',flags=['-ffp-contract=off'])]
        and tuple(row['id']for row in p['fixtures'])==SUFFIX and p['roles']==list(b.ROLES),
        'Only fixed never-attempted six captures allowed')
    require(m['inv'].inventory(Path(p['source_snapshot']))==p['candidate_inventory']
        and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Original frozen source/runtime changed')
    schema = json.loads(Path(p['observer_schema']['path']).read_text())
    out = args.output.resolve()
    require(out.is_relative_to(OWN) and not out.exists(),'Fresh suffix result required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-adaptive69-never-attempted-completion-result-v1',status='started',
        plan=identity(args.plan),parent_result=p['parent_result'],builds=[],preprocessor=[],cases=[],checks=[],
        failures=[],captures_completed=0,private_audio=False,device=False,CPU_timing=False,
        original_prefix_changed=False,no_completed_capture_repeated=True,audio_retained=False)
    save = lambda:write_json(out/'result.json',report)
    def check(value,label,critical=False,**context):
        row = dict(passed=bool(value),label=label,critical=critical,**context)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        if critical:
            require(value,label)
    started = time.monotonic()
    deadline = started+p['bounds']['outer_seconds']
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = mapping = None
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        require(left>0.,'Declared300second suffix window exhausted')
        return min(float(limit),left)
    def expired(signum,frame):
        raise TimeoutError('Declared300second suffix window exhausted')
    signal.signal(signal.SIGALRM,expired)
    signal.alarm(p['bounds']['outer_seconds'])
    resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            sdk = work/'sdk'
            shutil.copytree(p['base_sdk'],sdk)
            shutil.rmtree(sdk/'plugins/VoxShift/src')
            shutil.copytree(p['source_snapshot'],sdk/'plugins/VoxShift/src')
            shutil.copytree(p['include'],work/'include')
            probe = work/'observer69.cpp'
            shutil.copyfile(p['observer']['path'],probe)
            require(m['inv'].inventory(sdk/'plugins/VoxShift/src')==p['candidate_inventory']
                and all(m['inv'].inventory(sdk/key)==value for key,value in p['support_inventory'].items()),
                'Exported suffix source/support differs')
            fp = p['FP'][0]
            common = [p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',
                *p['flags'],*fp['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                '-isystem',p['compiler_system_include'],'-I'+str(sdk/'plugins/VoxShift/src'),
                '-I'+str(sdk/'framework'),'-I'+str(work/'include')]
            digests = []
            for name,value in (('omitted',None),('OFF',0),('invalid',2)):
                argv = [*common,'-DVOXSHIFT_REENTRY56_TRACE=1']
                if value is not None:
                    argv += ['-D'+b.MACRO+'='+str(value)]
                argv += ['-E','-P',str(probe)]
                child = run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['preprocess_seconds']))
                row = dict(role=name,argv=argv,returncode=child.returncode,
                    stdout_bytes=len(child.stdout.encode()),stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(),
                    stderr=child.stderr,binary_emission_requested=False)
                report['preprocessor'].append(row)
                if value==2:
                    check(child.returncode!=0 and 'Yin_range_boundary_requires_0_or_1'in child.stderr,
                        'Invalid2 preprocessor rejection',critical=True)
                else:
                    child.check_returncode()
                    digests.append(row['stdout_sha256'])
                del child
            check(digests[0]==digests[1],'Default omitted/explicit0 full preprocessed TU exact',critical=True)
            binaries = {}
            for role in p['roles']:
                name = 'off-'+role['id']
                binary,dep = work/name,out/(name+'.d')
                flags = [*p['flags'],*fp['flags'],'-D'+b.MACRO+'='+str(role['selector'])]
                binding = m['dependencies'].Role(name,sdk,work/'include',p['runtime_source_commit'],tuple(flags),
                    p['candidate_inventory'],p['header_inventory'],p['support_inventory'])
                argv = [*common,'-D'+b.MACRO+'='+str(role['selector']),
                    '-DVOXSHIFT_REENTRY56_TRACE='+str(role['trace']),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                row = dict(id=name,FP='off',role=role,argv=argv)
                report['builds'].append(row)
                save()
                child = run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['compile_seconds']))
                row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                save()
                child.check_returncode()
                row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(
                    dep,binding,extra_sources={probe:sha256(probe)}))
                binaries[role['id']] = binary
            index = {name:i for i,name in enumerate(p['columns'])}
            protected = [index[name]for name in p['protected_columns']]
            for recipe in p['fixtures']:
                spec = next(row for row in fixtures.SPECS if row['id']==recipe['id'])
                audio,truth,generated = fixtures.generate(spec)
                require(generated==recipe,'Frozen never-attempted waveform/truth/control bytes changed')
                case = dict(id=recipe['id'],FP='off',input=recipe,roles=[])
                report['cases'].append(case)
                with audio_workspace() as scratch:
                    case['owned_workspace'] = str(scratch)
                    off_refinement = None
                    for role in p['roles']:
                        trace = scratch/'trace.f64'
                        tables = Path(str(trace)+'.tables56')
                        sidecar = Path(str(trace)+schema['suffix'])
                        meta = scratch/'metadata.json'
                        traced = role['trace']
                        argv = [str(binaries[role['id']]),'44100','128',str(trace)if traced else'-',str(meta),
                            *[format(float(np.float32(value)),'.9g')for value in recipe['controls']]]
                        report['active_capture'] = dict(id=recipe['id'],FP='off',role=role['id'])
                        save()
                        output = render_float32(argv,audio,timeout=remaining(p['bounds']['capture_seconds']))
                        metadata = json.loads(meta.read_text())
                        digest = old.digest(output,'<f4')
                        row = dict(role=role['id'],selector=role['selector'],TRACE=traced,argv=argv,
                            complete_PCM_sha256=digest,metadata=metadata)
                        case['roles'].append(row)
                        report['captures_completed'] += 1
                        mode = 1 if recipe['id']==SUFFIX[0] else 2
                        expected = dict(gain=p['accepted_gain_by_FP']['off'],pitch=0,formant=0,mode=mode,
                            drive=0,mix=1,link=False,bypass=False)
                        check(output.shape==audio.shape and np.isfinite(output).all()
                            and metadata['rate']==44100 and metadata['block']==128 and metadata['frames']==len(audio)
                            and metadata['latency_samples']==0 and metadata['timed']is False
                            and metadata['trace_enabled']is bool(traced) and metadata['range_boundary_selector']==role['selector']
                            and metadata['trace_rows']==(len(audio) if traced else 0)
                            and metadata['trace_columns']==p['columns'] and metadata['trace_column_count']==169
                            and metadata['analysis_band_hz']==[70,15000]and metadata['minimum_render_pitch_hz']==110
                            and metadata['engine_controls']==expected
                            and np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()
                                ==np.asarray(recipe['controls'],dtype='<f4').tobytes()
                            and metadata['fp_environment']['caller_controls_preserved']
                            and metadata['fp_environment']['callback_controls_stable'],
                            'Complete suffix output/setup/FP metadata',critical=True,id=recipe['id'],role=role['id'])
                        check(metadata['trough68']['enabled']is bool(traced)and metadata['trough68']['truth_input']is False
                            and(bool(traced)or not trace.exists()and not tables.exists()and not sidecar.exists()),
                            'TRACE0 observation-free; no processor truth',critical=True,id=recipe['id'],role=role['id'])
                        if role['id']=='ON-TRACE1':
                            check(case['roles'][-2]['complete_PCM_sha256']==digest,
                                'ON TRACE0/1 complete PCM exact before interpretation',critical=True,id=recipe['id'])
                        if traced:
                            row['independent_output_pitch'] = compact_output_pitch(b,output,44100,b.PRIMARY[recipe['id']])
                        del output
                        if traced:
                            require(trace.stat().st_size==len(audio)*169*8,'Complete169 geometry required')
                            mapping = np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),169))
                            check(np.array_equal(mapping[:,index['frame']],np.arange(len(audio)))
                                and np.array_equal(mapping[:,index['h56_clock']],np.arange(1,len(audio)+1)),
                                'Complete chronological actual observer',critical=True,id=recipe['id'],role=role['id'])
                            quality = metrics.summarize(mapping,p['columns'],truth,recipe)
                            collector = policy.Publication69(44100,truth,mapping,p['columns'],primary=True)
                            troughs = metrics.trough_summary(sidecar,metadata['trough68'],mapping,p['columns'],truth,quality,
                                schema,publication_observer=collector)
                            row.update(all169_sha256=sha256(trace),protected169_sha256=hash_helper.trace_hash(mapping,protected),
                                current_tables_sha256=sha256(tables),current_tables_bytes=tables.stat().st_size,
                                raw_trough_sidecar_sha256=sha256(sidecar),raw_trough_sidecar_bytes=sidecar.stat().st_size,
                                quality=quality,trough_diagnostics=troughs,boundary_diagnostics=collector.result())
                            actual = np.ascontiguousarray(mapping[:,[index[name]for name in
                                ('yin_selected_integer_lag','selection_hz','selection_period_samples')]])
                            if role['selector']==0:
                                off_refinement = actual
                            else:
                                require(off_refinement is not None,'OFF actual refinement required')
                                row['actual_refinement_gate'] = b.actual_refinement(off_refinement,actual,44100.,
                                    int(metadata['trough68']['minimum_lag']))
                                check(row['actual_refinement_gate']['passed'],
                                    'Actual per-frame refinement restricted to allowed first-lag bound',id=recipe['id'])
                            del actual
                            check(troughs['full_curve_and_all_troughs_accounted'],
                                'All actual publication curves/troughs accounted',critical=True,id=recipe['id'],role=role['id'])
                            check(all(value == 0. for value in quality['safety'].values()),
                                'All four renderer safety maxima zero',id=recipe['id'],role=role['id'])
                            mapping._mmap.close()
                            mapping = None
                            trace.unlink();tables.unlink();sidecar.unlink()
                        save()
                    off,_,on = case['roles']
                    before,after = off['boundary_diagnostics'],on['boundary_diagnostics']
                    check(off['protected169_sha256']==on['protected169_sha256']
                        and before['raw_rank_projection_sha256']==after['raw_rank_projection_sha256']
                        and off['trough_diagnostics']['complete_curve_canonical_Float64_sha256']
                            ==on['trough_diagnostics']['complete_curve_canonical_Float64_sha256']
                        and before['actual_refinement_activation_publications']==after['actual_refinement_activation_publications'],
                        'OFF/ON raw curves/provider/integer confidence/rank/clocks exact',id=recipe['id'])
                    if before['actual_refinement_activation_publications']==0:
                        check(all(off[key]==on[key]for key in('complete_PCM_sha256','all169_sha256',
                            'current_tables_sha256','current_tables_bytes','raw_trough_sidecar_sha256','raw_trough_sidecar_bytes')),
                            'Inactive refinement whole PCM/allstate/table/sidecar exact',id=recipe['id'])
                    for stream in('selected','confirmed'):
                        value = after['primary_first_lag_precision'][stream]
                        check(value['count']>0 and value['all_eligible_publications_accounted']
                            and value['invalid_available_frequency_publications']==0
                            and value['median_absolute_error_cents'] < 5. and value['maximum_absolute_error_cents'] < 5.,
                            'Primary1k eligible first-lag '+stream+' all-publication median/max<5c',id=recipe['id'])
                    for item in on['independent_output_pitch']:
                        check(item['passed'],'Primary mode independent actual-output error<5c',
                            id=recipe['id'],channel=item['channel'])
                    off_refinement = None
                case['owned_workspace_removed'] = not scratch.exists()
                report['active_capture'] = None
                save()
            require(len(report['builds'])==3 and report['captures_completed']==6 and len(report['cases'])==2,
                'Fixed six never-attempted captures incomplete')
            for item in p['inputs']:
                require(identity(item['path'])==item,'Bound suffix input changed during execution')
            report.update(status='complete_never_attempted_suffix_all_outcomes_retained',passed=not report['failures'],
                complete_cohort=True,combined_captures=270,production_acceptance_claimed=False,
                CPU_deadline_acceptance_claimed=False)
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,
            error=str(error),complete_cohort=False)
        raise
    finally:
        if mapping is not None:
            mapping._mmap.close()
        signal.alarm(0)
        signal.signal(signal.SIGALRM,old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,
            owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase',required=True)
    q = sub.add_parser('prepare')
    q.add_argument('--output',type=Path,required=True)
    q = sub.add_parser('execute')
    q.add_argument('--plan',type=Path,required=True)
    q.add_argument('--reviewed-plan-sha',required=True)
    q.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare'else execute)(args)


if __name__=='__main__':
    main()
