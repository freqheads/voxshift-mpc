"""Thin full56 runner extension for descriptive birth/transient diagnosis.

Reuses the executed clean56 build, Float host transport, source/dependency
proofs, capture validation, trace hashing and DSP Lab workspace cleanup. No
production mutation, fitting, changed thresholds or listening/key access.
"""
from pathlib import Path
import argparse, importlib.util, json, sys
import numpy as np
from dsp_lab.provenance import sha256, write_json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
BASE=HERE.parent/'production-released-entry56-vocals'
COMPLETED=OWN/'production-entry56-vocals-run02/result.json'
COMPLETED_SHA=''
LIVE=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
FIX='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def setup():
    m=load(BASE/'vocals56.py','transient57_existing_full56_runner')
    observer=load(HERE/'observer57.py','transient57_observer_extension')
    m.need(sha256(LIVE)==FIX,'Exact clean56 integrated live source required')
    m.need((HERE/'observer57.cpp').read_text()==observer.build((BASE/'observer56.cpp').read_text()),'Exact observer-only extension required')
    completed=json.loads(COMPLETED.read_text());old_plan=json.loads(Path(completed['plan']['path']).read_text())
    m.need(completed['status']=='full_current70_15_vocals_exact_invariants_and_raw_signals_complete'
        and completed['owned_workspace_removed'],'Completed current70/15 proof required')
    original_bindings=m.bindings;old_probe=m.PROBE;old_generator=m.GENERATOR
    # Frozen baseline source remains the counterfactual role; fixed is literal
    # integrated live2cd. This avoids changing any archived source or recipe.
    m.LIVE=Path(old_plan['source_snapshot'])
    m.PROBE=HERE/'observer57.cpp';m.GENERATOR=HERE/'observer57.py';m.__file__=str(Path(__file__).resolve())
    def bindings():
        m.need(sha256(LIVE)==FIX,'Live clean56 source changed')
        probe,generator=m.PROBE,m.GENERATOR
        try:
            m.PROBE,m.GENERATOR=old_probe,old_generator
            return original_bindings()
        finally:m.PROBE,m.GENERATOR=probe,generator
    m.bindings=bindings
    original_summary=m.summarize
    def summarize(trace,index,fixture):
        summary,birth,full,partial=original_summary(trace,index,fixture)
        path=Path(str(trace.filename)+'.transient57')
        m.need(path.stat().st_size==int(np.count_nonzero(birth))*len(observer.FIELDS)*8,'One literal sidecar row per accepted birth required')
        rows=np.fromfile(path,dtype='=f8').reshape(-1,len(observer.FIELDS));si={k:i for i,k in enumerate(observer.FIELDS)}
        m.need(np.isfinite(rows).all() and np.array_equal(rows[:,0],np.flatnonzero(birth)),'Sidecar birth clocks/finite fields required')
        c=lambda k:trace[:,index[k]]
        contexts=[];selected=set();entries=summary['entry_frames']
        for entry in entries:
            stop=min(len(trace),entry+882);window=dict(frame=entry,stop=stop,channels={})
            selected.update(int(f) for f in rows[(rows[:,0]>=entry)&(rows[:,0]<stop),0])
            for ch in ('l','r'):
                signals={}
                for k in ('dry','periodic','innovation','wet','model_gain'):
                    values=c(k+'_'+ch)[entry:stop];at=entry+int(np.argmax(np.abs(values)))
                    signals[k]=dict(peak=float(np.max(np.abs(values))),peak_frame=at)
                peak=signals['wet']['peak_frame'];last=np.searchsorted(rows[:,0],peak,side='right')-1
                fields=['frame','source_hz','voiced_weight','model_gain_'+ch,'periodic_'+ch,'innovation_'+ch,'wet_'+ch,'dry_'+ch,
                    'h56_read_in_model_'+ch,'h56_read_out_model_'+ch,'h56_read_new_source_'+ch,'h56_read_new_target_'+ch,
                    'h56_read_old_source_'+ch,'h56_read_old_target_'+ch,'h56_read_weight','h56_new_capture_sample','h56_new_id']
                signals['wet_peak_context']={k:float(trace[peak,index[k]]) for k in fields}
                signals['wet_peak_preceding_birth']=int(rows[last,0]) if last>=0 else None
                signals['wet_peak_offset_samples']=peak-entry
                window['channels'][ch]=signals
            contexts.append(window)
        for anchor in (17918,674066,674232):
            if anchor<len(trace):
                last=np.searchsorted(rows[:,0],anchor,side='right')-1
                if last>=0:selected.add(int(rows[last,0]))
        picked=rows[np.isin(rows[:,0],sorted(selected))]
        summary['transient57']=dict(sidecar_sha256=sha256(path),sidecar_bytes=path.stat().st_size,
            columns=observer.FIELDS,all_birth_records=len(rows),entry20ms=contexts,
            selected_entry_birth_rows=picked.tolist(),target_preinverse_coefficients_available=False,
            target_preinverse_reason='Target scratch is overwritten by inverse transform; no exact preinverse witness exists in an observer-only posttick snapshot',
            source_coefficients='Literal current model.spectrum after forward FFT, positive retained source harmonics energy/N^2; DC included, Nyquist/omitted bins excluded',
            slopes='Descriptive unweighted least-squares slope of absolute table values versus sample index, scaled by N; no correction or fit to audio')
        path.unlink()
        return summary,birth,full,partial
    m.summarize=summarize
    return m,completed,observer


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use-I-B')
    m,completed,observer=setup()
    if args.phase=='prepare':
        m.prepare(args);path=args.output/'plan.json';plan=json.loads(path.read_text())
        plan['bounds']['outer_seconds']=180
        plan['transient57']=dict(objective='Locate captured AM/crest growth versus gain/blend/residual timing; descriptive diagnosis only',
            completed56=m.identity(COMPLETED),observer56=m.identity(BASE/'observer56.cpp'),sidecar_fields=observer.FIELDS,
            birth_windows_samples=882,fixed_anchors=[17918,674066,674232],role='baseline and fixed unchanged from completed56; only fixed is current live2cd',
            unavailable=['preinverse target coefficients'],no_DSP_mutation=True,no_future_sample_read=True,
            claims_excluded=['CPU','listening','MPC','install','default','causal AM correction qualified'])
        write_json(path,plan);print(json.dumps(m.identity(path)));return
    plan=json.loads(args.plan.read_text())
    m.need(plan['transient57']['completed56']==m.identity(COMPLETED),'Exact completed56 result changed')
    m.execute(args)
    path=args.output/'result.json';result=json.loads(path.read_text());prior={c['id']:c for c in completed['cases']}
    gates=[]
    for case in result['cases']:
        for role in ('baseline','fixed'):
            actual=case['roles'][role];old=prior[case['id']]['roles'][role]
            fields=['complete_PCM_sha256','protected_hash','accepted_birth_mask','model_table_bytes','safety']
            gate=dict(case=case['id'],role=role,exact_completed56={k:actual[k]==old[k] for k in fields})
            gates.append(gate)
    result['transient57_completed56_invariants']=gates
    result['transient57_exact_completed56']=all(all(g['exact_completed56'].values()) for g in gates)
    write_json(path,result);m.need(result['transient57_exact_completed56'],'Observer changed completed56 behavior/protected state')


if __name__=='__main__':main()
