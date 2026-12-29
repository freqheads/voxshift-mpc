"""Fixed VoxShift reference76 supports composed from existing DSP Lab metrics.

The cohort, regions, windows and interpretation are VoxShift policy. All RMS,
waveform and spectral measurement mechanisms remain in DSP Lab. Natural voice
does not supply pitch truth, and these observations are not a pulse detector.
"""
import numpy as np

from dsp_lab.metrics import band_energy_db, rms
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.waveform import compare, stats

RATE = 44100
POLICY = {
    'sample_rate': RATE,
    'rms_window_frames': [441, 2205],
    'regions': ['complete', 'body', 'tail'],
    'windows_restart_at_body_tail_boundary': True,
    'final_partial_windows': 'retained with exact frame bounds',
    'normalization_floor_fs': 1.e-8,
    'level_floor_fs': 1.e-8,
    'endpoint_frames': 2205,
    'tail_censored_peak_threshold_fs': 1.e-6,
    'band_edges_hz': [0., 70., 110., 300., 1000., 3000., 10000., 15000., RATE / 2],
    'band_nperseg': 4096,
    'band_noverlap': 2048,
    'band_power_floor': 1.e-20,
    'band_boundary_policy': 'DSP Lab band_energy_db / SciPy stft defaults, including zero boundary extension',
    'band_nyquist_policy': 'half-open bands omit the exact Nyquist bin',
    'fitting': 'none; no gain, polarity, correlation or delay search',
    'acceptance': 'observations only; no sonic-equivalence or pulse-free threshold',
}


def supports(frames, body_frames):
    """Return this cohort's declared complete/body/tail and envelope supports."""
    if not (isinstance(frames, int) and isinstance(body_frames, int)
            and 0 < body_frames < frames):
        raise ValueError('A nonempty body and tail are required')
    result = [('complete', 0, frames), ('body', 0, body_frames),
              ('tail', body_frames, frames)]
    for window in POLICY['rms_window_frames']:
        for region, first, stop in (('body', 0, body_frames), ('tail', body_frames, frames)):
            for start in range(first, stop, window):
                result.append((f'{region}_{window}frames', start, min(start + window, stop)))
    return result


def endpoint(audio):
    """Describe this finite export's last 50 ms; do not infer a complete tail."""
    values = np.asarray(audio, dtype=np.float64)
    count = min(len(values), POLICY['endpoint_frames'])
    last = values[-count:]
    peak = np.max(np.abs(last), axis=0)
    return {
        'start_frame': len(values) - count, 'stop_frame': len(values),
        'peak_fs_per_channel': peak.tolist(),
        'rms_fs_per_channel': [rms(last[:, c], dtype=np.float64) for c in range(2)],
        'threshold_fs': POLICY['tail_censored_peak_threshold_fs'],
        'possibly_censored_per_channel': (peak >= POLICY['tail_censored_peak_threshold_fs']).tolist(),
        'meaning': 'Finite-window endpoint activity, not a measured decay time',
    }


def band_summary(audio):
    """Aggregate the shared, fixed STFT band trajectory without level fitting."""
    trajectory = band_energy_db(np.asarray(audio, dtype=np.float64), RATE,
        POLICY['band_edges_hz'], nperseg=POLICY['band_nperseg'],
        noverlap=POLICY['band_noverlap'], power_floor=POLICY['band_power_floor'])
    return {
        'shape_bands_channels_time': list(trajectory.shape),
        'mean_db': np.mean(trajectory, axis=2).tolist(),
        'p05_db': np.percentile(trajectory, 5, axis=2).tolist(),
        'p50_db': np.percentile(trajectory, 50, axis=2).tolist(),
        'p95_db': np.percentile(trajectory, 95, axis=2).tolist(),
        'interpretation': 'Time-distribution summaries; changing formants or drive can legitimately redistribute energy',
    }


def paired_view(reference, candidate, body_frames):
    """Compose shared metrics on already-declared, equal-size stereo supports."""
    reference = np.asarray(reference, dtype=np.float64)
    candidate = np.asarray(candidate, dtype=np.float64)
    if reference.shape != candidate.shape or reference.ndim != 2 or reference.shape[1] != 2:
        raise ValueError('Equal stereo arrays are required')
    declared = supports(len(reference), body_frames)
    windows = windowed_residual_metrics(reference, candidate,
        supports=[(start, stop) for _, start, stop in declared],
        normalization_floor=POLICY['normalization_floor_fs'],
        level_floor=POLICY['level_floor_fs'])
    for (label, _, _), row in zip(declared, windows['supports']):
        row['region'] = label
    return {
        'shared_waveform_compare': compare(reference, candidate, RATE, offset=0),
        'shared_windowed_metrics': windows,
        'reference_bands': band_summary(reference), 'candidate_bands': band_summary(candidate),
        'reference_endpoint': endpoint(reference), 'candidate_endpoint': endpoint(candidate),
        'limitations': [
            'Sample residuals and correlation are phase-sensitive, not perceptual-equivalence scores',
            '10ms RMS is shorter than a low vocal cycle; even 50ms RMS retains finite-window phase dependence',
            'Natural vocal articulation, formant redistribution, drive and mixed dry/wet paths can change level legitimately',
            'No natural-recording F0 ground truth or automatic chop/dropout classification is available',
        ],
    }


def compare_capture_pair(reference, candidate, body_frames, reference_delay, candidate_delay):
    """Retain raw chronology and a separately declared reported-origin view.

    Delays are nonnegative integer host metadata, not estimates fitted to sound.
    The second view removes each reported prefix and retains their common
    source-origin interval. Its shorter tail is explicit; no audio is modified.
    """
    if any(type(d) is not int or d < 0 for d in (reference_delay, candidate_delay)):
        raise ValueError('Nonnegative integer reported delays required')
    result = {'raw_offset0': paired_view(reference, candidate, body_frames)}
    length = len(reference) - max(reference_delay, candidate_delay)
    if length <= body_frames:
        raise ValueError('Reported-origin view leaves no tail after the complete body')
    result['reported_latency_origin'] = {
        'reference_prefix_frames': reference_delay, 'candidate_prefix_frames': candidate_delay,
        'frames': length, 'body_frames': body_frames, 'tail_frames': length - body_frames,
        'fitted': False,
        'limitation': 'Reported delay may differ from residual delay in returned audio; this view is diagnostic',
        'measurements': paired_view(reference[reference_delay:reference_delay + length],
            candidate[candidate_delay:candidate_delay + length], body_frames),
    }
    return result
