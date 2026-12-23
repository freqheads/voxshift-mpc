"""Finish only uncaptured Agent033 cases after external120s command ceiling.

This supplement freezes before capture; all original numeric gates are imported
unchanged from the frozen original driver. It also reduces the bypass witness
without modifying the engine or reclassifying the original failures.
"""
from __future__ import annotations
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.metrics import rms
from dsp_lab.workspace import audio_workspace

ROOT=Path(__file__).resolve().parents[1]
SELF=Path('tests/rolling100_033_complete.py')


def module(folder):
    path=folder/'sources/tests/rolling100_033_control_properties.py'
    spec=importlib.util.spec_from_file_location('agent033_frozen',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod


def tiny_inputs():
    sub=float(np.nextafter(np.float32(0),np.float32(1)))
    return {'one-subnormal':np.array([[sub,-sub]],np.float32),
            'two-subnormal':np.array([[.25,-.125],[sub,-sub]],np.float32),
            'one-quiet':np.array([[1e-20,-3e-25]],np.float32),
            'two-quiet':np.array([[.25,-.125],[1e-20,-3e-25]],np.float32)}


def prepare(folder):
    mod=module(folder);original=json.loads((folder/'freeze.json').read_text());report=json.loads((folder/'summary.json').read_text())
    assert len(report['captures'])==152 and report['captures'][-1]['id']=='case-151'
    assert report['captures'][-1]['rate']==192000 and report['captures'][-1]['fixture']=='nonlinear'
    previous=dict(report['captures'][-1]);assert previous['input_sha256']==previous['output_sha256']
    shutil.copyfile(ROOT/SELF,folder/'sources'/SELF)
    inputs=mod.fixtures(192000)
    plan=dict(schema='voxshift-agent033-completion-freeze-v1',original_freeze_sha256=sha256(folder/'freeze.json'),
        original_policy_sha256=sha256(folder/'policy.json'),driver_sha256=sha256(ROOT/SELF),
        previous_report_sha256=sha256(folder/'summary.json'),previous_captures=152,
        binary_sha256=sha256(folder/'control-probe'),dsp_lab=toolchain(),
        missing_cases=[dict(rate=192000,fixture='nonlinear-half',drive=0.,input_sha256=mod.digest(inputs['nonlinear-half'][0])),
            dict(rate=192000,fixture='nonlinear',drive=.8,input_sha256=mod.digest(inputs['nonlinear'][0])),
            dict(rate=192000,fixture='nonlinear-half',drive=.8,input_sha256=mod.digest(inputs['nonlinear-half'][0])),
            dict(rate=192000,fixture='dc',drive=1.,input_sha256=mod.digest(inputs['dc'][0]))],
        previous_full_drive0_output=previous,
        reconstruction='case151 actual output SHA256 equals its source SHA256 exactly; reconstruct those bytes from the already frozen source, without recapture.',
        tiny_controls=dict(mod.BASE,bypass=True,mode=1,drive=.65,gain=1.6,mix=.83),
        tiny_inputs={name:dict(sha256=mod.digest(audio),frames=len(audio)) for name,audio in tiny_inputs().items()},
        tiny_rates=mod.RATES,minimization='Test the same failing strict bypass invariant on two frames; remove the loud predecessor and test one frame. Retain both outcomes. No threshold/gate change.',
        interruption=dict(reason='External exec_command120s ceiling interrupted after152 successful captures and370 persisted scalar checks; only four missing captures will be run.',exit_code=124))
    shutil.copyfile(folder/'summary.json',folder/'attempt-002-interrupted-summary.json')
    write_json(folder/'completion-freeze.json',plan);print(folder/'completion-freeze.json',flush=True)


def run(folder):
    mod=module(folder);plan=json.loads((folder/'completion-freeze.json').read_text());original=json.loads((folder/'freeze.json').read_text())
    assert sha256(folder/'freeze.json')==plan['original_freeze_sha256']
    assert sha256(folder/'policy.json')==plan['original_policy_sha256']
    assert sha256(ROOT/SELF)==plan['driver_sha256']==sha256(folder/'sources'/SELF)
    assert sha256(folder/'summary.json')==plan['previous_report_sha256']
    assert sha256(folder/'control-probe')==plan['binary_sha256'] and toolchain()==plan['dsp_lab']
    for p,v in original['source_sha256'].items():assert sha256(folder/'sources'/p)==v and sha256(ROOT/p)==v
    for name,a in tiny_inputs().items():assert mod.digest(a)==plan['tiny_inputs'][name]['sha256']
    report=json.loads((folder/'summary.json').read_text());report['completion_freeze_sha256']=sha256(folder/'completion-freeze.json')
    def save():write_json(folder/'summary.json',report)
    def check(name,passed,**details):
        row=dict(name=name,passed=bool(passed),**details);report['checks'].append(row)
        if not passed:report['failures'].append(row)
        save()
    with audio_workspace() as scratch_name:
        scratch=Path(scratch_name)
        def capture(rate,fixture,source,c,case):
            accepted={k:(float(np.float32(v)) if k in ('pitch','formant','drive','mix','gain') else v) for k,v in c.items()}
            meta=scratch/(case+'.json')
            command=[folder/'control-probe',rate,*[accepted[k] for k in ('pitch','formant','drive','mix','gain')],int(c['bypass']),c['mode'],int(c['link']),37,meta,1]
            output=render_float32(command,source);metadata=json.loads(meta.read_text())
            row=dict(id=case,rate=rate,fixture=fixture,input_sha256=mod.digest(source),output_sha256=mod.digest(output),metadata=metadata)
            write_json(folder/'captures'/(case+'.json'),row)
            return output,row
        values={};c=dict(mod.BASE,pitch=0.,formant=0.,drive=0.,mix=1.,gain=1.)
        for item in plan['missing_cases']:
            rate=item['rate'];name=item['fixture'];source=mod.fixtures(rate)[name][0];assert mod.digest(source)==item['input_sha256']
            output,row=capture(rate,name,source,dict(c,drive=item['drive']),'case-'+str(len(report['captures'])).zfill(3))
            report['captures'].append(row);metadata=row['metadata']
            check(row['id']+'-noalloc-zeroqueue',metadata['latency_samples']==0 and all(metadata[x]==0 for x in ('tick_cpp_allocations','tick_cpp_deallocations','reset_cpp_allocations','reset_cpp_deallocations','nonfinite_output_frames')),case=row['id'])
            check(row['id']+'-ordinary-diagnostics',all(metadata[x]==0 for x in ('maximum_model_failures','maximum_filter_failures','maximum_future_reads','maximum_stale_reads')),case=row['id'])
            values[(name,item['drive'])]=(output,row)
        rate=192000;full=mod.fixtures(rate)['nonlinear'][0];half,half_row=values[('nonlinear-half',0.)]
        expected=2*half.astype(np.float64);error=abs(full.astype(np.float64)-expected)
        bound=2*mod.ulp32(half)+mod.ulp32(full)+16*np.finfo(np.float64).eps*(abs(full.astype(np.float64))+2*abs(half.astype(np.float64)))+float(np.nextafter(np.float32(0),np.float32(1)))
        check('drive0-input-scaling-control',np.all(error<=bound),rate=rate,fixture='nonlinear',case='case-151',half_case=half_row['id'],max_absolute_error=float(error.max()),max_declared_bound=float(bound.max()),prior_output_reconstructed_from_equal_input_output_sha256=True)
        full,full_row=values[('nonlinear',.8)];half,half_row=values[('nonlinear-half',.8)];markers=mod.fixtures(rate)['nonlinear'][1]
        error=full.astype(np.float64)-2*half.astype(np.float64);body=error[markers['body_start']:markers['body_stop']]
        peak=float(abs(body).max());error_rms=float(rms(body))
        check('drive-adds-nonlinearity',peak>1e-4 and error_rms>1e-5,rate=rate,peak_scaling_residual=peak,rms_scaling_residual=error_rms,full_case=full_row['id'],half_case=half_row['id'])
        dc,row=values[('dc',1.)];markers=mod.fixtures(rate)['dc'][1];last20=round(.02*rate)
        dc_peak=float(abs(dc[markers['body_stop']-last20:markers['body_stop']]).max());tail_peak=float(abs(dc[-last20:]).max());peak=float(abs(dc).max())
        check('drive-dc-tail-stability',dc_peak<=1e-6 and tail_peak<=1e-6 and peak<=4.,rate=rate,last20ms_dc_body_peak=dc_peak,last20ms_zero_tail_peak=tail_peak,whole_output_peak=peak,case=row['id'])
        report['minimal_bypass_witnesses']=[]
        for rate in plan['tiny_rates']:
            for name,source in tiny_inputs().items():
                case='minimal-'+str(rate)+'-'+name;output,row=capture(rate,name,source,plan['tiny_controls'],case)
                path=folder/'witnesses'/(case+'.json')
                write_json(path,dict(row,source_float_hex=[[float(x).hex() for x in frame] for frame in source],output_float_hex=[[float(x).hex() for x in frame] for frame in output],exact_bypass_dry=bool(np.array_equal(source,output)),max_absolute_error=float(abs(output.astype(np.float64)-source.astype(np.float64)).max()),completion_freeze_sha256=sha256(folder/'completion-freeze.json')))
                report['minimal_bypass_witnesses'].append(dict(rate=rate,input=name,frames=len(source),exact_bypass_dry=bool(np.array_equal(source,output)),witness=str(path)))
        report['sources_unchanged']=all(sha256(ROOT/p)==v and sha256(folder/'sources'/p)==v for p,v in original['source_sha256'].items())
        report['source_snapshot_unchanged']=all(sha256(folder/'sources'/p)==v for p,v in original['source_sha256'].items())
        report['status']='passed' if not report['failures'] and report['sources_unchanged'] else 'failed'
        report['passing_checks']=sum(row['passed'] for row in report['checks']);report['failing_checks']=len(report['failures'])
        report['successful_audio_retained']=False;report['failed_causal_witnesses_retained']=True
        report['infrastructure_interruptions']=['attempt-001-timeout.json','completion-freeze.json#interruption']
        save()
    print(folder/'summary.json',flush=True)
    return 0 if report['status']=='passed' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('command',choices=['prepare','run']);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();folder=args.output.resolve()
    if args.command=='prepare':prepare(folder);return 0
    return run(folder)

if __name__=='__main__':sys.exit(main())
