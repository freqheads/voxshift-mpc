"""Exact natural full-engine bridge for the optional evidence aggregate cache.

This consumer recipe reuses the unchanged 169-column observer56, frozen60
original-input recipe, existing VoxShift source/dependency proofs and DSP Lab
host/process/workspace APIs. Preparation never decodes audio or runs a host.
No device, listening key, normalization, fitting, pin or default change.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, json, resource, shutil, signal, sys, time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[4]
OWN = ROOT / 'evidence/blocked-pitch/dropout42'
DROP = ROOT / 'research/blocked-pitch/dropout42'
ANCESTRY = OWN / 'prediction60-completion-plan06/plan.json'
SNAPSHOT = OWN / 'evidence-cache66-natural-plan01/baseline-snapshot.json'
SNAPSHOT_SHA = '52b420fc35e146be3c18ddc589ebd80e76c04f7864f2f85e1bc9982ed50a2e1a'
INPUT_RECIPE = ANCESTRY.parent / 'experiment60.used.py'
PROBE = DROP / 'production-released-entry56-vocals/observer56.cpp'
INVENTORY = ROOT / 'research/blocked-pitch/worker41/loading41.py'
DEPENDENCIES = ROOT / 'research/blocked-pitch/worker41/heap_bridge41.py'
PRESERVE = ROOT / 'research/blocked-pitch/opt40/preserve40.py'
TARGET = 'AdaptiveVoiceTracker.h'
FLAG = '-DVOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE='
TOOLS = '3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME = '58b0d3df78611089b80d910fad3a3295360c69d2'
FP_DIAGNOSIS = OWN / 'evidence-cache66-natural-run01/fp-control-diagnosis.json'
FP_DIAGNOSIS_SHA = 'ad9b254bfa7d81491a9bb6b8606fe6647ba966bceead94eba1e2ee90f5e48991'
SOURCE = Path('plugins/VoxShift/src')
ROLES = [dict(id='literal', candidate=False, cache=0),
         dict(id='candidateOFF', candidate=True, cache=0),
         dict(id='candidateON', candidate=True, cache=1)]


def need(value, message):
    if not value:
        raise ValueError(message)


def ident(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def helpers():
    # Import definitions only; historical bindings()/setup() intentionally
    # enforce their old live source and are neither called nor monkey-patched.
    return dict(inv=load(INVENTORY, 'cache66_inventory'),
                dependencies=load(DEPENDENCIES, 'cache66_dependencies'),
                inputs=load(INPUT_RECIPE, 'cache66_frozen_inputs'))


def prepare(args):
    need(toolchain()['source_commit'] == TOOLS, 'Exact tools316 required')
    need(sha256(SNAPSHOT) == SNAPSHOT_SHA, 'Exact pre-edit mono baseline required')
    m = helpers()
    base = json.loads(ANCESTRY.read_text())
    snap = json.loads(SNAPSHOT.read_text())
    baseline = Path(snap['frozen_source'])
    need(m['inv'].inventory(baseline) == snap['source_inventory'], 'Pre-edit baseline changed')
    live = ROOT / SOURCE
    candidate = m['inv'].inventory(live)
    changed = [name for name in candidate if candidate[name] != snap['source_inventory'].get(name)]
    need(set(candidate) == set(snap['source_inventory']) and changed == [TARGET],
         'Only AdaptiveVoiceTracker.h may change in this sound-preserving bridge')
    need(sha256(live / TARGET) == args.candidate_sha, 'Exact frozen cache candidate required')
    need('#define VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE 0' in (live / TARGET).read_text(),
         'Evidence cache must remain default off')
    need(base['runtime_source_commit'] == RUNTIME and len(base['flags']) == 32
         and not any(flag.startswith(FLAG) for flag in base['flags'])
         and m['inv'].inventory(Path(base['include'])) == base['header_inventory'],
         'Unchanged actual runtime58/full32 composition required')
    need(sha256(FP_DIAGNOSIS) == FP_DIAGNOSIS_SHA, 'Reviewed baseline FP-control diagnosis required')
    calibration = json.loads(FP_DIAGNOSIS.read_text())
    need(calibration['normalized_Float_controls_equal']
         and list(calibration['only_engine_control_difference']) == ['gain']
         and calibration['gain_Float32_bits']['difference'] == 1,
         'Only the independently diagnosed exact gain metadata may differ by FP policy')
    gains = dict(zip(('production', 'off'), calibration['only_engine_control_difference']['gain']))
    need(all(f['accepted_physical_controls']['gain'] == gains['production'] for f in base['fixtures']),
         'Declared original production gain changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not (out / 'plan.json').exists(), 'Fresh owned plan required')
    out.mkdir(exist_ok=True)
    freeze = out / 'freeze'
    freeze.mkdir(exist_ok=True)
    frozen_candidate = freeze / 'candidate'
    shutil.copytree(live, frozen_candidate)
    shutil.copytree(base['include'], freeze / 'include')
    need(m['inv'].inventory(frozen_candidate) == candidate
         and m['inv'].inventory(freeze / 'include') == base['header_inventory'],
         'Frozen candidate/runtime differs')
    bound = [Path(__file__), SNAPSHOT, ANCESTRY, INPUT_RECIPE, PROBE,
             INVENTORY, DEPENDENCIES, PRESERVE, FP_DIAGNOSIS,
             Path(calibration['result']['path'])]
    p = dict(schema='voxshift-evidence-cache66-natural-plan-v1',
        status='prepared_no_audio_decode_compile_or_capture', recipe=ident(__file__),
        inputs=[ident(path) for path in bound], tools=toolchain(),
        source_snapshot=str(baseline), baseline_inventory=snap['source_inventory'],
        candidate_source=str(frozen_candidate), candidate_inventory=candidate,
        candidate_sha=args.candidate_sha, include=str(freeze / 'include'),
        header_inventory=base['header_inventory'], runtime_source_commit=RUNTIME,
        flags=base['flags'], compiler=base['compiler'],
        compiler_system_include=base['compiler_system_include'],
        base_sdk=base['base_sdk'], support_inventory=base['support_inventory'],
        probe=ident(PROBE), columns=base['columns'], roles=ROLES,
        FP=[dict(id='production', flags=[]), dict(id='off', flags=['-ffp-contract=off'])],
        TRACE=[0, 1], fixtures=base['fixtures'], builds=12, captures=24,
        accepted_gain_by_FP=gains, FP_control_calibration=ident(FP_DIAGNOSIS),
        FP_calibration_scope='Same normalized Float controls; only exact accepted gain metadata follows the frozen same-compiler literal for each contraction policy. No audio scaling, fitting or numeric tolerance.',
        timeline=dict(rate=44100, block=128, history='Original full bodies, one-second zero suffix and original 128-frame framing; fresh engine each capture; original explicit startup resets.',
            controls='Accepted original Pitch-12/Formant-3, Drive0, wet100, Output-3dB; exact normalized Float readbacks.',
            latency_samples=0, analysis_only_band_hz=[70, 15000], minimum_render_pitch_hz=110),
        exact_gates=['Each TRACE0/TRACE1 complete PCM pair exact',
            'Literal/candidateOFF/candidateON complete raw stereo Float32 PCM exact within each FP policy',
            'All169 complete observer columns, including NaN bits, exact within each FP policy',
            'Every current source/target table header and sample byte exact',
            'Accepted controls, timeline, actual rolling setup and FP lifecycle verified',
            'No model/filter/future-read/stale-read failure; ordinary reader/stem witnesses true'],
        synthetic_scope='Separate efficiency-owner probe covers exact aggregate result fields, reset, controls and callback partitions; this natural observer has fixed controls and startup resets only.',
        bounds=dict(outer_seconds=600, compile_seconds=60, capture_seconds=90, serial=True),
        private_audio='Only already-local development clips splice-04/splice-06. No reserved partition, transfers, keys or retained audio.',
        no_phase61_source63_joint64=True, no_device=True, CPU_timing=False,
        cleanup='DSP Lab-owned complete SDK/source/include/bin/PCM/169trace/tables scratch removed; retain JSON/source identities/commands/depfiles only.')
    shutil.copyfile(__file__, out / 'bridge66.used.py')
    write_json(out / 'plan.json', p)
    print(json.dumps(ident(out / 'plan.json')))


def execute(args):
    need(sha256(args.plan) == args.reviewed_plan_sha, 'Exact root-reviewed plan required')
    p = json.loads(args.plan.read_text())
    need(p['recipe'] == ident(__file__) and p['tools'] == toolchain(), 'Bound recipe/tools changed')
    for item in p['inputs'] + [p['probe'], p['compiler']]:
        need(ident(item['path']) == item, 'Bound bridge input changed')
    m = helpers()
    for key, expected in [('source_snapshot', 'baseline_inventory'), ('candidate_source', 'candidate_inventory'), ('include', 'header_inventory')]:
        need(m['inv'].inventory(Path(p[key])) == p[expected], 'Frozen source/runtime changed')
    need(p['roles'] == ROLES and p['builds'] == 12 and p['captures'] == 24, 'Fixed bridge cohort changed')
    out = args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(), 'Fresh owned result required')
    out.mkdir()
    report = dict(schema='voxshift-evidence-cache66-natural-result-v1', status='started',
        plan=ident(args.plan), builds=[], cases=[], checks=[], failures=[],
        captures_completed=0, audio_retained=False, device_action=False, CPU_timing=False)
    save = lambda: write_json(out / 'result.json', report)
    def check(value, label, **context):
        row = dict(passed=bool(value), label=label, **context)
        report['checks'].append(row)
        if not value:
            report['failures'].append(row)
        save()
        need(value, label)
    started = time.monotonic()
    deadline = started + p['bounds']['outer_seconds']
    work = None
    old_alarm = signal.getsignal(signal.SIGALRM)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    def expired(signum, frame):
        raise TimeoutError('Declared natural bridge bound expired; remaining suffix incomplete')
    def remaining(limit):
        left = deadline - time.monotonic() - 2.
        need(left > 0, 'Natural bridge window exhausted')
        return min(float(limit), left)
    signal.signal(signal.SIGALRM, expired)
    signal.alarm(p['bounds']['outer_seconds'])
    resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            shutil.copytree(p['include'], work / 'include')
            probe = work / 'observer56.cpp'
            shutil.copyfile(p['probe']['path'], probe)
            for fp in p['FP']:
                binaries = {}
                for role in p['roles']:
                    rid = fp['id'] + '-' + role['id']
                    sdk = work / rid
                    shutil.copytree(p['base_sdk'], sdk)
                    shutil.rmtree(sdk / SOURCE)
                    selected = 'candidate_source' if role['candidate'] else 'source_snapshot'
                    inventory = p['candidate_inventory'] if role['candidate'] else p['baseline_inventory']
                    shutil.copytree(p[selected], sdk / SOURCE)
                    need(m['inv'].inventory(sdk / SOURCE) == inventory
                         and all(m['inv'].inventory(sdk / k) == v for k, v in p['support_inventory'].items()),
                         'Actual role source/support differs')
                    flags = [*p['flags'], FLAG + str(role['cache']), *fp['flags']]
                    binding = m['dependencies'].Role(rid, sdk, work / 'include', RUNTIME,
                        tuple(flags), inventory, p['header_inventory'], p['support_inventory'])
                    for traced in p['TRACE']:
                        name = rid + '-' + str(traced)
                        binary = work / name
                        dep = out / (name + '.d')
                        argv = [p['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread', *flags,
                            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1', '-DVOXSHIFT_REENTRY56_TRACE=' + str(traced),
                            '-isystem', p['compiler_system_include'], '-I' + str(sdk / SOURCE),
                            '-I' + str(sdk / 'framework'), '-I' + str(work / 'include'),
                            '-MD', '-MF', str(dep), str(probe), '-o', str(binary)]
                        row = dict(id=name, argv=argv)
                        report['builds'].append(row)
                        save()
                        child = run_case(argv, capture_output=True, text=True, timeout=remaining(p['bounds']['compile_seconds']))
                        row.update(returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
                        save()
                        child.check_returncode()
                        row.update(binary_sha256=sha256(binary), dependencies=m['dependencies'].prove_dependencies(
                            dep, binding, extra_sources={probe:sha256(probe)}))
                        binaries[(role['id'], traced)] = binary
                        save()
                for fixture in p['fixtures']:
                    case = dict(id=fixture['id'], FP=fp['id'], captures=[], roles={})
                    report['cases'].append(case)
                    save()
                    with audio_workspace() as scratch:
                        case['owned_workspace'] = str(scratch)
                        source, transport = m['inputs'].original_input(fixture)
                        del source
                        for role in p['roles']:
                            path = scratch / (role['id'] + '.f64')
                            table = Path(str(path) + '.tables56')
                            pair = []
                            for traced in p['TRACE']:
                                meta = scratch / (role['id'] + '-' + str(traced) + '.json')
                                argv = [str(binaries[(role['id'], traced)]), '44100', '128',
                                    str(path) if traced else '-', str(meta),
                                    *[format(float(np.float32(v)), '.9g') for v in fixture['normalized_controls']]]
                                report['active_capture'] = dict(clip=fixture['id'], FP=fp['id'], role=role['id'], trace=traced)
                                save()
                                output = render_float32(argv, transport, timeout=remaining(p['bounds']['capture_seconds']))
                                metadata = json.loads(meta.read_text())
                                expected_controls = dict(fixture['accepted_physical_controls'])
                                expected_controls['gain'] = p['accepted_gain_by_FP'][fp['id']]
                                pcm = hashlib.sha256(np.ascontiguousarray(output, dtype='<f4').tobytes()).hexdigest()
                                pair.append(pcm)
                                case['captures'].append(dict(role=role['id'], trace=traced, argv=argv,
                                    complete_PCM_sha256=pcm, metadata=metadata))
                                report['captures_completed'] += 1
                                check(output.shape == transport.shape and np.isfinite(output).all()
                                    and metadata['rate'] == 44100 and metadata['block'] == 128
                                    and metadata['frames'] == len(transport) and metadata['latency_samples'] == 0
                                    and metadata['timed'] is False and metadata['trace_enabled'] is bool(traced)
                                    and metadata['trace_rows'] == (len(transport) if traced else 0)
                                    and metadata['trace_column_count'] == 169 and metadata['trace_columns'] == p['columns']
                                    and metadata['analysis_band_hz'] == [70,15000]
                                    and metadata['minimum_render_pitch_hz'] == 110 and metadata['model_gain_seconds'] == .00035
                                    and metadata['synthetic_guidance'] is False
                                    and metadata['fp_environment']['caller_controls_preserved']
                                    and metadata['fp_environment']['callback_controls_stable']
                                    and np.asarray(metadata['normalized_controls'], dtype='<f4').tobytes()
                                        == np.asarray(fixture['normalized_controls'], dtype='<f4').tobytes()
                                    and metadata['engine_controls'] == expected_controls,
                                    'Complete actual natural output/setup metadata', clip=fixture['id'], role=role['id'], trace=traced, FP=fp['id'])
                                check(bool(traced) or not path.exists() and not table.exists(),
                                    'TRACE0 leaves no observation artifacts', clip=fixture['id'], role=role['id'], trace=traced, FP=fp['id'])
                                del output
                            check(pair[0] == pair[1] and path.stat().st_size == len(transport) * 169 * 8,
                                'TRACE0/1 complete PCM and complete169 dimensions', clip=fixture['id'], role=role['id'], FP=fp['id'])
                            trace = np.memmap(path, dtype='=f8', mode='r', shape=(len(transport), 169))
                            try:
                                index = {name:i for i,name in enumerate(p['columns'])}
                                col = lambda name: trace[:,index[name]]
                                birth = (col('h56_new_valid') == 1.) & (col('h56_new_capture_sample') == col('frame'))
                                state = dict(complete_PCM_sha256=pair[0], all169_sha256=sha256(path),
                                    table_sha256=sha256(table), table_bytes=table.stat().st_size,
                                    table_records=metadata['table_records'], births=int(np.count_nonzero(birth)))
                                check(np.array_equal(col('frame'), np.arange(len(trace)))
                                    and np.array_equal(col('h56_clock'), np.arange(1,len(trace)+1))
                                    and all(np.max(col(name)) == 0. for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts'))
                                    and np.all(col('h56_reader_success') == 1.) and np.all(col('h56_reread_stems_exact') == 1.)
                                    and state['table_records'] == state['births']
                                    and state['table_bytes'] == metadata['table_bytes']
                                    and state['table_bytes'] == state['births'] * 32 + int(np.sum(col('h56_new_N')[birth])) * 16,
                                    'Chronological safe complete observer/table witnesses', clip=fixture['id'], role=role['id'], FP=fp['id'])
                                case['roles'][role['id']] = state
                                if role['id'] != 'literal':
                                    check(state == case['roles']['literal'], 'Whole PCM/all169/current-table bytes exact',
                                        clip=fixture['id'], role=role['id'], FP=fp['id'])
                            finally:
                                trace._mmap.close()
                            path.unlink()
                            table.unlink()
                            save()
                    case['owned_workspace_removed'] = not scratch.exists()
                    report['active_capture'] = None
                    save()
            need(len(report['builds']) == 12 and report['captures_completed'] == 24, 'Fixed12/24 bridge incomplete')
            report.update(status='complete_full_natural_exact_bridge', passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained', passed=False,
            error_type=type(error).__name__, error=str(error))
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_alarm)
        resource.setrlimit(resource.RLIMIT_CORE, core)
        report.update(elapsed_seconds=time.monotonic()-started,
            owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase', required=True)
    prepare_parser = sub.add_parser('prepare')
    prepare_parser.add_argument('--candidate-sha', required=True)
    prepare_parser.add_argument('--output', type=Path, required=True)
    execute_parser = sub.add_parser('execute')
    execute_parser.add_argument('--plan', type=Path, required=True)
    execute_parser.add_argument('--reviewed-plan-sha', required=True)
    execute_parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    (prepare if args.phase == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
