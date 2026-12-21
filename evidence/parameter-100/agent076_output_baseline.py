"""Bounded retained-native Output audit; no host, render, fit or DSP change.

Run using the pinned DSP Lab interpreter. Full curves/identity records remain
local; compact public evidence contains anonymous development labels only.
"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_output import measure_output_gain, interpret_output_measurements, output_gain

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
FULL = Path('/private/tmp/voxshift-agent076-output-full.json')
PUBLIC = ROOT / 'evidence/parameter-100/agent076-output-baseline.json'
PIN = '63643e8aa908042e96864ad5cbc1815e4a34211c'
SOURCES = ('comparison/parameter100_output.py', 'docs/PARAMETER100_OUTPUT_API.md',
           'tests/test_parameter100_output.py', 'comparison/parameter100.py',
           'comparison/parameter100_features.py', 'evidence/parameter-100/protocol-v2.json',
           'plugins/VoxShift/src/VoxShift.cpp', 'plugins/VoxShift/src/VoiceEngine.h',
           'plugins/VoxShift/scripts/verify_audio.py',
           'evidence/parameter-100/agent011-production-functional.json',
           'evidence/parameter-100/agent076_output_baseline.py')


def checked(record):
    path = Path(record['path'])
    if sha256(path) != record['sha256']:
        raise ValueError('Pinned retained artifact identity mismatch')
    return path


def load(record):
    return json.loads(checked(record).read_text())


def packed(values):
    stream = io.StringIO()
    csv.writer(stream, lineterminator='').writerow(
        '' if v is None else format(v, '.9g') if isinstance(v, float) else int(v)
        if isinstance(v, bool) else v for v in values)
    return stream.getvalue()


def stereo(zero, actual, amount, bounds):
    """Direct stereo and mid/side descriptors against declared law; no fit."""
    start, stop = bounds
    a = zero[start:stop].astype(np.float64)
    b = actual[start:stop].astype(np.float64)
    expected = a * output_gain(amount)
    error = b - expected
    a_rms, b_rms, e_rms, r_rms = [rms(x, dtype=np.float64) for x in (a,b,expected,error)]
    gain_db = db(b_rms / a_rms) if a_rms and b_rms else None
    result = {'rms_gain_db': gain_db,
              'rms_gain_error_db': gain_db - amount if gain_db is not None else None,
              'residual_rms_linear': r_rms,
              'residual_peak_linear': float(np.max(np.abs(error))),
              'residual_relative_to_expected_rms_db': db(r_rms/e_rms) if r_rms and e_rms else None,
              'actual_peak_linear': float(np.max(np.abs(b))),
              'actual_samples_abs_above_one': int(np.count_nonzero(np.abs(b)>1)),
              'actual_dc_per_channel': np.mean(b,axis=0).tolist(),
              'actual_left_right_max_difference': float(np.max(np.abs(b[:,0]-b[:,1]))),
              'mid_side_residual_rms_linear': [rms((error[:,0]+s*error[:,1])/2,dtype=np.float64) for s in (1,-1)]}
    channel_gains = [db(rms(b[:,c],dtype=np.float64)/rms(a[:,c],dtype=np.float64))
                     if rms(a[:,c],dtype=np.float64) and rms(b[:,c],dtype=np.float64) else None for c in (0,1)]
    result['left_minus_right_gain_db'] = channel_gains[0]-channel_gains[1] if all(x is not None for x in channel_gains) else None
    return result


def main():
    before = {name: sha256(ROOT/name) for name in SOURCES}
    baseline = load({'path': str(BASE/'report.json'), 'sha256': BASE_SHA})
    assert baseline['status']=='complete_measured_baseline' and baseline['completed_audio_outputs']==338
    plan = load({'path': str(BASE/'plan.json'), 'sha256':baseline['plan_sha256']})
    protocol = load(plan['protocol'])
    policy = plan['policy']
    assert {k:v for k,v in protocol.items() if k!='profiles'}=={k:v for k,v in policy.items() if k!='profiles'}
    assert all(policy['profiles'][k]==v for k,v in protocol['profiles'].items())
    assert set(policy['profiles'])-set(protocol['profiles'])=={'D001','D002','D003','D004'}
    rate, block = policy['sample_rate'],policy['block_size']
    assert rate==48000 and block==128 and policy['proposed_screening_budgets']['output_gain_delta_db']==0.05
    assert toolchain()['source_commit']==PIN
    build = load(plan['build']); runtime = load(plan['runtime'])
    assert runtime['dsp_lab']['source_commit']==PIN
    checked(plan['native_binary'])
    assert build['binary']==plan['native_binary']
    for rec in plan['source_records']+build['source_files']+build['framework_files']:
        checked(rec)
    checked(build['manifest'])
    rows = [r for r in baseline['rows'] if r['family']=='Output']
    assert len(rows)==24
    profiles = ('H125','H250','D001','D002','D003','D004')
    for profile in profiles:
        values = sorted(r['controls']['Output'] for r in rows if r['profile']==profile)
        assert values==([-24,-12,-6,0,6,12] if profile[0]=='H' else [-24,0,12])
    context = policy['audible_context']
    assert all({k:v for k,v in r['controls'].items() if k!='Output'}==
               {k:v for k,v in context.items() if k!='Output'} for r in rows)
    neutral = baseline['calibrations']['native']['neutral']
    delay = neutral['impulse_peak_delay_samples_per_channel'][0]
    assert neutral['impulse_peak_delay_samples_per_channel']==[2048,2048]
    tolerances=policy['readback_tolerances']
    unit_tol=tolerances['native_physical_absolute']; normalized_tol=tolerances['native_normalized_absolute']
    assert unit_tol==1e-4 and normalized_tol==1e-6
    ranges={'Output':(-24,12),'Pitch':(-12,12),'Formant':(-12,12),
            'Drive':(0,100),'Mix':(0,100),'Mode':(0,2),'Link':(0,1),'Bypass':(0,1)}
    readbacks=[]; identities=[]; cache={}; input_checked=set(); max_unit=0.;max_normalized=0.

    def capture(c,profile,controls):
        nonlocal max_unit,max_normalized
        if c['id'] in cache:return cache[c['id']]
        assert c['status']=='captured' and c['audio_retained'] and c['independent_second_read_and_feature_recomputation']
        assert c['profile']==profile and c['controls']==controls
        paths={k:checked(c[k]) for k in ('output','manifest','host_manifest','config','measurement')}
        manifest,host,config,measurement=[json.loads(paths[k].read_text()) for k in ('manifest','host_manifest','config','measurement')]
        if profile not in input_checked:
            input_audio=read_float32_stereo(checked(baseline['inputs'][profile]),rate)
            assert len(input_audio)==plan['inputs'][profile]['frames']
            assert hashlib.sha256(input_audio.astype('<f4').tobytes()).hexdigest()==plan['inputs'][profile]['pcm_sha256']
            input_checked.add(profile)
        assert manifest['input_sha256']==baseline['inputs'][profile]['sha256'] and manifest['output_sha256']==c['output']['sha256']
        assert config['controls']==controls and config['rate']==rate and config['block']==block and config['program']==0
        assert config['plugin']==str(checked(plan['native_binary']))
        for data in (manifest,host):
            assert data['settings']==controls and data['sample_rate']==rate and data['block_size']==block and data['program']==0
            assert data['reset']=='fresh instance; controls before mains-on' and data['normalization']=='none'
            assert data['host_latency_compensation'] is False and data['requested_state_available'] is True
            assert data['dsp_lab']['source_commit']==PIN
            expected_plugin=({Path(plan['native_binary']['path']).name:plan['native_binary']['sha256']}
                             if data is manifest else plan['native_binary']['sha256'])
            assert data['plugin_sha256']==expected_plugin
            assert data['reported_latency_samples']==c['reported_latency_samples']==2048
            assert data['control_application_order']==policy['static_setting_order']==config['control_order']
        for name,wanted in controls.items():
            got=manifest['readback'][name]; hr=host['readback'][name]
            assert got==hr['units']
            low,high=ranges[name]; normalized=(wanted-low)/(high-low)
            ue,ne=abs(got-wanted),abs(hr['normalized']-normalized)
            max_unit=max(max_unit,ue);max_normalized=max(max_normalized,ne)
            assert ue<=unit_tol and ne<=normalized_tol
            if name in ('Mode','Link','Bypass'):assert got==wanted
            readbacks.append({'id':c['id'],'control':name,'requested_units':wanted,'actual_units':got,
                              'requested_normalized':normalized,'actual_normalized':hr['normalized']})
        audio=read_float32_stereo(paths['output'],rate)
        assert audio.dtype==np.float32 and audio.shape==(manifest['frames'],2) and np.isfinite(audio).all()
        assert host['frames']==len(audio)==policy['profiles'][profile]['frames']
        source=policy['analysis']['H_source_time_frames' if profile[0]=='H' else 'natural_feature_source_time_frames']
        for view,offset in (('raw',0),('fixed_neutral_time',delay)):
            data=measurement[view]
            assert data['full']['frames']==len(audio) and data['full']['sample_rate']==rate
            assert data['windows'][0]['source_time_frames']==source
            assert data['windows'][0]['observed_frames']==[v+offset for v in source]
            assert np.allclose(np.max(np.abs(audio),axis=0),data['full']['peak_per_channel'],rtol=0,atol=0)
            assert np.allclose([rms(audio[:,c],dtype=np.float64) for c in (0,1)],data['full']['rms_per_channel'],rtol=1e-14,atol=0)
        audio.setflags(write=False)
        identities.append({'capture':c,'input':baseline['inputs'][profile]})
        cache[c['id']]=(audio,measurement)
        return cache[c['id']]

    full_rows=[]; compact=[]; compact_stereo=[]; match_rows=[]; feature_results=[]
    for row in rows:
        profile,amount=row['profile'],row['controls']['Output']
        matched=[c for c in baseline['captures']['native'].values() if c['profile']==profile and
                 c['controls']==dict(row['controls'],Output=0.)]
        assert len(matched)==1
        c=baseline['captures']['native'][row['native_id']];zero_capture=matched[0]
        zero,zero_feature=capture(zero_capture,profile,zero_capture['controls'])
        actual,actual_feature=capture(c,profile,row['controls'])
        assert zero.shape==actual.shape
        start=round(rate*policy['preroll_seconds'])
        end=start+round(rate*policy['profiles'][profile]['body_seconds'])
        partition_start=start+delay+round(rate*.1)
        scopes={'full':[0,len(actual)],'startup':[0,partition_start],
                'body':[partition_start,end+delay],'tail':[end+delay,len(actual)],
                'raw_preroll':[0,start],
                'raw_feature':actual_feature['raw']['windows'][0]['observed_frames'],
                'fixed_neutral_feature':actual_feature['fixed_neutral_time']['windows'][0]['observed_frames']}
        observations={}
        for scope,bounds in scopes.items():
            result=measure_output_gain(zero,actual,amount,policy,observed_frames=bounds)
            stereo_result=stereo(zero,actual,amount,bounds)
            observations[scope]={'gain_law':result,'stereo':stereo_result}
            for channel in result['channels']:
                compact.append(packed([row['id'],scope,channel['channel'],
                    *[channel[k] for k in ('zero_trim_rms_linear','trimmed_rms_linear','measured_rms_gain_db',
                    'rms_gain_error_db','within_adopted_rms_gain_screen','residual_rms_linear','residual_peak_linear',
                    'residual_relative_to_expected_rms_db','trimmed_peak_linear','trimmed_samples_abs_above_one')]]))
            compact_stereo.append(packed([row['id'],scope,*[stereo_result[k] for k in (
                'rms_gain_error_db','residual_rms_linear','residual_peak_linear',
                'residual_relative_to_expected_rms_db','actual_samples_abs_above_one','left_minus_right_gain_db')]]))
        existing={view:interpret_output_measurements(zero_feature[view],actual_feature[view],amount,policy)
                  for view in ('raw','fixed_neutral_time')}
        for view,scope in (('raw','raw_feature'),('fixed_neutral_time','fixed_neutral_feature')):
            assert len(existing[view]['windows'])==1
            for prior,measured in ((existing[view]['full_channels'],observations['full']['gain_law']['channels']),
                                   (existing[view]['windows'][0]['channels'],observations[scope]['gain_law']['channels'])):
                for old,new in zip(prior,measured):
                    for key in ('zero_trim_rms_linear','trimmed_rms_linear'):
                        assert math.isclose(old[key],new[key],rel_tol=1e-14,abs_tol=0)
        # Complete contiguous 50ms diagnostic curve; includes zero-RMS segments.
        curve=[]
        for frame in range(0,len(actual),2400):
            bounds=[frame,min(frame+2400,len(actual))]
            curve.append(measure_output_gain(zero,actual,amount,policy,observed_frames=bounds))
        full_rows.append({'id':row['id'],'profile':profile,'output_db':amount,'native_id':c['id'],
                          'zero_native_id':zero_capture['id'],'controls':row['controls'],
                          'scopes':observations,'existing_features':existing,'contiguous_50ms_curve':curve})
        match_rows.append({'id':row['id'],'native_id':c['id'],'zero_native_id':zero_capture['id'],
                           'self_comparison':c['id']==zero_capture['id'], 'frames':len(actual),
                           'scope_bounds':scopes})
        feature_results.extend([o for view in existing.values() for o in view['full_channels']])
    channels=[c for r in full_rows for s in r['scopes'].values() for c in s['gain_law']['channels']]
    nonzero_channels=[c for r in full_rows if r['output_db']!=0 for s in r['scopes'].values() for c in s['gain_law']['channels']]
    measurable=[c for c in channels if c['rms_gain_error_db'] is not None]
    whole=[(r,c) for r in full_rows for c in r['scopes']['full']['gain_law']['channels']]
    curve_channels=[c for r in full_rows for w in r['contiguous_50ms_curve'] for c in w['channels']]
    summary={'logical_rows':len(rows),'unique_native_captures':len(cache),'matched_rows':len(match_rows),
             'zero_output_self_rows':sum(m['self_comparison'] for m in match_rows),
             'channel_scope_observations':len(channels),'measurable_channel_scope_observations':len(measurable),
             'inconclusive_zero_reference_rms':sum(c['status']=='inconclusive_zero_reference_rms' for c in channels),
             'zero_output_from_nonzero_reference':sum(c['status']=='zero_output_from_nonzero_reference' for c in channels),
             'rms_gain_screen_passes':sum(c['within_adopted_rms_gain_screen'] is True for c in channels),
             'rms_gain_screen_failures':sum(c['within_adopted_rms_gain_screen'] is False for c in channels),
             'max_abs_rms_gain_error_db':max(abs(c['rms_gain_error_db']) for c in measurable),
             'max_full_wav_abs_rms_gain_error_db':max(abs(c['rms_gain_error_db']) for _,c in whole),
             'max_residual_rms_linear':max(c['residual_rms_linear'] for c in channels),
             'max_residual_peak_linear':max(c['residual_peak_linear'] for c in channels),
             'nonzero_trim_relative_residual_db_range':[min(c['residual_relative_to_expected_rms_db'] for c in nonzero_channels if c['residual_relative_to_expected_rms_db'] is not None),max(c['residual_relative_to_expected_rms_db'] for c in nonzero_channels if c['residual_relative_to_expected_rms_db'] is not None)],
             'max_full_peak_linear':max(c['trimmed_peak_linear'] for _,c in whole),
             'full_wav_samples_abs_above_one':sum(c['trimmed_samples_abs_above_one'] for _,c in whole),
             'rows_with_samples_abs_above_one':sorted(set(r['id'] for r,c in whole if c['trimmed_samples_abs_above_one'])),
             'max_abs_stereo_gain_imbalance_db':max(abs(s['stereo']['left_minus_right_gain_db']) for r in full_rows for s in r['scopes'].values() if s['stereo']['left_minus_right_gain_db'] is not None),
             'curve_50ms_channel_observations':len(curve_channels),
             'curve_50ms_inconclusive_zero_reference_rms':sum(c['status']=='inconclusive_zero_reference_rms' for c in curve_channels),
             'curve_50ms_rms_screen_failures':sum(c['within_adopted_rms_gain_screen'] is False for c in curve_channels),
             'curve_50ms_max_abs_gain_error_db':max(abs(c['rms_gain_error_db']) for c in curve_channels if c['rms_gain_error_db'] is not None),
             'max_physical_readback_error_units':max_unit,'max_normalized_readback_error':max_normalized}
    # Preserve source/legacy evidence separately; no new dynamic/bypass capture.
    functional=load({'path':str(ROOT/'evidence/parameter-100/agent011-production-functional.json'),
                     'sha256':before['evidence/parameter-100/agent011-production-functional.json']})
    checked(functional['build']);checked(functional['verification_script'])
    assert functional['status']=='passed_25_actual_native_functional_checks' and len(functional['checks'])==25
    bypass=next(c for c in functional['checks'] if c['name']=='bypass preserves aligned dry')
    assert bypass['passed']
    for rec in identities:
        for name in ('output','manifest','host_manifest','config','measurement'):checked(rec['capture'][name])
    assert before=={name:sha256(ROOT/name) for name in SOURCES} and sha256(BASE/'report.json')==BASE_SHA
    write_json(FULL,{'schema':'voxshift-p100-agent076-output-full-v1','private':True,
        'baseline_report_sha256':BASE_SHA,'source_sha256':before,'private_identity_records':identities,
        'physical_readbacks':readbacks,'matches':match_rows,'rows':full_rows,'summary':summary})
    output_readbacks=[]
    for amount in (-24,-12,-6,0,6,12):
        selected=next(x for x in readbacks if x['control']=='Output' and x['requested_units']==amount)
        output_readbacks.append({k:v for k,v in selected.items() if k!='id'})
    identity_digest=hashlib.sha256(json.dumps(identities,sort_keys=True).encode()).hexdigest()
    result={'schema':'voxshift-p100-agent076-output-baseline-v1',
        'status':'complete_retained_actual_native_output_audit','baseline_report_sha256':BASE_SHA,
        'plan_sha256':baseline['plan_sha256'],'source_sha256':before,'dsp_lab':toolchain(),
        'context':context,'adopted_rms_gain_budget_db':0.05,'readback_tolerances':{'physical_absolute':unit_tol,'normalized_absolute':normalized_tol},
        'physical_output_readbacks':output_readbacks,'summary':summary,
        'coverage':{p:sorted(r['controls']['Output'] for r in rows if r['profile']==p) for p in profiles},
        'matches':[{k:v for k,v in m.items() if k!='scope_bounds'} for m in match_rows],
        'common_scope_bounds':match_rows[0]['scope_bounds'],
        'natural_feature_scope_bounds':next(m['scope_bounds'] for m in match_rows if m['id'].startswith('D001/')),
        'declared_gain_law':'10 ** (nominal Output dB / 20); no delay/gain/polarity fitting',
        'timing':'Complete WAV preserved. Startup/body/tail partition covers every frame. Startup includes raw preroll, fixed2048 latency and first100ms of body; body is remaining delayed source body; tail follows delayed source end. Feature views use existing raw or fixed-neutral bounds only.',
        'channel_csv_columns':['logical_id','scope','channel','zero_rms','actual_rms','measured_gain_db','gain_error_db','within_0_05dB','residual_rms','residual_peak','residual_relative_db','actual_peak','samples_abs_above_one'],
        'channel_csv_rows':compact,
        'stereo_csv_columns':['logical_id','scope','gain_error_db','residual_rms','residual_peak','residual_relative_db','samples_abs_above_one','left_minus_right_gain_db'],
        'stereo_csv_rows':compact_stereo,'display_precision':'9 significant digits; full precision measurements and 50ms curves remain local',
        'headroom_interpretation':'Finite floating samples above1 describe available headroom; no clipping verdict or threshold inferred.',
        'separate_source_legacy_evidence':{'placement':'Gain multiplies post Drive dry/wet result; Bypass crossfade follows gain.',
            'source_lines':{'plugins/VoxShift/src/VoxShift.cpp':16,'plugins/VoxShift/src/VoiceEngine.h':367},
            'legacy_status':functional['status'],'legacy_checks':25,'legacy_format':functional['format'],
            'legacy_bypass_check':bypass,'legacy_bypass_settings':{'Pitch':12,'Output':-12,'Bypass':'On'},
            'new_bypass_or_automation_audio':0},
        'local_full_report':{'path':str(FULL),'sha256':sha256(FULL)},'verified_identity_inventory_aggregate_sha256':identity_digest,
        'reference_counterpart':None,'reference_audio_reads':0,'native_audio_reads':len(cache),'input_audio_reads':len(input_checked),
        'new_renders':0,'plugin_loads':0,'production_changes':False,
        'gaps':['Natural −12/−6/+6 not in adopted matrix; no missing planned rows.',
                '0dB comparisons reuse the same physical captures and establish identity only.',
                'Static Bypass-off captures do not qualify automation/ramp behavior.',
                'No new bypass routing audio; separate existing legacy16bit evidence preserved.',
                'No Little AlterBoy Output counterpart or reference-fidelity/listening claim.'],
        'sonic_identity_verdict':None}
    write_json(PUBLIC,result)
    print(json.dumps({'public':str(PUBLIC.relative_to(ROOT)),'summary':summary,'public_bytes':PUBLIC.stat().st_size,'full_local_bytes':FULL.stat().st_size},indent=2))

if __name__=='__main__':main()
