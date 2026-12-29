"""VoxShift's fixed synthetic pitch-quality cases; no tracker or audio host.

Coefficient/phase families follow the maintained adaptive tracker/integration
probes. These new DSP Lab/NumPy Float32 fixture bytes are independently hashed;
they are not a byte replay of the historical C++-generated 80 Hz/10 kHz study.
Truth stays on the analysis side and is never supplied to the audio processor.
"""
import hashlib
import numpy as np
from dsp_lab.metrics import rms
from dsp_lab.signals import normal_noise, stereo, time_axis, tone

RATE, BLOCK = 44100, 128
BODY = 52920  # 1.2 seconds.
TAIL = 5292  # 0.12 seconds, followed by original complete-callback framing.
FRAMES = ((BODY + TAIL + BLOCK - 1) // BLOCK) * BLOCK
SEED = 41068
PHASE = .17
SPECS = [
    *[dict(id='sine-' + str(hz), kind='sine', hz=hz) for hz in (65,110,220,440,1000)],
    dict(id='strong-F0-H4-110', kind='strong', hz=110),
    dict(id='weak-F0-dominant-H4-110', kind='weak', hz=110),
    dict(id='missing-H2-H3-110', kind='missing', hz=110),
    dict(id='pure-H4-physical440', kind='H4only', hz=110),
    dict(id='held110-varying-H4-dominance', kind='dominance', hz=110),
    dict(id='true-octave110-220-110', kind='octave', hz=110),
    dict(id='true-octave220-440-220', kind='octave', hz=220),
    dict(id='log-glide110-440', kind='glide', hz=110),
    dict(id='vibrato220-5Hz-35c', kind='vibrato', hz=220),
    dict(id='AM220-23Hz', kind='AM', hz=220),
    dict(id='tone220-noise-burst', kind='burst', hz=220),
    dict(id='noise-only', kind='noise', hz=220),
    dict(id='silence', kind='silence', hz=220),
    dict(id='reacquire220-gap660', kind='gap', hz=220),
    dict(id='warm-zero-onset220', kind='warm', hz=220),
]


def digest(values, dtype):
    return hashlib.sha256(np.ascontiguousarray(values, dtype=dtype).tobytes()).hexdigest()


def generate(spec):
    t = time_axis(RATE, BODY)
    hz = np.full(BODY, float(spec['hz']), dtype=np.float64)
    truth = hz.copy()
    level = np.full(BODY, .2, dtype=np.float64)
    kind = spec['kind']
    events = [dict(frame=0, kind='cold_onset', after_hz=float(spec['hz']))]
    if kind == 'octave':
        hz[(t >= .4) & (t < .8)] *= 2.
        truth = hz.copy()
        events += [dict(frame=17640, kind='true_octave_up', after_hz=float(spec['hz'] * 2)),
                   dict(frame=35280, kind='true_octave_down', after_hz=float(spec['hz']))]
    elif kind == 'glide':
        hz = 110. * np.exp2(2. * np.clip((t - .2) / .8, 0., 1.))
        truth = hz.copy()
    elif kind == 'vibrato':
        hz = 220. * np.exp2(tone(t, 5., 35.) / 1200.)
        truth = hz.copy()
    elif kind == 'gap':
        level[(t >= .4) & (t < .7)] = 0.
        hz[t >= .7] = 660.
        truth = np.where(level > 0., hz, 0.)
        events += [dict(frame=17640, kind='stop_to_zero', after_hz=0.),
                   dict(frame=30870, kind='onset_after_zero', after_hz=660.)]
    elif kind == 'warm':
        level[t < .25] = 0.
        truth = np.where(level > 0., hz, 0.)
        events = [dict(frame=11025, kind='warm_history_onset', after_hz=220.)]
    # The exclusive integrated phase is fixture policy, following adaptive67's
    # known trajectory construction; the frequency is never a tracker input.
    phase = PHASE + np.r_[0., np.cumsum(hz[:-1] / RATE)]
    angle = 2. * np.pi * phase
    wave = np.sin(angle)
    if kind == 'strong':
        wave = np.sin(angle) + .015 * np.sin(4. * angle + .4)
    elif kind == 'weak':
        wave = .015 * np.sin(angle) + np.sin(4. * angle + .4)
    elif kind == 'missing':
        wave = .8 * np.sin(2. * angle) + .7 * np.sin(3. * angle + .3)
    elif kind == 'H4only':
        wave = np.sin(4. * angle + .4)
        truth[:] = 440.  # A pure H4 is physically 440 Hz, never hidden 110 Hz.
        events[0]['after_hz'] = 440.
    elif kind == 'dominance':
        up = np.clip((t - .25) / .25, 0., 1.)
        down = np.clip((t - .85) / .25, 0., 1.)
        blend = up - down
        fundamental = 1. - .985 * blend
        fourth = .015 + .985 * blend
        assert np.min(fundamental) >= .015 - 1.e-15
        wave = fundamental * np.sin(angle) + fourth * np.sin(4. * angle + .4)
    if kind == 'AM':
        level *= .55 + .45 * np.sin(2. * np.pi * 23. * t + .3)
    source = level * wave
    if kind == 'burst':
        envelope = .5 - .5 * np.cos(np.pi * np.clip(np.minimum((t - .45) / .01, (.75 - t) / .01), 0., 1.))
        source += normal_noise(.12, BODY, seed=SEED) * envelope
    elif kind == 'noise':
        source = normal_noise(.12, BODY, seed=SEED)
        truth[:] = 0.
        events = []
    elif kind == 'silence':
        source[:] = 0.
        truth[:] = 0.
        events = []
    body = np.ascontiguousarray(stereo(source, .81 * source), dtype='<f4')
    transport = np.pad(body, ((0, FRAMES - BODY), (0, 0)))
    truth = np.pad(truth, (0, FRAMES - BODY))
    assert transport.shape == (FRAMES, 2) and np.isfinite(transport).all()
    assert np.max(np.abs(transport)) < 8.
    events.append(dict(frame=BODY, kind='appended_zero_tail', after_hz=0.))
    return transport, truth, dict(**spec, frames=FRAMES, body_frames=BODY,
        tail_frames=TAIL, framing_frames=FRAMES-BODY-TAIL, channels=2,
        stereo_policy='Coherent source, right gain .81; actual common engine stereo setup, no mono fold-down or host claim.',
        source_Float32_sha256=digest(transport, '<f4'),
        truth_Float64_sha256=digest(truth, '<f8'),
        body_source_rms=[float(rms(body[:, c], dtype=np.float64)) for c in (0,1)],
        events=events, truth_kind='Known authored tonal component in additive noise' if kind == 'burst'
            else 'No authored tonal F0' if kind in ('noise','silence') else 'Known instantaneous primitive source F0',
        normalization=False, truth_sent_to_processor=False)
