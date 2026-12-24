"""Freeze actual engine code first; qualify plugin-specific source-C1 transport."""
from __future__ import annotations
import argparse, hashlib, json, os, platform, shutil, subprocess, sys
from pathlib import Path
from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1]/'plugins/VoxShift/src')
    p.add_argument('--before',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    frozen=out/'frozen';shutil.copytree(a.source,frozen)
    probes=['rolling100_040_residual_probe.cpp','rolling100_040_legacy_probe.cpp']
    for name in probes:shutil.copy2(Path(__file__).with_name(name),out/name)
    shutil.copy2(__file__,out/Path(__file__).name)
    package=toolchain()
    if package.get('editable_install') or package.get('source_commit')!='efad9cf9ab572b5a75f5a61f5e653a7e1c720c61':raise RuntimeError('Immutable efad pin required')
    include=get_include();compiler=os.environ.get('CXX','c++')
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic']
    if platform.system()=='Darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip());flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    report={'schema':'voxshift-rolling100-040-actual-engine-v1','status':'running',
      'objective':'Opt-in actual source-C1 residual phase integration; exact inactive/legacy preservation and controlled functional phase/continuity witnesses.',
      'limits':['Synthetic actual-engine tests and controlled test-only tracker/capture faults; no private audio, host/native wrapper, hardware, listening or CPU timing.',
        'Source C1 is a delayed finite-cycle model measurement, not proof of true instantaneous F0 or absence of hidden phase turns.',
        '20ms gap/.25-cycle observed bound cannot establish the required true residual bound including estimation uncertainty.',
        'Per-sample time-mean S approximates the residual integral for simultaneous S/beta-dot changes; no exact within-capture motion claim.',
        'Existing source/target linear blends are tested on this cohort only; no universal audible-continuity guarantee.'],
      'prospective_gates':{'legacy':'Exact unfitted bytes of output, ten stems and all 49 preexisting observations, five rates, six legacy/default/locked/adaptive profiles, automation/reset/tail, FP off/fast',
        'phase_witness_endpoint_error_cycles_max':2e-8,'vibrato_active_phase_model_error_cycles_max':.012,
        'synthetic_active_output_step_absolute_max':.06,'rapid_P_constant_beta_kappa_abs_max':2e-10,
        'interval_mean_error':0.,'cpp_allocation_deallocation_calls':0},
      'dsp_lab':package,'python':sys.executable,'include':str(include),
      'source_sha256':{p.name:sha(p) for p in frozen.glob('*.h')},
      'before_sha256':{p.name:sha(p) for p in a.before.glob('*.h')},
      'test_sha256':{p.name:sha(p) for p in out.glob('*.cpp')},'runner_sha256':sha(Path(__file__)),
      'compiler_version':subprocess.check_output([compiler,'--version'],text=True),'runs':{}}
    def save(): (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    for fp in ['off','fast']:
        entry={'builds':[]};report['runs'][fp]=entry;save()
        for name,source,probe in [('actual',frozen,probes[0]),('legacy-before',a.before,probes[1]),('legacy-after',frozen,probes[1])]:
            binary=out/(name+'-'+fp);cmd=[compiler,*flags,'-ffp-contract='+fp,'-I'+str(include),'-I'+str(source),str(out/probe),'-o',str(binary)]
            built=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
            info={'name':name,'argv':cmd,'returncode':built.returncode,'stdout':built.stdout,'stderr':built.stderr};entry['builds'].append(info);save()
            if built.returncode:raise RuntimeError(built.stderr)
            info['binary_sha256']=sha(binary)
            if name=='actual':
                result=subprocess.run([str(binary)],capture_output=True,text=True,timeout=180)
                entry['actual']={'returncode':result.returncode,'stderr':result.stderr,'result':json.loads(result.stdout)}
                (out/('actual-'+fp+'.json')).write_text(result.stdout)
            else:
                stream=out/(name+'-'+fp+'.bin')
                with stream.open('wb') as f:result=subprocess.run([str(binary)],stdout=f,stderr=subprocess.PIPE,timeout=180)
                entry[name]={'returncode':result.returncode,'stderr':result.stderr.decode(),'stream_sha256':sha(stream),'stream_bytes':stream.stat().st_size}
            save()
        entry['legacy_bitwise_equal']=entry['legacy-before']['stream_sha256']==entry['legacy-after']['stream_sha256']
        entry['functional_passed']=entry['actual']['result']['functional_passed'] and entry['legacy_bitwise_equal']
        entry['failed_quality_cases']={c['name']:[gate for gate in ['output_step_gate','vibrato_phase_gate'] if not c[gate]] for c in entry['actual']['result']['cases'] if not c['output_step_gate'] or not c['vibrato_phase_gate']}
        entry['passed']=entry['actual']['returncode']==0 and entry['actual']['result']['passed'] and entry['legacy_bitwise_equal'];save()
    report['live_source_changes']={p.name:sha(p)!=report['source_sha256'].get(p.name) for p in a.source.glob('*.h')}
    report['frozen_sources_unchanged']=report['source_sha256']=={p.name:sha(p) for p in frozen.glob('*.h')}
    report['functional_status']='passed' if all(v['functional_passed'] for v in report['runs'].values()) and report['frozen_sources_unchanged'] else 'failed'
    report['status']='passed' if all(v['passed'] for v in report['runs'].values()) and report['frozen_sources_unchanged'] else 'failed';save()
    print(json.dumps({'status':report['status'],'summary':str(out/'summary.json'),
      'runs':{k:{'passed':v['passed'],'legacy_bitwise_equal':v['legacy_bitwise_equal'],'actual_passed':v['actual']['result']['passed']} for k,v in report['runs'].items()}},indent=2))
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
