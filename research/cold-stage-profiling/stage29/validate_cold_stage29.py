"""Post-capture current29 binding of the maintained stage02 identity gate.

Root supplies only the exact owned synthetic outputs/metadata from this plan.
Stage costs are uninterpretable unless this partner equality/record gate passes.
No clocks, rendering, transport or cost interpretation are added here.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('plain-output','instrumented-output','plain-metadata','instrumented-metadata','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--case-id',choices=('rich-800-p-12','rich-110.5-p+12'),required=True)
    parser.add_argument('--target',choices=('native','device'),required=True)
    args=parser.parse_args();assert not args.output.exists()
    plan_path=HERE/'diagnostic-plan-cold-stage29.json'
    plan=json.loads(plan_path.read_text())
    selected=[case for case in plan['cases'] if case['id']==args.case_id]
    if len(selected)!=1:raise ValueError('Exactly one declared current29 case is required')
    case=selected[0]
    plain=json.loads(args.plain_metadata.read_text());diag=json.loads(args.instrumented_metadata.read_text())
    a=args.plain_output.read_bytes();b=args.instrumented_output.read_bytes()
    checks={'complete_prefix_byte_exact':a==b,'expected_frames':len(a)==len(b)==plan['frames']*8,
            'finite':bool(np.isfinite(np.frombuffer(a,dtype='<f4')).all() and np.isfinite(np.frombuffer(b,dtype='<f4')).all()),
            'same_controls':plain['normalized_controls']==diag['normalized_controls'],
            'same_contract':all(plain[key]==diag[key]==expected for key,expected in
                (('rate',44100),('block',128),('frames',plan['frames']),('latency_samples',0))),
            'callback_count':len(plain['callbacks'])==len(diag['callbacks'])==plan['callback_count'],
            'fp_contract':all(value['fp_environment']['all_observed_round_to_nearest'] and value['fp_environment']['observed_caller_fpcr_preserved'] for value in (plain,diag))}
    checks['fixed_prefix_plan']=(plan['rate'],plan['block'],plan['callback_count'],plan['frames'])==(44100,128,128,16384)
    checks['declared_launch_modes']=plan['launch_modes']=={'native':'unbound','device':'taskset-c0'}
    if args.target=='device':
        checks['both_partner_core0_endpoints']=all(
            len(value['callbacks'])==len(value.get('cpu_boundaries',[]))==plan['callback_count']
            and all(len(callback)==4 and callback[2:]==[0,0] and boundary==[0,0]
                    for callback,boundary in zip(value['callbacks'],value['cpu_boundaries']))
            for value in (plain,diag))
    physical=np.asarray([case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')],dtype=np.float32)
    expected=(physical-np.asarray([-24,-12,-12,0,0,0,0,0],dtype=np.float32))/np.asarray([36,24,24,1,2,100,100,1],dtype=np.float32)
    checks['requested_controls']=all(np.allclose(value['normalized_controls'],expected,rtol=0,atol=1.e-7) for value in (plain,diag))
    data=diag['cold_stage02'];initial=data['initial'];rows=data['after_each_callback']
    checks['diagnostic_labels']=data['diagnostic_only'] is True and data['production_cpu_admission'] is False
    checks['stage_rows']=len(rows)==plan['callback_count']
    checks['empty_initial_stage_counts']=all(stage[0]==0 for stage in initial['stages'])
    checks['stage_records_complete']=all(value['version']==2 and value['contexts']==6 and value['dropped']==value['invalid']==0
        and len(value['stages'])==6 and all(len(stage)==5 and stage[0]==stage[3]==stage[4] for stage in value['stages']) for value in [initial,*rows])
    checks['fresh_probe_schema']=diag.get('schema')=='voxshift-cold-stage02-static-controls-telemetry-v2'
    checks['owner_live_once_before_release']=all(value['owner_allocations']==1 and value['owner_releases']==0
        and value['owner_live']==1 and value['terminal_read']==0 and value['owner_allocation_failures']==value['lifecycle_errors']==0
        for value in [initial,*rows])
    terminal=data['released']
    checks['release_ack_and_terminal_owner']=data['release_ack']==1 and data['released_before_mpc_close'] is True and (
        terminal['version']==2 and terminal['owner_allocations']==terminal['owner_releases']==1 and terminal['owner_live']==0
        and terminal['terminal_read']==1 and terminal['owner_allocation_failures']==terminal['lifecycle_errors']==0)
    checks['terminal_snapshot_unchanged_stage_data']=bool(rows) and terminal['stages']==rows[-1]['stages'] and terminal['dropped']==terminal['invalid']==0
    checks['monotonic_cumulatives']=all(all(after>=before for current,previous in zip(row['stages'],prior['stages'])
        for after,before in zip(current,previous)) for prior,row in zip([initial,*rows],rows))
    checks['tick_analysis_cache_calls']=all(all(row['stages'][stage][0]==128*(index+1) for stage in (0,1,2)) for index,row in enumerate(rows))
    value={'schema':'voxshift-cold-stage29-output-identity-gate-v1','composition':'current29',
           'case_id':args.case_id,'target':args.target,'launch_mode':plan['launch_modes'][args.target],
           'checks':checks,'pass':all(checks.values()),'diagnostic_only':True,'production_cpu_admission':False,
           'plan':{'path':str(plan_path),'sha256':sha256(plan_path)},
           'artifacts':{name:{'path':str(path.resolve()),'sha256':sha256(path)} for name,path in
               (('plain_output',args.plain_output),('instrumented_output',args.instrumented_output),('plain_metadata',args.plain_metadata),('instrumented_metadata',args.instrumented_metadata))},
           'limits':'Exact synthetic prefix identity and complete diagnostic records only. No CPU headroom, algorithm quality, independent pitch, listening, physical delay or production admission. Device core checks describe observed callback boundaries; the frozen launch/capture receipts bind the taskset command.'}
    write_json(args.output,value)
    if not value['pass']:raise SystemExit(1)


if __name__=='__main__':main()
