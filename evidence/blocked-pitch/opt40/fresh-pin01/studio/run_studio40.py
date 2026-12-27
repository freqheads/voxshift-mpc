"""Fresh published-pin Studio preservation through the existing shared oracle."""
from pathlib import Path
import hashlib,json,os,resource,shutil,subprocess,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,resource.getrlimit(resource.RLIMIT_CORE)[1]))
REPO=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
ROOT=Path('/private/tmp/voxshift-opt40-fresh-pin-check')
OUT=REPO/'evidence/blocked-pitch/opt40/fresh-pin01/studio'
OUT.mkdir(exist_ok=False)
PYTHON=Path('/private/tmp/voxshift-opt40-fresh-pin-env/bin/python')
CXX=Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
ADAPTER=REPO/'tests/runtime_reuse.py'
PROBE=REPO/'tests/runtime_reuse_probe.cpp'
PIN='a78841f89c93baeea496ae19b5ce8a5354c995ee'
from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain
assert toolchain()['source_commit']==PIN
assert get_include().resolve().is_relative_to(PYTHON.parent.parent)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
source={str(p.relative_to(REPO)):sha(p) for p in (REPO/'plugins/VoxShift/src').rglob('*') if p.is_file()}
headers={str(p.relative_to(get_include())):sha(p) for p in get_include().rglob('*.hpp')}
record=dict(schema='voxshift-opt40-fresh-pin-studio-runtime-reuse-v1',status='running',published_pin=PIN,python=sys.executable,toolchain=toolchain(),selected_include=str(get_include()),all64_headers=headers,adapter_sha256=sha(ADAPTER),probe_sha256=sha(PROBE),compiler_wrapper_sha256=sha(CXX),source_inventory=source,core_dump_soft_limit=0,steps=[],scope='Untimed Studio same-platform exact oracle; no default/pin/source/device changes')
shutil.copyfile(ADAPTER,OUT/ADAPTER.name);shutil.copyfile(PROBE,OUT/PROBE.name);shutil.copyfile(__file__,OUT/'run_studio40.py')
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(ROOT/'tmp'));ENV.pop('PYTHONPATH',None)
def save(): (OUT/'result.json').write_text(json.dumps(record,indent=2)+'\n')
try:
 for mode in ['compiler-default','off']:
  target=OUT/('runtime-'+mode+'.json')
  argv=[str(PYTHON),'-I','-B',str(ADAPTER),'--compiler',str(CXX),'--fp-contract',mode,'--component','audio','--output',str(target)]
  step=dict(fp_contract=mode,argv=argv);record['steps'].append(step);save()
  print(json.dumps({'stage':'existing-runtime-reuse','fp_contract':mode}),flush=True)
  p=subprocess.run(argv,env=ENV,capture_output=True,text=True,timeout=600)
  (OUT/(mode+'.stdout')).write_text(p.stdout);(OUT/(mode+'.stderr')).write_text(p.stderr)
  step.update(returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
  if target.exists():
   data=json.loads(target.read_text());step['report_sha256']=sha(target)
   step['profiles']=[dict(profile=x['profile'],equal=x['equal'],reference_commit=x['reference_commit'],variant_bytes=[v['bytes'] for v in x['variants']],variant_sha256=[v['sha256'] for v in x['variants']]) for x in data['comparisons']]
  save()
  assert p.returncode==0,step
  assert [x['profile'] for x in data['comparisons']]==[0,1,2]
  assert all(x['equal'] and x['reference_commit']=='ba4fdae87889c9c8f4021a6e4669252de7ecfc8c' for x in data['comparisons'])
 assert {str(p.relative_to(REPO)):sha(p) for p in (REPO/'plugins/VoxShift/src').rglob('*') if p.is_file()}==source
 assert sha(ADAPTER)==record['adapter_sha256'] and sha(PROBE)==record['probe_sha256']
 assert {str(p.relative_to(get_include())):sha(p) for p in get_include().rglob('*.hpp')}==headers
 record.update(status='all3_Studio_profiles_exact_default_and_off',source_probe_adapter_and_headers_unchanged=True,cpp_workspaces_owned_and_removed_by_shared_compare_api=True,performance_qualified=False)
except BaseException as error:
 record.update(status='failure_retained',error=repr(error));raise
finally:save()
print(json.dumps({'status':record['status'],'settings':len(record['steps']),'profile_comparisons':sum(len(x.get('profiles',[])) for x in record['steps'])}))
