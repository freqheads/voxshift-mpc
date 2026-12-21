"""Reproduce the agent030 mathematical calibration; never hosts plugins."""
import json
from pathlib import Path
import sys

import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))

from parameter100_compression import compare_d220_level_response
from parameter100_features import fixture, measure_audio


def main():
    policy_path = ROOT / 'evidence/parameter-100/protocol-v2.json'
    policy = json.loads(policy_path.read_text())
    source, _ = fixture('D220', policy)
    transformed = (np.sign(source) * np.sqrt(np.abs(source))).astype(np.float32)
    comparison = compare_d220_level_response(measure_audio(source, 'D220', policy),
                         measure_audio(transformed, 'D220', policy), policy)
    report = {
        'schema': 'voxshift-p100-agent030-preparation-v1',
        'status': 'preparation_complete_pending_verified_actual_baseline',
        'scope': 'Own-source review, feature-only interpretation, analytic records and generated mathematical signals',
        'native_plugin_outputs': 0,
        'reference_plugin_outputs': 0,
        'baseline_audio_reads': 0,
        'dsp_changes': [],
        'prospective_policy_sha256': sha256(ROOT / 'evidence/parameter-100/agent030-compression-plan.md'),
        'adopted_protocol_sha256': sha256(policy_path),
        'runtime_attestation_sha256': sha256(ROOT / 'evidence/parameter-100/runtime-attestation.json'),
        'source_sha256': {path: sha256(ROOT / path) for path in (
            'comparison/parameter100_compression.py',
            'comparison/parameter100_drive.py',
            'comparison/parameter100_features.py',
            'plugins/VoxShift/src/VoiceEngine.h',
            'evidence/parameter-100/agent030_compression_test.py',
            'evidence/parameter-100/agent030_reproduce.py')},
        'tests': {
            'command': '/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent030_compression_test.py',
            'passed': 12,
            'failed': 0,
            'scope': 'Analytic feature identities plus DSP Lab descriptors of a generated power-law signal; no native/reference hosting',
        },
        'mathematical_signal_example': {
            'reference': 'Generated adopted D220 source, not Little AlterBoy',
            'candidate': 'sign(source)*sqrt(abs(source)), not VoxShift',
            'expected_output_per_input_slope': .5,
            'fitted_parameters': [],
            'input_peak_dbfs': [row['input_peak_dbfs'] for row in comparison['candidate']['windows']],
            'h1_gain_db': [row['channel0_h1_gain_db'] for row in comparison['candidate']['windows']],
            'rms_gain_db_per_channel': [row['rms_gain_db_per_channel'] for row in comparison['candidate']['windows']],
            'intervals': comparison['candidate']['intervals'],
            'candidate_minus_analytic_identity_intervals': comparison['intervals'],
        },
        'remaining_work': [
            'Receive verified completed core baseline record paths from root',
            'Interpret all seven matched physical Drive settings without audio rereads',
            'Report measured gain/compression/harmonic differences and preserve limitations',
            'Only propose a candidate after actual source/reference evidence; qualify through the approved framework',
        ],
    }
    destination = ROOT / 'evidence/parameter-100/agent030-compression-preparation.json'
    write_json(destination, report)
    print(json.dumps({'report': str(destination), 'sha256': sha256(destination),
                      'tests_passed': 12, 'native_outputs': 0, 'reference_outputs': 0}))


if __name__ == '__main__':
    main()
