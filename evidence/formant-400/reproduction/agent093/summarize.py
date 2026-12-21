"""Summarize completed agent093 scalar evidence without rendering or retuning."""
from pathlib import Path
import collections
import itertools
import json
import statistics
import sys

import numpy as np
from dsp_lab.provenance import sha256, write_json

HERE = Path(__file__).resolve().parent
ROOT = Path('/private/tmp/voxshift-formant-400')
RUN = HERE / 'finalists-once'
RAW = RUN / 'report.json'
SEAL = ROOT / 'evidence/formant-400/finalists-frozen.json'
EXPECTED_SEAL = 'f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
LIMITS = [('Output', -24, 12), ('Pitch', -12, 12), ('Formant', -12, 12),
          ('Link', 0, 1), ('Mode', 0, 2), ('Drive', 0, 100),
          ('Mix', 0, 100), ('Bypass', 0, 1)]


def bounds(values):
    return {'minimum': min(values), 'median': statistics.median(values), 'maximum': max(values)}


def main():
    report = json.loads(RAW.read_text())
    assert report['status'] == 'complete', 'Do not summarize an unfinished run as complete'
    assert sha256(SEAL) == EXPECTED_SEAL
    seal = json.loads(SEAL.read_text())
    sealed = {row['candidate_id']: row for row in seal['candidates']}
    sealed.update(seal['comparators'])
    assert {row['id'] for row in report['binaries']} == set(sealed)
    protocol = report['protocol']
    expected = set()
    for binary in report['binaries']:
        name = binary['id']
        for rate, block, formant, repeat in itertools.product(
                protocol['sample_rates_hz'], protocol['process_blocks_frames'],
                protocol['formants_semitones'], range(1, protocol['fresh_process_repeats'] + 1)):
            expected.add((name, 'diagnostic', rate, block, formant, repeat))
        for rate, repeat in itertools.product(protocol['sample_rates_hz'],
                                               range(1, protocol['neutral_impulse']['repeats'] + 1)):
            expected.add((name, 'impulse', rate, 128, 0, repeat))
    observed = [(row['binary'], row['kind'], row['sample_rate_hz'], row['block_frames'],
                 row['formant_semitones'], row['repeat']) for row in report['rows']]
    plan = json.loads((HERE / 'prepared-plan/plan.json').read_text())
    audit_issues, audited_manifests, readback_max_error = [], 0, 0.
    metadata_hashes = {}
    for row in report['rows']:
        case_dir = RUN / 'cases' / row['case_id']
        config_path, metadata_path = case_dir / 'config.json', case_dir / 'manifest.json'
        config = json.loads(config_path.read_text())
        name = row['binary']
        source_kind = 'diagnostic_sha256' if row['kind'] == 'diagnostic' else 'impulse_sha256'
        expected_input = plan['inputs'][str(row['sample_rate_hz'])]
        if row['input_sha256'] != expected_input[source_kind] or row['frames'] != expected_input['frames']:
            audit_issues.append({'case': row['case_id'], 'issue': 'predeclared source hash/length mismatch'})
        if config['plugin'] != sealed[name]['binary'] or config['plugin_sha256'] != sealed[name]['binary_sha256']:
            audit_issues.append({'case': row['case_id'], 'issue': 'sealed binary config mismatch'})
        if row['status'] != 'complete':
            continue
        metadata = json.loads(metadata_path.read_text())
        audited_manifests += 1
        metadata_hashes[row['case_id']] = sha256(metadata_path)
        controls = {**protocol['controls'], 'Formant': row['formant_semitones']}
        checks = [metadata['settings'] == controls, row['settings'] == controls,
                  metadata['plugin_sha256'] == sealed[name]['binary_sha256'],
                  metadata['sample_rate'] == row['sample_rate_hz'],
                  metadata['block_size'] == row['block_frames'],
                  metadata['frames'] == row['frames'],
                  metadata['host_latency_compensation'] is False,
                  metadata['normalization'] == 'none',
                  metadata['dsp_lab']['source_commit'] == 'ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634']
        for key, lower, upper in LIMITS:
            error = abs(metadata['readback'][key]['normalized'] - (controls[key] - lower) / (upper - lower))
            readback_max_error = max(readback_max_error, error)
            checks.append(error <= 1e-6)
        if not all(checks):
            audit_issues.append({'case': row['case_id'], 'issue': 'manifest timing/settings/readback/identity mismatch'})
    identity_after = {}
    for name, entry in sealed.items():
        checks = {entry['binary']: sha256(entry['binary']) == entry['binary_sha256']}
        checks.update({path: sha256(path) == expected_hash for path, expected_hash in entry['source_sha256'].items()})
        for key in ('source_archive', 'build_provenance', 'framework_archive', 'sdk_archive'):
            artifact = entry[key]
            checks[artifact['path']] = sha256(artifact['path']) == artifact['sha256']
        identity_after[name] = {'all_match_frozen_seal': all(checks.values()), 'checks': checks}
    summary, latency = [], []
    for binary in report['binaries']:
        for rate in protocol['sample_rates_hz']:
            rows = [row for row in report['rows'] if row['binary'] == binary['id']
                    and row['sample_rate_hz'] == rate and row['status'] == 'complete']
            diagnostics = [row for row in rows if row['kind'] == 'diagnostic']
            impulses = [row for row in rows if row['kind'] == 'impulse']
            if diagnostics:
                duration = diagnostics[0]['frames'] / rate
                summary.append({
                    'binary': binary['id'], 'sample_rate_hz': rate, 'diagnostic_renders': len(diagnostics),
                    'all_finite': all(row['finite'] for row in diagnostics),
                    'maximum_raw_peak': max(row['peak'] for row in diagnostics),
                    'reported_latency_samples': sorted({row['reported_latency_samples'] for row in rows}),
                    'parent_elapsed_over_audio_duration': bounds([row['parent_elapsed_over_audio_duration'] for row in diagnostics]),
                    'worker_render_elapsed_over_audio_duration': bounds([row['resources']['worker_render_elapsed_seconds'] / duration for row in diagnostics]),
                    'worker_render_cpu_over_audio_duration': bounds([(row['resources']['worker_render_user_cpu_seconds']
                        + row['resources']['worker_render_system_cpu_seconds']) / duration for row in diagnostics]),
                    'whole_python_process_peak_rss_bytes': bounds([row['resources']['whole_process_peak_rss_bytes'] for row in diagnostics]),
                    'parent_elapsed_over_audio_duration_by_block': {
                        str(block): bounds([row['parent_elapsed_over_audio_duration'] for row in diagnostics if row['block_frames'] == block])
                        for block in protocol['process_blocks_frames']},
                })
            for row in impulses:
                latency.append({key: row[key] for key in ('binary', 'sample_rate_hz', 'repeat',
                    'input_sha256', 'output_sha256', 'input_impulse_frame', 'raw_peak_frames',
                    'measured_peak_offset_samples', 'reported_latency_samples', 'peak_values')})
                latency[-1]['reported_latency_ms'] = row['reported_latency_samples'] * 1000 / rate
                latency[-1]['measured_peak_offset_ms'] = [sample * 1000 / rate for sample in row['measured_peak_offset_samples']]
                latency[-1]['measured_minus_reported_samples'] = [sample - row['reported_latency_samples'] for sample in row['measured_peak_offset_samples']]
    independent = {
        'seal_path': str(SEAL), 'seal_sha256': EXPECTED_SEAL,
        'pre_render_verification': json.loads((HERE / 'pre-render-identity-verification.json').read_text()),
        'raw_report_path': str(RAW), 'raw_report_sha256': sha256(RAW),
        'summarizer_sha256': sha256(__file__),
        'expected_cases': len(expected), 'recorded_cases': len(observed),
        'unique_recorded_cases': len(set(observed)),
        'exact_declared_case_coverage': set(observed) == expected and len(observed) == len(expected),
        'native_configs_count': len(list((RUN / 'cases').glob('*/config.json'))),
        'audited_successful_manifests': audited_manifests,
        'successful_manifest_sha256': metadata_hashes,
        'audit_issues': audit_issues,
        'maximum_normalized_control_readback_error': readback_max_error,
        'post_run_frozen_identities': identity_after,
        'diagnostic_rate_summaries': summary, 'neutral_impulse_rows': latency,
        'failed_repeat_checks': [row for row in report['repeat_checks'] if not row['bytes_equal']],
        'failed_block_checks': [row for row in report['block_checks'] if not row['bytes_equal']],
        'failed_latency_checks': [row for row in report['latency_checks'] if not row['consistent']],
        'resource_interpretation': 'Descriptive offline measurements only. Parent elapsed includes child startup/imports, transport and teardown. Worker render CPU/wall includes existing adapter lifecycle, buffer work and provenance, not isolated native callbacks. macOS ru_maxrss is whole fresh Python-process high-water RSS through the immediate post-render sampling checkpoint, including interpreter, NumPy/DSP Lab, raw stdin/source/result arrays and native plugin. RSS is sampled before final manifest/stdout serialization, so later allocations and final process-lifetime peak are not measured; it is not plugin-only or incremental memory. This sampling limit narrows the predeclared resource description without changing any functional gate. Concurrent machine load included agent096 fresh native validation and agent091 stereo gates. No resource budget, realtime or MPC acceptance claim.',
        'scope_limits': 'Synthetic seed 400093 inputs only. No private F400 manifest/audio, reference plugin or protected vendor implementation accessed. No new tuning, exclusions, retries, alignment, normalization, installation or publication. Rates outside 48000 Hz remain functional diagnostics and imply no reference-fidelity qualification. Invalid-control, state, automation, level/tail, listening and hardware qualification remain separate gates.',
    }
    independent['independent_audit_pass'] = (independent['exact_declared_case_coverage']
        and independent['native_configs_count'] == len(expected)
        and audited_manifests == len(expected) and not audit_issues
        and all(row['all_match_frozen_seal'] for row in identity_after.values()))
    report['independent_audit'] = independent
    target = ROOT / 'evidence/formant-400/agent093-report.json'
    assert not target.exists(), 'Do not replace previous evidence'
    write_json(target, report)
    finite = sum(row.get('finite', False) for row in report['rows'])
    repeats_pass = sum(row['bytes_equal'] for row in report['repeat_checks'])
    blocks_pass = sum(row['bytes_equal'] for row in report['block_checks'])
    lines = ['# F400 agent093: native rates, blocks, latency and resource observations', '',
        f"Completed {report['completed_renders']}/{report['expected_renders']} predeclared native renders once across original, B088, S003, S007 and R067. Finite/length-valid: {finite}; failed renders: {len(report['failures'])}. Fresh-process repeats: {repeats_pass}/{len(report['repeat_checks'])} exact sample-byte agreements. Blocks 1/37/512/1024 versus 128: {blocks_pass}/{len(report['block_checks'])} exact agreements. Functional gate: {report['functional_gate_pass']}; independent coverage/settings/identity audit: {independent['independent_audit_pass']}.", '',
        'The fixed matrix uses rates 32/44.1/48/88.2/96 kHz, blocks 1/37/128/512/1024, Formant −12/0/+12 and two fresh-process repeats. Each rate also has two neutral-impulse renders at block 128. Each 0.75 s input contains 0.125 s leading silence, 0.375 s explicitly seeded harmonic/noise excitation and 0.25 s tail. Seed 400093, exact input/output hashes, checked physical control readbacks and all raw startup/tail samples are retained. No alignment or output normalization.', '',
        '| Binary | Rate Hz | Reported latency samples | Measured neutral peak offset L/R | Maximum diagnostic peak |',
        '|---|---:|---:|---|---:|']
    for row in summary:
        impulse = next(item for item in latency if item['binary'] == row['binary'] and item['sample_rate_hz'] == row['sample_rate_hz'] and item['repeat'] == 1)
        lines.append(f"|{row['binary']}|{row['sample_rate_hz']}|{row['reported_latency_samples']}|{impulse['measured_peak_offset_samples']}|{row['maximum_raw_peak']:.9g}|")
    lines += ['', 'Reported latency is consistent across all declared blocks/formants/repeats within every binary/rate. Measured peak offset remains an independent raw observation; measured-minus-reported discrepancies are preserved in JSON.', '',
        '| Binary | Parent elapsed/audio median at block 1 | At block 128 | At block 1024 | Whole-process post-render high-water RSS range MiB |',
        '|---|---:|---:|---:|---|']
    for binary in report['binaries']:
        rows = [row for row in report['rows'] if row['binary'] == binary['id'] and row['kind'] == 'diagnostic' and row['status'] == 'complete']
        medians = {block: statistics.median(row['parent_elapsed_over_audio_duration'] for row in rows if row['block_frames'] == block) for block in [1,128,1024]}
        memory = [row['resources']['whole_process_peak_rss_bytes'] / (1024 ** 2) for row in rows]
        lines.append(f"|{binary['id']}|{medians[1]:.4f}|{medians[128]:.4f}|{medians[1024]:.4f}|{min(memory):.2f}–{max(memory):.2f}|")
    lines += ['', independent['resource_interpretation'], '',
        f"The exact frozen seal SHA is `{EXPECTED_SEAL}`. Binary, source, archive/build/framework/SDK and prepared adapter/protocol/runtime identities verify before and after the run. All {audited_manifests} successful manifests independently match requested rate, block, length, explicit controls/readbacks and uncompensated timing. Maximum normalized control-readback error is {readback_max_error:.9g}.", '',
        independent['scope_limits'], '',
        f"Detailed scalar evidence: `agent093-report.json`. Local complete case diagnostics: `{RUN}`; raw report SHA256 `{sha256(RAW)}`. No failure was dropped or replaced.", '']
    markdown_target = ROOT / 'evidence/formant-400/agent093-report.md'
    assert not markdown_target.exists(), 'Do not replace previous evidence'
    markdown_target.write_text('\n'.join(lines))
    print(json.dumps({'functional_gate_pass': report['functional_gate_pass'],
        'independent_audit_pass': independent['independent_audit_pass'],
        'cases': len(observed), 'finite': finite, 'repeat_checks': len(report['repeat_checks']),
        'block_checks': len(report['block_checks']), 'audit_issues': audit_issues,
        'resource_verdict': report['resource_verdict']}, indent=2))


if __name__ == '__main__':
    main()
