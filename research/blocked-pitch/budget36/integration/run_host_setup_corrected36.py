"""One environment-only correction after the retained GUI-registration abort."""
from pathlib import Path
import json
import os
import sys

sys.dont_write_bytecode=True
from dsp_lab.provenance import sha256,bundle_hashes,toolchain,write_json
from dsp_lab.workspace import run_case

ROOT=Path('/private/tmp/voxshift-budget36/integration36')
def ident(path):return {'path':str(path),'sha256':sha256(path)}
def main():
    assert Path(sys.prefix).resolve()==Path('/private/tmp/voxshift-blocked34-format-env')
    first=ROOT/'history/host-attempt1-gui-registration-abort'
    assert (first/'diagnosis.json').is_file()and(first/'actual-host-result.json').is_file()
    built=json.loads((ROOT/'desktop-build.json').read_text());sdk=json.loads((ROOT/'sdk-build.json').read_text())
    native=ROOT/'build/native/voxshift.dylib';bundle=ROOT/'desktop-artifacts/VoxShift.vst3'
    assert sha256(native)==sdk['artifacts']['build/native/voxshift.dylib']['sha256']and bundle_hashes(bundle)==built['artifacts']['vst3_files']
    partial=json.loads((first/'actual-host-result.json').read_text());assert ident(ROOT/'host_worker36.py')==partial['driver']
    args=[sys.executable,'-B',str(ROOT/'host_worker36.py')]
    record={'schema':'voxshift-budget36-same-host-environment-correction-v1','status':'running','attempt':2,
        'first_attempt_diagnosis':ident(first/'diagnosis.json'),'first_attempt_processes':ident(first/'desktop-test-processes.json'),
        'same_host_worker':partial['driver'],'actual_requested_argv':args,'setup_change':'exec_command require_escalated: same local editor host may register with macOS application services outside sandbox',
        'unchanged':['plugin binaries and bundle manifest','six test methods','seeds/rates/blocks/controls','exact assertions and thresholds','old capture tools','published compiled runtime'],
        'compiled_runtime':sdk['runtime'],'capture_tools':toolchain(),'no_adapter_rerun':True}
    path=ROOT/'host-setup-correction.json';assert not path.exists();write_json(path,record)
    try:
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PIP_NO_INDEX='1');env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
        result=run_case(args,env=env,capture_output=True,text=True,timeout=900)
        log=ROOT/'actual-host-setup-corrected.log';log.write_text(result.stdout+'\nSTDERR:\n'+result.stderr)
        record.update(actual_completed_argv=list(result.args),returncode=result.returncode,log=ident(log))
        if result.returncode:raise RuntimeError('Same frozen host failed after environment correction; no further retry')
        host=json.loads((ROOT/'actual-host-result.json').read_text())
        assert host['status']=='passed_same_six_unchanged_actual_host_methods'and host['tests_run']==6 and host['static_cases']==27
        assert sha256(native)==sdk['artifacts']['build/native/voxshift.dylib']['sha256']and bundle_hashes(bundle)==built['artifacts']['vst3_files']
        record.update(status='passed_same_frozen_host_after_gui_environment_correction',host_result=ident(ROOT/'actual-host-result.json'),artifacts_unchanged=True)
    except BaseException as error:record.update(status='failed_retained_no_further_retry',error=repr(error));raise
    finally:
        record['cleanup']='DSP Lab run_case removed the process workspace/TMPDIR; unchanged host wrapper removed source view/generated audio. First attempt remains immutable in history.'
        write_json(path,record)
    print(json.dumps({'status':record['status'],'returncode':record['returncode']}))

if __name__=='__main__':main()
