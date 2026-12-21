#!/usr/bin/env python3
"""SS220-informed C035-r2 common Drive law; source-only SDK derivation.

VoxShift owns these equations and model choice. The frozen C035-r1 helper
supplies periodic source synthesis and minimum-source snapshot composition;
DSP Lab and the existing SDK helper supply metrics/provenance/building.
No host, reference PCM, vendor binary or installed artifact is accessed.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
from pathlib import Path

from dsp_lab.provenance import write_json
try:
    from . import parameter100_drive_candidate as initial
except ImportError:
    import parameter100_drive_candidate as initial

native = initial.native
PARAMETERS = {'gain_db_per_drive_fraction':17.2, 'compensation_scale':4.5,
              'compensation_power':2.5, 'blend_power':.5,
              'tanh_fraction':1., 'bias_scale':-.12}
DEFINITION = {
    'candidate_id':'C035-r2', 'family_candidate_id':'C035',
    'algorithm':'own-source-tanh-Drive-with-measured-common-small-signal-dB-law',
    'status':'exploratory_source_candidate_not_selected_or_promoted',
    'parameters':PARAMETERS,
    'equations':['d=clamp(smoothed_Drive_percent/100,0,1)', 't=sqrt(d)',
        'G=10^(17.2*d/20)', 'r=1+(G-1)/d for d>0', 'c=1+4.5*d^2.5',
        'b=-0.12*t', 'k=c*r*cosh(b)^2', 's=(tanh(k*x+b)-tanh(b))/c',
        'inner=(1-t)*x+t*s', 'output=(1-t)*x+t*HP10Hz(inner)'],
    'small_signal_identity':'With HP unity, total derivative=1-d+d*r=G; exact discrete10Hz HP response is retained in predictions.',
    'Drive0':'Exact original path; explicit saturate return x and zero outer blend.',
    'neutral_gain':'Unchanged. The measured neutral approximately-2.7dB reference offset is a separate decision.',
    'fitted_scalar_controls':'Two common rounded compression constants C/q;17.2dB gain law fixed from actualSS220, sqrt blend and negative0.12bias fixed.',
    'unchanged':'Frozen baseline STFT, all other knobs, smoothing, blocker coefficient, ABI/state/presets/manifest.',
    'limits':'No native render/listening/alias/CPU/dynamics/natural-input qualification or sonic-identity claim.',
}


def periodic_prediction(drive_percent,input_peak_dbfs,*,parameters=None):
    """Use frozen analytic synthesis for the common SS220-informed law.

    Inputs/returned metrics have the C035-r1 periodic_prediction contract.
    Parameters are common source-law controls, never input-level coefficients.
    No captured PCM is read. d=0 delegates to the exact neutral prediction.
    """
    params=copy.deepcopy(PARAMETERS if parameters is None else parameters)
    if set(params)!=set(PARAMETERS) or any(not math.isfinite(float(v)) for v in params.values()):
        raise ValueError('Complete finite common Drive-law parameters required')
    drive=float(drive_percent)
    if not math.isfinite(drive) or not 0<=drive<=100:
        raise ValueError('Drive0..100 required')
    if (params['gain_db_per_drive_fraction']<0 or params['compensation_scale']<0
            or min(params['compensation_power'],params['blend_power'])<=0
            or not 0<=params['tanh_fraction']<=1):
        raise ValueError('Valid gain, compensation, blend powers/fraction required')
    d=drive/100;t=d**params['blend_power'];bias=params['bias_scale']*t
    gain=10**(params['gain_db_per_drive_fraction']*d/20)
    slope=1+(gain-1)/(t*t) if d else 1.
    compensation=1+params['compensation_scale']*d**params['compensation_power']
    fraction=params['tanh_fraction']
    shape_slope=(1-fraction)/(1+abs(bias))**2+fraction/math.cosh(bias)**2
    pre_gain=compensation*slope/shape_slope
    derived={'pre_gain_scale':(pre_gain-1)/d if d else 0.,'pre_gain_power':1.,
        'compensation_scale':params['compensation_scale'],'compensation_power':params['compensation_power'],
        'blend_power':params['blend_power'],'tanh_fraction':fraction,'bias_scale':params['bias_scale']}
    result=initial.periodic_prediction(drive,input_peak_dbfs,parameters=derived)
    result['common_small_signal_gain_db']=params['gain_db_per_drive_fraction']*d
    result['source_law']='C035-r2-common-SS220-small-signal-law'
    return result


def patch_header(source):
    old='''    static float saturate(float x,float amount){
        float bias=0.12f*amount,v=x*(1+amount*24)+bias;
        float clipped=(v/(1+std::fabs(v))-bias/(1+bias))/(1+amount*2);
        return x+(clipped-x)*amount;
    }'''
    new='''    static float driveBlend(float amount){return std::sqrt(bound(amount,0.f,1.f));}
    static float saturate(float x,float amount){
        const float d=bound(amount,0.f,1.f);
        if(d==0.f)return x;
        const float blend=driveBlend(d),gain=std::pow(10.f,17.2f*d/20.f);
        const float slope=1.f+(gain-1.f)/d;
        const float compensation=1.f+4.5f*std::pow(d,2.5f),bias=-0.12f*blend;
        const float coshBias=std::cosh(bias),preGain=compensation*slope*coshBias*coshBias;
        const float clipped=(std::tanh(x*preGain+bias)-std::tanh(bias))/compensation;
        return x+(clipped-x)*blend;
    }'''
    source=native.replace_once(source,old,new)
    return native.replace_once(source,'wet+=(dc-wet)*drive_;','wet+=(dc-wet)*driveBlend(drive_);')


def generate_project(output):
    """Reuse frozen verified baseline derivation, replacing only own Drive law."""
    provenance=initial.generate_project(output)
    output=Path(provenance['project'])
    source=Path(json.loads(initial.PARENT.read_text())['project'])/'src/VoiceEngine.h'
    (output/'src/VoiceEngine.h').write_text(patch_header(source.read_text()))
    provenance.update(definition=DEFINITION,generator=native.record(__file__),template=native.record(__file__),
        parent_generator=native.record(initial.__file__),
        source_files=[native.record(p) for p in sorted((output/'src').iterdir())])
    write_json(output/'model-provenance.json',provenance)
    return provenance


def build_project(project,report_path=None):
    project=Path(project).resolve(strict=True)
    provenance=json.loads((project/'model-provenance.json').read_text())
    initial._verify([provenance['parent_generator']])
    report=initial.build_project(project,report_path)
    report.update(Drive_generator=native.record(__file__),
                  periodic_prediction_helper=provenance['parent_generator'])
    initial._verify([provenance['parent_generator']])
    write_json(Path(report_path) if report_path else project/'build-provenance.json',report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,required=True)
    parser.add_argument('--build',action='store_true')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args();result=generate_project(args.project)
    if args.build:result=build_project(args.project,args.report)
    print(json.dumps({'status':result['status'],'project':result['project'],
                      'binary':result.get('binary'),'host_loads':0,'audio_renders':0}))


if __name__=='__main__':main()
