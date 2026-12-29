"""Freeze and test the actual opt-in RealtimeEngine without host/private audio."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import toolchain

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1] / 'plugins/VoxShift/src')
    args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    frozen=out/'frozen';frozen.mkdir()
    sources={}
    for header in args.source.glob('*.h'):
        shutil.copy2(header,frozen/header.name);sources[str(header)]=digest(header)
    source=Path(__file__).with_name('rolling100_037_adaptive_probe.cpp');shutil.copy2(source,out/source.name)
    policy=Path(__file__).with_name('adaptive_upper_boundary_checks.h')
    shutil.copy2(policy,out/policy.name);sources[str(policy)]=digest(policy)
    shutil.copy2(Path(__file__),out/Path(__file__).name)
    include=get_include();package=toolchain()
    if package.get('editable_install') or len(package.get('source_commit',''))!=40:
        raise RuntimeError('Immutable DSP Lab install required')
    compiler=os.environ.get('CXX','c++')
    flags=['-std=c++17','-O2','-Wall','-Wextra','-pedantic']
    if platform.system()=='Darwin':
        sdk=Path(subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
        flags+=['-isystem',str(sdk/'usr/include/c++/v1')]
    report={'schema':'voxshift-rolling100-037-actual-engine-v1',
        'objective':'Functional integration only: explicit provisional policy, full-range fallback, filtered stereo analysis reference, evidence ages, allocations and queue0.',
        'limits':['Synthetic known excitation only; no private vocals, host, hardware, listening, CPU timing, universal octave certainty, or production qualification.',
            'Wrong estimates on weak fundamental/dominant harmonic fixtures are retained without tolerance relaxation.',
            'DC startup can select the DC channel during its high-pass transient; the terminal settled channel is checked after decay and hold.',
            'The bounded eight transient is a containment check. Absence of pitch/model acquisition is retained without inferring its cause.'],
        'pitch_error_measurement':'The engine smoothed sourceHz state is compared to declared synthetic generator fundamental; truth is never input to the engine.',
        'source_sha256':sources,'probe_sha256':digest(source),'runner_sha256':digest(Path(__file__)),
        'dsp_lab':package,'python':sys.executable,'include':str(include),
        'compiler':subprocess.check_output([compiler,'--version'],text=True),'runs':{}}
    def save(): (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    for mode in ['off','fast']:
        binary=out/('engine-adaptive-'+mode)
        command=[compiler,*flags,'-ffp-contract='+mode,'-I'+str(include),'-I'+str(frozen),str(out/source.name),'-o',str(binary)]
        built=subprocess.run(command,capture_output=True,text=True,timeout=60)
        entry={'build':{'argv':command,'returncode':built.returncode,'stdout':built.stdout,'stderr':built.stderr}}
        report['runs'][mode]=entry;save()
        if built.returncode: raise RuntimeError(built.stderr)
        entry['build']['binary_sha256']=digest(binary)
        result=subprocess.run([str(binary)],capture_output=True,text=True,timeout=120)
        entry['run']={'returncode':result.returncode,'stderr':result.stderr,'result':json.loads(result.stdout)}
        (out/('result-'+mode+'.json')).write_text(result.stdout)
        cases={c['name']:c for c in entry['run']['result']['cases']}
        checks={**entry['run']['result']['contracts']}
        for hz in [800,1000]:
            legacy=cases[f'legacy-{hz}'];early=cases[f'provisional-{hz}'];confirmed=cases[f'confirmed-only-{hz}']
            checks[f'earlier_supported_model_{hz}']=0<early['first_correct_model_sample']<legacy['first_correct_model_sample']
            checks[f'provisional_explicit_{hz}']=early['first_provisional_model_sample']>0 and confirmed['first_provisional_model_sample']==0 and confirmed['first_confirmed_model_sample']>0
        for rate in (44100,88200):
            c=cases[f'upper-boundary-{rate}-confirmed-only']
            population=c['upper_boundary_publications']
            checks[f'upper_boundary_{rate}_nonvacuous']=population['eligible_publications']>0 and c['first_confirmed_model_sample']>0 and c['first_provisional_model_sample']==0
            for stream,values in population['streams'].items():
                checks[f'upper_boundary_{rate}_{stream}_publications']=(values['valid_publications']>0
                    and values['invalid_available_publications']==0
                    and values['valid_publications']+values['unavailable_publications']+values['invalid_available_publications']==population['eligible_publications']
                    and values['maximum_absolute_error_cents']<5.)
        low=cases['provisional-65']
        checks['low65_steady_after_window_floor']=low['pitch_window']>=739 and abs(low['last_error_cents'])<20 and low['first_correct_model_sample']>0
        checks['antiphase_mid_unmodelled']=cases['antiphase-mid']['model_samples']==0
        for stereo in ['antiphase','left-only','right-only']:
            c=cases[stereo+'-stable']
            checks[stereo+'_transforms']=c['model_samples']>0 and c['periodic_rms_last_half']>1e-4 and c['output_minus_input_rms_last_half']>1e-4 and abs(c['last_error_cents'])<20
        for contaminant in ['dc','offband']:
            c=cases['dominant-'+contaminant+'-right-stable']
            checks[contaminant+'_filtered_before_selection']=c['final_reference_channel']==1 and c['reference_left_samples']>0 and abs(c['last_error_cents'])<20 and c['reference_invalid_frames']==0
        weak=cases['weak-fundamental-dominant-fourth']
        checks['known_weak_fundamental_limit_retained']=weak['wrong_selected_samples']>0 and weak['wrong_confirmed_samples']>0 and weak['ambiguous_samples']>0 and weak['lower_fundamental_unexcluded_samples']>0
        checks['pitch_evidence_distinct_from_model_support']=all(c['pitch_and_source_support_distinct_samples']>0 for c in cases.values() if c['adaptive'] and c['confirmed_samples']>0)
        transient=cases['bounded-eight-transient']
        checks['bounded_eight_transient_no_reference_rejection']=transient['reference_invalid_frames']==0 and transient['finite']
        entry['checks']=checks;entry['passed']=result.returncode==0 and all(checks.values());save()
    report['live_source_changed_during_run']={str(path):digest(path)!=old for path,old in ((Path(k),v) for k,v in sources.items())}
    report['frozen_source_sha256']={str(path):digest(path) for path in frozen.glob('*.h')}
    report['passed']=all(run['passed'] for run in report['runs'].values());save()
    print(json.dumps({'passed':report['passed'],'summary':str(out/'summary.json'),
        'failed_checks':{mode:[k for k,v in run['checks'].items() if not v] for mode,run in report['runs'].items()}},indent=2))
    return 0 if report['passed'] else 1
if __name__=='__main__': raise SystemExit(main())
