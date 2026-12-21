#!/usr/bin/env python3
"""Retained Mode1 BURST and anonymous-input detector-coverage audit."""
from collections import Counter
import argparse
import gzip
import io
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import db, rms
from dsp_lab.pitch import yin_f0
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_features as features
import parameter100_pitch_family as families

DATA = Path('/private/tmp/voxshift-p100-runs/agent045-quantize-boundaries-002')
EVIDENCE = ROOT/'evidence/parameter-100'
REPORT_SHA = '22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2'
PLAN_SHA = '7e7d9b0b45b50ba17e04c52ae5a2f3911faf140ae6adf8a42d73ff90fac8b0dd'
FIELDS = ('voiced','reason','frequency_hz','period_samples','rms','confidence','candidates')
VIEWS = [('source','source',0),('raw_native','native',0),('raw_reference','reference',0),
         ('fixed_native','native',2048),('fixed_reference','reference',2419)]


def distribution(values):
    return ({'count':len(values),'min':min(values),'median':float(np.median(values)),
             'p95':float(np.percentile(values,95)),'max':max(values)} if values else {'count':0})


def level(audio, start=0, stop=None):
    stop = len(audio) if stop is None else stop
    segment = audio[start:stop]
    values = [rms(segment[:,c],dtype=np.float64) for c in range(2)]
    nonzero = np.flatnonzero(np.any(segment != 0,axis=1))
    return {'observed_frames':[start,stop], 'frames':len(segment),
        'rms_per_channel':values,'rms_dbfs_per_channel':[db(v) for v in values],
        'peak_per_channel':np.max(np.abs(segment),axis=0).astype(float).tolist(),
        'dc_per_channel':np.mean(segment.astype(float),axis=0).tolist(),
        'nonzero_samples_per_channel':np.count_nonzero(segment,axis=0).astype(int).tolist(),
        'first_nonzero_frame':int(nonzero[0]+start) if len(nonzero) else None,
        'last_nonzero_frame':int(nonzero[-1]+start) if len(nonzero) else None}


def coverage(rows):
    return {'window_count':len(rows),'voiced_count':sum(r['voiced'] for r in rows),
        'reason_counts':dict(Counter(r['reason'] for r in rows)),
        'unvoiced_indices':[r['index'] for r in rows if not r['voiced']],
        'candidate_count_distribution':distribution([len(r['candidates']) for r in rows]),
        'multiple_candidate_window_count':sum(len(r['candidates'])>1 for r in rows),
        'rms_linear_distribution':distribution([r['rms'] for r in rows]),
        'scope':'Core detector coverage only; voiced and first YIN period do not adjudicate a fundamental.'}


def compact_for_publication(detailed, diagnostics):
    import copy
    result=copy.deepcopy(detailed)
    result['schema']='voxshift-p100-agent049-voicing-whitelist-v1'
    result['analysis_source_sha256']=sha256(__file__)
    result['coverage_missingness_policy']='All96 source-body windows retained in local curves; unvoiced indices and every alternative remain local. Counts are detector coverage, not pitch correctness.'
    def trim(value):
        if isinstance(value,dict):
            if 'window_count' in value and 'voiced_count' in value:
                for k in ('scope','unvoiced_indices','rms_linear_distribution'):
                    value.pop(k,None)
            if 'rms_dbfs_per_channel' in value and 'nonzero_samples_per_channel' in value:
                for k in ('rms_per_channel','dc_per_channel','nonzero_samples_per_channel','source_time_frames'):
                    value.pop(k,None)
            for item in value.values(): trim(item)
        elif isinstance(value,list):
            for item in value: trim(item)
    trim(result)
    for classes in result['burst']['detector_coverage_by_window_class'].values():
        for row in classes.values():
            row.pop('candidate_count_distribution',None)
            row.pop('multiple_candidate_window_count',None)
    for rows in result['burst']['detector_onset_observation_envelopes'].values():
        for row in rows:
            row.pop('candidate_count_distribution',None)
            row.pop('multiple_candidate_window_count',None)
    for profile,target in [('BURST',result['burst']),*list(result['natural'].items())]:
        observations=diagnostics['coverage_observations'][profile]
        source=observations['source']; tables={}
        for name in ('raw_native','raw_reference','fixed_native','fixed_reference'):
            output=observations[name]
            tables[name]={
                'source_voiced_output_voiced':sum(a['voiced'] and b['voiced'] for a,b in zip(source,output)),
                'source_voiced_output_unvoiced':sum(a['voiced'] and not b['voiced'] for a,b in zip(source,output)),
                'source_unvoiced_output_voiced':sum(not a['voiced'] and b['voiced'] for a,b in zip(source,output)),
                'source_unvoiced_output_unvoiced':sum(not a['voiced'] and not b['voiced'] for a,b in zip(source,output))}
        target['source_output_core_voicing_cross_tabulation']=tables
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=EVIDENCE/'agent049-voicing-scalars.json')
    parser.add_argument('--private-output',type=Path,default=DATA/'agent049-full-voicing-diagnostics.json.gz')
    parser.add_argument('--detail-output',type=Path,default=DATA/'agent049-detail-summary.json')
    args=parser.parse_args()
    for path in (args.output,args.private_output,args.detail_output):
        if path.exists(): raise FileExistsError(path)
    method_path=EVIDENCE/'agent049-voicing-method.json'
    method=core.read(method_path)
    report=core.read(core.checked_file({'path':str(DATA/'report.json'),'sha256':REPORT_SHA}))
    plan=core.read(core.checked_file({'path':str(DATA/'plan.json'),'sha256':PLAN_SHA}))
    if (report['completed_audio_outputs']!=26 or report['unavailable_states']!=0
        or report['plan_sha256']!=PLAN_SHA or report['status']!='complete_measured_baseline'
        or report['execution_backend']!='normal_licensed_interfaces' or not report['source_runtime_inputs_unchanged']):
        raise ValueError('Require exact retained complete normal licensed dataset')
    verified=[]
    def checked(record):
        path=core.checked_file(record); verified.append(record); return path
    for record in [plan['protocol'],plan['preparation_source'],*plan['source_records'],*plan['analysis_source_records']]: checked(record)
    if plan['protocol']['sha256']!=method['protocol_sha256']: raise ValueError('Protocol binding differs')
    original=[]
    for item in report['inputs'].values(): checked(item); original.append(item)
    for kind in ('captures','calibrations'):
        for bank in report[kind].values():
            for capture in bank.values():
                if capture['status']!='captured' or not capture['audio_retained']: raise ValueError('Missing retained output')
                keys=['output','manifest','host_manifest','config']+(['measurement'] if kind=='captures' else [])
                for key in keys: checked(capture[key]); original.append(capture[key])
    if len(original)!=132: raise ValueError('Capture/input record count differs')
    policy=plan['policy']; rate=policy['sample_rate']; yin=policy['analysis']['yin']
    windows=policy['quantize_boundary_measurement_policy']['dynamic_frame_schedule']['source_time_frames']
    if windows!=[[12000+960*j,16096+960*j] for j in range(96)]: raise ValueError('Window schedule differs')
    if families.POLICY!=policy['quantize_boundary_measurement_policy']['family_policy']: raise ValueError('Family policy differs')
    on=policy['quantize_boundary_measurement_policy']['BURST_schedule']['on_source_frames']
    off=policy['quantize_boundary_measurement_policy']['BURST_schedule']['off_source_frames']
    late=[[b-9840,b-240] for a,b in on]
    if late!=method['BURST_static_family_windows']: raise ValueError('Declared late windows differ')
    expected={'Output':0.,'Pitch':0.,'Formant':0.,'Link':0,'Mode':1,'Drive':0.,'Mix':100.,'Bypass':0}
    delays={}
    silence={}
    for proc,delay in [('native',2048),('reference',2419)]:
        cal=report['calibrations'][proc]['neutral']
        if cal['impulse_peak_delay_samples_per_channel']!=[delay,delay]: raise ValueError('Neutral delay differs')
        delays[proc]={'neutral_delay_per_channel':cal['impulse_peak_delay_samples_per_channel'],
                     'reported_latency_samples':cal['reported_latency_samples']}
        silence[proc]=read_float32_stereo(checked(report['captures'][proc]['SILENCE']['output']),rate)
    diagnostics={'private':True,'capture_report_sha256':REPORT_SHA,'method_sha256':sha256(method_path),
                 'coverage_observations':{},'burst':{},'original_archive_inventory':original}
    summary={'schema':'voxshift-p100-agent049-voicing-scalars-v1',
        'status':'verified_retained_actual_audio_no_new_render', 'capture_report_sha256':REPORT_SHA,
        'plan_sha256':PLAN_SHA,'method_sha256':sha256(method_path),'analysis_source_sha256':sha256(__file__),
        'native_binary_sha256':plan['native_binary']['sha256'],'capture_and_input_records_directly_verified':len(original),
        'calibration':delays,'burst':{},'natural':{},'no_new_host_loads':True,
        'interpretation_limits':method['reacquisition']+' '+method['natural_scope']}
    for profile in ['BURST','D001','D002','D003','D004']:
        row=next(r for r in report['rows'] if r['profile']==profile)
        if row['controls']!=expected: raise ValueError('Controls differ')
        audio={'source':read_float32_stereo(checked(report['inputs'][profile]),rate)}
        measured={}
        for proc in ['native','reference']:
            capture=report['captures'][proc][row[proc+'_id']]
            if capture['controls']!=expected or not capture['independent_second_read_and_feature_recomputation']:
                raise ValueError('Capture controls/core verification differs')
            audio[proc]=read_float32_stereo(checked(capture['output']),rate)
            measured[proc]=core.read(checked(capture['measurement']))
        observations={}; counts={}
        for name,proc,offset in VIEWS:
            entries=[]
            retained=None
            if profile!='BURST' and proc!='source':
                retained=measured[proc]['fixed_neutral_time' if offset else 'raw']['pitch_frames']
            for index,(a,b) in enumerate(windows):
                observed=yin_f0(audio[proc],rate,fmin=yin['fmin_hz'],fmax=yin['fmax_hz'],threshold=yin['threshold'],
                    rms_floor=yin['rms_floor'],start_frame=a+offset,stop_frame=b+offset,channel=0)
                if retained is not None:
                    if retained[index]['source_time_frames']!=[a,b] or any(retained[index]['observation'][k]!=observed[k] for k in FIELDS):
                        raise ValueError('Retained natural core observation differs from fresh DSP Lab YIN')
                entries.append({'index':index,'source_time_frames':[a,b],'observed_frames':[a+offset,b+offset],**observed})
            observations[name]=entries; counts[name]=coverage(entries)
        diagnostics['coverage_observations'][profile]=observations
        body_levels={name:level(audio[proc],12000+offset,108000+offset) for name,proc,offset in VIEWS}
        if profile!='BURST':
            summary['natural'][profile]={'core_detector_coverage':counts,'source_body_levels':body_levels,
                'source_and_outputs_preserved_without_gain_changes':True}
            print(json.dumps({'completed':profile,'voiced_counts':{k:v['voiced_count'] for k,v in counts.items()}}),flush=True)
            continue
        segments=[('preroll',[0,12000])]+[(f'on{i+1}',v) for i,v in enumerate(on)]+[(f'off{i+1}',v) for i,v in enumerate(off)]+[('tail',[108000,156000])]
        segment_levels={}; classifications={}; reacquisition={}; static={}; startup={}
        diagnostics['burst']['level_curves_10ms']={}
        for name,proc,offset in VIEWS:
            segment_levels[name]={}
            for label,(a,b) in segments:
                aa,bb=a+offset,min(b+offset,len(audio[proc]))
                value=level(audio[proc],aa,bb)
                value.update(source_time_frames=[a,b],unavailable_suffix_frames=max(0,b+offset-len(audio[proc])))
                segment_levels[name][label]=value
            diagnostics['burst']['level_curves_10ms'][name]=[
                {'source_coordinate_frames':[a-offset,min(a+480,len(audio[proc]))-offset],**level(audio[proc],a,min(a+480,len(audio[proc])))}
                for a in range(0,len(audio[proc]),480)]
            classification={}; acquisition=[]
            for label,intervals in [('wholly_on',on),('wholly_off',off)]:
                selected=[r for r in observations[name] if any(a<=r['source_time_frames'][0] and r['source_time_frames'][1]<=b for a,b in intervals)]
                classification[label]=coverage(selected)
            classified={r['index'] for r in observations[name] if any(a<=r['source_time_frames'][0] and r['source_time_frames'][1]<=b for a,b in on+off)}
            classification['transition']=coverage([r for r in observations[name] if r['index'] not in classified])
            for index,(a,b) in enumerate(on):
                selected=[r for r in observations[name] if a<=r['source_time_frames'][0] and r['source_time_frames'][1]<=b]
                voiced=[r for r in selected if r['voiced']]
                acquisition.append({'burst_index':index,'source_on_frames':[a,b],**coverage(selected),
                    'first_voiced_observation_envelope_from_onset_ms':[(v-a)/48 for v in voiced[0]['source_time_frames']] if voiced else None,
                    'first_voiced_index':voiced[0]['index'] if voiced else None,
                    'first_wholly_on_index':selected[0]['index'] if selected else None})
            classifications[name]=classification; reacquisition[name]=acquisition
            independent=[]
            for index,(a,b) in enumerate(late):
                observation=features._pitch_observation(audio[proc],a+offset,b+offset,policy)
                family=families.measure_pitch_family(audio[proc],rate,pitch_observation=observation,start_frame=a+offset,stop_frame=b+offset,channel=0)
                independent.append(family)
            diagnostics['burst'].setdefault('static_families',{})[name]=independent
            static[name]=[{'index':i,'source_time_frames':late[i],'status':f['status'],
                'fundamental_hz':f['adjudicated_fundamental_hz'],
                'supported_primitive_family_candidates_hz':f['supported_primitive_family_candidates_hz'],
                'yin_candidate_count':len(f['yin_observation']['candidates'])} for i,f in enumerate(independent)]
        # Independent observed-family decisions above precede all known-pitch witnesses.
        target=440*2**((47-69)/12)
        for name,rows in static.items():
            for item in rows:
                hz=item['fundamental_hz']
                item['separate_nominal_witness_error_cents']=1200*math.log2(hz/target) if hz else None
        for proc in ['native','reference']:
            startup[proc]={'mode1_preroll':level(audio[proc],0,12000),'default_mode0_silence_preroll':level(silence[proc],0,12000),
                'raw_preroll_bit_identical':bool(np.array_equal(audio[proc][:12000],silence[proc][:12000])),
                'raw_preroll_max_absolute_difference':float(np.max(np.abs(audio[proc][:12000]-silence[proc][:12000]))),
                'scope':'Descriptive identity comparison only; Mode0 SILENCE may have different startup; no subtraction/additive-noise assumption.'}
        summary['burst']={'core_detector_coverage':counts,'source_scheduled_segment_levels':segment_levels,
            'detector_coverage_by_window_class':classifications,'detector_onset_observation_envelopes':reacquisition,
            'source_scheduled_late_static_families':static,'separate_known_input_witness':{'source_f0_hz':125,'nearest_A440_midi':47,'nearest_A440_hz':target},
            'raw_startup_identity_against_default_mode0_silence':startup,
            'full_raw_levels':{proc:level(a) for proc,a in audio.items()},
            'reference_fidelity_scope':'Raw/fixed native/reference levels and independent static families are descriptive; no fidelity threshold or gap-pitch pass.'}
        print(json.dumps({'completed':profile,'late_family_statuses':{k:[v['status'] for v in vals] for k,vals in static.items()}}),flush=True)
    with args.private_output.open('xb') as destination:
        with gzip.GzipFile(filename='',mode='wb',fileobj=destination,mtime=0) as zipped:
            with io.TextIOWrapper(zipped,encoding='utf-8') as stream:
                json.dump(diagnostics,stream,sort_keys=True,separators=(',',':'),allow_nan=False)
    # Publish an aggregate inventory digest without individual anonymous PCM identities.
    import hashlib
    summary['original_archive_inventory_sha256']=hashlib.sha256(json.dumps(original,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    summary['full_local_diagnostics_sha256']=sha256(args.private_output)
    summary['full_local_diagnostics_bytes']=args.private_output.stat().st_size
    write_json(args.detail_output,summary)
    published=compact_for_publication(summary,diagnostics)
    published['full_local_detail_summary_sha256']=sha256(args.detail_output)
    write_json(args.output,published)
    print(json.dumps({'summary_path':str(args.output),'summary_sha256':sha256(args.output),
        'summary_bytes':args.output.stat().st_size,'full_local_diagnostics_sha256':sha256(args.private_output)}),flush=True)


if __name__=='__main__': main()
