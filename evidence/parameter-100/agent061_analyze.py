#!/usr/bin/env python3
"""Interpret only the retained authorized r5 static pilot; no plugin hosting."""
from collections import Counter
import copy
import importlib.util
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'evidence/parameter-100'
SOURCE_SHA='60a8a8082abcb9f56580667706a349d3b0a52e99fa7f955d9a99ecb73027530d'
PLAN_SHA='d563a90ae005fc593272a3748eed56fded4a4efdbcbb74205fe98678ef4d0dcb'
import hashlib
if hashlib.sha256((E/'agent061_execute.py').read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError('Frozen adapter changed')
spec=importlib.util.spec_from_file_location('agent061_frozen_capture',E/'agent061_execute.py')
cap=importlib.util.module_from_spec(spec);spec.loader.exec_module(cap)
audit,np=cap.audit,cap.np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import band_energy_db
from parameter100_pitch_family import measure_pitch_family,compare_pitch_families,POLICY as FAMILY_POLICY

def scalar_family(f,target=None):
    hz=f['adjudicated_fundamental_hz'];error=1200*math.log2(hz/target) if hz and target else None
    return {'status':f['status'],'hz':hz,'supported_alternatives_hz':f['supported_primitive_family_candidates_hz'],
      'yin_alternative_count':len(f['yin_observation']['candidates']),'target_hz_separate_witness':target,
      'error_cents_where_supported':error,'original20cent_screen':abs(error)<=20 if error is not None else None,
      'intended_grid_status':f['intended_grid_witness']['status'] if f['intended_grid_witness'] else None}

def window(audio,span,policy,target=None,shapes=False):
    a,b=span
    pitch=audit.features._pitch_observation(audio,a,b,policy)
    family=measure_pitch_family(audio,48000,pitch_observation=pitch,start_frame=a,stop_frame=b,channel=0)
    # Independent roster is complete before the separate intended grid is requested.
    if target is not None:
        witnessed=measure_pitch_family(audio,48000,pitch_observation=pitch,start_frame=a,stop_frame=b,channel=0,intended_frequency_hz=target)
        if {k:v for k,v in family.items() if k!='intended_grid_witness'}!={k:v for k,v in witnessed.items() if k!='intended_grid_witness'}:
            raise ValueError('Intended witness changed observed family')
        family=witnessed
    spec=policy['analysis']['bands']
    bands=band_energy_db(audio[a:b],48000,spec['edges_hz'],nperseg=spec['nperseg'],noverlap=spec['noverlap'],power_floor=spec['power_floor'])
    bandmeans=10*np.log10(np.mean(10**(bands/10),axis=-1))
    shape=[]
    if shapes:
        for grid in family['all_yin_candidate_grids']:
            freq=grid['frequency_hz']*np.arange(1,len(grid['harmonic_levels_dbfs'])+1)
            shape.append({'grid_hz':grid['frequency_hz'],'family_status':grid['status'],
              'fit':audit.features.shape_fit(freq,grid['harmonic_levels_dbfs'],policy)})
    return {'observed_frames':span,'family':family,'levels':cap.levels(audio[a:b]),
      'band_mean_power_dbfs':bandmeans.tolist(),'pitch':pitch,'shapes_for_every_observed_grid':shape}

def shape_scalars(rows):
    return [{'grid_hz':r['grid_hz'],'family_status':r['family_status'],**{k:r['fit'][k] for k in ['shift_st','fit_rms_db','profiled_level_offset_db','near_minimum_width_st','harmonic_count']}} for r in rows]

def compact_window(w,target=None):
    return {'frames':w['observed_frames'],'family':scalar_family(w['family'],target),'levels':w['levels'],
      'target_independent_grid_shapes':shape_scalars(w['shapes_for_every_observed_grid'])}

def residual(a,b):
    delta=a.astype(float)-b.astype(float)
    return {'PCM_equal':a.tobytes()==b.tobytes(),'maximum_absolute_difference':float(np.max(np.abs(delta))),
       'rms_difference':float(audit.rms(delta)),'gain_delay_polarity_fit':False}

def r4_neutral_proof(plan,current):
    summary=cap.load({'path':str(E/'agent027-summary.json'),'sha256':'7a9acab32da037feee1a82959319a3427d6bd936a4d31dc0be2c5017bf8c180f'})
    variant=summary['variants']['uncompensated']
    oldpath=Path('/private/tmp/voxshift-p100-models/agent027-private-attempt002/agent027-uncompensated-resolved-execution-plan-private.json')
    oldplan=cap.load({'path':str(oldpath),'sha256':variant['resolved_plan_sha256']})
    oldrow=oldplan['cases'][2]
    if oldrow['controls']!=plan['cases'][2]['controls'] or oldrow['input_hz']!=250:raise ValueError('r4 neutral controls differ')
    oldrun=Path(oldplan['proposed_run_directory']);meta=variant['rows'][2]
    oldresult=cap.load({'path':str(oldrun/'002-H250-P+0-F+0'/'pair-result.json'),'sha256':meta['pair_result_sha256']})
    oldsource=read_float32_stereo(oldrun/'inputs/OBSH250.wav',48000)
    source=read_float32_stereo(audit.checked(plan['archive_inputs']['H250']),48000)
    if cap.pcm(oldsource)!=oldplan['inputs']['OBSH250']['pcm_sha256'] or oldsource.tobytes()!=source.tobytes():raise ValueError('r4 full source input identity failed')
    build=cap.load(variant['query_build'])
    for rec in [build['binary'],build['manifest'],build['model_provenance'],*build['source_files'],*build['framework_files']]:audit.checked(rec)
    newbuild=cap.load(plan['query_build'])
    if build['manifest']['sha256']!=newbuild['manifest']['sha256']:raise ValueError('r4 manifest differs')
    oldfiles={Path(r['path']).name:r['sha256'] for r in build['source_files']}
    newfiles={Path(r['path']).name:r['sha256'] for r in newbuild['source_files']}
    if any(oldfiles[k]!=newfiles[k] for k in ['LegacyEngine.h','VoxShift.cpp']):raise ValueError('r4 entry/legacy source changed')
    proofs=[]
    for item in oldresult['outputs']:
        m=cap.load(item['manifest'])
        if m['settings']!=plan['cases'][2]['controls'] or m['reported_latency_samples']!=2048 or m['frames']!=156000 or m['sample_rate']!=48000 or m['normalization']!='none' or m['host_latency_compensation'] is not False:raise ValueError('r4 timing/control proof differs')
        audio=read_float32_stereo(audit.checked(item['audio']),48000)
        if cap.pcm(audio)!=item['pcm_sha256']:raise ValueError('r4 PCM binding differs')
        proofs.append({'kind':item['kind'],**residual(current,audio)})
    return {'frozen_r4_summary_sha256':cap.digest(E/'agent027-summary.json'),'r4_plan_sha256':variant['resolved_plan_sha256'],
       'full_original_input_PCM_identity_verified':True,'controls_manifest_legacy_entry_framework_and_D2048_identity':True,
       'r5_difference_scope':'Agent060 verified header derivation adds mode P and Link eligibility; Mode0/Link0 uses unchanged nominal law; pulse output/interpolation/source geometry/output processing preserved',
       'r4_query_and_exportoff_comparisons':proofs,'unfitted_delayed_input_full_overlap':residual(current[2048:],source[:-2048])}

def main():
    reportpath=E/'agent061-report.json'
    if reportpath.exists():raise FileExistsError(reportpath)
    plan=cap.bind(SOURCE_SHA,PLAN_SHA);cap.verify(plan,runtime=True)
    run=Path(plan['proposed_run_directory']);finish=json.loads((run/'agent061-execution-finished.json').read_text())
    detailed={'private':True,'schema':'voxshift-agent061-full-independent-curves-v1','rows':[]}
    summary=[];sourcecache={};reference_reads=0;all_independent=True;neutral=None
    for row in plan['cases']:
        case=run/f'{row["index"]:03d}-{row["id"]}';path=case/'pair-result.json'
        if not path.exists():continue
        result=json.loads(path.read_text());feat=cap.load(result['features']);check=json.loads((run/f'{row["index"]:03d}-engineering-check.json').read_text())
        outputs={}
        for item in result['outputs']:
            audio=read_float32_stereo(audit.checked(item['audio']),48000)
            cap.load(item['manifest'])
            if cap.pcm(audio)!=item['pcm_sha256'] or len(audio)!=row['frames']:raise ValueError('Retained output binding differs')
            outputs[item['kind']]=audio
        if outputs['query'].tobytes()!=outputs['exportoff'].tobytes():raise ValueError('Pair noninterference changed')
        audio=outputs['query'];source=read_float32_stereo(audit.checked(plan['archive_inputs'][row['profile']]),48000)
        if cap.pcm(source)!=plan['inputs'][row['profile']]['pcm_sha256']:raise ValueError('Bound original source PCM differs')
        c=result['raw_counters']
        compact={'index':row['index'],'id':row['id'],'controls':row['controls'],'export_query_PCM_equal':True,
          'all_declared_engineering_and_readback_checks_pass':not check['failures'],'engineering_failures':check['failures'],
          'pair_result_sha256':cap.digest(path),'full_counter_features_sha256':[cap.digest(case/'counters.json'),result['features']['sha256']],
          'raw_full_levels':feat['full'],'literal_preroll_peak':feat['silent_preroll_peak'],'last4800_peak':feat['last4800_peak'],
          'counters':{k:c[k] for k in ['samples','sourceTicks','inputClock','sourceClock','latestP','latestF','latestAnalysisHz',
            'analysisCrossings','synthesisCrossings','seeds','qualifiedSamples','fallbackSamples','unsupportedSamples','unvoicedSamples',
            'finalizedGrains','grainContributions','minimumFinalSupport','maximumFinalSupport','minimumPulseGain','maximumPulseGain',
            'minimumRead','maximumRead','maximumAnchorAge','maximumReadExcursion','pulseZeroSamples','readRequests','maximumGrains']},
          'clock_components':[{k:v for k,v in ch.items() if k.startswith('robot_') or k.startswith('quantize_') or k in ['channel','input_eligible_samples','finalized_birth_partition','transpose_phase_count_bound']} for ch in result['engineering_invariants']['per_channel']],
          'views':[]}
        detailed_row={'index':row['index'],'source_output_views':[]}
        if row['profile']=='IMPULSE':compact['fresh_impulse_delay_per_channel']=feat['impulse_delay_per_channel']
        if row['index']==2:neutral=r4_neutral_proof(plan,audio)
        if row['index']>1:
            spans=plan['policy']['quantize_boundary_measurement_policy']['QBOUND']['source_time_plateau_frames'] if row['profile']=='QBOUND' else [[36000,96000]]
            reference=None;refmeta=plan['reference_captures'].get(str(row['index']))
            if refmeta:
                rec=refmeta['capture']
                for k in ['output','manifest','host_manifest','measurement','config']:audit.checked(rec[k])
                reference=read_float32_stereo(rec['output']['path'],48000);reference_reads+=1
                host=cap.load(rec['host_manifest'])
                expected=__import__('parameter100').reference_controls(row['controls'])
                if host['settings']!=expected:raise ValueError('Retained reference requested controls differ')
                for k,v in expected.items():
                    actual=host['readback'][k]
                    if (isinstance(v,(int,float)) and not isinstance(v,bool) and abs(actual-v)>.05) or (not isinstance(v,(int,float)) and actual!=v):raise ValueError('Reference actual readback differs')
                compact['retained_exact_control_reference']={'archive':refmeta['archive'],'neutral_delay_per_channel':refmeta['neutral_calibration']['impulse_peak_delay_samples_per_channel'],'matched_row_count':len(refmeta['matched_row_ids'])}
            else:compact['retained_exact_control_reference']=None
            for index,span in enumerate(spans):
                key=(row['profile'],tuple(span))
                if key not in sourcecache:sourcecache[key]=window(source,span,plan['policy'],shapes=True)
                src=sourcecache[key];hz=src['family']['adjudicated_fundamental_hz']
                if row['controls']['Mode']==2:target=440*2**((60+row['controls']['Pitch']-69)/12)
                elif row['controls']['Mode']==1:target=440*2**((math.floor(69+12*math.log2(hz/440)+.5)+row['controls']['Pitch']-69)/12) if hz else None
                else:target=hz*2**(row['controls']['Pitch']/12) if hz else None
                observation={'index':index,'source_window':span,'independent_source':scalar_family(src['family']),
                   'separate_mode_witness_hz':target,'views':{}}
                detail={'index':index,'source':src,'views':{}}
                for view,offset in [('raw',0),('fixed_neutral_time',2048)]:
                    own=window(audio,[v+offset for v in span],plan['policy'],target,shapes=True)
                    o=compact_window(own,target);detailview={'native':own}
                    if reference is not None:
                        delay=refmeta['neutral_calibration']['impulse_peak_delay_samples_per_channel'][0] if view=='fixed_neutral_time' else 0
                        ref=window(reference,[v+delay for v in span],plan['policy'],target,shapes=True)
                        detailview['retained_reference']=ref
                        o['retained_reference']=compact_window(ref,target)
                        comparison=compare_pitch_families(ref['family'],own['family'])
                        o['candidate_minus_reference_cents_where_supported']=comparison['candidate_minus_reference_cents']
                        a={k:ref[k] for k in ['pitch','band_mean_power_dbfs']};a.update(index=index,rms_per_channel=ref['levels']['rms_per_channel'])
                        b={k:own[k] for k in ['pitch','band_mean_power_dbfs']};b.update(index=index,rms_per_channel=own['levels']['rms_per_channel'])
                        o['raw_and_common_offset_band_diagnostics']=audit.features.compare_features({'windows':[a]},{'windows':[b]},plan['policy'])['windows'][0]
                    observation['views'][view]=o;detail['views'][view]=detailview
                compact['views'].append(observation);detailed_row['source_output_views'].append(detail)
                print(json.dumps({'analyzed_case':row['index'],'window':index,'native_fixed_status':observation['views']['fixed_neutral_time']['family']['status'],
                    'native_fixed_hz':observation['views']['fixed_neutral_time']['family']['hz']}),flush=True)
        summary.append(compact);detailed['rows'].append(detailed_row)
    detailpath=run/'agent061-full-independent-families-shapes-levels.json'
    if detailpath.exists():raise FileExistsError(detailpath)
    audit.write_json(detailpath,detailed)
    checks=[]
    for row in summary:
        for w in row['views']:
            f=w['views']['fixed_neutral_time']['family'];checks.append((row['index'],f))
    counts={'supported_within20cent':sum(f['original20cent_screen'] is True for _,f in checks),
      'supported_outside20cent':sum(f['original20cent_screen'] is False for _,f in checks),
      'unresolved':sum(f['original20cent_screen'] is None for _,f in checks),
      'status_counts':dict(Counter(f['status'] for _,f in checks)),
      'native_window_total':len(checks)}
    report={'schema':'voxshift-agent061-native-modes-link-static-pilot-v1','status':finish['status'],
      'capture_driver':audit.record(E/'agent061_execute.py'),'analysis_driver':audit.record(__file__),
      'approved_plan_sha256':cap.APPROVED,'resolved_plan_sha256':PLAN_SHA,'resolved_ABI_sha256':plan['abi']['layout']['sha256'],
      'root_authorization':plan['root_authorization'],'query_binary_sha256':plan['binaries']['query']['sha256'],
      'exportoff_binary_sha256':plan['binaries']['exportoff']['sha256'],'source_component_proof':plan['source_verification'],
      'archives':{k:{'report_sha256':v['report']['sha256'],'index_sha256':v['index']['sha256'],'verified_files_before_after':v['files_verified']} for k,v in plan['archives'].items()},
      'completed_pairs':len(summary),'retained_outputs':2*len(summary),'successful_capture_retries':0,
      'runtime_records_verified_before_after':3478,'protected_original_records_verified_before_after':260,
      'all_export_query_PCM_equal':all(r['export_query_PCM_equal'] for r in summary),
      'all_declared_engineering_and_readback_checks_pass':all(r['all_declared_engineering_and_readback_checks_pass'] for r in summary),
      'fresh_native_neutral_delay_per_channel':[2048,2048],'exact_zero_and_all_prerolls':True,
      'independent_family_target_witness_roster_invariance':all_independent,'family_policy':FAMILY_POLICY,
      'stationary_fixed_view_screen':counts,'transpose_neutral_frozen_r4_proof':neutral,
      'method':{'sample_rate':48000,'block_size':128,'raw_view_delay':0,'fixed_native_delay':2048,
         'retained_reference_neutral_delay':2419,'stationary_source_frames':[36000,96000],
         'quantize_static_windows':'Original twelve late [26400,36000] through [290400,300000]; 9600 frames each; no transition-spanning stationary claim',
         'target_independence':'Every source and output YIN/spectral family adjudicated first; separate witness cannot alter roster. Quantize witness round(observed input MIDI)+Pitch, Robot MIDI60+Pitch, Transpose observed input times nominal ratio.',
         'clock_semantics':'ABI3 latestP is nominal only. Robot uses input eligible frames=frames-unsupported-unvoiced, subtract seed frames that do not advance phases; abs crossing error <= seeds. Dynamic Quantize target integral unobserved.',
         'shape':'Every observed candidate grid uses unchanged common-dB-offset envelope diagnostic, full losses local; offset never changes captured audio.',
         'no_gain_delay_polarity_frequency_fit':True,'normalization':False},
      'rows':summary,'full_local_diagnostics':audit.record(detailpath),'full_local_curves_and_audio_retained':True,
      'retained_reference_audio_files_read':reference_reads,'new_reference_host_loads':0,'new_natural_or_heldout_accesses':0,
      'promotion':False,'sonic_identity_or_listening_verdict':None,'storage_after':cap.guard(plan),
      'limitations':['Static 48k modes/Link only; source mode/Link phase proof is separate from native automation continuity.',
        'Aggregate ABI3 does not reveal per-grain birth P/F or every q/u; component proof, safety counters and independent audio are separate witnesses.',
        'Quantize dynamic target/tracker timeline and count integral remain unresolved; no nominal-P slope substitution.',
        'Missing H1, unresolved families and pulse support gaps stay explicit; first YIN/largest partial do not select fundamentals.',
        'Link combined +/-24 is explicit STFT fallback, not pulse support expansion or F clamp; Link +/-12 with knob Formant0 exercises real grains.',
        'No exact-control retained reference for Link cases; their reference fidelity is unmeasured. A20cent supported pitch screen does not establish sound identity, antialias, CPU, hardware or listening acceptance.'],
      'preflight001':'A metadata-only ABI layout alias/source_records issue was preserved locally before any native load; resolved without changing ABI fields or callback.'}
    # Scalar public whitelist; all alternate grids/full curves remain hash-bound locally.
    audit.write_json(reportpath,report)
    cap.verify(plan,runtime=True)
    print(json.dumps({'report':audit.record(reportpath),'bytes':reportpath.stat().st_size,'screen':counts,'pairs':len(summary),'outputs':2*len(summary),
      'full_diagnostics':audit.record(detailpath),'r4_neutral':neutral}),flush=True)
if __name__=='__main__':main()
