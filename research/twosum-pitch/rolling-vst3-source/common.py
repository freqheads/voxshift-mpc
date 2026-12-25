"""Current29 rolling study bindings; reuse existing desktop process support."""
from pathlib import Path
import importlib.util,json,os,shlex,shutil,sys
from dsp_lab.cpp import get_include,cmake_dir
from dsp_lab.provenance import toolchain,bundle_hashes

OUT=Path(__file__).resolve().parent
ROOT=Path('/private/tmp/voxshift-rolling-twosum29')
QUAL=Path('/private/tmp/voxshift-twosum29-qualification')
ENV=Path('/private/tmp/voxshift-twosum29-published-env')
PRIOR=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected29-guardfix01')
spec=importlib.util.spec_from_file_location('voxshift_existing_desktop_build_support',PRIOR/'common.py')
support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
support.OUT=OUT
PYTHON=support.PYTHON;CMAKE=support.CMAKE;CXX=support.CXX;NINJA=support.NINJA;JUCE=support.JUCE
BUILD=OUT/'cmake-build';BUNDLE=BUILD/'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
NATIVE=OUT/'native-oracle/voxshift.dylib'
VIEW=OUT/'snapshot'
sha=support.sha;write=support.write;run=support.run;environment=support.environment
PIN='a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
HOST_SHA='67d32de12aa3556485e24078654c7c965bfb59f2870d8fbf6e86d9cb0483344b'
COMMON5={'VOXSHIFT_STUDIO_RENDERER','VOXSHIFT_GUIDED_STEREO_RENDERER','VOXSHIFT_RUNTIME_PROFILE','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT','VOXSHIFT_RESEARCH_CACHED_READ_SESSION'}

def identity(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def check_binding():
    policy=json.loads((QUAL/'source-binding29.json').read_text())
    selected=json.loads((QUAL/'composition-definitions29-full.json').read_text())
    actual={p.name:sha(p) for p in (ROOT/'plugins/VoxShift/src').iterdir() if p.is_file()}
    assert len(actual)==14 and actual==policy['source_files']['candidate']
    assert toolchain()==policy['dsp_lab'] and toolchain()['source_commit']==PIN
    headers={p.name:sha(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
    assert len(headers)==59 and headers==policy['shared_headers']
    assert len(selected)==27 and selected==policy['compositions']['full']['definitions']
    assert selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']==4 and selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1
    assert sha(ROOT/'tests/test_vst3_host.py')==HOST_SHA
    assert (JUCE/'.git/HEAD').read_text().strip()=='29396c22c93392d6738e021b83196283d6e4d850'
    build=json.loads((QUAL/'build29-full.json').read_text())
    oracle=Path(build['projects']['candidate']['path'])/'build/native/voxshift.dylib'
    assert sha(oracle)==build['projects']['candidate']['binaries']['build/native/voxshift.dylib']
    sources={str(p.relative_to(ROOT)):sha(p) for directory in ('desktop','framework','scripts','plugins/VoxShift/src') for p in sorted((ROOT/directory).rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.cpp','.h','.hpp','.py','.cmake','.txt','.json','.mm')}
    for name in ('desktop/CMakeLists.txt','plugins/VoxShift/runtime-policies.json','plugins/VoxShift/plugin.json','comparison/candidate_host.py','comparison/rolling100_vst3_harness.py','tests/test_vst3_host.py','requirements-dsp-lab.txt','requirements-build.txt'):
        sources[name]=sha(ROOT/name)
    result={'schema':'voxshift-rolling29-format-source-binding-v1','source14':actual,'shared_headers':headers,'toolchain':toolchain(),'definitions':selected,'source_files':sources,
        'qualification_manifest':identity(QUAL/'preparation-manifest29.json'),'qualification_build':identity(QUAL/'build29-full.json'),'qualification_native_admission':identity(QUAL/'native-admission29.json'),
        'native_oracle_origin':identity(oracle),'native_oracle_original_dependency':identity(QUAL/'full-candidate29-native.d'),'native_oracle_original_build_log':identity(QUAL/'full-candidate-build29.log'),
        'existing_process_support':identity(PRIOR/'common.py'),'compiler_wrapper':identity(CXX),'juce_commit':'29396c22c93392d6738e021b83196283d6e4d850','juce_head_file':identity(JUCE/'.git/HEAD')}
    before=OUT/'records/source-binding-before.json'
    if before.exists():assert result==json.loads(before.read_text()),'Source/package/definitions/receipts changed during study'
    return result
