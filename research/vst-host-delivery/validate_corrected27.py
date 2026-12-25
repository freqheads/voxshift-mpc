from pathlib import Path
import contextlib,importlib.util,json,os,shutil,subprocess,sys,unittest
from dsp_lab.cpp import get_include,run_mpc_build
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import run_case
ROOT=Path('/private/tmp/voxshift-rolling-startup');OUT=Path('/private/tmp/voxshift-vst-link-ci-audit/corrected27-001')
CMAKE='/private/tmp/fatstack-memory-tools-venv/lib/python3.13/site-packages/cmake/data/bin/cmake'
OLD=Path('/private/tmp/voxshift-vst-link-ci-audit/build-studio-coherent')

def worker():
 spec=importlib.util.spec_from_file_location('voxshift_actual_corrected_host',ROOT/'tests/test_vst3_host.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.BUNDLE=OLD/'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
 module.NATIVE=OUT/'native-project/build/native/voxshift.dylib'
 assert module.BUNDLE.is_dir() and module.NATIVE.is_file()
 module.VST3Host.__unittest_skip__=False
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(module.VST3Host)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 write_json(OUT/'host-command-result.json',{'success':result.wasSuccessful(),'tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':result.skipped,'summary':str(module.VST3Host.destination/'summary.json')})
 return 0 if result.wasSuccessful() and not result.skipped and result.testsRun==6 else 1

def main():
 if '--worker' in sys.argv:return worker()
 OUT.mkdir(exist_ok=False)
 record={'schema':'voxshift-corrected-host27-validation-v1','status':'started','scope':'Current off-plan consumer source with immutable shared27; prospective shared28 final-head validation remains separate.','toolchain':toolchain(),'current_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source14':{p.name:sha256(p) for p in sorted((ROOT/'plugins/VoxShift/src').iterdir()) if p.is_file()},'test_sha256':sha256(ROOT/'tests/test_vst3_host.py'),'commands':[]}
 assert record['toolchain']['source_commit']=='000e7576c145216fbe9337f85f4b565112726754'
 write_json(OUT/'receipt.json',record)
 project=OUT/'native-project';project.mkdir();shutil.copytree(ROOT/'plugins/VoxShift/src',project/'src');shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json',project/'plugin.json')
 log=OUT/'native-build.log'
 with log.open('w') as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
  code=run_mpc_build(ROOT,[str(project),'--target','native','--toolchain','gcc','--native-toolchain','system','--no-presets','--no-ui','--no-validate','--verbose'],extra_flags=['-DVOXSHIFT_STUDIO_RENDERER=1','-DVOXSHIFT_GUIDED_STEREO_RENDERER=0'])
 record['commands'].append({'kind':'native-sdk-build','returncode':code,'log':str(log),'sha256':sha256(log)});write_json(OUT/'receipt.json',record)
 if code:return code
 for name,cmd,timeout in [('desktop-rebuild',[CMAKE,'--build',str(OLD),'--config','Release','--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2'],240),('adapter-test',[str(Path(CMAKE).with_name('ctest')),'--test-dir',str(OLD),'--output-on-failure'],180),('actual-host',[sys.executable,str(Path(__file__)),'--worker'],300)]:
  log=OUT/(name+'.log')
  with log.open('w') as f:r=run_case(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=timeout,env=os.environ.copy())
  record['commands'].append({'kind':name,'argv':cmd,'returncode':r.returncode,'log':str(log),'sha256':sha256(log)});write_json(OUT/'receipt.json',record)
  if r.returncode:record['status']='failed-retained';write_json(OUT/'receipt.json',record);return r.returncode
 record['status']='passed-shared27-only';record['binaries']={str(p):sha256(p) for p in [project/'build/native/voxshift.dylib',OLD/'VoxShift_artefacts/Release/VST3/VoxShift.vst3/Contents/MacOS/VoxShift']};write_json(OUT/'receipt.json',record);print(json.dumps({'status':record['status'],'receipt':str(OUT/'receipt.json')}));return 0
if __name__=='__main__':raise SystemExit(main())
