#!/usr/bin/env python3
"""Re-read retained own-native results; all processing APIs are measurement-only.

This uses the separately frozen functional V3 interpreter, never the original
fresh-capture environment. It has no host/execute/build/capture call.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
sys.path.insert(0, str(ROOT / 'evidence/formant-500/reproduction/agent093'))
import numpy as np
import native75
import telemetry
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant200_validation import checked_file


def read(path):
    return native75.json.loads(Path(path).read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('ordinary', 'telemetry', 'local_complete', 'public_report'):
        parser.add_argument('--' + name.replace('_', '-'), type=Path, required=True)
    args = parser.parse_args()
    for path in (args.local_complete, args.public_report):
        if path.exists() or path.is_symlink():
            raise FileExistsError('Independent native audit destination must be new')
    ordinary, observed = read(args.ordinary / 'report.json'), read(args.telemetry / 'report.json')
    if (ordinary['status'] != 'complete_selected_estimate_audio_properties_only'
            or observed['status'] != 'complete_observations_with_explicit_unadjudicated_properties'):
        raise ValueError('Complete terminal ordinary and telemetry reports are required')
    checked_file({'path': str(args.ordinary / 'checked-artifacts.json'),
                  'sha256': ordinary['checked_artifacts_sha256']})
    records = read(args.ordinary / 'checked-artifacts.json') + read(args.telemetry / 'checked-artifacts.json')
    for record in records:
        checked_file(record)
    inventories = {'ordinary': bundle_hashes(args.ordinary), 'telemetry': bundle_hashes(args.telemetry)}
    builds = read(checked_file(observed['builds']))
    expected = {c['id']: c for c in builds['rows']}
    if list(ordinary['processors']) != ['T045', 'T040', 'T077'] or set(expected) != set(ordinary['processors']):
        raise ValueError('Exact finalist native roster differs')
    results = {}
    fixtures = {f: native75.profile(f) for f in native75.FREQUENCIES}
    diagnostics = {case['id']: case for case in telemetry.diagnostics()}
    for f0, source in fixtures.items():
        if not np.array_equal(read_float32_stereo(args.ordinary / 'inputs' / (str(f0) + '.wav'), 48000), source):
            raise ValueError('Ordinary input differs from declared public synthetic fixture')
    for name, processor in ordinary['processors'].items():
        rows = processor['rows']
        selected = []
        for row in rows:
            case = args.ordinary / row['id']
            audio = read_float32_stereo(checked_file({'path': str(case / 'output.wav'),
                                                     'sha256': row['output_sha256']}), 48000)
            manifest = read(checked_file({'path': str(case / 'manifest.json'),
                                          'sha256': row['capture_manifest_sha256']}))
            controls = {**native75.DEFAULTS, 'Pitch': row['pitch'], 'Formant': row['formant']}
            native75.validate_manifest(manifest, processor['identity'], controls, 204000)
            measurements = native75.measure_audio(audio, row['f0'], row['pitch'], row['formant'])
            if measurements != row['measurements'] or read(case / 'measurements.json') != row:
                raise ValueError('Independent ordinary native measurements differ: ' + row['id'])
            selected.append({k: row[k] for k in ('id', 'f0', 'pitch', 'formant')})
            selected[-1]['measurements'] = measurements
        aggregate = native75.aggregate(rows)
        if aggregate != processor['aggregate']:
            raise ValueError('Ordinary native aggregate differs')
        proc = observed['processors'][name]
        for static in proc['static']:
            case = args.telemetry / (name + '-' + static['id'])
            audio = read_float32_stereo(case / 'output.wav', 48000)
            baseline = read_float32_stereo(args.ordinary / static['ordinary_case'] / 'output.wav', 48000)
            manifest = read(case / 'manifest.json')
            config = read(case / 'config.json')
            if (manifest['plugin_sha256'] != expected[name]['binary_sha256']
                    or not np.array_equal(audio, baseline) or not static['sample_bytes_equal']):
                raise ValueError('Instrumented native audio is not exactly ordinary audio')
            row = next(r for r in rows if r['id'] == static['ordinary_case'])
            if (telemetry.observation_checks(manifest['telemetry093'], len(audio), config['controls'], 48000)
                    != static['observational_checks']
                    or telemetry.energy_report(audio, row['f0'] * 2 ** (row['pitch'] / 12)) != static['energy']):
                raise ValueError('Independent static telemetry/energy differs')
        for diagnostic in proc['diagnostics']:
            if not diagnostic.get('new_capture'):
                continue
            declared = diagnostics[diagnostic['id']]
            case = args.telemetry / (name + '-' + diagnostic['id'])
            audio = read_float32_stereo(case / 'output.wav', declared['rate'])
            if not np.array_equal(read_float32_stereo(case / 'input.wav', declared['rate']), declared['source']):
                raise ValueError('Named diagnostic input differs from declared fixture')
            manifest = read(case / 'manifest.json')
            if (manifest['plugin_sha256'] != expected[name]['binary_sha256']
                    or manifest['telemetry093'] != diagnostic['telemetry']
                    or telemetry.diagnostic_audio(audio, declared) != diagnostic['audio']):
                raise ValueError('Independent diagnostic numeric observations differ')
        if telemetry.comparisons(args.telemetry, expected[name], proc) != proc['comparisons']:
            raise ValueError('Independent reset/block/history comparisons differ')
        relevant = [r for r in rows if r['f0'] != 500]
        failures = [{'id': r['id'], 'f0': r['f0'], 'pitch': r['pitch'], 'formant': r['formant'],
                     'selected_f0_error_cents': r['measurements']['selected_f0_error_cents'],
                     'pitch_pass': r['measurements']['selected_f0_pitch_gate'],
                     'envelope': r['measurements']['envelope'],
                     'envelope_pass': r['measurements']['envelope_shift_gate']}
                    for r in rows if not r['measurements']['selected_f0_pitch_gate']
                    or r['f0'] != 500 and not r['measurements']['envelope_shift_gate']]
        results[name] = {'ordinary_rows': len(rows),
            'selected_pitch_rows_pass': sum(r['measurements']['selected_f0_pitch_gate'] for r in rows),
            'envelope_rows_tested': len(relevant),
            'envelope_rows_pass': sum(r['measurements']['envelope_shift_gate'] for r in relevant),
            'rows_with_multiple_yin_minima': sum(len(r['measurements']['yin']['candidates']) > 1 for r in rows),
            'aggregate': aggregate, 'failed_or_ambiguous_static_rows': failures,
            'observational_static_rows_byte_equal': len(proc['static']),
            'observational_static_exact_checks_pass': sum(r['observational_checks']['exact_observational_checks_pass'] for r in proc['static']),
            'new_named_diagnostics': sum(bool(r.get('new_capture')) for r in proc['diagnostics']),
            'static_observational_failures': [{'id': r['id'], 'checks': r['observational_checks']}
                for r in proc['static'] if not r['observational_checks']['exact_observational_checks_pass']
                or r['observational_checks']['voiced_static_contribution_gate'] is False],
            'comparisons': proc['comparisons'],
            'diagnostic_observations': [{'id': r['id'], 'audio': r['audio']} for r in proc['diagnostics'] if r.get('new_capture')],
            'all_requested_native_properties_pass': False}
    for record in records:
        checked_file(record)
    if inventories != {'ordinary': bundle_hashes(args.ordinary), 'telemetry': bundle_hashes(args.telemetry)}:
        raise ValueError('Retained native files changed during audit')
    full = {'completed': True, 'rerenders': 0, 'host_loads': 0, 'ordinary': ordinary,
            'observed': observed, 'results': results, 'inventories': inventories}
    write_json(args.local_complete, full)
    public = {'completed': True, 'rerenders': 0, 'host_loads': 0,
              'complete_local_native_audit_file_sha256': sha256(args.local_complete),
              'ordinary_report_file_sha256': sha256(args.ordinary / 'report.json'),
              'telemetry_report_file_sha256': sha256(args.telemetry / 'report.json'),
              'retained_native_files_rehashed_before_after': True,
              'ordinary_measurements_and_telemetry_observations_recomputed_exactly': True,
              'results': results, 'all_requested_functional_properties_pass': False,
              'scope': 'Selected-estimate numeric passes, strict failures and confidence/alternative-minimum gaps stay separate; no fresh fidelity, listening, release or hardware claim.'}
    write_json(args.public_report, public)
    print({'completed': True, 'local_complete': str(args.local_complete),
           'local_sha256': sha256(args.local_complete), 'rerenders': 0, 'host_loads': 0})


if __name__ == '__main__':
    main()
