"""VoxShift frozen-policy spectral admission; shared metrics/transport only.

The local code selects the existing plugin cohort, exact supports, masks and
thresholds. DSP Lab owns STFT band energies, harmonic projection, float transport,
scratch lifetime and provenance. No waveform, FFT or harmonic estimator is copied.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import inspect
import json
import sys

import numpy as np
import scipy
from scipy.signal import stft
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import band_energy_db, harmonic_levels, rms
from dsp_lab.provenance import sha256, write_json, toolchain
from dsp_lab.signals import tone, time_axis, stereo
from dsp_lab.workspace import audio_workspace

OWN = Path(__file__).resolve().parent
ROOT = OWN.parent.parent
EXPECTED = {
    ROOT/'policy-v1.json': '964ee114bb4960059be361178875c4e28d1163a3d6e1b62f994aad2760c62370',
    ROOT/'workers/010/evaluate.py': '24617e9c08c9419b11834cfd1a81863cbb043a1de29415a2279fd900ffbcfcdf',
    ROOT/'workers/015/run.py': 'b42330a700ffbecb50686f52612e478d11882b1923b0c2efd45f6bd03f86d2e5',
    ROOT/'workers/015/supplement.py': '52b35113af211344c871475a438c084199f0e1c94cb378f028aaa07084d6f5c5',
    ROOT/'workers/021/combined-core/build.json': 'c3a42696bcfdb4a727dfb5857276e23c16aad360a53c8beca989f474f7c097e1',
    ROOT/'workers/021/combined-core/implementation-freeze.json': '1ec42e833e938a8331f19f700bcea75a72ff71dfef42ab99e4c0aed8ee7743a9',
    ROOT/'workers/023/taps16/build.json': 'bcd134a12b1718f0a0476ae2197283b0a2632cb4b816b199b6f31001e6af56a0',
}
UNASSESSED = [
    'independent pitch/formant/feature/stereo/listening quality',
    'fine-bin spur/alias rejection or independent octave-up source-grid quality',
    'native/VST3/state/allocation/partition/fault/long-tail acceptance',
    'CPU, device, physical monitoring or actual ARM admission',
]

def read(path): return json.loads(Path(path).read_text())
def ident(path):
    path = Path(path).resolve()
    return {'path': str(path), 'sha256': sha256(path)}
def check(items):
    for item in items:
        assert sha256(item['path']) == item['sha256'], item['path']
def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod
def load():
    for path, expected in EXPECTED.items(): assert sha256(path) == expected, str(path)
    runner = module(ROOT/'workers/015/run.py', 'worker024_reused015')
    base = module(runner.E.SOURCE, 'worker024_basefixtures')
    return runner, base
def bytes_sha(audio): return hashlib.sha256(audio.tobytes()).hexdigest()

def harmonic_plan(case, group):
    """Designated ideal grids are preservation witnesses, never F0 estimates."""
    if group == 'hf30':
        intervals = [('before_quiet', .08, .18), ('after_new_highband', .28, .40)]
    elif case.kind in ('silence', 'noise', 'glide', 'events110', 'hf-burst', 'level-jump'):
        return {'applicable': False, 'reason': 'No frozen single steady known-harmonic region for this nonstationary/noise/quiet recipe'}
    elif case.mode != 0:
        return {'applicable': False, 'reason': 'No ideal transformed grid declared for quantize/robot mode; broadband windows still all scored'}
    else:
        intervals = [('steady_last120ms', .12, case.seconds)]
    pitch = 0 if case.mix == 0 or case.bypass else case.pitch
    frequency = case.hz * 2**(pitch/12)
    return {'applicable': True, 'frequency_hz': frequency, 'max_harmonics': 32,
            'grid': 'source ideal times declared pitch; original Hz on exact dry/bypass routes',
            'regions': [{'name': name, 'start_frame': round(start*case.rate),
                         'stop_frame': round(stop*case.rate)} for name, start, stop in intervals],
            'interpretation': 'Hann exact-grid amplitude preservation; no independent F0, harmonic identifiability, source-grid rejection or fine-bin claim'}

def cases():
    runner, base = load()
    for group, fixture in [('original95', base), ('hf30', runner.S)]:
        for fp in ('production', 'off'):
            for case in fixture.cases(): yield runner, fixture, group, fp, case

def settings(rate):
    n = 2*round(rate*.032)
    hop = round(rate*.016)
    edges = [float(v) for v in (0,80,160,315,630,1250,2500,5000,10000,20000) if v < rate/2]
    edges.append(float(np.nextafter(rate/2, np.inf)))
    return n, hop, edges

def band_values(audio, rate):
    n, hop, edges = settings(rate)
    return band_energy_db(np.asarray(audio, np.float64), rate, edges,
                          nperseg=n, noverlap=n-hop, power_floor=1e-14)

def baseline_flags(meta, start, stop):
    rows = []
    for snap in meta['snapshots']:
        if start <= snap['frame'] < stop:
            obs = snap['engine']['snapshot']['observation']
            rows.append({'frame': snap['frame'], **{key: obs[key] for key in (
                'voiced','pitchReady','modelValid','templateValid','pitchProvisional',
                'pitchIntegerMultipleAmbiguity','pitchLowerFundamentalUnexcluded','pitchCrossingYinConflict')}})
    return rows

def reference_context(source, reference, rate, meta, harmonic):
    values = band_values(reference, rate)
    n, hop, edges = settings(rate)
    centers = np.arange(values.shape[2])*hop
    complete = np.flatnonzero((centers-n//2 >= 0) & (centers+n//2 <= len(reference)))
    rows = []
    for index in complete:
        start, stop = int(centers[index]-n//2), int(centers[index]+n//2)
        inp = [rms(source[start:stop,c], dtype=np.float64) for c in range(2)]
        ref = [rms(reference[start:stop,c], dtype=np.float64) for c in range(2)]
        rows.append({'stft_index': int(index), 'center_frame': int(centers[index]),
                     'start_frame': start, 'stop_frame': stop, 'input_rms_fs': inp, 'reference_rms_fs': ref,
                     'active': [i >= 10**(-50/20) or r >= .001 for i,r in zip(inp,ref)],
                     'baseline_snapshots': baseline_flags(meta,start,stop) if meta else []})
    selected = values[:,:,complete]
    thresholds = np.maximum(-80, np.max(selected,axis=0,keepdims=True)-60)
    active = selected >= thresholds
    h = dict(harmonic)
    if harmonic['applicable']:
        h['regions'] = []
        for region in harmonic['regions']:
            start, stop = region['start_frame'], region['stop_frame']
            channel_rows=[]
            for channel in range(2):
                levels = harmonic_levels(np.asarray(reference,np.float64), harmonic['frequency_hz'],rate,
                    start_frame=start,stop_frame=stop,max_harmonics=harmonic['max_harmonics'],channel=channel)
                # A relative reference-only mask, with no candidate-selected qualification.
                threshold = max(levels)-60 if levels else None
                channel_rows.append({'channel':channel,'reference_db':levels,'active':[v>=threshold for v in levels],
                                     'threshold_db':threshold})
            h['regions'].append({**region,'channels':channel_rows,'baseline_snapshots':baseline_flags(meta,start,stop) if meta else []})
    return {'nperseg':n,'hop':hop,'edges_hz':edges,'power_floor':1e-14,
            'stft_window':'scipy default periodic Hann','boundary':'zeros','padded':True,
            'stft_total_windows':values.shape[2],'complete_windows':rows,
            'excluded_incomplete_windows':[{'stft_index':int(i),'center_frame':int(centers[i]),
                'start_frame':int(centers[i]-n//2),'stop_frame':int(centers[i]+n//2)}
                for i in range(len(centers)) if i not in complete],
            'reference_band_db':selected.tolist(),'active_band':active.tolist(),
            'reference_active_threshold_db':thresholds.tolist(),'harmonics':h}

def apply_gate(candidate, rate, context):
    """Apply only the frozen plugin's stated broad-band/harmonic inequalities."""
    raw = band_values(candidate,rate)
    indices = [r['stft_index'] for r in context['complete_windows']]
    assert raw.shape[2] == context['stft_total_windows']
    cdb = raw[:,:,indices]
    rdb = np.asarray(context['reference_band_db'])
    active_band = np.asarray(context['active_band'],bool)
    delta = cdb-rdb
    active_window = np.asarray([r['active'] for r in context['complete_windows']],bool).T
    scored = active_band & active_window[np.newaxis,:,:]
    inactive = ~active_band & active_window[np.newaxis,:,:]
    ceiling = np.maximum(rdb+.5,-80.)
    inactive_margin = cdb-ceiling
    failures=[]
    channels=[]
    for channel in range(2):
        vals=delta[:,channel,:][scored[:,channel,:]]
        absolute=np.abs(vals)
        stats={'channel':channel,'active_cells':len(vals),'inactive_cells':int(inactive[:,channel,:].sum()),
               'active_rms_delta_db':float(np.sqrt(np.mean(vals*vals))) if len(vals) else None,
               'active_p99_absolute_delta_db':float(np.quantile(absolute,.99,method='linear')) if len(vals) else None,
               'active_max_absolute_delta_db':float(np.max(absolute)) if len(vals) else None,
               'inactive_max_margin_db':float(np.max(inactive_margin[:,channel,:][inactive[:,channel,:]])) if inactive[:,channel,:].any() else None}
        for name,limit in [('active_rms_delta_db',.1),('active_p99_absolute_delta_db',.3),('active_max_absolute_delta_db',.5)]:
            if stats[name] is not None and stats[name]>limit:
                failures.append({'gate':name,'channel':channel,'actual':stats[name],'limit':limit})
        channels.append(stats)
    for band,channel,window in np.argwhere(scored & (np.abs(delta)>.5)):
        failures.append({'gate':'active_cell_delta_db','band':int(band),'channel':int(channel),'window':int(window),
                         'actual':float(delta[band,channel,window]),'limit':.5})
    for band,channel,window in np.argwhere(inactive & (inactive_margin>0)):
        failures.append({'gate':'inactive_band_added_energy','band':int(band),'channel':int(channel),'window':int(window),
                         'candidate_db':float(cdb[band,channel,window]),'ceiling_db':float(ceiling[band,channel,window]),
                         'margin_db':float(inactive_margin[band,channel,window])})
    broadband_pass=not failures
    harmonics=[]
    h=context['harmonics']
    if h['applicable']:
        for region in h['regions']:
            for frozen in region['channels']:
                channel=frozen['channel']
                levels=harmonic_levels(np.asarray(candidate,np.float64),h['frequency_hz'],rate,
                    start_frame=region['start_frame'],stop_frame=region['stop_frame'],max_harmonics=h['max_harmonics'],channel=channel)
                assert len(levels)==len(frozen['reference_db'])
                deltas=np.asarray(levels)-np.asarray(frozen['reference_db'])
                # Harmonic API levels use 20log10 amplitude; squared amplitudes have the same dB value.
                caps=np.maximum(np.asarray(frozen['reference_db'])+.5,-80.)
                for index,(value,active) in enumerate(zip(deltas,frozen['active'])):
                    if active and abs(value)>.25:
                        failures.append({'gate':'active_harmonic_delta_db','region':region['name'],'channel':channel,
                                         'harmonic':index+1,'actual':float(value),'limit':.25})
                    elif not active and levels[index]>caps[index]:
                        failures.append({'gate':'inactive_harmonic_added_energy','region':region['name'],'channel':channel,
                                         'harmonic':index+1,'candidate_db':levels[index],'ceiling_db':float(caps[index])})
                harmonics.append({'region':region['name'],'channel':channel,'candidate_db':levels,'delta_db':deltas.tolist(),
                                  'inactive_ceiling_db':caps.tolist(),'active':frozen['active']})
    cells=[]
    for band,channel,window in np.argwhere(scored):
        cells.append({'band':int(band),'channel':int(channel),'window':int(window),
            'start_frame':context['complete_windows'][window]['start_frame'],
            'reference_db':float(rdb[band,channel,window]),'candidate_db':float(cdb[band,channel,window]),
            'delta_db':float(delta[band,channel,window])})
    worst=sorted(cells,key=lambda cell:abs(cell['delta_db']),reverse=True)[:20]
    worst_inactive=[]
    for band,channel,window in np.argwhere(inactive):
        worst_inactive.append({'band':int(band),'channel':int(channel),'window':int(window),
            'start_frame':context['complete_windows'][window]['start_frame'],
            'reference_db':float(rdb[band,channel,window]),'candidate_db':float(cdb[band,channel,window]),
            'ceiling_db':float(ceiling[band,channel,window]),'margin_db':float(inactive_margin[band,channel,window])})
    worst_inactive=sorted(worst_inactive,key=lambda cell:cell['margin_db'],reverse=True)[:20]
    return {'channels':channels,'candidate_band_db':cdb.tolist(),'raw_band_delta_db':delta.tolist(),
            'inactive_ceiling_db':ceiling.tolist(),'inactive_margin_db':inactive_margin.tolist(),
            'active_window':active_window.tolist(),'scored_active_cells':scored.tolist(),'scored_inactive_cells':inactive.tolist(),
            'worst_active_cells':worst,'worst_inactive_cells':worst_inactive,'harmonics':harmonics,
            'broadband_pass':broadband_pass,'designated_grid_harmonic_pass':not any('harmonic' in row['gate'] for row in failures) if h['applicable'] else None,
            'failures':failures,'pass':not failures}

def prepare():
    load()
    assert not (OWN/'prepared-state.json').exists()
    dependencies=[ident(p) for p in EXPECTED]
    dependencies.extend(ident(p) for p in (ROOT/'cohort-v1.json', ROOT/'workers/023/taps16/evaluation/freeze.json',
        ROOT/'workers/015/supplement/freeze.json', ROOT/'workers/021/source-manifest.json'))
    dependencies.extend(ident(inspect.getsourcefile(f)) for f in
        (band_energy_db,harmonic_levels,render_float32,audio_workspace,sha256,write_json,tone,time_axis,stereo,stft))
    write_json(OWN/'prepared-state.json',{'schema':'worker024-light-preparation-v1','worker':'024',
        'state':'LIGHT_PREP_ONLY_WAITING_ROOT_RESUME','driver':ident(__file__),'dependencies':dependencies,
        'objective':'Frozen policy active-window broad-band and designated-grid harmonic preservation for FINAL combined021+023',
        'cases':250,'original95_times_contractions':190,'HF30_times_contractions':60,
        'candidate_build':ident(ROOT/'workers/023/taps16/build.json'),
        'spectral_support_policy':'N=2*round(Fs*.032),hop=round(Fs*.016); default Hann/zero extension; score only exact full supports; nextafter Nyquist edge',
        'activity_policy':'Reference/input only: input RMS>=10^(-50/20) OR reference RMS>=.001 over exact support; band>=max(-80,window maximum-60)',
        'harmonic_regions':'original known steady mode0 [.12,end); HF [.08,.18),[.28,.40); 32 harmonics on source/declared ideal grid; all inapplicable reasons retained',
        'calibration_recipe':'All five sample rates: identity and quiet identity pass; 0.2dB gain and isolated .02FS 0.43Fs spur in [.128,.160) fail composite spectral gate',
        'not_yet_executed':['reference audio reads/STFT/activity freeze','calibration','candidate capture/analysis'],
        'freeze_before_candidate_output':'Activity, harmonic levels/masks, reference hashes, API/driver/source/binary/cohort and calibration outcomes must be written+bound in freeze.json',
        'no_compile_no_render_no_mathheavy':True,'scope_not_assessed':UNASSESSED,
        'python':sys.version,'executable':sys.executable,'numpy':np.__version__,'scipy':scipy.__version__,'toolchain':toolchain()})
    print('024 light prep complete; waiting ROOT RESUME',flush=True)

def calibration():
    rows=[]
    for rate in (8000,44100,48000,96000,192000):
        t=time_axis(rate,round(.32*rate))
        ref=stereo(tone(t,220,.1),tone(t,220,.07))
        context=reference_context(ref,ref,rate,None,{'applicable':False,'reason':'Broadband calibration'})
        spur=np.zeros_like(ref)
        start,stop=round(.128*rate),round(.160*rate)
        spur[start:stop,0]=tone(t,.43*rate,.02)[start:stop]
        for name,candidate,expected in [('identity',ref.copy(),True),('gain_0_2db',(ref*10**(.2/20)).astype(np.float32),False),
                                        ('isolated_new_HF_spur',ref+spur,False)]:
            report=apply_gate(candidate,rate,context)
            rows.append({'rate':rate,'control':name,'expected_pass':expected,'observed_pass':report['pass'],
                         'correct_outcome':report['pass']==expected,'input_sha256':bytes_sha(ref),'candidate_sha256':bytes_sha(candidate),
                         'context':context,'report':report})
        zero=np.zeros_like(ref)
        quiet=reference_context(zero,zero,rate,None,{'applicable':False,'reason':'Quiet identity'})
        report=apply_gate(zero,rate,quiet)
        rows.append({'rate':rate,'control':'quiet_identity','expected_pass':True,'observed_pass':report['pass'],
                     'correct_outcome':report['pass'],'context':quiet,'report':report})
    result={'schema':'worker024-spectral-calibration-v1','pass':all(row['correct_outcome'] for row in rows),'controls':rows,
            'limits':'Broad-band new-content control only; no fine-bin discrimination claim. Harmonic differential threshold .25dB is not expected to reject uniform .2dB by itself.'}
    write_json(OWN/'calibration.json',result)
    return result

def freeze():
    prepared=read(OWN/'prepared-state.json')
    check([prepared['driver'],*prepared['dependencies']])
    assert not (OWN/'freeze.json').exists()
    assert calibration()['pass'], 'Calibration did not discriminate; stop without candidate outputs'
    runner,base=load()
    original=read(ROOT/'workers/023/taps16/evaluation/freeze.json')
    runner.E.check_freeze(original)
    build=runner.check_build(ROOT/'workers/023/taps16/build.json')
    check(read(ROOT/'workers/021/combined-core/implementation-freeze.json')['files'])
    hf=read(ROOT/'workers/015/supplement/freeze.json')
    assert base.manifest()==read(ROOT/'cohort-v1.json')['cases']
    assert runner.S.manifest()==hf['source_only_cases']
    folder=OWN/'reference-context';folder.mkdir(exist_ok=False)
    contexts=[]
    for _,fixture,group,fp,case in cases():
        if group=='original95':
            f=original['supports'][fp+'-'+case.name]
        else: f=hf['supports'][fp+'-'+case.name]
        check([f[k] for k in ('reference_output','reference_stems','reference_diagnostics')])
        source=fixture.source(case)
        assert bytes_sha(source)==f['input_sha256']
        reference=np.fromfile(f['reference_output']['path'],'<f4').reshape(-1,2)
        assert source.shape==reference.shape
        meta=read(f['reference_diagnostics']['path'])
        context=reference_context(source,reference,case.rate,meta,harmonic_plan(case,group))
        report={'group':group,'name':case.name,'fp':fp,'rate':case.rate,'frames':len(reference),
                'controls':case.controls,'scenario':case.scenario,'input_sha256':bytes_sha(source),
                'reference':{k:f[k] for k in ('reference_output','reference_stems','reference_diagnostics')},'context':context}
        path=folder/(group+'-'+fp+'-'+case.name+'.json')
        write_json(path,report);contexts.append(ident(path))
        print('freeze-reference',group,fp,case.name,flush=True)
    write_json(OWN/'freeze.json',{'schema':'worker024-prospective-spectral-freeze-v1','driver':ident(__file__),
        'prepared_state':ident(OWN/'prepared-state.json'),'dependencies':prepared['dependencies'],'calibration':ident(OWN/'calibration.json'),
        'baseline_original_freeze':ident(ROOT/'workers/023/taps16/evaluation/freeze.json'),
        'baseline_hf_freeze':ident(ROOT/'workers/015/supplement/freeze.json'),'candidate_build':ident(ROOT/'workers/023/taps16/build.json'),
        'candidate_build_contents':build,'core_freeze':ident(ROOT/'workers/021/combined-core/implementation-freeze.json'),
        'reference_contexts':contexts,'case_count':len(contexts),'all_reference_activity_and_masks_frozen_before_new_candidate_outputs':True,
        'previous023_candidate_audio':'deleted; fresh same-input outputs justified solely for this previously unassessed metric',
        'offset_samples':0,'fits':'none','candidate_audio':'DSP Lab audio_workspace deleted per case','scope_not_assessed':UNASSESSED})
    assert len(contexts)==250
    print('024 freeze complete; no new candidate outputs accessed',flush=True)

def evaluate():
    frozen=read(OWN/'freeze.json')
    check([frozen['driver'],frozen['prepared_state'],frozen['calibration'],*frozen['dependencies'],*frozen['reference_contexts']])
    runner,_=load()
    runner.check_build(frozen['candidate_build']['path'])
    entries={r['name']:r for r in frozen['candidate_build_contents']['builds']}
    folder=OWN/'cases';folder.mkdir(exist_ok=False)
    contexts={(r['group'],r['fp'],r['name']):r for r in map(lambda item:read(item['path']),frozen['reference_contexts'])}
    summary={'schema':'worker024-spectral-summary-v1','worker':'024','freeze':ident(OWN/'freeze.json'),
        'expected_cases':250,'cases':[],'complete':False,'all_attempts_retained':True,'scope_not_assessed':UNASSESSED}
    for _,fixture,group,fp,case in cases():
        key=group,fp,case.name
        f=contexts[key]
        check(list(f['reference'].values()))
        source=fixture.source(case);assert bytes_sha(source)==f['input_sha256']
        binary=entries[fp]['argv'][-1]
        assert sha256(binary)==entries[fp]['binary_sha256']
        with audio_workspace() as scratch:
            meta=scratch/'capture.json'
            command=[binary,*map(str,case.controls),str(case.rate),str(meta),case.scenario]
            output=render_float32(command,source)
            assert output.shape==source.shape
            report={'schema':'worker024-spectral-case-v1',**{k:f[k] for k in ('group','name','fp','rate','frames','controls','scenario','input_sha256','reference')},
                'reference_context':ident(OWN/'reference-context'/(group+'-'+fp+'-'+case.name+'.json')),
                'command':command,'binary':ident(binary),'candidate_output_sha256':bytes_sha(output),
                'candidate_diagnostics_sha256':sha256(meta),'candidate_stems_sha256':sha256(Path(str(meta)+'.stems.f32')),
                'candidate_diagnostics':read(meta),
                'spectral':apply_gate(output,case.rate,f['context']),'candidate_media_deleted_on_context_exit':True,
                'scope_not_assessed':UNASSESSED}
            report['pass']=report['spectral']['pass']
            reportpath=folder/(group+'-'+fp+'-'+case.name+'.json');write_json(reportpath,report)
        summary['cases'].append({'group':group,'name':case.name,'fp':fp,'pass':report['pass'],
            'failure_count':len(report['spectral']['failures']),'report':ident(reportpath)})
        summary['pass']=all(row['pass'] for row in summary['cases'])
        write_json(OWN/'summary.json',summary)
        print('spectral',group,fp,case.name,'PASS' if report['pass'] else 'FAIL',len(report['spectral']['failures']),flush=True)
    summary['complete']=True
    write_json(OWN/'summary.json',summary)
    check([frozen['driver'],*frozen['dependencies'],*frozen['reference_contexts']])
    runner.check_build(frozen['candidate_build']['path'])
    check(read(frozen['core_freeze']['path'])['files'])
    write_json(OWN/'verification.json',{'summary':ident(OWN/'summary.json'),'freeze':ident(OWN/'freeze.json'),
        'all_frozen_dependencies_unchanged':True,'all_case_reports':summary['cases'],'candidate_audio_remaining':[],
        'jobs_remaining':[]})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('prepare','freeze','evaluate'))
    args=parser.parse_args()
    {'prepare':prepare,'freeze':freeze,'evaluate':evaluate}[args.action]()
if __name__=='__main__':main()
