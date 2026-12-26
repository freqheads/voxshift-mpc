"""Prospective blocked34 VST3 bindings; existing desktop/host mechanisms only.

This module is source preparation until PUBLIC_BINDING_SHA is set by root after
completed Native80/member evidence and the fresh format environment are bound.
"""
from pathlib import Path
import functools,hashlib,importlib.util,json,os,shlex,shutil,sys
from dsp_lab.cpp import get_include,cmake_dir
from dsp_lab.provenance import toolchain,bundle_hashes

OUT=Path(__file__).resolve().parent
ROOT=OUT/'source'
ORIGINAL_ROOT=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
SDK34=Path('/private/tmp/voxshift-blocked34-sdk-successor')
ENV=Path('/private/tmp/voxshift-blocked34-format-env')
SDK_ENV=Path('/private/tmp/voxshift-blocked34-successor-env')
PRIOR=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected29-guardfix01')
assert hashlib.sha256((PRIOR/'common.py').read_bytes()).hexdigest()=='4b31be58c002602718dc51ddd298980d7387d4f7eec6e63d0bf7edc760d56b59'
spec=importlib.util.spec_from_file_location('voxshift_existing_desktop_build_support',PRIOR/'common.py')
support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
support.OUT=OUT;support.ROOT=ROOT;support.ENV=ENV
support.PYTHON=ENV/'bin/python';support.NINJA=ENV/'bin/ninja'
PYTHON=support.PYTHON;CMAKE=support.CMAKE;CXX=support.CXX;NINJA=support.NINJA;JUCE=support.JUCE
BUILD=OUT/'cmake-build';BUNDLE=BUILD/'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
NATIVE=OUT/'native-oracle/voxshift.dylib';VIEW=OUT/'snapshot'
sha=support.sha;write=support.write;run=functools.partial(support.run,cwd=OUT);environment=support.environment
PIN='f3918c06f135b2a4a621f492a584627b6115c55f'
PACKAGE={'package':'freqheads-dsp-lab','version':'1.2.0.dev32','source_commit':PIN}
HOST_SHA='67d32de12aa3556485e24078654c7c965bfb59f2870d8fbf6e86d9cb0483344b'
BLOCKED_SHA='bcb803d48c1f6dbbda94a5b1de41e0a01e7dfad6a951898b67cac436deee03b3'
STUDY='current14_sdk32_snapshot1_selector5_runtime30_to_sdk34_selector6_blocked8_runtime32'
COMMON5={'VOXSHIFT_STUDIO_RENDERER','VOXSHIFT_GUIDED_STEREO_RENDERER','VOXSHIFT_RUNTIME_PROFILE','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT','VOXSHIFT_RESEARCH_CACHED_READ_SESSION'}
# Root supplies the final reviewed public binding and explicit stage release.
# Successful signal/build checks never grant CPU/default/deployment acceptance.
PUBLIC_BINDING_SHA='3e7886f8c9e79ed5cc5849860db44b3043b04d0d32694f0ec462f0c2139f5b3a'


def identity(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}


def check_binding():
    if not isinstance(PUBLIC_BINDING_SHA,str) or len(PUBLIC_BINDING_SHA)!=64:
        raise ValueError('Blocked34 format inputs pending completed Native80/member/environment and root hash freeze')
    public_path=OUT/'public-binding34.json'
    assert sha(public_path)==PUBLIC_BINDING_SHA
    public=json.loads(public_path.read_text())
    assert public['status']=='bound_completed_inputs_for_root_review'
    assert public['root']==str(ROOT) and public['sdk34_root']==str(SDK34) and public['published_environment']==str(ENV)
    assert public['root_execution_authorization']['scope']=='INDEPENDENT_FORMAT_BUILD_ONLY'
    assert public['root_execution_authorization']['allowed_entry']=='build.py'
    pending=public['native80_receipts']
    assert set(pending)=={'admission','process','summary','plan','member_witness','execution_binding','execution_manifest','source_binding'}
    assert all(isinstance(row,dict) and set(row)=={'path','sha256'} for row in pending.values()),'Completed blocked34 Native80/member identities required'
    for row in (*public['runtime_origin_receipts'].values(),*public['sdk34_receipts'].values(),*pending.values()):
        assert identity(row['path'])==row
    origin=public['completed32_format_method_origin']
    for row in (origin['receipt'],origin['source_binding'],*origin['adapters'].values()):assert identity(row['path'])==row
    origin_public=public['owned_source_origin']['original_public_binding']
    assert identity(origin_public['path'])==origin_public
    assert json.loads(Path(origin_public['path']).read_text())['consumer_source_files']==public['original_consumer_source_files']
    actual={p.name:sha(p) for p in (ROOT/'plugins/VoxShift/src').iterdir() if p.is_file()}
    assert len(actual)==14 and actual==public['source14']
    assert actual['AdaptiveVoiceTracker.h']=='0505b1f1845fedd1b0953c15829816f6ef96b61c33ff98136b62326c3a14d079'
    assert actual['VoxShiftRenderer.h']=='9354e9732c1c7ae33240a564f872d23d8061ee622d0daa391fdf19b3ce57d591'
    assert actual['VoxShiftRuntimePolicy.h']=='81dbdd356ff93e81c978f5eed747c7f15e98355a2da38b77a28005b48e77c7db'
    assert toolchain()==public['dsp_lab']==PACKAGE
    assert Path(sys.prefix).resolve()==ENV.resolve()
    assert Path(get_include()).resolve()==Path(public['installed_include']).resolve() and Path(get_include()).resolve().is_relative_to(ENV)
    assert Path(cmake_dir()).resolve().is_relative_to(ENV)
    headers={p.name:sha(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
    assert len(headers)==60 and headers==public['shared_headers'] and headers['runtime_blocked_yin.hpp']==BLOCKED_SHA
    assert identity(public['format_environment_receipt']['path'])==public['format_environment_receipt']
    format_receipt=json.loads(Path(public['format_environment_receipt']['path']).read_text())
    assert format_receipt['status']=='verified_published_noneditable_environment'
    assert format_receipt['package']==PACKAGE and format_receipt['environment']==str(ENV) and format_receipt['headers60']==headers
    module=Path(format_receipt['module']);assert module.resolve().is_relative_to(ENV)
    assert {str(path.relative_to(module)):sha(path) for path in module.rglob('*.py')}==format_receipt['python_sources']
    assert format_receipt['all_python_sources_equal_to_sdk_runtime'] is True
    direct=public['format_direct_url'];assert identity(direct['path'])==direct
    value=json.loads(Path(direct['path']).read_text())
    assert value.get('vcs_info',{}).get('commit_id')==PIN and not value.get('dir_info',{}).get('editable')
    build=json.loads((SDK34/'build34.json').read_text());candidate=build['candidate34']
    selected=candidate['definitions']
    assert build['schema']=='voxshift-blocked34-sdk-build-v1' and build['status']=='built_candidate_only_no_audio_no_timing'
    assert build['bindings_unchanged'] is True and build['before']==build['after'] and build['owned_compiler_cache_removed'] is True
    assert build['after']['package']==PACKAGE and build['after']['headers60']==headers
    assert build['after']['runtime_binding']==public['runtime_origin_receipts']['sdk_runtime32_binding']
    assert candidate['source14']==actual and candidate['returncode']==0
    assert len(selected)==28 and selected==public['definitions28']
    assert selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']==6 and selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1 and selected['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']==1
    assert not selected.get('VOXSHIFT_RESEARCH_CROSSING_VERIFICATION_SCRATCH',0)
    assert {p.name:sha(p) for p in (Path(candidate['path'])/'src').iterdir() if p.is_file()}==actual
    for role in candidate['compiled_dependencies'].values():
        assert all(sha(path)==digest for path,digest in role.items())
    sources={name:sha(ROOT/name) for name in public['consumer_source_files']}
    assert sources==public['consumer_source_files']
    changes={name:{'completed32':original,'owned34':sources[name]}
        for name,original in public['original_consumer_source_files'].items() if sources[name]!=original}
    assert changes==public['source_changes_since_completed32'] and set(changes)=={
        'plugins/VoxShift/src/AdaptiveVoiceTracker.h','plugins/VoxShift/src/VoxShiftRenderer.h',
        'plugins/VoxShift/src/VoxShiftRuntimePolicy.h','requirements-dsp-lab.txt','requirements-build.txt'}
    assert sha(ROOT/'tests/test_vst3_host.py')==HOST_SHA
    assert all(PIN in (ROOT/name).read_text() for name in ('requirements-dsp-lab.txt','requirements-build.txt'))
    assert (JUCE/'.git/HEAD').read_text().strip()==public['juce_commit']=='29396c22c93392d6738e021b83196283d6e4d850'
    assert identity(JUCE/'.git/HEAD')==public['juce_head_file'] and identity(JUCE/'LICENSE.md')==public['juce_license']
    assert identity(PRIOR/'common.py')==public['existing_process_support']
    launches={'python':PYTHON,'ninja':NINJA,'cmake':CMAKE,'ctest':CMAKE.with_name('ctest'),'compiler_wrapper':CXX,
        'cxx_dispatcher':Path('/usr/bin/c++'),'clang':Path('/Library/Developer/CommandLineTools/usr/bin/clang'),'xcrun':Path('/usr/bin/xcrun'),'codesign':Path('/usr/bin/codesign'),'otool':Path('/usr/bin/otool')}
    assert {name:str(path) for name,path in launches.items()}==public['tool_launch_paths']
    assert {name:identity(path) for name,path in launches.items()}==public['tool_files']
    oracle=Path(candidate['path'])/'build/native/voxshift.dylib'
    assert identity(oracle)==public['native_oracle'] and sha(oracle)==candidate['binaries']['build/native/voxshift.dylib']
    flags=candidate['target_flags']['native'];assert flags[:2]==['-MD','-MF'] and len(flags)==3
    assert identity(flags[2])==public['native_dependency'] and identity(candidate['build_log']['path'])==candidate['build_log']==public['native_build_log']
    admission=json.loads(Path(pending['admission']['path']).read_text());native=json.loads(Path(pending['summary']['path']).read_text())
    process=json.loads(Path(pending['process']['path']).read_text());plan=json.loads(Path(pending['plan']['path']).read_text())
    execution=json.loads(Path(pending['execution_binding']['path']).read_text())
    assert admission['schema']=='voxshift-blocked34-admission-v1' and admission['target']=='native'
    assert admission['study']==plan['study']==STUDY and admission['compiled_runtimes']==plan['compiled_runtimes']==execution['compiled_runtimes']
    assert admission['compiled_runtimes']['candidate']==PACKAGE and admission['full80_quality_pitch_bridge_gate_pass'] is True
    assert admission['source_process']==pending['process'] and admission['summary']==pending['summary'] and admission['native_member_witness']==pending['member_witness']
    assert process['stage']=='native-preflights' and process['returncode']==0 and process['artifact']==pending['summary'] and process['finalized_after_run_case_cleanup'] is True
    assert process['actual_completed_process_args']==process['argv'] and process['execution_binding']==pending['execution_binding'] and process['compiled_runtimes']==admission['compiled_runtimes']
    assert isinstance(process['started_unix'],(int,float)) and isinstance(process['ended_unix'],(int,float)) and process['ended_unix']>=process['started_unix']
    assert execution['execution_manifest']==pending['execution_manifest'] and execution['source_binding']==pending['source_binding']
    # The retained-proof readiness successor identifies the actual SDK34 build explicitly.
    assert execution['sdk_build34']==public['sdk34_receipts']['build']
    assert native['plan']==pending['plan'] and native['target']=='native' and native['preflight_counts']=={'primary_quality_roles':60,'additional_baseline32':20,'total':80,'independent_stereo_pitch_checks':12}
    assert plan['build_receipt']==public['sdk34_receipts']['build'] and plan['source_binding']==pending['source_binding'] and plan['execution_binding']==pending['execution_binding']
    assert plan['libraries']['candidate']==identity(oracle) and plan['libraries']['reference']==public['baseline32_native_oracle']
    assert plan['tracker_contract']['reference_selector']==5 and plan['tracker_contract']['candidate_selector']==6
    assert plan['tracker_contract']['reference_snapshot']==plan['tracker_contract']['candidate_snapshot']==1
    assert all(native[key] is True for key in ('all_untimed_output_pitch_gates_pass','all_declared_preflights_completed','all20_baseline32_candidate34_numeric_stream_gates_pass','all_local_audio_workspaces_removed','cleanup_passed','finalized_after_cleanup'))
    assert native['status']=='completed_native_preflights_only_no_timing_no_cpu_admission'
    native80={'admission':pending['admission'],'process':pending['process'],'summary':pending['summary'],'plan':pending['plan'],
        'member_witness':pending['member_witness'],'captures':80,'full80_quality_pitch_bridge_gate_pass':True,
        'scope':'Completed blocked34 native signal/member prerequisite only; no CPU/ARM/listening/physical/default result claimed by format tests'}
    result={'schema':'voxshift-blocked34-format-source-binding-v1','source14':actual,'shared_headers':headers,'toolchain':toolchain(),'definitions':selected,'source_files':sources,
        'owned_source_origin':public['owned_source_origin'],'source_changes_since_completed32':public['source_changes_since_completed32'],
        'public_input_binding':identity(public_path),'adapter_sources':{name:identity(OUT/name) for name in ('common.py','build.py','run_checks.py','host_worker.py','finalize.py')},
        'qualification_manifest':public['sdk34_receipts']['preparation'],'qualification_build':public['sdk34_receipts']['build'],'qualification_native_admission':pending['admission'],'native80_source_gate':native80,
        'completed32_method_origin':origin,'native_oracle_origin':identity(oracle),'native_oracle_original_dependency':identity(flags[2]),'native_oracle_original_build_log':identity(candidate['build_log']['path']),
        'native_runtime_environment':str(SDK_ENV),'desktop_runtime_environment':str(ENV),
        'existing_process_support':identity(PRIOR/'common.py'),'compiler_wrapper':identity(CXX),'tool_files':public['tool_files'],'juce_commit':public['juce_commit'],'juce_head_file':identity(JUCE/'.git/HEAD')}
    before=OUT/'records/source-binding-before.json'
    if before.exists():assert result==json.loads(before.read_text()),'Source/package/definitions/receipts changed during this34 format study'
    return result
