"""Prospective snapshot32 VST3 bindings; same runtime30 desktop mechanisms."""
from pathlib import Path
import functools,hashlib,importlib.util,json,os,shlex,shutil,sys
from dsp_lab.cpp import get_include,cmake_dir
from dsp_lab.provenance import toolchain,bundle_hashes

OUT=Path(__file__).resolve().parent
ROOT=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
SDK32=Path('/private/tmp/voxshift-snapshot32-sdk-preparation')
ENV=Path('/private/tmp/voxshift-interleave30-published-env')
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
PIN='8a2b8359943843c3a99485769f4d340724faedc1'
HOST_SHA='67d32de12aa3556485e24078654c7c965bfb59f2870d8fbf6e86d9cb0483344b'
COMMON5={'VOXSHIFT_STUDIO_RENDERER','VOXSHIFT_GUIDED_STEREO_RENDERER','VOXSHIFT_RUNTIME_PROFILE','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT','VOXSHIFT_RESEARCH_CACHED_READ_SESSION'}
# Root released this independent format BUILD after reviewing completed Native80.
# CPU admission remains a separate pending decision; no CPU/default result is
# inferred by this exact format-input hash or by successful compilation.
PUBLIC_BINDING_SHA='eff7c6b15e338d49508162f1c33e9c94a0aae8ed2f0ce4feeba837cb45e6ae68'


def identity(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}


def check_binding():
    if not isinstance(PUBLIC_BINDING_SHA,str) or len(PUBLIC_BINDING_SHA)!=64:
        raise ValueError('Snapshot32 format inputs are pending completed Native80/root review and final public hash freeze')
    public_path=OUT/'public-binding32.json'
    assert sha(public_path)==PUBLIC_BINDING_SHA
    public=json.loads(public_path.read_text())
    assert public['status']=='bound_completed_inputs_for_root_review'
    assert public['root']==str(ROOT) and public['sdk32_root']==str(SDK32) and public['published_environment']==str(ENV)
    pending=public['native80_receipts']
    assert all(isinstance(row,dict) and set(('path','sha256'))<=set(row) for row in pending.values()),'Completed new32 Native80 identities required'
    for row in (*public['runtime_origin_receipts'].values(),*public['sdk32_receipts'].values(),*pending.values()):
        assert identity(row['path'])==row
    origin=public['completed30_format_method_origin']
    for row in (origin['receipt'],origin['source_binding'],*origin['adapters'].values()):assert identity(row['path'])==row
    # Canonical4ff is a new source identity. The old30 receipt is only an origin;
    # its previous source14 is never substituted for the current32 source.
    actual={p.name:sha(p) for p in (ROOT/'plugins/VoxShift/src').iterdir() if p.is_file()}
    assert len(actual)==14 and actual==public['source14']
    assert actual['AdaptiveVoiceTracker.h']=='477d71f6583f80dc83e3689e32accc0454686e9e6d937bb30eb3030d35a8781f'
    assert toolchain()==public['dsp_lab'] and toolchain()['source_commit']==PIN
    assert Path(sys.prefix).resolve()==ENV.resolve()
    assert Path(get_include()).resolve()==Path(public['installed_include']).resolve() and Path(get_include()).resolve().is_relative_to(ENV)
    assert Path(cmake_dir()).resolve().is_relative_to(ENV)
    headers={p.name:sha(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
    assert len(headers)==59 and headers==public['shared_headers']
    build=json.loads((SDK32/'build32.json').read_text());candidate=build['candidate32']
    selected=candidate['definitions']
    assert build['schema']=='voxshift-snapshot32-sdk-build-v1' and build['status']=='built_candidate_only_no_audio_no_timing'
    assert build['dsp_lab']==toolchain() and build['shared_headers']==headers
    assert build['preparation32']==public['sdk32_receipts']['preparation'] and candidate['source14']==actual and candidate['returncode']==0
    assert len(selected)==28 and selected==public['definitions28']
    assert selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']==5 and selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1 and selected['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']==1
    assert {p.name:sha(p) for p in (Path(candidate['path'])/'src').iterdir() if p.is_file()}==actual
    sources={name:sha(ROOT/name) for name in public['consumer_source_files']}
    assert sources==public['consumer_source_files']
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
    assert admission['schema']=='voxshift-snapshot32-admission-v1' and admission['target']=='native' and admission['compiled_runtime']==toolchain()
    assert admission['study']==plan['study']=='current14_runtime30_backend5_snapshot0_to1_full27_to28'
    assert admission['full80_quality_pitch_bridge_gate_pass'] is True
    assert admission['source_process']==pending['process'] and admission['summary']==pending['summary'] and admission['native_member_witness']==pending['member_witness']
    assert process['stage']=='native-preflights' and process['returncode']==0 and process['artifact']==pending['summary'] and process['finalized_after_run_case_cleanup'] is True
    assert process['actual_completed_process_args']==process['argv'] and process['execution_binding']==pending['execution_binding'] and process['compiled_runtime']==toolchain()
    assert isinstance(process['started_unix'],(int,float)) and isinstance(process['ended_unix'],(int,float)) and process['ended_unix']>=process['started_unix']
    assert execution['execution_manifest']==pending['execution_manifest'] and execution['source_binding']==pending['source_binding'] and execution['compiled_runtime']==toolchain()
    assert execution['sdk_build32']==public['sdk32_receipts']['build']
    assert native['plan']==pending['plan'] and native['target']=='native' and native['preflight_counts']=={'primary_quality_roles':60,'additional_baseline30':20,'total':80,'independent_stereo_pitch_checks':12}
    assert plan['compiled_runtime']==toolchain() and plan['build_receipt']==public['sdk32_receipts']['build']
    assert plan['source_binding']==pending['source_binding'] and plan['execution_binding']==pending['execution_binding']
    assert plan['libraries']['candidate']==identity(oracle) and plan['libraries']['reference']==public['baseline30_native_oracle']
    assert plan['candidate_backend']['reference_selector']==plan['candidate_backend']['candidate_selector']==5
    assert plan['candidate_backend']['reference_snapshot']==0 and plan['candidate_backend']['candidate_snapshot']==1
    assert all(native[key] is True for key in ('all_untimed_output_pitch_gates_pass','all_declared_preflights_completed','all20_baseline30_candidate32_full_stream_bridges_pass','all_local_audio_workspaces_removed','cleanup_passed','finalized_after_cleanup'))
    native80={'admission':pending['admission'],'process':pending['process'],'summary':pending['summary'],'plan':pending['plan'],
        'captures':80,'full80_quality_pitch_bridge_gate_pass':True,'scope':'Completed new32 native functional source prerequisite only; no CPU/ARM/listening/physical/default result is claimed by format tests'}
    result={'schema':'voxshift-snapshot32-format-source-binding-v1','source14':actual,'shared_headers':headers,'toolchain':toolchain(),'definitions':selected,'source_files':sources,
        'canonical_anchor_supplied_by_root':public['canonical_anchor_supplied_by_root'],'canonical_changes_since_completed30':public['canonical_changes_since_completed30'],
        'public_input_binding':identity(public_path),'adapter_sources':{name:identity(OUT/name) for name in ('common.py','build.py','run_checks.py','host_worker.py','finalize.py')},
        'qualification_manifest':public['sdk32_receipts']['preparation'],'qualification_build':public['sdk32_receipts']['build'],'qualification_native_admission':pending['admission'],'native80_source_gate':native80,
        'completed30_method_origin':origin,'native_oracle_origin':identity(oracle),'native_oracle_original_dependency':identity(flags[2]),'native_oracle_original_build_log':identity(candidate['build_log']['path']),
        'existing_process_support':identity(PRIOR/'common.py'),'compiler_wrapper':identity(CXX),'tool_files':public['tool_files'],'juce_commit':public['juce_commit'],'juce_head_file':identity(JUCE/'.git/HEAD')}
    before=OUT/'records/source-binding-before.json'
    if before.exists():assert result==json.loads(before.read_text()),'Source/package/definitions/receipts changed during this32 format study'
    return result
