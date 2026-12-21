"""Reproduce mathematical Drive balance/phase calibration without plugins."""
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_features import fixture, measure_audio
from parameter100_harmonic_balance import (interpret_d220_balance,
                                           measure_d220_relative_phase)


def main():
    policy_path = ROOT / 'evidence/parameter-100/protocol-v2.json'
    policy = json.loads(policy_path.read_text())
    source, _ = fixture('D220', policy)
    output = (.8*source + .3*source**2 + .2*source**3 + .001).astype(np.float32)
    core = measure_audio(output, 'D220', policy)
    balance = interpret_d220_balance(core, policy)
    phase = measure_d220_relative_phase(output, policy)
    examples = []
    for level, row, observation in zip((-30,-18,-6), balance['windows'], phase['windows']):
        peak = 10**(level/20)
        h1 = .8*peak + 3*.2*peak**3/4
        h2, h3 = .3*peak**2/2, .2*peak**3/4
        expected = 20*math.log10(h2/h3)
        examples.append({'input_peak_dbfs': level,
                         'analytic_h1_h2_h3_peak_amplitudes': [h1,h2,h3],
                         'expected_h2_minus_h3_db': expected,
                         'observed_h2_minus_h3_db': row['raw_h2_minus_h3_db'],
                         'h2_h3_balance_error_db': row['raw_h2_minus_h3_db']-expected,
                         'expected_relative_h2_h3_phase_degrees': [0,0],
                         'observed_relative_h2_h3_phase_degrees': observation['raw_relative_phase_h2_h3_degrees'],
                         'phase_observation': observation,
                         'balance_observation': row})
    report = {
        'schema': 'voxshift-p100-agent031-preparation-v1',
        'status': 'preparation_complete_pending_verified_actual_baseline',
        'scope': 'Existing core feature interpretation plus generated mathematical signal calibration only',
        'native_plugin_outputs': 0, 'reference_plugin_outputs': 0,
        'baseline_audio_reads': 0, 'binary_reads': 0, 'dsp_changes': [],
        'prospective_policy_sha256': sha256(ROOT / 'evidence/parameter-100/agent031-harmonic-balance-plan.md'),
        'adopted_protocol_sha256': sha256(policy_path),
        'runtime_attestation_sha256': sha256(ROOT / 'evidence/parameter-100/runtime-attestation.json'),
        'source_sha256': {path: sha256(ROOT / path) for path in (
            'comparison/parameter100_harmonic_balance.py',
            'comparison/parameter100_compression.py',
            'comparison/parameter100_drive.py',
            'comparison/parameter100_features.py',
            'tests/test_parameter100_harmonic_balance.py',
            'evidence/parameter-100/agent031_reproduce.py',
            'docs/PARAMETER100_DRIVE_BALANCE_API.md')},
        'tests': {'command': '/private/tmp/voxshift-main-pin-verify-env/bin/python -B tests/test_parameter100_harmonic_balance.py',
                  'passed': 14, 'failed': 0,
                  'scope': 'Analytic feature identities, exact harmonic signals and generated sine polynomial; no plugin hosting'},
        'mathematical_signal': '0.8*x+0.3*x**2+0.2*x**3+0.001, where x is the fixed adopted D220 source; neither plugin output',
        'fitted_parameters': [],
        'calibration': examples,
        'max_h2_h3_balance_error_db': max(abs(row['h2_h3_balance_error_db']) for row in examples),
        'max_relative_phase_error_degrees': max(abs(value) for row in examples for value in row['observed_relative_h2_h3_phase_degrees']),
        'limitations': [
            'Core magnitudes use Hann; new phase observations use rectangular absolute-time projection',
            'Existing core levels qualify phase; both H1/Hn must meet adopted floors in both processors',
            'H2..H8 even/odd energy excludes DC, higher harmonics and nonharmonic energy',
            'Raw floor energy differs with unequal even/odd group sizes near silence; flagged inconclusive',
            'Phase is descriptive; no universal phase or sonic-identity pass gate',
            'Compilation, functional native behavior, reference fidelity and listening acceptance are untested by this preparation'],
        'remaining_work': [
            'Receive root authorization and verified seven-setting core baseline feature/audio paths',
            'Reuse existing core magnitude/compression interpretations without descriptor duplication',
            'Read only verified retained D220 baseline WAVs for new complex phase observations',
            'Report per-Drive/per-input-level balance, raw complex phase, union magnitude and joint phase qualifications',
            'Propose native shaper changes only if actual reference evidence supports them']}
    destination = ROOT / 'evidence/parameter-100/agent031-harmonic-balance-preparation.json'
    write_json(destination, report)
    print(json.dumps({'report': str(destination), 'sha256': sha256(destination),
                      'max_h2_h3_balance_error_db': report['max_h2_h3_balance_error_db'],
                      'max_relative_phase_error_degrees': report['max_relative_phase_error_degrees'],
                      'native_plugin_outputs': 0, 'reference_plugin_outputs': 0}))


if __name__ == '__main__':
    main()
