"""Source-only ARM34 port of the completed VerifiedRemote witness transport."""
import argparse
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import platform
import shlex
import sys
import tarfile
import time
import numpy as np
from dsp_lab.provenance import ArtifactSnapshot,sha256,write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parent
RESULTS=ROOT/'results34'


def require(ok,message):
    if not ok: raise ValueError(message)


def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def checked_json(view,row):
    require(isinstance(row,dict) and view.identity(row['path'])==row,'Bound ARM input identity missing or changed')
    return view.read_json(row['path'])


def prerequisites(plan,authorization,start,*,fresh):
    with ArtifactSnapshot() as view:
        auth=checked_json(view,authorization);go=checked_json(view,start)
        require(auth.get('schema')=='voxshift-blocked34-root-arm-member-authorization-v1' and auth.get('approved') is True and
            auth.get('scope')=='arm-member-witness-only' and auth.get('target_host')==plan['device_host'],'Separate root ARM-member authorization required')
        require(view.identity(ROOT/'source-freeze-sha256.txt')==auth.get('source_freeze'),'Exact ARM source freeze authorization required')
        for line in (ROOT/'source-freeze-sha256.txt').read_text().splitlines():
            digest,relative=line.split('  ',1);require(view.sha256(ROOT/relative)==digest,'Frozen ARM source changed')
        require(all(auth.get(key)==plan[key] for key in ('native_summary','native_check','independent_audit')),'Actual native34 witness/audit authorization differs')
        require(go.get('schema')=='voxshift-blocked34-device-START-v1' and go.get('state')=='START' and go.get('scope')=='arm-member-witness-only' and
            go.get('authorization')==authorization and go.get('source_freeze')==auth['source_freeze'] and go.get('native_admission')==auth.get('native_admission') and
            isinstance(auth.get('authorization_id'),str) and auth['authorization_id'] not in ('','PENDING') and
            go.get('authorization_id')==auth['authorization_id'] and isinstance(auth.get('device_start_id'),str) and auth['device_start_id'] not in ('','PENDING') and
            go.get('start_id')==auth['device_start_id'],'Fresh root START bound to this exact authorization/native80/source is required')
        require(isinstance(go.get('created_unix'),(int,float)) and isinstance(go.get('expires_unix'),(int,float)) and
            math.isfinite(go['created_unix']) and math.isfinite(go['expires_unix']) and go['created_unix']<go['expires_unix'],
            'Explicit finite root START validity window required')
        if fresh: require(go['created_unix']<=time.time()<=go['expires_unix'],'Root device START window is not current')
        admission=checked_json(view,auth.get('native_admission'))
        require(admission.get('schema')==plan['native80_expected_schema'] and admission.get('study')==plan['study'] and admission.get('target')=='native' and
            admission.get('full80_quality_pitch_bridge_gate_pass') is True and admission.get('complete_ARM_callback_gate_pass') is False and
            admission.get('CPU_admission_for_declared_synthetic_standalone_callback_cohort_only') is False and
            admission.get('production_or_listening_or_physical_delay_admission') is False and admission.get('native_member_witness')==plan['native_summary'],
            'Completed actual native80 admission is required before any device connection')
        parent=checked_json(view,admission.get('source_process'));quality=checked_json(view,admission.get('summary'))
        require(parent.get('schema')=='voxshift-blocked34-process-exit-v1' and parent.get('study')==plan['study'] and
            parent.get('stage')=='native-preflights' and parent.get('returncode')==0 and parent.get('argv')==parent.get('actual_completed_process_args') and
            parent.get('finalized_after_run_case_cleanup') is True and parent.get('artifact')==admission['summary'] and
            quality.get('target')=='native' and quality.get('status')=='completed_native_preflights_only_no_timing_no_cpu_admission' and
            quality.get('preflights_only') is True and quality.get('timing_started') is False and quality.get('cpu_admission') is False,
            'Actual complete untimed native80 parent/result required')
        folder=Path(admission['summary']['path']).parent
        evidence={str(p.relative_to(folder)):view.sha256(p) for p in sorted(folder.rglob('*.json')) if p.is_file()}
        require(parent.get('evidence_files')==evidence,'Complete native80 scalar evidence membership/digests changed')
        return {'authorization':authorization,'START':start,'native_admission':auth['native_admission'],
            'source_process':admission['source_process'],'native80_summary':admission['summary'],'auth':auth,'start':go}


def binding(plan,native):
    with ArtifactSnapshot() as view:
        for key in ('native_runner','native_plan','completed32_runner','remote_adapter'):
            require(view.identity(plan[key]['path'])==plan[key],'Frozen witness/transport source changed')
        summary=checked_json(view,plan['native_summary']);check=checked_json(view,plan['native_check']);outer=checked_json(view,plan['native_outer']);audit=checked_json(view,plan['independent_audit'])
        require(summary.get('status')=='completed_native_witness_only' and summary.get('pass') is True and summary.get('cleanup_passed') is True and
            check.get('status')=='passed_native_witness_receipt_check' and check.get('pass') is True and check.get('summary')==plan['native_summary'] and
            check.get('parent_process')==plan['native_outer'] and outer.get('actual_exec_command_result',{}).get('exit_code')==0 and
            audit.get('schema')=='voxshift-blocked34-independent-native-witness-review-v1' and audit.get('status')=='passed_read_only_receipt_and_source_review' and
            audit.get('summary')==plan['native_summary'] and audit.get('strict_checker')==plan['native_check'] and audit.get('actual_parent')==plan['native_outer'],
            'Completed native34 witness/check/independent audit required')
        sdk_scripts=Path(plan['transport_sdk_snapshot'])/'sdk/scripts'
        for name,digest in plan['sdk_python_files'].items():
            path=sdk_scripts/name;require(path.is_file() and not path.is_symlink() and path.resolve().parent==sdk_scripts.resolve() and view.sha256(path)==digest,'Frozen SDK SSH dependency changed')
        native_plan=checked_json(view,plan['native_plan'])
        actual=native.bind(native_plan)
        require(actual==summary['before']==summary['after'] and len(actual['binaries'])==12,'Actual native/ARM compiled cohort changed')
        sdk=checked_json(view,native_plan['sdk_build']);sdk_artifacts={}
        for role,project in (('baseline32',sdk['baseline32']['project']),('candidate34',sdk['candidate34'])):
            source_root=Path(project['path'])/'src'
            sources={p.name:view.sha256(p) for p in sorted(source_root.iterdir()) if p.is_file()}
            require(len(sources)==14 and sources==project['source14'],'Actual original SDK source14 changed')
            binaries={}
            for relative,digest in project['binaries'].items():
                binary=Path(project['path'])/relative;require(view.sha256(binary)==digest,'Actual original SDK library changed')
                binaries[relative]=view.identity(binary)
            sdk_artifacts[role]={'source14':sources,'binaries':binaries,'definitions28':project['definitions']}
        old_include=Path(sdk['before']['plan']['baseline_runtime30_include'])/'dsp_lab'
        old_headers={p.name:view.sha256(p) for p in sorted(old_include.iterdir()) if p.is_file()}
        require(len(old_headers)==59 and old_headers==sdk['before']['baseline_headers59'],'Actual original runtime30 header59 changed')
        return {'compiled_cohort':actual,'native_plan':native_plan,'native_summary':plan['native_summary'],'native_check':plan['native_check'],
            'native_outer':plan['native_outer'],'independent_audit':plan['independent_audit'],'remote_adapter':plan['remote_adapter'],
            'sdk_python_files':plan['sdk_python_files'],'transport_sdk_snapshot':plan['transport_sdk_snapshot'],
            'sdk_artifacts':sdk_artifacts,'baseline_header59':old_headers}


def run(args):
    plan=json.loads((ROOT/'plan34.json').read_text());authorization=ident(args.root_authorization);start=ident(args.device_start)
    gate=prerequisites(plan,authorization,start,fresh=True)
    require(platform.machine().lower() in ('arm64','aarch64') and sys.byteorder=='little','This bounded coordinator reuses the ARM64 native checker lane policy')
    native=load_module(plan['native_runner']['path'],'blocked34_arm_existing_checks');before=binding(plan,native)
    require(not (ROOT/'execution-started34.json').exists(),'This ARM START has already been consumed; root review/new context required')
    RESULTS.mkdir(exist_ok=False)
    claim={'authorization':authorization,'START':start,'source_freeze':gate['auth']['source_freeze'],'claimed_unix':time.time(),'scope':'one bounded ARM member study'}
    write_json(ROOT/'execution-started34.json',claim)
    report={'schema':'voxshift-blocked34-arm-witness-run-v1','target':'device','status':'running','pass':False,'scope':plan['scope'],
        'plan':ident(ROOT/'plan34.json'),'driver':ident(__file__),'coordinator_argv':[sys.executable,*sys.argv],'gate':gate,'before':before,
        'normal_rows':{},'forced_controls':{},'comparisons':{},'remote_operations':[],'remote_directory':None,'owned_remote_paths':[],
        'cleanup_passed':False,'finalized_after_cleanup':False,'started_unix':time.time()}
    output=RESULTS/'summary.json';save=lambda:write_json(output,report)
    remote=None;failure=None;owned=[];directory=None;remote_local_tmp=None
    def unchanged():
        require(prerequisites(plan,authorization,start,fresh=True)==gate and binding(plan,native)==before,'ARM authorization/source/native80/cohort changed')
    def text(command):
        rc,stdout,stderr=remote.text(command,timeout=60)
        report['remote_operations'].append({'command':command,'returncode':rc,'stdout':stdout,'stderr':stderr});save()
        require(rc==0,'Existing verified SDK ARM operation failed');return stdout
    def hashes():
        return {line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in text('sha256sum '+shlex.join(owned)).splitlines()}
    def one(contraction,role,replay,forced):
        unchanged();key=contraction+'-'+role;local=before['compiled_cohort']['binaries'][key+'-arm64']
        require(local['target']=='arm64','Only already-compiled A55 witnesses may transfer/execute')
        argv=[directory+'/'+key];command=shlex.join(argv);entry={'argv':argv,'remote_command':command,'binary':local['binary'],
            'compiled_receipt':local['compiled_receipt'],'transport':'existing verified SDK Remote.run','returncode':None,'scratch_removed':False,
            'authorized_start_unix':time.time()}
        row={'contraction':contraction,'role':role,'binary':local['binary'],'compiled_receipt':local['compiled_receipt'],'runs':[]}
        target=report['forced_controls'].setdefault(key,row) if forced else report['normal_rows'].setdefault(key,row)
        target['runs'].append(entry);save();scratch=None
        try:
            rc,raw,stderr=remote.run(command,stdin=b'',timeout=240)
            require(isinstance(raw,bytes) and isinstance(stderr,str),'Existing SDK raw ARM response types differ')
            entry.update({'actual_remote_command':command,'returncode':rc,'stderr_text':stderr,'remote_output_bytes':len(raw)})
            log=RESULTS/(key+'-'+str(replay)+'.stderr.log');log.write_text(stderr);entry['stderr']=ident(log)
            with audio_workspace() as scratch:
                stdout=scratch/'complete10.f32';stdout.write_bytes(raw);entry['stdout_before_cleanup']={**ident(stdout),'bytes':len(raw)}
                diagnostics=[json.loads(line) for line in stderr.splitlines() if line.startswith('{')]
                if len(diagnostics)==1: entry['diagnostic']=diagnostics[0]
                save();require(rc==(23 if forced else 0),'Actual ARM witness exit differs')
                require(len(diagnostics)==1,'Exactly one actual ARM diagnostic required');native.check_diagnostic(entry['diagnostic'],role,forced)
                require(len(raw)==441000,'Complete441000-byte ARM stream required')
                samples=np.fromfile(stdout,dtype='<f4').reshape(11025,10);require(np.isfinite(samples).all(),'Actual ARM output is not finite10cols')
                entry.update({'finite_shape':[11025,10],'output_sha256':hashlib.sha256(samples[:,8:10].tobytes()).hexdigest(),
                    'raw_dry_sha256':hashlib.sha256(samples[:,6:8].tobytes()).hexdigest(),'diagnostic_gate_pass':True})
                if forced: target.update({'expected_exit':23,'positive_allocation_control':True,'pass':True})
                save();return samples
        except BaseException as error:
            entry['error']=repr(error);raise
        finally:
            entry['local_workspace_created']=scratch is not None
            entry['scratch_removed']=scratch is None or not scratch.exists();save()
    save()
    try:
        adapter=native.load_module(before['native_plan']['numeric_adapter'],'blocked34_arm_existing_numeric')
        from dsp_lab.metrics import rms
        from dsp_lab.quality import windowed_residual_metrics
        from dsp_lab.waveform import compare,stats
        numeric=adapter.functions(Path(before['native_plan']['numeric_source']),adapter.SCALAR_NAMES,
            dict(np=np,rms=rms,windowed_residual_metrics=windowed_residual_metrics,compare=compare,stats=stats))
        policy=json.loads(Path(before['native_plan']['numeric_policy']).read_text())
        calibration=native.load_module(before['native_plan']['numeric_calibration_source'],'blocked34_arm_existing_calibration').calibration(numeric,policy)
        path=RESULTS/'numeric-calibration.json';write_json(path,calibration);report['numeric_calibration']={**ident(path),'pass':calibration['pass']};save()
        require(calibration['pass'],'Original numeric calibration failed before device connection')
        unchanged();transport=native.load_module(plan['remote_adapter']['path'],'blocked34_existing_VerifiedRemote')
        require(transport.sdk_python_dependencies(Path(plan['transport_sdk_snapshot']))==plan['sdk_python_files'],'Actual SDK SSH dependency discovery differs')
        remote=transport.remote_class(Path(plan['transport_sdk_snapshot']))(plan['device_host'])
        report['architecture']=text('uname -m').strip();require(report['architecture']=='aarch64','Actual device must report aarch64')
        created=text('mktemp -d '+shlex.quote(plan['remote_directory_prefix']+'XXXXXX')).strip()
        suffix=created[len(plan['remote_directory_prefix']):] if created.startswith(plan['remote_directory_prefix']) else ''
        require(len(suffix)>=6 and suffix.isascii() and suffix.isalnum(),'Invalid exact-owned ARM directory')
        directory=created
        report['remote_directory']=directory
        names=[contraction+'-'+role for contraction in plan['contractions'] for role in ('baseline32','candidate34','candidate34-forced')]
        owned=[directory+'/'+name for name in names];report['owned_remote_paths']=owned;save()
        payload=io.BytesIO();expected={}
        with tarfile.open(fileobj=payload,mode='w') as archive:
            for name in names:
                binary=before['compiled_cohort']['binaries'][name+'-arm64']['binary'];archive.add(binary['path'],arcname=name);expected[name]=binary['sha256']
        report['expected_transferred_binary_hashes']=expected
        unchanged();command='tar -xf - -C '+shlex.quote(directory)
        rc,unused,stderr=remote.run(command,stdin=payload.getvalue(),timeout=60)
        report['remote_operations'].append({'command':command,'returncode':rc,'stderr':stderr,'payload_sha256':hashlib.sha256(payload.getvalue()).hexdigest()});save()
        require(rc==0,'Existing SDK exact-owned ARM transfer failed');text('chmod 755 '+shlex.join(owned))
        report['transferred_binary_hashes']=hashes();require(report['transferred_binary_hashes']==expected,'Actual transferred6 A55 binary hashes differ');save()
        for contraction in plan['contractions']:
            streams={};reference=candidate=samples=None
            try:
                for role in plan['normal_roles']:
                    key=contraction+'-'+role
                    for replay in range(2):
                        samples=one(contraction,role,replay,False)
                        if replay==0: streams[role]=samples
                        else:
                            same=streams[role].tobytes()==samples.tobytes();report['normal_rows'][key].update({'own_replay_all10_bits_exact':same,'pass':same})
                            require(same,'Exact ARM own replay failed');samples=None
                    if role=='baseline32':
                        reference=streams[role];context=numeric['context'](reference[:,6:8],reference[:,8:10],44100)
                        path=RESULTS/(contraction+'-reference-context.json');write_json(path,{'before_candidate_output_access':True,'context':context,'reference_run':report['normal_rows'][key]['runs'][0]})
                        report['comparisons'][contraction]={'reference_context':ident(path)};save()
                reference,candidate=streams['baseline32'],streams['candidate34']
                measured=numeric['numeric_report'](reference[:,8:10],candidate[:,8:10],context,44100,policy);path=RESULTS/(contraction+'-numeric.json');write_json(path,measured)
                dry=reference[:,6:8].tobytes()==candidate[:,6:8].tobytes()
                report['comparisons'][contraction].update({'numeric':{**ident(path),'pass':measured['pass']},'raw_dry_bits_exact':dry,
                    'cross_role_output_exact_descriptive':reference[:,8:10].tobytes()==candidate[:,8:10].tobytes(),'pass':bool(measured['pass'] and dry)});save()
                require(measured['pass'] and dry,'Original ARM numeric/raw-dry gate failed');samples=one(contraction,plan['forced_role'],0,True);samples=None
            finally: streams.clear();reference=candidate=samples=None
        require(set(report['normal_rows'])=={c+'-'+r for c in plan['contractions'] for r in plan['normal_roles']} and
            set(report['forced_controls'])=={c+'-'+plan['forced_role'] for c in plan['contractions']},'Complete ARM cohort required')
        require(sum(len(r['runs']) for r in [*report['normal_rows'].values(),*report['forced_controls'].values()])==10,'Exactly10 ARM witness processes required')
        unchanged();report['remote_hashes_after']=hashes();require(report['remote_hashes_after']==expected,'Remote witness binaries changed')
        report['after']=binding(plan,native);require(report['after']==before,'ARM local source/runtime/cohort changed')
    except BaseException as error:
        failure=error;report['error']=repr(error)
    finally:
        cleanup=[]
        if remote is not None:
            try:
                if directory is not None:
                    if owned: text('rm -f '+shlex.join(owned))
                    text('rmdir '+shlex.quote(directory));text('test ! -e '+shlex.quote(directory))
                report['remote_exact_owned_cleanup']=True
                report['remote_cleanup_scope']='Exact registered files and accepted owned directory' if directory is not None else 'No accepted remote directory'
            except BaseException as error: cleanup.append('Exact-owned remote cleanup failed: '+repr(error))
            try:
                remote_local_tmp=getattr(remote,'_tmp',None);remote.close()
                report['SDK_remote_closed']=True;report['SDK_local_temp_removed']=remote_local_tmp is None or not Path(remote_local_tmp).exists()
                require(report['SDK_local_temp_removed'],'Existing SDK local SSH scratch remained')
            except BaseException as error: cleanup.append('Existing SDK close failed: '+repr(error))
        else:
            report['remote_exact_owned_cleanup']=True;report['SDK_remote_closed']=True;report['SDK_local_temp_removed']=True
            report['remote_cleanup_scope']='No verified SDK Remote object created'
        runs=[run for row in [*report['normal_rows'].values(),*report['forced_controls'].values()] for run in row['runs']]
        if not all(run['scratch_removed'] for run in runs): cleanup.append('Local exact-owned stream workspace cleanup incomplete')
        report['cleanup_errors']=cleanup;report['cleanup_passed']=not cleanup;report['finalized_after_cleanup']=True;report['ended_unix']=time.time()
        if cleanup and failure is None: failure=RuntimeError('; '.join(cleanup))
        report['pass']=failure is None;report['status']='completed_arm_witness_only' if failure is None else 'failed_arm_witness_retained'
        if failure is not None: report['error']=repr(failure)
        save()
    if failure is not None: raise failure
    print(output)


def check():
    plan=json.loads((ROOT/'plan34.json').read_text());path=RESULTS/'summary.json';record=json.loads(path.read_text())
    require(record['schema']=='voxshift-blocked34-arm-witness-run-v1' and record['status']=='completed_arm_witness_only' and record['pass'] and
        record['target']=='device' and record['architecture']=='aarch64' and record['cleanup_passed'] and record['finalized_after_cleanup'],'Completed cleaned ARM-only receipt required')
    native=load_module(plan['native_runner']['path'],'blocked34_arm_receipt_checks')
    require(record['before']==record['after']==binding(plan,native),'Actual ARM/local cohort binding changed')
    require(prerequisites(plan,record['gate']['authorization'],record['gate']['START'],fresh=False)==record['gate'],'Historical exact ARM authorization/native80 binding differs')
    require(record['plan']==ident(ROOT/'plan34.json') and record['driver']==ident(__file__),'ARM run source identity differs')
    expected={contraction+'-'+role:record['before']['compiled_cohort']['binaries'][contraction+'-'+role+'-arm64']['binary']['sha256']
        for contraction in plan['contractions'] for role in ('baseline32','candidate34','candidate34-forced')}
    require(record['expected_transferred_binary_hashes']==record['transferred_binary_hashes']==record['remote_hashes_after']==expected,'Transferred6 A55 hash proof required')
    inventories=[operation for operation in record['remote_operations'] if operation['command'].startswith('sha256sum ')]
    require(len(inventories)==2 and all(operation['returncode']==0 and
        {line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in operation['stdout'].splitlines()}==expected for operation in inventories),
        'Actual remote before/after binary hash inventories required')
    calibration=record['numeric_calibration'];require(ident(calibration['path'])=={k:calibration[k] for k in ('path','sha256')},'Original ARM calibration identity changed')
    calibrated=json.loads(Path(calibration['path']).read_text())
    require(calibration['pass'] and calibrated['pass'] and len(calibrated['controls'])==8 and all(row['correct_outcome'] for row in calibrated['controls']),'Original ARM numeric calibration required')
    require(set(record['normal_rows'])=={c+'-'+r for c in plan['contractions'] for r in plan['normal_roles']} and
        set(record['forced_controls'])=={c+'-'+plan['forced_role'] for c in plan['contractions']},'Exact ARM normal/control key inventory required')
    count=0
    for forced,rows in ((False,record['normal_rows']),(True,record['forced_controls'])):
        require(len(rows)==(2 if forced else 4),'ARM normal/control row count differs')
        for key,row in rows.items():
            compiled=record['before']['compiled_cohort']['binaries'][key+'-arm64'];binary=compiled['binary']
            require(row['pass'] and row['binary']==binary and row['compiled_receipt']==compiled['compiled_receipt'] and
                len(row['runs'])==(1 if forced else 2),'Actual ARM compiled role differs')
            for entry in row['runs']:
                count+=1;require(entry['argv']==[record['remote_directory']+'/'+key] and entry['actual_remote_command']==entry['remote_command']==shlex.join(entry['argv']) and
                    entry['returncode']==(23 if forced else 0) and entry['binary']==binary and entry['compiled_receipt']==compiled['compiled_receipt'],
                    'Actual SDK remote command/exit/binary differs')
                require(entry['stdout_before_cleanup']['bytes']==441000 and entry['finite_shape']==[11025,10] and entry['diagnostic_gate_pass'] and
                    entry['scratch_removed'] and not Path(entry['stdout_before_cleanup']['path']).exists(),'Complete ARM stream/cleanup receipt differs')
                require(ident(entry['stderr']['path'])==entry['stderr'] and Path(entry['stderr']['path']).read_text()==entry['stderr_text'],'Actual ARM stderr changed')
                diagnostics=[json.loads(line) for line in entry['stderr_text'].splitlines() if line.startswith('{')]
                require(len(diagnostics)==1 and diagnostics[0]==entry['diagnostic'],'Actual ARM diagnostic JSON differs')
                native.check_diagnostic(entry['diagnostic'],row['role'],forced)
                require(record['gate']['start']['created_unix']<=entry['authorized_start_unix']<=record['gate']['start']['expires_unix'],'ARM child started outside fresh root START')
            if forced: require(row['expected_exit']==23 and row['positive_allocation_control'],'ARM positive allocation control proof differs')
            else: require(row['own_replay_all10_bits_exact'] and row['runs'][0]['stdout_before_cleanup']['sha256']==row['runs'][1]['stdout_before_cleanup']['sha256'],'Exact ARM own replay proof differs')
    require(count==10,'Exactly10 ARM witness runs required')
    require(set(record['comparisons'])==set(plan['contractions']) and record['remote_exact_owned_cleanup'] and record['SDK_remote_closed'] and record['SDK_local_temp_removed'],'Complete ARM comparison and SDK cleanup proof required')
    for contraction,comparison in record['comparisons'].items():
        numeric=comparison['numeric'];require(ident(numeric['path'])=={k:numeric[k] for k in ('path','sha256')} and numeric['pass'] and
            json.loads(Path(numeric['path']).read_text())['pass'] and comparison['pass'] and comparison['raw_dry_bits_exact'],'Original ARM numeric/rawdry gate proof differs')
        base=record['normal_rows'][contraction+'-baseline32']['runs'][0];candidate=record['normal_rows'][contraction+'-candidate34']['runs'][0]
        require(base['raw_dry_sha256']==candidate['raw_dry_sha256'] and comparison['cross_role_output_exact_descriptive']==(base['output_sha256']==candidate['output_sha256']),'ARM exact/descriptive stream hashes differ')
        context=comparison['reference_context'];require(ident(context['path'])==context,'ARM reference context changed')
        frozen=json.loads(Path(context['path']).read_text());require(frozen['before_candidate_output_access'] and frozen['reference_run']==base,'ARM reference chronology differs')
    parent_path=ROOT/plan['parent_process'];parent=json.loads(parent_path.read_text())
    expected_argv=[sys.executable,'-B','-I',str(ROOT/'arm_witness34.py'),'run','--root-authorization',record['gate']['authorization']['path'],
        '--device-start',record['gate']['START']['path']]
    require(parent['schema']=='voxshift-blocked34-outer-arm-witness-process-v1' and parent['attempt']==1 and parent['argv']==expected_argv and
        parent['actual_exec_command_result']['exit_code']==0,'Actual outer ARM parent argv/exit required')
    result={'schema':'voxshift-blocked34-arm-witness-receipt-check-v1','status':'passed_arm_witness_receipt_check','pass':True,
        'summary':ident(path),'parent_process':ident(parent_path),'checker':ident(__file__),'actual_ARM_runs':count,
        'scope':'Read-only retained-source/process/hash/scalar check; no remote/device process from check mode.'}
    output=RESULTS/'check.json';require(not output.exists(),'ARM check receipt already exists');write_json(output,result);print(output)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    command=sub.add_parser('run');command.add_argument('--root-authorization',type=Path,required=True);command.add_argument('--device-start',type=Path,required=True)
    sub.add_parser('check');arguments=parser.parse_args()
    if arguments.action=='run': run(arguments)
    else: check()
