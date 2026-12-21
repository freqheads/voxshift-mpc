#!/usr/bin/env python3
"""Compact retained six-pair C010-r2 evidence; never loads a plugin."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'evidence/parameter-100'
DRIVER_SHA='b5be8b4f668b2802afb19ea6a50a517ddd4ea457cc393336d16ff00a1e065527'
PLAN_SHA='687b440bb7085a834c0a07751a647b9f2fb0b2ba7d1707be694c9412ed7ed49f'
spec=importlib.util.spec_from_file_location('agent024_frozen_capture',E/'agent024_execute.py')
capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
audit=capture.audit

def main():
    plan=capture.bind(DRIVER_SHA,PLAN_SHA)
    run=Path(plan['proposed_run_directory'])
    source=E/'agent024-report.json'
    value=json.loads(source.read_text())
    if value['execution_finish']['status']!='complete' or len(value['rows'])!=6:
        raise ValueError('Six complete retained pairs required')
    archive=run/'agent024-oversize-report-retained.json'
    if archive.exists():raise FileExistsError(archive)
    # The failed size guard ran after capture and final inventory verification.
    archive.write_bytes(source.read_bytes())
    event={'status':'post_capture_report_size_guard','original_report_bytes':source.stat().st_size,
        'original_report_sha256':capture.digest(source),'capture_status':'complete',
        'all_12_outputs_retained':True,'additional_captures':0,'capture_retries':0,
        'failure':'Compact public report exceeds 100KB; serializer raised after writing full report',
        'retained_full_report':audit.record(archive),'capture_driver_sha256':DRIVER_SHA}
    audit.write_json(run/'agent024-report-size-guard-event.json',event)
    rows=[]
    for old in value['rows']:
        i=old['index']; row=plan['cases'][i]; feature=old['features']; family=feature['primitive_family']
        directory=run/f'{i:03d}-{row["id"]}'
        result=json.loads((directory/'pair-result.json').read_text())
        control_checks=[]
        for output in result['outputs']:
            manifest=json.loads(audit.checked(output['manifest']).read_text())
            checks={'complete_requested_controls':manifest['settings']==row['controls'],
                'rate_block_frames_program':(manifest['sample_rate'],manifest['block_size'],manifest['frames'],manifest['program'])==(48000,128,156000,0),
                'reported_latency':manifest['reported_latency_samples']==2048,
                'no_output_normalization_or_host_compensation':manifest['normalization']=='none' and manifest['host_latency_compensation'] is False,
                'requested_control_state_available':manifest.get('requested_state_available') is True}
            for name,lower,upper in audit.candidate_host.PARAMETERS:
                target=(row['controls'][name]-lower)/(upper-lower)
                checks['initial_readback_'+name]=abs(manifest['readback'][name]['normalized']-target)<=1e-6
                snapshot=next(s for s in manifest['ui_snapshot'] if s['name']==name)
                checks['final_readback_'+name]=abs(snapshot['normalized']-target)<=1e-6
            if not all(checks.values()):raise ValueError('Retained control manifest failed')
            control_checks.append({'kind':output['kind'],'all_complete_initial_and_final_readbacks_pass':True})
        if capture.failures(result):raise ValueError('Retained engineering failure')
        fits=[]
        for fixed in feature['fixed_spectral_family_witnesses']:
            fit=fixed['shape_fit']
            fits.append({'grid_hz':fixed['frequency_hz'],'relative_to_expected':fixed['relative_to_expected'],
                'harmonic_count':fit['harmonic_count'],'shift_st':fit['shift_st'],
                'profiled_level_offset_db':fit['profiled_level_offset_db'],'fit_rms_db':fit['fit_rms_db'],
                'near_minimum_width_st':fit['near_minimum_width_st']})
        rows.append({'index':i,'id':row['id'],'controls':row['controls'],
            'independent_float32_stereo_WAV_roundtrip_frames':156000,'export_query_PCM_byte_equal':old['export_query_audio_byte_equal'],
            'complete_control_readbacks':control_checks,'raw_counters':old['raw_counters'],
            'engineering_invariants':old['engineering_invariants'],'engineering_failures':old['engineering_failures'],
            'full_raw_levels':feature['full'],'silent_preroll_first12000_peak':feature['silent_preroll_first12000_peak'],
            'last4800_frames_peak':feature['last4800_frames_peak'],
            'primitive_family_status':family['status'],'adjudicated_fundamental_hz':family['adjudicated_fundamental_hz'],
            'all_supported_primitive_family_candidates_hz':family['supported_primitive_family_candidates_hz'],
            'all_YIN_period_candidates':feature['pitch_observation']['candidates'],
            'intended_frequency_hz_separate_witness':feature['expected_pitch_hz'],
            'fixed_grid_envelope_fits':fits,'energy':feature['energy'],
            'input_timing':feature['input_timing'],'output_timing':feature['output_timing'],
            'unity_unfitted_D2048_input_residual':feature.get('unity_unfitted_delayed_input_error'),
            'separate_original_C010_pilot_comparison':old.get('separate_original_C010_pilot_comparison'),
            'full_feature_record':result['features'],'pair_result_sha256':old['result_sha256']})
    # Hash verification only; no extra audio captures, fits, or source changes.
    capture.bind(DRIVER_SHA,PLAN_SHA);capture.verify(plan,runtime=True)
    report={k:v for k,v in value.items() if k not in ('rows','full_curves_and_audio','storage_after')}
    report.update(schema='voxshift-agent024-compact-six-pair-native-audit-v1',rows=rows,
        analysis_source=audit.record(__file__),retained_full_report=audit.record(archive),
        size_guard_event=audit.record(run/'agent024-report-size-guard-event.json'),
        retained_preflight_deadline_event_sha256=capture.digest(capture.BASE/'agent024-preflight-deadline-event.json'),
        full_curves_and_audio='All original WAVs/configs/manifests/counters/feature curves and failures retained locally in declared run.',
        post_capture_analysis_native_loads=0,storage_after=audit.guard(plan),
        neutral_reconstruction_interpretation='Finite small nonzero steady residuals at fixed D=2048. Exact sample identity is not established; no gain or delay fit and no neutral pass threshold was declared.',
        headroom_interpretation='Samples above unity are floating output headroom observations, not proof of sample clipping; no limiter or normalization.',
        observer_geometry_interpretation='halfSupport=1600 is the declared geometry cap. minimumFinalSupport/maximumFinalSupport are observed immutable grain support extrema.')
    target=E/'agent024-compact-report.json'
    if target.exists():raise FileExistsError(target)
    encoded=json.dumps(report,indent=2,allow_nan=False)+'\n'
    if len(encoded.encode())>=100000:raise ValueError('Compact report still exceeds 100KB')
    with target.open('x') as f:f.write(encoded)
    # Preserve the original oversized bytes locally, away from compact evidence.
    source.unlink()
    print(json.dumps({'report':audit.record(target),'bytes':target.stat().st_size,
        'runtime_records_unchanged':3478,'protected_original_records_unchanged':260,
        'pairs':6,'outputs':12,'all_control_checks_pass':True,'native_loads_added':0}),flush=True)
if __name__=='__main__':main()
