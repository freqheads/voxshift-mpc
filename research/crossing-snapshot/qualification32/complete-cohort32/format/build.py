"""Build exact full28 snapshot32 VST3/AdapterTests with existing CMake/JUCE."""
import subprocess
from common import *

binding=check_binding()
(OUT/'logs').mkdir(exist_ok=False);(OUT/'records').mkdir(exist_ok=False)
write(OUT/'records/source-binding-before.json',binding)
NATIVE.parent.mkdir();shutil.copy2(binding['native_oracle_origin']['path'],NATIVE)
assert sha(NATIVE)==binding['native_oracle_origin']['sha256']
shutil.copy2(binding['native_oracle_original_dependency']['path'],OUT/'records/native-oracle-dependencies.d')
shutil.copy2(binding['native_oracle_original_build_log']['path'],OUT/'records/native-oracle-build.log')
remaining={key:value for key,value in binding['definitions'].items() if key not in COMMON5}
assert len(remaining)==23
extra=shlex.join(['-D'+key+'='+str(value) for key,value in remaining.items()])
argv=[CMAKE,'-S',ROOT/'desktop','-B',BUILD,'-G','Ninja','-DCMAKE_MAKE_PROGRAM='+str(NINJA),'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
    '-DCMAKE_CXX_COMPILER='+str(CXX),'-DCMAKE_OBJCXX_COMPILER='+str(CXX),'-DCMAKE_OSX_SYSROOT='+subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip(),
    '-DJUCE_DIR='+str(JUCE),'-DPython3_EXECUTABLE='+str(PYTHON),'-DDSPLab_DIR='+str(cmake_dir()),'-DVOXSHIFT_STUDIO_RENDERER=OFF','-DVOXSHIFT_GUIDED_STEREO_RENDERER=OFF','-DVOXSHIFT_RUNTIME_POLICY=paired-session',
    '-DCMAKE_CXX_FLAGS='+extra,'-DCMAKE_OBJCXX_FLAGS='+extra]
write(OUT/'records/build-mapping.json',{'base_mapping':'Existing paired-session plus StudioOFF/GUIDEDOFF supplies COMMON5','additional23_definition_only_flags':remaining,'CXX_FLAGS':extra,'OBJCXX_FLAGS':extra,
    'policy':'Existing SDK O2 oracle reused; desktop target O2/JUCE effective O3 preserved, no optimization/contraction/FZ override. Requested CMake metadata is base-only; actual28 command/dependency proof retained.'})
rc=run('cmake-configure',argv)
if rc:raise SystemExit(rc)
rc=run('cmake-build',[CMAKE,'--build',BUILD,'--config','Release','--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2'])
if rc:raise SystemExit(rc)
commands=json.loads((BUILD/'compile_commands.json').read_text());write(OUT/'records/compile_commands.json',commands)
compiled=[]
for row in commands:
    argv=row.get('arguments') or shlex.split(row['command'])
    if Path(row['file']).name in ('PluginProcessor.cpp','AdapterTests.cpp'):
        observed={token[2:].split('=',1)[0]:token[2:].split('=',1)[1] if '=' in token else '1' for token in argv if token.startswith('-D')}
        assert {key:int(observed[key]) for key in binding['definitions']}==binding['definitions']
        assert '-fno-fast-math' in argv and not any(token in argv for token in ('-ffast-math','-Ofast','-ffp-contract=off','-ffp-contract=fast'))
        compiled.append({'file':row['file'],'argv':argv,'observed28':{key:int(observed[key]) for key in binding['definitions']},'ordered_optimization_flags':[t for t in argv if t.startswith('-O')],'fp_policy_flags':[t for t in argv if 'fast-math' in t or 'fp-contract' in t or 'denormal' in t]})
assert {Path(row['file']).name for row in compiled}=={'PluginProcessor.cpp','AdapterTests.cpp'}
write(OUT/'records/actual-compiled-composition.json',compiled)
assert check_binding()==binding
write(OUT/'records/build-binaries.json',{'native':identity(NATIVE),'vst3':identity(BUNDLE/'Contents/MacOS/VoxShift'),'bundle':bundle_hashes(BUNDLE),'adapter':identity(BUILD/'VoxShiftAdapterTests_artefacts/Release/VoxShiftAdapterTests')})
print('Built exact28 snapshot32 VST3 and unchanged AdapterTests; execution pending',flush=True)
