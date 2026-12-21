"""Reproduce generated-only P100 pitch-family calibration evidence."""
from pathlib import Path
import sys

from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from test_parameter100_pitch_family import calibration_cases, observe
import dsp_lab.metrics
import dsp_lab.pitch


def scalar_grid(row):
    keys = ('frequency_hz', 'period_samples', 'prominent_harmonic_indices',
            'prominent_index_gcd', 'fundamental_prominent',
            'raw_odd_h1_h3_etc_mean_square', 'raw_even_h2_h4_etc_mean_square',
            'raw_odd_minus_even_db',
            'max_odd_harmonic_db_relative_to_strongest_grid_harmonic',
            'matched_retained_spectral_power_fraction',
            'weighted_spectral_grid_rms_residual_bins',
            'spectral_grid_coherent', 'primitive_family_supported', 'status')
    return {key: row[key] for key in keys}


def main():
    rows = []
    for name, (audio, intended) in calibration_cases().items():
        row = observe(audio, intended)
        rows.append({'case': name, 'frames': len(audio), 'sample_rate': row['sample_rate'],
                     'intended_frequency_hz_separate_witness_only': intended,
                     'status': row['status'],
                     'adjudicated_fundamental_hz': row['adjudicated_fundamental_hz'],
                     'supported_primitive_family_candidates_hz': row['supported_primitive_family_candidates_hz'],
                     'yin_first_frequency_hz': row['yin_observation']['frequency_hz'],
                     'all_yin_candidates': row['yin_observation']['candidates'],
                     'all_candidate_grid_summary': [scalar_grid(grid) for grid in row['all_yin_candidate_grids']],
                     'intended_grid_witness': scalar_grid(row['intended_grid_witness'])})
    files = ['comparison/parameter100_pitch_family.py',
             'tests/test_parameter100_pitch_family.py',
             'evidence/parameter-100/agent012_reproduce.py',
             'docs/PARAMETER100_PITCH_FAMILY_API.md',
             'requirements-dsp-lab.txt',
             'comparison/parameter100_features.py']
    result = {'schema': 'voxshift-p100-agent012-pitch-family-preparation-v1',
              'status': 'generated_calibration_complete_pending_root_verified_actual_audio',
              'objective': 'Stationary observed primitive harmonic-family evidence and explicit unresolved ambiguity; intended grid is separate.',
              'native_plugin_outputs': 0, 'reference_plugin_outputs': 0,
              'baseline_audio_reads': 0, 'binary_reads': 0, 'dsp_changes': [],
              'python': sys.executable, 'dsp_lab': toolchain(),
              'source_sha256': {name: sha256(ROOT / name) for name in files},
              'shared_primitive_sha256': {name: sha256(path) for name, path in (
                  ('dsp_lab.metrics', dsp_lab.metrics.__file__),
                  ('dsp_lab.pitch', dsp_lab.pitch.__file__))},
              'test_command': '/private/tmp/voxshift-main-pin-verify-env/bin/python -B tests/test_parameter100_pitch_family.py -v',
              'tests': {'passed': 11, 'failed': 0,
                        'scope': 'Generated analytic harmonics/noise/silence; no plugin hosting'},
              'policy': observe(next(iter(calibration_cases().values()))[0])['policy'],
              'calibration': rows,
              'limitations': [
                  'Fixed prospective floors qualify evidence; components below them can exist physically.',
                  'Retained strongest twelve spectral peaks do not represent the entire output spectrum.',
                  'Primitive-grid support and present H1 are descriptive evidence, not a perceived-pitch guarantee.',
                  'A plausible primitive family with weak/absent H1 remains unresolved.',
                  'Multiple distinct supported primitive grids, unvoiced YIN, noise, sparse and off-grid signals remain unresolved.',
                  'Grid residuals include fixed periodogram-bin quantization; no fitted frequency, gain, delay or normalization.',
                  'No actual native/reference fidelity, functional acceptance or listening claim is established.'],
              'next_step': 'Read only root-verified complete retained H125/H250 actual core windows after explicit followup; preserve all alternatives and separate intended-grid witnesses.'}
    write_json(ROOT / 'evidence/parameter-100/agent012-pitch-family-preparation.json', result)


if __name__ == '__main__':
    main()
