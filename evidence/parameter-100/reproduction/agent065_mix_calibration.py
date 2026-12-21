"""Reproduce agent065's public analytic-only Mix calibration report."""
from pathlib import Path
import sys

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_mix import measure_endpoint_mix, mix_hypotheses


def main():
    time = np.arange(48000, dtype=np.float64) / 48000
    dry = np.column_stack((.2 * np.cos(2 * np.pi * 125 * time),
                           .07 * np.sin(2 * np.pi * 250 * time))).astype(np.float32)
    wet = np.column_stack((.11 * np.sin(2 * np.pi * 187 * time),
                           .16 * np.cos(2 * np.pi * 375 * time))).astype(np.float32)
    rows = []
    for percent in (0, 10, 25, 50, 75, 90, 100):
        for model, expected in mix_hypotheses(percent).items():
            mixed = (dry * expected['dry'] + wet * expected['wet']).astype(np.float32)
            measured = measure_endpoint_mix(dry, mixed, wet, percent, (12000, 36000))
            fit = measured['endpoint_identification']
            rows.append({'mix_percent': percent, 'generated_law': model,
                         'dry_error': fit['dry_coefficient'] - expected['dry'],
                         'wet_error': fit['wet_coefficient'] - expected['wet'],
                         'basis_rank': fit['endpoint_basis_rank'],
                         'basis_condition': fit['endpoint_basis_condition'],
                         'correct_hypothesis_rms_linear': measured['hypotheses'][model]['global_residual']['rms_linear']})
    paths = ['comparison/parameter100_mix.py', 'comparison/parameter100_features.py',
             'tests/test_parameter100_mix.py', 'docs/PARAMETER100_MIX_API.md',
             'plugins/VoxShift/src/VoiceEngine.h', 'plugins/VoxShift/src/VoxShift.cpp',
             'comparison/run.py', 'evidence/parameter-100/protocol-v2.json']
    report = {
        'schema': 'voxshift-p100-agent065-mix-preparation-v1',
        'status': 'preparation_and_analytic_calibration_only',
        'toolchain': toolchain(),
        'files': [{'path': path, 'sha256': sha256(ROOT / path)} for path in paths],
        'calibration': {'kind': 'analytic_signals_not_native_or_reference_output',
                        'rows': rows, 'cases': len(rows),
                        'max_absolute_coefficient_error': max(abs(row[key]) for row in rows for key in ('dry_error', 'wet_error')),
                        'max_correct_hypothesis_rms_linear': max(row['correct_hypothesis_rms_linear'] for row in rows)},
        'tests': {'count': 10, 'passed': 10, 'log': 'evidence/parameter-100/agent065-tests.log',
                  'note': 'Initial additive-DC assertion ignored finite-window endpoint means; corrected to test preserved DC relative to those means. No measurement equations changed.'},
        'source_audit': {
            'mix_mapping': 'Physical0..100percent multiplied by0.01',
            'settled_law': 'effect=(dry+(wet-dry)*Mix)*OutputGain; out=effect+(dry-effect)*Bypass',
            'smoothing': '10ms one-pole; explicit initial state primes smoothed controls',
            'reference_mapping': 'Mix physical percent forwarded unchanged to normal host mix control',
            'neutral_dry_path': 'Source ring delayN; actual native/reference impulse evidence remains outstanding',
        },
        'prospective_analysis': {
            'mix_percent': [0, 10, 25, 50, 75, 90, 100],
            'synthetic_profiles': ['H125', 'H250'],
            'synthetic_source_time_frames': [36000, 96000],
            'natural_profiles': ['D001', 'D002', 'D003', 'D004'],
            'natural_mix_percent': [0, 50, 100],
            'natural_source_time_frames': [12000, 108000],
            'context': 'Pitch+7,Formant0,Linkoff,Transpose,Drive0,Output0,Bypassoff',
            'timing': 'Each processor neutral measured delay once for all own endpoint/mixture arrays',
            'retention': 'No capture or duplicate audio; consume root-verified retained baseline arrays through DSP Lab reader only after approval',
            'policy': 'Rank-deficient basis inconclusive; condition retained; no new confidence/fidelity pass threshold or endpoint-specific alignment',
        },
        'plugin_loads': 0, 'native_renders': 0, 'reference_renders': 0,
        'target_audio_reads': 0, 'production_dsp_changes': False,
        'conclusion': 'No Mix DSP change justified before actual baseline. Preserve current law pending matched endpoint/timing evidence.',
    }
    out = ROOT / 'evidence/parameter-100/agent065-mix-preparation.json'
    write_json(out, report)
    print({'report': str(out.relative_to(ROOT)), 'sha256': sha256(out),
           'coefficient_error': report['calibration']['max_absolute_coefficient_error']})


if __name__ == '__main__':
    main()
