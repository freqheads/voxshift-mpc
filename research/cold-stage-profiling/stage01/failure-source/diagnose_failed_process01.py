"""One instrumented failure diagnostic. No deadline or cost admission."""
from pathlib import Path
import importlib.util,sys,json,io,tarfile,shlex,hashlib,time
from dsp_lab.provenance import sha256,write_json
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'failure-details01';OUT.mkdir(exist_ok=False)
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
plan=json.loads((ROOT/'plan-device01.json').read_text())
entry=next(e for e in plan['entries'] if e['id']=='full26-instrumented')
for kind in ('library','probe'):assert sha256(entry[kind]['path'])==entry[kind]['sha256']
audio,case=module(ROOT/'case_cold_stage01.py','cold_failure_input').selected_input()
assert hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest()==plan['input_sha256']
policy=module(Path(plan['remote_adapter']['path']),'cold_failure_existing_remote')
remote=policy.remote_class(Path(plan['sdk_snapshot']))(plan['host'])
record={'schema':'voxshift-cold-stage01-process-failure-diagnostic-v1','prior_failure_sha256':sha256(ROOT/'device-run01/summary.json'),'entry':entry,'input_sha256':plan['input_sha256'],'diagnostic_only':True,'cost_interpretation':False,'production_cpu_admission':False,'started_unix':time.time()}
directory=None;owned=[]
def save():write_json(OUT/'result.json',record)
def text(command):
 code,out,err=remote.text(command,timeout=60)
 if code:raise RuntimeError((code,err))
 return out
try:
 directory=text('mktemp -d /tmp/voxshift-cold-failure01.XXXXXX').strip()
 assert directory.startswith('/tmp/voxshift-cold-failure01.') and not any(c.isspace() for c in directory)
 names=['probe','plugin.so','metadata.json','process-status.txt','process-stderr.txt'];owned=[directory+'/'+n for n in names]
 payload=io.BytesIO()
 with tarfile.open(fileobj=payload,mode='w') as archive:
  archive.add(entry['probe']['path'],arcname='probe');archive.add(entry['library']['path'],arcname='plugin.so')
 code,_,error=remote.run('tar -xf - -C '+shlex.quote(directory),stdin=payload.getvalue(),timeout=60);assert code==0,error
 text('chmod 755 '+shlex.join(owned[:2]))
 argv=[owned[0],owned[1],'44100','128',owned[2],'12','-12','1','0','0','100','0','0','0']
 command=shlex.join(argv)+' 2>'+shlex.quote(owned[4])+'; voxshift_cold_child_rc=$?; printf '+shlex.quote('%s\n')+' "$voxshift_cold_child_rc" >'+shlex.quote(owned[3])+'; exit 0'
 record['wrapped_command']=command;save()
 try:
  code,raw,error=remote.run(command,stdin=audio.astype('<f4').tobytes(),timeout=120)
  record.update(ssh_status=code,ssh_stderr=error,returned_bytes=len(raw),returned_sha256=hashlib.sha256(raw).hexdigest())
 except Exception as error:
  record['transport_exception']={'type':type(error).__name__,'repr':repr(error),'kind':getattr(error,'kind',None),'detail':getattr(error,'detail',None)}
 record['child_status']=text('cat '+shlex.quote(owned[3])).strip()
 record['child_stderr']=text('cat '+shlex.quote(owned[4]))
 code,metadata,err=remote.text('cat '+shlex.quote(owned[2]),timeout=60)
 record['metadata_read']={'status':code,'stderr':err}
 if code==0:
  write_json(OUT/'metadata.json',json.loads(metadata));record['metadata_sha256']=sha256(OUT/'metadata.json')
 save()
except Exception as error:
 record['error']={'type':type(error).__name__,'repr':repr(error),'kind':getattr(error,'kind',None),'detail':getattr(error,'detail',None)};save();raise
finally:
 try:
  if directory:
   text('rm -f '+shlex.join(owned));text('rmdir '+shlex.quote(directory))
  record['cleanup']='Exact owned failure-diagnostic files and empty directory removed; no audio retained'
 finally:
  remote.close();record['ended_unix']=time.time();save()
print(json.dumps({k:record.get(k) for k in ('ssh_status','child_status','child_stderr','transport_exception','returned_bytes','metadata_read','cleanup')},indent=2))
