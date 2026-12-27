"""Fresh installed-pin integration through unchanged existing AEffect tests."""
from pathlib import Path
import contextlib,hashlib,importlib.util,json,os,resource,shlex,shutil,subprocess,sys,traceback,unittest
resource.setrlimit(resource.RLIMIT_CORE,(0,resource.getrlimit(resource.RLIMIT_CORE)[1]))
ROOT=Path('/private/tmp/voxshift-opt40-fresh-pin-check')
REPO=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
OUT=ROOT/'records';CAPTURES=ROOT/'captures';CAPTURES.mkdir()
DEPS=OUT/'dependencies';DEPS.mkdir()
CXX='/private/tmp/dsp-lab-magnitude25-tools/c++'
os.environ.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(ROOT/'tmp'),CXX=CXX,CXXFLAGS='')
os.environ.pop('PYTHONPATH',None)
os.environ.pop('VOXSHIFT_HOST_PROFILE_INCLUDE',None)
from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain
SELECTED=get_include().resolve()
assert toolchain()['source_commit']=='a78841f89c93baeea496ae19b5ce8a5354c995ee'
assert SELECTED.is_relative_to(Path('/private/tmp/voxshift-opt40-fresh-pin-env'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
PROBE=REPO/'tests/host_profile_native_probe.cpp'
MODULE=REPO/'tests/test_host_profile_native.py'
source={str(p.relative_to(REPO)):sha(p) for base in ['plugins/VoxShift/src','framework'] for p in (REPO/base).rglob('*') if p.is_file()}
record=dict(schema='voxshift-opt40-fresh-pin-aeffect-tests-v1',status='running',python=sys.executable,prefix=sys.prefix,module_source=str(MODULE),module_sha256=sha(MODULE),probe_source=str(PROBE),probe_sha256=sha(PROBE),recipe_sha256=sha(__file__),source_inventory=source,toolchain=toolchain(),selected_include=str(SELECTED),core_dump_soft_limit=0,compilations=[],processes=[],source_edits=False,timing_claim=False,device_action=False)
def save(): (OUT/'native-tests.json').write_text(json.dumps(record,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('opt40_existing_native_module',MODULE)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
original_rolling=list(module.ROLLING)
full=json.loads((REPO/'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json').read_text())['roles']['zero-final']['flags']
assert len(full)==28
module.ROLLING=[flag.removeprefix('-D') for flag in full]+['VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=1']
assert module.INCLUDE.resolve()==SELECTED and module.AVAILABLE
record.update(original_partial_rolling=original_rolling,injected_full_rolling=list(module.ROLLING),rolling_definition_count=len(module.ROLLING),studio_rows_policy='Existing empty flags for Studio remain unchanged; only module.ROLLING is replaced in memory.')
original_run=subprocess.run
original_compile=module.ActualNativeHostProfile.compile

def traced_run(*args,**kwargs):
    argv=args[0] if args else kwargs['args']
    p=original_run(*args,**kwargs)
    index=len(record['processes'])
    raw_stdout=p.stdout.encode() if isinstance(p.stdout,str) else (p.stdout or b'')
    raw_stderr=p.stderr.encode() if isinstance(p.stderr,str) else (p.stderr or b'')
    (CAPTURES/(str(index)+'.stdout')).write_bytes(raw_stdout)
    (CAPTURES/(str(index)+'.stderr')).write_bytes(raw_stderr)
    item=dict(index=index,argv=list(map(str,argv)),returncode=p.returncode,stdout_bytes=len(raw_stdout),stderr_bytes=len(raw_stderr),stdout_sha256=hashlib.sha256(raw_stdout).hexdigest(),stderr_sha256=hashlib.sha256(raw_stderr).hexdigest(),stderr=raw_stderr.decode(errors='replace'))
    if argv and Path(str(argv[0])).is_file():item['executable_sha256']=sha(argv[0])
    record['processes'].append(item);save()
    return p

def traced_compile(self,binary,definitions,*,syntax=False):
    index=len(record['compilations']);dep=DEPS/(str(index)+'.d')
    before=os.environ.get('CXXFLAGS','')
    os.environ['CXXFLAGS']='-MD -MF '+shlex.quote(str(dep))
    try:argv,p=original_compile(self,binary,definitions,syntax=syntax)
    finally:os.environ['CXXFLAGS']=before
    rolling='VOXSHIFT_RUNTIME_PROFILE=3' in definitions
    if rolling:assert set(module.ROLLING)<=set(definitions)
    assert '-I'+str(SELECTED) in argv
    item=dict(index=index,argv=argv,definitions=list(definitions),rolling=rolling,syntax_only=syntax,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr,selected_include=str(SELECTED))
    if binary is not None and Path(binary).exists():item.update(binary_sha256=sha(binary),binary_bytes=Path(binary).stat().st_size)
    if dep.exists():
        shared=[]
        for token in shlex.split(dep.read_text().replace('\\\n',' ').partition(':')[2]):
            path=Path(token).resolve()
            if 'dsp_lab' in path.parts:
                assert path.is_relative_to(SELECTED),str(path)
                shared.append(dict(path=str(path),relative=str(path.relative_to(SELECTED)),sha256=sha(path)))
        item.update(depfile_sha256=sha(dep),actual_shared_dependencies=shared,all_shared_dependencies_in_fresh_pin=True)
        if p.returncode==0:assert shared
    record['compilations'].append(item);save()
    return argv,p

subprocess.run=traced_run
module.ActualNativeHostProfile.compile=traced_compile
try:
    suite=unittest.defaultTestLoader.loadTestsFromModule(module)
    with (OUT/'native-tests.log').open('w') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    record.update(tests_run=result.testsRun,skipped=result.skipped,failures=[(str(t),e) for t,e in result.failures],errors=[(str(t),e) for t,e in result.errors],passed=result.wasSuccessful())
    assert result.wasSuccessful() and result.testsRun==4 and not result.skipped
    assert sha(PROBE)==record['probe_sha256'] and sha(MODULE)==record['module_sha256']
    assert {str(p.relative_to(REPO)):sha(p) for base in ['plugins/VoxShift/src','framework'] for p in (REPO/base).rglob('*') if p.is_file()}==source
    record.update(status='fresh_published_pin_existing4_native_aefeffect_tests_passed',source_and_probe_unchanged=True,probe_workspaces_removed=not any((ROOT/'tmp').iterdir()))
except BaseException as error:
    record.update(status='failure_retained',error=repr(error),traceback=traceback.format_exc())
    raise
finally:
    subprocess.run=original_run;module.ActualNativeHostProfile.compile=original_compile;save()
print(json.dumps({'status':record['status'],'tests':record.get('tests_run'),'compilations':len(record['compilations']),'processes':len(record['processes']),'workspaces_removed':record.get('probe_workspaces_removed')}))
