"""Read-only independent verification of082's four frozen retained STATE cases.

Uses existing provenance/readers/chunk decoding, never imports the capture driver
and never loads a plugin. Writes one compact verification artifact once.
"""
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'comparison'), str(ROOT / 'scripts')]
import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import toolchain, write_json
import parameter100 as core
from presets import parse_chunk

EVIDENCE = ROOT / 'evidence/parameter-100'
RUN = Path('/private/tmp/voxshift-p100-runs/agent082-state-001')
OUT = EVIDENCE / 'agent082-final-verification.json'
if OUT.exists():
    raise FileExistsError('Do not replace retained verification')

plan_record = {'path': str(EVIDENCE / 'agent082-prospective-plan.json'),
    'sha256': 'c9de377f090ce14393134b2acf2a5af8c24fb18b8083b584180a0e25d8b8ca29'}
report_record = {'path': str(RUN / 'report.json'),
    'sha256': 'c7552cab542bf29d8acf2ab09fd228232d6deac1c20768a3797ca61c0f275e96'}
plan = core.read(core.checked_file(plan_record))
report = core.read(core.checked_file(report_record))
runtime = core.read(core.checked_file(plan['runtime']))
records = [plan['build'], plan['runtime'], plan['protocol'], plan['baseline_report'], plan['input'],
    plan['legacy_fixture'], plan['source_boundary_audit'], *plan['build_records'], *plan['source_records'],
    report['authorization'], report['driver'], *runtime['guard_records']]
for record in records:
    core.checked_file(record)
build = core.read(plan['build']['path'])
build_linkage = core._build_records(build) == plan['build_records']
runtime_exact = sys.executable == runtime['python'] and toolchain() == runtime['dsp_lab'] and toolchain()['source_commit'] == core.PIN
artifact_records = []
case_details, reader_one, reader_two, cases = {}, {}, {}, []
chunk_count = 0
for declared, captured in zip(plan['cases'], report['cases'], strict=True):
    if declared['id'] != captured['id']:
        raise ValueError('Case identity/order mismatch')
    for key in ('config', 'evidence', 'output'):
        artifact_records.append(captured[key])
        core.checked_file(captured[key])
    config = core.read(captured['config']['path'])
    detail = core.read(captured['evidence']['path'])
    case_details[captured['id']] = detail
    state_chunks_ok = True
    for label, state in detail['route_snapshots'].items():
        chunk_record = detail['chunk_records'][label]
        artifact_records.append(chunk_record)
        data = core.checked_file(chunk_record).read_bytes()
        plain, extra = parse_chunk(data)
        state_chunks_ok &= data == base64.b64decode(state['state_base64'], validate=True)
        state_chunks_ok &= plain == state['plain_state'] and extra.hex() == state['extra_state_hex']
        state_chunks_ok &= list(plain) == state['state_ids'] and len(data) == state['state_bytes']
        chunk_count += 1
    if 'legacy_input_chunk' in detail:
        artifact_records.append(detail['legacy_input_chunk'])
        legacy = core.checked_file(detail['legacy_input_chunk']).read_bytes()
        fixture = core.read(plan['legacy_fixture']['path'])
        state_chunks_ok &= legacy == base64.b64decode(fixture['chunk_base64'], validate=True)
        chunk_count += 1
    requested_ok = True
    max_normalized_delta, max_physical_delta = 0., 0.
    for label in ('before_audio', 'after_audio'):
        state = detail['route_snapshots'][label]
        nd = np.asarray(state['normalized'][:8]) - declared['normalized_eight']
        pd = np.asarray([state['plain_state'][key] for key in plan['native_parameter_ids'][:8]]) - declared['physical_eight']
        max_normalized_delta = max(max_normalized_delta, float(np.max(np.abs(nd))))
        max_physical_delta = max(max_physical_delta, float(np.max(np.abs(pd))))
        requested_ok &= bool(np.isfinite(nd).all() and np.isfinite(pd).all() and np.max(np.abs(nd)) <= 1e-6 and np.max(np.abs(pd)) <= 1e-4)
        requested_ok &= abs(state['normalized'][10] - declared['expected_selector']) <= 1e-6
        requested_ok &= state['program'] == declared['expected_program']
        requested_ok &= state['program_name'] == plan['original_program_indices_and_names'][str(declared['expected_program'])]
        requested_ok &= state['extra_state_hex'] == bytes([1, declared['expected_program']]).hex()
        requested_ok &= state['state_ids'] == plan['native_parameter_ids'] and state['num_parameters'] == 11 and state['num_programs'] == 7
        requested_ok &= state['unique_id'] == 0x467A6852 and state['channels'] == [2, 2] and state['reported_latency_samples'] == 2048
    audio = read_float32_stereo(captured['output']['path'], plan['sample_rate'])
    rate2, audio2 = wavfile.read(captured['output']['path'])
    reader_one[captured['id']], reader_two[captured['id']] = audio, audio2
    peak = float(np.max(np.abs(audio.astype(float))))
    peak_db = float(20 * np.log10(peak))
    level_recomputed = {'finite': bool(np.isfinite(audio).all()), 'frames': len(audio),
        'peak_linear': peak, 'peak_dbfs': peak_db, 'headroom_db': -peak_db,
        'rms_full_dbfs': float(20 * np.log10(np.sqrt(np.mean(audio.astype(float) ** 2)))),
        'absolute_samples_ge_unity': int(np.count_nonzero(np.abs(audio) >= 1)),
        'headroom_pass': bool(np.isfinite(audio).all() and 0 < peak < 1)}
    readers_exact = rate2 == plan['sample_rate'] and audio2.dtype == np.float32 and np.array_equal(audio, audio2)
    case_pass = (config == declared and detail['id'] == declared['id'] and state_chunks_ok and requested_ok
        and readers_exact and audio.shape == (156000, 2) and level_recomputed == detail['measurements']
        and level_recomputed == captured['measurements'] and level_recomputed['headroom_pass']
        and detail['status'] == 'completed' and detail['processed_frames'] == 156000
        and all(detail['route_checks'].values()) and detail['all_functional_checks_pass'])
    cases.append({'id': captured['id'], 'pass': bool(case_pass),
        'full_chunk_files_match_snapshots_and_decode': bool(state_chunks_ok),
        'requested_control_and_metadata_checks': bool(requested_ok),
        'maximum_normalized_readback_delta': max_normalized_delta,
        'maximum_physical_readback_delta': max_physical_delta,
        'independent_reader_equality': bool(readers_exact), 'measurements_recomputed_exact': level_recomputed == captured['measurements'],
        'peak_linear': peak, 'headroom_db': -peak_db, 'absolute_samples_ge_unity': level_recomputed['absolute_samples_ge_unity']})

pairs = []
for pair in report['pairs']:
    aid, bid = pair['case_ids']
    a, b = case_details[aid], case_details[bid]
    stage_checks = {}
    for label in ('before_audio', 'after_audio'):
        sa, sb = a['route_snapshots'][label], b['route_snapshots'][label]
        fields = ('normalized', 'program', 'program_name', 'plain_state', 'extra_state_hex', 'state_base64',
            'state_bytes', 'state_ids', 'reported_latency_samples', 'num_programs', 'num_parameters', 'unique_id', 'channels')
        stage_checks[label] = all(sa[key] == sb[key] for key in fields)
    reads_exact = [bool(np.array_equal(reader[aid], reader[bid])) for reader in (reader_one, reader_two)]
    maximum = float(np.max(np.abs(reader_one[aid].astype(float) - reader_one[bid].astype(float))))
    differences = int(np.count_nonzero(reader_one[aid] != reader_one[bid]))
    pairs.append({'pair': pair['pair'], 'pass': all(reads_exact) and all(stage_checks.values()) and pair['pass'],
        'both_readers_recomputed_pair_exact': reads_exact, 'full_observed_states_exact': stage_checks,
        'maximum_absolute_sample_difference': maximum, 'differing_sample_count': differences})

public_path = EVIDENCE / 'agent082-native-state.json'
public = core.read(public_path)
public_exact = all(public[key] == value for key, value in report.items() if key != 'input') and public['retained_report'] == report_record
counts_exact = report['completed_audio_outputs'] == report['plugin_host_loads_attempted'] == len(cases) == 4 and report['malformed_state_host_calls'] == report['reference_host_loads'] == 0
run_files = [p for p in RUN.rglob('*') if p.is_file()]
core._guard(plan, RUN)
result = {'schema': 'voxshift-p100-native-state-final-verification-v1', 'created_utc': datetime.now(timezone.utc).isoformat(),
    'plan': plan_record, 'retained_report': report_record, 'public_report': core.record(public_path),
    'verifier': core.record(Path(__file__)), 'verifier_plugin_loads': 0, 'new_audio_outputs': 0,
    'frozen_record_checks': {'runtime_guard_count': len(runtime['guard_records']),
        'complete_declared_build_source_runtime_record_count': len(records),
        'all_declared_records_rehashed_unchanged': True, 'build_source_inventory_and_compile_linkage': build_linkage,
        'frozen_python_and_dsp_lab': runtime_exact,
        'verified_records_aggregate_sha256': core._key(records)},
    'retained_checks': {'output_config_detail_and_chunk_record_count': len(artifact_records),
        'all_retained_records_rehashed_unchanged': True, 'retained_records_aggregate_sha256': core._key(artifact_records),
        'chunk_file_count': chunk_count, 'output_wav_count': len(list(RUN.rglob('output.wav'))),
        'run_file_count': len(run_files), 'run_bytes': sum(p.stat().st_size for p in run_files),
        'public_matches_retained_report': public_exact, 'exact_original_four_capture_counts': counts_exact},
    'cases': cases, 'pairs': pairs, 'free_bytes_after': shutil.disk_usage(RUN).free,
    'scope': 'Read-only post-capture provenance, chunk/readback and two-reader full PCM verification; no plugin load, new rendering, malformed-state execution, reference-fidelity, hardware or listening claim.'}
result['all_pass'] = bool(build_linkage and runtime_exact and public_exact and counts_exact
    and all(case['pass'] for case in cases) and all(pair['pass'] for pair in pairs))
write_json(OUT, result)
print(json.dumps({'all_pass': result['all_pass'], 'verification': core.record(OUT),
    'runtime_guard_count': len(runtime['guard_records']), 'verified_retained_record_count': len(artifact_records),
    'chunk_files': chunk_count, 'cases': cases, 'pairs': pairs}, indent=2))
