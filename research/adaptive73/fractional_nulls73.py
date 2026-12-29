"""Prospective pure-tone nulls for fractional-period harmonic ranking.

These eighty new recipes are independent of every tracker and renderer. DSP
Lab supplies timestamps, sine generation, stereo packing and RMS. VoxShift owns
the named rates/phases and the nominal rational sample-period geometry. The
geometry describes the authored sinusoid, not exact periodicity of its rounded
Float32 transport. No waveform is generated or retained at import time.
"""
from fractions import Fraction
import hashlib

import numpy as np

from dsp_lab.metrics import rms
from dsp_lab.signals import stereo, time_axis, tone

BLOCK = 128
RATES = (44100, 48000)
PHASES = (0., .17, .37, .73)
PHI_FRACTIONS = ((0, 1), (1, 2), (1, 3), (1, 4), (1, 5),
                 (1, 6), (1, 7), (1, 8), (3, 8))
BODY_SECONDS = 1.2
TAIL_SECONDS = .12
PEAK_AMPLITUDE = .2
RIGHT_GAIN = .81
SEARCH_BAND_HZ = (65, 1000)
CONTROLS = [.583333313, 0., .375, 0., 0., 0., 1., 0.]

SPECS = []
for n, fractions, cohort in (
        (80, PHI_FRACTIONS, 'fractional_n80'),
        (110, ((1, 4),), 'fractional_n110_quarter')):
    for numerator, denominator in fractions:
        for rate in RATES:
            for phase in PHASES:
                name = (f'pure400-fs44100-phase{phase:g}'
                        if n == 110 and rate == 44100 else
                        f'pure-fractional-n{n}-phi{numerator}of{denominator}'
                        f'-fs{rate}-phase{phase:g}')
                SPECS.append(dict(id=name, kind='pure_fractional_period', n=n,
                                  phi_numerator=numerator, phi_denominator=denominator,
                                  rate=rate, phase_cycles=phase, cohort=cohort))

PURE400_CASES = tuple(spec['id'] for spec in SPECS
                      if spec['n'] == 110 and spec['rate'] == 44100)
assert len(SPECS) == len({spec['id'] for spec in SPECS}) == 80
assert len(PURE400_CASES) == 4


def generate(spec):
    """Return Float32 stereo input, Float64 F0 truth and a JSON-ready recipe.

    Inputs have shape ``(frames, 2)`` and dtype ``<f4``. Truth has shape
    ``(frames,)`` and dtype ``<f8``; zero marks the appended tail and callback
    padding. Both arrays are contiguous. Each rate has a 1.2-second pure body,
    0.12-second zero tail and complete128-frame framing. The right channel is
    0.81 times the unrounded left source. No normalization, noise, fade, plugin,
    pitch estimate or ground-truth delivery to a processor is involved.

    The nominal real period is the exact rational ``n + phi``. Frequency is
    rounded once to Float64 from ``rate / nominalPeriod``. DSP Lab evaluates
    ``tone(time_axis(rate, body) + phase_cycles / hz, hz, .2)`` before Float32
    packing. This expression is fixed fixture policy; it is not a byte replay
    of the earlier integrated-phase fixtures.
    """
    if spec not in SPECS:
        raise ValueError('A declared fractional-null73 recipe is required')
    rate = spec['rate']
    phi = Fraction(spec['phi_numerator'], spec['phi_denominator'])
    period = Fraction(spec['n']) + phi
    exact_hz = Fraction(rate) / period
    hz = float(exact_hz)
    body = int(round(BODY_SECONDS * rate))
    tail = int(round(TAIL_SECONDS * rate))
    frames = ((body + tail + BLOCK - 1) // BLOCK) * BLOCK

    times = time_axis(rate, body)
    left = tone(times + spec['phase_cycles'] / hz, hz, PEAK_AMPLITUDE)
    body_source = np.ascontiguousarray(stereo(left, RIGHT_GAIN * left), dtype='<f4')
    source = np.ascontiguousarray(np.pad(body_source, ((0, frames - body), (0, 0))), dtype='<f4')
    truth = np.ascontiguousarray(np.pad(np.full(body, hz, dtype='<f8'),
                                       (0, frames - body)), dtype='<f8')
    integer_lags = {str(k): int(k * period) for k in range(2, 9)
                    if (k * period).denominator == 1}
    in_search = [k for k in range(2, 9)
                 if SEARCH_BAND_HZ[0] <= exact_hz / k <= SEARCH_BAND_HZ[1]]
    assert source.shape == (frames, 2) and truth.shape == (frames,)
    assert np.isfinite(source).all() and np.isfinite(truth).all()
    assert SEARCH_BAND_HZ[0] <= exact_hz <= SEARCH_BAND_HZ[1]
    assert np.max(np.abs(source)) <= PEAK_AMPLITUDE + 1.e-7

    recipe = dict(
        **spec, hz=hz, frames=frames, body_frames=body, tail_frames=tail,
        framing_frames=frames-body-tail, channels=2, controls=list(CONTROLS),
        source_Float32_sha256=hashlib.sha256(source.tobytes(order='C')).hexdigest(),
        truth_Float64_sha256=hashlib.sha256(truth.tobytes(order='C')).hexdigest(),
        body_source_rms=[float(rms(body_source[:, c], dtype=np.float64)) for c in (0, 1)],
        events=[dict(frame=0, kind='cold_onset', after_hz=hz),
                dict(frame=body, kind='appended_zero_tail', after_hz=0.)],
        nominal_period_numerator=period.numerator,
        nominal_period_denominator=period.denominator,
        nominal_period_samples=float(period),
        nominal_frequency_numerator=exact_hz.numerator,
        nominal_frequency_denominator=exact_hz.denominator,
        nominal_integer_lag_samples_by_multiple=integer_lags,
        nominal_longer_period_multiples_in_search=in_search,
        all_multiples_2_to_8_in_search=in_search == list(range(2, 9)),
        integer_lag_geometry_descriptive_only=True,
        Float32_bitwise_periodicity_asserted=False,
        pure400_control=spec['id'] in PURE400_CASES,
        truth_kind='Physical authored pure-sinusoid F0; longer periods do not imply a hidden lower fundamental',
        phase_construction='DSP Lab tone(time_axis(rate, body) + phase_cycles / Float64_hz, Float64_hz, .2)',
        stereo_policy='Coherent source; right gain .81 before Float32 packing; no fold-down',
        normalization=False, noise=False, fade=False, truth_sent_to_processor=False,
        scope='Prospective future candidate qualification; no tracker or renderer execution')
    return source, truth, recipe
