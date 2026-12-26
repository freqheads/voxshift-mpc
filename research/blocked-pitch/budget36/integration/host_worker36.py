"""Unchanged prior six host methods, bound to the published exact artifacts."""
from pathlib import Path
import importlib.util
import json
import sys
import unittest

sys.dont_write_bytecode=True
import dsp_lab
import pedalboard
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,bundle_hashes,toolchain,write_json
from dsp_lab.workspace import audio_workspace

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
PRIOR=Path('/private/tmp/voxshift-blocked34-vst3-qualification/source')
TOOLS=Path('/private/tmp/voxshift-blocked34-format-env')
BUNDLE=ROOT/'desktop-artifacts/VoxShift.vst3'
NATIVE=ROOT/'build/native/voxshift.dylib'
HOST_SHA='67d32de12aa3556485e24078654c7c965bfb59f2870d8fbf6e86d9cb0483344b'
EXPECTED={
    'test_01_static_actual_exported_vst3_matches_native',
    'test_02_actual_host_reports_and_preserves_latency',
    'test_04_actual_host_link_snap_static_states_and_zero_pitch',
    'test_05_actual_host_link_coordinates_and_edited_state_roundtrip',
    'test_06_actual_host_mono_negotiation_matches_duplicated_native_left',
    'test_07_actual_host_visible_link_feedback'}

def ident(path):return {'path':str(path),'sha256':sha256(path)}
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def write(record):write_json(ROOT/'actual-host-result.json',record)

def main():
    assert Path(sys.prefix).resolve()==TOOLS and Path(dsp_lab.__file__).resolve().is_relative_to(TOOLS)
    assert pedalboard.__version__=='0.9.26'
    assert sha256(PRIOR/'tests/test_vst3_host.py')==HOST_SHA
    built=json.loads((ROOT/'desktop-build.json').read_text());sdk=json.loads((ROOT/'sdk-build.json').read_text())
    assert built['status']=='built_vst3_and_unchanged_adapter_tests_actual28_proved_execution_pending'
    assert bundle_hashes(BUNDLE)==built['artifacts']['vst3_files']
    assert sha256(NATIVE)==sdk['artifacts']['build/native/voxshift.dylib']['sha256']
    original_bundle=bundle_hashes(BUNDLE);original_native=sha256(NATIVE)
    harness=load(PRIOR/'comparison/rolling100_vst3_harness.py','grid36_unchanged_prior_rolling_host')
    # Same prior wrapper's capture-tools binding. These Python headers never
    # compile either plugin. The compiled runtime7c manifest remains separate.
    harness.PIN=toolchain()['source_commit']
    assert harness.PIN=='f3918c06f135b2a4a621f492a584627b6115c55f'
    sources={name:ident(PRIOR/name)for name in('comparison/rolling100_vst3_harness.py','comparison/candidate_host.py','tests/test_vst3_host.py','desktop/PluginProcessor.cpp','desktop/AdapterTests.cpp','desktop/CMakeLists.txt')}
    record={'schema':'voxshift-budget36-published-exact-six-actual-host-methods-v1','status':'running',
        'compiled_runtime':sdk['runtime'],'compile_proof':ident(ROOT/'desktop-build.json'),
        'capture_tools':{'package':toolchain(),'python':sys.executable,'dsp_lab_module':dsp_lab.__file__,'pedalboard':pedalboard.__version__},
        'frozen_unchanged_method_sources':sources,'expected_methods':sorted(EXPECTED),
        'native_before':ident(NATIVE),'bundle_before':original_bundle,'driver':ident(Path(__file__)),
        'policy':'Same prior six unchanged methods, fixtures/seeds/rates/blocks/controls and exact unfitted assertions. Published compiled runtime and old Python capture tools are separate explicit bindings.',
        'scope':'Actual local native↔VST3 state/parameters/Link/programs/output/reset/mono/latency checks; no fresh GUI, device, CPU, listening or default claim.'}
    write(record);scratch=None;summary=None
    try:
        with audio_workspace()as scratch:
            record['owned_workspace']=str(scratch)
            view=scratch/'snapshot';view.mkdir()
            (view/'desktop/build/VoxShift_artefacts/Release/VST3').mkdir(parents=True)
            (view/'desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3').symlink_to(BUNDLE,target_is_directory=True)
            native_dir=view/'plugins/VoxShift/build/native';native_dir.mkdir(parents=True)
            (native_dir/'voxshift.dylib').symlink_to(NATIVE)
            (view/'plugins/VoxShift/src').symlink_to(ROOT/'src',target_is_directory=True)
            for name in('framework','comparison','tests'):(view/name).symlink_to(PRIOR/name,target_is_directory=True)
            for name in('PluginProcessor.cpp','AdapterTests.cpp','CMakeLists.txt'):(view/'desktop'/name).symlink_to(PRIOR/'desktop'/name)
            # Explicit local source-view dependency declaration describes the
            # compiled package, while harness.runtime verifies old capture tools.
            (view/'requirements-dsp-lab.txt').write_text('freqheads-dsp-lab @ git+https://github.com/freqheads/dsp-lab.git@'+sdk['runtime']['package']['source_commit']+'\n')
            names=['desktop/'+name for name in('PluginProcessor.cpp','AdapterTests.cpp','CMakeLists.txt')]
            names+=['plugins/VoxShift/src/'+name for name in sdk['source14']]
            names+=['framework/mpc_plugin.h','comparison/rolling100_vst3_harness.py','comparison/candidate_host.py','tests/test_vst3_host.py','requirements-dsp-lab.txt']
            freeze={'schema':'voxshift-budget36-owned-host-view-v1','objective':record['scope'],
                'gates':{'static_rates':[44100,48000,96000],'block':128,'reported_latency_samples':0,'impulse_bypass_peak_frame':0,'comparison':'Complete unfitted little-endian float32 bytes exact, accepted normalized Float controls and six unchanged methods'},
                'source_sha256':{name:sha256(view/name)for name in names},
                'runtime_headers_sha256':harness.tree_hashes(get_include()),
                'runtime_header_field_scope':'Old capture-tool installation inventory; actual compiled published63 headers are independently bound in compile_proof.',
                'compiled_runtime':sdk['runtime'],'source_binding':ident(ROOT/'desktop-build.json')}
            write_json(scratch/'freeze.json',freeze)
            write_json(scratch/'build.json',{'status':'passed','native_sha256':original_native,'bundle_hashes':original_bundle,'actual_build_receipt':ident(ROOT/'desktop-build.json')})
            assert harness.check(scratch)['source_runtime_unchanged']
            original_load=harness.load
            def owned_load(path,name):
                module=original_load(path,name)
                if Path(path).name=='test_vst3_host.py':
                    assert sha256(path)==HOST_SHA
                    module.BUNDLE=BUNDLE;module.NATIVE=NATIVE;module.ROOT=view;module.VST3Host.__unittest_skip__=False
                return module
            harness.load=owned_load
            captured=[];original_runner=unittest.TextTestRunner
            class RecordingRunner(original_runner):
                def run(self,suite):
                    result=super().run(suite);captured.append(result);return result
            unittest.TextTestRunner=RecordingRunner
            try:historical_return=harness.host(scratch)
            finally:unittest.TextTestRunner=original_runner
            assert len(captured)==1
            result=captured[0];summary=json.loads((scratch/'host/summary.json').read_text())
            observed={row['name']for row in summary['test_methods']}
            static=[row for row in summary['checks']if row.get('case')in('neutral','pitch','formant-down','formant-up','quantize','robot','drive','dry','bypass')]
            passed=(result.wasSuccessful()and result.testsRun==6 and not result.skipped and not result.failures and not result.errors
                and observed==EXPECTED and len(summary['test_methods'])==6 and all(row['status']=='passed'for row in summary['test_methods'])
                and summary['status']=='passed'and not summary['failures']and len(static)==27 and all(row.get('exact')for row in static)
                and historical_return is False)
            write_json(ROOT/'actual-host-summary.json',summary)
            record.update(status='passed_same_six_unchanged_actual_host_methods'if passed else'failed_retained',
                actual_unittest_success=result.wasSuccessful(),tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=result.skipped,
                observed_methods=sorted(observed),static_cases=len(static),historical_helper_return=historical_return,historical_helper_acceptance=False,
                historical_count_incompatibility='Unchanged helper expects five; inherited suite has six. Its false return remains recorded. This wrapper requires all original six methods, no skip/failure and all27 exact static comparisons.',
                summary=ident(ROOT/'actual-host-summary.json'),source_view_freeze=freeze)
            assert harness.check(scratch)['source_runtime_unchanged']
            assert bundle_hashes(BUNDLE)==original_bundle and sha256(NATIVE)==original_native
            assert all(ident(row['path'])==row for row in sources.values())
            if not passed:raise RuntimeError('Required unchanged six-method actual host gate failed; no capture retry')
    except BaseException as error:
        record.update(status='failed_retained',error=repr(error));raise
    finally:
        record.update(owned_workspace_removed=scratch is not None and not scratch.exists(),
            artifacts_unchanged=bundle_hashes(BUNDLE)==original_bundle and sha256(NATIVE)==original_native,
            cleanup='Owned host source view, generated/failure audio and temporary host scratch removed by DSP Lab audio_workspace; scalar/ABI/state coverage and all first failure diagnostics retained.')
        write(record)
    print(json.dumps({'status':record['status'],'methods':record['tests_run'],'static_cases':record['static_cases']}))

if __name__=='__main__':main()
