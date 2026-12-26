"""Device boundaries over the immutable retained-native34 policy.

No qualification work runs on import. The native module and its context remain
untouched. Every operation opens its reviewed ArtifactSnapshot closure and adds
only this plugin's completed device prerequisites and process authorization.
"""
from contextlib import contextmanager
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import shlex
import sys
import time

OUT=Path(__file__).resolve().parent
NATIVE=Path('/private/tmp/voxshift-blocked34-qualification-retained')
ARM=Path('/private/tmp/voxshift-blocked34-arm-witness')
Q30=Path('/private/tmp/voxshift-interleave30-qualification')
SDK34=Path('/private/tmp/voxshift-blocked34-sdk-successor')
SOURCE=OUT/'source-binding34.json'
INPUTS=OUT/'root-inputs-device34.json'
MANIFEST=OUT/'execution-manifest34.json'
READY=OUT/'execution-binding34.json'
CLAIM=OUT/'execution-started34.json'
TOOLS=Path('/private/tmp/voxshift-snapshot32-qualification/capture-tools31.json')
PIN='f3918c06f135b2a4a621f492a584627b6115c55f'
STUDY='current14_sdk32_snapshot1_selector5_runtime30_to_sdk34_selector6_blocked8_runtime32'
NATIVE_FREEZE_SHA='9da578c405cbfa8f503d3c3bcaa0f8d144ab71f784d0e2035817196e6a0c1f81'
ARM_FREEZE_SHA='52df33b280a28f3a96c1ecbacecffdd40f46394dd96b7b359e780d8b51d244ec'


def require(ok,message):
    if not ok:raise ValueError(message)


def file_identity(path):
    from dsp_lab.provenance import sha256
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def _load_native():
    # Only this exact reviewed origin may supply the native prerequisite API.
    freeze=NATIVE/'source-freeze-sha256.txt'
    require(hashlib.sha256(freeze.read_bytes()).hexdigest()==NATIVE_FREEZE_SHA,'Retained-native source freeze changed')
    for line in freeze.read_text().splitlines():
        expected,relative=line.split('  ',1)
        path=NATIVE/relative
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(NATIVE),
                'Invalid retained-native frozen source path')
        require(hashlib.sha256(path.read_bytes()).hexdigest()==expected,'Retained-native frozen source changed')
    existing=sys.modules.get('retired_sdk32')
    if existing is not None:
        require(Path(existing.__file__).resolve()==NATIVE/'retired_sdk32.py','Conflicting retired32 import origin')
    previous=list(sys.path)
    try:
        sys.path.insert(0,str(NATIVE))
        spec=importlib.util.spec_from_file_location('voxshift_reviewed_retained_native34',NATIVE/'blocked34_policy.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    finally:sys.path[:]=previous
    require(Path(sys.modules['retired_sdk32'].__file__).resolve()==NATIVE/'retired_sdk32.py','Wrong retained32 helper origin')
    return module


def _base(ctx):return ctx['_native_context']
def digest(ctx,path):return ctx['_native_policy'].digest(_base(ctx),path)
def ident(ctx,path):return ctx['_native_policy'].ident(_base(ctx),path)
def read_json(ctx,path):return ctx['_native_policy'].read_json(_base(ctx),path)
def bound(ctx):return ctx['_native_policy'].bound(_base(ctx))
def role_origins(ctx):return ctx['_native_policy'].role_origins(_base(ctx))
def libraries(ctx,target):
    require(target=='device','This adapter is device-only; native prerequisites remain read-only')
    return ctx['_native_policy'].libraries(_base(ctx),target)


def tracker_contract():
    return {'reference_selector':5,'candidate_selector':6,'reference_snapshot':1,'candidate_snapshot':1,
            'candidate_actual_active_type':'dsp_lab::runtime::experimental::BlockedRollingYin8',
            'candidate_block_size':8,'candidate_preserves_accumulator_sequence':False,
            'cross_role_output_exactness':'descriptive; unchanged numeric/spectral/pitch gates required'}


def plan_contract(value):
    # Direct native helper, with no rebinding or change to its module globals.
    return _load_native().plan_contract(value)


def plan_origin_contract(value,identity,**kwargs):
    return _load_native().plan_origin_contract(value,identity,**kwargs)


def _match(ctx,row):
    require(isinstance(row,dict) and set(row)=={'path','sha256'} and
            Path(row['path']).is_absolute() and ident(ctx,row['path'])==row,
            'Concrete completed input identity missing or changed')


def _json(ctx,row):
    _match(ctx,row);return read_json(ctx,row['path'])


def _freeze(ctx,root,expected):
    path=root/'source-freeze-sha256.txt'
    require(digest(ctx,path)==expected,'Reviewed prerequisite source freeze changed')
    for line in path.read_text().splitlines():
        wanted,relative=line.split('  ',1);item=root/relative
        require(item.is_file() and not item.is_symlink() and item.resolve().is_relative_to(root),
                'Invalid prerequisite frozen source path')
        require(digest(ctx,item)==wanted,'Reviewed prerequisite source changed')


def _native80(ctx):
    native=ctx['_native_policy'];base=_base(ctx);rows=ctx['_device_inputs']['native80']
    require(set(rows)=={'admission','process','summary','plan','member_witness','execution_binding','execution_manifest','source_binding'},
            'Exactly eight completed native80 receipt identities required')
    values={name:_json(ctx,row) for name,row in rows.items()}
    expected_paths={'admission':NATIVE/'native-admission34.json','process':NATIVE/'process-native-preflights34.json',
        'plan':NATIVE/'native-plan34.json','execution_binding':native.READY,'execution_manifest':native.MANIFEST,
        'source_binding':native.SOURCE}
    require(all(Path(rows[name]['path'])==path for name,path in expected_paths.items()),'Actual retained-native receipt origins required')
    admission=values['admission'];parent=values['process'];report=values['summary'];plan=values['plan']
    native_witness=native.witness_receipt(base,'native')
    require(rows['member_witness']==native_witness and rows['execution_binding']==native.ident(base,native.READY) and
        rows['execution_manifest']==native.ident(base,native.MANIFEST) and rows['source_binding']==native.ident(base,native.SOURCE),
        'Original completed native80 manifest/readiness/source/member closure required')
    require(admission.get('schema')=='voxshift-blocked34-admission-v1' and admission.get('study')==STUDY and
        admission.get('target')=='native' and admission.get('source_process')==rows['process'] and
        admission.get('summary')==rows['summary'] and admission.get('native_member_witness')==native_witness and
        admission.get('full80_quality_pitch_bridge_gate_pass') is True and
        all(admission.get(k) is False for k in ('complete_ARM_callback_gate_pass',
            'CPU_admission_for_declared_synthetic_standalone_callback_cohort_only','production_or_listening_or_physical_delay_admission')),
        'Completed untimed native80 admission required before device preparation')
    require(parent==native.process(base,'native-preflights') and parent['artifact']==rows['summary'] and
        parent['execution_binding']==rows['execution_binding'],'Actual completed native80 parent required')
    expected=[base['tools']['python'],str(NATIVE/'compare_blocked34.py'),'run','--plan',rows['plan']['path'],
        '--target','native','--quiet-window',report['quiet_window'],'--output',str(Path(rows['summary']['path']).parent),'--preflights-only']
    require(parent['argv']==expected and parent['actual_completed_process_args']==expected,'Actual complete native80 process boundary differs')
    require(report.get('schema')=='voxshift-blocked34-full-priority-callback-result-v1' and report.get('target')=='native' and
        report.get('plan')==rows['plan'] and report.get('status')=='completed_native_preflights_only_no_timing_no_cpu_admission' and
        report.get('preflights_only') is True and report.get('timing_started') is False and report.get('cpu_admission') is False and
        report.get('no_timing_or_cpu_admission') is True and report.get('pairs')=={} and report.get('comparisons')=={} and
        report.get('recorded_timing_case_starts')==[] and report.get('all_declared_cases_timed') is False,
        'Native80 must retain its full explicit no-timing/no-CPU boundary')
    native.plan_contract(plan)
    require(plan['target_identity']=='native' and plan['study']==STUDY and plan['adapter']==ident(ctx,NATIVE/'compare_blocked34.py') and
        plan['execution_binding']==rows['execution_binding'] and plan['source_binding']==rows['source_binding'] and
        plan['compiled_runtimes']==ctx['compiled_runtimes'] and plan['capture_tools']==ctx['tools']['package'] and
        plan['role_origins']==native.role_origins(base) and plan['libraries']==native.libraries(base,'native') and
        plan['native_member_witness']==native_witness,'Actual native80 source/role/library/witness plan binding differs')
    folder=Path(rows['summary']['path']).parent
    evidence={str(p.relative_to(folder)):digest(ctx,p) for p in sorted(folder.rglob('*.json')) if p.is_file()}
    require(parent['evidence_files']==evidence,'Complete native80 scalar evidence membership/digests differ')
    ids=[case['id'] for case in plan['cases']]
    require(report.get('preflight_case_order')==ids and set(report['preflights'])==set(ids) and
        all(set(row)=={'quality-reference','pin17-reference','candidate','reference'} for row in report['preflights'].values()) and
        report.get('preflight_counts')=={'primary_quality_roles':60,'additional_baseline32':20,'total':80,'independent_stereo_pitch_checks':12} and
        all(report.get(k) is True for k in ('all_declared_preflights_completed','all_untimed_output_pitch_gates_pass',
            'all20_baseline32_candidate34_numeric_stream_gates_pass','all_local_audio_workspaces_removed','cleanup_passed','finalized_after_cleanup')),
        'All80 native captures, pitch/bridge gates and cleanup must be complete')
    require(report['numerical_quality']['pass'] is True and report['numerical_quality']['actual_cases']==20 and
        set(report['baseline32_to34_bridges'])==set(ids) and all(row['pass'] is True for row in report['baseline32_to34_bridges'].values()),
        'All original20 native quality and stream bridge gates required')
    review=_json(ctx,ctx['_device_inputs']['native80_independent_review'])
    require(review.get('schema')=='voxshift-blocked34-independent-native-metadata-audit-v1' and
        review.get('passed') is True and review.get('failures')==[] and isinstance(review.get('check_count'),int) and
        review['check_count']>0 and review.get('native_admission')==rows['admission'] and review.get('source_process')==rows['process'] and
        review.get('summary')==rows['summary'] and
        review.get('historical_dependency_proof')==base['manifest34']['historical_sdk32_dependency_proof'] and
        review.get('source14')==base['build34']['candidate34']['source14'] and review.get('candidate_runtime')==base['runtime34'],
        'Actual passed independent complete native80 metadata audit required')
    return rows


def _arm_witness(ctx):
    inputs=ctx['_device_inputs'];row=inputs['arm_witness'];check_row=inputs['arm_check'];parent_row=inputs['arm_parent']
    value=_json(ctx,row);check=_json(ctx,check_row);parent=_json(ctx,parent_row)
    require(Path(row['path'])==ARM/'results34/summary.json' and Path(check_row['path'])==ARM/'results34/check.json' and
        Path(parent_row['path'])==ARM/'outer-arm-witness-process34.json','Actual frozen ARM34 result origins required')
    plan=read_json(ctx,ARM/'plan34.json');native=ctx['_native_policy'];base=_base(ctx)
    native_row=native.witness_receipt(base,'native');native_value=read_json(ctx,native_row['path'])
    require(value.get('schema')=='voxshift-blocked34-arm-witness-run-v1' and value.get('status')=='completed_arm_witness_only' and
        value.get('target')=='device' and value.get('architecture')=='aarch64' and
        all(value.get(k) is True for k in ('pass','cleanup_passed','finalized_after_cleanup','remote_exact_owned_cleanup','SDK_remote_closed','SDK_local_temp_removed')),
        'Completed actual ARM member witness with complete cleanup required')
    require(check.get('schema')=='voxshift-blocked34-arm-witness-receipt-check-v1' and
        check.get('status')=='passed_arm_witness_receipt_check' and check.get('pass') is True and
        check.get('summary')==row and check.get('parent_process')==parent_row and
        check.get('checker')==ident(ctx,ARM/'arm_witness34.py') and check.get('actual_ARM_runs')==10,
        'Actual completed ARM witness independent checker receipt required')
    require(value['plan']==ident(ctx,ARM/'plan34.json') and value['driver']==ident(ctx,ARM/'arm_witness34.py') and
        value['before']==value['after'] and value['before']['compiled_cohort']==native_value['before'] and
        value['before']['native_summary']==native_row and value['before']['native_check']==plan['native_check'] and
        value['before']['native_outer']==plan['native_outer'] and value['before']['independent_audit']==plan['independent_audit'],
        'Unchanged actual native/ARM compiled cohort and source bindings required')
    require(value['before']['native_plan']==_json(ctx,plan['native_plan']) and
        plan['native_summary']==native_row and plan['native_check']==base['inputs34']['native_witness_check'] and
        plan['native_outer']==base['inputs34']['native_witness_parent'], 'Frozen ARM protocol native lineage differs')
    gate=value['gate'];arm_auth=_json(ctx,gate['authorization']);arm_start=_json(ctx,gate['START'])
    require(gate['auth']==arm_auth and gate['start']==arm_start and
        gate['native_admission']==ctx['_native80']['admission'] and gate['source_process']==ctx['_native80']['process'] and
        gate['native80_summary']==ctx['_native80']['summary'] and arm_auth.get('native_admission')==ctx['_native80']['admission'] and
        arm_auth.get('schema')=='voxshift-blocked34-root-arm-member-authorization-v1' and arm_auth.get('approved') is True and
        arm_auth.get('scope')=='arm-member-witness-only' and arm_auth.get('target_host')=='192.168.1.20' and
        arm_auth.get('source_freeze')==ident(ctx,ARM/'source-freeze-sha256.txt') and
        all(arm_auth.get(k)==plan[k] for k in ('native_summary','native_check','independent_audit')),
        'Exact ARM-only authorization and completed retained-native80 binding required')
    require(arm_start.get('schema')=='voxshift-blocked34-device-START-v1' and arm_start.get('state')=='START' and
        arm_start.get('scope')=='arm-member-witness-only' and arm_start.get('authorization')==gate['authorization'] and
        arm_start.get('source_freeze')==arm_auth['source_freeze'] and arm_start.get('native_admission')==arm_auth['native_admission'] and
        arm_start.get('authorization_id')==arm_auth.get('authorization_id') and arm_auth.get('authorization_id') not in (None,'','PENDING') and
        arm_start.get('start_id')==arm_auth.get('device_start_id') and arm_auth.get('device_start_id') not in (None,'','PENDING'),
        'Historical actual ARM START binding differs')
    _window(arm_start,fresh=False)
    arm_runtime=read_json(ctx,base['source34']['runtime32_binding']['path'])
    arm_python=str(Path(arm_runtime['environment'])/'bin/python')
    require(arm_python=='/private/tmp/voxshift-blocked34-successor-env/bin/python',
        'Actual ARM run/check must retain the published32 successor interpreter')
    expected_argv=[arm_python,'-B','-I',str(ARM/'arm_witness34.py'),'run',
        '--root-authorization',gate['authorization']['path'],'--device-start',gate['START']['path']]
    require(parent.get('schema')=='voxshift-blocked34-outer-arm-witness-process-v1' and parent.get('attempt')==1 and
        parent.get('argv')==expected_argv and parent.get('actual_exec_command_result',{}).get('exit_code')==0,
        'Actual outer ARM command/exit required')
    expected={c+'-'+r:native_value['before']['binaries'][c+'-'+r+'-arm64']['binary']['sha256']
        for c in ('production','off') for r in ('baseline32','candidate34','candidate34-forced')}
    require(value['expected_transferred_binary_hashes']==value['transferred_binary_hashes']==value['remote_hashes_after']==expected,
        'Exact six transferred A55 binaries and before/after hashes required')
    inventories=[op for op in value['remote_operations'] if op['command'].startswith('sha256sum ')]
    require(len(inventories)==2 and all(op['returncode']==0 and
        {line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in op['stdout'].splitlines()}==expected for op in inventories),
        'Actual remote before/after inventories required')
    require(set(value['normal_rows'])=={c+'-'+r for c in ('production','off') for r in ('baseline32','candidate34')} and
        set(value['forced_controls'])=={c+'-candidate34-forced' for c in ('production','off')},'All four normal and two forced ARM rows required')
    count=0
    for forced,rows in ((False,value['normal_rows']),(True,value['forced_controls'])):
        for key,item in rows.items():
            compiled=native_value['before']['binaries'][key+'-arm64'];binary=compiled['binary']
            require(item['pass'] is True and item['binary']==binary and item['compiled_receipt']==compiled['compiled_receipt'] and
                len(item['runs'])==(1 if forced else 2),'Actual ARM compiled role and exact replay count differ')
            for entry in item['runs']:
                count+=1
                require(entry['argv']==[value['remote_directory']+'/'+key] and
                    entry['actual_remote_command']==entry['remote_command']==shlex.join(entry['argv']) and
                    entry['returncode']==(23 if forced else 0) and entry['binary']==binary and entry['compiled_receipt']==compiled['compiled_receipt'],
                    'Actual remote ARM command, exit and compiled binary required')
                require(entry['stdout_before_cleanup']['bytes']==441000 and entry['finite_shape']==[11025,10] and
                    entry['diagnostic_gate_pass'] is True and entry['scratch_removed'] is True and
                    not Path(entry['stdout_before_cleanup']['path']).exists(),'Complete ARM stream and local scratch cleanup required')
                _match(ctx,entry['stderr'])
                require(Path(entry['stderr']['path']).read_text()==entry['stderr_text'],'Actual ARM stderr bytes differ')
                diagnostics=[json.loads(line) for line in entry['stderr_text'].splitlines() if line.startswith('{')]
                require(diagnostics==[entry['diagnostic']],'Actual ARM diagnostic JSON differs')
                native.check_diagnostic(entry['diagnostic'],item['role'],forced)
                require(arm_start['created_unix']<=entry['authorized_start_unix']<=arm_start['expires_unix'],'ARM child began outside its actual START window')
            if forced:require(item['expected_exit']==23 and item['positive_allocation_control'] is True,'ARM forced allocation positive control failed')
            else:require(item['own_replay_all10_bits_exact'] is True and
                item['runs'][0]['stdout_before_cleanup']['sha256']==item['runs'][1]['stdout_before_cleanup']['sha256'],
                'ARM own full10 replay exactness failed')
    require(count==10,'Exactly ten actual ARM witness processes required')
    calibration=value['numeric_calibration'];calibrated=_json(ctx,{k:calibration[k] for k in ('path','sha256')})
    require(calibration['pass'] is True and calibrated['pass'] is True and len(calibrated['controls'])==8 and
        all(r['correct_outcome'] for r in calibrated['controls']),'Original ARM numeric calibration required')
    require(set(value['comparisons'])=={'production','off'},'Both original ARM contraction comparisons required')
    for contraction,comparison in value['comparisons'].items():
        numeric=comparison['numeric'];measured=_json(ctx,{k:numeric[k] for k in ('path','sha256')})
        reference=_json(ctx,comparison['reference_context'])
        baseline=value['normal_rows'][contraction+'-baseline32']['runs'][0]
        candidate=value['normal_rows'][contraction+'-candidate34']['runs'][0]
        require(comparison['pass'] is True and comparison['raw_dry_bits_exact'] is True and
            baseline['raw_dry_sha256']==candidate['raw_dry_sha256'] and
            comparison['cross_role_output_exact_descriptive']==(baseline['output_sha256']==candidate['output_sha256']) and
            numeric['pass'] is True and measured['pass'] is True and measured['failures']==[] and
            reference['before_candidate_output_access'] is True and reference['reference_run']==baseline,
            'Original ARM numeric/rawdry/reference-context gates required')
    return row


def execution_manifest(ctx):
    native=ctx['_native_policy'];base=_base(ctx)
    return {'schema':'voxshift-blocked34-device-execution-manifest-v1','study':STUDY,
        'source_binding':ident(ctx,SOURCE),'root_inputs':ident(ctx,INPUTS),
        'native_source_freeze':ident(ctx,NATIVE/'source-freeze-sha256.txt'),
        'native_execution_binding':ident(ctx,native.READY),'native_execution_manifest':ident(ctx,native.MANIFEST),
        'native80':ctx['_native80'],'native80_independent_review':ctx['_device_inputs']['native80_independent_review'],
        'arm_witness':ctx['_device_inputs']['arm_witness'],
        'arm_check':ctx['_device_inputs']['arm_check'],'arm_parent':ctx['_device_inputs']['arm_parent'],
        'arm_source_freeze':ident(ctx,ARM/'source-freeze-sha256.txt'),
        'compiled_runtimes':ctx['compiled_runtimes'],'capture_tools':ident(ctx,TOOLS),
        'sdk_build34':ident(ctx,SDK34/'build34.json'),'role_origins':role_origins(ctx),
        'native_witness':native.witness_receipt(base,'native'),
        'historical_sdk32_dependency_proof':base['manifest34']['historical_sdk32_dependency_proof']}


@contextmanager
def _operation(*,require_ready=True,preparing=False,fresh):
    native=_load_native()
    with native.operation() as base:
        # Shallow local overlay; native helpers always receive their original ctx.
        ctx=dict(base);ctx.update(_native_context=base,_native_policy=native,_device_require_fresh=fresh)
        _freeze(ctx,NATIVE,NATIVE_FREEZE_SHA);_freeze(ctx,ARM,ARM_FREEZE_SHA)
        declaration=read_json(ctx,SOURCE)
        require(declaration.get('schema')=='voxshift-blocked34-device-source-binding-v1' and declaration.get('study')==STUDY and
            declaration.get('retained_native_source_freeze')==ident(ctx,NATIVE/'source-freeze-sha256.txt') and
            declaration.get('arm_source_freeze')==ident(ctx,ARM/'source-freeze-sha256.txt'),
            'Exact independently reviewed native and frozen ARM source prerequisites required')
        for relative,expected in declaration['local_source_files'].items():
            require(digest(ctx,OUT/relative)==expected,'Device adapter source changed: '+relative)
        config=read_json(ctx,INPUTS)
        require(config.get('schema')=='voxshift-blocked34-device-completed-inputs-v1' and
            config.get('status')=='completed_native80_and_actual_ARM_witness_bound',
            'SOURCE ONLY: completed native80 and actual ARM witness/check/parent bindings pending')
        ctx['_device_inputs']=config;ctx['_native80']=_native80(ctx);_arm_witness(ctx)
        require(base['retired_sdk32_proof34']==read_json(ctx,native.SDK32_PROOF) and
            base['manifest34']['historical_sdk32_dependency_proof']==ident(ctx,native.SDK32_PROOF),
            'Exact retained historical SDK32 physical proof required')
        if not preparing:
            ctx['manifest34']=read_json(ctx,MANIFEST)
            require(ctx['manifest34']==execution_manifest(ctx),'Device manifest does not bind the complete actual prerequisite closure')
            if require_ready:
                ctx['_ready_device34']=read_json(ctx,READY);ready(ctx)
        yield ctx


def operation(*,require_ready=True,preparing=False):
    return _operation(require_ready=require_ready,preparing=preparing,fresh=True)


def offline_operation(*,require_ready=True,preparing=False):
    return _operation(require_ready=require_ready,preparing=preparing,fresh=False)


def ready(ctx):
    row=ctx['_ready_device34'];base=_base(ctx)
    require(row.get('schema')=='voxshift-blocked34-execution-binding-v1' and row.get('study')==STUDY and
        row['execution_manifest']==ident(ctx,MANIFEST) and row['source_binding']==ident(ctx,SOURCE) and
        row['compiled_runtimes']==ctx['compiled_runtimes'] and row['capture_tools']==ctx['tools']['package'] and
        row['sdk_build34']==ident(ctx,SDK34/'build34.json') and row['role_origins']==role_origins(ctx) and
        row['native_witness']==witness_receipt(ctx,'native') and
        row['historical_sdk32_dependency_proof']==base['manifest34']['historical_sdk32_dependency_proof'] and
        row['remote_adapter']==base['ready30']['remote_adapter'] and row['transport_sdk_snapshot']==base['ready30']['transport_sdk_snapshot'] and
        row['quality_source_bindings']==ctx['quality_plan']['frozen_named_quality_source_bindings'],
        'Exact device source/readiness/runtime/tooling/native80/ARM closure required')
    return row


def _window(start,*,fresh):
    require(all(isinstance(start.get(k),(int,float)) and not isinstance(start[k],bool) and math.isfinite(start[k])
        for k in ('created_unix','expires_unix')) and start['created_unix']<start['expires_unix'],
        'Explicit finite root-chosen START window required')
    if fresh:require(start['created_unix']<=time.time()<=start['expires_unix'],'Fresh root DEVICE START window is not current')


def arm_authorization(ctx,identity,native_witness):
    auth=_json(ctx,identity)
    require(auth.get('schema')=='voxshift-blocked34-root-device-cohort-authorization-v1' and auth.get('approved') is True and
        auth.get('scope')=='device80-preflights-and-six-pair-callback-cohort-only' and auth.get('target_host')=='192.168.1.20' and
        auth.get('fresh_coordination_complete') is True and auth.get('native80_independently_accepted') is True and
        auth.get('source_freeze')==ident(ctx,OUT/'source-freeze-sha256.txt') and
        auth.get('execution_binding')==ident(ctx,READY) and auth.get('source_manifest')==ident(ctx,MANIFEST) and
        auth.get('native80')==ctx['_native80'] and auth.get('native_witness')==native_witness and
        all(auth.get(k)==ctx['_device_inputs'][k] for k in ('arm_witness','arm_check','arm_parent')),
        'Separate root device-cohort authority over exact native80/ARM/source prerequisites required')
    for line in (OUT/'source-freeze-sha256.txt').read_text().splitlines():
        expected,relative=line.split('  ',1)
        require(digest(ctx,OUT/relative)==expected,'Root-authorized device source changed')
    require(auth.get('authorization_id') not in (None,'','PENDING') and isinstance(auth['authorization_id'],str) and
        auth.get('device_start_id') not in (None,'','PENDING') and isinstance(auth['device_start_id'],str) and
        isinstance(auth.get('quiet_window'),str) and auth['quiet_window'] not in ('','PENDING') and
        Path(auth.get('device_start_path',''))==OUT/'DEVICE-START34.json', 'Unique device authority/START IDs and exact START path required')
    start=read_json(ctx,auth['device_start_path']);start_id=ident(ctx,auth['device_start_path'])
    require(start.get('schema')=='voxshift-blocked34-device-START-v1' and start.get('state')=='START' and
        start.get('scope')==auth['scope'] and start.get('authorization')==identity and
        start.get('authorization_id')==auth['authorization_id'] and start.get('start_id')==auth['device_start_id'] and
        start.get('source_freeze')==auth['source_freeze'] and start.get('execution_binding')==auth['execution_binding'] and
        start.get('native_admission')==ctx['_native80']['admission'] and start.get('arm_witness')==ctx['_device_inputs']['arm_witness'] and
        start.get('quiet_window')==auth['quiet_window'],'Fresh exact root DEVICE START required')
    _window(start,fresh=ctx['_device_require_fresh'])
    if CLAIM.exists():
        claim=read_json(ctx,CLAIM)
        require(claim['authorization']==identity and claim['START']==start_id and claim['source_freeze']==auth['source_freeze'] and
            start['created_unix']<=claim['claimed_unix']<=start['expires_unix'],'Consumed device START identity changed')
    return {'authorization':identity,'auth':auth,'START':start_id,'start':start}


def witness_receipt(ctx,target,authorization=None):
    if target=='native':return ctx['_native_policy'].witness_receipt(_base(ctx),'native')
    require(target=='device' and authorization is not None,'Explicit separate device witness/authorization required')
    arm_authorization(ctx,authorization,witness_receipt(ctx,'native'))
    return _arm_witness(ctx)


def prerequisites(ctx,target,authorization=None):
    require(target=='device' and authorization is not None,'This wrapper accepts only the complete separately authorized device cohort')
    original=ctx['_native_policy'].prerequisites(_base(ctx),'native')
    arm_authorization(ctx,authorization,original['native_witness'])
    return dict(original,arm_witness=witness_receipt(ctx,'device',authorization))


def process(ctx,stage):
    require(stage=='device','Native/functional process records remain read-only prerequisites')
    row=read_json(ctx,OUT/'process-device34.json')
    require(row.get('schema')=='voxshift-blocked34-process-exit-v1' and row.get('study')==STUDY and row.get('stage')=='device' and
        row.get('returncode')==0 and row['execution_binding']==ident(ctx,READY) and
        row['compiled_runtimes']==ctx['compiled_runtimes'] and row['capture_tools']==ctx['tools']['package'] and
        row.get('actual_completed_process_args')==row.get('argv') and row.get('finalized_after_run_case_cleanup') is True and
        isinstance(row.get('started_unix'),(int,float)) and isinstance(row.get('ended_unix'),(int,float)) and
        row['ended_unix']>=row['started_unix'],'Actual complete device parent args/exit/cleanup required')
    _match(ctx,row['artifact']);_match(ctx,row['log'])
    report=read_json(ctx,row['artifact']['path']);plan=_json(ctx,report['plan']);claim=read_json(ctx,CLAIM)
    gate=arm_authorization(ctx,plan['root_arm_authorization'],witness_receipt(ctx,'native'))
    expected=[ctx['tools']['python'],str(OUT/'compare_blocked34.py'),'run','--plan',report['plan']['path'],
        '--target','device','--quiet-window',report['quiet_window'],'--output',str(Path(row['artifact']['path']).parent)]
    require(row['argv']==expected and claim['argv']==expected and claim['plan']==report['plan'] and
        claim['output']==str(Path(row['artifact']['path']).parent) and claim['quiet_window']==report['quiet_window']==gate['auth']['quiet_window'] and
        row['started_unix']<=claim['claimed_unix']<=row['ended_unix'],'Actual one-use device process claim differs')
    return row


@contextmanager
def cli_boundary(kind):
    """Only the device run boundary may consume this packet's unique START."""
    argv=sys.argv[1:]
    require(argv,'Explicit metadata/device action required')
    if kind=='admit':
        require(argv[0] in ('readiness','stage','admit'),'Unsupported device metadata action')
        if argv[0]=='stage':
            parser=argparse.ArgumentParser(add_help=False)
            parser.add_argument('action');parser.add_argument('--stage',required=True)
            parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
            parser.add_argument('--quiet-window',required=True);parser.add_argument('--root-authorization',type=Path,required=True)
            args=parser.parse_args(argv)
            require(args.stage=='device' and not CLAIM.exists(),'Only a fresh unconsumed device stage is supported')
            with operation() as ctx:
                plan=read_json(ctx,args.plan);authorization=ident(ctx,args.root_authorization)
                require(plan.get('target_identity')=='device' and plan.get('root_arm_authorization')==authorization,
                        'Stage must retain the separately authorized exact device plan')
                gates=prerequisites(ctx,'device',authorization)
                gate=arm_authorization(ctx,authorization,gates['native_witness'])
                require(args.quiet_window==gate['auth']['quiet_window'] and not args.output.exists(),
                        'Fresh exact root quiet window and output required before parent launch')
        if argv[0]=='admit':require('--target' in argv and argv[argv.index('--target')+1]=='device','Only device admission is supported')
        yield;return
    require(kind=='compare' and argv[0] in ('plan','run'),'Unsupported device comparison action')
    if argv[0]=='plan':
        require('--target-identity' in argv and argv[argv.index('--target-identity')+1]=='device','Only device plan is supported')
        yield;return
    parser=argparse.ArgumentParser(add_help=False)
    parser.add_argument('action');parser.add_argument('--plan',type=Path,required=True)
    parser.add_argument('--target',required=True);parser.add_argument('--quiet-window',required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--preflights-only',action='store_true')
    args=parser.parse_args(argv)
    require(args.target=='device' and not args.preflights_only,'Complete device cohort required; no reduced device runs')
    with operation() as ctx:
        plan=read_json(ctx,args.plan);plan_id=ident(ctx,args.plan)
        require(plan.get('target_identity')=='device' and plan.get('study')==STUDY,'Separate exact device plan required')
        gates=prerequisites(ctx,'device',plan['root_arm_authorization'])
        gate=arm_authorization(ctx,plan['root_arm_authorization'],gates['native_witness'])
        require(args.quiet_window==gate['auth']['quiet_window'] and not args.output.exists(),'Fresh root-owned quiet window and output required')
        require(platform.machine().lower() in ('arm64','aarch64') and sys.byteorder=='little',
                'Actual ARM witness checker requires its reviewed ARM64 coordinator')
        claim={'schema':'voxshift-blocked34-device-start-claim-v1','scope':gate['auth']['scope'],
            'authorization':gate['authorization'],'START':gate['START'],'source_freeze':gate['auth']['source_freeze'],
            'plan':plan_id,'argv':[sys.executable,*sys.argv],'output':str(args.output.resolve()),
            'quiet_window':args.quiet_window,'claimed_unix':time.time()}
        _window(gate['start'],fresh=True)
        with CLAIM.open('x') as stream:json.dump(claim,stream,indent=2,sort_keys=True);stream.write('\n')
    yield
