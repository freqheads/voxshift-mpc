"""VoxShift36 native lifecycle/output comparison using frozen35 fixtures."""
from pathlib import Path
import importlib.util,json,subprocess,time,sys
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256,write_json,toolchain
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.pitch import yin_f0
from dsp_lab.workspace import audio_workspace
ROOT=Path('/private/tmp/voxshift-budget36');OLD=Path('/private/tmp/voxshift-practical35-recovery')
def module(path):
    s=importlib.util.spec_from_file_location('voxshift36_existing_fixture',path);v=importlib.util.module_from_spec(s);s.loader.exec_module(v);return v
def main():
    plan=json.loads((OLD/'plan35-f391.json').read_text());factory=module(OLD/'practical35.py')
    old=Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/build/native/voxshift.dylib')
    roles=tuple(sys.argv[1:])or('zero','aligned','nominal')
    assert len(roles)==3 and all(x.removesuffix('-final')in('zero','aligned','nominal')for x in roles)
    libraries={'baseline34':old,**{role:ROOT/'projects'/role/'build/native/voxshift.dylib' for role in roles}}
    out=ROOT/('native36-final'if sys.argv[1:]else'native36');out.mkdir(exist_ok=False)
    record={'schema':'voxshift36-native-lifecycle-output-v1','status':'running','started_unix':time.time(),'cases':[],
      'libraries':{k:{'path':str(v),'sha256':sha256(v)}for k,v in libraries.items()},'fixture_plan_sha256':sha256(OLD/'plan35-f391.json'),
      'fixture_source_sha256':sha256(OLD/'practical35.py'),'tools':toolchain(),
      'policy':{'rate':44100,'block':128,'paced':False,'elapsed_idle_waits':False,'all_frames_compared':True,'fitting':'none',
        'zero_gate':'complete output bytes exact to SDK34 baseline','grid_objective':'exploratory changed cadence; report unfitted residuals and independent final F0, no preservation/pass inferred',
        'pitch_limit_cents':25.,'pitch_observer_seconds':.5,'normalization_floor':1.e-5,'level_floor':1.e-12},
      'scope':'Mac unpaced output/lifecycle diagnostic only; no CPU/device/listening/default qualification.'}
    write_json(out/'summary.json',record);scratch_path=None
    with audio_workspace() as scratch:
      scratch_path=scratch;probe=scratch/'lifecycle35-native'
      record['temporary_workspace']=str(scratch)
      command=['/private/tmp/voxshift-interleave30-published-env/bin/c++','-std=c++17','-O2','-I'+str(ROOT/'dsp-lab/src/dsp_lab/include'),str(OLD/'lifecycle35_probe.cpp'),'-o',str(probe)]
      ran=subprocess.run(command,capture_output=True,text=True,timeout=120)
      record['probe_build']={'argv':command,'returncode':ran.returncode,'stdout':ran.stdout,'stderr':ran.stderr}
      write_json(out/'summary.json',record);assert ran.returncode==0
      for case in plan['cases']:
        with audio_workspace() as case_scratch:
          data=factory.source(case);assert factory.digest(data)==case['generated_input_sha256'];reference=None;control_reference=fp_reference=None
          for role,library in libraries.items():
            metadata=out/(case['id']+'-'+role+'.metadata.json')
            argv=[str(probe),str(library),'44100','128',str(metadata),str(case['pitch']),str(case['formant']),case['kind'],str(case['event_callback']),str(case['end_callback']),str(case['nominal_elapsed_idle_seconds']),'0','0']
            output=render_float32(argv,data,timeout=125);meta=json.loads(metadata.read_text())
            assert meta['status']=='completed' and len(output)==case['frames'] and np.isfinite(output).all() and meta['latency_samples']==0
            row={'case':case['id'],'role':role,'argv':argv,'output_sha256':factory.digest(output),'metadata_sha256':sha256(metadata),'frames':len(output),
                 'controls':meta['controls'],'FP':meta['fp_environment'],'latency_samples':meta['latency_samples'],'finite':True}
            if reference is None:reference=output;row['baseline']=True;control_reference=meta['controls'];fp_reference=meta['fp_environment']
            else:
              assert meta['controls']==control_reference and meta['fp_environment']==fp_reference
              row['complete_bytes_exact']=output.astype('<f4').tobytes()==reference.astype('<f4').tobytes()
              row['unfitted_residuals']=windowed_residual_metrics(reference,output,supports=[(0,len(output))],normalization_floor=1.e-5,level_floor=1.e-12)
              if role.startswith('zero'):assert row['complete_bytes_exact'],'Exact-zero optimization changed complete output'
            expected=case['hz']*2.**(case['pitch']/12.)
            observations=[]
            for ch in (0,1):
              p=yin_f0(output,44100,fmin=20.,fmax=3000.,threshold=.15,rms_floor=1.e-6,start_frame=len(output)-22050,stop_frame=len(output),channel=ch)
              hz=p.get('frequency_hz');error=float(1200.*np.log2(hz/expected))if p['voiced'] and hz and hz>0 else None
              observations.append({'frequency_hz':hz,'reason':p['reason'],'voiced':p['voiced'],'error_cents':error,'passed':bool(error is not None and abs(error)<=25.)})
            row['pitch_observations']=observations
            record['cases'].append(row);write_json(out/'summary.json',record)
            if role!='baseline34':del output
          del data,reference
      record['status']='complete_all15cases_four_roles_no_grid_admission'
    record.update(ended_unix=time.time(),audio_workspaces_removed=not scratch_path.exists())
    assert all(sha256(v)==record['libraries'][k]['sha256']for k,v in libraries.items())
    write_json(out/'summary.json',record);print(out/'summary.json')
if __name__=='__main__':
    try:main()
    except BaseException as error:
      p=ROOT/('native36-final'if sys.argv[1:]else'native36')/'summary.json'
      if p.exists():
        v=json.loads(p.read_text());v.update(status='failed_retained_no_retry',error=repr(error),ended_unix=time.time())
        if v.get('temporary_workspace'):v['audio_workspaces_removed']=not Path(v['temporary_workspace']).exists()
        write_json(p,v)
      raise
