"""Thin prospective cold-stage02 adapter: plan, then root-reviewed run.

Only generated synthetic prefix audio enters existing DSP Lab/SDK transport.
No stage-cost interpretation or production deadline acceptance is performed.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import io
import json
import shlex
import subprocess
import sys
import tarfile
import time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent
OWN=Path(__file__).resolve()
PIN='000e7576c145216fbe9337f85f4b565112726754'
PREVIOUS=Path('/private/tmp/voxshift-fft-pitch27')
REMOTE_ADAPTER=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/comparison/rolling100_arm_functional.py')
SDK=Path('/private/tmp/voxshift-latency2/root/sdk-build014/freeze')
COMPOSITIONS=('full26','fft27')
ROLES=('uninstrumented','instrumented')


def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def package():
    value=toolchain()
    if value.get('source_commit')!=PIN or value.get('editable_install'):
        raise ValueError('Use the existing published27 noneditable interpreter')
    return value


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value)
    return value


def verify_artifacts(value):
    if isinstance(value,dict):
        if 'path' in value and 'sha256' in value:
            actual=ident(value['path'])
            if actual['path']!=value['path'] or actual['sha256']!=value['sha256']:
                raise ValueError('Frozen artifact changed: '+value['path'])
        for item in value.values():verify_artifacts(item)
    elif isinstance(value,list):
        for item in value:verify_artifacts(item)


def cohort_bindings():
    build_path=HERE/'build-cold-stage02.json';build=json.loads(build_path.read_text())
    if build.get('status')!='built-no-capture-no-timing' or build['dsp_lab']!=package():
        raise ValueError('Completed matching four-partner build required')
    stage_path=HERE/'probe-build-cold-stage02.json';stage=json.loads(stage_path.read_text())
    plain_path=PREVIOUS/'probe-build27.json';plain=json.loads(plain_path.read_text())
    if stage['dsp_lab']!=package() or plain['dsp_lab']!=package():raise ValueError('Probe package differs')
    result={'package':package(),'driver':ident(OWN),'case_helper':ident(HERE/'case_cold_stage02.py'),
        'validator':ident(HERE/'validate_cold_stage02.py'),'diagnostic_source_plan':ident(HERE/'diagnostic-plan-cold-stage02.json'),
        'original20':ident(HERE/'original20-inputs-controls-cold-stage02.json'),
        'build_receipt':ident(build_path),'stage_probe_receipt':ident(stage_path),'plain_probe_receipt':ident(plain_path),
        'preparation_manifest':build['preparation_manifest'],'source_binding':build['source_binding'],
        'stage_probe_source':ident(HERE/'alternative_telemetry_probe_cold_stage02.cpp'),
        'plain_probe_source':ident(PREVIOUS/'alternative_telemetry_probe.cpp'),'abi':ident(HERE/'cold_stage02_abi.hpp'),
        'libraries':{},'probes':{},'compiled_source_files':{},'definitions':{}}
    if stage['source_sha256']!=result['stage_probe_source']['sha256'] or plain['source_sha256']!=result['plain_probe_source']['sha256']:
        raise ValueError('Probe build/source binding changed')
    for composition in COMPOSITIONS:
        result['definitions'][composition]=ident(HERE/('composition-'+composition+'-cold-stage02.json'))
        for role in ROLES:
            key=composition+'-'+role;entry=build['projects'][key]
            if entry.get('returncode')!=0:raise ValueError('Partner build failed')
            project=Path(entry['path'])
            for name,digest in entry['source14'].items():
                item=ident(project/'src'/name)
                if item['sha256']!=digest:raise ValueError('Compiled source changed')
                result['compiled_source_files'][key+'/'+name]=item
            for target in ('native','arm64'):
                selected=[(name,digest) for name,digest in entry['binaries'].items()
                    if ('/native/' in '/'+name if target=='native' else name.endswith('-arm64.so'))]
                if len(selected)!=1:raise ValueError('Exact target partner binary required')
                name,digest=selected[0];item=ident(project/name)
                if item['sha256']!=digest:raise ValueError('Built partner binary changed')
                result['libraries'][key+'-'+target]=item
    for role,receipt in (('uninstrumented',plain),('instrumented',stage)):
        for target in ('native','arm64'):
            entry=receipt['builds'][target]
            if entry['returncode']!=0:raise ValueError('Probe build failed')
            item=ident(entry['path'])
            if item['sha256']!=entry['sha256']:raise ValueError('Probe binary changed')
            result['probes'][role+'-'+target]=item
    verify_artifacts(result)
    return result


def argv_for(probe,library,metadata,case):
    return [probe,library,'44100','128',metadata,str(case['pitch']),str(case['formant']),'1',
        str(case['drive']),str(case['mode']),str(case['mix']),str(case['bypass']),str(case['link']),str(case['output'])]


def entries_for(bindings,target,case):
    key_target='native' if target=='native' else 'arm64'
    result=[]
    for composition in COMPOSITIONS:
        for role in ROLES:
            key=composition+'-'+role
            probe=bindings['probes'][role+'-'+key_target];library=bindings['libraries'][key+'-'+key_target]
            result.append({'id':key,'composition':composition,'role':role,'probe':probe,'library':library,
                'argv_template':argv_for(probe['path'],library['path'],'OWNED_METADATA_JSON',case)})
    return result


def native_evidence(path,bindings,prefix_hash,device_window):
    summary=ident(path);value=json.loads(Path(path).read_text())
    required={composition+'-'+role for composition in COMPOSITIONS for role in ROLES}
    if (value.get('schema')!='voxshift-cold-stage02-execution-result-v1' or value.get('target')!='native'
            or value.get('status')!='completed_diagnostic_all_partner_identity_pass'
            or value.get('all_partner_identity_pass') is not True or set(value.get('captures',{}))!=required
            or value['cohort_bindings']!=bindings or value['input_sha256']!=prefix_hash
            or set(value.get('identity_commands',{}))!=set(COMPOSITIONS)
            or set(value.get('identity_reports',{}))!=set(COMPOSITIONS)):
        raise ValueError('Matching passing ABI2 native diagnostic and command receipts required')
    if device_window==value['quiet_window']:raise ValueError('Device needs a fresh root quiet-window name')
    proof={'summary':summary,'identity_reports':value['identity_reports'],
           'identity_commands':value['identity_commands'],'capture_records':{}}
    for composition in COMPOSITIONS:
        command_id=value['identity_commands'][composition];gate_id=value['identity_reports'][composition]
        verify_artifacts(command_id);verify_artifacts(gate_id)
        command=json.loads(Path(command_id['path']).read_text());gate=json.loads(Path(gate_id['path']).read_text())
        if (command.get('returncode')!=0 or command.get('validator')!=bindings['validator']
                or command.get('gate')!=gate_id or gate.get('pass') is not True
                or gate.get('schema')!='voxshift-cold-stage02-output-identity-gate-v1'
                or gate.get('composition')!=composition):
            raise ValueError('Native validator requires BOTH returncode0 and matching JSONpass/command binding')
    for name,entry in value['captures'].items():
        if entry.get('status')!='captured' or entry.get('returncode')!=0:
            raise ValueError('Every native partner process must exit successfully')
        verify_artifacts(entry['record']);proof['capture_records'][name]=entry['record']
    return proof


def plan(args):
    if args.output.exists():raise FileExistsError(args.output)
    if not args.quiet_window:raise ValueError('Root must name the target serial window')
    bindings=cohort_bindings()
    prospective=json.loads((HERE/'diagnostic-plan-cold-stage02.json').read_text())
    data,case=load_module(HERE/'case_cold_stage02.py','cold_stage02_source_plan').selected_input()
    if data.shape!=(16384,2) or not np.isfinite(data).all():raise ValueError('Fixed source prefix differs')
    prefix_hash=hashlib.sha256(data.astype('<f4').tobytes()).hexdigest()
    native=None;native_proof=None
    if args.target=='device':
        if args.native_summary is None:raise ValueError('Passing fresh ABI2 native diagnostic is mandatory')
        native_proof=native_evidence(args.native_summary,bindings,prefix_hash,args.quiet_window)
        native=native_proof['summary']
    entries=entries_for(bindings,args.target,case)
    value={'schema':'voxshift-cold-stage02-execution-plan-v1','target':args.target,'quiet_window':args.quiet_window,
        'cohort_bindings':bindings,'native_prerequisite':native,'native_proof':native_proof,'case':case,'input_sha256':prefix_hash,
        'rate':44100,'block':128,'callbacks':128,'frames':16384,'entries':entries,
        'remote_adapter':ident(args.remote_adapter),'sdk_snapshot':str(args.sdk_snapshot.resolve(strict=True)),
        'remote_source':ident(args.sdk_snapshot/'sdk/scripts/mpc_remote.py'),
        'host':'192.168.1.20' if args.target=='device' else None,
        'plan_invocation':[sys.executable,*sys.argv],
        'diagnostic_only':True,'production_cpu_admission':False,
        'source_policy':prospective['source_recipe'],'stage_overlap':prospective['stage_overlap'],
        'policy':'Each of four partners once, fixed original synthetic prefix. Exact own-composition output/control gate before any cost interpretation; no retries, fitted outputs, stage interpretation or deadline admission.'}
    write_json(args.output,value)


def read_plan(path):
    value=json.loads(path.read_text())
    if value.get('schema')!='voxshift-cold-stage02-execution-plan-v1' or value['cohort_bindings']!=cohort_bindings():
        raise ValueError('Frozen plan/cohort changed')
    verify_artifacts(value)
    if (value['target'] not in ('native','device') or
            (value['rate'],value['block'],value['callbacks'],value['frames'])!=(44100,128,128,16384) or
            value['entries']!=entries_for(value['cohort_bindings'],value['target'],value['case']) or
            value['host']!=('192.168.1.20' if value['target']=='device' else None)):
        raise ValueError('Prospective target, prefix, commands or partner order changed')
    if value['target']=='device':
        if value['native_prerequisite'] is None:raise ValueError('Native prerequisite missing')
        expected=native_evidence(value['native_prerequisite']['path'],value['cohort_bindings'],value['input_sha256'],value['quiet_window'])
        if expected!=value['native_proof']:raise ValueError('Native summary/validator-command evidence changed')
    elif value.get('native_proof') is not None:
        raise ValueError('Unexpected native prerequisite for native plan')
    return value


def run(args):
    value=read_plan(args.plan)
    if not args.quiet_window or args.quiet_window!=value['quiet_window']:raise ValueError('Root must supply the exact target plan quiet-window name')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    report={'schema':'voxshift-cold-stage02-execution-result-v1','status':'starting','target':value['target'],
        'quiet_window':args.quiet_window,'plan':ident(args.plan),'cohort_bindings':value['cohort_bindings'],
        'input_sha256':value['input_sha256'],'started_unix':time.time(),'captures':{},'identity_reports':{},'identity_commands':{},'identity_outcomes':{},
        'device':{},'cleanup':'pending','diagnostic_only':True,'production_cpu_admission':False,
        'stage_interpretation_performed':False,'all_partner_identity_pass':False}
    report['run_invocation']=[sys.executable,*sys.argv]
    save=lambda:write_json(out/'summary.json',report)
    save()
    remote=None;directory=None;owned=[];scratch_path=None
    def remote_text(command):
        code,stdout,stderr=remote.text(command,timeout=60)
        if code:raise RuntimeError('Existing SDK remote command failed: '+stderr)
        return stdout
    try:
        data,case=load_module(HERE/'case_cold_stage02.py','cold_stage02_source_run').selected_input()
        if case!=value['case'] or hashlib.sha256(data.astype('<f4').tobytes()).hexdigest()!=value['input_sha256']:
            raise ValueError('Frozen generated source/control prefix changed')
        remote_files={}
        if value['target']=='device':
            policy=load_module(Path(value['remote_adapter']['path']),'cold_stage02_existing_sdk_policy')
            remote=policy.remote_class(Path(value['sdk_snapshot']))(value['host'])
            for name,command in (('architecture','uname -m'),('kernel','uname -r'),('cpu','cat /proc/cpuinfo'),('load_before','cat /proc/loadavg')):
                report['device'][name]=remote_text(command)
            if report['device']['architecture'].strip()!='aarch64':raise ValueError('Actual ARM64 target required')
            created=remote_text('mktemp -d /tmp/voxshift-cold-stage02.XXXXXX').strip()
            if not created.startswith('/tmp/voxshift-cold-stage02.') or any(c.isspace() for c in created):raise ValueError('Invalid exact owned remote directory')
            directory=created
            for entry in value['entries']:
                remote_files['probe-'+entry['role']]=entry['probe']
                remote_files[entry['id']+'.so']=entry['library']
            owned=[directory+'/'+name for name in remote_files]+[directory+'/metadata.json']
            payload=io.BytesIO()
            with tarfile.open(fileobj=payload,mode='w') as archive:
                for name,item in remote_files.items():archive.add(item['path'],arcname=name)
            code,_,error=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=60)
            if code:raise RuntimeError(error)
            remote_text('chmod 755 '+shlex.join(owned[:-1]))
            observed={line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in remote_text('sha256sum '+shlex.join(owned[:-1])).splitlines()}
            if observed!={name:item['sha256'] for name,item in remote_files.items()}:raise ValueError('Transferred binary digest changed')
        report['status']='capturing';save()
        with audio_workspace() as scratch:
            scratch_path=Path(scratch)
            for composition in COMPOSITIONS:
                outputs={};metadata_files={}
                for entry in [item for item in value['entries'] if item['composition']==composition]:
                    read_plan(args.plan)
                    metadata=scratch_path/(entry['id']+'-metadata.json')
                    if remote:
                        argv=argv_for(directory+'/probe-'+entry['role'],directory+'/'+entry['id']+'.so',directory+'/metadata.json',case)
                        code,raw,stderr=remote.run(shlex.join(argv),stdin=data.astype('<f4').tobytes(),timeout=240)
                        report['captures'][entry['id']]={'argv':argv,'returncode':code,'stderr':stderr,'returned_bytes':len(raw),'returned_sha256':hashlib.sha256(raw).hexdigest()};save()
                        if code:raise RuntimeError('Actual SDK diagnostic probe failed: '+stderr)
                        metadata.write_text(remote_text('cat '+shlex.quote(directory+'/metadata.json')))
                    else:
                        argv=argv_for(entry['probe']['path'],entry['library']['path'],str(metadata),case)
                        report['captures'][entry['id']]={'argv':argv,'status':'started'};save()
                        rendered=render_float32(argv,data);raw=rendered.astype('<f4').tobytes()
                    observed=json.loads(metadata.read_text())
                    audio=scratch_path/(entry['id']+'.f32');audio.write_bytes(raw)
                    retained=out/(entry['id']+'-capture.json')
                    write_json(retained,{'argv':argv,'library':entry['library'],'probe':entry['probe'],
                        'input_sha256':value['input_sha256'],'output_sha256':hashlib.sha256(raw).hexdigest(),
                        'output_bytes':len(raw),'metadata':observed,'diagnostic_only':True,'production_cpu_admission':False})
                    report['captures'][entry['id']].update(status='captured',returncode=0,record=ident(retained),output_sha256=hashlib.sha256(raw).hexdigest());save()
                    outputs[entry['role']]=audio;metadata_files[entry['role']]=metadata
                gate=out/(composition+'-output-identity.json')
                command=[sys.executable,str(HERE/'validate_cold_stage02.py'),'--composition',composition,
                    '--plain-output',str(outputs['uninstrumented']),'--instrumented-output',str(outputs['instrumented']),
                    '--plain-metadata',str(metadata_files['uninstrumented']),'--instrumented-metadata',str(metadata_files['instrumented']),
                    '--output',str(gate)]
                checked=subprocess.run(command,text=True,capture_output=True,timeout=60)
                command_path=out/(composition+'-identity-command.json')
                write_json(command_path,{'argv':command,'returncode':checked.returncode,'stdout':checked.stdout,'stderr':checked.stderr,
                    'validator':value['cohort_bindings']['validator'],'gate':ident(gate) if gate.is_file() else None})
                report['identity_commands'][composition]=ident(command_path);save()
                if not gate.is_file():raise RuntimeError('Partner output gate did not produce a retained result')
                gate_result=json.loads(gate.read_text())
                report['identity_reports'][composition]=ident(gate)
                report['identity_outcomes'][composition]={'validator_returncode':checked.returncode,
                    'json_gate_pass':gate_result.get('pass') is True,
                    'pass':checked.returncode==0 and gate_result.get('pass') is True}
                save()
                # No interpretation or retries; preserve both prospective composition captures on an identity failure.
            report['all_partner_identity_pass']=(set(report['identity_outcomes'])==set(COMPOSITIONS)
                and all(item['pass'] for item in report['identity_outcomes'].values())
                and len(report['captures'])==4
                and all(item.get('returncode')==0 and item.get('status')=='captured' for item in report['captures'].values()))
            report['status']='completed_diagnostic_all_partner_identity_pass' if report['all_partner_identity_pass'] else 'failed_partner_identity_retained'
            save()
        read_plan(args.plan)
    except Exception as error:
        report.update(status='failed_retained',error=repr(error));save();raise
    finally:
        try:
            if remote and directory:
                code,_,error=remote.text('rm -f '+shlex.join(owned),timeout=60)
                if code:raise RuntimeError(error)
                code,_,error=remote.text('rmdir '+shlex.quote(directory),timeout=60)
                if code:raise RuntimeError(error)
                report['cleanup']='Exact owned six binaries/metadata and empty remote directory removed; local audio_workspace closed'
            elif scratch_path is not None and scratch_path.exists():
                raise RuntimeError('Owned DSP Lab audio workspace remains')
            else:report['cleanup']='DSP Lab audio_workspace scopes closed; no synthetic output audio retained'
        except Exception as error:
            report.update(cleanup='Failed retained: '+repr(error),status='failed_cleanup_retained')
        finally:
            if remote:
                try:remote.close()
                except Exception as error:
                    report.update(remote_close_error=repr(error),status='failed_cleanup_retained')
            report['ended_unix']=time.time();save()
    print(out/'summary.json')
    if report['status']!='completed_diagnostic_all_partner_identity_pass':raise SystemExit(1)


def main():
    parser=argparse.ArgumentParser(description=__doc__);commands=parser.add_subparsers(dest='command',required=True)
    item=commands.add_parser('plan');item.add_argument('--target',choices=('native','device'),required=True)
    item.add_argument('--quiet-window',required=True);item.add_argument('--native-summary',type=Path)
    item.add_argument('--remote-adapter',type=Path,default=REMOTE_ADAPTER);item.add_argument('--sdk-snapshot',type=Path,default=SDK)
    item.add_argument('--output',type=Path,required=True);item.set_defaults(func=plan)
    item=commands.add_parser('run');item.add_argument('--plan',type=Path,required=True);item.add_argument('--quiet-window',required=True)
    item.add_argument('--output',type=Path,required=True);item.set_defaults(func=run)
    args=parser.parse_args();args.func(args)


if __name__=='__main__':main()
