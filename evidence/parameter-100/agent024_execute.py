#!/usr/bin/env python3
"""Six once-only approved C010-r2 pairs through the immutable C010 audit."""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'evidence/parameter-100'
SELF = Path(__file__).resolve()
BASE = Path('/private/tmp/voxshift-p100-models/C010-r2')
PLAN = BASE / 'agent024-resolved-execution-plan-private.json'
APPROVED_SHA = 'fc084b93410bac82d09bb675089aa337ca07b23c2711d36b47e054233775743d'
PINS = {
    'agent023-prospective-plan.json': APPROVED_SHA,
    'agent010_execute.py': 'b585a57535a43683779e61b140b12f0e6c14c3858306587950afcfeb2e8d5abc',
    'agent016-execute.py': '6363970f9e4d68ef6bdde831dc437ec6f96ebb4be1425c311eb37c5aaa27fb37',
    'agent010-prospective-plan.json': 'dd791262edc95dc81ad12094b1bfd5a5848a7d9db8d785a17b10c89bd985004f',
}
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
for name, expected in PINS.items():
    if digest(E / name) != expected:
        raise ValueError('Immutable approved artifact differs: ' + name)
spec = importlib.util.spec_from_file_location('agent024_immutable_c010', E/'agent010_execute.py')
c010 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c010)
audit = c010.audit
np, write_json = c010.np, c010.write_json
from parameter100_pitch_family import measure_pitch_family
from parameter100_pulse_observer import validate_layout
from dsp_lab.metrics import band_energy_db
from scipy.signal import periodogram

_verify = audit.verify_sources
def verify(plan, *, runtime=False):
    _verify(plan, runtime=runtime)
    for key in ('approved_prospective_plan', 'root_authorization', 'source_verification', 'geometry', 'protection_inventory'):
        audit.checked(plan[key])
    layout = json.loads(audit.checked(plan['abi']['layout']).read_text())
    validate_layout(layout)
    for item in layout['source_records'] + [layout['observation_header'], layout['probe_binary']]:
        audit.checked(item)
    protected = json.loads(audit.checked(plan['protection_inventory']).read_text())
    if len(protected['files']) != 260:
        raise ValueError('Protected inventory count differs')
    for item in protected['files']:
        audit.checked(item)
    for key in ('query_build', 'exportoff_build'):
        build = json.loads(audit.checked(plan[key]).read_text())
        provenance = json.loads(audit.checked(build['model_provenance']).read_text())
        for item in [provenance['generator'], provenance['template'], *provenance['parent_files']]:
            audit.checked(item)
    if plan['accepted_estimate_hz'] != [60,1100] or len(plan['cases']) != 6:
        raise ValueError('Prospective case/geometry contract differs')
audit.verify_sources = verify

_invariants = audit.invariant_checks
def invariants(c, row, frames):
    result = _invariants(c, row, frames)
    result['global'].update(anchor_age_bound=c['maximumAnchorAge'] <= 801+1e-7,
        source_excursion_bound=c['maximumReadExcursion'] <= 1601+1e-7,
        actual_half_support_bound=c['halfSupport'] <= 1600+1e-7,
        history_capacity=c['historySamples'] == 32768)
    for ch, values in enumerate(result['per_channel']):
        values.update(finalized_grains_present=c['finalizedGrains'][ch] > 0,
            read_requests_present=c['readRequests'][ch] > 0,
            final_support_bound=0 < c['minimumFinalSupport'][ch] <= c['maximumFinalSupport'][ch] <= 1600+1e-7,
            no_late_finalizations=c['lateFinalizations'][ch] == 0,
            pulse_zero_within_qualified=c['pulseZeroSamples'][ch] <= c['qualifiedSamples'][ch])
        if row['index'] == 5:
            values['required_literal_zero_support_exercised'] = c['pulseZeroSamples'][ch] > 0
    return result
audit.invariant_checks = invariants

_describe = audit.describe
def describe(audio, source, row, policy):
    result = _describe(audio, source, row, policy)
    a,b = result['observed_window']
    family = measure_pitch_family(audio, 48000, pitch_observation=result['pitch_observation'],
        start_frame=a, stop_frame=b, channel=0, intended_frequency_hz=result['expected_pitch_hz'])
    result['primitive_family'] = family
    result['full']['peak_dbfs_per_channel'] = [20*math.log10(max(v,1e-30)) for v in result['full']['peak_per_channel']]
    result['full']['headroom_below_unity_db_per_channel'] = [-v for v in result['full']['peak_dbfs_per_channel']]
    result['silent_preroll_first12000_peak'] = float(np.max(np.abs(audio[:12000])))
    result['last4800_frames_peak'] = float(np.max(np.abs(audio[-4800:])))
    band = band_energy_db(audio[a:b],48000,[0,8000,24000],nperseg=4096,noverlap=3072,power_floor=1e-20)
    mean = np.mean(10**(band/10),axis=-1)
    result['energy'] = {'high_band_edges_hz':[8000,24000],
        'high_band_mean_energy_per_channel':mean[1].tolist(),
        'high_band_fraction_of_two_band_energy_per_channel':(mean[1]/np.sum(mean,axis=0)).tolist(),
        'off_grid_policy':'Hann density periodogram, 30..8000 Hz; outside +/-1.5 bins of positive grid harmonics; no frequency fit',
        'off_grid_witnesses':[]}
    freq,power = periodogram(audio[a:b,0],fs=48000,window='hann',detrend=False,scaling='density')
    selected = (freq>=30)&(freq<=8000)
    width=48000/(b-a)
    grids=[('intended_separate',result['expected_pitch_hz'])]
    if family['adjudicated_fundamental_hz'] is not None:
        grids.append(('observed_primitive',family['adjudicated_fundamental_hz']))
    for role,hz in grids:
        harmonic=np.maximum(1,np.floor(freq/hz+.5))
        off=selected&(np.abs(freq-harmonic*hz)>1.5*width)
        total=float(np.sum(power[selected])*width)
        energy=float(np.sum(power[off])*width)
        result['energy']['off_grid_witnesses'].append({'role':role,'grid_hz':hz,
            'off_grid_mean_square':energy,'total_30_to_8000_mean_square':total,
            'off_grid_fraction':energy/total if total else None})
    return result
audit.describe = describe

def failures(result):
    errors=[] if result['export_query_audio_byte_equal'] else ['export_query_audio_byte_equal']
    inv=result['engineering_invariants']
    errors += ['global.'+k for k,v in inv['global'].items() if isinstance(v,bool) and not v]
    for ch in inv['per_channel']:
        errors += ['channel'+str(ch['channel'])+'.'+k for k,v in ch.items() if isinstance(v,bool) and not v]
    return errors

def bind(expected_source, expected_plan=None):
    if digest(SELF) != expected_source:
        raise ValueError('Exact externally pinned adapter SHA required')
    if expected_plan is not None and digest(PLAN) != expected_plan:
        raise ValueError('Exact externally pinned resolved plan SHA required')
    audit.PLAN, audit.PLAN_SHA, audit.__file__ = PLAN, digest(PLAN), str(SELF)
    plan=audit.load_plan()
    if plan['execution_driver'] != audit.record(SELF):
        raise ValueError('Resolved plan driver binding differs')
    audit.AUTHORIZATION=Path(audit.checked(plan['root_authorization'])).read_text()
    return plan

def prepare(expected_source):
    if digest(SELF) != expected_source or PLAN.exists():
        raise ValueError('Source pin differs or resolved plan already exists')
    approved=json.loads((E/'agent023-prospective-plan.json').read_text())
    parent=json.loads(audit.checked(approved['public_fixture_and_analysis_parent']).read_text())
    plan=copy.deepcopy(parent)
    plan.update(schema='voxshift-agent024-resolved-approved-six-pair-execution-v1',
        status='resolved_before_any_native_load',cases=approved['cases'],
        proposed_run_directory=approved['proposed_run_directory'],
        query_build=approved['query_build'],exportoff_build=approved['exportoff_build'],
        approved_prospective_plan=audit.record(E/'agent023-prospective-plan.json'),
        root_authorization=audit.record(E/'agent024-root-authorization.txt'),
        source_verification=approved['source_verification'],geometry=approved['geometry'],
        protection_inventory=audit.record(BASE/'protected-inputs-private.json'),
        execution_driver=audit.record(SELF),accepted_estimate_hz=[60,1100],
        initial_smoke_indices=list(range(6)),planned_input_count=3,planned_query_outputs=6,
        planned_exportoff_outputs=6,planned_audio_bytes_upper=approved['planned_audio_bytes_upper_including_three_inputs']+1048576,
        execution_order=approved['execution_order'],processing=approved['processing'],
        required_engineering_checks=approved['required_engineering_checks'],limits=approved['limits'])
    names=['OBSH65','OBSH250','OBSH1000']
    plan['inputs']={k:parent['inputs'][k] for k in names}
    plan['policy']['profiles']={k:parent['policy']['profiles'][k] for k in names}
    plan['abi']['layout']=approved['abi']
    plan['binaries']={k:json.loads(audit.checked(plan[k+'_build']).read_text())['binary'] for k in ('query','exportoff')}
    if plan['binaries']['query']['sha256'] != 'f309d82386269e3646ae71d69de2ac67b43270378b6eba7077c1e27f27c6c3f0' or plan['binaries']['exportoff']['sha256'] != 'bd426ccd3ab8d371ee93c9329072b80550b99dd3ceea71fec28c7ecb0ac7e62c':
        raise ValueError('Authorized new binaries differ')
    paths=[E/n for n in PINS]+[SELF,ROOT/'comparison/parameter100_pitch_family.py',ROOT/'comparison/parameter100_observer.py']
    plan['source_records']=approved['source_records']+[audit.record(p) for p in paths]
    verify(plan,runtime=True)
    audit.guard(plan,plan['planned_audio_bytes_upper'])
    write_json(PLAN,plan)
    print(json.dumps({'status':'prepared_no_loads','driver':audit.record(SELF),'resolved_execution_plan_sha256':digest(PLAN),
        'approved_plan_sha256':APPROVED_SHA,'root_message_sha256':plan['root_authorization']['sha256'],
        'runtime_records_verified':3478,'protected_records_verified':260}),flush=True)

def compact(value):
    if isinstance(value,dict):
        return {k:compact(v) for k,v in value.items() if k not in ('shift_grid_st','loss_curve_db2','harmonic_levels_dbfs','frequencies_hz','raw_levels_dbfs','spectral_grid_residuals','yin_observation','prominent_harmonic_indices')}
    return [compact(v) for v in value] if isinstance(value,list) else value

def summarize(plan, finish):
    run=Path(plan['proposed_run_directory']); rows=[]
    oldrun=Path('/private/tmp/voxshift-p100-runs/agent010-c010-pulse-grid-run001')
    for row in plan['cases']:
        directory=run/f'{row["index"]:03d}-{row["id"]}'
        resultpath=directory/'pair-result.json'
        if not resultpath.exists():
            continue
        result=json.loads(resultpath.read_text()); feature=json.loads(audit.checked(result['features']).read_text())
        outputs={}
        for output in result['outputs']:
            audio=c010.read_float32_stereo(audit.checked(output['audio']),48000)
            audit.checked(output['manifest'])
            if digest_pcm(audio)!=output['pcm_sha256']:
                raise ValueError('Retained PCM differs')
            outputs[output['kind']]=audio
        entry={'index':row['index'],'id':row['id'],'result_sha256':digest(resultpath),
            'export_query_audio_byte_equal':result['export_query_audio_byte_equal'],'raw_counters':result['raw_counters'],
            'engineering_invariants':result['engineering_invariants'],'engineering_failures':failures(result),
            'reported_delay_samples':result['reported_delay_samples'],'features':compact(feature)}
        if row['index'] < 3:
            oldindex=(19,23,22)[row['index']]; old=oldrun/f'{oldindex:03d}-{row["id"]}'
            comparison=[]
            for kind,audio in outputs.items():
                prior=c010.read_float32_stereo(old/(kind+'.wav'),48000)
                delta=audio.astype(float)-prior.astype(float)
                comparison.append({'kind':kind,'PCM_byte_equal':audio.tobytes()==prior.tobytes(),
                    'maximum_absolute_difference':float(np.max(np.abs(delta))),'rms_difference':float(audit.rms(delta))})
            entry['separate_original_C010_pilot_comparison']=comparison
        rows.append(entry)
    report={'schema':'voxshift-agent024-c010-r2-native-endpoint-pulse-zero-v1','status':finish['status'],
        'approved_plan':plan['approved_prospective_plan'],'resolved_execution_plan_sha256':digest(PLAN),
        'execution_driver':audit.record(SELF),'root_authorization':plan['root_authorization'],
        'runtime_guard_records_verified_before_and_after':3478,'protected_original_records_unchanged':260,
        'query_build':plan['query_build'],'exportoff_build':plan['exportoff_build'],'binaries':plan['binaries'],
        'abi':plan['abi'],'geometry':plan['geometry'],'python':sys.executable,'dsp_lab':plan['dsp_lab'],
        'completed_pairs':len(rows),'retained_outputs':sum(len(list(p.glob('*.wav'))) for p in run.glob('[0-9][0-9][0-9]-*')),
        'rows':rows,'execution_finish':finish,'storage_after':audit.guard(plan),
        'full_curves_and_audio':'Retained locally in the declared run directory; no public PCM hashes.',
        'reference_accesses':0,'natural_or_heldout_accesses':0,'capture_retries':0,
        'qualification_limits':plan['limits']+['Counters are aggregate and do not expose per-grain read slopes or per-sample eligibility.',
            'Correct clocks do not establish sound identity. Primitive-family/envelope/energy/headroom results are separate descriptive evidence.',
            'Envelope fitting profiles one explicit common dB level nuisance; no captured output gain, delay, polarity, or frequency fit.']}
    target=E/'agent024-report.json'
    if target.exists():raise FileExistsError(target)
    write_json(target,report)
    if target.stat().st_size>=100000:raise ValueError('Compact public report exceeds 100KB')
    print(json.dumps({'report':audit.record(target),'report_bytes':target.stat().st_size,'status':report['status'],
        'pairs':len(rows),'outputs':report['retained_outputs']}),flush=True)

def digest_pcm(audio):
    return hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest()

def execute(expected_source, expected_plan):
    plan=bind(expected_source,expected_plan)
    run=Path(plan['proposed_run_directory'])
    audit.initialize(plan)
    completed=[]; failure=None; postfailure=None
    try:
        for i in range(6):
            bind(expected_source,expected_plan)
            audit.pair(plan,i)
            result=json.loads((run/f'{i:03d}-{plan["cases"][i]["id"]}'/'pair-result.json').read_text())
            errors=failures(result)
            write_json(run/f'{i:03d}-engineering-check.json',{'index':i,'failures':errors,'driver_sha256':expected_source})
            completed.append(i)
            if errors:raise RuntimeError('First engineering failure: '+','.join(errors))
    except BaseException:
        failure=traceback.format_exc()
    finally:
        try:
            bind(expected_source,expected_plan); verify(plan,runtime=True); audit.guard(plan)
        except BaseException:
            postfailure=traceback.format_exc()
        finish={'status':'complete' if failure is None and postfailure is None else 'stopped_first_engineering_failure',
            'completed_indices':completed,'unrun_indices':[i for i in range(6) if i not in completed],
            'failure':failure,'post_guard_failure':postfailure,'runtime_records_verified_after':3478 if postfailure is None else 0,
            'protected_original_records_verified_after':260 if postfailure is None else 0,
            'driver_sha256':expected_source,'execution_plan_sha256':expected_plan,'retry_count':0}
        write_json(run/'execution-finished.json',finish)
    summarize(plan,finish)
    if failure or postfailure:raise SystemExit(2)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expected-source-sha',required=True)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare',action='store_true')
    group.add_argument('--execute-plan-sha')
    args=parser.parse_args()
    if args.prepare:prepare(args.expected_source_sha)
    else:execute(args.expected_source_sha,args.execute_plan_sha)
if __name__=='__main__':main()
