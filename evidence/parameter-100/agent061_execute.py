#!/usr/bin/env python3
"""Bounded r5 static modes/Link adapter over the frozen P100 audit and host."""
import argparse
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
E=ROOT/'evidence/parameter-100'
SELF=Path(__file__).resolve()
PRIVATE=Path('/private/tmp/voxshift-p100-models/agent061-private')
PLAN=PRIVATE/'resolved-plan-v2.json'
APPROVED='241bd57b98cf257432bd38492330deeea6c5e67afb198e42deccd775a1564869'
PINS={'agent024_execute.py':'b5be8b4f668b2802afb19ea6a50a517ddd4ea457cc393336d16ff00a1e065527',
      'agent027_execute.py':'f0d0aeb7f19dacf6a0296c26cf1040e51cb9b8eab6999c48edd21b09b476d6fa'}
ARCHIVES={
 'baseline-001':('b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3',1855),
 'agent045-quantize-boundaries-002':('22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2',147),
 'agent051-robot-001':('b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659',391)}
ALIASES={'baseline-001':'baseline-001','agent045-attempt002':'agent045-quantize-boundaries-002','agent051-robot-001':'agent051-robot-001'}

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
for name,want in PINS.items():
    if digest(E/name)!=want:raise ValueError('Frozen adapter differs: '+name)
spec=importlib.util.spec_from_file_location('agent061_frozen027',E/'agent027_execute.py')
existing=importlib.util.module_from_spec(spec);spec.loader.exec_module(existing)
capture=existing.capture
audit=capture.audit
np,write_json=capture.np,capture.write_json
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import band_energy_db
from parameter100_pitch_family import measure_pitch_family,compare_pitch_families,POLICY as FAMILY_POLICY

def pcm(audio):return hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest()
def load(record):return json.loads(audit.checked(record).read_text())

def archive(name):
    root=Path('/private/tmp/voxshift-p100-runs')/name
    report=load({'path':str(root/'report.json'),'sha256':ARCHIVES[name][0]})
    if report['status']!='complete_measured_baseline' or not report['source_runtime_inputs_unchanged']:
        raise ValueError('Complete immutable archive required')
    audit.checked({'path':str(root/'plan.json'),'sha256':report['plan_sha256']})
    index=json.loads((root/'artifacts.json').read_text())
    if len(index['files'])!=ARCHIVES[name][1]:raise ValueError('Archive file count differs')
    for rel,want in index['files'].items():audit.checked({'path':str(root/rel),'sha256':want})
    return report,json.loads((root/'plan.json').read_text()),audit.record(root/'artifacts.json')

def verify(plan,*,runtime=False):
    capture._verify(plan,runtime=runtime)
    approved=load(plan['approved_prospective_plan'])
    if plan['cases']!=approved['cases'] or len(plan['cases'])!=14:raise ValueError('Exact approved fourteen cases required')
    for key in ['root_authorization','source_verification','geometry','protection_inventory','execution_driver']:
        audit.checked(plan[key])
    for key in ['query_build','exportoff_build']:
        if plan[key]!=approved[key]:raise ValueError('Approved build differs')
        build=load(plan[key]);prov=load(build['model_provenance'])
        for rec in [prov['generator'],prov['template'],prov['geometry_contract'],prov['parent_build_report'],
                    prov['parent_model_provenance'],prov['builder_helper'],*prov['derivation_inputs']]:audit.checked(rec)
    layout=load(plan['abi']['layout']);capture.validate_layout(layout)
    if layout['observation_bytes']!=800:raise ValueError('ABI size differs')
    frozen_layout=load(approved['abi'])
    for key in ['version','pointer_bytes','observation_bytes','observation_alignment','effect_bytes','effect_object_offset','effect_object_semantics','fields','probe_binary']:
        if layout[key]!=frozen_layout[key]:raise ValueError('Resolved ABI changed field: '+key)
    if layout['observation_header']['sha256']!=frozen_layout['observation_header']['sha256']:raise ValueError('ABI header alias differs')
    for rec in layout['source_records']+[layout['observation_header'],layout['probe_binary']]:audit.checked(rec)
    protected=load(plan['protection_inventory'])
    if len(protected['files'])!=260:raise ValueError('Protected inventory differs')
    for rec in protected['files']:audit.checked(rec)
    for name,records in plan['archives'].items():
        audit.checked(records['report']);audit.checked(records['plan']);audit.checked(records['index'])
        if runtime:archive(name)
    for rec in plan['archive_inputs'].values():audit.checked(rec)

audit.verify_sources=verify
_guard=audit.guard
def guard(plan,extra=0):
    # The unchanged audit's pair guard assumes 156k; QBOUND is 348k.
    return _guard(plan,max(extra,2*348000*8+65536) if extra else 0)
audit.guard=guard

def archived_fixture(name,policy):
    plan=json.loads(PLAN.read_text());expected=plan['inputs'][name]
    data=read_float32_stereo(audit.checked(plan['archive_inputs'][name]),48000)
    if len(data)!=expected['frames'] or pcm(data)!=expected['pcm_sha256']:raise ValueError('Bound public source differs')
    return data,expected['preparation']
audit.features.fixture=archived_fixture

def levels(audio):return existing.levels(audio)

def describe(audio,source,row,policy):
    profile=row['profile'];full=levels(audio)
    pitch={'frequency_hz':None,'candidates':[],'dominant_spectral_partials':[]}
    if row['index']>1:
        win=policy['quantize_boundary_measurement_policy']['QBOUND']['source_time_plateau_frames'][0] if profile=='QBOUND' else [36000,96000]
        pitch=audit.features._pitch_observation(audio,win[0]+2048,win[1]+2048,policy)
    result={'full':full,'pitch_observation':pitch,'first_yin_delta_from_expected_cents':None,
       'silent_preroll_peak':float(np.max(np.abs(audio[:12000]))),
       'last4800_peak':float(np.max(np.abs(audio[-4800:]))),
       'input_timing':audit.timing(source),'output_timing':audit.timing(audio),
       'raw_levels_first2048':levels(audio[:2048]),'fixed_D':2048}
    if profile=='IMPULSE':
        result['impulse_delay_per_channel']=[int(np.argmax(np.abs(audio[:,ch])))-12000 for ch in range(2)]
        result['impulse_peak_frames_per_channel']=[int(np.argmax(np.abs(audio[:,ch]))) for ch in range(2)]
    if profile not in ['IMPULSE','ZERO']:
        result['body_raw']=levels(audio[14048:110048]);result['steady_raw']=levels(audio[38048:98048])
    return result
audit.describe=describe

def invariants(c,row,frames):
    controls=row['controls'];pn=2**(controls['Pitch']/12)
    fn=2**((controls['Formant']+controls['Pitch']*controls['Link'])/12)
    pulse=row['expected_path']=='pulse'
    global_checks={'fixed_cursor':c['samples']==c['sourceTicks']==c['inputClock']==frames and c['sourceClock']==frames-2048,
      'zero_time_discontinuities':c['sourceTimeDiscontinuities']==0,
      'nominal_latestP_only':abs(c['latestP']-pn)<=1e-7,'effective_latestF':abs(c['latestF']-fn)<=1e-7,
      'delay_rate_history':c['delay']==2048 and c['rate']==48000 and c['historySamples']==32768,
      'no_overflow_invalid_rate':c['counterOverflowResets']==c['invalidRateSamples']==0,
      'anchor_age_bound':c['maximumAnchorAge']<=801+1e-7,
      'source_excursion_bound':c['maximumReadExcursion']<=1601+1e-7,
      'support_bound':c['halfSupport']<=1600+1e-7 and c['maximumKernelAbsOffset']<=c['halfSupport']+1e-7}
    per=[]
    for ch in range(2):
        active=frames-c['unsupportedSamples'][ch]-c['unvoicedSamples'][ch]
        v={'channel':ch,'qualified_fallback_safe_partition':c['qualifiedSamples'][ch]+c['fallbackSamples'][ch]+c['safetyZeroSamples'][ch]==frames,
          'zero_stencil_capacity_support_failures':all(c[k][ch]==0 for k in ['staleReads','futureReads','capacityFailures','anchorAgeFailures','supportBoundFailures','missingEpochBirths','safetyZeroSamples','divisionGuards','lowWeightSamples','lateFinalizations']),
          'queue_bound':c['maximumGrains'][ch]<1024,
          'input_eligible_samples':active,'input_eligible_clock_semantics':'frames - mutually exclusive unsupportedSamples - unvoicedSamples; never delayed qualifiedSamples',
          'finalized_birth_partition':c['finalizedGrains'][ch]==c['synthesisCrossings'][ch]+c['seeds'][ch],
          'input_partition_valid':0<=active<=frames and active>=c['seeds'][ch]}
        if pulse:
            v.update(actual_grains_qualified=c['qualifiedSamples'][ch]>0 and c['grainContributions'][ch]>0 and c['finalizedGrains'][ch]>0,
              exact_used_A1=c['minimumPulseGain'][ch]==c['maximumPulseGain'][ch]==1,
              actual_support_bound=0<c['minimumFinalSupport'][ch]<=c['maximumFinalSupport'][ch]<=1600+1e-7,
              read_requests_present=c['readRequests'][ch]>0)
        if controls['Mode']==0 and pulse:
            v['transpose_phase_count_bound']=abs(c['synthesisCrossings'][ch]-pn*c['analysisCrossings'][ch])<=(pn+1)*c['seeds'][ch]+1e-7
        if controls['Mode']==2:
            hz=440*2**((60+controls['Pitch']-69)/12)
            expected=hz*(active-c['seeds'][ch])/48000
            v.update(robot_input_clock_expected_crossings=expected,robot_input_clock_count_bound=abs(c['synthesisCrossings'][ch]-expected)<=c['seeds'][ch]+1e-7,
                     robot_input_clock_error=c['synthesisCrossings'][ch]-expected,
                     robot_eligible_time_seconds=active/48000)
        if controls['Mode']==1:
            # Without a tracker/target timeline the dynamic integral is unobservable.
            v['quantize_dynamic_count_status']='UNRESOLVED: ABI3 exposes no per-sample accepted tracker/quantized target; latestP remains nominal'
        if row['index']>=12:
            v['extreme_explicit_unsupported_fallback']=c['unsupportedSamples'][ch]>0 and c['fallbackSamples'][ch]>0
        per.append(v)
    return {'global':global_checks,'per_channel':per,'qualification':'Declared component safety and effective-mode clocks; no nominal-P slope gate in Robot or Quantize'}
audit.invariant_checks=invariants

def control_checks(result,row):
    checks=[]
    for output in result['outputs']:
        m=load(output['manifest'])
        good=(m['settings']==row['controls'] and (m['sample_rate'],m['block_size'],m['frames'],m['program'])==(48000,128,row['frames'],0)
          and m['reported_latency_samples']==2048 and m['normalization']=='none' and m['host_latency_compensation'] is False and m.get('requested_state_available') is True)
        for name,lower,upper in audit.candidate_host.PARAMETERS:
            target=(row['controls'][name]-lower)/(upper-lower)
            snap=next(s for s in m['ui_snapshot'] if s['name']==name)
            good=good and abs(m['readback'][name]['normalized']-target)<=1e-6 and abs(snap['normalized']-target)<=1e-6
        checks.append({'kind':output['kind'],'all_control_lifecycle_readbacks':bool(good)})
    return checks

def bind(source_sha,plan_sha):
    if digest(SELF)!=source_sha or digest(PLAN)!=plan_sha:raise ValueError('External adapter/plan pins differ')
    audit.PLAN,audit.PLAN_SHA,audit.__file__=PLAN,plan_sha,str(SELF)
    plan=audit.load_plan()
    if plan['execution_driver']!=audit.record(SELF):raise ValueError('Resolved adapter differs')
    audit.AUTHORIZATION=audit.checked(plan['root_authorization']).read_text()
    return plan

def prepare(source_sha):
    if digest(SELF)!=source_sha or PLAN.exists():raise ValueError('Source pin differs or once-only plan exists')
    approved=load({'path':str(E/'agent060-prospective-plan.json'),'sha256':APPROVED})
    parent=json.loads((capture.BASE/'agent024-resolved-execution-plan-private.json').read_text())
    plan=copy.deepcopy(parent)
    reports={};policies={};records={}
    for name in ARCHIVES:
        report,oldplan,index=archive(name);reports[name]=report;policies[name]=oldplan['policy']
        root=Path('/private/tmp/voxshift-p100-runs')/name
        records[name]={'report':audit.record(root/'report.json'),'plan':audit.record(root/'plan.json'),'index':index,'files_verified':ARCHIVES[name][1]}
    plan.update(schema='voxshift-agent061-resolved-mode-link-pilot-v1',status='prepared_no_host_loads',cases=approved['cases'],
      proposed_run_directory='/private/tmp/voxshift-p100-runs/agent061-c010-r5-modes-link-001',
      query_build=approved['query_build'],exportoff_build=approved['exportoff_build'],
      approved_prospective_plan=audit.record(E/'agent060-prospective-plan.json'),root_authorization=audit.record(E/'agent061-root-authorization.txt'),
      source_verification=audit.record(E/'agent060-source-checks.json'),geometry=approved['geometry'],
      execution_driver=audit.record(SELF),archives=records,archive_inputs={},inputs={},reference_captures={},
      planned_query_outputs=14,planned_exportoff_outputs=14,planned_input_count=6,planned_audio_bytes_upper=55000000,
      execution_order=approved['execution'],required_engineering_checks=approved['engineering_checks'],
      scope=approved['interpretation'],limits=[approved['followup_not_in_this_static_pilot'],'No bit-exact target or perceptual/listening verdict'],
      source_records=parent['source_records']+[audit.record(SELF),audit.record(E/'agent027_execute.py')])
    layout=load(approved['abi'])
    build=load(approved['query_build'])
    layout['source_records']=[audit.record(E/'agent060-abi-probe.cpp'),*build['source_files'],*build['framework_files'],audit.record(ROOT/'comparison/parameter100_pulse_observer.py'),audit.record(ROOT/'comparison/parameter100_observer.py')]
    layout['observation_header']=next(rec for rec in load(approved['query_build'])['source_files'] if Path(rec['path']).name=='Parameter100Engine.h')
    layout['frozen_layout_parent']=approved['abi']
    layout['resolution_only']='All ABI fields unchanged; canonical build header record replaces equal-byte template alias; existing callback source record bindings added'
    PRIVATE.mkdir(exist_ok=True);write_json(PRIVATE/'resolved-abi.json',layout)
    plan['abi']['layout']=audit.record(PRIVATE/'resolved-abi.json')
    plan['binaries']={k:load(plan[k+'_build'])['binary'] for k in ['query','exportoff']}
    if [plan['binaries'][k]['sha256'] for k in ['query','exportoff']]!=['f4b89e20e9b917654c76a5b4b8fc7b43da9ceab5292af7f9d18782083d29d4a8','775f38015905e5637f0fddd22d06daa008c41d1ea7b2c3f0b0150e743aaecfc8']:raise ValueError('Authorized binary identity differs')
    plan['policy']['profiles']={}
    plan['policy']['quantize_boundary_measurement_policy']=policies['agent045-quantize-boundaries-002']['quantize_boundary_measurement_policy']
    for row in plan['cases']:
        name=ALIASES[row['archive']];report=reports[name];profile=row['profile']
        if profile not in plan['inputs']:
            rec=report['inputs'][profile];audio=read_float32_stereo(audit.checked(rec),48000)
            if len(audio)!=row['frames']:raise ValueError('Declared exact original source length differs')
            plan['archive_inputs'][profile]=rec
            plan['inputs'][profile]={'frames':len(audio),'pcm_sha256':pcm(audio),'preparation':{'profile':profile,'original_full_body_archive':name,'sample_rate':48000,'preparation':'Exact retained public stereo input; original levels, body, preroll/tail; no resampling or normalization'},'private':False}
            plan['policy']['profiles'][profile]=policies[name]['profiles'][profile]
        matches=[r for r in report['rows'] if r['profile']==profile and r['controls']==row['controls']]
        if matches:
            tag=sorted(matches,key=lambda r:r['id'])[0]
            ref=report['captures']['reference'][tag['reference_id']]
            if ref['controls']!=row['controls']:raise ValueError('Reference controls differ')
            plan['reference_captures'][str(row['index'])]={'capture':ref,'archive':name,'matched_row_ids':[r['id'] for r in matches],
              'neutral_calibration':report['calibrations']['reference']['neutral']}
    write_json(PLAN,plan)
    verify(plan,runtime=True);storage=guard(plan,plan['planned_audio_bytes_upper'])
    print(json.dumps({'status':'prepared_no_native_loads','driver':audit.record(SELF),'resolved_plan':audit.record(PLAN),
       'root_authorization':plan['root_authorization'],'runtime_records_verified':3478,'protected_records_verified':260,
       'archive_counts':{k:v['files_verified'] for k,v in records.items()},'storage':storage}),flush=True)

def execute(source_sha,plan_sha):
    plan=bind(source_sha,plan_sha);verify(plan,runtime=True)
    run=Path(plan['proposed_run_directory']);audit.initialize(plan)
    completed=[];failure=None;postfailure=None
    try:
        for row in plan['cases']:
            bind(source_sha,plan_sha);audit.pair(plan,row['index'])
            case=run/f'{row["index"]:03d}-{row["id"]}'
            result=json.loads((case/'pair-result.json').read_text())
            errors=capture.failures(result);controls=control_checks(result,row)
            errors += ['manifest.'+c['kind'] for c in controls if not c['all_control_lifecycle_readbacks']]
            feat=load(result['features'])
            if row['profile']=='IMPULSE' and feat['impulse_delay_per_channel']!=[2048,2048]:errors.append('fresh_neutral_both_channel_D2048')
            if row['profile']=='ZERO' and feat['full']['peak_per_channel']!=[0,0]:errors.append('literal_zero')
            if feat['silent_preroll_peak']!=0:errors.append('literal_zero_preroll_no_added_startup')
            write_json(run/f'{row["index"]:03d}-engineering-check.json',{'index':row['index'],'failures':errors,'controls':controls})
            completed.append(row['index'])
            if errors:raise RuntimeError('First engineering failure: '+','.join(errors))
    except BaseException:failure=traceback.format_exc()
    finally:
        try:bind(source_sha,plan_sha);verify(plan,runtime=True);storage=guard(plan)
        except BaseException:postfailure=traceback.format_exc();storage=None
        finish={'status':'complete' if failure is None and postfailure is None else 'stopped_first_engineering_failure',
         'completed_indices':completed,'unrun_indices':[i for i in range(14) if i not in completed],
         'failure':failure,'post_guard_failure':postfailure,'runtime_records_verified_after':3478 if postfailure is None else 0,
         'protected_records_verified_after':260 if postfailure is None else 0,'driver_sha256':source_sha,'plan_sha256':plan_sha,
         'retry_count':0,'storage_after':storage}
        write_json(run/'agent061-execution-finished.json',finish);print(json.dumps(finish),flush=True)
    if failure or postfailure:raise SystemExit(2)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--expected-source-sha',required=True)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--execute-plan-sha')
    a=p.parse_args()
    if a.prepare:prepare(a.expected_source_sha)
    else:execute(a.expected_source_sha,a.execute_plan_sha)
if __name__=='__main__':main()
