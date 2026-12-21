#!/usr/bin/env python3
"""Hash-bound, once-only C010 continuation through the immutable C010 audit."""
from pathlib import Path
import argparse
import importlib.util
import json
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
SELF = Path(__file__).resolve()
EVIDENCE = ROOT/'evidence/parameter-100'
DRIVER = EVIDENCE/'agent010_execute.py'
DRIVER_SHA = 'b585a57535a43683779e61b140b12f0e6c14c3858306587950afcfeb2e8d5abc'
PLAN_SHA = 'dd791262edc95dc81ad12094b1bfd5a5848a7d9db8d785a17b10c89bd985004f'
OLD_AUTH_SHA = '167ec1f740c49e19719eebb71b1318a1a066101e3b6c6bf8318fa521dbe31759'
SMOKE_SHA = 'bfd7046bdab87c183c56d6801d96ed91408ae7ea8c810c87153c9b8ed0102706'
PARENT_SHA = '6363970f9e4d68ef6bdde831dc437ec6f96ebb4be1425c311eb37c5aaa27fb37'
SMOKE = (19,23,22)
REMAINING = tuple(i for i in range(45) if i not in SMOKE)
ROOT_AUTHORIZATION = (
    'ROOT AUTHORIZES continuation of exact C010 prospectiveplan '
    'evidence/parameter-100/agent010-prospective-plan.json SHA '+PLAN_SHA+
    ': remaining42indices0..44 EXCEPT[19,23,22], in increasingorder, eachonce '
    'exportoff/query,84retainedoutputs. Existing3smokepairsalreadydone sixWAVs '
    'at declaredrun /private/tmp/voxshift-p100-runs/agent010-c010-pulse-grid-run001; '
    'NEVER rerender/overwrite them orinitializeexistingrun. Reuse immutable '
    'evidence/parameter-100/agent010_execute.py (SHA '+DRIVER_SHA+') imported '
    'audit.pair/guard/invariants, which composesexistinghost; thin rootapproved '
    'continuation adapter own agent011_execute.py mustcheckplan,smokeindices/results/'
    'driver/rootauthorization+its owncodeSHA beforecaptures. Bind continuation '
    'authorizationfile anddriverhash, oldauthorizationunchanged. No sourceDSP/'
    'runtime/core/oldreports modifications. Stopfirstengineeringfailure, '
    'preservepartialallartifacts,nohiddenretry. Verifyall3478runtimefiles '
    'before/after,1GiBfree/3GiBcumulative guard. No LAB/reference/natural/heldout '
    'access. Nochildagents/install/commit. ExecuteNOW afterownexactthinadapterguarding; '
    'authorizationisthisrootmessage noadditionalrootapprovalneededforstated42.')

# Verify the immutable entry points before importing any existing host adapter.
import hashlib
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
if digest(DRIVER) != DRIVER_SHA or digest(EVIDENCE/'agent016-execute.py') != PARENT_SHA:
    raise ValueError('Immutable C010 or parent audit driver changed')
spec = importlib.util.spec_from_file_location('agent011_immutable_c010', DRIVER)
c010 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c010)
audit = c010.audit
write_json = c010.write_json


def fixed_checks():
    plan = audit.load_plan()
    if audit.PLAN_SHA != PLAN_SHA or len(plan['cases']) != 45:
        raise ValueError('Exact 45-case C010 plan required')
    if plan['required_runtime_guard_record_count'] != 3478:
        raise ValueError('Exact runtime inventory required')
    run = Path(plan['proposed_run_directory'])
    if str(run) != '/private/tmp/voxshift-p100-runs/agent010-c010-pulse-grid-run001':
        raise ValueError('Declared existing C010 run required')
    for path, sha in ((DRIVER,DRIVER_SHA),(EVIDENCE/'agent016-execute.py',PARENT_SHA),
                      (run/'authorization.json',OLD_AUTH_SHA),
                      (EVIDENCE/'agent010-smoke-report.json',SMOKE_SHA)):
        audit.checked({'path':str(path),'sha256':sha})
    old = json.loads((run/'authorization.json').read_text())
    if old['plan'] != audit.record(audit.PLAN) or old['execution_driver'] != audit.record(DRIVER):
        raise ValueError('Original smoke authorization identity differs')
    report = json.loads((EVIDENCE/'agent010-smoke-report.json').read_text())
    if tuple(r['index'] for r in report['rows']) != SMOKE or report['completed_pairs'] != 3 or report['retained_outputs'] != 6:
        raise ValueError('Exact completed smoke indices required')
    snapshots = []
    for row in report['rows']:
        i = row['index']
        case = run/f'{i:03d}-{plan["cases"][i]["id"]}'
        result_path = audit.checked(row['result'])
        if result_path != case/'pair-result.json' or row['case'] != plan['cases'][i]:
            raise ValueError('Smoke result identity differs')
        result = json.loads(result_path.read_text())
        if result['status'] != 'captured' or result['index'] != i or not result['export_query_audio_byte_equal']:
            raise ValueError('Smoke pair incomplete or unequal')
        audit.checked(result['features'])
        for output in result['outputs']:
            audit.checked(output['audio']); audit.checked(output['manifest'])
        snapshots.extend(audit.record(p) for p in sorted(case.rglob('*')) if p.is_file())
    return plan, run, snapshots


def auth_checks(expected_sha):
    plan, run, snapshots = fixed_checks()
    path = run/'agent011-continuation-authorization.json'
    auth = json.loads(path.read_text())
    if (auth['root_authorization'] != ROOT_AUTHORIZATION or auth['remaining_indices'] != list(REMAINING)
            or auth['smoke_indices_unchanged'] != list(SMOKE) or auth['plan'] != audit.record(audit.PLAN)
            or auth['execution_driver'] != audit.record(SELF)
            or auth['execution_driver']['sha256'] != expected_sha
            or auth['immutable_driver'] != audit.record(DRIVER)
            or auth['old_authorization'] != audit.record(run/'authorization.json')
            or auth['smoke_files'] != snapshots):
        raise ValueError('Continuation authorization/driver/smoke identity differs')
    return plan, run, path


def engineering_failures(result):
    failed = []
    if not result['export_query_audio_byte_equal']:
        failed.append('export_query_audio_byte_equal')
    invariant = result['engineering_invariants']
    failed.extend('global.'+k for k,v in invariant['global'].items() if isinstance(v,bool) and not v)
    for ch in invariant['per_channel']:
        failed.extend('channel'+str(ch['channel'])+'.'+k for k,v in ch.items() if isinstance(v,bool) and not v)
    return failed


def prepare(expected_sha):
    if digest(SELF) != expected_sha:
        raise ValueError('External adapter code SHA differs')
    plan, run, snapshots = fixed_checks()
    audit.verify_sources(plan,runtime=True)
    storage = audit.guard(plan,len(REMAINING)*(2*156000*8+65536))
    path = run/'agent011-continuation-authorization.json'
    if path.exists() or (run/'agent011-continuation').exists():
        raise FileExistsError('Continuation already prepared; no reset or retry')
    for i in REMAINING:
        if (run/f'{i:03d}-{plan["cases"][i]["id"]}').exists():
            raise FileExistsError('An authorized remaining pair was already attempted')
    auth = {'schema':'voxshift-agent011-c010-root-continuation-authorization-v1',
            'root_authorization':ROOT_AUTHORIZATION,'authorization_source':'Root agent direct NEW_TASK message',
            'plan':audit.record(audit.PLAN),'execution_driver':audit.record(SELF),
            'immutable_driver':audit.record(DRIVER),'parent_driver':audit.record(EVIDENCE/'agent016-execute.py'),
            'old_authorization':audit.record(run/'authorization.json'),'smoke_files':snapshots,
            'smoke_report':audit.record(EVIDENCE/'agent010-smoke-report.json'),
            'smoke_indices_unchanged':list(SMOKE),'remaining_indices':list(REMAINING),
            'order_per_pair':['exportoff','query'],'authorized_new_outputs':84,
            'runtime_records_verified_before_capture':3478,'storage_before':storage,
            'reference_accesses':0,'natural_or_heldout_accesses':0}
    with path.open('x') as f: json.dump(auth,f,indent=2); f.write('\n')
    (run/'agent011-continuation').mkdir()
    write_json(EVIDENCE/'agent011-continuation-authorization.json',auth)
    print(json.dumps({'status':'prepared_no_native_loads','authorization':audit.record(path),
                      'driver':audit.record(SELF),'runtime_records':3478,'remaining_pairs':42}),flush=True)


def execute(expected_sha):
    plan,run,auth_path = auth_checks(expected_sha)
    ledger = run/'agent011-continuation'
    marker = ledger/'execution-started.json'
    if marker.exists(): raise FileExistsError('Continuation already attempted; no retry')
    audit.verify_sources(plan,runtime=True)
    audit.guard(plan,len(REMAINING)*(2*156000*8+65536))
    write_json(marker,{'authorization':audit.record(auth_path),'driver':audit.record(SELF),
                       'runtime_records_verified_before_capture':3478})
    completed=[]; failure=None
    try:
        for i in REMAINING:
            plan,run,_ = auth_checks(expected_sha)
            write_json(ledger/f'{i:03d}-started.json',{'index':i,'authorization':audit.record(auth_path),
                       'driver':audit.record(SELF),'completed_continuation_indices':list(completed)})
            audit.pair(plan,i)
            result_path=run/f'{i:03d}-{plan["cases"][i]["id"]}'/'pair-result.json'
            result=json.loads(result_path.read_text())
            errors=engineering_failures(result)
            write_json(ledger/f'{i:03d}-checked.json',{'index':i,'result':audit.record(result_path),
                       'engineering_failures':errors,'continuation_authorization':audit.record(auth_path)})
            completed.append(i)
            if errors: raise RuntimeError('First engineering failure at index '+str(i)+': '+', '.join(errors))
    except BaseException:
        failure=traceback.format_exc()
        raise
    finally:
        after_error=None
        try:
            auth_checks(expected_sha)
            audit.verify_sources(plan,runtime=True)
            storage=audit.guard(plan)
        except BaseException:
            after_error=traceback.format_exc(); storage=None
        write_json(ledger/'execution-finished.json',{
            'status':'complete' if failure is None and after_error is None else 'stopped_first_failure',
            'completed_continuation_indices':completed,'completed_continuation_pairs':len(completed),
            'failure':failure,'post_guard_failure':after_error,'runtime_records_verified_after_capture':3478 if after_error is None else 0,
            'storage_after':storage,'authorization':audit.record(auth_path),
            'partial_artifacts_preserved':True,'hidden_retries':0})
        if after_error is not None: raise RuntimeError('Post-capture guard failure: '+after_error)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','run'))
    parser.add_argument('--driver-sha',required=True)
    args=parser.parse_args()
    if args.action=='prepare': prepare(args.driver_sha)
    else: execute(args.driver_sha)
