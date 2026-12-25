"""Future root-only actual ARM member/type/layout/RT-allocation witness.
Uses the existing verified SDK remote adapter and exact two owned binaries.
No callback timing, app install/restart, private input, or new host mechanism.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,io,json,shlex,sys,tarfile,time
from dsp_lab.provenance import sha256,write_json
from twosum29_policy import OUT,STUDY,bound,ident,match,check_engine,arm_authorization

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root-authorization',type=Path,required=True);args=p.parse_args()
    b,package=bound();authorization=ident(args.root_authorization);arm_authorization(authorization)
    build_path=OUT/'arm-witness-build29.json';build=json.loads(build_path.read_text())
    if build.get('schema')!='voxshift-twosum29-arm-witness-build-v1' or build.get('status')!='built_not_executed' or build['dsp_lab']!=package or build['source_binding']!=ident(OUT/'source-binding29.json') or build['authorization']!=authorization or build['witness_source']!=ident(OUT/'fixtures/engine29.cpp') or set(build['builds'])!={'2','4'}:raise ValueError('Source-bound actual ARM witness build required')
    process=json.loads((OUT/'process-arm-witness-build29.json').read_text())
    if process.get('schema')!='voxshift-twosum29-process-exit-v1' or process.get('study')!=STUDY or process.get('returncode')!=0 or process.get('execution_binding')!=ident(OUT/'execution-binding29.json') or process.get('artifact')!=ident(build_path) or process.get('argv')!=[sys.executable,str(OUT/'build_arm_witness29.py'),'--root-authorization',authorization['path']]:raise ValueError('Actual matching ARM witness build process required')
    match(process['log'])
    for entry in build['builds'].values():
        match(entry)
        if entry['returncode']!=0:raise ValueError('Actual witness compilation failed')
    output=OUT/'arm-witness29.json'
    if output.exists():raise FileExistsError(output)
    report={'schema':'voxshift-twosum29-actual-arm-witness-v1','status':'running','passed':False,'dsp_lab':package,'source_binding':ident(OUT/'source-binding29.json'),'build':ident(build_path),'authorization':authorization,'started_unix':time.time(),'runs':{},'cleanup':'pending'}
    remote=None;directory=None;owned=[]
    def text(command):
        rc,stdout,stderr=remote.text(command,timeout=60)
        if rc:raise RuntimeError(stderr)
        return stdout
    try:
        spec=importlib.util.spec_from_file_location('voxshift29_existing_verified_sdk',b['bound_inputs']['remote_adapter']['path']);policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
        remote=policy.remote_class(Path(b['sdk_snapshot']))('192.168.1.20')
        report['architecture']=text('uname -m').strip()
        if report['architecture']!='aarch64':raise ValueError('Actual MPC ARM64 required')
        created=text('mktemp -d /tmp/voxshift-twosum29-witness.XXXXXX').strip()
        if not created.startswith('/tmp/voxshift-twosum29-witness.') or any(c.isspace() for c in created):raise ValueError('Bad exact-owned remote directory')
        directory=created
        owned=[directory+'/selector2',directory+'/selector4'];payload=io.BytesIO()
        with tarfile.open(fileobj=payload,mode='w') as archive:
            for selector in ('2','4'):archive.add(build['builds'][selector]['path'],arcname='selector'+selector)
        rc,_,error=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=60)
        if rc:raise RuntimeError(error)
        text('chmod 755 '+shlex.join(owned))
        actual={line.split()[-1].rsplit('/',1)[-1]:line.split()[0] for line in text('sha256sum '+shlex.join(owned)).splitlines()}
        if actual!={'selector'+key:value['sha256'] for key,value in build['builds'].items()}:raise ValueError('Transferred ARM witness hashes differ')
        for selector in (2,4):
            argv=directory+'/selector'+str(selector);rc,raw,stderr=remote.run(shlex.quote(argv),stdin=b'',timeout=240)
            entry={'argv':[argv],'returncode':rc,'stderr':stderr,'output_bytes':len(raw),'output_sha256':hashlib.sha256(raw).hexdigest(),'output_scope':'Declared internally generated rich220 stereo floats, discarded after complete length/hash check'}
            report['runs'][str(selector)]=entry;write_json(output,report)
            if rc:raise ValueError('Actual ARM witness process failed')
            entry['functional']=json.loads(stderr.splitlines()[-1]);check_engine(entry['functional'],selector,1 if selector==2 else 2)
            if len(raw)!=11025*2*4:raise ValueError('Complete actual ARM witness stream required')
        a,c=(report['runs'][str(key)]['functional'] for key in (2,4))
        for key in ('actual_member_tracker_size','actual_member_tracker_align','RealtimeEngine_size','RealtimeEngine_align'):
            if a[key]!=c[key]:raise ValueError('Actual ARM old2/new4 layout properties differ')
        report['exact_old2_new4_output_descriptive_only']=report['runs']['2']['output_sha256']==report['runs']['4']['output_sha256']
        report.update(status='passed_actual_source_bound_ARM_member_witness',passed=True)
    except BaseException as error:report.update(status='failed_retained',error=repr(error));raise
    finally:
        if remote:
            try:
                if directory:
                    rc,_,err=remote.text('rm -f '+shlex.join(owned),timeout=60)
                    if rc:raise RuntimeError(err)
                    rc,_,err=remote.text('rmdir '+shlex.quote(directory),timeout=60)
                    if rc:raise RuntimeError(err)
                    report['cleanup']='Exact owned witness binaries and empty directory removed'
            except Exception as error:report.update(cleanup='Cleanup failure retained: '+repr(error),status='failed_retained',passed=False)
            try:remote.close()
            except Exception as error:report.update(cleanup='Remote close failure retained: '+repr(error),status='failed_retained',passed=False)
        report['ended_unix']=time.time();report['scope']='Actual member type/compiled1-vs2/separate/deferred/startup/layout/finite/model/zero C++ tick-reset allocation witness only. No per-lag hardware counter, SDK callback timing, installed app, listening or CPU/default admission.';write_json(output,report)
    if report['passed'] is not True:raise RuntimeError('Actual ARM witness or exact owned cleanup failed')
    print(output)
if __name__=='__main__':main()
