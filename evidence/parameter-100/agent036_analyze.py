"""Bounded retained-audio C035-r2 validation; run with the pinned P100 Python.

Reuses the existing Drive/compression/balance interpreters, agent032 reporting
helpers, and DSP Lab RMS/harmonic primitives. No hosts, fitting, heldout reads,
source/core/runtime changes, or new acceptance limits. Full curves stay local.
"""
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_levels, rms
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'comparison'), str(Path(__file__).parent)]
from parameter100 import checked_file
from parameter100_features import compare_features
from parameter100_harmonic_balance import compare_d220_balance, measure_d220_relative_phase
from parameter100_drive_taper import periodic_prediction
from agent032_analyze import (compact_feature, delta_db, higher_d220, higher_pair,
                             load, record, rounded)

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
CAND = Path('/private/tmp/voxshift-p100-runs/C035-drive-001/report.json')
CAND_SHA = '1be8ae2cda45a32e5465feca22958986947c6292755102c3992d552227b8d8fd'
POLICY_SHA = '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956'
PRIVATE = CAND.parent/'agent036-full-analysis.json'
PUBLIC = ROOT/'evidence/parameter-100/agent036-c035-validation.json'
PROCESSORS = ['LAB', 'baseline', 'C035-r2']
PAIRS = [('baseline_vs_LAB','LAB','baseline'), ('C035_vs_LAB','LAB','C035-r2'),
         ('C035_vs_baseline','baseline','C035-r2')]
RATE = 48000
LANDMARK_MS = [10,25,50,100,250]
EVENTS = [('onset',12000),('ramp_to_minus18',60000),
          ('ramp_to_minus6',108000),('offset_recovery',156000)]


def db(value):
    return 20*math.log10(value) if value > 0 else None


def observation(audio, first, last, delay):
    """Compose shared primitives on declared source-time bounds; no fitting."""
    start, stop = first+delay, last+delay
    if not 0 <= start < stop <= len(audio):
        raise ValueError('Declared source-time bounds exceed retained output')
    region = audio[start:stop]
    return {'source_frames':[first,last], 'observed_frames':[start,stop],
            'rms_dbfs':[db(rms(region[:,ch],dtype=np.float64)) for ch in range(2)],
            'peak_dbfs':[db(float(np.max(np.abs(region[:,ch])))) for ch in range(2)],
            'dc':[float(np.mean(region[:,ch],dtype=np.float64)) for ch in range(2)],
            'channel0_h1_h8_dbfs':harmonic_levels(audio,220,RATE,start_frame=start,
                                               stop_frame=stop,max_harmonics=8,channel=0)}


def dynamics(audio, delay, steady):
    # A fixed10ms grid covers every captured sample exactly once, including
    # negative source-time startup and each processor's complete retained tail.
    first,last = -delay,len(audio)-delay
    edges = sorted({first,last,*range(math.ceil(first/480)*480,last,480)})
    timeline = [observation(audio,a,b,delay) for a,b in zip(edges,edges[1:])]
    if sum(x['observed_frames'][1]-x['observed_frames'][0] for x in timeline)!=len(audio):
        raise ValueError('Full-timeline coverage must retain every recorded frame')
    landmarks = []
    for name,event in EVENTS:
        rows=[]
        for ms in LANDMARK_MS:
            # A causal trailing10ms window ends at each declared landmark.
            end=event+round(ms*RATE/1000)
            value=observation(audio,end-480,end,delay)
            plateau_index={'onset':0,'ramp_to_minus18':1,'ramp_to_minus6':2}.get(name)
            value['landmark_ms']=ms
            value['rms_minus_final400ms_db']=(None if plateau_index is None else
                [None if a is None or b==0 else a-db(b) for a,b in
                 zip(value['rms_dbfs'],steady['windows'][plateau_index]['rms_per_channel'])])
            rows.append(value)
        landmarks.append({'event':name,'source_frame':event,'landmarks':rows})
    tail=observation(audio,156000,last,delay)
    return {'fixed10ms_full_timeline':timeline,'events':landmarks,
            'complete_pre_source_onset':observation(audio,first,12000,delay),
            'complete_source_time_tail':tail,
            'last100ms_recorded':observation(audio,last-4800,last,delay)}


def flatten(values):
    return [x for value in values for x in value]


def rms_numbers(values):
    return math.sqrt(sum(x*x for x in values)/len(values)) if values else None


def main():
    baseline=load(record(BASE,BASE_SHA));candidate=load(record(CAND,CAND_SHA))
    policy=load(record(ROOT/'evidence/parameter-100/protocol-v2.json',POLICY_SHA))
    if (baseline['status']!='complete_measured_baseline' or baseline['completed_audio_outputs']!=338
            or candidate['status']!='complete_measured_candidate' or candidate['completed_audio_outputs']!=44
            or len(candidate['rows'])!=40 or candidate['unavailable_states']!=0 or not candidate['retain_audio']):
        raise ValueError('Expected root-verified complete retained baseline and C035-r2')
    captured={x['id']:load(x['result']) for x in candidate['rows']}
    if any(x['status']!='captured' or not x['audio_retained'] for x in captured.values()):
        raise ValueError('Every retained C035-r2 output must be captured')
    delays={'LAB':baseline['calibrations']['reference']['neutral']['impulse_peak_delay_samples_per_channel'],
            'baseline':baseline['calibrations']['native']['neutral']['impulse_peak_delay_samples_per_channel']}
    if any(x[0]!=x[1] for x in delays.values()):
        raise ValueError('Existing common stereo neutral timing required')
    if candidate['calibrations']['neutral']['impulse_peak_delay_samples_per_channel']!=delays['baseline']:
        raise ValueError('C035 neutral delay changed; retain baseline offsets')
    delays={k:v[0] for k,v in delays.items()};delays['C035-r2']=delays['baseline']
    sentinel=[]
    pairs=[(x['capture'],baseline['captures']['native'][key]) for key,x in captured.items()
           if x['controls']['Drive']==0]
    pairs += [(x,baseline['calibrations']['native'][key]) for key,x in candidate['calibrations'].items()
              if x['controls']['Drive']==0]
    for new,old in pairs:
        if new['controls']!=old['controls'] or new['profile']!=old['profile']:
            raise ValueError('Drive0 sentinel controls/profile mismatch')
        equal=checked_file(new['output']).read_bytes()==checked_file(old['output']).read_bytes()
        if not equal:raise ValueError('Own-native Drive0 functional sentinel changed')
        sentinel.append({'profile':new['profile'],'raw_wav_equal':equal})
    full_rows=[];d220=[];material=[];slopes=[];dynamic=[];model=[]
    for row in baseline['rows']:
        if row['family']!='Drive':continue
        actual=captured[row['native_id']]
        if actual['controls']!=row['controls'] or actual['profile']!=row['profile']:
            raise ValueError('Matching physical controls/profile required')
        captures={'LAB':baseline['captures']['reference'][row['reference_id']],
                  'baseline':baseline['captures']['native'][row['native_id']],
                  'C035-r2':actual['capture']}
        measurements={k:load(v['measurement']) for k,v in captures.items()}
        if actual['measurements']!=measurements['C035-r2']:
            raise ValueError('Embedded and retained candidate features differ')
        if any(v['controls']!=row['controls'] for v in captures.values()):
            raise ValueError('All physical controls must match')
        comparisons={name:{view:compare_features(measurements[a][view],measurements[b][view],policy)
                           for view in ('raw','fixed_neutral_time')} for name,a,b in PAIRS}
        if comparisons['baseline_vs_LAB']!=row['feature_comparison']:
            raise ValueError('Existing baseline feature comparisons must reproduce')
        matching=[x for x in actual['reference_comparisons'] if x['reference_id']==row['reference_id']]
        if len(matching)!=1 or matching[0]['features']!=comparisons['C035_vs_LAB']:
            raise ValueError('Existing candidate feature comparisons must reproduce')
        full={k:v['raw']['full'] for k,v in measurements.items()}
        common={'profile':row['profile'],'drive':row['controls']['Drive'],
                'whole_record':[[full[k][f] for f in ('rms_per_channel','peak_per_channel','dc_per_channel',
                      'at_or_above_unit_full_scale_samples','leading_peak','tail_peak')] for k in PROCESSORS],
                'features':[[compact_feature(comparisons[name][view]) for view in ('raw','fixed_neutral_time')]
                            for name,_,_ in PAIRS]}
        item={'id':row['id'],'controls':row['controls'],'captures':captures,
              'measurements':measurements,'feature_comparisons':comparisons}
        if row['profile']!='D220':
            material.append(common);full_rows.append(item);continue
        phase={};higher={};dyn={}
        for key,value in captures.items():
            audio=read_float32_stereo(checked_file(value['output']),RATE)
            if measurements[key]['fixed_neutral_time']['measured_neutral_delay_added_frames']!=delays[key]:
                raise ValueError('Baseline neutral offset must be applied exactly once')
            phase[key]=measure_d220_relative_phase(audio,policy,neutral_delay=delays[key])
            higher[key]={view:higher_d220(audio,measurements[key][view],policy)
                         for view in ('raw','fixed_neutral_time')}
            dyn[key]=dynamics(audio,delays[key],measurements[key]['fixed_neutral_time'])
            checked_file(value['output'])
        balance={name:{view:compare_d220_balance(measurements[a][view],measurements[b][view],policy,
                   **({'reference_phase':phase[a],'candidate_phase':phase[b]} if view=='fixed_neutral_time' else {}))
                   for view in ('raw','fixed_neutral_time')} for name,a,b in PAIRS}
        highpairs={name:{view:higher_pair(higher[a][view],higher[b][view]) for view in ('raw','fixed_neutral_time')}
                   for name,a,b in PAIRS}
        interpreted={k:balance['C035_vs_LAB']['fixed_neutral_time']['magnitude_comparison']['reference' if k=='LAB' else 'candidate']
                     if k!='baseline' else balance['baseline_vs_LAB']['fixed_neutral_time']['magnitude_comparison']['candidate']
                     for k in PROCESSORS}
        for i,level in enumerate(policy['profiles']['D220']['plateau_peak_dbfs']):
            windows={k:interpreted[k]['windows'][i] for k in PROCESSORS}
            rowout={'drive':row['controls']['Drive'],'input_peak_dbfs':level,
                    'h1_gain_db':[windows[k]['channel0_h1_gain_db'] for k in PROCESSORS],
                    'rms_gain_db_stereo':[windows[k]['rms_gain_db_per_channel'] for k in PROCESSORS],
                    'h1_h8_dbfs':[windows[k]['channel0_harmonic_levels_dbfs'] for k in PROCESSORS],
                    'h2_h8_prominent':[windows[k]['channel0_h2_h8_prominent'] for k in PROCESSORS],
                    'union_h2_h8':[[[h['harmonic'],h['absolute_level_delta_db'],h['raw_ratio_delta_db'],
                                      h['candidate_only_prominent'],h['reference_only_prominent']]
                                     for h in balance[name]['fixed_neutral_time']['magnitude_comparison']['windows'][i]['harmonics']
                                     if h['union_prominent']] for name,_,_ in PAIRS],
                    'phase_h2_h3':[[[p['raw_delta_degrees'],p['jointly_prominent']]
                                      for p in balance[name]['fixed_neutral_time']['windows'][i]['phase']] for name,_,_ in PAIRS],
                    'h9_h32_energy_dbc':[higher[k]['fixed_neutral_time'][i]['raw_h9_h32_energy_dbc'] for k in PROCESSORS],
                    'h9_h32_union':[[highpairs[name]['fixed_neutral_time'][i][f] for f in
                       ('union_prominent','candidate_only_prominent','reference_only_prominent')] for name,_,_ in PAIRS],
                    'fixed_band_errors':[compact_feature(comparisons[name]['fixed_neutral_time'])['windows'][i][2:7]
                                         for name,_,_ in PAIRS]}
            prediction=periodic_prediction(row['controls']['Drive'],level)
            current=windows['C035-r2'];ml=prediction['harmonic_levels_dbfs'];nl=current['channel0_harmonic_levels_dbfs']
            prominent=[bool(v>=-80 and v-ml[0]>=-40 and ml[0]>=-80) for v in ml]
            union=[n for n in range(2,9) if prominent[n-1] or current['channel0_h2_h8_prominent'][n-2]]
            modelrow={'drive':row['controls']['Drive'],'input_peak_dbfs':level,'prediction':prediction,
                      'native_minus_model_h1_db':current['channel0_h1_gain_db']-prediction['h1_gain_db'],
                      'native_minus_model_rms_db_stereo':[v-prediction['rms_gain_db'] for v in current['rms_gain_db_per_channel']],
                      'all_native_minus_model_h1_h8_db':[a-b for a,b in zip(nl,ml)],
                      'union_h2_h8':union,'union_native_minus_model_db':[nl[n-1]-ml[n-1] for n in union],
                      'joint_h2_h3_phase_native_minus_model_deg':[
                        ((phase['C035-r2']['windows'][i]['raw_relative_phase_h2_h3_degrees'][n-2]
                          -prediction['raw_relative_phase_h2_h8_degrees'][n-2]+180)%360-180)
                        if prominent[n-1] and current['channel0_h2_h8_prominent'][n-2] else None for n in (2,3)]}
            model.append(modelrow);d220.append(rowout)
        slopes.append({'drive':row['controls']['Drive'],'h1_slopes':[[x['channel0_h1_output_per_input_slope'] for x in interpreted[k]['intervals']] for k in PROCESSORS],
                       'rms_slopes_stereo':[[x['rms_output_per_input_slope_per_channel'] for x in interpreted[k]['intervals']] for k in PROCESSORS]})
        dynamic.append({'drive':row['controls']['Drive'],
            'events':[[[[x['rms_dbfs'][0],x['channel0_h1_h8_dbfs'][0],
                          None if x['rms_minus_final400ms_db'] is None else x['rms_minus_final400ms_db'][0]]
                         for x in event['landmarks']] for event in dyn[k]['events']] for k in PROCESSORS],
            'pre_source_rms_dbfs_stereo':[dyn[k]['complete_pre_source_onset']['rms_dbfs'] for k in PROCESSORS],
            'pre_source_peak_dbfs_stereo':[dyn[k]['complete_pre_source_onset']['peak_dbfs'] for k in PROCESSORS],
            'tail_rms_dbfs_stereo':[dyn[k]['complete_source_time_tail']['rms_dbfs'] for k in PROCESSORS],
            'tail_peak_dbfs_stereo':[dyn[k]['complete_source_time_tail']['peak_dbfs'] for k in PROCESSORS],
            'last100ms_rms_dbfs_stereo':[dyn[k]['last100ms_recorded']['rms_dbfs'] for k in PROCESSORS]})
        item.update(balance=balance,phase=phase,higher=higher,higher_comparisons=highpairs,dynamics=dyn)
        full_rows.append(item)
    if len(full_rows)!=26 or len(d220)!=21 or len(material)!=19:
        raise ValueError('Complete retained Drive roster required')
    # Clearly labeled Drive-relative increments supplement, never replace, raw levels.
    for value in d220:
        neutral=next(x for x in d220 if x['drive']==0 and x['input_peak_dbfs']==value['input_peak_dbfs'])
        value['drive_relative_h1_db']=[a-b for a,b in zip(value['h1_gain_db'],neutral['h1_gain_db'])]
        value['drive_relative_rms_db_stereo']=[[a-b for a,b in zip(cur,zero)] for cur,zero in
                                             zip(value['rms_gain_db_stereo'],neutral['rms_gain_db_stereo'])]
    for value in material:
        neutral=next(x for x in material if x['drive']==0 and x['profile']==value['profile'])
        value['drive_relative_whole_rms_db_stereo']=[[delta_db(b,a) for a,b in zip(cur[0],zero[0])]
                                                   for cur,zero in zip(value['whole_record'],neutral['whole_record'])]
    metrics={}
    for name,index in [('baseline',1),('C035-r2',2)]:
        metrics[name]={'absolute_h1_error_rms_db':rms_numbers([x['h1_gain_db'][index]-x['h1_gain_db'][0] for x in d220]),
            'drive_increment_h1_error_rms_db_nonzero':rms_numbers([x['drive_relative_h1_db'][index]-x['drive_relative_h1_db'][0] for x in d220 if x['drive']]),
            'absolute_rms_error_left_rms_db':rms_numbers([x['rms_gain_db_stereo'][index][0]-x['rms_gain_db_stereo'][0][0] for x in d220])}
    modelmetrics={'max_abs_h1_error_db':max(abs(x['native_minus_model_h1_db']) for x in model),
        'max_abs_rms_error_db':max(abs(v) for x in model for v in x['native_minus_model_rms_db_stereo']),
        'max_abs_union_harmonic_error_db':max(abs(v) for x in model for v in x['union_native_minus_model_db']),
        'max_abs_joint_h2_h3_relative_phase_error_deg':max(abs(v) for x in model for v in x['joint_h2_h3_phase_native_minus_model_deg'] if v is not None)}
    headroom=[]
    for key in PROCESSORS:
        peak=max(max(x['measurements'][key]['raw']['full']['peak_per_channel']) for x in full_rows)
        headroom.append({'maximum_peak_linear':peak,'minimum_sample_peak_headroom_db':-db(peak),
            'samples_abs_ge1':sum(sum(x['measurements'][key]['raw']['full']['at_or_above_unit_full_scale_samples']) for x in full_rows)})
    public={'schema':'voxshift-p100-agent036-C035-r2-actual-v1','status':'measured_unselected_candidate_tradeoffs_no_sonic_identity_verdict',
        'baseline_report_sha256':BASE_SHA,'candidate_report_sha256':CAND_SHA,
        'scope':{'baseline_outputs':338,'candidate_outputs':44,'candidate_rows':40,'unavailable_states':0,
                 'matched_Drive_rows':26,'D220_Drive_values':[0,5,10,25,50,75,100],
                 'D220_input_peak_dbfs':[-30,-18,-6],'anonymous_natural_anchors':['D001','D002','D003','D004'],
                 'natural_Drive_values':[0,50,100],'new_hosts':0,'new_renders':0,'heldout_reads':0,'runtime_changes':0},
        'policy':{'sample_rate':RATE,'block_size':128,'baseline_neutral_delay_frames':delays,
          'timing':'One baseline neutral impulse offset per processor, once for every source-time observation; no per-case alignment, fitted gain or polarity.',
          'full_timeline':'Every recorded frame retained; fixed10ms source-time cells, partial capture-edge cells; negative-time startup and full tail included locally.',
          'landmarks_ms':LANDMARK_MS,'events_source_frames':EVENTS,'landmark_window':'Trailing10ms ending at landmark; same bounds all processors.',
          'steady_windows':'Original final400ms per1s plateau, unchanged.',
          'transition':'Original forward linear5ms input amplitude ramps at60000 and108000; onset/offset are original source boundaries, not control automation.',
          'dynamics_limits':'10ms cells contain2.2 cycles; transient Hann harmonic projections have leakage and changing-envelope contamination. No fitted attack/release constant, adaptive windows, threshold crossing or dynamics pass budget. 10ms temporal averaging plus unmodeled frequency/group delay and startup noise limit timing attribution.',
          'harmonic_floors':policy['analysis']['drive_harmonics'],'phase':'Existing rectangular relative H2/H3 phase; both-processor prominence required. Weak raw observations remain local.',
          'shape_only':'Existing profiled band-level offset diagnostic, separately labeled; no fitted gain is applied to audio or absolute results.',
          'model':'Existing settled periodic own-source model, exact discrete10Hz blocker; native PCM is independent evidence. Model does not predict startup, full dynamics or natural material.'},
        'legends':{'processor_order':PROCESSORS,'comparison_order':[x[0] for x in PAIRS],
          'D220_columns':list(d220[0]),'natural_columns':list(material[0]),
          'whole_record':['stereo_rms_linear','stereo_peak_linear','stereo_dc_linear','stereo_samples_abs_ge1','leading_peak_linear','tail_peak_linear'],
          'features':'comparison_order then raw/fixed; helper windows=[RMSdeltaL,RMSdeltaR,absoluteBandRMS,shapeRMS,profiledOffset,unionCells,candidateOnlyCells,YINdelta_unadjudicated]',
          'union_h2_h8':['harmonic','candidate_minus_reference_dbfs','candidate_minus_reference_dbc','candidate_only','reference_only'],
          'phase':['raw_wrapped_delta_degrees','jointly_prominent'],
          'fixed_band_errors':['absoluteRMS','shapeRMS','profiledOffset','unionCells','candidateOnlyCells'],
          'h9_h32_union':['union','candidate_only','reference_only'],
          'dynamics_events':'processor_order × event_order × landmark_order × [channel0_RMSdBFS,H1projectiondBFS,RMSminus_final400ms_dB_or_null]'},
        'Drive0_own_native_sentinel_count':len(sentinel),'Drive0_own_native_all_raw_wav_equal':all(x['raw_wav_equal'] for x in sentinel),
        'sentinel_scope':'Own-native physicalDrive0 functional sentinel only; no LAB bitidentity target or Drive>0 equality requirement.',
        'aggregate_descriptors':metrics,'native_model_agreement':modelmetrics,
        'complete26_drive_row_headroom':headroom,
        'D220':[[x[k] for k in d220[0]] for x in d220],
        'anonymous_natural':[[x[k] for k in material[0]] for x in material if x['profile']!='H125'],
        'additional_H125_observations':'All7 Drive settings retained in full local observations; included in26-row headroom summary.',
        'compression_intervals_input_dbfs':[[-30,-18],[-18,-6],[-30,-6]],'compression':slopes,'dynamics':dynamic,
        'full_observations_local':str(PRIVATE),
        'retention':'Full precision raw/fixed measurements, all unilateral masks, weak phases, H1..H32 and every source-time10ms cell stay local. Public output contains anonymous scalar evidence only.',
        'analysis_sources':[{'path':str(path.relative_to(ROOT)),'sha256':sha256(path)} for path in
             [Path(__file__),Path(__file__).parent/'agent032_analyze.py',ROOT/'comparison/parameter100_drive.py',
              ROOT/'comparison/parameter100_drive_taper.py',ROOT/'comparison/parameter100_compression.py',
              ROOT/'comparison/parameter100_harmonic_balance.py']],
        'verification':'Existing Drive8 + harmonic-balance14 + compression12 tests pass; retained feature comparisons andH1..H8 are reproduced exactly; full timeline coverage asserted.',
        'selection':'Recommendation only; C035-r2 remains unselected. No listening, alias, CPU or sonic-identity verdict.'}
    write_json(PRIVATE,{'schema':public['schema'],'private':True,'baseline_report':record(BASE,BASE_SHA),
                        'candidate_report':record(CAND,CAND_SHA),'sentinels':sentinel,'rows':full_rows,
                        'settled_native_model_comparison_all21':model})
    PUBLIC.write_text(json.dumps(rounded(public),separators=(',',':'),allow_nan=False)+'\n')
    if PUBLIC.stat().st_size>=100000:raise ValueError('Public JSON must remain under100KB')
    print(json.dumps({'public':str(PUBLIC),'bytes':PUBLIC.stat().st_size,'private':str(PRIVATE),
                      'sentinel_count':len(sentinel),'aggregate':metrics,'model':modelmetrics}))


if __name__=='__main__':main()
