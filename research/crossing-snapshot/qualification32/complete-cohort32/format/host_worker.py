"""Run unchanged rolling host body; record six-method gate and stale5 return."""
import unittest
from common import *

binding=check_binding()
assert BUNDLE.is_dir() and NATIVE.is_file()
VIEW.mkdir()
(VIEW/'desktop').mkdir();(VIEW/'desktop/build').symlink_to(BUILD,target_is_directory=True)
(VIEW/'plugins/VoxShift/build/native').mkdir(parents=True)
(VIEW/'plugins/VoxShift/build/native/voxshift.dylib').symlink_to(NATIVE)
for name in ('PluginProcessor.cpp','AdapterTests.cpp','CMakeLists.txt'):
    (VIEW/'desktop'/name).symlink_to(ROOT/'desktop'/name)
(VIEW/'plugins/VoxShift/src').symlink_to(ROOT/'plugins/VoxShift/src',target_is_directory=True)
for name in ('framework','comparison','tests'):
    (VIEW/name).symlink_to(ROOT/name,target_is_directory=True)
(VIEW/'requirements-dsp-lab.txt').symlink_to(ROOT/'requirements-dsp-lab.txt')
spec=importlib.util.spec_from_file_location('voxshift_existing_rolling_host',ROOT/'comparison/rolling100_vst3_harness.py')
harness=importlib.util.module_from_spec(spec);spec.loader.exec_module(harness)
harness.PIN=PIN
source_paths=[name for name in binding['source_files'] if (VIEW/name).is_file()]
freeze={'schema':'voxshift-snapshot32-owned-host-view-v1','objective':'Exact full28 selector5/startup1/snapshot1 snapshot32 format controls/state/program/Link/mono/editor/lifecycle qualification only; no CPU/sound/default claim',
    'gates':{'static_rates':[44100,48000,96000],'block':128,'reported_latency_samples':0,'impulse_bypass_peak_frame':0,'comparison':'Complete unfitted little-endian float32 exact native/export output and accepted normalized controls; six unmodified current methods'},
    'source_sha256':{name:sha(VIEW/name) for name in source_paths},'runtime_headers_sha256':harness.tree_hashes(get_include()),'source_binding':identity(OUT/'records/source-binding-before.json')}
write(OUT/'freeze.json',freeze)
write(OUT/'build.json',{'status':'passed','native_sha256':sha(NATIVE),'bundle_hashes':bundle_hashes(BUNDLE),'build_record':identity(OUT/'records/build-binaries.json')})
assert harness.check(OUT)['source_runtime_unchanged']
original_load=harness.load
def owned_load(path,name):
    module=original_load(path,name)
    if Path(path).name=='test_vst3_host.py':
        assert sha(path)==HOST_SHA
        module.BUNDLE=BUNDLE;module.NATIVE=NATIVE;module.ROOT=VIEW
        module.VST3Host.__unittest_skip__=False
    return module
harness.load=owned_load
captured=[];original_runner=unittest.TextTestRunner
class RecordingRunner(original_runner):
    def run(self,suite):
        result=super().run(suite);captured.append(result);return result
unittest.TextTestRunner=RecordingRunner
try:historical_return=harness.host(OUT)
finally:unittest.TextTestRunner=original_runner
assert len(captured)==1
result=captured[0];summary_path=OUT/'host/summary.json';summary=json.loads(summary_path.read_text())
expected={'test_01_static_actual_exported_vst3_matches_native','test_02_actual_host_reports_and_preserves_latency','test_04_actual_host_link_snap_static_states_and_zero_pitch','test_05_actual_host_link_coordinates_and_edited_state_roundtrip','test_06_actual_host_mono_negotiation_matches_duplicated_native_left','test_07_actual_host_visible_link_feedback'}
observed={row['name'] for row in summary['test_methods']}
static=[row for row in summary['checks'] if row.get('case') in ('neutral','pitch','formant-down','formant-up','quantize','robot','drive','dry','bypass')]
passed=(result.wasSuccessful() and result.testsRun==6 and not result.skipped and not result.failures and not result.errors
    and observed==expected and len(summary['test_methods'])==6 and all(row['status']=='passed' for row in summary['test_methods'])
    and summary['status']=='passed' and not summary['failures'] and len(static)==27 and all(row.get('exact') for row in static)
    and historical_return is False)
record={'schema':'voxshift-snapshot32-actual-host-six-method-result-v1','status':'passed_declared_six_method_wrapper_gate' if passed else 'failed_retained',
    'actual_unittest_success':result.wasSuccessful(),'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':result.skipped,
    'expected_methods':sorted(expected),'observed_methods':sorted(observed),'static_cases':len(static),'historical_helper_return':historical_return,
    'historical_helper_acceptance':False,'historical_count_incompatibility':'Unmodified rolling helper requires testsRun==5; current inherited suite has six. Its false return is retained and is not counted as a passing historical command.',
    'six_method_wrapper_gate':passed,'summary':identity(summary_path),'native':identity(NATIVE),'bundle':bundle_hashes(BUNDLE),
    'body_policy':'Existing rolling host/zeroqueue override bodies and current six inherited methods/assertions unmodified; only source/artifact/pin/report view bindings and result recording adapted.',
    'scope':'Actual local snapshot32 VST3/native format controls/state/program/Link/mono/editor lifecycle; no Studio2048 oracle, CPU/device/quality/default admission'}
write(OUT/'records/actual-host-result.json',record)
assert check_binding()==binding
print(json.dumps({'status':record['status'],'tests':result.testsRun,'static_cases':len(static),'historical_helper_return':historical_return,'summary':str(summary_path)}),flush=True)
raise SystemExit(0 if passed else 1)
