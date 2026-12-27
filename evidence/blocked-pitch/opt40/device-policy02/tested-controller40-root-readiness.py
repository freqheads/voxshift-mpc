"""VoxShift36 four-role paced pilot. Root release required; no app/PCM actions."""
from pathlib import Path
import argparse,hashlib,importlib.util,io,json,os,shlex,sys,tarfile,time
import numpy as np
from dsp_lab import hosts
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.workspace import audio_workspace
ROOT=Path('/private/tmp/voxshift-budget36')
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def ident(p):return {'path':str(p),'sha256':sha256(p)}
def run(args):
    plan=json.loads((ROOT/'pilot-plan36.json').read_text())
    grant=json.loads(Path(args.release).read_text())
    assert grant['approved']is True and grant['plan_sha256']==sha256(ROOT/'pilot-plan36.json') and grant['adapter_sha256']==sha256(__file__)
    assert grant['root_device_readiness_accepted']is True and grant['host']=='192.168.1.20' and grant['accepts_buffered_rows_on_hard_failure']is True
    assert grant['created_unix']<=time.time()<grant['expires_unix']<=grant['created_unix']+1500
    prep=json.loads((ROOT/'pilot-prepare36.json').read_text())
    assert sha256(ROOT/'pilot-prepare36.json')==grant['preparation_sha256']
    assert sha256(ROOT/'pilot-acceptance36.json')==grant['acceptance_sha256']
    binding_id=prep['source_origins']['tools_binding']
    assert sha256(binding_id['path'])==binding_id['sha256']
    binding=json.loads(Path(binding_id['path']).read_text())
    assert binding['pass']is True and sys.flags.isolated and not os.environ.get('MPC_SSH_BIN')
    assert Path(sys.prefix).resolve()==Path(binding['prefix']).resolve()and toolchain()==binding['toolchain']
    assert Path(sys.executable).resolve()==Path(binding['interpreter']['path']).resolve()and sha256(sys.executable)==binding['interpreter']['sha256']
    assert sha256(hosts.__file__)==binding['hosts_module']['sha256']
    assert not (ROOT/'pilot-started36.json').exists()
    with (ROOT/'pilot-started36.json').open('x')as f:json.dump({'release':ident(Path(args.release)),'started_unix':time.time()},f)
    out=ROOT/'device36-pilot';out.mkdir(exist_ok=False)
    r={'schema':'voxshift36-sdk-paced-pilot-v1','status':'running','plan':ident(ROOT/'pilot-plan36.json'),'cells':[],'remote_commands':[],
       'started_unix':time.time(),'scope':'Standalone SDK synthetic pilot, four roles/four cases; no actual-app/xrun/audio/physical/default claim.'}
    expected_cells=len(plan['role_order'])*len(plan['cases'])
    r.update(expected_cells=expected_cells,scope='Standalone SDK synthetic pilot; no actual-app/xrun/audio/physical/default claim.')
    save=lambda:write_json(out/'summary.json',r)
    for item in [plan['fixture_source'],plan['observation_adapter'],plan['remote_adapter'],plan['guard'],plan['probe'],*plan['libraries'].values()]:assert sha256(item['path'])==item['sha256']
    factory=load(Path(plan['fixture_source']['path']),'pilot36_fixtures')
    validator=load(Path(plan['observation_adapter']['path']),'pilot36_observation')
    adapter=load(Path(plan['remote_adapter']['path']),'pilot36_remote')
    assert adapter.sdk_python_dependencies(Path(plan['sdk']))==prep['sdk_python_files']
    Base=adapter.remote_class(Path(plan['sdk']))
    class KeyRemote(Base):
      def _command(self,c):
        a=super()._command(c);return[a[0],'-o','PreferredAuthentications=publickey','-o','PasswordAuthentication=no','-o','KbdInteractiveAuthentication=no',*a[1:]]
    remote=None;directory=None;active=None;failure=None;cleanup_error=None;retain_remote=False
    deadline=time.monotonic()+min(1500,grant['expires_unix']-time.time())
    def text(c,optional=False):
      remain=deadline-time.monotonic()-5;assert remain>0
      rc,s,e=remote.text(c,timeout=min(15,remain))
      r['remote_commands'].append({'command':c,'returncode':rc,'stderr':e,'stdout':s if len(s)<4096 else {'bytes':len(s.encode()),'sha256':hashlib.sha256(s.encode()).hexdigest(),'retained_in_capture_metadata':True}});save()
      if not optional:assert rc==0,(c,e)
      return rc,s,e
    def stop():
      if active:
        rc,s,e=text(shlex.join(['/bin/sh',directory+'/guard.sh','stop',directory,active]),True);assert rc==0,(s,e)
        if s.strip()not in ('published_process_gone_or_pid_reused','exact_pid_starttime_path_terminated'):
          raise RuntimeError('Unresolved launch/PID identity; retain cancellation sentinel and directory: '+s)
    def capture(case,role,paced,data):
      nonlocal active,retain_remote
      assert sha256(ROOT/'pilot-plan36.json')==grant['plan_sha256']and sha256(__file__)==grant['adapter_sha256']
      assert time.time()<grant['expires_unix'] and deadline-time.monotonic()>45
      tag=case['id']+'-'+role+('-paced'if paced else'-own-oracle')
      command=[directory+'/probe',directory+'/'+role+'.so','44100','128',directory+'/metadata.json',str(case['pitch']),str(case['formant']),case['kind'],str(case['event_callback']),str(case['end_callback']),str(case['nominal_elapsed_idle_seconds']),str(int(paced)),str(int(paced))]
      wrapper=['/bin/sh',directory+'/guard.sh','launch',directory,*command]
      active=hashlib.sha256(b'\0'.join(x.encode()for x in wrapper)+b'\0').hexdigest()
      ssh=remote._command('sh -c '+shlex.quote('exec '+shlex.join(wrapper)))
      entry={'tag':tag,'argv':command,'wrapper':wrapper,'ssh_argv':ssh,'status':'running','started_unix':time.time()}
      r['active']=tag;save();write_json(out/(tag+'.json'),entry)
      output=None;meta=None;error=None
      try:
        output=render_float32(ssh,data,timeout=min(125,deadline-time.monotonic()-45));entry['returncode']=0
      except BaseException as caught:
        error=caught;entry.update(error=repr(caught),returncode=getattr(caught,'returncode',None))
      finally:
        try:
          stop()
          for name in ('metadata.json','stderr.log','process.pid'):
            rc,s,e=text('cat '+shlex.quote(directory+'/'+name),True)
            if rc==0:
              p=out/(tag+'.'+name);p.write_text(s);entry[name]=ident(p)
              if name=='metadata.json':meta=json.loads(s)
            else:
              retain_remote=True;raise RuntimeError('Capture evidence unavailable; preserve exact remote directory: '+name)
          text('rm -f '+shlex.join([directory+'/'+n for n in ('metadata.json','stderr.log','process.pid','cancel')]))
          active=None
        except BaseException as caught:
          retain_remote=True;error=error or caught;entry['cleanup_error']=repr(caught)
        entry.update(status='failed_incomplete'if error else'transport_complete',ended_unix=time.time());write_json(out/(tag+'.json'),entry)
      if error:raise error
      assert meta is not None
      entry['metrics']=validator.observation(meta,case,paced);entry['output_sha256']=factory.digest(output);entry['status']='completed'
      write_json(out/(tag+'.json'),entry);return output,meta,entry
    try:
      remote=KeyRemote('192.168.1.20',password=None)
      assert 'StrictHostKeyChecking=yes'in remote._command('true') and remote.password is None
      policy_id=prep['source_origins']['source_policy35'];assert sha256(policy_id['path'])==policy_id['sha256']
      ssh=json.loads(Path(policy_id['path']).read_text())['ssh_client']
      assert Path(remote.ssh).resolve()==Path(ssh['path']).resolve()and sha256(remote.ssh)==ssh['sha256']
      assert text('uname -m')[1].strip()=='aarch64'
      directory=text('mktemp -d /tmp/voxshift-practical36.XXXXXX')[1].strip()
      assert directory.startswith('/tmp/voxshift-practical36.')and directory.removeprefix('/tmp/voxshift-practical36.').isascii()and directory.removeprefix('/tmp/voxshift-practical36.').isalnum()
      assert text('cd '+shlex.quote(directory)+' && pwd -P')[1].strip()==directory
      files={'probe':plan['probe'],'guard.sh':plan['guard'],**{k+'.so':v for k,v in plan['libraries'].items()}}
      r['owned_remote_directory']=directory;r['uploaded_files']=files;save()
      payload=io.BytesIO()
      with tarfile.open(fileobj=payload,mode='w')as archive:
        for name,item in files.items():archive.add(item['path'],arcname=name,recursive=False)
      rc,b,e=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=30);assert rc==0,e
      text('chmod 700 '+shlex.join([directory+'/'+x for x in files]))
      expected={k:v['sha256']for k,v in files.items()}
      def hashes():return{line.split()[-1].rsplit('/',1)[-1]:line.split()[0]for line in text('sha256sum '+shlex.join([directory+'/'+k for k in files]))[1].splitlines()}
      assert hashes()==expected
      for case in plan['cases']:
        with audio_workspace():
          data=factory.source(case);assert factory.digest(data)==case['generated_input_sha256']
          for role in plan['role_order']:
            assert all(sha256(v['path'])==v['sha256']for v in files.values())
            a,am,ar=capture(case,role,False,data);b,bm,br=capture(case,role,True,data)
            exact=a.astype('<f4').tobytes()==b.astype('<f4').tobytes()
            cell={'case':case['id'],'role':role,'complete_own_output_exact':exact,'controls_exact':am['controls']==bm['controls'],'caller_FP_exact':am['fp_environment']==bm['fp_environment'],'metrics':br['metrics']}
            r['cells'].append(cell);save();assert exact and cell['controls_exact']and cell['caller_FP_exact']
            del a,b,am,bm,ar,br
          del data
      assert hashes()==expected and len(r['cells'])==expected_cells
      r['status']='completed_all_requested_own_pairs_not_complete_production_admission'
    except BaseException as caught:
      failure=caught;r.update(status='INCOMPLETE_hard_failure_no_retry',error=repr(caught))
    finally:
      if remote:
        try:
          stop()
          if directory and retain_remote:
            raise RuntimeError('Capture evidence retrieval was incomplete; remote directory retained for review')
          if directory:
            text('rm -f '+shlex.join([directory+'/'+n for n in ['probe','guard.sh','metadata.json','stderr.log','process.pid','cancel',*[k+'.so'for k in plan['libraries']]]]))
            text('rmdir '+shlex.quote(directory));r['owned_remote_directory_removed']=True
        except BaseException as caught:cleanup_error=caught;r['cleanup_error']=repr(caught)
        try:remote.close();r['remote_closed']=True
        except BaseException as caught:cleanup_error=cleanup_error or caught;r['close_error']=repr(caught)
      if cleanup_error:r['status']='INCOMPLETE_cleanup_or_retention_failure'
      r.update(ended_unix=time.time(),cleanup_passed=cleanup_error is None,retained_remote_for_review=directory if cleanup_error else None,finalized=True);save()
    if failure:raise failure
    if cleanup_error:raise cleanup_error
    print(out/'summary.json')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--release',required=True);run(p.parse_args())
