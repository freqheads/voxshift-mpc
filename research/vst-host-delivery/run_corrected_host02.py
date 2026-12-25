from pathlib import Path
import importlib.util,json,sys,unittest
from dsp_lab.provenance import write_json,sha256,toolchain
ROOT=Path('/private/tmp/voxshift-rolling-startup');OUT=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected27-002');OUT.mkdir(exist_ok=False)
spec=importlib.util.spec_from_file_location('voxshift_host02',ROOT/'tests/test_vst3_host.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
module.BUNDLE=Path('/private/tmp/voxshift-vst-link-ci-audit/build-studio-coherent/VoxShift_artefacts/Release/VST3/VoxShift.vst3')
module.NATIVE=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected27-001/native-project/build/native/voxshift.dylib')
prior=json.loads(Path('/private/tmp/voxshift-vst-link-ci-audit/corrected27-001/receipt.json').read_text());sources={p.name:sha256(p) for p in (ROOT/'plugins/VoxShift/src').iterdir() if p.is_file()};assert sources==prior['source14'];assert toolchain()==prior['toolchain']
assert module.BUNDLE.is_dir() and module.NATIVE.is_file();module.VST3Host.__unittest_skip__=False
record={'schema':'voxshift-host-setup-correction02-execution-v1','status':'started','source14':sources,'test_sha256':sha256(ROOT/'tests/test_vst3_host.py'),'native_sha256':sha256(module.NATIVE),'VST3_binary_sha256':sha256(module.BUNDLE/'Contents/MacOS/VoxShift'),'toolchain':toolchain(),'setup_correction':'Two explicit accepted setup-state restores, no state restore/reset within96gesture burst','scope':'Shared27 localMac Studio native/export checks; no rolling deadline admission'};write_json(OUT/'receipt.json',record)
suite=unittest.defaultTestLoader.loadTestsFromTestCase(module.VST3Host);expected=suite.countTestCases();assert expected==6
result=unittest.TextTestRunner(verbosity=2).run(suite);ok=result.wasSuccessful() and not result.skipped and result.testsRun==expected
record.update(status='passed' if ok else 'failed-retained',success=ok,tests_run=result.testsRun,expected_methods=expected,failures=len(result.failures),errors=len(result.errors),skips=result.skipped,summary=str(module.VST3Host.destination/'summary.json'));write_json(OUT/'receipt.json',record);raise SystemExit(0 if ok else 1)
