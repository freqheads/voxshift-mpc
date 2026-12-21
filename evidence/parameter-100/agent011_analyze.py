#!/usr/bin/env python3
"""Retained C010 evidence only; independent shared pitch-family diagnostics."""
from pathlib import Path
import importlib.util
import json
import math
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'evidence/parameter-100'
spec=importlib.util.spec_from_file_location('agent011_capture_adapter',E/'agent011_execute.py')
adapter=importlib.util.module_from_spec(spec);spec.loader.exec_module(adapter)
audit=adapter.audit
from parameter100_pitch_family import measure_pitch_family
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import rms
from dsp_lab.provenance import toolchain,write_json
import numpy as np

CAPTURE_SHA='b2968057a11179c9be9ec0af7d4256085d143bff2f17e4414e56f34fa702cfe0'


def compact_fit(fit):
    return {k:v for k,v in fit.items() if not isinstance(v,list)}


def compact_grid(grid):
    keys=('frequency_hz','prominent_harmonic_indices','prominent_index_gcd','fundamental_prominent',
          'raw_odd_h1_h3_etc_mean_square','raw_even_h2_h4_etc_mean_square','raw_odd_minus_even_db',
          'max_odd_harmonic_db_relative_to_strongest_grid_harmonic',
          'matched_retained_spectral_power_fraction','weighted_spectral_grid_rms_residual_bins',
          'spectral_grid_coherent','primitive_family_supported','status')
    return {**{k:grid[k] for k in keys},'first_eight_harmonic_levels_dbfs':grid['harmonic_levels_dbfs'][:8]}


def tracker_component(plan,run,local):
    # Root explicitly authorized exact-header Tracker-only diagnostics after stop;
    # no effect/plugin library is loaded and no output capture is created.
    source=E/'agent011-tracker-probe.cpp'
    header=Path('/private/tmp/voxshift-p100-models/C010/project/src/LegacyEngine.h')
    expected=next(i for i in json.loads(audit.checked(plan['query_build']).read_text())['source_files']
                  if i['path']==str(header))
    audit.checked(expected)
    binary=local/'tracker-only-probe'
    command=['/usr/bin/c++','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
             '-std=c++17','-O2','-Wall','-Wextra',str(source),'-o',str(binary)]
    compiled=subprocess.run(command,capture_output=True,text=True,check=False)
    write_json(local/'tracker-compile.json',{'command':command,'returncode':compiled.returncode,
               'stdout':compiled.stdout,'stderr':compiled.stderr,'source':audit.record(source),'header':expected})
    if compiled.returncode: raise RuntimeError('Component-only tracker compile failed')
    rows=[]
    for name,expected_input in plan['inputs'].items():
        path=run/'inputs'/(name+'.wav')
        audio=read_float32_stereo(path,48000)
        if adapter.digest_pcm(audio)!=expected_input['pcm_sha256']:
            raise ValueError('Retained public tracker input differs')
        raw=local/(name+'.mono.f32')
        with raw.open('xb') as f:f.write(audio[:,0].astype('<f4').tobytes())
        result=subprocess.run([str(binary),str(raw)],capture_output=True,text=True,check=False)
        if result.returncode:raise RuntimeError('Component-only tracker diagnostic failed')
        full=json.loads(result.stdout)
        write_json(local/(name+'-tracker-full.json'),full)
        cmnd=full.pop('snapshot_cmnd')
        eligible=[(v,i) for i,v in enumerate(cmnd) if 12<=i<184]
        first=next((i for i in range(12,184) if cmnd[i]<.15),None)
        row={'profile':name,'input_hz':plan['policy']['profiles'][name]['f0_hz'],
             'input':audit.record(path),'input_pcm_sha256':expected_input['pcm_sha256'],
             'raw_input':audit.record(raw),'native_component':full,
             'snapshot_first_threshold_crossing_in_original_range':first,
             'snapshot_best_cmnd_original_threshold_range':{'lag':min(eligible)[1],'value':min(eligible)[0]},
             'boundary_cmnd_lags_181_through_186':{str(i):cmnd[i] for i in range(181,187)},
             'full_local':audit.record(local/(name+'-tracker-full.json'))}
        rows.append(row)
    audit.checked(expected)
    return {'schema':'voxshift-agent011-exact-C010-Tracker-component-v1',
            'root_followup_authorization':'Source/own Tracker component diagnose65 boundary; small exact C++ Tracker-only probe on same public recipe allowed; no VST host/reference; no template/source changes.',
            'probe_source':audit.record(source),'probe_binary':audit.record(binary),
            'compile_record':audit.record(local/'tracker-compile.json'),'unchanged_header':expected,
            'native_plugin_loads':0,'native_plugin_renders':0,'component_only_executions':len(rows),
            'sample_rate':48000,'decimation':4,'tracker_hi_lag':184,'threshold_scan_lags_inclusive':[12,183],
            'true_65_hz_decimated_period':48000/(4*65),'last_threshold_scan_frequency_hz':48000/(4*183),
            'largest_discrete_selected_lag_frequency_hz':48000/(4*184),
            'rows':rows,
            'interpretation':'Tracker threshold search excludes lag184 itself; a prior subthreshold lag may descend to184, but 65Hz has true decimated period184.615 outside computed range. The retained H65 snapshot shows whether threshold is reached before the exclusion; exact Tracker public output establishes rejection over the full clip.',
            'safe_range_recommendation':'Do not claim65..1000Hz qualification. If separately authorized, continue finite public qualification at125/250/500Hz; inspect1000Hz component result for strict-domain overrun before including it. Component support alone is not native pulse-path qualification.'}


def main():
    # All reads below are exact own-source C010 public inputs/retained outputs.
    import hashlib
    adapter.digest_pcm=lambda a:hashlib.sha256(a.astype('<f4').tobytes()).hexdigest()
    plan,run,auth=adapter.auth_checks(CAPTURE_SHA)
    audit.verify_sources(plan,runtime=True)
    local=run/'agent011-posthoc-analysis'
    if local.exists():raise FileExistsError('Posthoc analysis already exists; no overwrite')
    local.mkdir()
    before=audit.guard(plan)
    records=[audit.record(Path(__file__)),audit.record(E/'agent011-tracker-probe.cpp'),
             audit.record(ROOT/'comparison/parameter100_pitch_family.py')]
    component=tracker_component(plan,run,local)
    write_json(E/'agent011-tracker-boundary.json',component)
    rows=[]
    for index in (0,19,22,23):
        case=plan['cases'][index]
        directory=run/f'{index:03d}-{case["id"]}'
        result=json.loads((directory/'pair-result.json').read_text())
        feature=json.loads(audit.checked(result['features']).read_text())
        source=read_float32_stereo(run/'inputs'/(case['profile']+'.wav'),48000)
        outputs=[]
        for output in result['outputs']:
            path=audit.checked(output['audio']);audit.checked(output['manifest'])
            audio=read_float32_stereo(path,48000)
            if adapter.digest_pcm(audio)!=output['pcm_sha256'] or len(audio)!=156000:
                raise ValueError('Output PCM/length identity differs')
            raw={'peak_per_channel':np.max(np.abs(audio),axis=0).astype(float).tolist(),
                 'rms_per_channel':[float(rms(audio[:,ch])) for ch in range(2)],
                 'dc_per_channel':np.mean(audio.astype(float),axis=0).tolist(),
                 'at_or_above_unit_samples':np.sum(np.abs(audio)>=1,axis=0).astype(int).tolist()}
            if any(raw[key]!=feature['full'][key] for key in raw):
                raise ValueError('Independent reread raw levels differ from retained features')
            outputs.append({'kind':output['kind'],'audio':output['audio'],'pcm_sha256':output['pcm_sha256'],
                            'independently_reread_frames':len(audio),'finite':bool(np.isfinite(audio).all()),
                            'raw':raw})
        # audio is the retained query output; independent primitive family
        # interpretation uses all existing YIN alternatives, no target selection.
        first,last=feature['observed_window']
        family=measure_pitch_family(audio,48000,pitch_observation=feature['pitch_observation'],
                                    start_frame=first,stop_frame=last,channel=0,
                                    intended_frequency_hz=feature['expected_pitch_hz'])
        family_path=local/f'{index:03d}-pitch-family-full.json'
        write_json(family_path,family)
        c=result['raw_counters']
        exact=c010_invariant=audit.invariant_checks(c,case,len(audio))
        if exact!=result['engineering_invariants']:raise ValueError('Independent invariant recomputation differs')
        rows.append({'index':index,'id':case['id'],'case':case,'result':audit.record(directory/'pair-result.json'),
                     'features_full_local':result['features'],'new_continuation_pair':index==0,
                     'export_query_audio_byte_equal':result['export_query_audio_byte_equal'],
                     'outputs':outputs,'reported_delay_samples':result['reported_delay_samples'],
                     'raw_counters':c,'engineering_invariants':exact,'engineering_failures':adapter.engineering_failures(result),
                     'no_gain_or_alignment_fit':True,'input_peak':float(np.max(np.abs(source))),
                     'silent_preroll_first12000_peak':float(np.max(np.abs(audio[:12000]))),
                     'last4800_frames_peak':float(np.max(np.abs(audio[-4800:]))),
                     'first_yin_hz':feature['pitch_observation']['frequency_hz'],
                     'all_yin_candidates':feature['pitch_observation']['candidates'],
                     'primitive_family_status':family['status'],
                     'adjudicated_fundamental_hz':family['adjudicated_fundamental_hz'],
                     'supported_primitive_family_candidates_hz':family['supported_primitive_family_candidates_hz'],
                     'candidate_grids':[compact_grid(g) for g in family['all_yin_candidate_grids']],
                     'intended_grid_separate_witness':compact_grid(family['intended_grid_witness']),
                     'full_family_local':audit.record(family_path),
                     'envelope_fits_separate_fixed_grids':[{'frequency_hz':f['frequency_hz'],
                         'relative_to_expected':f['relative_to_expected'],'shape_fit':compact_fit(f['shape_fit'])}
                         for f in feature['fixed_spectral_family_witnesses']],
                     'unity_unfitted_delayed_input_error':feature.get('unity_unfitted_delayed_input_error'),
                     'input_timing':feature['input_timing'],'output_timing':feature['output_timing']})
    for record in records:audit.checked(record)
    adapter.auth_checks(CAPTURE_SHA);audit.verify_sources(plan,runtime=True)
    finish=run/'agent011-continuation/execution-finished.json'
    report={'schema':'voxshift-agent011-c010-failed-grid-qualification-v1',
            'status':'stopped_first_engineering_failure_no_retry',
            'objective':'Actual C010 pulse coverage, safety/fallback, primitive-family and envelope evidence; retain all failures and ambiguity.',
            'plan':audit.record(audit.PLAN),'continuation_authorization':audit.record(auth),
            'old_authorization_unchanged':audit.record(run/'authorization.json'),
            'execution_driver':audit.record(E/'agent011_execute.py'),'analysis_sources':records,
            'runtime':plan['runtime'],'runtime_guard_records_verified_before_after_capture_and_analysis':3478,
            'python':sys.executable,'dsp_lab':toolchain(),'query_build':plan['query_build'],
            'exportoff_build':plan['exportoff_build'],'binaries':plan['binaries'],
            'capture_finish':audit.record(finish),'capture_finish_record':json.loads(finish.read_text()),
            'authorized_new_pairs':42,'attempted_new_pairs':1,'retained_new_outputs':2,
            'untouched_prior_smoke_pairs':3,'total_complete_C010_pairs':4,'total_retained_C010_outputs':8,
            'unrun_indices':[i for i in range(45) if i not in (0,19,22,23)],
            'first_failed_index':0,'capture_retries':0,'tracker_component':audit.record(E/'agent011-tracker-boundary.json'),
            'rows':rows,'storage_before_analysis':before,'storage_after_analysis':audit.guard(plan),
            'reference_accesses':0,'natural_or_heldout_accesses':0,'C006_measurements_pooled':False,
            'qualification_limits':[
                'The full45case native grid is incomplete:41 cases remain unrun; H65 native pulse coverage failed.',
                'H65 fixed_gain_bound false is a sentinel/no-observation consequence (minimum1e30, maximum0), not an observed excessive gain.',
                'H65 zero safety counts are vacuous for an unused pulse path; pitch/envelope there describe fallback only.',
                'Three H250 pilots demonstrate real pulse contributions and zero recorded safety failures, but no pulseZeroSamples were exercised.',
                'ABI counters aggregate each entire clip; no per-sample eligibility or per-grain local read trace exists.',
                'Shape fits profile one explicit common dB offset; raw stored levels and peaks remain unfitted; sparse/alternate grids retained.',
                'Primitive grids use retained12strongest spectral peaks and fixed floors; unresolved results remain unresolved.',
                'Shifted H250 peaks exceed unity; no output normalization, limiter, clipping, listening or reference-fidelity acceptance is claimed.']}
    target=E/'agent011-report.json'
    if target.exists():raise FileExistsError(target)
    write_json(target,report)
    print(json.dumps({'report':audit.record(target),'tracker':audit.record(E/'agent011-tracker-boundary.json'),
          'families':[(r['index'],r['primitive_family_status'],r['adjudicated_fundamental_hz']) for r in rows],
          'component':[(r['profile'],r['native_component']['voiced_samples'],
             r['native_component']['minimum_voiced_hz'],r['native_component']['maximum_voiced_hz']) for r in component['rows']]}),flush=True)


if __name__=='__main__':main()
