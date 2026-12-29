"""Baseline-only adaptive pitch diagnosis with known synthetic source F0.

DSP Lab supplies signals, transport, process/workspace ownership and hashes.
VoxShift owns fixtures, actual renderer settings, observer and classification.
No private audio, candidate selector, timer, device or listening operation.
"""
from pathlib import Path
import argparse, importlib.util, json, resource, shutil, signal, sys, time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OWN = ROOT / 'evidence/adaptive68'
ANCESTRY = ROOT / 'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
CALIBRATION = ROOT / 'evidence/blocked-pitch/dropout42/evidence-cache66-natural-plan02/plan.json'
SOURCE = Path('plugins/VoxShift/src')
PROBE = HERE / 'observer68.cpp'
SCHEMA = HERE / 'sidecar-schema.json'
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
TRACKER = '6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e'
CONTROLS = [.583333313, 0., .375, 0., 0., 0., 1., 0.]
BRIDGE = ROOT / 'research/blocked-pitch/dropout42/evidence-cache66/bridge66.py'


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
    fixtures = load(HERE / 'fixtures68.py', 'fixtures68')
    metrics = load(HERE / 'metrics68.py', 'adaptive68_metrics')
    bridge = load(BRIDGE, 'adaptive68_existing_bridge')
    return fixtures, metrics, bridge.helpers()


def prepare(args):
    need(toolchain()['source_commit'] == TOOLS, 'Immutable tools316 required')
    fixtures, metrics, m = modules()
    ancestor = json.loads(ANCESTRY.read_text())
    calibration = json.loads(CALIBRATION.read_text())
    observer_schema = json.loads(SCHEMA.read_text())
    need(sha256(PROBE) == observer_schema['observer']['sha256']
        and sha256(HERE/'generate_observer68.py') == observer_schema['generator']['sha256']
        and load(HERE/'generate_observer68.py','adaptive68_observer_generator').build() == PROBE.read_text(),
        'Exact mechanically derived const-observer/schema required')
    live = ROOT / SOURCE
    need(sha256(live / 'AdaptiveVoiceTracker.h') == TRACKER, 'Exact maintained default-off tracker required')
    need(ancestor['runtime_source_commit'] == RUNTIME and len(ancestor['flags']) == 32,
         'Actual full32/runtime58 required')
    need(m['inv'].inventory(Path(ancestor['include'])) == ancestor['header_inventory'], 'Archived runtime58 changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh quality plan root required')
    out.mkdir(parents=True)
    freeze = out / 'freeze'
    freeze.mkdir()
    for name, origin in [('source',live), ('include',Path(ancestor['include']))]:
        shutil.copytree(origin, freeze / name)
        need(m['inv'].inventory(origin) == m['inv'].inventory(freeze / name), 'Frozen source copy differs')
    source_inventory = m['inv'].inventory(freeze / 'source')
    smoke = metrics.classify(np.array([220.]*5+[440.]*5+[0.]*5),
        np.array([True]*10+[False]*5), np.full(15,110.), np.ones(15,dtype=bool))
    need(smoke['wrong_over35c_frames'] == 10 and smoke['octave_up1200_plusminus35c_frames'] == 5
        and smoke['two_octaves_up2400_plusminus35c_frames'] == 5
        and smoke['pitch_unavailable_on_active_frames'] == 5,
        'In-memory octave/unavailable classification smoke failed')
    rows = []
    for spec in fixtures.SPECS:
        source, truth, recipe = fixtures.generate(spec)
        rows.append(recipe)
        need(source.shape == (fixtures.FRAMES,2) and truth.shape == (fixtures.FRAMES,), 'Fixed source/truth geometry changed')
    inputs = [Path(__file__), HERE/'fixtures68.py', HERE/'metrics68.py', PROBE, SCHEMA,
        HERE/'generate_observer68.py', ANCESTRY, CALIBRATION, BRIDGE,
        ROOT/'tests/adaptive_voice_tracker_probe.cpp', ROOT/'tests/rolling100_037_adaptive_probe.cpp',
        ROOT/'tests/test_adaptive_voice_tracker.py', ROOT/'tests/rolling100_037_adaptive_integration.py',
        ROOT/'research/blocked-pitch/dropout42/production-released-entry56-vocals/observer56.cpp',
        ROOT/'research/blocked-pitch/worker41/loading41.py', ROOT/'research/blocked-pitch/worker41/heap_bridge41.py',
        ROOT/'research/blocked-pitch/opt40/preserve40.py']
    p = dict(schema='voxshift-adaptive68-known-source-baseline-plan-v1',
        status='prepared_in_memory_synthetic_hashes_no_compile_or_capture',
        recipe=identity(__file__), inputs=[identity(path) for path in inputs], tools=toolchain(),
        source_snapshot=str(freeze/'source'), baseline_inventory=source_inventory,
        include=str(freeze/'include'), header_inventory=ancestor['header_inventory'],
        runtime_source_commit=RUNTIME, flags=ancestor['flags'] + ['-DVOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=0'],
        compiler=ancestor['compiler'], compiler_system_include=ancestor['compiler_system_include'],
        base_sdk=ancestor['base_sdk'], support_inventory=ancestor['support_inventory'],
        observer=identity(PROBE), observer_schema=identity(SCHEMA),
        metric_schema_smoke=dict(one_octave_frames=5,two_octave_frames=5,unavailable_frames=5,
            wrong_over35c_frames=10,no_audio_decode_host_or_compile=True),
        columns=ancestor['columns'], controls=CONTROLS,
        accepted_gain_by_FP=calibration['accepted_gain_by_FP'],
        FP=[dict(id='production',flags=[]), dict(id='off',flags=['-ffp-contract=off'])],
        TRACE=[0,1], builds=4, captures=80, cases_per_FP=20,
        rate=fixtures.RATE, block=fixtures.BLOCK, fixtures=rows,
        analysis=dict(band_hz=[70,15000], reference='Actual rollingSettings stableEnergyChannel, coherent stereo input.',
            filter='Actual RealtimeEngine::Section with float vox::pi; no historical80/10k/double-tau helper used.',
            history='Full65..1000 search and one-period low-note window, original confidence .90/two estimates/35c stability retained.',
            controls='Fixed original Deep House Drive0/wet100/Output-3dB normalized Floats; no truth enters the processor.',
            no_ranker_or_admission_change=True),
        classification=dict(all_startup_body_zero_tail_and_framing_counted=True,
            unavailable_separate_from_wrong=True, error_bounds_cents=[20,35],
            exact_octave_bins_cents=[-2400,-1200,1200,2400], octave_bin_half_width_cents=35,
            legacy_octave_marker_abs_cents=[1050,1350],
            ratio_events=[.25,1./3.,.5,2./3.,.75,4./3.,1.5,2.,3.,4.],
            per_known_event_first_correct_first10ms_run_last_wrong_and_final10ms_run=True,
            source_and_confirmation_states_separate=True, no_pitch_output_is_not_silent_audio=True,
            carrier_requires_actual_valid_rendered_model=True,
            instantaneous_truth_comparison='Glide/vibrato errors include estimator/history and carrier smoothing lag; they are not independently proof of an octave mistake. No truth-time shift is fitted.',
            truth_semantics='Primitive F0 where authored; pureH4truth440, missingH2+H3truth110, dominancefundmin.015. Additive-noise case has authored carrier truth, not full-waveform periodicity.',
            no_fitted_gain_phase_delay_or_normalization=True),
        diagnostics=dict(actual_raw_YIN_publications_only=True, all_bounded_troughs_no_silent_cap=True,
            full_curve_hash_and_counts_retained=True, first_wrong35_publication_examples=12,
            first_confirmation_withdrawal_examples=12, first_ratio_transition_examples=24,
            truth_remains_python_side=True, require_TRACE0_TRACE1_complete_PCM_exact_before_interpretation=True,
            missing_publication_context_is_explicit=True),
        quality_interpretation='Baseline characterization only. Structural checks may pass with inherited wrong/absent pitch, octave flips and delayed releases; all quality outcomes remain visible.',
        bounds=dict(outer_seconds=600,compile_seconds=90,capture_seconds=60,serial=True),
        private_audio=False, device=False, CPU_timing=False, candidate=False,
        cleanup='DSP Lab owns binaries/source/headers/PCM/169trace/table/troughJSONL bulk; retain scalar hashes/counts and prospectively bounded witnesses only.')
    shutil.copyfile(__file__, out/'baseline68.used.py')
    write_json(out/'plan.json', p)
    print(json.dumps(identity(out/'plan.json')))


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact root-reviewed baseline plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == identity(__file__) and p['tools'] == toolchain(), 'Bound recipe/tools changed')
    for item in p['inputs'] + [p['compiler']]:
        need(identity(item['path']) == item, 'Bound baseline diagnostic input changed')
    fixtures, metrics, m = modules()
    need(m['inv'].inventory(Path(p['source_snapshot'])) == p['baseline_inventory']
        and m['inv'].inventory(Path(p['include'])) == p['header_inventory'], 'Frozen baseline/runtime changed')
    need(p['builds'] == 4 and p['captures'] == 80 and len(p['fixtures']) == 20
        and p['TRACE'] == [0,1], 'Fixed baseline diagnostic cohort changed')
    schema = json.loads(Path(p['observer_schema']['path']).read_text())
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh baseline result root required')
    out.mkdir()
    report = dict(schema='voxshift-adaptive68-known-source-baseline-result-v1',status='started',
        plan=identity(args.plan),builds=[],cases=[],checks=[],failures=[],captures_completed=0,
        private_audio=False,device=False,CPU_timing=False,candidate=False,audio_retained=False)
    save = lambda: write_json(out/'result.json',report)
    def check(value,label,**context):
        row = dict(passed=bool(value),label=label,**context)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        need(value,label)
    started = time.monotonic()
    deadline = started+p['bounds']['outer_seconds']
    work = None
    mapping = None
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum,frame):
        raise TimeoutError('Declared baseline diagnostic bound expired; incomplete suffix retained')
    def remaining(limit):
        left = deadline-time.monotonic()-2.
        need(left > 0., 'Baseline diagnostic window exhausted')
        return min(float(limit),left)
    signal.signal(signal.SIGALRM,expired)
    signal.alarm(p['bounds']['outer_seconds'])
    resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            sdk = work/'sdk'
            shutil.copytree(p['base_sdk'],sdk)
            shutil.rmtree(sdk/SOURCE)
            shutil.copytree(p['source_snapshot'],sdk/SOURCE)
            shutil.copytree(p['include'],work/'include')
            probe = work/'observer68.cpp'
            shutil.copyfile(p['observer']['path'],probe)
            need(m['inv'].inventory(sdk/SOURCE) == p['baseline_inventory']
                and all(m['inv'].inventory(sdk/k) == v for k,v in p['support_inventory'].items()),
                'Actual source/support snapshot changed')
            for fp in p['FP']:
                binaries = {}
                flags = [*p['flags'],*fp['flags']]
                binding = m['dependencies'].Role(fp['id'],sdk,work/'include',RUNTIME,
                    tuple(flags),p['baseline_inventory'],p['header_inventory'],p['support_inventory'])
                for traced in p['TRACE']:
                    name = fp['id']+'-'+str(traced)
                    binary = work/name
                    dep = out/(name+'.d')
                    argv = [p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*flags,
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE='+str(traced),
                        '-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),
                        '-I'+str(sdk/'framework'),'-I'+str(work/'include'),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row = dict(id=name,argv=argv)
                    report['builds'].append(row)
                    save()
                    child = run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['compile_seconds']))
                    row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
                    save()
                    child.check_returncode()
                    row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(
                        dep,binding,extra_sources={probe:sha256(probe)}))
                    binaries[traced] = binary
                    save()
                for spec,recipe in zip(fixtures.SPECS,p['fixtures']):
                    source,truth,generated = fixtures.generate(spec)
                    need(generated == recipe, 'Prospective source/truth fixture bytes changed')
                    case = dict(id=recipe['id'],FP=fp['id'],input=recipe,captures=[])
                    report['cases'].append(case)
                    save()
                    with audio_workspace() as scratch:
                        case['owned_workspace'] = str(scratch)
                        trace = scratch/'trace.f64'
                        tables = Path(str(trace)+'.tables56')
                        sidecar = Path(str(trace)+schema['suffix'])
                        pair = []
                        for traced in p['TRACE']:
                            meta = scratch/('meta-'+str(traced)+'.json')
                            argv = [str(binaries[traced]),'44100','128',str(trace) if traced else '-',str(meta),
                                *[format(float(np.float32(v)),'.9g') for v in p['controls']]]
                            report['active_capture'] = dict(id=recipe['id'],FP=fp['id'],TRACE=traced)
                            save()
                            output = render_float32(argv,source,timeout=remaining(p['bounds']['capture_seconds']))
                            metadata = json.loads(meta.read_text())
                            digest = fixtures.digest(output,'<f4')
                            pair.append(digest)
                            case['captures'].append(dict(TRACE=traced,argv=argv,complete_PCM_sha256=digest,metadata=metadata))
                            report['captures_completed'] += 1
                            expected = dict(gain=p['accepted_gain_by_FP'][fp['id']],pitch=-12,formant=-3,
                                link=False,mode=0,drive=0,mix=1,bypass=False)
                            check(output.shape == source.shape and np.isfinite(output).all()
                                and metadata['rate'] == 44100 and metadata['block'] == 128
                                and metadata['frames'] == len(source) and metadata['latency_samples'] == 0
                                and metadata['timed'] is False and metadata['trace_enabled'] is bool(traced)
                                and metadata['trace_rows'] == (len(source) if traced else 0)
                                and metadata['trace_columns'] == p['columns'] and metadata['trace_column_count'] == 169
                                and metadata['analysis_band_hz'] == [70,15000]
                                and metadata['minimum_render_pitch_hz'] == 110 and metadata['engine_controls'] == expected
                                and np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()
                                    == np.asarray(p['controls'],dtype='<f4').tobytes()
                                and metadata['fp_environment']['caller_controls_preserved']
                                and metadata['fp_environment']['callback_controls_stable'],
                                'Complete output/setup/FP metadata',id=recipe['id'],FP=fp['id'],TRACE=traced)
                            check(metadata['trough68']['enabled'] is bool(traced)
                                and metadata['trough68']['truth_input'] is False
                                and (bool(traced) or not trace.exists() and not tables.exists() and not sidecar.exists()),
                                'TRACE0 observation-free; no processor truth input',id=recipe['id'],FP=fp['id'],TRACE=traced)
                            del output
                        check(pair[0] == pair[1] and trace.stat().st_size == len(source)*169*8,
                            'Diagnostic TRACE0/1 complete PCM exact before interpretation',id=recipe['id'],FP=fp['id'])
                        mapping = np.memmap(trace,dtype='=f8',mode='r',shape=(len(source),169))
                        index = {name:i for i,name in enumerate(p['columns'])}
                        check(np.array_equal(mapping[:,index['frame']],np.arange(len(source)))
                            and np.array_equal(mapping[:,index['h56_clock']],np.arange(1,len(source)+1)),
                            'Complete chronological actual observer',id=recipe['id'],FP=fp['id'])
                        quality = metrics.summarize(mapping,p['columns'],truth,recipe)
                        troughs = metrics.trough_summary(sidecar,metadata['trough68'],mapping,p['columns'],truth,quality,schema)
                        case.update(complete_PCM_sha256=pair[0],all169_sha256=sha256(trace),
                            current_tables_sha256=sha256(tables),current_tables_bytes=tables.stat().st_size,
                            raw_trough_sidecar_sha256=sha256(sidecar),raw_trough_sidecar_bytes=sidecar.stat().st_size,
                            quality=quality,trough_diagnostics=troughs)
                        check(troughs['full_curve_and_all_troughs_accounted'],
                            'Complete publication curve/trough accounting',id=recipe['id'],FP=fp['id'])
                        mapping._mmap.close()
                        mapping = None
                        trace.unlink()
                        tables.unlink()
                        sidecar.unlink()
                        save()
                    case['owned_workspace_removed'] = not scratch.exists()
                    report['active_capture'] = None
                    save()
            need(len(report['builds']) == p['builds'] and report['captures_completed'] == p['captures']
                and len(report['cases']) == 40, 'Fixed20/bothFP/pairedTRACE cohort incomplete')
            for item in p['inputs']:
                need(identity(item['path']) == item,'Bound diagnostic input changed during execution')
            report.update(status='complete_baseline_quality_findings_retained',structural_checks_passed=not report['failures'],
                quality_acceptance_claimed=False,passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error))
        raise
    finally:
        if mapping is not None:
            mapping._mmap.close()
        signal.alarm(0)
        signal.signal(signal.SIGALRM,old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase', required=True)
    q = sub.add_parser('prepare')
    q.add_argument('--output', type=Path, required=True)
    q = sub.add_parser('execute')
    q.add_argument('--plan', type=Path, required=True)
    q.add_argument('--reviewed-plan-sha', required=True)
    q.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
