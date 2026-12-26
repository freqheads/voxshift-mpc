"""Build the exact consumer using only the verified published runtime package."""
from pathlib import Path
import contextlib
import importlib.metadata
import json
import os
import shlex
import shutil
import sys
import time

sys.dont_write_bytecode=True
import dsp_lab
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,toolchain
from dsp_lab.workspace import audio_workspace

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
EXACT=Path('/private/tmp/voxshift-budget36/consumer-exact36')
OLD=Path('/private/tmp/voxshift-blocked34-sdk-successor')
ENV=Path('/private/tmp/voxshift-budget36/published-env36')
PIN='7c0f17a3e4654168d47b8e6eefb9916699415b96'

def inventory(root):return {str(p.relative_to(root)):sha256(p)for p in sorted(root.rglob('*'))if p.is_file()}
def write(record):(ROOT/'sdk-build.json').write_text(json.dumps(record,indent=2)+'\n')
def runtime():
    assert Path(sys.prefix).resolve()==ENV and Path(dsp_lab.__file__).resolve().is_relative_to(ENV)
    assert get_include().resolve().is_relative_to(ENV)
    distribution=importlib.metadata.distribution('freqheads-dsp-lab');direct=json.loads(distribution.read_text('direct_url.json'))
    assert direct['vcs_info']['commit_id']==PIN and not direct.get('dir_info',{}).get('editable')
    headers=inventory(get_include());assert len(list((get_include()/'dsp_lab').glob('*.hpp')))==63
    return {'package':toolchain(),'module':dsp_lab.__file__,'include':str(get_include()),'direct_url':direct,'headers':headers,
            'builder_module_sha256':sha256(Path(dsp_lab.__file__).with_name('cpp.py'))}

def main():
    assert not (ROOT/'src').exists() and not (ROOT/'sdk').exists()
    installed=runtime();source=inventory(EXACT/'src')
    previous=json.loads((EXACT/'sdk-build.json').read_text());assert source==previous['source14']
    assert json.loads((EXACT/'native-output-comparison.json').read_text())['status']=='passed_all17_complete_sdk_output_cases_exact'
    shutil.copytree(EXACT/'src',ROOT/'src')
    definitions=json.loads((OLD/'build34.json').read_text())['candidate34']['definitions'];assert len(definitions)==28
    flags=['-D'+k+'='+str(v)for k,v in definitions.items()]
    sdk=ROOT/'sdk';shutil.copytree(OLD/'sdk/candidate34',sdk,symlinks=True)
    helper=sdk/'.sdk-tools/host_sim';assert helper.is_file()and not helper.is_symlink();os.utime(helper,None)
    shutil.copyfile(OLD/'projects34/candidate34/plugin.json',ROOT/'plugin.json')
    deps=ROOT/'dependencies';deps.mkdir()
    targets={target:['-MD','-MF',str(deps/(target+'.d'))]for target in ('native','arm64')}
    args=[str(ROOT),'--target','arm64','--toolchain','zig','--native-toolchain','system','--zig',
          '/private/tmp/voxshift-interleave30-published-env/bin/python','--no-presets','--no-ui','--no-validate','--verbose']
    record={'schema':'voxshift-budget36-published-exact-sdk-integration-v1','status':'building','started_unix':time.time(),
        'scope':'Isolated exact consumer compilation against immutable published DSP Lab; no production edit, default promotion, CPU, device or install action.',
        'runtime':installed,'source14':source,'exact_development_build':{'path':str(EXACT/'sdk-build.json'),'sha256':sha256(EXACT/'sdk-build.json')},
        'exact_patch':{'path':str(EXACT/'resolver-exact36.patch'),'sha256':sha256(EXACT/'resolver-exact36.patch')},
        'arguments':args,'flags':flags,'definitions':definitions,'target_flags':targets,'sdk_view':str(sdk),'driver_sha256':sha256(__file__)}
    write(record);cache=None
    keys=('PATH','ZIG_GLOBAL_CACHE_DIR','ZIG_LOCAL_CACHE_DIR','PIP_NO_INDEX');saved={key:os.environ.get(key)for key in keys}
    try:
        with audio_workspace()as cache:
            record['owned_compiler_cache']=str(cache);write(record)
            os.environ['ZIG_GLOBAL_CACHE_DIR']=str(cache/'global');os.environ['ZIG_LOCAL_CACHE_DIR']=str(cache/'local')
            os.environ['PIP_NO_INDEX']='1';os.environ['PATH']='/private/tmp/voxshift-interleave30-published-env/bin'+os.pathsep+os.environ.get('PATH','')
            with (ROOT/'sdk-build.log').open('w')as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
                rc=run_mpc_build(sdk,args,extra_flags=flags,target_flags=targets)
            record['returncode']=rc;assert rc==0
            record['artifacts']={str(p.relative_to(ROOT)):{'sha256':sha256(p),'bytes':p.stat().st_size}
                for p in (ROOT/'build').rglob('*')if p.is_file()and p.suffix in('.dylib','.so')};assert len(record['artifacts'])==2
            actual=json.loads((ROOT/'build/params.json').read_text());baseline=json.loads((OLD/'projects34/candidate34/build/params.json').read_text())
            assert actual==baseline and len(actual['params'])==13 and actual['numPrograms']==7
            record['metadata13_programs7_exact']=True;record['dependencies']={}
            for target in targets:
                path=deps/(target+'.d');text=path.read_text()
                assert str(ROOT/'src/AdaptiveVoiceTracker.h')in text and str(get_include()/'dsp_lab/runtime_blocked_yin.hpp')in text
                assert '/private/tmp/voxshift-budget36/dsp-lab/src/dsp_lab/include'not in text
                record['dependencies'][target]={'path':str(path),'sha256':sha256(path),'isolated_exact_tracker':True,'published_header_root_only':True}
            record['actual_commands']=[shlex.split(line.strip()[2:])for line in (ROOT/'sdk-build.log').read_text().splitlines()if line.strip().startswith('$ ')]
            for command in record['actual_commands']:
                if not any(token.endswith('/src/VoxShift.cpp')for token in command):continue
                seen={token[2:].split('=',1)[0]:int(token.split('=',1)[1])for token in command if token.startswith('-DVOXSHIFT_')}
                assert seen==definitions
                assert not any(token in('-ffast-math','-Ofast','-ffp-contract=off','-ffp-contract=fast')for token in command)
            assert runtime()==installed and inventory(ROOT/'src')==source==inventory(EXACT/'src')
            record['bindings_unchanged']=True;record['status']='built_actual_sdk_native_and_a55_metadata_exact'
    except BaseException as error:record.update(status='failed_retained',error=repr(error));raise
    finally:
        for key,value in saved.items():
            if value is None:os.environ.pop(key,None)
            else:os.environ[key]=value
        record['compiler_cache_removed']=cache is not None and not cache.exists()
        shutil.rmtree(sdk)
        record.update(ended_unix=time.time(),owned_sdk_view_removed=not sdk.exists(),retained_artifacts_reason='Actual fresh-published candidate binaries retained for root integration review and subsequent authorized gates.')
        write(record)

if __name__=='__main__':main()
