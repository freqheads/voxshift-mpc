"""Actual SDK native/A55 compilation of the isolated consumer resolver changes."""
from pathlib import Path
import contextlib
import hashlib
import json
import os
import shlex
import shutil
import sys
import time

sys.dont_write_bytecode=True
sys.path.insert(0,'/private/tmp/voxshift-budget36/dsp-lab/src')
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.workspace import audio_workspace

ROOT=Path('/private/tmp/voxshift-budget36/consumer-exact36')
OLD=Path('/private/tmp/voxshift-blocked34-sdk-successor')

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def inventory(root):return {str(p.relative_to(root)):sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
def write(record):(ROOT/'sdk-build.json').write_text(json.dumps(record,indent=2)+'\n')

def main():
    assert json.loads((ROOT/'tracker-comparison.json').read_text())['status']=='passed_exact_tracker_streams'
    assert not (ROOT/'build').exists() and not (ROOT/'sdk').exists()
    prior=json.loads((OLD/'build34.json').read_text())
    definitions=prior['candidate34']['definitions'];assert len(definitions)==28
    source=inventory(ROOT/'src');shared=inventory(get_include());frozen=inventory(OLD/'projects34/candidate34/src')
    flags=['-D'+k+'='+str(v) for k,v in definitions.items()]
    sdk=ROOT/'sdk';shutil.copytree(OLD/'sdk/candidate34',sdk,symlinks=True)
    helper=sdk/'.sdk-tools/host_sim';assert helper.is_file() and not helper.is_symlink();os.utime(helper,None)
    shutil.copyfile(OLD/'projects34/candidate34/plugin.json',ROOT/'plugin.json')
    deps=ROOT/'dependencies';deps.mkdir()
    args=[str(ROOT),'--target','arm64','--toolchain','zig','--native-toolchain','system','--zig',
          '/private/tmp/voxshift-interleave30-published-env/bin/python','--no-presets','--no-ui','--no-validate','--verbose']
    targets={t:['-MD','-MF',str(deps/(t+'.d'))] for t in ('native','arm64')}
    record={'schema':'voxshift-consumer-exact36-sdk-build-v1','status':'building','started_unix':time.time(),
            'scope':'Actual SDK native and Linux cortex-A55 build plus host_sim metadata dump; no device, install, CPU timing, listening acceptance or complete engine-output claim.',
            'arguments':args,'flags':flags,'target_flags':targets,'source14':source,'shared_headers':shared,
            'sdk_view':str(sdk),'sdk_builder':{'path':str((sdk/'scripts/build.py').resolve()),'sha256':sha(sdk/'scripts/build.py')},
            'driver_sha256':sha(__file__),'tracker_comparison_sha256':sha(ROOT/'tracker-comparison.json')}
    write(record)
    old_env={k:os.environ.get(k) for k in ('ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR')};cache=None
    try:
        with audio_workspace() as cache:
            record['owned_compiler_cache']=str(cache);write(record)
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'local')
            with (ROOT/'sdk-build.log').open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                rc=run_mpc_build(sdk,args,extra_flags=flags,target_flags=targets)
            record['returncode']=rc;assert rc==0
            record['artifacts']={str(p.relative_to(ROOT)): {'sha256':sha(p),'bytes':p.stat().st_size}
                for p in (ROOT/'build').rglob('*') if p.is_file() and p.suffix in ('.dylib','.so')}
            assert len(record['artifacts'])==2
            actual=json.loads((ROOT/'build/params.json').read_text());old=json.loads((OLD/'projects34/candidate34/build/params.json').read_text())
            assert actual==old and len(actual['params'])==13 and actual['numPrograms']==7
            record['metadata13_programs7_exact']=True
            record['dependencies']={}
            for target in targets:
                path=deps/(target+'.d');text=path.read_text()
                assert str(ROOT/'src/AdaptiveVoiceTracker.h') in text
                assert str(get_include()/'dsp_lab/runtime_blocked_yin.hpp') in text
                record['dependencies'][target]={'path':str(path),'sha256':sha(path),'isolated_candidate_header_compiled':True,'budget36_shared_header_compiled':True}
            record['actual_commands']=[shlex.split(line.strip()[2:]) for line in (ROOT/'sdk-build.log').read_text().splitlines() if line.strip().startswith('$ ')]
            assert any('-mcpu=cortex_a55' in command for command in record['actual_commands'])
            assert source==inventory(ROOT/'src') and shared==inventory(get_include()) and frozen==inventory(OLD/'projects34/candidate34/src')
            record['source_and_shared_unchanged_after_build']=True
            record['status']='built_actual_sdk_native_and_a55_metadata_exact'
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error));raise
    finally:
        for key,value in old_env.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
        record['compiler_cache_removed']=cache is not None and not cache.exists()
        shutil.rmtree(sdk)
        record.update(ended_unix=time.time(),owned_sdk_view_removed=not sdk.exists(),
                      retained_artifacts_reason='Small native/A55 candidate binaries retained for root requested later complete-consumer correctness/timing gates; no acceptance inferred.')
        write(record)

if __name__=='__main__':main()
