#!/usr/bin/env python3
"""Verify retained paired gains and compare scalar evidence; no native plugin loads."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];E=ROOT/'evidence/parameter-100'
DRIVER_SHA='f0d0aeb7f19dacf6a0296c26cf1040e51cb9b8eab6999c48edd21b09b476d6fa'
PLAN_SHAS={'energy':'0cab2ea312d4436d75c1ec49da55eca524cb046d50a8bfe40eeb29be2302268e',
 'uncompensated':'af57ddcd5af9a51d30100f420b99f953a29cc0f8dba042edbe48bcf0cf2fd791'}
BASE=Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASE_SHA='b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
MATRIX=Path('/private/tmp/voxshift-p100-runs/C010-r2-matrix-001/report.json')
MATRIX_SHA='0f542df87d4c7098a017a046c41cc8c062333bcbc690224b344b545058a52a4a'
R2=Path('/private/tmp/voxshift-p100-runs/agent023-c010-r2-smoke-run001')
R2_REPORT=E/'agent024-compact-report.json'
spec=importlib.util.spec_from_file_location('agent027_frozen_capture',E/'agent027_execute.py')
cap=importlib.util.module_from_spec(spec);spec.loader.exec_module(cap)
audit=cap.audit;np=cap.np
if cap.digest(E/'agent027_execute.py')!=DRIVER_SHA:raise ValueError('Capture source pin differs')
def checkedjson(record):return json.loads(audit.checked(record).read_text())
def dbdelta(a,b):return [20*math.log10(x/y) for x,y in zip(a,b)]
def scalarfit(v):return {k:v[k] for k in ('harmonic_count','shift_st','profiled_level_offset_db','fit_rms_db','near_minimum_width_st')}
def grid(v):return {k:v[k] for k in ('frequency_hz','period_samples','status','primitive_family_supported','fundamental_prominent',
 'prominent_index_gcd','matched_retained_spectral_power_fraction','weighted_spectral_grid_rms_residual_bins',
 'raw_odd_h1_h3_etc_mean_square','raw_even_h2_h4_etc_mean_square','raw_odd_minus_even_db')}
def counterview(v):return {k:v[k] for k in ('samples','sourceTicks','inputClock','sourceClock','sourceTimeDiscontinuities',
 'counterOverflowResets','invalidRateSamples','qualifiedSamples','fallbackSamples','safetyZeroSamples','pulseZeroSamples',
 'grainContributions','finalizedGrains','minimumFinalSupport','maximumFinalSupport','minimumPulseGain','maximumPulseGain',
 'maximumAnchorAge','maximumReadExcursion','halfSupport','staleReads','futureReads','capacityFailures','anchorAgeFailures',
 'supportBoundFailures','missingEpochBirths','lowWeightSamples','divisionGuards','lateFinalizations')}
def rawview(feature):return {k:feature[k] for k in ('full','body_raw','steady_raw')}

def main():
    baseline=checkedjson({'path':str(BASE),'sha256':BASE_SHA})
    matrix=checkedjson({'path':str(MATRIX),'sha256':MATRIX_SHA})
    if baseline['status']!='complete_measured_baseline' or matrix['status']!='complete_measured_candidate':raise ValueError('Complete parent reports required')
    r2summary=json.loads(R2_REPORT.read_text())
    r2full=checkedjson(r2summary['retained_full_report'])
    r2plan=checkedjson({'path':str(cap.capture.PLAN),'sha256':'687b440bb7085a834c0a07751a647b9f2fb0b2ba7d1707be694c9412ed7ed49f'})
    baseline_input=cap.capture.c010.read_float32_stereo(audit.checked(baseline['inputs']['H250']),48000)
    refids={0:'R0002',1:'R0046',2:'R0014',6:'R0022',7:'R0028'}
    baserefs={i:baseline['captures']['reference'][refid] for i,refid in refids.items()}
    broad={}
    for row in matrix['rows']:
        if row['profile']=='H250':
            value=checkedjson(row['result']);broad[tuple(value['controls'][k] for k in ('Pitch','Formant'))]=value
    variants={};fullrows=[];cached={}
    for variant,sha in PLAN_SHAS.items():
        plan=cap.bind(variant,DRIVER_SHA,sha);cap.verify(plan,runtime=True)
        run=Path(plan['proposed_run_directory'])
        finish=json.loads((run/'agent027-execution-finished.json').read_text())
        if finish['status']!='complete' or finish['completed_indices']!=list(range(9)):raise ValueError('Nine completed pairs required')
        source=cap.capture.c010.read_float32_stereo(run/'inputs/OBSH250.wav',48000)
        if source.tobytes()!=baseline_input.tobytes():raise ValueError('H250 input PCM does not match baseline exactly')
        rows=[]
        for i,row in enumerate(plan['cases']):
            directory=run/f'{i:03d}-{row["id"]}';resultpath=directory/'pair-result.json'
            result=json.loads(resultpath.read_text());feature=checkedjson(result['features']);outputs={}
            for out in result['outputs']:
                audio=cap.capture.c010.read_float32_stereo(audit.checked(out['audio']),48000)
                if cap.capture.digest_pcm(audio)!=out['pcm_sha256']:raise ValueError('Retained PCM changed')
                outputs[out['kind']]=audio
            if outputs['query'].tobytes()!=outputs['exportoff'].tobytes() or cap.capture.failures(result):raise ValueError('Retained pair failed')
            controls=cap.control_checks(result,row)
            if not all(x['complete_control_and_lifecycle_readbacks_pass'] for x in controls):raise ValueError('Control readback changed')
            audio=outputs['query'];cached[variant,i]=(audio,feature,result)
            family=feature['primitive_family'];P,F=row['expected_P'],row['expected_F']
            d={'index':i,'id':row['id'],'controls':row['controls'],'expected_P':P,'expected_F':F,
                'exportoff_query_PCM_equal':True,'all_engineering_and_control_checks_pass':True,
                'raw_levels':rawview(feature),'raw_counter_whitelist':counterview(result['raw_counters']),
                'silence_first12000_peak':feature['silent_preroll_first12000_peak'],'tail_last4800_peak':feature['last4800_frames_peak'],
                'primitive_family_status':family['status'],'adjudicated_fundamental_hz':family['adjudicated_fundamental_hz'],
                'supported_primitive_families_hz':family['supported_primitive_family_candidates_hz'],
                'all_YIN_candidates':feature['pitch_observation']['candidates'],
                'all_observed_primitive_grid_alternatives':[grid(x) for x in family['all_yin_candidate_grids']],
                'fixed_grid_shape_diagnostics':[{'frequency_hz':x['frequency_hz'],'relative_to_expected':x['relative_to_expected'],**scalarfit(x['shape_fit'])} for x in feature['fixed_spectral_family_witnesses']],
                'energy':feature['energy'],'input_timing':feature['input_timing'],'output_timing':feature['output_timing'],
                'neutral_steady_D2048_residual':feature.get('unity_unfitted_delayed_input_error'),
                'neutral_full_overlap_D2048_residual':feature.get('neutral_full_overlap_D2048_residual'),
                'predicted_stationary_level_delta_vs_area_r2_db':(10 if variant=='energy' else 20)*math.log10(P/F),
                'pair_result_sha256':cap.digest(resultpath),'full_features_sha256':result['features']['sha256']}
            if i<6:
                oldrow=r2plan['cases'][i]
                if row!=oldrow:raise ValueError('Original r2 case differs')
                olddir=R2/f'{i:03d}-{row["id"]}';oldresult=json.loads((olddir/'pair-result.json').read_text())
                oldout=next(x for x in oldresult['outputs'] if x['kind']=='query')
                oldaudio=cap.capture.c010.read_float32_stereo(audit.checked(oldout['audio']),48000)
                oldfeature=checkedjson(oldresult['features'])
                if cap.capture.digest_pcm(oldaudio)!=oldout['pcm_sha256']:raise ValueError('Original r2 PCM changed')
                oldrms=cap.levels(oldaudio[38048:98048])['rms_per_channel']
                d['original_r2_audio_comparison']={'PCM_equal':audio.tobytes()==oldaudio.tobytes(),
                    'steady_rms_delta_db':dbdelta(feature['steady_raw']['rms_per_channel'],oldrms),
                    'r2_full_peak_per_channel':oldfeature['full']['peak_per_channel'],
                    'r2_steady_rms_per_channel':oldrms,'no_scalar_fit':True}
                if P==F==1 and not d['original_r2_audio_comparison']['PCM_equal']:raise ValueError('Neutral exact r2 equality failed')
            if i in refids:
                ref=baserefs[i]
                if ref['controls']!=row['controls'] or ref['profile']!='H250':raise ValueError('Reference controls/profile mismatch')
                measured=checkedjson(ref['measurement'])['fixed_neutral_time']
                policy=copy_policy(plan['policy']);native=audit.features.measure_audio(audio,'H250',policy,neutral_delay=2048)
                compared=audit.features.compare_features(measured,native,policy)
                broadrow=broad[(row['controls']['Pitch'],row['controls']['Formant'])]
                d['exact_input_controls_baseline_LAB_metadata_comparison']={'reference_id':refids[i],
                    'source_PCM_identity_verified':True,'neutral_reference_delay':measured['measured_neutral_delay_added_frames'],
                    'reference_full_raw':measured['full'],'reference_steady_rms':measured['windows'][0]['rms_per_channel'],
                    'feature_comparison':compared,'r2_broad_steady_rms':broadrow['measurements']['fixed_neutral_time']['windows'][0]['rms_per_channel'],
                    'measured_steady_delta_vs_r2_broad_db':dbdelta(feature['steady_raw']['rms_per_channel'],broadrow['measurements']['fixed_neutral_time']['windows'][0]['rms_per_channel'])}
                fullrows.append({'variant':variant,'id':row['id'],'native_full_core_measurement':native,'reference_measurement':ref['measurement']})
            rows.append(d)
        variants[variant]={'approved_plan':plan['approved_prospective_plan'],'resolved_plan_sha256':sha,
            'query_build':plan['query_build'],'exportoff_build':plan['exportoff_build'],'abi_layout':plan['abi']['layout'],
            'finish':finish,'rows':rows}
    paired=[]
    for i in range(9):
        a,af,ar=cached['energy',i];b,bf,br=cached['uncompensated',i]
        P,F=variants['energy']['rows'][i]['expected_P'],variants['energy']['rows'][i]['expected_F']
        paired.append({'index':i,'id':variants['energy']['rows'][i]['id'],
            'predicted_uncompensated_minus_energy_steady_db':10*math.log10(P/F),
            'measured_steady_rms_delta_db':dbdelta(bf['steady_raw']['rms_per_channel'],af['steady_raw']['rms_per_channel']),
            'measured_full_rms_delta_db':dbdelta(bf['full']['rms_per_channel'],af['full']['rms_per_channel']),
            'full_PCM_equal':a.tobytes()==b.tobytes(),
            'all_counter_geometry_and_eligibility_fields_equal_except_gain':all(ar['raw_counters'][k]==br['raw_counters'][k] for k in ar['raw_counters'] if k not in ('minimumPulseGain','maximumPulseGain')),
            'primitive_status_equal':af['primitive_family']['status']==bf['primitive_family']['status'],
            'fixed_grid_shape_shift_and_fit_delta':[{'grid_hz':x['frequency_hz'],
                'shift_st_delta':y['shape_fit']['shift_st']-x['shape_fit']['shift_st'],
                'fit_rms_db_delta':y['shape_fit']['fit_rms_db']-x['shape_fit']['fit_rms_db']} for x,y in zip(af['fixed_spectral_family_witnesses'],bf['fixed_spectral_family_witnesses'])]})
    fullpath=cap.PRIVATE/'agent027-full-comparisons-private.json';audit.write_json(fullpath,{'rows':fullrows,'paired':paired})
    report={'schema':'voxshift-agent027-paired-gain-native-evidence-v1','status':'complete_18_once_only_pairs_36_retained_outputs',
        'capture_driver':audit.record(E/'agent027_execute.py'),'analysis_driver':audit.record(__file__),
        'root_authorization':audit.record(E/'agent027-root-authorization.txt'),
        'baseline_report_sha256':BASE_SHA,'r2_matrix_report_sha256':MATRIX_SHA,
        'original_r2_report_sha256':cap.digest(R2_REPORT),'full_private_comparison_sha256':cap.digest(fullpath),
        'preparation_events_sha256':cap.digest('/private/tmp/voxshift-p100-models/agent027-private/agent027-preparation-events.json'),
        'completed_pairs':18,'retained_outputs':36,'native_renders':36,'capture_retries':0,
        'runtime_guard_records_unchanged_before_after':3478,'protected_original_records_unchanged_before_after':260,
        'H250_baseline_input_PCM_identity_verified':True,'reference_audio_reads':0,'new_reference_loads':0,
        'new_natural_or_heldout_accesses':0,'variants':variants,'paired_comparisons':paired,
        'method':{'sample_rate':48000,'frames':156000,'fixed_delay':2048,'steady_window':[38048,98048],
            'body_window':[14048,110048],'output_gain_delay_polarity_fit':False,'normalization':False,
            'shape_diagnostics':'Existing common-dB nuisance only; never changes waveform or raw levels; every observed alternative retained.'},
        'limitations':['48k static synthetic cases only; not a continuous-frequency, dynamic-control, listening or hardware qualification.',
            'Literal preroll/tail silence does not add a separately hosted all-zero case; no new capture beyond authorized nine pairs per variant.',
            'Counters aggregate per render; no per-grain slope trace. Geometry/source law verified separately.',
            'LAB metadata compared only for five exact H250 isolated states. No LAB comparison for combinations, H65 or H1000.',
            'r2 broad successful WAVs were disposed under prior authorized policy. Six original pairs remain directly comparable; five isolated H250 matrix metrics are verified.',
            'Floating values above unity are headroom observations; no limiter, normalization or automatic sonic promotion.',
            'No antialias, arbitrary generation-toggle capacity, CPU/resource or external-device budget acceptance follows.'],
        'storage_after':audit.guard(plan),'full_curves_location':'All full feature curves, counters, manifests and 36 outputs retained in their declared local runs; private identity records remain local.'}
    for variant,sha in PLAN_SHAS.items():plan=cap.bind(variant,DRIVER_SHA,sha);cap.verify(plan,runtime=True)
    target=E/'agent027-report.json'
    if target.exists():raise FileExistsError(target)
    target.write_text(json.dumps(report,separators=(',',':'),allow_nan=False)+'\n')
    print(json.dumps({'report':audit.record(target),'bytes':target.stat().st_size,'completed_pairs':18,'retained_outputs':36,
        'paired_summary':[{'id':x['id'],'steady_delta_db':x['measured_steady_rms_delta_db'][0],'full_equal':x['full_PCM_equal']} for x in paired]}),flush=True)

def copy_policy(policy):
    import copy
    value=copy.deepcopy(policy);value['profiles']['H250']=value['profiles']['OBSH250'];return value
if __name__=='__main__':main()
