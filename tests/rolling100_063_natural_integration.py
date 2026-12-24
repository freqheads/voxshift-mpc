"""Prospective actual-engine source-envelope integration and inactive preservation."""
from __future__ import annotations
import argparse,json,os,platform,shutil,subprocess,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256,toolchain,write_json

ROOT=Path(__file__).resolve().parents[1]
PIN='c9708385e89e8054c9dfe0c6010d3214826f5036'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--before',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    source=out/'source';shutil.copytree(ROOT/'plugins/VoxShift/src',source)
    names=['rolling100_063_natural_capture_probe.cpp','rolling100_063_envelope_probe.cpp','rolling100_063_legacy_probe.cpp']
    for name in names:shutil.copy2(ROOT/'tests'/name,out/name)
    shutil.copy2(__file__,out/Path(__file__).name)
    package=toolchain()
    if package.get('editable_install') or package.get('source_commit')!=PIN:raise RuntimeError('Immutable c970 required')
    flags=['-std=c++17','-O2','-fvisibility=hidden','-fvisibility-inlines-hidden','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-pedantic']
    if platform.system()=='Darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip());flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    compiler=os.environ.get('CXX','c++');include=get_include()
    frozen={p.name:sha256(p) for p in source.glob('*.h')}
    report={'schema':'voxshift-rolling100-natural-integration-v1','status':'frozen-before-builds',
      'objective':'Opt-in natural log interpolation of measured significant source lines; preserve existing profiles exactly and test actual allocation-free capture/target generation.',
      'limits':['Synthetic actual engine only; no vocal/native/VST3/CPU/hardware/listening or production promotion.','Gap policy linearly fills missing significant-source harmonic positions before fitting a uniform natural spline; it is not the nonuniform spline studied057 for arbitrary gaps.','Engine memory grows; zero audio queue does not imply correct transformed feature timing.'],
      'prospective_gates':{'legacy':'Exact unfitted output/stems and49 original observations,5rates×7profiles including060preference, automation/reset/tails/FPoff+fast.','capture_cases_per_fp':80,'all_cpp_new_delete_callback_counts':0,'spline_vs_independent_scipy_log_absolute_error_max':2e-12,'exact_source_knots':True,'stereo_fault_rejection_reset_and_alias':'Existing046contracts plus new profile.'},
      'source_sha256':frozen,'before_sha256':{p.name:sha256(p) for p in a.before.glob('*.h')},'probe_sha256':{name:sha256(out/name) for name in names},
      'runner_sha256':sha256(Path(__file__)),'dsp_lab':package,'compiler':subprocess.check_output([compiler,'--version'],text=True),'runs':{}}
    def save():write_json(out/'summary.json',report)
    save()
    for fp in ['off','fast']:
        entry={'builds':[]};report['runs'][fp]=entry;save()
        for kind,headers,probe in [('before',a.before,names[2]),('after',source,names[2]),('capture',source,names[0]),('envelope',source,names[1])]:
            binary=out/(kind+'-'+fp)
            cmd=[compiler,*flags,'-ffp-contract='+fp,'-I'+str(include),'-I'+str(headers),str(out/probe),'-o',str(binary)]
            b=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            log={'kind':kind,'command':cmd,'returncode':b.returncode,'stdout':b.stdout,'stderr':b.stderr};entry['builds'].append(log);save()
            if b.returncode:raise RuntimeError(b.stderr)
            log['binary_sha256']=sha256(binary)
            if kind in ['before','after']:
                raw=out/(kind+'-'+fp+'.bin')
                with raw.open('wb') as f:r=subprocess.run([str(binary)],stdout=f,stderr=subprocess.PIPE,timeout=240)
                if r.returncode:raise RuntimeError(r.stderr)
                entry[kind]={'sha256':sha256(raw),'bytes':raw.stat().st_size}
            else:
                r=subprocess.run([str(binary)],capture_output=True,text=True,timeout=120)
                value=json.loads(r.stdout);write_json(out/(kind+'-'+fp+'.json'),value)
                entry[kind]={'returncode':r.returncode,'stderr':r.stderr,'result':value}
                if kind=='envelope':
                    errors=[]
                    for row in value['cases']:
                        magnitudes=np.asarray(row['source_magnitudes']);indices=np.flatnonzero(magnitudes>=row['floor'])+1
                        uniform=np.arange(indices[0],indices[-1]+1);logs=np.interp(uniform,indices,np.log(magnitudes[indices-1]))
                        q=np.asarray(row['queries']);x=np.clip(q[:,0],uniform[0],uniform[-1])
                        expected=np.full(len(x),logs[0]) if len(logs)==1 else CubicSpline(uniform,logs,bc_type='natural')(x)
                        errors.append(float(np.max(np.abs(q[:,1]-expected))))
                    entry['spline_scipy_max_log_error']=max(errors)
            save()
        entry['legacy_exact']=entry['before']==entry['after']
        entry['passed']=entry['legacy_exact'] and entry['capture']['returncode']==0 and entry['capture']['result']['passed'] and entry['capture']['result']['cases']==80 and entry['envelope']['returncode']==0 and entry['envelope']['result']['passed'] and entry['spline_scipy_max_log_error']<=2e-12;save()
    report['frozen_source_unchanged']=frozen=={p.name:sha256(p) for p in source.glob('*.h')}
    report['status']='passed' if report['frozen_source_unchanged'] and all(r['passed'] for r in report['runs'].values()) else 'failed';save()
    print(json.dumps({'status':report['status'],'summary':str(out/'summary.json'),'runs':{k:{'passed':v['passed'],'legacy_exact':v['legacy_exact'],'scipy_error':v['spline_scipy_max_log_error'],'engine_bytes':v['capture']['result']['engine_bytes']} for k,v in report['runs'].items()}},indent=2))
    return 0 if report['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
