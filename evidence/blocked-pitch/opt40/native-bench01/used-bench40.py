"""Prepare/run the root-coordinated Opt40 native paced comparison; no device API.

Preparation generates and hashes inputs and binds already-qualified native
libraries/probe bytes. Only the separate run command launches the 48 captures;
it requires the explicit root START token for a fresh coordinated quiet window.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import platform
import resource
import shutil
import sys
import time

import numpy as np
from dsp_lab.benchmark import paired_order, summarize_pairs, validate_sample
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
OWN = Path('/private/tmp/voxshift-opt40-bench')
EVIDENCE = REPO / 'evidence/blocked-pitch/opt40'
FIXTURE = REPO / 'research/blocked-pitch/practical35/native/practical35.py'
PROBE = FIXTURE.with_name('lifecycle35_probe.cpp')
HOST = REPO / 'scripts/host-sim/host_sim.cpp'
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
SOURCE = '8461d98d44b6f38079de960490bcc28a0468def8'
TRACKER_SHA = 'a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf'
CACHE = '-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO='
MIRROR = 'dsp_lab/runtime_paired_real_fft.hpp'
RATE, BLOCK, PAIRS, LIMIT = 44100, 128, 2, 180.
DEADLINE = BLOCK / RATE
HEADROOM = .8 * DEADLINE
CONTRASTS = [('baseline-cache', 'baseline', 'cache'),
             ('baseline-combined', 'baseline', 'combined'),
             ('cache-combined', 'cache', 'combined')]
COLUMNS = ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after',
           'start_frame', 'scheduled_ns', 'arrival_ns', 'finish_ns',
           'arrival_lateness_ns', 'arrival_deadline_miss',
           'completion_deadline_miss', 'callback_cost_miss']
EXPECTED = {FIXTURE: '02b8a97e0508f15184a73f31fb3dd536302d7005d1722a1877119e5d911f1221',
            PROBE: '1250dcab8aa20ff69b1c4be502b0ee3db8b9ced501ec08089951818a92e7512b',
            HOST: 'e6b78d1bee9b58683df2a91bcc94163d6710da9ca6789b3eb71bb9306b534346'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def ident(path):
    path = Path(path).resolve(strict=True)
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def digest(audio):
    return hashlib.sha256(memoryview(np.ascontiguousarray(audio, dtype='<f4')).cast('B')).hexdigest()


def fixture():
    spec = importlib.util.spec_from_file_location('opt40_practical35_source', FIXTURE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cases():
    original = fixture()
    declarations = [('rich220-down12-up12', 220., -12, 12, 0., 0., 2.5),
                    ('rich110.5-up12-down12', 110.5, 12, -12, 0., 0., 2.5),
                    ('rich65-down12-up12', 65., -12, 12, 0., 0., 2.5),
                    ('rich110.5-quiet-reentry', 110.5, 12, -12, .5, 1.3, .7)]
    result = []
    for name, hz, pitch, formant, before, zero, after in declarations:
        pre, zeros, post = map(original.aligned, (before, zero, after))
        result.append(dict(id=name, hz=hz, pitch=pitch, formant=formant,
                           nominal_pre_seconds=before, nominal_zero_seconds=zero,
                           nominal_post_seconds=after, pre_frames=pre,
                           zero_frames=zeros, post_frames=post, frames=pre + zeros + post,
                           callbacks=(pre + zeros + post) // BLOCK,
                           kind='none', event_callback=0, end_callback=0,
                           nominal_elapsed_idle_seconds=0,
                           controls=dict(Output=0, Pitch=pitch, Formant=formant,
                                         Link=0, Mode=0, Drive=0, Mix=100, Bypass=0)))
    require([c['frames'] for c in result] == [110336, 110336, 110336, 110464],
            'The approved aligned frame grid changed')
    return result


def receipt(path):
    path = Path(path).resolve(strict=True)
    data = json.loads(path.read_text())
    require(data['status'] == 'all17_and_all20_full_consumer_outputs_controls_fp_exact',
            'A completed full37 preservation receipt is required')
    require(data['tools']['source_commit'] == PIN and data['source_base'] == SOURCE,
            'Preservation source/pin differs')
    require(data['retained_native_libraries'] and len(data['captures17']) == 17 and
            len(data['captures20']) == 20, 'Full37 retained artifacts are required')
    require(data['source_snapshot']['AdaptiveVoiceTracker.h']['sha256'] == TRACKER_SHA,
            'Frozen agreement-cache source differs')
    for role in ['baseline', 'candidate']:
        require(data['builds'][role]['returncode'] == 0 and
                data['builds'][role]['dependencies']['every_dsp_lab_dependency_in_selected_snapshot'],
                'Qualified build/dependency routing is required')
        artifact = data['retained_artifacts'][role]
        require(ident(artifact['path']) == artifact and
                artifact['sha256'] == data['builds'][role]['library_sha256'],
                'Qualified retained library changed')
    probe = data['retained_artifacts']['probe-lifecycle']
    require(ident(probe['path']) == probe and
            probe['sha256'] == data['probe_builds']['lifecycle']['binary_sha256'],
            'Qualified retained lifecycle probe changed')
    return data


def bound_tools():
    import dsp_lab.benchmark
    import dsp_lab.hosts
    import dsp_lab.provenance
    import dsp_lab.signals
    import dsp_lab.workspace
    paths = [Path(__file__), FIXTURE, PROBE, HOST,
             *[Path(module.__file__) for module in
               [dsp_lab.benchmark, dsp_lab.hosts, dsp_lab.provenance,
                dsp_lab.signals, dsp_lab.workspace]],
             get_include() / 'dsp_lab/benchmark.hpp',
             get_include() / 'dsp_lab/callback_cadence.hpp']
    return [ident(path) for path in paths]


def prepare(args):
    require(platform.system() == 'Darwin', 'This plan is for native Mac only')
    require(toolchain()['source_commit'] == PIN and not toolchain().get('editable_install'),
            'The published installed3ef environment is required')
    for path, expected in EXPECTED.items():
        require(sha256(path) == expected, 'Original practical35 source/probe/host changed')
    cache, combined = receipt(args.cache_receipt), receipt(args.combined_receipt)
    require(cache['source_snapshot'] == combined['source_snapshot'] and
            cache['role_definitions'] == combined['role_definitions'] and
            cache['shared_header_inventories']['baseline'] == combined['shared_header_inventories']['baseline'],
            'Contrasts must bind identical consumer source/flags and installed baseline headers')
    require(cache['shared_header_differences'] == [] and
            combined['shared_header_differences'] == [MIRROR],
            'The isolated cache/combined shared-header contrasts changed')
    for role, value in [('baseline', '0'), ('candidate', '1')]:
        require([flag for flag in cache['role_definitions'][role] if flag.startswith(CACHE)] == [CACHE + value],
                'The isolated agreement-cache definitions changed')
    require(cache['retained_artifacts']['probe-lifecycle']['sha256'] ==
            combined['retained_artifacts']['probe-lifecycle']['sha256'],
            'Use the same exact qualified lifecycle probe bytes')
    output, scratch = args.output.resolve(), args.scratch.resolve()
    require(output.is_relative_to(EVIDENCE) and output != EVIDENCE,
            'Evidence output must be a fresh Opt40 child')
    require(scratch.is_relative_to(OWN) and scratch != OWN,
            'Prepared synthetic inputs must use a fresh owned scratch child')
    output.mkdir(parents=True, exist_ok=False)
    scratch.mkdir(parents=True, exist_ok=False)
    plan = dict(schema='voxshift-opt40-native-paced-plan-v1',
                status='preparing_no_captures_launched', tools=toolchain(),
                interpreter=dict(path=sys.executable, prefix=sys.prefix, version=sys.version),
                platform=dict(system=platform.system(), machine=platform.machine(),
                              release=platform.release(), cpu_ids_supported=False,
                              expected_callback_cpu_id=-1, affinity='unsupported/unset'),
                rate=RATE, block=BLOCK, callback_cost_deadline_seconds=DEADLINE,
                headroom_fraction=.8, headroom_cost_limit_seconds=HEADROOM,
                deadline_predicate='cost >= period', headroom_breach_predicate='cost > .8 * period',
                hard_window_seconds=LIMIT, source_base=SOURCE,
                source_and_tools=bound_tools(), scratch=str(scratch),
                capture_count=48, pair_count_per_contrast_case=PAIRS,
                paired_order=[list(order) for order in paired_order(PAIRS)],
                contrasts=[dict(id=name, reference=a, candidate=b) for name, a, b in CONTRASTS],
                capture_order='contrast, case, pair, shared paired_order; serial, no retries',
                warmup_callbacks_removed=0, callbacks_filtered=0, timer_correction='none',
                fresh_process_and_instance_per_capture=True,
                all_cold_quiet_reentry_callbacks_retained=True, paced=True,
                elapsed_idle_waits=False, in_place=True, core_dump_soft_limit=0,
                output_policy='Every complete PCM byte/control/FP checkpoint must equal the first observation of its case; no gain/delay/phase fitting',
                failure_policy='Retain and continue deadline/headroom misses. Abort crash, nonfinite, output/control/FP/schema mismatch or hard budget. No retry/extension.',
                clock_policy='Unchanged qualified practical35 probe: full processReplacing raw steady_clock wall and process CPU via DSP Lab measure_batch(0,1); cadence wait is outside cost. Timer/call/fence overhead retained.',
                process_cpu_clock='CLOCK_PROCESS_CPUTIME_ID where supported by the frozen benchmark.hpp; no clock fitting',
                scope='Native Mac SDK standalone diagnostic only. CPU/core placement unsupported (-1). Zero native misses do not establish MPC/app/hardware/physical latency or production acceptance.',
                no_device_api=True, no_build_api=True, cases=[])
    created_inputs = []
    try:
        for label, source in [('cache', args.cache_receipt), ('combined', args.combined_receipt)]:
            target = output / ('qualification-' + label + '.json')
            shutil.copyfile(source, target)
            plan.setdefault('qualification_receipts', {})[label] = ident(target)
        plan['artifacts'] = dict(baseline=cache['retained_artifacts']['baseline'],
                                 cache=cache['retained_artifacts']['candidate'],
                                 combined=combined['retained_artifacts']['candidate'],
                                 probe=cache['retained_artifacts']['probe-lifecycle'])
        plan['source_snapshot'] = cache['source_snapshot']
        plan['role_definitions'] = cache['role_definitions']
        plan['qualified_shared_header_inventories'] = dict(cache=cache['shared_header_inventories'],
                                                         combined=combined['shared_header_inventories'])
        original = fixture()
        for case in cases():
            audio = original.source(case)
            target = scratch / (case['id'] + '.npy')
            require(audio.dtype == np.dtype('<f4') and audio.shape == (case['frames'], 2),
                    'Original source shape/precision changed')
            created_inputs.append(target)
            np.save(target, audio, allow_pickle=False)
            case.update(input=ident(target), generated_input_sha256=digest(audio),
                        actual_processed_seconds=case['frames'] / RATE)
            plan['cases'].append(case)
        plan['nominal_paced_capture_seconds'] = sum(c['frames'] / RATE for c in plan['cases']) * 3 * PAIRS * 2
        require(sum(c['callbacks'] for c in plan['cases']) * 3 * PAIRS * 2 == 41388,
                'Approved callback count changed')
        plan['callback_count'] = 41388
        shutil.copyfile(__file__, output / 'used-bench40.py')
        plan['status'] = 'frozen_prepared_no_captures_launched_requires_explicit_root_START'
        write_json(output / 'plan.json', plan)
    except BaseException as error:
        write_json(output / 'preparation-failure.json', dict(error=repr(error), plan=plan))
        for target in created_inputs:
            target.unlink(missing_ok=True)
        if not any(scratch.iterdir()):
            scratch.rmdir()
        raise
    print(json.dumps(dict(plan=str(output / 'plan.json'), plan_sha256=sha256(output / 'plan.json'),
                          captures=48, callbacks=plan['callback_count'],
                          paced_seconds=plan['nominal_paced_capture_seconds'], timing_started=False)))


def check_plan(path):
    plan = json.loads(path.read_text())
    require(plan['status'] == 'frozen_prepared_no_captures_launched_requires_explicit_root_START',
            'A frozen preparation plan is required')
    require(platform.system() == 'Darwin' and toolchain() == plan['tools'] and
            sys.executable == plan['interpreter']['path'] and sys.prefix == plan['interpreter']['prefix'],
            'Prepared native platform/interpreter/package changed')
    require(plan['source_and_tools'] == bound_tools(), 'Bound source/tool set or identities changed')
    for row in [*plan['source_and_tools'], *plan['qualification_receipts'].values(),
                *plan['artifacts'].values(), *[c['input'] for c in plan['cases']]]:
        require(ident(row['path']) == row, 'Frozen input/tool/artifact changed: ' + row['path'])
    require(plan['capture_count'] == 48 and plan['hard_window_seconds'] == LIMIT and
            plan['rate'] == RATE and plan['block'] == BLOCK and
            plan['callback_cost_deadline_seconds'] == DEADLINE and
            plan['headroom_fraction'] == .8 and plan['headroom_cost_limit_seconds'] == HEADROOM and
            plan['pair_count_per_contrast_case'] == PAIRS and
            plan['paired_order'] == [list(order) for order in paired_order(PAIRS)] and
            plan['contrasts'] == [dict(id=name, reference=a, candidate=b) for name, a, b in CONTRASTS],
            'Approved bounded capture grid/order changed')
    expected_cases = cases()
    require(len(plan['cases']) == len(expected_cases) and
            all({key: actual[key] for key in expected} == expected
                for actual, expected in zip(plan['cases'], expected_cases)) and
            plan['callback_count'] == sum(c['callbacks'] for c in expected_cases) * 3 * PAIRS * 2 and
            plan['nominal_paced_capture_seconds'] == sum(c['frames'] / RATE for c in expected_cases) * 3 * PAIRS * 2,
            'Approved case controls/segments/frame accounting changed')
    require(plan['core_dump_soft_limit'] == 0 and plan['warmup_callbacks_removed'] == 0 and
            plan['callbacks_filtered'] == 0 and plan['fresh_process_and_instance_per_capture'] is True and
            plan['all_cold_quiet_reentry_callbacks_retained'] is True and plan['paced'] is True and
            plan['elapsed_idle_waits'] is False and plan['in_place'] is True and
            plan['no_device_api'] is True and plan['no_build_api'] is True,
            'Approved core/warmup/lifecycle/scope policy changed')
    scratch = Path(plan['scratch'])
    require(scratch.is_relative_to(OWN) and scratch != OWN and
            all(Path(c['input']['path']) == scratch / (c['id'] + '.npy') for c in plan['cases']),
            'Prepared input ownership changed')
    cache = receipt(plan['qualification_receipts']['cache']['path'])
    combined = receipt(plan['qualification_receipts']['combined']['path'])
    require(plan['artifacts'] == dict(baseline=cache['retained_artifacts']['baseline'],
                                     cache=cache['retained_artifacts']['candidate'],
                                     combined=combined['retained_artifacts']['candidate'],
                                     probe=cache['retained_artifacts']['probe-lifecycle']),
            'Qualified role-to-library/probe selection changed')
    return plan


def validate_observation(meta, audio, case):
    require(meta['schema'] == 'voxshift-practical35-native-lifecycle-probe-v1' and
            meta['status'] == 'completed' and meta['rate'] == RATE and meta['block'] == BLOCK and
            meta['frames'] == case['frames'] and meta['callbacks'] == case['callbacks'] and
            meta['paced'] is True and meta['elapsed_idles_enabled'] is False and
            meta['in_place'] is True and meta['latency_samples'] == 0 and
            meta['kind'] == 'none' and meta['event_callback'] == 0 and meta['end_callback'] == 0 and
            meta['requested_idle_seconds'] == 0 and meta['exact_cost_deadline_seconds'] == DEADLINE,
            'Native capture metadata contract failed')
    fp = meta['fp_environment']
    require(fp['all_callback_caller_FP_preserved'] and
            fp['setup'] == fp['prepared'] == fp['complete'] and fp['setup']['round_to_nearest'],
            'Caller FP context changed')
    controls = meta['controls']
    require([(c['where'], c['callback']) for c in controls] == [('prepared', 0), ('complete', case['callbacks'])],
            'Control checkpoint schedule changed')
    lo = np.asarray([-24, -12, -12, 0, 0, 0, 0, 0], dtype='<f4')
    hi = np.asarray([12, 12, 12, 1, 2, 100, 100, 1], dtype='<f4')
    physical = np.asarray([0, case['pitch'], case['formant'], 0, 0, 0, 100, 0], dtype='<f4')
    expected = ((physical - lo) / (hi - lo)).view('<u4')
    require(all(np.array_equal(np.asarray(c['normalized'], dtype='<f4').view('<u4'), expected)
                for c in controls), 'Accepted normalized control bits differ')
    require(meta['row_columns'] == COLUMNS and len(meta['rows']) == case['callbacks'],
            'Complete raw callback rows are required')
    rows = np.asarray(meta['rows'], dtype=np.float64)
    require(rows.shape == (case['callbacks'], len(COLUMNS)) and np.isfinite(rows).all(),
            'Malformed/nonfinite callback rows')
    period_ns = math.ceil(1.e9 * DEADLINE)
    require(meta['period_nanoseconds_ceil'] == period_ns, 'Cadence period changed')
    for index, row in enumerate(rows):
        validate_sample(dict(wall_seconds=float(row[0]), cpu_seconds=float(row[1]),
                             iterations=1, warmup_iterations=0))
        require(row[2] == row[3] == -1 and row[4] == index * BLOCK and
                row[5] == index * period_ns and row[6] >= row[5] and row[7] >= row[6] and
                row[8] == row[6] - row[5] and
                row[9] == int(row[6] >= row[5] + period_ns) and
                row[10] == int(row[7] >= row[5] + period_ns) and
                row[11] == int(row[0] >= DEADLINE),
                'Raw callback clock/CPU/deadline columns disagree')
    require(audio.shape == (case['frames'], 2) and np.isfinite(audio).all(),
            'Complete finite output required')
    sample = validate_sample(dict(wall_seconds=float(rows[:, 0].sum()),
                                  cpu_seconds=float(rows[:, 1].sum()),
                                  iterations=len(rows), warmup_iterations=0,
                                  output_sha256=digest(audio)))
    summaries = dict(callbacks=len(rows), cost_deadline_misses=int(np.count_nonzero(rows[:, 0] >= DEADLINE)),
                     headroom_breaches=int(np.count_nonzero(rows[:, 0] > HEADROOM)),
                     max_wall_seconds=float(rows[:, 0].max()), max_process_cpu_seconds=float(rows[:, 1].max()),
                     wall_quantile_probabilities=[.5, .95, .99, .999],
                     quantile_method='NumPy linear descriptive quantiles; no filtering or fitted clocks',
                     wall_quantile_seconds=np.quantile(rows[:, 0], [.5, .95, .99, .999], method='linear').tolist(),
                     arrival_deadline_misses=int(rows[:, 9].sum()), completion_deadline_misses=int(rows[:, 10].sum()),
                     max_arrival_lateness_ns=int(rows[:, 8].max()),
                     max_completion_offset_from_deadline_ns=int((rows[:, 7] - rows[:, 5] - period_ns).max()),
                     native_callback_cost_and_headroom_pass=bool(np.all(rows[:, 0] <= HEADROOM)),
                     mpc_admission=False)
    return sample, summaries, dict(controls=controls, fp=fp)


def run(args):
    require(bool(args.root_start_token.strip()), 'Explicit root START token required')
    started = time.monotonic()
    path = args.plan.resolve(strict=True)
    output = path.parent
    require(output.is_relative_to(EVIDENCE), 'Only the owned evidence plan may run')
    result_path = output / 'result.json'
    require(not result_path.exists(), 'This frozen plan already has an attempt; no retry')
    report = dict(schema='voxshift-opt40-native-paced-result-v1', status='starting',
                  plan=ident(path), root_START_token=args.root_start_token,
                  started_unix=time.time(), hard_window_seconds=LIMIT,
                  captures=[], paired_summaries={}, timing_scope='Native Mac only; no MPC acceptance',
                  cpu_ids_supported=False, expected_cpu_id=-1, audio_retained=False,
                  callback_filtering='none', warmup_callbacks_removed=0, retries=0)
    original_limit = resource.getrlimit(resource.RLIMIT_CORE)
    scratch, prepared_inputs = None, []
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, original_limit[1]))
        plan = check_plan(path)
        scratch = Path(plan['scratch'])
        prepared_inputs = [Path(case['input']['path']) for case in plan['cases']]
        inputs = {case['id']: np.load(case['input']['path'], allow_pickle=False) for case in plan['cases']}
        require(all(digest(inputs[c['id']]) == c['generated_input_sha256'] for c in plan['cases']),
                'Prepared synthetic sample bytes changed')
        references, stable_observations = {}, {}
        report['status'] = 'running'
        write_json(result_path, report)
        for contrast in plan['contrasts']:
            for case in plan['cases']:
                pairs = []
                for pair_index, order in enumerate(plan['paired_order']):
                    pair = dict(order=order, contrast=contrast['id'], case=case['id'], pair=pair_index)
                    for label in order:
                        remaining = LIMIT - (time.monotonic() - started)
                        require(remaining > 0, 'Hard180-second window exhausted; no extension')
                        role = contrast[label]
                        number = len(report['captures'])
                        observation = dict(index=number, contrast=contrast['id'], case=case['id'],
                                           pair=pair_index, label=label, role=role, order=order,
                                           status='started', timeout_seconds=remaining)
                        report['captures'].append(observation)
                        write_json(result_path, report)
                        with audio_workspace() as workspace:
                            metadata = workspace / 'capture.json'
                            argv = [plan['artifacts']['probe']['path'], plan['artifacts'][role]['path'],
                                    str(RATE), str(BLOCK), str(metadata), str(case['pitch']), str(case['formant']),
                                    'none', '0', '0', '0', '1', '0']
                            observation['argv'] = argv
                            raw = output / 'raw' / (f'{number:02d}-' + contrast['id'] + '-' + case['id'] + '-' + role + '.json')
                            raw.parent.mkdir(exist_ok=True)
                            try:
                                rendered = render_float32(argv, inputs[case['id']], timeout=remaining)
                            finally:
                                if metadata.exists():
                                    shutil.copyfile(metadata, raw)
                                    observation['raw_metadata'] = ident(raw)
                            meta = json.loads(raw.read_text())
                            sample, summaries, stable = validate_observation(meta, rendered, case)
                            bits = rendered.tobytes()
                            if case['id'] not in references:
                                references[case['id']] = bits
                                stable_observations[case['id']] = stable
                            require(bits == references[case['id']], 'Complete PCM byte equality failed; no retry')
                            require(stable == stable_observations[case['id']], 'Controls/FP equality failed; no retry')
                            observation.update(status='completed', sample=sample, summary=summaries,
                                               complete_pcm_bytes_exact=True, controls_and_fp_exact=True)
                            pair[label] = sample
                            del rendered, bits
                        observation['capture_workspace_removed'] = not workspace.exists()
                        require(time.monotonic() - started <= LIMIT, 'Hard180-second window exhausted after capture')
                        write_json(result_path, report)
                    pairs.append(pair)
                    report['paired_summaries'][contrast['id'] + '/' + case['id']] = summarize_pairs(pairs)
                    write_json(result_path, report)
        require(len(report['captures']) == 48 and
                sum(c['summary']['callbacks'] for c in report['captures']) == plan['callback_count'],
                'The full declared48 captures/all callbacks were not completed')
        check_plan(path)
        require(time.monotonic() - started <= LIMIT, 'Hard180-second window exhausted at final verification')
        report.update(status='completed48_native_paced_captures_exact_outputs_controls_FP',
                      cost_deadline_misses=sum(c['summary']['cost_deadline_misses'] for c in report['captures']),
                      headroom_breaches=sum(c['summary']['headroom_breaches'] for c in report['captures']),
                      all_declared_callbacks_retained=True, mpc_admission=False)
    except BaseException as error:
        report.update(status='failure_retained_no_retry', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        for item in prepared_inputs:
            item.unlink(missing_ok=True)
        if scratch is not None and scratch.exists() and not any(scratch.iterdir()):
            scratch.rmdir()
        report.update(ended_unix=time.time(), elapsed_window_seconds=time.monotonic() - started,
                      generated_input_files_removed=bool(prepared_inputs) and all(not p.exists() for p in prepared_inputs),
                      prepared_scratch_removed=scratch is not None and not scratch.exists(),
                      retained_qualified_libraries_and_probe_untouched=True,
                      core_dump_soft_limit_during_captures=0, device_action=False)
        write_json(result_path, report)
        resource.setrlimit(resource.RLIMIT_CORE, original_limit)
    print(json.dumps(dict(status=report['status'], captures=len(report['captures']),
                          cost_deadline_misses=report['cost_deadline_misses'],
                          headroom_breaches=report['headroom_breaches'],
                          elapsed_window_seconds=report['elapsed_window_seconds'], mpc_admission=False)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare', help='Generate/hash synthetic inputs; never launch a probe')
    prep.add_argument('--cache-receipt', type=Path, required=True)
    prep.add_argument('--combined-receipt', type=Path, required=True)
    prep.add_argument('--output', type=Path, required=True)
    prep.add_argument('--scratch', type=Path, required=True)
    execute = commands.add_parser('run', help='Only after explicit root START and fresh quiet ACKs')
    execute.add_argument('--plan', type=Path, required=True)
    execute.add_argument('--root-start-token', required=True)
    arguments = parser.parse_args()
    prepare(arguments) if arguments.command == 'prepare' else run(arguments)
