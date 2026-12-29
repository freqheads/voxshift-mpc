"""Prospective first-lag range-boundary69 whole-consumer qualification.

DSP Lab owns rendering, process/workspace lifetime, independent pitch and hashes.
VoxShift owns its frozen source roles, named fixtures and acceptance policies.
Prepare generates in-memory synthetic fixtures only; execute requires the exact
root-reviewed plan hash. No device, private recording, CPU timing or install.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import resource
import shutil
import signal
import sys
import time

import numpy as np
import dsp_lab.pitch as pitch_module
from dsp_lab.hosts import render_float32
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive69'
BASE_PLAN = ROOT / 'evidence/adaptive68/baseline-plan01/plan.json'
BASE_RESULT = ROOT / 'evidence/adaptive68/baseline-run01/result.json'
BASE_PLAN_SHA = '65a63cc4fab67ce3b14440a3d0885106d5de426f5c5fca34db63b5b44c6b2a91'
BASE_RESULT_SHA = '5cbb964995b4e5b28b16ccf374a4c3d7af232bb24ec1a1811d5d4212f87c2771'
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
TARGET = 'AdaptiveVoiceTracker.h'
BASE_TRACKER = '6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e'
CANDIDATE_TRACKER = '864d966f2cfc56628806bfee0aa52a780adc1925d31e60d130259e41046beede'
MACRO = 'VOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY'
SCHEMA = ROOT / 'research/adaptive68/sidecar-schema.json'
TRACE_HASH = ROOT / 'research/blocked-pitch/dropout42/handoff48-observer01/handoff48.py'
ROLES = (dict(id='OFF-TRACE1', selector=0, trace=1),
         dict(id='ON-TRACE0', selector=1, trace=0),
         dict(id='ON-TRACE1', selector=1, trace=1))
PRIMARY = {'sine-1000': 500., 'primary1000-quantize': 440.*2.**((83.-69.)/12.),
           'primary1000-robot': 440.*2.**((60.-69.)/12.)}


def need(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def modules():
    base = load(ROOT/'research/adaptive68/baseline68.py', 'boundary69_baseline_definitions')
    old_fixtures, metrics, infrastructure = base.modules()
    fixtures = load(HERE/'fixtures69.py', 'boundary69_fixtures')
    policies = load(HERE/'metrics69.py', 'boundary69_metrics')
    hash_helper = load(TRACE_HASH, 'boundary69_existing_trace_hash')
    return old_fixtures, fixtures, metrics, policies, infrastructure, hash_helper


def prepare(args):
    need(toolchain()['source_commit'] == TOOLS, 'Immutable tools316 required')
    need(sha256(BASE_PLAN) == BASE_PLAN_SHA and sha256(BASE_RESULT) == BASE_RESULT_SHA,
         'Exact sealed68 plan/result required')
    old, fixtures, metrics, policy, m, _ = modules()
    p68 = json.loads(BASE_PLAN.read_text())
    result68 = json.loads(BASE_RESULT.read_text())
    need(result68['passed'] and result68['captures_completed'] == 80,
         'Complete structural68 baseline required, no quality pass inferred')
    source = Path(p68['source_snapshot'])
    need(m['inv'].inventory(source) == p68['baseline_inventory']
         and m['inv'].inventory(Path(p68['include'])) == p68['header_inventory']
         and p68['runtime_source_commit'] == RUNTIME and len(p68['flags']) == 33,
         'Actual baseline68/runtime58/full32+cacheOFF composition changed')
    need(sha256(ROOT/'plugins/VoxShift/src'/TARGET) == BASE_TRACKER
         and sha256(HERE/'src'/TARGET) == CANDIDATE_TRACKER,
         'Production must remain frozen; only isolated69 header permitted')
    generator = load(HERE/'observer69.py', 'boundary69_observer_generator')
    need(generator.build() == (HERE/'observer69.cpp').read_text(),
         'Observer69 must be exact mechanical rate/profile adapter')
    observer_plan = json.loads((HERE/'observer-plan.json').read_text())
    need(observer_plan['observer']['sha256'] == sha256(HERE/'observer69.cpp')
         and observer_plan['generator']['sha256'] == sha256(HERE/'observer69.py')
         and observer_plan['sidecar_schema']['sha256'] == sha256(SCHEMA),
         'Observer source/schema provenance changed')
    source_plan = json.loads((HERE/'source-plan.json').read_text())
    need(source_plan['candidate_header']['sha256'] == CANDIDATE_TRACKER
         and source_plan['source_projection_proof']['source_projection_byte_exact_to_frozen_original'],
         'Reviewed69 source-only OFF reconstruction required')
    regression = ROOT/'evidence/adaptive69/metrics-default-regression02.json'
    need(regression.is_file(), 'Fresh current-helper default regression02 required')
    reg = json.loads(regression.read_text())
    need(reg['all_checks_passed'] and reg['new_source']['sha256'] == sha256(ROOT/'research/adaptive68/metrics68.py'),
         'Current metrics compatibility must pass without engine execution')
    recipes = []
    prior = {case['id']: case for case in p68['fixtures']}
    for spec in fixtures.SPECS:
        audio, truth, recipe = fixtures.generate(spec)
        need(audio.shape == (recipe['frames'],2) and truth.shape == (recipe['frames'],)
             and recipe['frames'] % 128 == 0, 'Fixed callback geometry changed')
        if recipe['cohort'] == 'original20':
            original = {key: value for key,value in recipe.items()
                        if key not in ('rate','controls','cohort','baseline68_id')}
            need(original == prior[recipe['id']], 'Original20 waveform/truth/recipe changed')
        recipes.append(recipe)
    need(len(recipes) == 45 and len({r['id'] for r in recipes}) == 45,
         'Exactly45 distinct declared cases required')
    pure = next(row for row in recipes if row['id'] == 'sine-1000')
    for name in ('primary1000-quantize','primary1000-robot'):
        cell = next(row for row in recipes if row['id'] == name)
        need(cell['source_Float32_sha256'] == pure['source_Float32_sha256']
             and cell['truth_Float64_sha256'] == pure['truth_Float64_sha256'],
             'Mode checks must use original pure1k exact source/truth bytes')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh69 plan directory required')
    out.mkdir(parents=True)
    freeze = out/'freeze'
    freeze.mkdir()
    shutil.copytree(source,freeze/'source')
    shutil.copyfile(HERE/'src'/TARGET, freeze/'source'/TARGET)
    candidate_inventory = m['inv'].inventory(freeze/'source')
    expected = dict(p68['baseline_inventory'])
    expected[TARGET] = {key:identity(HERE/'src'/TARGET)[key] for key in ('sha256','bytes')}
    need(candidate_inventory == expected, 'Candidate source changes exceed69 header')
    inputs = [Path(__file__),HERE/'fixtures69.py',HERE/'metrics69.py',HERE/'observer69.py',
              HERE/'observer69.cpp',HERE/'observer-plan.json',HERE/'source-plan.json',
              HERE/'SOURCE_REVIEW.md',HERE/'AdaptiveVoiceTracker.h.patch',HERE/'src'/TARGET,
              HERE/'regression69.py',regression,BASE_PLAN,BASE_RESULT,SCHEMA,TRACE_HASH,
              ROOT/'research/adaptive68/baseline68.py',ROOT/'research/adaptive68/fixtures68.py',
              ROOT/'research/adaptive68/metrics68.py',Path(pitch_module.__file__)]
    # Existing bridge dependencies remain individually bound, without invoking
    # historical bootstrap functions that enforce a pre-mono live checkout.
    inputs += [Path(row['path']) for row in p68['inputs']
               if Path(row['path']) not in inputs and not row['path'].endswith('metrics68.py')]
    p = dict(schema='voxshift-adaptive69-boundary-plan-v1',
        status='prepared_synthetic_hashes_only_no_compile_or_capture',recipe=identity(__file__),
        tools=toolchain(),inputs=[identity(path) for path in inputs],
        sealed68_plan=identity(BASE_PLAN),sealed68_result=identity(BASE_RESULT),
        source_snapshot=str(freeze/'source'),candidate_inventory=candidate_inventory,
        baseline_source=str(source),baseline_inventory=p68['baseline_inventory'],
        include=p68['include'],header_inventory=p68['header_inventory'],runtime_source_commit=RUNTIME,
        compiler=p68['compiler'],compiler_system_include=p68['compiler_system_include'],
        flags=p68['flags'],base_sdk=p68['base_sdk'],support_inventory=p68['support_inventory'],
        observer=identity(HERE/'observer69.cpp'),observer_schema=identity(SCHEMA),
        columns=p68['columns'],protected_columns=list(policy.PROTECTED_COLUMNS),
        accepted_gain_by_FP=p68['accepted_gain_by_FP'],FP=p68['FP'],roles=list(ROLES),
        builds=6,captures=270,cases=45,block=128,rates=list(fixtures.RATES),fixtures=recipes,
        rate_frequency_grid=fixtures.GRID,
        grid_alias=dict(rate=44100,input_hz=1000,physical_capture='sine-1000',
            source_Float32_sha256=pure['source_Float32_sha256'],duplicate_capture=False),
        prepared_fixture_truth_sent_to_processor=False,
        correctness=dict(
            controls='Actual accepted normalized Floats; Transpose-12/F-3, Quantize/Robot P0/F0; Drive0/Mix100/Linkoff/Bypassoff.',
            OFF_original20='Complete PCM, all169 observer and current table bytes exact to sealed68 within each FP.',
            ON_diagnostics='Complete ON TRACE0/1 PCM exact before interpreting any pitch or curve.',
            raw_rank='Exact whole169 protected-column projection, complete raw-provider curves, clocks/history, policy/outer predicates, integer confidence/rank/troughs.',
            inactive='When literal raw a/b/c produce no changed physically clamped first-lag period, complete PCM/all169/table bytes exact OFF/ON.',
            actual_refinement='Per-frame actual near-global Hz/period exact OFF/ON whenever chosen integer lag is not first; selected-first periods finite, physically bounded and ON<=OFF, with changed periods within the allowed first+lower bound. Python formula recomputation is diagnostic only under compiler contraction, without a fitted tolerance.',
            original20='No added wrong>35c frames in any7stream×5partition, and no added available pitch on inactive frames; retain all inherited errors.',
            safety='Every model/filter/future/stale-read diagnostic maximum remains zero.',
            primary_1k_first_lag='At44.1k pure1k actual eligible first-lag publications, selected AND confirmed median AND maximum absolute error<5c; no trimming, counts>0. Cold/provisional/unavailable/later-lag coverage retained.',
            above_band='1005/1020/2000 descriptive, no pitch-correctness pass outside65..1000 search.',
            harmonic='Weak250/dominantH4 remains250Hz F0; improved1000Hz partial is never relabeled correct.',
            no_fitted_gain_delay_phase_or_normalization=True),
        output_pitch=dict(case_expected_hz=PRIMARY,support_seconds=[.6,1.1],channels=[0,1],
            estimator='dsp_lab.pitch.yin_f0',fmin=35.,fmax=4000.,threshold=.15,rms_floor=1.e-6,
            expected_used_after_estimation_only=True,new_ON_absolute_error_cents_less_than=5.,
            require_voiced_and_finite=True,all_alternative_candidates_retained=True),
        preprocessor=dict(translation_unit='Exact observer69.cpp',FP=['production','off'],
            omitted_vs_explicit0='-E -P full translation-unit exact stdout SHA withinFP; no emitted binaries.',
            invalid2='Preprocessing must reject2 with Yin_range_boundary_requires_0_or_1 diagnostic.',
            runtime_omitted_capture=False,
            source_original='Reviewed textual OFF projection reconstructs frozen original; runtime OFF original20 bridges sealed68. No separate runtime omitted build claimed.'),
        stable_run_frames={str(rate):int(round(.01*rate)) for rate in fixtures.RATES},
        stable_run_rounding='Preserve established round(.01Fs); at22050Hz220samples=9.977324ms. No historical classification change.',
        bounds=dict(outer_seconds=600,compile_seconds=90,capture_seconds=60,preprocess_seconds=20,serial=True),
        interpretation='Quality gate failures are retained and cohort continues unchanged; structural protocol failures stop interpretation and retain incomplete suffix. No CPU/deadline or listening acceptance claim.',
        private_audio=False,device=False,CPU_timing=False,production_edited=False,
        cleanup='DSP Lab workspaces own binaries/source/PCM/169trace/table/JSONL/preprocessorbulk. Remove each case after scalar hashes/counts/bounded witnesses; retain exact failed outcomes and incomplete suffix.')
    shutil.copyfile(__file__,out/'boundary69.used.py')
    write_json(out/'plan.json',p)
    print(json.dumps(identity(out/'plan.json')))


def output_pitch(output, rate, expected):
    """Independent broad-band estimate first; compare expected label afterwards."""
    first,stop = (int(round(value*rate)) for value in (.6,1.1))
    rows = []
    for channel in (0,1):
        measured = yin_f0(output[first:stop,channel],rate,fmin=35.,fmax=4000.,threshold=.15,rms_floor=1.e-6)
        hz = measured['frequency_hz']
        valid = bool(measured['voiced'] and isinstance(hz,(int,float)) and math.isfinite(hz) and hz>0.)
        error = 1200.*math.log2(hz/expected) if valid else None
        rows.append(dict(channel=channel,start_frame=first,stop_frame=stop,measurement=measured,
            expected_hz_after_estimation=expected,error_cents=error,
            passed=bool(valid and abs(error)<5.)))
    return rows


def no_added_error(before, after):
    failures = []
    for stream,partitions in before['streams'].items():
        for partition,old in partitions.items():
            new = after['streams'][stream][partition]
            for field in ('wrong_over35c_frames','pitch_available_on_inactive_frames',
                          'invalid_available_frequency_frames'):
                if new[field] > old[field]:
                    failures.append(dict(stream=stream,partition=partition,field=field,
                        OFF=old[field],ON=new[field],added=new[field]-old[field]))
    return dict(passed=not failures,added_errors=failures,
        unavailable_and_coverage_changes_retained_in_complete_quality=True)


def actual_refinement(before, after, rate, first):
    """Exact actual state checks, independent of Python's denominator rounding.

    Columns are chosen integer lag, near-global frequency and refined period.
    Both arrays contain every transport frame, including cold history and tail.
    """
    need(before.shape==after.shape and before.ndim==2 and before.shape[1]==3,
         'Actual refinement projection geometry differs')
    first_mask = before[:,0] == first
    outside = ~first_mask
    exact = lambda a,b: np.array_equal(np.ascontiguousarray(a).view(np.uint64),
                                     np.ascontiguousarray(b).view(np.uint64))
    outside_exact = exact(before[outside,1:],after[outside,1:])
    old,new = before[first_mask,2],after[first_mask,2]
    lower = min(-.5,max(-1.,rate/1000.-float(first)))
    physical_low,physical_high = rate/1000.,rate/65.
    bound_low = max(physical_low,float(first)+lower)
    finite = bool(np.isfinite(before[first_mask,1:]).all() and np.isfinite(after[first_mask,1:]).all())
    physical = bool(np.all(old>=physical_low) and np.all(old<=physical_high)
        and np.all(new>=physical_low) and np.all(new<=physical_high))
    direction = bool(np.all(new<=old))
    allowed = bool(np.all(new>=bound_low) and np.all(new<=float(first)+.5))
    pair_changed = np.any(np.ascontiguousarray(before[:,1:]).view(np.uint64)
        !=np.ascontiguousarray(after[:,1:]).view(np.uint64),axis=1)
    bad = outside & pair_changed
    return dict(passed=bool(exact(before[:,0],after[:,0]) and outside_exact and finite and physical and direction and allowed),
        whole_transport_frames=len(before),chosen_lag_exact=exact(before[:,0],after[:,0]),
        non_first_lag_frames=int(np.count_nonzero(outside)),non_first_lag_Hz_period_exact=outside_exact,
        selected_first_lag_frames=int(np.count_nonzero(first_mask)),
        first_lag_actual_Hz_period_finite=finite,first_lag_periods_physically_bounded=physical,
        first_lag_ON_period_not_greater_than_OFF=direction,first_lag_ON_period_in_allowed_bound=allowed,
        physical_period_bounds_samples=[physical_low,physical_high],
        allowed_first_lag_period_bounds_samples=[bound_low,float(first)+.5],
        actual_Hz_or_period_changed_frames=int(np.count_nonzero(pair_changed)),
        actual_changed_outside_first_lag_frames=int(np.count_nonzero(bad)),
        first12_outside_first_lag_changed_frames=[int(i)for i in np.flatnonzero(bad)[:12]],
        Python_formula_recomputation_is_diagnostic_not_exact_contracted_CPP_oracle=True)


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact root-reviewed69 plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound69 recipe/tools changed')
    for item in p['inputs']+[p['compiler']]:
        need(identity(item['path']) == item, 'Bound69 input changed: '+item['path'])
    old,fixtures,metrics,policy,m,hash_helper = modules()
    need(m['inv'].inventory(Path(p['source_snapshot'])) == p['candidate_inventory']
         and m['inv'].inventory(Path(p['include'])) == p['header_inventory']
         and m['inv'].inventory(Path(p['baseline_source'])) == p['baseline_inventory'],
         'Frozen69/original68/runtime58 changed')
    need(p['builds']==6 and p['captures']==270 and p['cases']==45
         and len(p['fixtures'])==45 and p['roles']==list(ROLES), 'Fixed69 cohort changed')
    sealed = json.loads(BASE_RESULT.read_text())
    original = {(row['id'],row['FP']):row for row in sealed['cases']}
    schema = json.loads(Path(p['observer_schema']['path']).read_text())
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh69 result root required')
    out.mkdir(parents=True)
    report = dict(schema='voxshift-adaptive69-boundary-result-v1',status='started',plan=identity(args.plan),
        builds=[],preprocessor=[],cases=[],checks=[],failures=[],captures_completed=0,
        private_audio=False,device=False,CPU_timing=False,audio_retained=False,
        omitted_runtime_capture_claimed=False,production_changed=False)
    save = lambda: write_json(out/'result.json',report)
    def check(value,label,critical=False,**context):
        row = dict(passed=bool(value),label=label,critical=critical,**context)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        if critical:
            need(value,label)
    started = time.monotonic()
    deadline = started+p['bounds']['outer_seconds']
    work = None
    mapping = None
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum,frame):
        raise TimeoutError('Declared600second69 bound expired; incomplete suffix retained')
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        need(left>0., 'Declared69 window exhausted')
        return min(float(limit),left)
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
            need(m['inv'].inventory(sdk/'plugins/VoxShift/src') == p['candidate_inventory']
                 and all(m['inv'].inventory(sdk/key)==value for key,value in p['support_inventory'].items()),
                 'Actual exported69 source/support differs')
            index = {name:i for i,name in enumerate(p['columns'])}
            protected = [index[name] for name in p['protected_columns']]
            for fp in p['FP']:
                common = [p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',
                    *p['flags'],*fp['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                    '-isystem',p['compiler_system_include'],'-I'+str(sdk/'plugins/VoxShift/src'),
                    '-I'+str(sdk/'framework'),'-I'+str(work/'include')]
                cpp = dict(FP=fp['id'],translation_unit_sha256=sha256(probe),comparisons=[])
                report['preprocessor'].append(cpp)
                digests = []
                for label,value in (('omitted',None),('OFF',0),('invalid',2)):
                    argv = [*common,'-DVOXSHIFT_REENTRY56_TRACE=1']
                    if value is not None:
                        argv += ['-D'+MACRO+'='+str(value)]
                    argv += ['-E','-P',str(probe)]
                    child = run_case(argv,capture_output=True,text=True,
                        timeout=remaining(p['bounds']['preprocess_seconds']))
                    record = dict(role=label,argv=argv,returncode=child.returncode,
                        stdout_bytes=len(child.stdout.encode()),stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(),
                        stderr=child.stderr,binary_emission_requested=False)
                    cpp['comparisons'].append(record)
                    if value == 2:
                        check(child.returncode != 0 and 'Yin_range_boundary_requires_0_or_1' in child.stderr,
                            'Invalid2 preprocessor rejection',FP=fp['id'],critical=True)
                    else:
                        child.check_returncode()
                        digests.append(record['stdout_sha256'])
                    del child
                check(digests[0]==digests[1], 'Default omitted/explicit0 full preprocessed TU exact',
                      FP=fp['id'],critical=True)
                binaries = {}
                for role in p['roles']:
                    name = fp['id']+'-'+role['id']
                    binary = work/name
                    dep = out/(name+'.d')
                    flags = [*p['flags'],*fp['flags'],'-D'+MACRO+'='+str(role['selector'])]
                    binding = m['dependencies'].Role(name,sdk,work/'include',RUNTIME,
                        tuple(flags),p['candidate_inventory'],p['header_inventory'],p['support_inventory'])
                    argv = [*common,'-D'+MACRO+'='+str(role['selector']),
                        '-DVOXSHIFT_REENTRY56_TRACE='+str(role['trace']),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row = dict(id=name,FP=fp['id'],role=role,argv=argv)
                    report['builds'].append(row)
                    save()
                    child = run_case(argv,capture_output=True,text=True,
                        timeout=remaining(p['bounds']['compile_seconds']))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    save()
                    child.check_returncode()
                    row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(
                        dep,binding,extra_sources={probe:sha256(probe)}))
                    binaries[role['id']] = binary
                    save()
                for spec,recipe in zip(fixtures.SPECS,p['fixtures']):
                    audio,truth,generated = fixtures.generate(spec)
                    need(generated==recipe, 'Prospective69 input/truth bytes changed')
                    case = dict(id=recipe['id'],FP=fp['id'],input=recipe,roles=[])
                    report['cases'].append(case)
                    with audio_workspace() as scratch:
                        case['owned_workspace'] = str(scratch)
                        off_refinement = None
                        for role in p['roles']:
                            traced = role['trace']
                            trace = scratch/'trace.f64'
                            tables = Path(str(trace)+'.tables56')
                            sidecar = Path(str(trace)+schema['suffix'])
                            meta = scratch/'metadata.json'
                            argv = [str(binaries[role['id']]),str(recipe['rate']),'128',str(trace) if traced else '-',
                                str(meta),*[format(float(np.float32(v)),'.9g') for v in recipe['controls']]]
                            report['active_capture'] = dict(id=recipe['id'],FP=fp['id'],role=role['id'])
                            save()
                            output = render_float32(argv,audio,timeout=remaining(p['bounds']['capture_seconds']))
                            metadata = json.loads(meta.read_text())
                            digest = old.digest(output,'<f4')
                            row = dict(role=role['id'],selector=role['selector'],TRACE=traced,argv=argv,
                                complete_PCM_sha256=digest,metadata=metadata)
                            case['roles'].append(row)
                            report['captures_completed'] += 1
                            mode = 1 if recipe['id']=='primary1000-quantize' else 2 if recipe['id']=='primary1000-robot' else 0
                            expected = dict(gain=p['accepted_gain_by_FP'][fp['id']],pitch=0 if mode else -12,
                                formant=0 if mode else -3,mode=mode,drive=0,mix=1,link=False,bypass=False)
                            check(output.shape==audio.shape and np.isfinite(output).all()
                                and metadata['rate']==recipe['rate'] and metadata['block']==128
                                and metadata['frames']==len(audio) and metadata['latency_samples']==0
                                and metadata['timed'] is False and metadata['trace_enabled'] is bool(traced)
                                and metadata['range_boundary_selector']==role['selector']
                                and metadata['trace_rows']==(len(audio) if traced else 0)
                                and metadata['trace_columns']==p['columns'] and metadata['trace_column_count']==169
                                and metadata['analysis_band_hz']==[70,min(15000.,recipe['rate']*.475)]
                                and metadata['minimum_render_pitch_hz']==110 and metadata['engine_controls']==expected
                                and np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()
                                    == np.asarray(recipe['controls'],dtype='<f4').tobytes()
                                and metadata['fp_environment']['caller_controls_preserved']
                                and metadata['fp_environment']['callback_controls_stable'],
                                'Complete69 output/setup/FP metadata',critical=True,id=recipe['id'],FP=fp['id'],role=role['id'])
                            check(metadata['trough68']['enabled'] is bool(traced)
                                and metadata['trough68']['truth_input'] is False
                                and (bool(traced) or not trace.exists() and not tables.exists() and not sidecar.exists()),
                                'TRACE0 observation-free; no processor truth',critical=True,id=recipe['id'],FP=fp['id'],role=role['id'])
                            if role['id']=='ON-TRACE1':
                                check(case['roles'][-2]['role']=='ON-TRACE0'
                                    and case['roles'][-2]['complete_PCM_sha256']==digest,
                                    'ON TRACE0/1 complete PCM exact before interpretation',critical=True,
                                    id=recipe['id'],FP=fp['id'])
                            if traced and recipe['id'] in PRIMARY:
                                row['independent_output_pitch'] = output_pitch(output,recipe['rate'],PRIMARY[recipe['id']])
                            del output
                            if traced:
                                need(trace.stat().st_size==len(audio)*169*8, 'Complete169 trace geometry required')
                                mapping = np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),169))
                                check(np.array_equal(mapping[:,index['frame']],np.arange(len(audio)))
                                    and np.array_equal(mapping[:,index['h56_clock']],np.arange(1,len(audio)+1)),
                                    'Complete chronological actual observer',critical=True,id=recipe['id'],FP=fp['id'],role=role['id'])
                                quality = metrics.summarize(mapping,p['columns'],truth,recipe)
                                collector = policy.Publication69(recipe['rate'],truth,mapping,p['columns'],
                                    primary=recipe['id'] in PRIMARY)
                                troughs = metrics.trough_summary(sidecar,metadata['trough68'],mapping,p['columns'],truth,
                                    quality,schema,publication_observer=collector)
                                row.update(all169_sha256=sha256(trace),protected169_sha256=hash_helper.trace_hash(mapping,protected),
                                    current_tables_sha256=sha256(tables),current_tables_bytes=tables.stat().st_size,
                                    raw_trough_sidecar_sha256=sha256(sidecar),raw_trough_sidecar_bytes=sidecar.stat().st_size,
                                    quality=quality,trough_diagnostics=troughs,boundary_diagnostics=collector.result())
                                actual = np.ascontiguousarray(mapping[:,[index[name] for name in
                                    ('yin_selected_integer_lag','selection_hz','selection_period_samples')]])
                                if role['selector']==0:
                                    off_refinement = actual
                                else:
                                    need(off_refinement is not None,'Actual OFF refinement projection required')
                                    row['actual_refinement_gate'] = actual_refinement(off_refinement,actual,
                                        float(recipe['rate']),int(metadata['trough68']['minimum_lag']))
                                    check(row['actual_refinement_gate']['passed'],
                                        'Actual per-frame refinement restricted to allowed first-lag bound',
                                        id=recipe['id'],FP=fp['id'])
                                del actual
                                check(troughs['full_curve_and_all_troughs_accounted'],
                                    'All actual publication curves/troughs accounted',critical=True,
                                    id=recipe['id'],FP=fp['id'],role=role['id'])
                                check(all(value==0. for value in quality['safety'].values()),
                                    'All four renderer safety maxima zero',id=recipe['id'],FP=fp['id'],role=role['id'])
                                mapping._mmap.close()
                                mapping = None
                                trace.unlink(); tables.unlink(); sidecar.unlink()
                            save()
                        off,on0,on = case['roles']
                        if recipe['cohort']=='original20':
                            previous = original[(recipe['id'],fp['id'])]
                            check(all(off[key]==previous[key] for key in ('complete_PCM_sha256','all169_sha256',
                                    'current_tables_sha256','current_tables_bytes','raw_trough_sidecar_sha256','raw_trough_sidecar_bytes')),
                                'OFF whole PCM/all169/tables/raw sidecar exact to sealed68',id=recipe['id'],FP=fp['id'])
                        before,after = off['boundary_diagnostics'],on['boundary_diagnostics']
                        check(off['protected169_sha256']==on['protected169_sha256']
                            and before['raw_rank_projection_sha256']==after['raw_rank_projection_sha256']
                            and off['trough_diagnostics']['complete_curve_canonical_Float64_sha256']
                                ==on['trough_diagnostics']['complete_curve_canonical_Float64_sha256']
                            and before['actual_refinement_activation_publications']==after['actual_refinement_activation_publications'],
                            'OFF/ON raw curves/provider/integer confidence/rank/clocks exact',id=recipe['id'],FP=fp['id'])
                        if before['actual_refinement_activation_publications']==0:
                            check(all(off[key]==on[key] for key in ('complete_PCM_sha256','all169_sha256',
                                    'current_tables_sha256','current_tables_bytes','raw_trough_sidecar_sha256','raw_trough_sidecar_bytes')),
                                'Inactive refinement whole PCM/allstate/table/sidecar exact',id=recipe['id'],FP=fp['id'])
                        if recipe['cohort']=='original20':
                            case['original20_error_gate'] = no_added_error(off['quality'],on['quality'])
                            check(case['original20_error_gate']['passed'], 'Original20 no added wrong35/inactive confirmations',
                                id=recipe['id'],FP=fp['id'])
                        if recipe['id'] in PRIMARY:
                            precision = after['primary_first_lag_precision']
                            for stream in ('selected','confirmed'):
                                value = precision[stream]
                                check(value['count']>0 and value['all_eligible_publications_accounted']
                                    and value['invalid_available_frequency_publications']==0
                                    and value['median_absolute_error_cents']<5.
                                    and value['maximum_absolute_error_cents']<5.,
                                    'Primary1k eligible first-lag '+stream+' all-publication median/max<5c',
                                    id=recipe['id'],FP=fp['id'])
                            for item in on['independent_output_pitch']:
                                check(item['passed'],'Primary mode independent actual-output error<5c',
                                    id=recipe['id'],FP=fp['id'],channel=item['channel'])
                        off_refinement = None
                    case['owned_workspace_removed'] = not scratch.exists()
                    report['active_capture'] = None
                    save()
            need(len(report['builds'])==6 and report['captures_completed']==270 and len(report['cases'])==90,
                 'Full45/bothFP/three-role cohort incomplete')
            for item in p['inputs']:
                need(identity(item['path'])==item, 'Bound69 input changed during execution')
            report.update(status='complete_all_quality_outcomes_retained',passed=not report['failures'],
                production_acceptance_claimed=False,CPU_deadline_acceptance_claimed=False,
                complete_cohort=True,all_declared_quality_gates_passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,
            error_type=type(error).__name__,error=str(error),complete_cohort=False)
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
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':
    main()
