#!/usr/bin/env python3
"""Compare matching 16-bit PCM WAV exports. NumPy required.
Usage: python3 compare_reference.py original.wav voxshift.wav --output report.json
These measurements guide tuning; they do not prove perceptual equivalence.
"""
import argparse
import json
from pathlib import Path
import wave
import numpy as np

def read(path):
    with wave.open(str(path), 'rb') as w:
        if w.getsampwidth() != 2:
            raise ValueError('Export WAV files as signed 16-bit PCM, without dither.')
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float)/32768
    if not x.size:
        raise ValueError('Empty WAV')
    return sr, x

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('reference', type=Path)
ap.add_argument('candidate', type=Path)
ap.add_argument('--output', type=Path, required=True)
ap.add_argument('--max-lag-ms', type=float, default=150)
args = ap.parse_args()
sr, reference = read(args.reference)
candidate_sr, candidate = read(args.candidate)
if candidate_sr != sr or reference.shape[1] != candidate.shape[1]:
    raise ValueError('Sample rates and channel counts must match; this tool does not resample.')
n = min(len(reference), len(candidate), 5*sr)
if n < 2048:
    raise ValueError('At least 2048 samples are required.')
a = reference[:n].mean(axis=1)
b = candidate[:n].mean(axis=1)
if np.max(np.abs(a)) < 1e-6 or np.max(np.abs(b)) < 1e-6:
    raise ValueError('Cannot align silent or cancelling stereo signals; export mono vocals.')
size = 1 << (2*n-1).bit_length()
corr = np.fft.irfft(np.fft.rfft(b, size)*np.conj(np.fft.rfft(a, size)), size)
limit = min(int(sr*args.max_lag_ms/1000), n-2048)
lags = np.arange(-limit, limit+1)
lag = int(lags[np.argmax(np.abs(corr[lags % size]))])
# Positive lag means the candidate arrives later.
ref_start, cand_start = max(0, -lag), max(0, lag)
length = min(len(reference)-ref_start, len(candidate)-cand_start)
a = reference[ref_start:ref_start+length]
b = candidate[cand_start:cand_start+length]
gain = float(np.sum(a*b)/max(np.sum(b*b), 1e-20))
rms = lambda x: float(np.sqrt(np.mean(x*x)))
db = lambda x: float(20*np.log10(max(float(x), 1e-12)))
errors = []
for start in range(0, length-2048+1, 1024):
    x = a[start:start+2048,0]*np.hanning(2048)
    y = b[start:start+2048,0]*np.hanning(2048)*gain
    if rms(x) < 1e-4:
        continue
    sx, sy = np.abs(np.fft.rfft(x)), np.abs(np.fft.rfft(y))
    mask = sx > max(np.max(sx)*.01, 1e-5)
    errors.extend((20*np.log10(np.maximum(sy[mask],1e-8)/sx[mask])).tolist())
report = {
    'reference': args.reference.name, 'candidate': args.candidate.name,
    'sample_rate': sr, 'candidate_delay_samples': lag,
    'alignment_at_search_boundary': abs(lag) == limit,
    'reference_rms_dbfs': db(rms(a)), 'candidate_rms_dbfs': db(rms(b)),
    'candidate_peak_dbfs': db(np.max(np.abs(b))),
    'candidate_gain_fit': gain,
    'aligned_gain_fitted_residual_db_relative_to_reference': db(rms(a-gain*b)/max(rms(a),1e-12)),
    'mean_absolute_log_spectral_difference_db': float(np.mean(np.abs(errors))) if errors else None,
    'caveat': 'Phase differences, periodic alignment ambiguity and input content affect these metrics. Listen to matching vocal exports; no sound-equivalence threshold is asserted.'
}
args.output.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
