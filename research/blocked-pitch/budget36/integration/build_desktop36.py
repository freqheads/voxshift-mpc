"""Actual VST3/unchanged AdapterTests build; publish proof before execution."""
from pathlib import Path
import importlib.metadata
import json
import os
import shlex
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode=True
import dsp_lab
from dsp_lab.cpp import get_include,cmake_dir
from dsp_lab.provenance import sha256,bundle_hashes,toolchain
from dsp_lab.workspace import audio_workspace,run_case

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
REPO=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
ENV=Path('/private/tmp/voxshift-budget36/published-env36')
PIN='7c0f17a3e4654168d47b8e6eefb9916699415b96'
CMAKE=Path('/private/tmp/fatstack-memory-tools-venv/lib/python3.13/site-packages/cmake/data/bin/cmake')
NINJA=Path('/private/tmp/voxshift-blocked34-format-env/bin/ninja')
CXX=Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
JUCE=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/JUCE')
DESKTOP_FILES=('PluginProcessor.cpp','AdapterTests.cpp','CMakeLists.txt','cmake/VoxShiftRuntimePolicy.cmake',
               'THIRD_PARTY_NOTICES.md','licenses/DSP-Lab-LICENSE.txt','README.md')

def inventory(root):return {str(p.relative_to(root)):sha256(p)for p in sorted(root.rglob('*'))if p.is_file()}
def ident(path):return {'path':str(path),'sha256':sha256(path)}
def write(record):(ROOT/'desktop-build.json').write_text(json.dumps(record,indent=2)+'\n')

def main():
    assert Path(sys.prefix).resolve()==ENV and Path(dsp_lab.__file__).resolve().is_relative_to(ENV)
    direct=json.loads(importlib.metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json'))
    assert direct['vcs_info']['commit_id']==PIN and not direct.get('dir_info',{}).get('editable')
    assert get_include().resolve().is_relative_to(ENV) and cmake_dir().resolve().is_relative_to(ENV)
    sdk=json.loads((ROOT/'sdk-build.json').read_text());assert sdk['status']=='built_actual_sdk_native_and_a55_metadata_exact'
    native=json.loads((ROOT/'native-output-comparison.json').read_text());assert native['status']=='passed_all17_complete_sdk_output_cases_exact'
    definitions=sdk['definitions'];assert len(definitions)==28
    remaining={k:v for k,v in definitions.items()if k not in('VOXSHIFT_STUDIO_RENDERER','VOXSHIFT_GUIDED_STEREO_RENDERER')};assert len(remaining)==26
    extra=shlex.join(['-D'+k+'='+str(v)for k,v in remaining.items()])
    source_files={str(Path('desktop')/name):sha256(REPO/'desktop'/name)for name in DESKTOP_FILES}
    source_files.update({str(p.relative_to(REPO)):sha256(p)for p in (REPO/'framework').rglob('*')if p.is_file()})
    for name in('LICENSE','plugins/VoxShift/LICENSE','plugins/VoxShift/runtime-policies.json'):source_files[name]=sha256(REPO/name)
    original_source14=inventory(ROOT/'src');assert original_source14==sdk['source14']
    headers=inventory(get_include())
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_INDEX='1',CXX=str(CXX),OBJCXX=str(CXX))
    for name in('PYTHONPATH','PYTHONHOME','CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS','DSPLab_DIR','CMAKE_PREFIX_PATH'):env.pop(name,None)
    env['PATH']=str(CMAKE.parent)+os.pathsep+str(ENV/'bin')+os.pathsep+env.get('PATH','')
    record={'schema':'voxshift-budget36-published-exact-desktop-build-v1','status':'building_only_host_tests_not_started','started_unix':time.time(),
        'scope':'Research wrapper over isolated exact source and installed published headers; ordinary target/JUCE arithmetic preserved. No metadata/default promotion, CPU, device or host-test result claimed by this build.',
        'runtime':sdk['runtime'],'sdk_build':ident(ROOT/'sdk-build.json'),'native_gate':ident(ROOT/'native-output-comparison.json'),
        'desktop_source_files':source_files,'source14':original_source14,'shared_headers':headers,'definitions28':definitions,
        'mapping':{'configuration_base':'strict + StudioOFF/GuidedOFF supplies two definitions; processor source override allowed by existing CMake',
                   'additional26_definitions':remaining,'CXX_FLAGS':extra,'OBJCXX_FLAGS':extra,
                   'proof':'Requested CMake metadata is base-only. Actual unique28 macros, isolated processor dependency paths and installed published headers are required below.'},
        'tools':{'python':str(sys.executable),'cmake':ident(CMAKE),'ninja':ident(NINJA),'cxx':ident(CXX),'juce_cmake':ident(JUCE/'CMakeLists.txt'),'juce_license':ident(JUCE/'LICENSE.md')},
        'driver_sha256':sha256(__file__),'stages':[]}
    write(record);scratch=None
    def run(name,args,timeout=1200):
        args=list(map(str,args));row={'name':name,'argv':args};record['stages'].append(row);write(record)
        result=run_case(args,env=env,capture_output=True,text=True,timeout=timeout)
        log=ROOT/(name+'.log');log.write_text(result.stdout+'\nSTDERR:\n'+result.stderr)
        row.update(actual_args=list(result.args),returncode=result.returncode,log=ident(log));write(record)
        print(name+' exit='+str(result.returncode),flush=True);result.check_returncode();return result
    try:
        with audio_workspace()as scratch:
            record['owned_build_workspace']=str(scratch)
            view=scratch/'source';build=scratch/'cmake-build'
            for name,digest in source_files.items():
                target=view/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(REPO/name,target);assert sha256(target)==digest
            system_sdk=subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip()
            args=[CMAKE,'-S',view/'desktop','-B',build,'-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(NINJA),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
                '-DCMAKE_CXX_COMPILER='+str(CXX),'-DCMAKE_OBJCXX_COMPILER='+str(CXX),'-DCMAKE_OSX_SYSROOT='+system_sdk,
                '-DJUCE_DIR='+str(JUCE),'-DPython3_EXECUTABLE='+str(sys.executable),'-DDSPLab_DIR='+str(cmake_dir()),
                '-DVOXSHIFT_STUDIO_RENDERER=OFF','-DVOXSHIFT_GUIDED_STEREO_RENDERER=OFF','-DVOXSHIFT_RUNTIME_POLICY=strict',
                '-DVOXSHIFT_PROCESSOR_SOURCE='+str(ROOT/'src/VoxShift.cpp'),'-DCMAKE_CXX_FLAGS='+extra,'-DCMAKE_OBJCXX_FLAGS='+extra]
            run('desktop-configure',args)
            run('desktop-build',[CMAKE,'--build',build,'--config','Release','--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2','--verbose'])
            rows=json.loads((build/'compile_commands.json').read_text());compiled=[]
            for row in rows:
                if Path(row['file']).name not in('PluginProcessor.cpp','AdapterTests.cpp'):continue
                argv=row.get('arguments')or shlex.split(row['command'])
                values={key:[]for key in definitions}
                source_macros=[]
                for token in argv:
                    if not token.startswith('-D'):continue
                    key,_,value=token[2:].partition('=')
                    if key in definitions:values[key].append(value or'1')
                    if key=='VOXSHIFT_PROCESSOR_SOURCE':source_macros.append(value.strip('"'))
                assert all(len(values[key])==1 and int(values[key][0])==expected for key,expected in definitions.items())
                assert source_macros==[str(ROOT/'src/VoxShift.cpp')]
                assert '-fno-fast-math'in argv and not any(token in('-ffast-math','-Ofast','-ffp-contract=off','-ffp-contract=fast')for token in argv)
                include=str(get_include())
                assert '-I'+include in argv or any(token in('-I','-isystem')and position+1<len(argv)and argv[position+1]==include for position,token in enumerate(argv))
                assert '/private/tmp/voxshift-budget36/dsp-lab/src/dsp_lab/include'not in row['command']
                obj=argv[argv.index('-o')+1]
                if Path(obj).is_absolute():obj=str(Path(obj).relative_to(build))
                queried=run('desktop-deps-'+Path(row['file']).stem,[NINJA,'-C',build,'-t','deps',obj])
                deps=queried.stdout
                assert str(ROOT/'src/VoxShift.cpp')in deps and str(ROOT/'src/AdaptiveVoiceTracker.h')in deps
                assert str(get_include()/'dsp_lab/runtime_blocked_yin.hpp')in deps
                assert str(REPO/'plugins/VoxShift/src')not in deps and '/private/tmp/voxshift-budget36/dsp-lab/src/dsp_lab/include'not in deps
                compiled.append({'file':row['file'],'argv':argv,'observed_unique28':{key:int(values[key][0])for key in definitions},
                    'processor_source_override':source_macros[0],'ordered_optimization_flags':[token for token in argv if token.startswith('-O')],
                    'fp_policy_flags':[token for token in argv if 'fast-math'in token or 'fp-contract'in token or 'denormal'in token],
                    'isolated_source_and_published_header_dependencies_verified':True})
            assert {Path(row['file']).name for row in compiled}=={'PluginProcessor.cpp','AdapterTests.cpp'}
            record['actual_compiled_composition']=compiled
            artifacts=ROOT/'desktop-artifacts';artifacts.mkdir()
            bundle=build/'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
            shutil.copytree(bundle,artifacts/'VoxShift.vst3')
            adapter=build/'VoxShiftAdapterTests_artefacts/Release/VoxShiftAdapterTests'
            shutil.copy2(adapter,artifacts/'VoxShiftAdapterTests')
            record['artifacts']={'vst3_bundle':str(artifacts/'VoxShift.vst3'),'vst3_files':bundle_hashes(artifacts/'VoxShift.vst3'),
                'adapter_test':ident(artifacts/'VoxShiftAdapterTests')}
            assert inventory(ROOT/'src')==original_source14 and inventory(get_include())==headers
            assert all(sha256(REPO/name)==digest for name,digest in source_files.items())
            record['bindings_unchanged']=True
            record['status']='built_vst3_and_unchanged_adapter_tests_actual28_proved_execution_pending'
    except BaseException as error:record.update(status='failed_retained_before_host_tests',error=repr(error));raise
    finally:
        record.update(ended_unix=time.time(),owned_build_workspace_removed=scratch is not None and not scratch.exists(),
            cleanup='DSP Lab workspace removed desktop source copy, JUCE/CMake objects/binaries/cache and process scratch. Only actual composition/dependency proof, source hashes, logs and complete small VST3/AdapterTests artifacts retained for root review before execution.')
        write(record)

if __name__=='__main__':main()
