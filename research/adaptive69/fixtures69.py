"""Fixed boundary69 cells, retaining all original20 waveform/control bytes.

Additional above-band cells are descriptive, never pitch-correctness passes.
Only normal eight-parameter controls reach the processor; truth stays outside.
"""
import numpy as np
from dsp_lab.metrics import rms
from dsp_lab.signals import stereo, time_axis
import fixtures68

RATES = (22050,44100,48000,88200)
FREQUENCIES = (995,1000,1005,1020,2000)
TRANSPOSE = [.583333313,0.,.375,0.,0.,0.,1.,0.]
QUANTIZE = [.583333313,.5,.5,0.,.5,0.,1.,0.]
ROBOT = [.583333313,.5,.5,0.,1.,0.,1.,0.]
SPECS = [dict(id=s['id'],kind='original68',original=s,rate=44100,controls=TRANSPOSE)
    for s in fixtures68.SPECS]
GRID = []
for rate in RATES:
    for hz in FREQUENCIES:
        name = 'sine-1000' if rate == 44100 and hz == 1000 else f'boundary-{hz}-fs{rate}'
        GRID.append(dict(rate=rate,input_hz=hz,case=name))
        if name != 'sine-1000':
            SPECS.append(dict(id=name,kind='boundary',rate=rate,hz=hz,controls=TRANSPOSE))
for rate in (44100,48000):
    SPECS.append(dict(id=f'weak250-dominant1000-fs{rate}',kind='weak250',rate=rate,hz=250,controls=TRANSPOSE))
    SPECS.append(dict(id=f'true500-to1000-fs{rate}',kind='step500',rate=rate,hz=500,controls=TRANSPOSE))
for mode,controls in [('quantize',QUANTIZE),('robot',ROBOT)]:
    SPECS.append(dict(id='primary1000-'+mode,kind='mode',rate=44100,hz=1000,controls=controls,mode=mode))
assert len(SPECS) == 45


def generate(spec):
    rate = spec['rate']
    if spec['kind'] == 'original68':
        source,truth,recipe = fixtures68.generate(spec['original'])
        recipe.update(rate=44100,controls=spec['controls'],cohort='original20',baseline68_id=spec['original']['id'])
        return source,truth,recipe
    body = int(round(1.2*rate))
    tail = int(round(.12*rate))
    frames = ((body+tail+127)//128)*128
    t = time_axis(rate,body)
    hz = np.full(body,float(spec['hz']))
    events = [dict(frame=0,kind='cold_onset',after_hz=float(spec['hz']))]
    if spec['kind'] == 'step500':
        hz[t >= .6] = 1000.
        events.append(dict(frame=int(round(.6*rate)),kind='true_octave_up',after_hz=1000.))
    phase = .17+np.r_[0.,np.cumsum(hz[:-1]/rate)]
    angle = 2.*np.pi*phase
    wave = .015*np.sin(angle)+np.sin(4.*angle+.4) if spec['kind'] == 'weak250' else np.sin(angle)
    left = .2*wave
    source_body = np.ascontiguousarray(stereo(left,.81*left),dtype='<f4')
    source = np.pad(source_body,((0,frames-body),(0,0)))
    truth = np.pad(hz,(0,frames-body))
    events.append(dict(frame=body,kind='appended_zero_tail',after_hz=0.))
    assert np.isfinite(source).all() and np.max(np.abs(source)) < 8.
    recipe = dict(**spec,frames=frames,body_frames=body,tail_frames=tail,framing_frames=frames-body-tail,
        channels=2,cohort='range_boundary',baseline68_id=None,
        source_Float32_sha256=fixtures68.digest(source,'<f4'),truth_Float64_sha256=fixtures68.digest(truth,'<f8'),
        body_source_rms=[float(rms(source_body[:,c],dtype=np.float64))for c in (0,1)],events=events,
        truth_kind='Authored weak250Hz fundamental plus dominant1000Hz fourth harmonic' if spec['kind']=='weak250' else 'Known authored source F0',
        normalization=False,truth_sent_to_processor=False,
        in_declared_search_band=bool(spec['hz'] <= 1000),
        above_band_interpretation='Descriptive only; a near1000/subharmonic estimate is not a pass for true input above1000Hz.' if spec['hz']>1000 else None)
    if spec['kind'] == 'mode':
        # Controls differ, waveform/truth bytes must remain the old pure1k.
        original = next(s for s in fixtures68.SPECS if s['id']=='sine-1000')
        old,old_truth,_ = fixtures68.generate(original)
        assert np.array_equal(source.view(np.uint32),old.view(np.uint32))
        assert np.array_equal(truth.view(np.uint64),old_truth.view(np.uint64))
    return source,truth,recipe
