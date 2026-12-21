"""Publish a compact whitelist from agent034's unchanged detailed descriptors."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100 as core

SUMMARY = Path('/private/tmp/voxshift-p100-agent034-transient-summary.json')
SUMMARY_SHA = 'a573b142543533e925755074bd2115512fdf34fab1fdc8632fe57c2e9765311a'
FULL = Path('/private/tmp/voxshift-p100-agent034-full-transients.json')
RUN = Path('/private/tmp/voxshift-p100-runs/agent034-drive-transients-001')
DEST = ROOT / 'evidence/parameter-100/agent034-report.json'


def publish():
    if DEST.exists():
        raise FileExistsError(DEST)
    summary = core.read(core.checked_file({'path': str(SUMMARY), 'sha256': SUMMARY_SHA}))
    full = core.read(core.checked_file(summary['full_local_report']))
    baseline = core.read(core.checked_file(full['baseline_report']))
    if baseline['successful_retries'] != 0 or baseline['unavailable_states'] != 0:
        raise ValueError('Expected zero retries/unavailable states')
    if any(any(value for value in row['clipping_counts']) for row in summary['rows']):
        raise ValueError('Nonzero sonic clipping count')
    archive = core.read(RUN / 'artifacts.json')
    actual = core.bundle_hashes(RUN)
    actual.pop('artifacts.json')
    if actual != archive['files']:
        raise ValueError('Complete archive inventory differs')
    fields = ('processor', 'drive_percent', 'amplitude', 'polarity', 'whole_peak_ch0',
              'peak_time_ms_ch0', 'whole_energy_ch0', 'energy_centroid_ms_ch0',
              'energy_quantile_ms_ch0', 'remaining_energy_fraction_ch0',
              'pre_zero_rms_ch0', 'clipping_counts', 'stereo_max_absolute_difference')
    def row(values):
        return {key: values[key] for key in fields if key in values} | {
            'selected_window_rms_ch0': [values['window_rms_ch0'][index] for index in (1, 4, 6, 8)],
            'final500ms_dc_ch0': values['window_dc_ch0'][-1]}
    result = {key: summary[key] for key in ('schema', 'status', 'baseline_report_sha256',
               'plan_sha256', 'protocol_sha256', 'analysis_source_sha256', 'full_local_report',
               'retained_outputs', 'auxiliary_outputs', 'calibrations',
               'remaining_energy_landmarks_ms', 'energy_quantile_fractions', 'window_ms',
               'scalar_channel_policy', 'no_recovery_acceptance_threshold', 'sonic_identity_verdict', 'scope')}
    result.update(schema='voxshift-p100-agent034-report-v1',
                  compact_source_sha256=SUMMARY_SHA,
                  archive_inventory_sha256=core.sha256(RUN / 'artifacts.json'),
                  archive_files_verified=len(actual),
                  selected_window_rms_source_ms=[[10, 25], [100, 250], [500, 1000], 'final500ms'],
                  rows=[row(value) for value in summary['rows']],
                  polarity_components=[row(value) for value in summary['polarity_components']],
                  neutral_silence={processor: {
                      'whole_record': value['whole_record'],
                      'pre_zero': value['pre_zero'],
                      'final500ms': value['fixed_windows'][-1]}
                      for processor, value in full['neutral_silence'].items()},
                  publishing_source=core.record(__file__),
                  conclusions=[
                      'The complete34output archive uses normal licensed interfaces, retains both polarities and all startup/tails, and has zero unavailable states, retries and at/above-unit-full-scale samples in all24 sonic outputs.',
                      'At0.001 amplitude, LAB whole-transient raw centroids are59.66..79.68ms. Its raw even components carry startup/DC; polarity-odd centroids are0.0201..0.0220ms. Raw low-amplitude recovery is therefore confounded by startup and DC.',
                      'At0.25 amplitude and Drive100, LAB polarity-odd centroid is0.433583ms versus C0110.005212ms. Both raw LAB polarities retain more post100ms relative energy than C011. Input-driven and polarity-dependent differences remain after the declared algebraic decomposition; this is not a fitted physical decay model.',
                      'All C011 peak times and all LAB0.25 peak times coincide with their processor fixed neutral-time zero. Low-amplitude LAB Drive0 positive peak occurs0.041667ms later; no per-case correction is applied.',
                      'C035-r2 has not been captured in this cohort. The archive supports subsequent separately authorized candidate measurement; it neither identifies a reference mechanism nor resolves the earlier C035-r2 sinusoidal offset-recovery discrepancy by itself.'
                  ])
    core.write_json(DEST, result)
    print(json.dumps({'report_sha256': core.sha256(DEST), 'report_bytes': DEST.stat().st_size,
                      'archive_files_verified': len(actual)}))


if __name__ == '__main__':
    publish()
