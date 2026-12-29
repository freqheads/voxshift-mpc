"""Prospective harmonic-selection controls with independent authored F0 truth.

Keep the original twenty adaptive68 waveforms byte-for-byte. New cases vary
phase, rate, harmonic content and additive noise without normalizing levels.
DSP Lab owns primitive signals and RMS; VoxShift owns these named recipes and
their interpretation. Truth never enters the tracker or audio processor.
"""
import numpy as np

from dsp_lab.metrics import rms
from dsp_lab.signals import normal_noise, stereo, time_axis
import fixtures68

BLOCK = 128
RATES = (44100, 48000)
PHASES = (0., .17, .37, .73)
SEED = 710002
TRANSPOSE = [.583333313, 0., .375, 0., 0., 0., 1., 0.]

SPECS = [dict(id=s['id'], kind='original68', original=s, rate=44100,
              controls=TRANSPOSE, cohort='original20') for s in fixtures68.SPECS]
PURE_GRID_ALIASES = []
for rate in RATES:
    for hz in (440, 1000):
        for phase in PHASES:
            alias = rate == 44100 and phase == .17
            name = f'sine-{hz}' if alias else f'pure-{hz}-fs{rate}-phase{phase:g}'
            PURE_GRID_ALIASES.append(dict(rate=rate, hz=hz, phase=phase, case=name))
            if not alias:
                SPECS.append(dict(id=name, kind='pure', hz=hz, rate=rate,
                                 phase=phase, cohort='pure_phase_rate'))

for rate in RATES:
    for phase in (0., .37):
        for kind in ('weak', 'dominance'):
            SPECS.append(dict(id=f'{kind}110-H4-fs{rate}-phase{phase:g}',
                             kind=kind, hz=110, rate=rate, phase=phase,
                             cohort='weak_and_dominance'))
        for hz in (110, 220):
            SPECS.append(dict(id=f'true-octave-{hz}-{2*hz}-{hz}-fs{rate}-phase{phase:g}',
                             kind='octave', hz=hz, rate=rate, phase=phase,
                             cohort='true_note_changes'))
        for noise in (0., 1.e-5, 1.e-3):
            SPECS.append(dict(id=f'weak110-to-pure440-noise{noise:g}-fs{rate}-phase{phase:g}',
                             kind='weak_to_absent', hz=110, rate=rate, phase=phase,
                             noise_rms=noise, cohort='weak_to_absent'))
        SPECS.append(dict(id=f'true110-to-pure440-fs{rate}-phase{phase:g}',
                         kind='true_to_pure', hz=110, rate=rate, phase=phase,
                         cohort='true_to_pure'))
        SPECS.append(dict(id=f'AM220-23Hz-fs{rate}-phase{phase:g}',
                         kind='AM', hz=220, rate=rate, phase=phase,
                         cohort='amplitude_modulation'))

for kind in ('noise', 'silence'):
    SPECS.append(dict(id=f'{kind}-fs48000', kind=kind, hz=0, rate=48000,
                     phase=.17, cohort='noise_silence'))
for rate in RATES:
    SPECS.append(dict(id=f'weak250-dominant1000-fs{rate}', kind='weak250',
                     hz=250, rate=rate, phase=.17, cohort='upper_endpoint'))

assert len(SPECS) == 74 and len({s['id'] for s in SPECS}) == 74
assert len(PURE_GRID_ALIASES) == 16


def generate(spec):
    """Return stereo Float32 input, Float64 truth and a JSON-ready recipe.

    Each new body lasts 1.2 s, followed by 0.12 s of exact zeros and padding to
    complete 128-frame callbacks. The right channel is 0.81 times the left.
    Noise is the same seeded sequence at a given rate/length for each phase
    and level; its scale is explicit, and is never fitted to the output.
    """
    if spec['kind'] == 'original68':
        source, truth, recipe = fixtures68.generate(spec['original'])
        recipe.update(rate=44100, controls=TRANSPOSE, cohort='original20',
                      baseline68_id=spec['original']['id'])
        return source, truth, recipe

    rate, kind = spec['rate'], spec['kind']
    body = int(round(1.2 * rate))
    tail = int(round(.12 * rate))
    frames = ((body + tail + BLOCK - 1) // BLOCK) * BLOCK
    t = time_axis(rate, body)
    hz = np.full(body, float(spec['hz']), dtype=np.float64)
    level = np.full(body, .2, dtype=np.float64)
    events = [dict(frame=0, kind='cold_onset', after_hz=float(spec['hz']))]
    if kind == 'octave':
        hz[(t >= .4) & (t < .8)] *= 2.
        events += [dict(frame=int(round(.4 * rate)), kind='true_octave_up',
                        after_hz=float(spec['hz'] * 2)),
                   dict(frame=int(round(.8 * rate)), kind='true_octave_down',
                        after_hz=float(spec['hz']))]
    elif kind == 'true_to_pure':
        hz[t >= .6] = 440.
        events.append(dict(frame=int(round(.6 * rate)), kind='true_two_octaves_up',
                           after_hz=440.))

    truth = hz.copy()
    phase = spec['phase'] + np.r_[0., np.cumsum(hz[:-1] / rate)]
    angle = 2. * np.pi * phase
    wave = np.sin(angle)
    if kind in ('weak', 'weak250'):
        wave = .015 * np.sin(angle) + np.sin(4. * angle + .4)
    elif kind == 'dominance':
        blend = (np.clip((t - .25) / .25, 0., 1.)
                 - np.clip((t - .85) / .25, 0., 1.))
        fundamental = 1. - .985 * blend
        fourth = .015 + .985 * blend
        assert np.min(fundamental) >= .015 - 1.e-15
        wave = fundamental * np.sin(angle) + fourth * np.sin(4. * angle + .4)
    elif kind == 'weak_to_absent':
        fundamental = np.where(t < .6, .015, 0.)
        wave = fundamental * np.sin(angle) + np.sin(4. * angle + .4)
        truth[t >= .6] = 440.
        events.append(dict(frame=int(round(.6 * rate)), kind='fundamental_removed',
                           after_hz=440.))
    if kind == 'AM':
        level *= .55 + .45 * np.sin(2. * np.pi * 23. * t + .3)
    left = level * wave
    if kind == 'weak_to_absent' and spec['noise_rms'] > 0.:
        left += normal_noise(spec['noise_rms'], body, seed=SEED)
    elif kind == 'noise':
        left = normal_noise(.12, body, seed=SEED)
        truth[:] = 0.
        events = []
    elif kind == 'silence':
        left[:] = 0.
        truth[:] = 0.
        events = []

    source_body = np.ascontiguousarray(stereo(left, .81 * left), dtype='<f4')
    source = np.ascontiguousarray(np.pad(source_body, ((0, frames - body), (0, 0))), dtype='<f4')
    truth = np.ascontiguousarray(np.pad(truth, (0, frames - body)), dtype='<f8')
    events.append(dict(frame=body, kind='appended_zero_tail', after_hz=0.))
    assert source.shape == (frames, 2) and truth.shape == (frames,)
    assert np.isfinite(source).all() and np.isfinite(truth).all()
    assert np.max(np.abs(source)) < 8.
    recipe = dict(**spec, frames=frames, body_frames=body, tail_frames=tail,
                  framing_frames=frames-body-tail, channels=2, baseline68_id=None,
                  source_Float32_sha256=fixtures68.digest(source, '<f4'),
                  truth_Float64_sha256=fixtures68.digest(truth, '<f8'),
                  body_source_rms=[float(rms(source_body[:, c], dtype=np.float64)) for c in (0, 1)],
                  events=events, normalization=False, truth_sent_to_processor=False,
                  stereo_policy='Coherent source; right gain .81; no fold-down.',
                  noise_seed=SEED if kind in ('noise', 'weak_to_absent') else None,
                  noise_requested_rms=spec.get('noise_rms', .12 if kind == 'noise' else 0.),
                  truth_kind=('No authored tonal F0' if kind in ('noise', 'silence') else
                              'Weak110 component is removed at0.6s; remaining physical tone440Hz; additive noise has no tonal truth'
                              if kind == 'weak_to_absent' else 'Known authored source F0'))
    recipe.setdefault('controls', TRANSPOSE)
    return source, truth, recipe
