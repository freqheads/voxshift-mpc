#!/usr/bin/env python3
"""Version 3 F500 plugin-specific phase/history diagnostic policy adapter.

Existing F500001 inputs/reference audio only. DSP Lab owns native transport,
archive validation, audio workspaces, reads, projections and waveform metrics;
the unchanged candidate_host owns VoxShift's native ABI/control/lifecycle.
No build, reference host, new source, private F500 reservation, or fitted metric.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
import math
from pathlib import Path
import platform
import shutil
import sys

import numpy as np
from scipy.io import wavfile

ROOT = Path('/private/tmp/voxshift-formant-500')
HERE = Path(__file__).resolve().parent
BOARD = Path('/private/tmp/voxshift-f500-agent001')
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import DEFAULTS
from run import reference_controls
from formant300_validation import dependency_paths
from dsp_lab.archive import validate_capture_archive
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.waveform import compare
from dsp_lab.workspace import audio_workspace

CONDITIONS = ('gap-1111f', 'gap-2765f', 'gap-4983f', 'history-125', 'history-500')
FORMANTS = (-3, 3)
CASE_IDS = tuple(f'{name}-F{f:+d}' for name in ('baseline', *CONDITIONS) for f in FORMANTS)
PROJECTION = dict(sample_rate_hz=48000, frequency_hz=250, start_frame=144000,
                  stop_frame=240000, measured_harmonics=list(range(1, 9)),
                  scored_harmonics=[2, 3], channel=0, phase_floor_dbfs=-80,
                  relative_to_strongest_floor_db=-60)
TIMING = dict(sample_rate_hz=48000, block_size=128, frames=288000,
              instance='fresh process and instance per case; existing SDK double-open lifecycle',
              reset='fresh instance; controls before mains-on', program=0,
              preroll_frames=12000, active_frames=240000, tail_frames=36000,
              onset_frame=12000, offset_frame=252000, change_frame=108000,
              endpoint_ramps_frames=384, history_crossfade_frames=4800,
              normalization='none', host_latency_compensation=False,
              projection_offset_frames=0, source_time='unchanged frozen native candidate and normal candidate_host adapter',
              calibration='reuse each exact candidate existing four consistent neutral impulse calibrations; no new calibration render; no offset applied to raw phase projection',
              fitting='none: no phase, gain, polarity, delay, alignment, normalization, contrast dropping or hidden retries')
METHOD = 'Equal-weight MEAN ABSOLUTE WRAPPED condition-minus-baseline phase-contrast error versus existing reference; all 5 conditions x 2 formants x H2/H3 = 20 mandatory contrasts. Zero primary weight. RMSE/max descriptive only.'


def read(path):
    return json.loads(Path(path).read_text())


def record(path):
    p = Path(path).resolve(strict=True)
    return {'path': str(p), 'sha256': sha256(p)}


def checked(entry):
    p = Path(entry['path']).resolve(strict=True)
    if sha256(p) != entry['sha256']:
        raise ValueError('Identity changed: ' + str(p))
    return p


def fresh_json(path, value):
    p = Path(path)
    if p.exists():
        raise FileExistsError('Preserve existing evidence: ' + str(p))
    write_json(p, value)


def runtime():
    import dsp_lab.archive, dsp_lab.audio, dsp_lab.hosts, dsp_lab.metrics
    import dsp_lab.provenance, dsp_lab.waveform, dsp_lab.workspace
    modules = (dsp_lab.archive, dsp_lab.audio, dsp_lab.hosts, dsp_lab.metrics,
               dsp_lab.provenance, dsp_lab.waveform, dsp_lab.workspace)
    return dict(dsp_lab=toolchain(), python=sys.version, interpreter=record(sys.executable),
                platform=platform.platform(), packages={n: importlib.metadata.version(n)
                for n in ('numpy', 'scipy', 'freqheads-dsp-lab')},
                files=[record(__file__), record(HERE / 'test_phase_board_v3.py'),
                       record(ROOT / 'comparison/candidate_host.py'), record(ROOT / 'comparison/run.py'),
                       *[record(m.__file__) for m in modules]])


def common_runtime(seal_path):
    """Check the full existing executed dependency/SDK/compiler inventory."""
    seal = read(seal_path)
    dependencies = seal['dependency_files']
    declared = [str(Path(r['path']).resolve(strict=True)) for r in dependencies]
    if len(set(declared)) != len(declared) or set(declared) != {str(p) for p in dependency_paths()}:
        raise ValueError('Complete executed dependency inventory differs')
    if (seal['dsp_lab'] != toolchain() or seal['framework_sha256'] != bundle_hashes(ROOT / 'framework')
            or seal['sdk_sha256'] != bundle_hashes(ROOT / 'scripts')):
        raise ValueError('Complete frozen runtime/framework/SDK differs')
    compiler = seal['compiler']
    records = [record(seal_path), *seal['records'], *dependencies,
               {'path': compiler['compiler_path'], 'sha256': compiler['compiler_sha256']},
               {'path': compiler['backend_path'], 'sha256': compiler['backend_sha256']}, compiler['sdk_settings']]
    unique = {}
    for r in records:
        p = checked(r)
        if str(p) in unique and unique[str(p)]['sha256'] != r['sha256']:
            raise ValueError('Conflicting common runtime identity')
        unique[str(p)] = {'path': str(p), 'sha256': r['sha256']}
    return dict(precontrol_seal=record(seal_path), identities=list(unique.values()),
                dependency_files=dependencies, dependency_count=len(dependencies),
                compiler=compiler, framework_sha256=seal['framework_sha256'], sdk_sha256=seal['sdk_sha256'],
                dsp_lab=seal['dsp_lab'])


def verify_common_runtime(bound):
    current = common_runtime(checked(bound['precontrol_seal']))
    if current != bound:
        raise ValueError('Full common runtime binding changed')
    return current


def wrapped(value):
    return math.atan2(math.sin(value), math.cos(value))


def measure(audio):
    z = harmonic_components(audio, 250, 48000, start_frame=144000,
                            stop_frame=240000, max_harmonics=8, channel=0)
    levels = 20 * np.log10(np.maximum(np.abs(z), 1e-20))
    reliable = (levels >= -80) & (levels >= float(max(levels)) - 60)
    return {'complex': [[float(v.real), float(v.imag)] for v in z],
            'levels_dbfs': levels.tolist(), 'raw_phase_rad': np.angle(z).tolist(),
            'phase_reliable': reliable.tolist()}


def contrast_score(rows):
    by_id = {r['id']: r for r in rows}
    if len(by_id) != len(rows) or set(by_id) - set(CASE_IDS):
        raise ValueError('Duplicate or undeclared diagnostic cases')
    contrasts = []
    for name in CONDITIONS:
        for f in FORMANTS:
            cid, bid = f'{name}-F{f:+d}', f'baseline-F{f:+d}'
            for h in (2, 3):
                deltas, reliability, missing = {}, {}, []
                for role in ('reference', 'candidate'):
                    pair = []
                    for identifier in (cid, bid):
                        m = by_id.get(identifier, {}).get('measurements', {}).get(role)
                        if m is None:
                            missing.append(identifier + '/' + role)
                        pair.append(m)
                    if all(m is not None for m in pair):
                        a, b = pair
                        phases = [a['raw_phase_rad'][h-1], b['raw_phase_rad'][h-1]]
                        if not all(math.isfinite(p) for p in phases):
                            missing.append(cid + '/' + role + '/nonfinite_phase')
                        else:
                            deltas[role] = wrapped(phases[0] - phases[1])
                            reliability[role] = {'condition': bool(a['phase_reliable'][h-1]),
                                                 'baseline': bool(b['phase_reliable'][h-1])}
                good = not missing and all(all(v.values()) for v in reliability.values())
                signed = wrapped(deltas['candidate'] - deltas['reference']) if not missing else None
                error = abs(signed) if signed is not None else None
                contrasts.append(dict(id=f'{cid}/H{h}', condition_id=cid, baseline_id=bid,
                                      formant=f, harmonic=h, condition_minus_baseline_phase_rad=deltas,
                                      reliability=reliability, missing=missing, reliable=good,
                                      raw_signed_wrapped_error_rad=signed, raw_absolute_wrapped_error_rad=error,
                                      scored_error_rad=error if good else None))
    rankable = len(rows) == 12 and all(c['reliable'] for c in contrasts)
    errors = [c['scored_error_rad'] for c in contrasts] if rankable else []
    return dict(contrast_count=20, reliable_contrast_count=sum(c['reliable'] for c in contrasts),
                rankable=rankable, phase_mae_rad=float(np.mean(errors)) if rankable else None,
                descriptive_phase_rmse_rad=float(np.sqrt(np.mean(np.square(errors)))) if rankable else None,
                descriptive_phase_max_rad=max(errors) if rankable else None, contrasts=contrasts, method=METHOD)


def existing_board():
    """Only public development board and existing licensed reference archives."""
    config_path, report_path = BOARD / 'config.json', BOARD / 'report.json'
    config, prior = read(config_path), read(report_path)
    index = read(ROOT / 'evidence/formant-500/agent001-code-index.json')
    if (record(config_path)['sha256'] != index['capture_config_sha256']
            or record(report_path)['sha256'] != index['capture_report_sha256']
            or config != read(ROOT / 'evidence/formant-500/agent001-policy.json')
            or config['dsp_lab'] != toolchain()
            or (config['sample_rate'], config['block'], config['frames']) != (48000, 128, 288000)):
        raise ValueError('Existing diagnostic policy/report/runtime changed')
    old = {r['id']: r for r in prior['rows']}
    rows, identity = [], [record(config_path), record(report_path), record(BOARD / 'capture-complete.json')]
    for identifier in CASE_IDS:
        eid = identifier + '-B088'
        c = next(c for c in config['cases'] if c['id'] == eid)
        inp = checked({'path': c['input'], 'sha256': c['input_sha256']})
        d = BOARD / eid
        rp, mp = d / 'reference/output.wav', d / 'reference/manifest.json'
        if sha256(rp) != old[eid]['hashes']['reference_audio'] or sha256(mp) != old[eid]['hashes']['reference_manifest']:
            raise ValueError('Existing reference archive identity changed: ' + eid)
        controls = {**DEFAULTS, 'Formant': c['formant']}
        m = validate_capture_archive(mp, inp, rp, plugin_path=Path(config['reference']),
              expected={'sample_rate': 48000, 'block_size': 128, 'normalization': 'none',
                        'host_latency_compensation': False, 'reset': 'fresh instance, reset=False',
                        'settings': reference_controls(controls)},
              readback=reference_controls(controls), numeric_atol=.05)
        if m['plugin_sha256'] != config['reference_bundle_hashes']:
            raise ValueError('Existing reference bundle identity changed')
        a, ref = read_float32_stereo(inp, 48000), read_float32_stereo(rp, 48000)
        if a.shape != (288000, 2) or ref.shape != a.shape:
            raise ValueError('Existing board shape changed')
        measured = measure(ref)
        if measured['complex'] != old[eid]['measurements']['reference']['complex']:
            raise ValueError('Reference raw components did not reproduce')
        native = old[eid]['measurements']['native']
        row = dict(id=identifier, existing_case_id=eid, formant=c['formant'], input=record(inp),
                   reference_audio=record(rp), reference_manifest=record(mp),
                   reference_readback=m['readback'], reference_reported_latency_samples=m['reported_latency_samples'],
                   measurements={'reference': measured,
                                 'candidate': {**native, 'raw_phase_rad': [math.atan2(v[1], v[0]) for v in native['complex']]}})
        rows.append(row)
        identity.extend([row['input'], row['reference_audio'], row['reference_manifest']])
    for f in FORMANTS:
        b = read_float32_stereo(checked(next(r for r in rows if r['id'] == f'baseline-F{f:+d}')['input']), 48000)
        for r in rows:
            if r['formant'] == f:
                a = read_float32_stereo(checked(r['input']), 48000)
                if not np.array_equal(a[144000:240000], b[144000:240000]):
                    raise ValueError('Diagnostic input suffix differs')
    return dict(cases=rows, identities=identity, reference_config=record(config_path),
                reference_report=record(report_path), reference_version=config['reference_version'],
                reference_bundle_hashes=config['reference_bundle_hashes'],
                known_B088_existing_only=contrast_score(rows))


def verify_development_freeze(summary, original_freeze):
    if (original_freeze.get('selection_score') != '132 shifted natural cases, fixed-delay mixed change versus B088'
            or summary.get('selection_score') != 'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db'
            or any(summary.get(k) != v for k, v in original_freeze.items() if k != 'selection_score')):
        raise ValueError('Selected development frozen source/build snapshot or exact selection score differs')


def candidate_identity(entry, common):
    p = checked(entry['summary'])
    s = read(p)
    if (s['candidate']['candidate_id'] != entry['candidate_id'] or s['status'] != 'measured_development'
            or s['separate_control'] or not s['development_eligible'] or s['score_db'] >= 0
            or len(s['rows']) != 210 or not s['rankable']):
        raise ValueError('Selected development eligibility differs')
    for key in ('score_db', 'dR_db', 'dS_db'):
        if s[key] != entry[key]:
            raise ValueError('Selected development scalar differs: ' + key)
    bpath = p.parent / 'build.json'
    build = read(checked({'path': str(bpath), 'sha256': s['build_provenance_sha256']}))
    binary = checked(entry['binary'])
    if str(binary) != str(Path(build['binary']).resolve()) or sha256(binary) != s['candidate_sha256'] or sha256(binary) != build['binary_sha256']:
        raise ValueError('Selected exact binary differs')
    identities = [record(p), record(bpath), record(binary), record(p.parent / 'frozen.json')]
    for rel, digest in s['source_sha256'].items():
        identities.append({'path': str(checked({'path': str(p.parent / rel), 'sha256': digest})), 'sha256': digest})
    for name, digest in [('manifest.json', s['manifest_sha256']), ('model-provenance.json', s['model_provenance_sha256']),
                         ('readback.json', s['independent_readback_sha256'])]:
        identities.append(record(checked({'path': str(p.parent / name), 'sha256': digest})))
    for suite, digest in s['study_summary_sha256'].items():
        identities.append(record(checked({'path': str(p.parent / 'studies' / suite / 'summary.json'), 'sha256': digest})))
    original_freeze = read(p.parent / 'frozen.json')
    verify_development_freeze(s, original_freeze)
    if s['definitions'] != build['definitions']:
        raise ValueError('Selected development frozen source/build snapshot differs')
    for file in (ROOT / 'comparison/candidate_host.py', ROOT / 'comparison/run.py'):
        if s['tracked_sha256'][str(file)] != sha256(file):
            raise ValueError('Normal candidate adapter differs from development')
    for r in common['dependency_files']:
        if s['tracked_sha256'].get(r['path']) != r['sha256']:
            raise ValueError('Selected development full runtime differs: ' + r['path'])
    compiler = common['compiler']
    if (s['framework_sha256'] != common['framework_sha256'] or s['dsp_lab'] != common['dsp_lab']
            or build['compiler'] != compiler['compiler_command']
            or build['compiler_path'] != compiler['compiler_path']
            or build['compiler_sha256'] != compiler['compiler_sha256']):
        raise ValueError('Selected development compiler/framework differs')
    cal = list(s['calibration'].values())
    if len(cal) != 4 or any(c != cal[0] for c in cal):
        raise ValueError('Four existing fixed neutral calibrations must agree')
    return dict(**entry, identities=identities, calibration=s['calibration'], definitions=s['definitions'],
                development_summary=row_scalars(s), build=record(bpath))


def row_scalars(s):
    return {k: s[k] for k in ('score_db', 'dR_db', 'dS_db')}


def verify_identity(item):
    for r in item['identities']:
        checked(r)


def check_plan(plan):
    entries = plan['candidates']
    if not (0 <= len(entries) <= 16) or len({e['candidate_id'] for e in entries}) != len(entries):
        raise ValueError('Require declared deduplicated subset of at most 16')
    # Independent selector binds the complete 80 outcomes and exact subset;
    # capture cannot expand it, replace a binary or add controls.
    if plan.get('all_80_complete') is not True:
        raise ValueError('All 80 complete declaration required')
    primary, worst = plan.get('lowest_primary_top8', []), plan.get('lowest_worst_top8', [])
    expected_ids = set(primary) | set(worst)
    if (len(primary) > 8 or len(worst) > 8 or len(primary) != len(set(primary)) or len(worst) != len(set(worst))
            or {e['candidate_id'] for e in entries} != expected_ids
            or primary != plan.get('primary_ranking', [])[:8]
            or worst != plan.get('worst_ranking', [])[:8]):
        raise ValueError('Exact declared deduplicated top8 union differs')
    expected_projection = {**PROJECTION, 'harmonics': PROJECTION['measured_harmonics'],
                           'selected_harmonics': PROJECTION['scored_harmonics']}
    del expected_projection['measured_harmonics'], expected_projection['scored_harmonics']
    expected_order = [dict(condition=n, formant=f, harmonic=h)
                      for n in CONDITIONS for f in FORMANTS for h in (2, 3)]
    if (plan.get('case_ids') != list(CASE_IDS) or plan.get('projection') != expected_projection
            or plan.get('runtime') != toolchain() or plan.get('complete_required') is not True
            or plan.get('contrast_order') != expected_order):
        raise ValueError('Exact declared cases/projection/runtime/all20 order differs')


def freeze(plan_path, output):
    plan = read(plan_path)
    check_plan(plan)
    development = read(ROOT / 'evidence/formant-500/development-seal.json')
    common = common_runtime(checked(development['precontrol_seal']))
    board = existing_board()
    if plan['reference_config'] != board['reference_config'] or len(plan['cases']) != 12:
        raise ValueError('Plan and existing board reference configuration differ')
    for declared, actual in zip(plan['cases'], board['cases']):
        if any(declared[k] != actual[k] for k in ('id', 'existing_case_id', 'formant', 'input', 'reference_audio', 'reference_manifest')):
            raise ValueError('Exact plan case/input/reference bindings differ')
    candidates = [candidate_identity(e, common) for e in plan['candidates']]
    tests_path = HERE / 'tests-passed-v3-final.json'
    tests = read(tests_path)
    if (tests.get('status') != 'passed_synthetic_only' or checked(tests['adapter']) != Path(__file__).resolve()
            or checked(tests['test_script']) != HERE / 'test_phase_board_v3.py'):
        raise ValueError('Preparation test identities differ from executing adapter')
    checked(tests['console_log'])
    result = dict(schema='voxshift-f500-agent092-diagnostic-freeze-v3',
                  status='frozen_before_any_selected_candidate_diagnostic_capture',
                  created_utc=datetime.now(timezone.utc).isoformat(), phase_selection_plan=record(plan_path),
                  candidates=candidates, existing_board=board, runtime=runtime(), common_runtime=common, projection=PROJECTION,
                  preparation_tests=record(tests_path),
                  timing=TIMING, controls={f'F{f:+d}': {**DEFAULTS, 'Formant': f} for f in FORMANTS},
                  method=METHOD, captures_per_candidate=12, expected_contrast_count=20,
                  retry_policy='No repeat, overwrite, replacement or retry of successful or failed captures.',
                  retention='Move complete DSP Lab workspace to a new local case directory on success and every catchable failure; retain all selected audio.',
                  new_reference_captures=0, selected_candidate_captures_so_far=0,
                  private_F500_access=False)
    fresh_json(output, result)
    return result


def validate_candidate_manifest(m, item, case, source):
    controls = {**DEFAULTS, 'Formant': case['formant']}
    if (m['plugin_sha256'] != item['binary']['sha256'] or m['settings'] != controls
            or m['sample_rate'] != 48000 or m['block_size'] != 128 or m['frames'] != len(source)
            or source.shape != (288000, 2) or m['program'] != 0 or m['normalization'] != 'none'
            or m['host_latency_compensation'] is not False or m['reset'] != TIMING['reset']
            or m['dsp_lab'] != toolchain() or set(m['readback']) != set(controls)
            or any(abs(m['readback'][k]['units'] - v) > 1e-4 for k, v in controls.items())
            or m['reported_latency_samples'] != item['calibration']['f100']['reported_latency_samples']['candidate']):
        raise ValueError('Native physical readback, shape, calibration, runtime or timing differs')


def capture_case(item, case, destination):
    """Thin native policy: DSP Lab transport/workspace; existing ABI adapter."""
    if destination.exists():
        raise FileExistsError('Capture may not be repeated: ' + str(destination))
    verify_identity(item)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with audio_workspace() as scratch:
        try:
            source = read_float32_stereo(checked(case['input']), 48000)
            config = scratch / 'candidate-config.json'
            write_json(config, dict(plugin=str(checked(item['binary'])), rate=48000, block=128,
                                    controls={**DEFAULTS, 'Formant': case['formant']}))
            output = render_float32([sys.executable, ROOT / 'comparison/candidate_host.py',
                                    config, scratch / 'candidate-manifest.json'], source)
            wavfile.write(scratch / 'candidate.wav', 48000, output)
            m = read(scratch / 'candidate-manifest.json')
            m.update(input_sha256=case['input']['sha256'], output_sha256=sha256(scratch / 'candidate.wav'))
            write_json(scratch / 'candidate-manifest.json', m)
            validate_candidate_manifest(m, item, case, source)
            persisted = read_float32_stereo(scratch / 'candidate.wav', 48000)
            if not np.array_equal(output, persisted) or persisted.shape != source.shape:
                raise ValueError('Persisted native audio differs or shape changed')
            ref = read_float32_stereo(checked(case['reference_audio']), 48000)
            row = dict(id=case['id'], formant=case['formant'], status='captured_once',
                       measurements={'reference': case['measurements']['reference'], 'candidate': measure(persisted)},
                       raw_full=compare(ref, persisted, 48000),
                       raw_coherent_window=compare(ref[144000:240000], persisted[144000:240000], 48000),
                       readback=m['readback'], reported_latency_samples=m['reported_latency_samples'],
                       shape=list(persisted.shape), candidate_output_sha256=m['output_sha256'])
            fresh_json(scratch / 'measurement-first-read.json', row)
            shutil.move(str(scratch), str(destination))
            row.update(candidate_audio=record(destination / 'candidate.wav'),
                       candidate_manifest=record(destination / 'candidate-manifest.json'))
            return row
        except BaseException as e:
            if scratch.exists():
                fresh_json(scratch / 'failure.json', dict(status='failed_preserved_no_retry', rankable=False,
                                                        error=f'{type(e).__name__}: {e}', retry_count=0))
                shutil.move(str(scratch), str(destination))
            raise


def second_read(item, case, row):
    verify_identity(item)
    source = read_float32_stereo(checked(case['input']), 48000)
    ref = read_float32_stereo(checked(case['reference_audio']), 48000)
    cand = read_float32_stereo(checked(row['candidate_audio']), 48000)
    m = read(checked(row['candidate_manifest']))
    validate_candidate_manifest(m, item, case, source)
    rm = read(checked(case['reference_manifest']))
    if (rm['readback'] != case['reference_readback'] or rm['reported_latency_samples'] != case['reference_reported_latency_samples']
            or m['input_sha256'] != case['input']['sha256'] or m['output_sha256'] != sha256(checked(row['candidate_audio']))
            or cand.shape != source.shape or ref.shape != source.shape or measure(ref) != row['measurements']['reference']
            or measure(cand) != row['measurements']['candidate']
            or compare(ref, cand, 48000) != row['raw_full']
            or compare(ref[144000:240000], cand[144000:240000], 48000) != row['raw_coherent_window']
            or m['readback'] != row['readback'] or list(cand.shape) != row['shape']):
        raise ValueError('Independent second read raw components/metrics/hashes/readback/shape differ')
    return dict(case_id=case['id'], raw_components_equal=True, raw_metrics_equal=True,
                input=case['input'], reference_audio=case['reference_audio'],
                candidate_audio=row['candidate_audio'], candidate_manifest=row['candidate_manifest'],
                controls_and_shape_equal=True)


def authorize(frozen, freeze_path, authorization):
    if (authorization.get('status') != 'root_authorized_diagnostic_subset'
            or authorization.get('phase_selection_plan_sha256') != frozen['phase_selection_plan']['sha256']
            or authorization.get('diagnostic_freeze_sha256') != sha256(freeze_path)):
        raise ValueError('Explicit root authorization must bind exact completed plan and diagnostic freeze hashes')


def render(freeze_path, authorization_path, output, public_output):
    frozen = read(freeze_path)
    authorize(frozen, freeze_path, read(authorization_path))
    if frozen['runtime'] != runtime():
        raise ValueError('Executing adapter or runtime differs from freeze')
    verify_common_runtime(frozen['common_runtime'])
    checked(frozen['phase_selection_plan'])
    checked(frozen['preparation_tests'])
    check_plan(read(checked(frozen['phase_selection_plan'])))
    for r in frozen['existing_board']['identities']:
        checked(r)
    for item in frozen['candidates']:
        verify_identity(item)
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    if Path(public_output).exists():
        raise FileExistsError('Preserve prior public diagnostic report')
    fresh_json(output / 'execution-freeze.json', dict(freeze=record(freeze_path), authorization=record(authorization_path), runtime=runtime()))
    results = []
    b088 = frozen['existing_board']['known_B088_existing_only']
    for item in frozen['candidates']:
        rows, failures = [], []
        identifier = item['candidate_id']
        for case in frozen['existing_board']['cases']:
            print('CAPTURE_ONCE', identifier, case['id'], flush=True)
            try:
                row = capture_case(item, case, output / identifier / case['id'])
            except Exception as e:
                row = dict(id=case['id'], status='failed_no_retry', error=f'{type(e).__name__}: {e}',
                           measurements={'reference': case['measurements']['reference']})
                failures.append(dict(case_id=case['id'], error=row['error']))
            rows.append(row)
        # Independent raw-file read, hash/control/shape checks precede any score/report.
        rereads = []
        for case, row in zip(frozen['existing_board']['cases'], rows):
            if row['status'] == 'captured_once':
                try:
                    rereads.append(second_read(item, case, row))
                except Exception as e:
                    failures.append(dict(case_id=case['id'], stage='independent_second_read', error=f'{type(e).__name__}: {e}'))
        scored = contrast_score(rows)
        if failures:
            scored.update(rankable=False, phase_mae_rad=None, descriptive_phase_rmse_rad=None, descriptive_phase_max_rad=None)
        for c, base in zip(scored['contrasts'], b088['contrasts']):
            if c['id'] != base['id']:
                raise ValueError('Known B088 phase contrast order differs')
            c['known_B088_absolute_wrapped_error_rad'] = base['raw_absolute_wrapped_error_rad']
            c['descriptive_error_change_vs_existing_B088_rad'] = (c['raw_absolute_wrapped_error_rad'] - base['raw_absolute_wrapped_error_rad']) if c['raw_absolute_wrapped_error_rad'] is not None else None
        result = dict(candidate_id=identifier, identity=item, rows=rows, independent_second_reads=rereads,
                      failures=failures, capture_attempt_count=12, retry_count=0, **scored)
        fresh_json(output / identifier / 'summary.json', result)
        results.append(result)
        print(json.dumps({k: result[k] for k in ('candidate_id', 'rankable', 'phase_mae_rad', 'reliable_contrast_count')}), flush=True)
    if runtime() != frozen['runtime']:
        raise ValueError('Adapter/runtime changed during capture')
    verify_common_runtime(frozen['common_runtime'])
    for r in frozen['existing_board']['identities']:
        checked(r)
    for item in frozen['candidates']:
        verify_identity(item)
    # All rows, including unreliable values and regressions, remain public scalars;
    # actual audio/paths/manifests remain exclusively in the local execution report.
    public_results = [{k: r[k] for k in ('candidate_id', 'rankable', 'phase_mae_rad',
                      'descriptive_phase_rmse_rad', 'descriptive_phase_max_rad', 'contrast_count',
                      'reliable_contrast_count', 'contrasts', 'capture_attempt_count', 'retry_count')}
                      | {'development': r['identity']['development_summary'],
                         'failures': [{k: f[k] for k in ('case_id', 'stage') if k in f}
                                      | {'error_type': f['error'].split(':', 1)[0]} for f in r['failures']],
                         'case_scalars': [{k: row[k] for k in ('id', 'status', 'measurements', 'raw_full', 'raw_coherent_window', 'shape') if k in row} for row in r['rows']],
                         'binary_sha256': r['identity']['binary']['sha256'],
                         'summary_sha256': r['identity']['summary']['sha256'],
                         'independent_second_read_count': len(r['independent_second_reads']),
                         'both_mean_components_below_B088': r['identity']['dR_db'] < 0 and r['identity']['dS_db'] < 0} for r in results]
    ranked = sorted([r for r in public_results if r['rankable']], key=lambda r: (r['phase_mae_rad'], r['candidate_id']))
    report = dict(status='complete_once_diagnostic_subset', schema='voxshift-f500-agent092-diagnostics-v3',
                  phase_selection_plan_sha256=frozen['phase_selection_plan']['sha256'], diagnostic_freeze_sha256=sha256(freeze_path),
                  executing_adapter_sha256=sha256(__file__), runtime=frozen['runtime'], projection=PROJECTION, timing=TIMING,
                  common_runtime={'precontrol_seal': frozen['common_runtime']['precontrol_seal'],
                                  'dependency_count': frozen['common_runtime']['dependency_count'],
                                  'verified_before_after':True},
                  method=METHOD, results=public_results, known_B088_existing_only=b088,
                  ranked_declared_subset=[dict(candidate_id=r['candidate_id'], phase_mae_rad=r['phase_mae_rad']) for r in ranked],
                  all20_mandatory=True, new_reference_captures=0, new_private_F500_access=False,
                  retained_audio='All selected diagnostic audio retained locally; none disposed.',
                  conclusion='Descriptive mechanistic comparison only within declared subset; no sonic identity, fresh qualification, listening, installation or promotion verdict.')
    fresh_json(output / 'summary.json', {**report, 'local_full_results': results})
    fresh_json(public_output, report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest='command', required=True)
    q = sp.add_parser('preflight'); q.add_argument('--output', type=Path, required=True)
    q = sp.add_parser('freeze'); q.add_argument('--plan', type=Path, required=True); q.add_argument('--output', type=Path, required=True)
    q = sp.add_parser('render'); q.add_argument('--freeze', type=Path, required=True); q.add_argument('--authorization', type=Path, required=True); q.add_argument('--output', type=Path, required=True); q.add_argument('--public-output', type=Path, required=True)
    a = p.parse_args()
    if a.command == 'preflight':
        result = dict(status='prepared_no_selected_candidate_captures', existing_board=existing_board(),
                      runtime=runtime(), projection=PROJECTION, timing=TIMING, method=METHOD,
                      new_reference_captures=0, new_selected_candidate_captures=0, private_F500_access=False)
        fresh_json(a.output, result)
    elif a.command == 'freeze':
        result = freeze(a.plan, a.output)
    else:
        result = render(a.freeze, a.authorization, a.output, a.public_output)
    print(json.dumps({'status': result['status'], 'output': str(a.output)}), flush=True)


if __name__ == '__main__':
    main()
