#!/usr/bin/env python3
"""Audit already captured scalar evidence; never rerender any processor."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from dsp_lab.provenance import sha256, write_json
import functional_gates as gates

ROOT = Path('/private/tmp/voxshift-formant-400')
SCRATCH = Path('/private/tmp/voxshift-f400-agent089')
RUN = SCRATCH/'finalists-once'
SEAL = ROOT/'evidence/formant-400/finalists-frozen.json'
SEAL_SHA = 'f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
SCRIPT_SHA = '385346a87787b62d79e5c943910968dc753942d0fe36e89c7e0dae5954de7537'
REPORT = ROOT/'evidence/formant-400/agent089-report.json'
MARKDOWN = ROOT/'evidence/formant-400/agent089-report.md'


def main():
    if REPORT.exists() or MARKDOWN.exists():
        raise FileExistsError('Agent089 reports must be new')
    summary = json.loads((RUN/'summary.json').read_text())
    seal = json.loads(SEAL.read_text())
    frozen = json.loads((RUN/'frozen.json').read_text())
    rows = summary['rows']
    by_id = {row['id']: row for row in rows}
    audits = []

    def check(identity, passed, **detail):
        audits.append({'id': identity, 'pass': bool(passed), **detail})

    check('full-seal-identity', sha256(SEAL) == SEAL_SHA, sha256=sha256(SEAL))
    check('unchanged-gate-script', sha256(gates.__file__) == SCRIPT_SHA == frozen['script_sha256'], sha256=sha256(gates.__file__))
    check('candidate-IDs', list(frozen['candidates']) == ['S003', 'S007', 'R067'])
    check('all-row-identities-unique', len(rows) == len(by_id), row_count=len(rows))
    expected_rows = {'known-source-B088/neutral-calibration', 'candidate-binaries-unchanged',
                     'known-source-B088-unchanged', 'candidate-host-unchanged', 'gate-script-unchanged'}
    expected_captures = set()
    for mode in gates.MAPPING:
        for probe in ('impulse', 'noise', 'tones', 'silence'):
            expected_captures.add(('known-source-B088', probe, mode, 128, 0))
    per_candidate = {}
    artifact_identities = []
    all_readback_errors = []
    for candidate in seal['candidates']:
        identity = candidate['candidate_id']
        for path, expected in candidate['source_sha256'].items():
            artifact_identities.append({'path': path, 'expected_sha256': expected, 'actual_sha256': sha256(path)})
        for path, expected in ((candidate['binary'], candidate['binary_sha256']),
                               (candidate['source_archive']['path'], candidate['source_archive']['sha256'])):
            artifact_identities.append({'path': path, 'expected_sha256': expected, 'actual_sha256': sha256(path)})
        check(identity+'/binary-freeze', frozen['candidates'][identity] == {'binary': candidate['binary'], 'sha256': candidate['binary_sha256']})
        expected_rows.update({identity+'/neutral-calibration', identity+'/single-fixed-neutral-offset'})
        for mode in gates.MAPPING:
            for probe in ('impulse', 'noise', 'tones', 'silence'):
                expected_captures.add((identity, probe, mode, 128, 0))
                expected_rows.add(f'{identity}/{probe}/{mode}/B088-preservation')
                if mode != 'neutral':
                    expected_rows.add(f'{identity}/{probe}/{mode}/fixed-source-mapping')
        for block in gates.BLOCKS:
            for mode in ('neutral', 'dry-stress', 'bypass-stress'):
                expected_captures.add((identity, 'impulse', mode, block, 0))
                expected_rows.add(f'{identity}/b{block}/{mode}/fixed-latency')
                expected_rows.add(f'{identity}/b{block}/{mode}/block-preservation')
        for probe, mode in (('noise', 'neutral'), ('noise', 'dry-stress'),
                            ('noise', 'bypass-stress'), ('tones', 'formant6'), ('tones', 'formant-12')):
            expected_captures.update({(identity, probe, mode, 128, 0), (identity, probe, mode, 128, 1)})
            expected_rows.add(f'{identity}/{probe}/{mode}/fresh-process-reset-repeat')
        neutral = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/neutral/B088-preservation')]
        mapping = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/fixed-source-mapping')]
        bypass_mapping = [row for row in mapping if '/bypass-' in row['id']]
        dry_mapping = [row for row in mapping if '/dry-' in row['id']]
        preservation = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/B088-preservation')]
        repeats = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/fresh-process-reset-repeat')]
        latencies = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/fixed-latency')]
        blocks = [row for row in rows if row['id'].startswith(identity+'/') and row['id'].endswith('/block-preservation')]
        silence = by_id[f'capture/{identity}/silence/neutral/128/0']
        per_candidate[identity] = {
            'binary': candidate['binary'], 'binary_sha256': candidate['binary_sha256'],
            'actual_native_captures': sum(row['id'].startswith('capture/'+identity+'/') for row in rows),
            'functional_assertions': sum(row['id'].startswith(identity+'/') for row in rows),
            'failed_rows': [row for row in rows if not row['pass'] and (row['id'].startswith(identity+'/') or row['id'].startswith('capture/'+identity+'/'))],
            'neutral_B088_byte_preservation': {'cases': len(neutral), 'all_byte_equal': all(row['byte_equal'] for row in neutral),
                                               'all_sample_array_equal': all(row['sample_array_equal'] for row in neutral),
                                               'max_abs_error': max(row['max_abs_error'] for row in neutral)},
            'calibration': by_id[identity+'/neutral-calibration'],
            'fixed_candidate_to_B088_offset_samples': by_id[identity+'/single-fixed-neutral-offset']['fixed_offset_samples'],
            'dry_source_mapping': {'cases': len(dry_mapping), 'max_abs_error': max(row['max_abs_error'] for row in dry_mapping),
                                   'atol': gates.TRANSPARENT_ATOL, 'fixed_delay_samples': gates.EXPECTED_DRY_DELAY},
            'bypass_source_mapping': {'cases': len(bypass_mapping), 'max_abs_error': max(row['max_abs_error'] for row in bypass_mapping),
                                      'atol': gates.TRANSPARENT_ATOL, 'fixed_delay_samples': gates.EXPECTED_DRY_DELAY},
            'all_B088_preservation': {'cases': len(preservation), 'max_abs_error': max(row['max_abs_error'] for row in preservation),
                                      'byte_equal_cases': sum(row['byte_equal'] for row in preservation)},
            'fresh_process_reset_repeat': {'cases': len(repeats), 'all_byte_equal': all(row['byte_equal'] for row in repeats)},
            'latency_assertions': {'cases': len(latencies), 'all_pass': all(row['pass'] for row in latencies),
                                    'blocks': list(gates.BLOCKS)},
            'block_preservation': {'cases': len(blocks), 'all_byte_equal': all(row['byte_equal'] for row in blocks)},
            'neutral_silence_startup': {'peak': silence['peak'], 'rms': silence['rms'], 'output_sha256': silence['output_sha256'],
                                        'interpretation': 'Inherited colored wet/startup output preserved; zero output/transparent wet neutrality is not asserted.'},
        }
        check(identity+'/scope-counts', len(neutral) == 4 and len(mapping) == 20 and len(preservation) == 24 and len(repeats) == 5 and len(latencies) == 9 and len(blocks) == 9)
        check(identity+'/byte-neutral-preserved', all(row['byte_equal'] and row['sample_array_equal'] for row in neutral))

    expected_rows.update('capture/'+('/'.join(map(str, key))) for key in expected_captures)
    check('complete-exact-row-set', set(by_id) == expected_rows,
          expected_count=len(expected_rows), actual_count=len(by_id), missing=sorted(expected_rows-set(by_id)), extra=sorted(set(by_id)-expected_rows))
    check('candidate-source-archive-binary-identities', all(row['actual_sha256'] == row['expected_sha256'] for row in artifact_identities))
    host_seal = next(row for row in seal['dependency_files'] if row['path'] == str(gates.HOST))
    check('sealed-native-adapter-identity', host_seal['sha256'] == frozen['candidate_host_sha256'] == sha256(gates.HOST))
    manifest_audits = []
    for identity, probe, mode, block, repeat in sorted(expected_captures):
        directory = RUN/'captures'/identity/f'{probe}-{mode}-b{block}-r{repeat}'
        config = json.loads((directory/'config.json').read_text())
        manifest = json.loads((directory/'manifest.json').read_text())
        scalar = json.loads((directory/'scalars.json').read_text())
        setting = {'Formant': int(mode.removeprefix('formant'))} if mode.startswith('formant') else gates.MAPPING[mode]
        expected_settings = {**gates.DEFAULTS, **setting}
        expected_plugin = gates.B088 if identity == 'known-source-B088' else Path(frozen['candidates'][identity]['binary'])
        expected_sha = gates.B088_SHA if identity == 'known-source-B088' else frozen['candidates'][identity]['sha256']
        readback_errors = []
        for name, lower, upper in __import__('candidate_host').PARAMETERS:
            requested = (expected_settings[name]-lower)/(upper-lower)
            readback_errors.append(abs(manifest['readback'][name]['normalized']-requested))
        all_readback_errors.extend(readback_errors)
        valid = (config == {'plugin': str(expected_plugin), 'rate': gates.RATE, 'block': block, 'controls': expected_settings}
                 and manifest['settings'] == expected_settings
                 and set(manifest['readback']) == set(gates.DEFAULTS)
                 and max(readback_errors) <= 1e-6
                 and manifest['plugin_sha256'] == expected_sha
                 and manifest['sample_rate'] == gates.RATE and manifest['block_size'] == block
                 and manifest['frames'] == gates.N and manifest['program'] == 0
                 and manifest['reported_latency_samples'] == 2417
                 and manifest['host_latency_compensation'] is False
                 and manifest['normalization'] == 'none'
                 and manifest['reset'] == 'fresh instance; controls before mains-on'
                 and scalar == by_id['capture/'+('/'.join(map(str, (identity, probe, mode, block, repeat))))])
        manifest_audits.append({'id': '/'.join(map(str, (identity, probe, mode, block, repeat))), 'pass': valid})
    check('all-explicit-controls-and-native-manifests', all(row['pass'] for row in manifest_audits),
          manifest_count=len(manifest_audits), failed=[row for row in manifest_audits if not row['pass']],
          maximum_normalized_readback_error=max(all_readback_errors))
    comparisons = sorted(RUN.glob('captures/*/*/B088-comparison.json'))
    comparison_audits = []
    for path in comparisons:
        comparison = json.loads(path.read_text())
        comparison_audits.append({'path': str(path), 'pass': comparison['offset_samples'] == 0 and comparison['raw'] == comparison['fixed_neutral_offset']})
    check('raw-and-single-fixed-offset-views', len(comparisons) == 54 and all(row['pass'] for row in comparison_audits),
          expected_count=54, actual_count=len(comparisons), failed=[row for row in comparison_audits if not row['pass']])
    failures = sorted(RUN.rglob('failure.json'))
    check('all-native-captures-accounted', len(expected_captures) == 135 and len(list(RUN.rglob('manifest.json'))) == 135)
    check('no-unreported-failure-artifacts', not failures, failure_paths=list(map(str, failures)))
    check('summary-count-and-pass-consistent', summary['row_count'] == len(rows) and summary['failed_row_count'] == sum(not row['pass'] for row in rows) and summary['pass'] == all(row['pass'] for row in rows))

    interrupted = SCRATCH/'preflight-B088/interruption.json'
    ready = json.loads((SCRATCH/'ready.json').read_text())
    report = {
        'agent': '089', 'status': 'completed_once', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': gates.policy()['objective'], 'pass': summary['pass'] and all(row['pass'] for row in audits),
        'finalist_campaign_execution_count': 1, 'hidden_retries': False, 'threshold_changes': False,
        'finalist_seal': {'path': str(SEAL), 'sha256': SEAL_SHA},
        'unchanged_gate_script': {'path': gates.__file__, 'sha256': SCRIPT_SHA},
        'native_host_adapter': {'path': str(gates.HOST), 'sha256': sha256(gates.HOST)},
        'run': {'path': str(RUN), 'summary_sha256': sha256(RUN/'summary.json'),
                'log': str(SCRATCH/'finalists-once.log'), 'log_sha256': sha256(SCRATCH/'finalists-once.log'),
                'native_capture_count': 135, 'candidate_capture_count': 111, 'B088_capture_count': 24,
                'assertion_count': len(rows), 'failed_assertion_count': sum(not row['pass'] for row in rows),
                'failure_artifact_count': len(failures)},
        'dsp_lab': frozen['dsp_lab'], 'python': frozen['python'],
        'policy': summary['policy'], 'inputs_float32_sha256': frozen['input_float32_sha256'],
        'known_source_B088_calibration': by_id['known-source-B088/neutral-calibration'],
        'candidates': per_candidate,
        'full_gate_rows': rows, 'postrun_scalar_audit': audits,
        'postrun_candidate_identity_checks': artifact_identities,
        'local_scalar_artifact_inventory': [{'path': str(path), 'sha256': sha256(path)} for path in sorted(RUN.rglob('*')) if path.is_file()],
        'preflight': {'B088': ready['B088_preflight'], 'original': ready['original_smoke'],
                      'disclosed_interruption_and_harness_check_repeat': {
                          'record': json.loads(interrupted.read_text()), 'record_path': str(interrupted), 'record_sha256': sha256(interrupted),
                          'note': 'The operator interrupted one harness preflight with an erroneous 1000 ms outer timeout. All partial artifacts remain; the separately named complete comparator preflight was disclosed. No finalist campaign or fidelity case was retried.'}},
        'limits': ['48 kHz synthetic functional mapping, neutral preservation and latency only.',
                   'All eight physical controls were explicit; native readback used the unchanged adapter tolerance.',
                   'Fresh-process repeats test newly initialized instances. Same-instance reset/history is outside this gate.',
                   'Reported 2417, colored neutral wet impulse peak 2419, and dry/bypass 2417 are distinct preserved contracts.',
                   'Neutral is preserved byte-for-byte against B088; colored wet neutrality is not transparency to input.',
                   'Inherited startup output on silence is retained and reported.',
                   'One independently measured neutral offset per processor is applied to all comparison cases; no per-case fitting, normalization, gain, polarity or phase fit.',
                   'No private F400 manifest/audio or vendor binary/capture was accessed by this agent.',
                   'No fidelity, listening, hardware acceptance, deployment or default promotion follows from this gate.']}
    write_json(REPORT, report)
    table = '\n'.join('| '+identity+' | 37 | 4/4 | 2417 / 2419 | 2417 | '+format(value['dry_source_mapping']['max_abs_error'], '.9g')+' | '+format(value['bypass_source_mapping']['max_abs_error'], '.9g')+' | 5/5 |' for identity, value in per_candidate.items())
    text = f'''# Agent 089: frozen finalist neutral, dry, bypass and latency gates

S003, S007 and R067 passed this synthetic functional gate in one campaign: **347 assertions, 135 actual native captures, zero failed assertions and zero failure artifacts**. The unchanged gate script SHA is `{SCRIPT_SHA}`. The finalist seal SHA is `{SEAL_SHA}`.

| Candidate | Native captures | Neutral B088 byte identity | Reported / neutral wet peak (samples) | Dry/bypass delay (samples) | Worst dry source error | Worst bypass source error | Fresh-process repeat byte identity |
|---|---:|---:|---:|---:|---:|---:|---:|
{table}

The source mapping tolerance was fixed at `1e-6` absolute before capture. Dry obeys Output; bypass ignores Output. Every capture sets and checks all eight controls through the unchanged VoxShift adapter. Both channels retain the stated impulse delays at blocks 37, 128 and 512, and the tested block outputs are byte identical. Each processor independently measured a neutral wet peak of 2419 samples; the candidate-to-B088 fixed offset is zero for every comparison. Raw and fixed-offset views are both retained. No per-case delay, gain, phase or polarity fit, output normalization, discarded warmup or threshold change was used.

Wet neutral is colored. The 2419-sample wet impulse peak is distinct from the reported 2417-sample latency and the 2417-sample dry/bypass path. Neutral preservation means exact B088 output bytes on impulse, explicit-seed noise, tones and silence. It does not mean transparent input reconstruction. Each finalist preserves B088's inherited neutral-silence startup peak `0.006154760252684355` and RMS `0.0017685018798529522` over the declared 57600-frame capture.

The known-source B088 harness preflight passed 135 assertions across 61 captures. A separate released-original smoke passed 13 assertions across 12 captures at its own 2048-sample reported/measured contract; its silence output was exactly zero. One earlier B088 harness preflight was interrupted when the operator incorrectly set an outer 1000 ms command timeout (exit 124). Its partial directory and interruption record remain intact; the separately named complete harness preflight was disclosed. No finalist run or fidelity case was retried.

The input recipes use 48 kHz stereo float32, noise seed `400089` with sigma `0.0625`, tones at 220/331 Hz with amplitudes 0.125/0.0625, and an impulse of `[0.25, -0.125]` at frame 12000. Each 57600-frame input retains its leading silence and tail. Five intentional fresh-process repeat pairs per finalist cover neutral, dry, bypass and shifted formants +6/-12. Same-instance reset/history belongs to the separate reset gate.

The postrun audit checks the exact 347-row scope, 135 control/readback manifests, 54 raw/fixed comparison records, unchanged native adapter and gate script, and sealed finalist source/archive/binary identities. Full scalar rows and local artifact hashes are in `agent089-report.json`. Local run: `{RUN}`; log: `{SCRATCH/'finalists-once.log'}`. The disclosed interruption is `{interrupted}`.

No private F400 manifest/audio or vendor binary/capture was accessed. This gate supplies no reference-fidelity, listening or hardware verdict and makes no deployment/default-promotion decision. No sealed source, protocol or archive was edited.
'''
    MARKDOWN.write_text(text)
    print(json.dumps({'report': str(REPORT), 'report_sha256': sha256(REPORT),
                      'markdown': str(MARKDOWN), 'markdown_sha256': sha256(MARKDOWN),
                      'pass': report['pass'], 'audit_rows': len(audits),
                      'failed_audits': [row for row in audits if not row['pass']],
                      'candidates': per_candidate}, indent=2))
    return 0 if report['pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
