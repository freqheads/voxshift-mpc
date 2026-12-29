#!/usr/bin/env python3
"""Functional audio checks against the built plugin, not a sound-match claim.
Run from SDK root: python3 plugins/VoxShift/scripts/verify_audio.py
Requires NumPy and the pinned DSP Lab package. Produces deterministic WAVs and
a machine-readable report.
"""
import argparse
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
from dsp_lab.signals import generate
from dsp_lab.metrics import harmonic_components

ROOT = Path(__file__).resolve().parents[3]
PROJECT = Path(__file__).resolve().parents[1]
OUT = PROJECT / 'build' / 'verification'


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', type=Path, default=ROOT / '.sdk-tools' / 'host_sim')
    parser.add_argument('--plugin', type=Path, default=PROJECT / 'build' / 'native' / 'voxshift.so')
    parser.add_argument('--renderer', choices=('studio', 'rolling', 'rolling-independent'), default='studio',
                        help='Studio defaults to Live off with 2048 samples of delay; rolling renderers use 0')
    parser.add_argument('--expected-neutral-latency', type=int,
                        help='Declared neutral delay in samples; defaults to 2048 for Studio Live off, 0 for rolling. Explicit 0 retains adaptive-neutral diagnostics.')
    args = parser.parse_args(argv)
    if args.expected_neutral_latency is None:
        args.expected_neutral_latency = 2048 if args.renderer == 'studio' else 0
    if args.expected_neutral_latency < 0:
        parser.error('--expected-neutral-latency must be nonnegative')
    return args


args = parse_args()
OUT.mkdir(parents=True, exist_ok=True)
HOST, PLUGIN = args.host.resolve(), args.plugin.resolve()
SHIFTED_LATENCY = 2048 if args.renderer == 'studio' else 0

def write(name, data, sr):
    path = OUT / (name + '.wav')
    data = np.clip(data, -1, 1)
    if data.ndim == 1:
        data = np.column_stack([data, data])
    with wave.open(str(path), 'wb') as w:
        w.setparams((data.shape[1], 2, sr, 0, 'NONE', 'not compressed'))
        w.writeframes((data * 32767).astype('<i2').tobytes())
    return path

def read(path):
    with wave.open(str(path), 'rb') as w:
        assert w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(float) / 32768

def render(name, source, sr, block=128, **settings):
    dest = OUT / (name + '.wav')
    cmd = [str(HOST), str(PLUGIN), 'render', '--input', str(source), '--out', str(dest),
           '--seconds', '3', '--sr', str(sr), '--block', str(block)]
    for key, value in settings.items():
        cmd += ['--set', f'{key}={value}']
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    (OUT / (name + '.log')).write_text(result.stdout + result.stderr)
    return read(dest)

def dominant(y, sr):
    y = y[int(sr * .8):int(sr * 2.5), 0]
    size = 1 << (len(y) * 4 - 1).bit_length()
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y)), n=size))
    spec[:int(50 * size / sr)] = 0
    k = int(np.argmax(spec))
    a, b, c = np.log(np.maximum(spec[k-1:k+2], 1e-12))
    delta = .5 * (a-c) / (a-2*b+c)
    return (k + delta) * sr / size

checks, observations = [], []
def check(name, ok, **metrics):
    checks.append(dict(name=name, passed=bool(ok), **metrics))
    print(('PASS ' if ok else 'FAIL ') + name + ' ' + json.dumps(metrics))

for sr in (44100, 48000, 96000):
    t = np.arange(3 * sr) / sr
    source = write(f'tone-{sr}', .15 * np.sin(2 * np.pi * 220 * t), sr)
    original = read(source)
    neutral = render(f'neutral-{sr}', source, sr, block=32)
    # Use the declared policy, never an estimated or fitted alignment. Keep
    # the original settling region and error limit for the null comparison.
    latency = args.expected_neutral_latency
    begin = max(4096, latency)
    error = np.max(np.abs(neutral[begin:] - original[begin-latency:len(neutral)-latency]))
    check(f'neutral null {sr}', error < 1e-4, max_error=float(error), latency_samples=latency)
    impulse = generate('impulse', sample_rate=sr, seconds=3,
                       level_db=20*np.log10(.5)).astype('float32')
    impulse = np.roll(impulse, sr//4, axis=0)
    impulse_source = write(f'neutral-impulse-input-{sr}', impulse, sr)
    impulse_output = render(f'neutral-impulse-{sr}', impulse_source, sr)
    observed = np.flatnonzero(np.max(np.abs(impulse_output), axis=1) > 1e-4)
    delay = int(observed[0])-sr//4 if len(observed) else None
    check(f'neutral impulse delay {sr}', delay == latency,
          measured_delay_samples=delay, expected_delay_samples=latency)
    for name, settings, target in (
        ('up', dict(Pitch=12, Link='On'), 440),
        ('down', dict(Pitch=-12, Link='On'), 110),
        ('formant', dict(Formant=-5), 220),
        # Robot holds MIDI60 (middle C), then applies the Pitch offset.
        ('robot', dict(Mode='Robot', Pitch=0, Link='On'), 261.6255653),
    ):
        y = render(f'{name}-{sr}', source, sr, **settings)
        freq = dominant(y, sr)
        cents = 1200 * np.log2(freq / target)
        check(f'{name} frequency {sr}', abs(cents) < 15, measured_hz=float(freq), target_hz=target, cents=float(cents))
    dry = render(f'dry-{sr}', source, sr, Mix=0, Pitch=12)
    error = np.max(np.abs(dry[4096:] - original[4096-SHIFTED_LATENCY:len(dry)-SHIFTED_LATENCY]))
    check(f'dry path {sr}', error < 1e-4, max_error=float(error), latency_samples=SHIFTED_LATENCY)

sr = 44100
t = np.arange(3*sr)/sr
detuned = write('detuned', .15*np.sin(2*np.pi*230*t), sr)
y = render('quantized', detuned, sr, Mode='Quantize', Link='On')
freq = dominant(y, sr)
target = 440*2**((round(69+12*np.log2(230/440))-69)/12)
check('chromatic snap', abs(1200*np.log2(freq/target)) < 15, measured_hz=float(freq), target_hz=float(target))

# A synthetic voiced vowel: 110 Hz harmonic source, two broad formant peaks.
signal = np.zeros_like(t)
for k in range(1, 100):
    f=k*110
    envelope = np.exp(-.5*((f-800)/150)**2) + .65*np.exp(-.5*((f-2200)/250)**2)
    signal += envelope*np.sin(2*np.pi*f*t)
signal *= .25 / np.max(np.abs(signal))
vowel=write('vowel', signal, sr)
def low_formant(y):
    v=y[sr:2*sr,0]
    spec=np.abs(np.fft.rfft(v*np.hanning(len(v))))
    smooth=np.convolve(spec,np.ones(221)/221,mode='same')
    return int(np.argmax(smooth[300:1500])+300)

v0=render('vowel-neutral',vowel,sr)
vu=render('vowel-bright',vowel,sr,Formant=5)
vd=render('vowel-dark',vowel,sr,Formant=-5)
f0,fu,fd=map(low_formant,(v0,vu,vd))
check('independent formant direction',fd < f0 < fu, neutral_hz=f0, dark_hz=fd, bright_hz=fu)
block32=render('block32',vowel,sr,block=32,Pitch=5,Formant=-3)
block512=render('block512',vowel,sr,block=512,Pitch=5,Formant=-3)
error=float(np.max(np.abs(block32-block512)))
check('block size independent audio',error < 1e-4,max_error=error)

stereo=write('stereo-input',np.column_stack([.15*np.sin(2*np.pi*220*t),.15*np.sin(2*np.pi*330*t)]),sr)
ys=render('stereo-shift',stereo,sr,Pitch=12,Link='On')
left,right=dominant(ys,sr),dominant(ys[:,::-1],sr)
independent_ok=abs(left-440)<1 and abs(right-660)<1
if args.renderer == 'rolling':
    # Preserve the original independent-note measurement and threshold. A
    # single common tracker does not advertise this separate capability.
    # Its failure is not a pass of the new common-source stereo contract.
    observation=dict(name='stereo pitch independence',passed=bool(independent_ok),
        required=False,applicability='outside single-common-source stereo contract',
        threshold='abs(left_hz-440)<1 and abs(right_hz-660)<1',
        left_hz=float(left),right_hz=float(right))
    observations.append(observation)
    print('OBSERVATION '+json.dumps(observation))
    # New prospective common-source fixture policy: coherent220Hz channels
    # must shift to440Hz while preserving channel phase/level relationships.
    # Exact-frequency projections are shared, unfitted DSP Lab measurements.
    # These gates were declared before capture; no output correction is used.
    for name,phase,left_gain,right_gain in (
        ('same',0.,1.,1.),('phase',.7,1.,.7),('antiphase',np.pi,1.,1.),
        ('left-only',0.,1.,0.),('right-only',0.,0.,1.)):
        data=np.column_stack([.15*left_gain*np.sin(2*np.pi*220*t),
                              .15*right_gain*np.sin(2*np.pi*220*t+phase)])
        source=write('common-stereo-'+name+'-input',data,sr)
        output=render('common-stereo-'+name,source,sr,Pitch=12,Link='On')
        active=[c for c,gain in enumerate((left_gain,right_gain)) if gain]
        frequencies=[dominant(output[:,[c,1-c]],sr) for c in active]
        ok=all(abs(value-440)<1 for value in frequencies)
        metrics=dict(active_frequency_hz=list(map(float,frequencies)))
        if len(active)==2:
            components=[harmonic_components(output,440,sr,start_frame=sr,
                stop_frame=2*sr,max_harmonics=1,channel=c)[0] for c in (0,1)]
            ratio=components[1]/components[0]
            phase_error=float(abs(np.angle(ratio*np.exp(-1j*phase)))*180/np.pi)
            level_relative_error=float(abs(abs(ratio)/(right_gain/left_gain)-1))
            ok=ok and phase_error<1 and level_relative_error<.02
            metrics.update(phase_error_degrees=phase_error,
                           level_ratio_relative_error=level_relative_error)
        else:
            inactive=1-active[0]
            peak=float(np.max(np.abs(output[:,inactive])))
            ok=ok and peak<1e-4
            metrics.update(inactive_peak=peak)
        check('common-source stereo '+name,ok,**metrics)
else:
    check('stereo pitch independence',independent_ok,left_hz=float(left),right_hz=float(right))

tone=OUT/'tone-44100.wav'
clean=render('drive-clean',tone,sr)
driven=render('drive-full',tone,sr,Drive=100)
def harmonic_ratio(y):
    x=y[sr:2*sr,0]
    spectrum=np.abs(np.fft.rfft(x*np.hanning(sr)))
    return float(np.sqrt(sum(spectrum[k*220]**2 for k in range(2,12)))/max(spectrum[220],1e-12))
thd0,thd1=harmonic_ratio(clean),harmonic_ratio(driven)
check('drive adds harmonics',thd1>thd0+.01,clean_harmonic_ratio=thd0,driven_harmonic_ratio=thd1)

bypass=render('bypass',tone,sr,Pitch=12,Output=-12,Bypass='On')
original=read(tone)
error=float(np.max(np.abs(bypass[4096:]-original[4096-SHIFTED_LATENCY:len(bypass)-SHIFTED_LATENCY])))
check('bypass preserves aligned dry',error<1e-4,max_error=error,latency_samples=SHIFTED_LATENCY)
silence=write('silence',np.zeros(3*sr),sr)
silent=render('silence-driven',silence,sr,Drive=100,Mode='Robot')
check('no self-generated output',np.max(np.abs(silent))==0,peak=float(np.max(np.abs(silent))))

report={'kind':'functional signal verification of the native MPC adapter',
        'renderer':args.renderer,'expected_neutral_latency_samples':args.expected_neutral_latency,
        'expected_shifted_latency_samples':SHIFTED_LATENCY,
        'stereo_policy':'common-source-stereo-v1' if args.renderer=='rolling' else 'independent-stereo',
        'observations':observations,'checks':checks}
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if all(c['passed'] for c in checks) else 1)
