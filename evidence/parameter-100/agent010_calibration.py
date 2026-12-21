#!/usr/bin/env python3
"""C010 mathematical known-period calibration, never a plugin/audio render."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json


def window_transform(v):
    """Integral of Hann(z) exp(i*2*pi*v*z) on z in [-1,1]."""
    return np.sinc(2*v) + .5*(np.sinc(2*v+1)+np.sinc(2*v-1))


def coefficients(P, F, source, count=65):
    # For source x(T*z)=sum c_k exp(i*2*pi*k*z), fixed F/P cancels
    # the width/density factors. Output c_m=sum c_k H(k-m*P/F).
    m = np.arange(count, dtype=float)
    return sum(value*window_transform(k-m*P/F) for k, value in source.items())


def calibration():
    rows = []
    ratios = [.5, 2**(-.5), 1., 2**.5, 2.]
    phase = np.arange(32768, dtype=float)/32768
    dc_mean_error = 0.
    for P in ratios:
        for F in ratios:
            r = P/F
            W = np.zeros_like(phase)
            for center in range(-5, 7):
                z = (phase-center)/r
                valid = np.abs(z) < 1
                W[valid] += .5*(1+np.cos(np.pi*z[valid]))
            pulse_envelope = (F/P)*W
            dc_error = abs(float(np.mean(pulse_envelope))-1)
            dc_mean_error = max(dc_mean_error, dc_error)
            assert dc_error < 1.e-10
            tone = coefficients(P, F, {-1: .5, 1: .5})
            fundamental = 2*abs(float(tone[1]))
            rows.append({
                'P': P, 'F': F, 'support_over_T': 1/F,
                'spacing_over_T': 1/P, 'fixed_pulse_gain': F/P,
                'dc_pulse_mean': float(np.mean(pulse_envelope)),
                'dc_pulse_rms': float(np.sqrt(np.mean(pulse_envelope**2))),
                'dc_pulse_peak': float(np.max(pulse_envelope)),
                'continuous_zero_support_fraction': max(0., 1-2*r),
                'tone_output_grid_over_input_f0': P,
                'tone_expected_grid_first_partial_amplitude': fundamental,
                'tone_first_eight_partial_amplitudes': (2*np.abs(tone[1:9])).tolist(),
                'tone_raw_rms_first64partials': float(np.sqrt(tone[0]**2+2*np.sum(tone[1:]**2))),
            })

    # The previously missing pitch-half odd grid now has finite predicted
    # amplitudes. Formant-up keeps the input grid while reshaping partials.
    down = coefficients(.5, 1., {-1: .5, 1: .5})
    upformant = coefficients(1., 2., {-1: .5, 1: .5})
    assert np.max(np.abs(down[:5]-np.array([0., .25, .5, .25, 0.]))) < 1.e-14
    assert np.max(np.abs(upformant[:5]-down[:5])) < 1.e-14
    source = {0: .1, **{k: .5/k for k in range(1, 13)},
              **{-k: .5/k for k in range(1, 13)}}
    unity = coefficients(1., 1., source)
    unity_error = max(abs(unity[k]-source.get(k, 0)) for k in range(len(unity)))
    assert unity_error < 1.e-14

    # Independently integrate the known-period grain transform. This computes
    # dimensionless mathematical quadrature only: no samples enter a plugin,
    # no WAV is read/written and no tracker/host result is implied.
    z = -1 + (np.arange(65536, dtype=float)+.5)*2/65536
    base = .5*(1+np.cos(np.pi*z))*np.cos(2*np.pi*z)
    integral_error = 0.
    for r in (.25, .5, 1., 2., 4.):
        predicted = coefficients(r, 1., {-1: .5, 1: .5}, count=17)
        for m in range(17):
            observed = float(np.mean(base*np.cos(2*np.pi*m*r*z))*2)
            integral_error = max(integral_error, abs(observed-predicted[m]))
    assert integral_error < 1.e-12

    budgets, stencil_checks = [], 0
    minimum_newest = minimum_oldest = float('inf')
    for sr in (8000, 44100, 48000, 96000, 192000):
        Tmax = sr/65
        delay = max(2048, math.ceil(2048*sr/48000))
        support_max = 2*Tmax
        anchor_age = Tmax+1
        excursion_max = 2*Tmax+1
        required_history = math.ceil(delay+excursion_max+4)+1
        persistent_capacity = math.ceil((delay+support_max+1)/(sr/2000))+4
        assert delay >= support_max+1+4 and required_history <= 32768
        assert persistent_capacity <= 1024
        budgets.append({'rate_hz': sr, 'delay_samples': delay,
                        'maximum_half_support_samples': support_max,
                        'maximum_anchor_age_samples': anchor_age,
                        'required_history_samples': required_history,
                        'persistent_generation_grain_capacity_bound': persistent_capacity})
        for P in ratios:
            for F in ratios:
                for hz in (65, 125, 250, 500, 1000):
                    T = sr/hz
                    S = T/F
                    assert abs((F/P)*S/(T/P)-1) < 1.e-14
                    for age in (0., anchor_age/2, anchor_age):
                        for u in (-S, -.99*S, 0., .99*S, S):
                            now = 3*32768+17
                            q = now-delay-age+(F-1)*u
                            i = math.floor(q)
                            newest, oldest = now-(i+2), i-1-(now-32768+1)
                            assert newest >= 0 and oldest >= 0
                            minimum_newest = min(minimum_newest, newest)
                            minimum_oldest = min(minimum_oldest, oldest)
                            stencil_checks += 1
    return {
        'schema': 'voxshift-agent010-known-period-pulse-math-v1',
        'status': 'mathematical_calibration_only_no_native_or_audio_qualification',
        'fixed_before_calibration': {'S': 'T/F', 'gain': 'F/P',
                                     'instantaneous_normalization': False,
                                     'zero_support_fallback': False},
        'fourier_formula': 'C_m=sum_k c_k*H(k-m*P/F); H(v)=sinc(2v)+.5*sinc(2v+1)+.5*sinc(2v-1)',
        'maximum_dc_mean_error': dc_mean_error,
        'unity_first64_coefficient_error': float(unity_error),
        'independent_quadrature_maximum_error': integral_error,
        'pitch_half_expected_grid_relative_amplitudes': (2*np.abs(down[:5])).tolist(),
        'formant_octave_up_expected_grid_relative_amplitudes': (2*np.abs(upformant[:5])).tolist(),
        'calibration_rows': rows, 'budget_table': budgets,
        'source_stencil_configurations': stencil_checks,
        'minimum_newest_stencil_margin': minimum_newest,
        'minimum_oldest_stencil_margin': minimum_oldest,
        'script_sha256': sha256(__file__), 'dsp_lab': toolchain(),
        'limitations': [
            'Known stationary exact epochs only; no observed tracker, interpolation, plugin or host.',
            'Sine sidebands demonstrate the expected pulse family, not perceptual pitch or formant fidelity.',
            'F/P preserves stationary DC pulse area; it does not preserve arbitrary signal RMS/peak.',
            'Direct eligibility switching, time-varying epochs, aliasing and native diagnostic correctness remain unqualified.',
            '1024 grain-capacity proof covers persistent generations; arbitrarily fast externally forced reacquisition is not qualified.',
        ],
        'plugin_loads': 0, 'audio_reads': 0, 'audio_renders': 0,
        'reference_accesses': 0, 'private_input_accesses': 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = calibration()
    write_json(args.output, result)
    print({'output': str(args.output), 'sha256': sha256(args.output),
           'mathematical_cases': len(result['calibration_rows']),
           'stencil_checks': result['source_stencil_configurations']})


if __name__ == '__main__':
    main()
