"""Bounded offline VST3/compiled-adapter qualification of the two-site fix.

Uses DSP Lab process/workspace/provenance and the existing CMake product build.
No plugin installation, device operation, source/pin change or CPU measurement.
"""
from pathlib import Path
import argparse, importlib.util, json, os, shutil, shlex, sys
from dsp_lab.cpp import cmake_dir
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT=Path(__file__).resolve().parents[3]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
CANDIDATE=ROOT/'research/blocked-pitch/dropout42/production-released-entry56/src/LowLatencyVoiceEngine.h'
CANDIDATE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
PIN='3160e600016fb92effabd4c3dd222598dac817c8'
CMROOT=Path('/Users/cnolet/Documents/New project 2/shared-runtime-dsp/.venv/lib/python3.13/site-packages/cmake/data/bin')
JUCE=Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/JUCE')
RUNTIMES={
    'studio':('a78841f89c93baeea496ae19b5ce8a5354c995ee',Path('/private/tmp/voxshift-a788-runtime-source/freqheads-dsp-lab-a78841f/src/dsp_lab/include')),
    'rolling':('58b0d3df78611089b80d910fad3a3295360c69d2',OWN/'handoff48-plan03/freeze/include'),
}

def need(ok,message):
    if not ok:raise ValueError(message)

def inventory(root):
    return {str(p.relative_to(root)):dict(sha256=sha256(p),bytes=p.stat().st_size) for p in sorted(root.rglob('*')) if p.is_file()}

def main():
    import resource
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    out=args.output.resolve();need(out.parent==OWN,'Qualification output must be directly in the owned evidence root')
    need(not out.exists(),'Fresh qualification output required')
    need(sha256(CANDIDATE)==CANDIDATE_SHA and toolchain()['source_commit']==PIN,'Exact candidate/tools required')
    flags=json.loads((OWN/'handoff48-plan03/plan.json').read_text())['flags']
    need(len(flags)==32 and '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1' in flags,'Complete current rolling flags required')
    out.mkdir();report=dict(schema='voxshift-reentry56-vst3-offline-v1',status='started',tools=toolchain(),
        recipe_sha256=sha256(__file__),candidate_sha256=CANDIDATE_SHA,roles=[],
        no_install_or_device=True,CPU_timing_scored=False,exported_real_host_acceptance=False)
    work=None;core=resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);sdk=work/'source';sdk.mkdir();sources={}
            for relative in ['desktop','framework','plugins/VoxShift/src']:
                destination=sdk/relative;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(ROOT/relative,destination)
                sources[relative]=inventory(destination)
            for relative in ['LICENSE','plugins/VoxShift/LICENSE','plugins/VoxShift/runtime-policies.json']:
                destination=sdk/relative;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,destination)
            shutil.copyfile(CANDIDATE,sdk/'plugins/VoxShift/src/LowLatencyVoiceEngine.h')
            report['source_inventory']=sources;report['selected_source_inventory']=inventory(sdk)
            helper_path=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
            need(sha256(helper_path)=='f810338d5f09b8a0b3133e300c33b11f7d645ffbce8ad414ae9aa091acf1fd06','Existing dependency-proof helper changed')
            spec=importlib.util.spec_from_file_location('reentry56_vst3_dependencies',helper_path)
            helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
            support={p:inventory(sdk/p) for p in ('desktop','framework')}
            report['cmake_version']=run_case([str(CMROOT/'cmake'),'--version'],capture_output=True,text=True,timeout=10).stdout
            report['juce_version_source_sha256']=sha256(JUCE/'CMakeLists.txt')
            omit={'VOXSHIFT_STUDIO_RENDERER','VOXSHIFT_GUIDED_STEREO_RENDERER','VOXSHIFT_RUNTIME_PROFILE','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT','VOXSHIFT_RESEARCH_CACHED_READ_SESSION'}
            for name,(commit,include) in RUNTIMES.items():
                runtime=work/(name+'-runtime');runtime.mkdir();shutil.copytree(cmake_dir(),runtime/'cmake');shutil.copytree(include,runtime/'include')
                build=work/(name+'-build');row=dict(renderer=name,runtime_commit=commit,
                    runtime_header_inventory=inventory(runtime/'include'),cmake_config_inventory=inventory(runtime/'cmake'),status='configure_started')
                report['roles'].append(row);write_json(out/'result.json',report)
                defines=[] if name=='studio' else [f for f in flags if f[2:].split('=')[0] not in omit]
                compiler_flags=shlex.join(['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',*defines])
                configure=[str(CMROOT/'cmake'),'-S',str(sdk/'desktop'),'-B',str(build),'-G','Unix Makefiles',
                    '-DJUCE_DIR='+str(JUCE),'-DDSPLab_DIR='+str(runtime/'cmake'),'-DPython3_EXECUTABLE='+sys.executable,
                    '-DCMAKE_BUILD_TYPE=Release','-DCMAKE_CXX_COMPILER=/usr/bin/clang++','-DCMAKE_C_COMPILER=/usr/bin/clang',
                    '-DCMAKE_CXX_FLAGS='+compiler_flags,'-DCMAKE_EXPORT_COMPILE_COMMANDS=ON','-DCMAKE_INTERPROCEDURAL_OPTIMIZATION=OFF',
                    '-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF','-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF','-DBUILD_TESTING=ON',
                    '-DVOXSHIFT_STUDIO_RENDERER='+('ON' if name=='studio' else 'OFF'),'-DVOXSHIFT_GUIDED_STEREO_RENDERER=OFF',
                    '-DVOXSHIFT_RUNTIME_POLICY='+('strict' if name=='studio' else 'paired-session')]
                # JUCE bootstraps juceaide in a new CMake project and does not
                # forward CMAKE_CXX_FLAGS. Supply only the host standard-library
                # search path through its child environment; product arithmetic
                # and rolling definitions remain in the explicit flags above.
                helper_flags=shlex.join(['-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1'])
                scoped_env=dict(CC='/usr/bin/clang',CXX='/usr/bin/clang++',CXXFLAGS=helper_flags,OBJCXXFLAGS=helper_flags,
                    CLANG_MODULE_CACHE_PATH=str(work/'modules'),XDG_CACHE_HOME=str(work/'cache'))
                env=dict(os.environ,**scoped_env);row['scoped_child_environment']=scoped_env
                steps=[('configure',configure,180),('build',[str(CMROOT/'cmake'),'--build',str(build),'--config','Release','--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2'],600),
                       ('test',[str(CMROOT/'ctest'),'--test-dir',str(build),'-C','Release','-R','^VoxShiftAdapter$','--output-on-failure','--timeout','180'],240)]
                row['steps']=[]
                for label,argv,timeout in steps:
                    child=run_case(argv,capture_output=True,text=True,timeout=timeout,env=env)
                    log=out/(name+'-'+label+'.log');log.write_text(child.stdout+child.stderr)
                    row['steps'].append(dict(name=label,argv=argv,timeout_seconds=timeout,returncode=child.returncode,log_sha256=sha256(log)))
                    write_json(out/'result.json',report);child.check_returncode()
                database=json.loads((build/'compile_commands.json').read_text());selected=[x for x in database if Path(x['file']).name in ('PluginProcessor.cpp','AdapterTests.cpp')]
                need(len(selected)==2,'Actual processor and adapter compiler records required')
                row['selected_compile_commands']=selected
                for command in selected:
                    argv=shlex.split(command['command']);need(str(runtime/'include') in argv,'Compiler did not select explicit runtime include')
                    need(not any('site-packages/dsp_lab/include' in token for token in argv),'Unexpected installed runtime include')
                    if name=='rolling':need(all(f in argv for f in flags),'Incomplete actual rolling compiler definitions')
                row['selected_depfiles']=[]
                role=helper.Role(name,sdk,runtime/'include',commit,tuple(defines),inventory(sdk/'plugins/VoxShift/src'),row['runtime_header_inventory'],support)
                for dep in build.rglob('*.o.d'):
                    if dep.name not in ('PluginProcessor.cpp.o.d','AdapterTests.cpp.o.d'):continue
                    text=dep.read_text();need(str(runtime/'include/dsp_lab/') in text,'Selected runtime absent from actual target dependencies')
                    need('site-packages/dsp_lab/include' not in text,'Unexpected installed DSP runtime dependency')
                    proof=helper.prove_dependencies(dep,role)
                    actual=proof['actual_dependencies']['source']
                    need('VoxShift.cpp' in actual and 'VoxShiftRenderer.h' in actual,'Canonical owned processor/renderer dependency absent')
                    if name=='rolling':need(actual.get('LowLatencyVoiceEngine.h',{}).get('sha256')==CANDIDATE_SHA,'Compiler did not consume the exact owned fixed engine')
                    retained=out/(name+'-'+dep.name);shutil.copyfile(dep,retained);row['selected_depfiles'].append(dict(path=str(retained),sha256=sha256(retained),proof=proof))
                need(len(row['selected_depfiles'])==2,'Processor and adapter dependency files required')
                need(inventory(runtime/'include')==row['runtime_header_inventory'],'Runtime headers changed during build')
                bundle=build/'VoxShift_artefacts/Release/VST3/VoxShift.vst3';need(bundle.is_dir(),'Exported VST3 bundle missing')
                destination=ROOT/'measurements/builds/reentry56-vst3'/out.name/name/'VoxShift.vst3';need(not destination.exists(),'Do not replace a previous candidate build')
                destination.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(bundle,destination)
                row.update(status='bundle_built_and_compiled_adapter_passed',retained_bundle=str(destination),bundle_inventory=inventory(destination),
                    retention_reason='Reviewable candidate plugin build for this fix; local and uninstalled, not real-host or hardware acceptance')
                write_json(out/'result.json',report)
            need(sha256(CANDIDATE)==CANDIDATE_SHA,'Candidate changed during qualification')
            report['status']='both_vst3_builds_and_compiled_adapters_passed'
    except BaseException as error:
        report.update(status='failure_retained',error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)

if __name__=='__main__':main()
