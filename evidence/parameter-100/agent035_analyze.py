#!/usr/bin/env python3
"""Bounded scalar D220 law comparison; reads no captured PCM and hosts nothing."""
import copy
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'comparison'))
from dsp_lab.provenance import sha256,write_json
from parameter100_drive_candidate import periodic_prediction,PARAMETERS,DEFINITION
from parameter100_compression import interpret_d220_level_response

SOURCE = ROOT/'evidence/parameter-100/agent031-drive-baseline.json'
SOURCE_SHA = '06f3b410f33837733679c831a2cbf1a3b2ebc6b4ca065f54d994edd5cf269934'
LEVELS = (-30,-18,-6)


def main():
    if sha256(SOURCE)!=SOURCE_SHA:
        raise ValueError('Expected exact completed agent031 baseline report')
    source=json.loads(SOURCE.read_text())
    policy=json.loads((ROOT/'evidence/parameter-100/protocol-v2.json').read_text())
    observed=[]
    for row in source['rows']:
        if row['profile']!='D220':continue
        sides={side:interpret_d220_level_response(row['existing_measurements'][side]['fixed_neutral_time'],policy)
               for side in ('reference','native')}
        observed.append({'drive_percent':row['controls']['Drive'],**sides})
    if [r['drive_percent'] for r in observed]!=[0,5,10,25,50,75,100]:
        raise ValueError('Exact complete seven-control D220 roster required')
    target=np.array([[w['channel0_h1_gain_db'] for w in r['reference']['windows']] for r in observed])
    native=np.array([[w['channel0_h1_gain_db'] for w in r['native']['windows']] for r in observed])
    target_increment=target-target[0]
    actual_native_increment=native-native[0]

    def config(p,kind,blend_power):
        return {'pre_gain_scale':float(p[0]),'pre_gain_power':float(p[1]),
            'compensation_scale':float(p[2]),'compensation_power':float(p[3]),
            'blend_power':float(p[4] if blend_power is None else blend_power),
            'tanh_fraction':float(p[5] if kind=='blend' else int(kind=='tanh')),
            'bias_scale':-.12}

    def prediction(params):
        return [[periodic_prediction(r['drive_percent'],level,parameters=params) for level in LEVELS]
                for r in observed]

    def residual(p,kind,blend_power):
        pred=prediction(config(p,kind,blend_power))
        h1=np.array([[w['h1_gain_db'] for w in row] for row in pred])
        return (h1-target_increment)[1:].ravel()

    fits=[]
    for kind,blend_power in [('rational',None),('tanh',None),('blend',None),
                              ('rational',.5),('tanh',.5),('rational',1.),('tanh',1.)]:
        initial=[24,1,2,1] if kind=='rational' else [40,3,6,3]
        low,high=[1,.3,0,.3],[300,6,40,6]
        if blend_power is None:
            initial+=[1 if kind=='rational' else .5];low+=[.2];high+=[2.]
        if kind=='blend':initial+=[.5];low+=[0.];high+=[1.]
        fit=least_squares(residual,initial,args=(kind,blend_power),bounds=(low,high),
                          max_nfev=120,ftol=1e-9,xtol=1e-9,gtol=1e-9)
        fits.append({'model_id':kind+'-blend-power-'+str(blend_power),
            'parameters':config(fit.x,kind,blend_power),'fit_nfev':fit.nfev,
            'fit_status':int(fit.status),'fit_optimality':float(fit.optimality),
            'bounds':{'lower':low,'upper':high},'initial':initial,
            'objective_h1_increment_rms_db':float(np.sqrt(np.mean(fit.fun**2)))})
    fits.append({'model_id':'C035-frozen-rounded-sqrt-tanh','parameters':PARAMETERS,
                 'fit_nfev':0,'selection':'Rounded sqrt/tanh sensitivity model; unselected exploratory native candidate.'})
    models=[]
    baseline_model=[]
    for r in observed:
        baseline_model.append([periodic_prediction(r['drive_percent'],level,baseline=True) for level in LEVELS])
    baseline_deltas=np.array([[p['h1_gain_db']-w['channel0_h1_gain_db']
        for p,w in zip(pred,r['native']['windows'])] for r,pred in zip(observed,baseline_model)])
    for fit in fits:
        pred=prediction(fit['parameters']); detailed=[]
        for index,(obs,model) in enumerate(zip(observed,pred)):
            windows=[]
            for level,actual,p in zip(LEVELS,obs['reference']['windows'],model):
                refs=actual['channel0_harmonic_levels_dbfs']; ratios=actual['channel0_h2_h8_dbc']
                prominence=actual['channel0_h2_h8_prominent']
                predicted_flags=[h>=-80 and ratio>=-40 for h,ratio in zip(p['harmonic_levels_dbfs'][1:],p['h2_h8_dbc'])]
                union=[bool(a or b) for a,b in zip(prominence,predicted_flags)]
                errors=[a-b for a,b in zip(p['h2_h8_dbc'],ratios)]
                keep=[e for e,flag in zip(errors,union) if flag]
                windows.append({'input_peak_dbfs':level,'prediction':p,
                    'absolute_h1_gain_error_db':p['h1_gain_db']-actual['channel0_h1_gain_db'],
                    'Drive_increment_h1_error_db':p['h1_gain_db']-target_increment[index,list(LEVELS).index(level)],
                    'absolute_rms_gain_error_db_left':p['rms_gain_db']-actual['rms_gain_db_per_channel'][0],
                    'absolute_h2_h8_level_error_db':[a-b for a,b in zip(p['harmonic_levels_dbfs'][1:],refs[1:])],
                    'h2_h8_ratio_error_db':errors,'predicted_h2_h8_prominent':predicted_flags,
                    'reference_h2_h8_prominent':prominence,'union_h2_h8_prominent':union,
                    'union_prominent_ratio_rms_error_db':math.sqrt(sum(e*e for e in keep)/len(keep)) if keep else None})
            intervals=[]
            for low_index,high_index in ((0,1),(1,2),(0,2)):
                low,high=model[low_index],model[high_index];span=LEVELS[high_index]-LEVELS[low_index]
                original=obs['reference']['intervals'][len(intervals)]
                slope=1+(high['h1_gain_db']-low['h1_gain_db'])/span
                rms_slope=1+(high['rms_gain_db']-low['rms_gain_db'])/span
                intervals.append({'window_indices':[low_index,high_index],
                    'h1_output_per_input_slope':slope,
                    'reference_h1_output_per_input_slope':original['channel0_h1_output_per_input_slope'],
                    'h1_slope_error':slope-original['channel0_h1_output_per_input_slope'],
                    'rms_output_per_input_slope':rms_slope,
                    'reference_rms_output_per_input_slope_left':original['rms_output_per_input_slope_per_channel'][0]})
            detailed.append({'drive_percent':obs['drive_percent'],'windows':windows,'intervals':intervals})
        increment_errors=[w['Drive_increment_h1_error_db'] for r in detailed[1:] for w in r['windows']]
        absolute_errors=[w['absolute_h1_gain_error_db'] for r in detailed[1:] for w in r['windows']]
        fit.update(objective_h1_increment_rms_db=float(np.sqrt(np.mean(np.square(increment_errors)))),
                   absolute_h1_error_rms_db_nonzero_drive=float(np.sqrt(np.mean(np.square(absolute_errors)))),
                   rows=detailed)
        models.append(fit)
    baseline_rms_errors=[p['rms_gain_db']-w['rms_gain_db_per_channel'][0]
        for r,ps in zip(observed,baseline_model) for w,p in zip(r['native']['windows'],ps)]
    result={'schema':'voxshift-p100-agent035-scalar-models-v1',
        'status':'analytic_development_comparison_and_unselected_compiled_candidate',
        'baseline_scalar_source_sha256':SOURCE_SHA,'baseline_status':source['baseline_status'],
        'objective':{'descriptor':'H1 gain Drive increment relative to each reference Drive0 level',
            'fitted_points':18,'drive_settings_percent':[5,10,25,50,75,100],'input_peak_dbfs':list(LEVELS),
            'unfitted_descriptors':['RMS','H2..H8','relative phase','compression slopes'],
            'no_waveform_gain_delay_polarity_frequency_or_alignment_fit':True,
            'neutral_reference_h1_gain_db':target[0].tolist(),
            'neutral_policy':'No neutral correction applied to C035. Absolute and Drive-relative errors separate.'},
        'runtime':{'dsp_lab_commit':'63643e8aa908042e96864ad5cbc1815e4a34211c'},
        'helper_sha256':sha256(ROOT/'comparison/parameter100_drive_candidate.py'),
        'reproducer_sha256':sha256(__file__),
        'baseline_source_prediction_validation_against_existing_actual_native':{
            'h1_gain_delta_db_all_21_points':baseline_deltas.tolist(),
            'h1_max_abs_delta_db':float(np.max(abs(baseline_deltas))),
            'rms_gain_max_abs_delta_db':max(abs(e) for e in baseline_rms_errors),
            'qualification':'Settled220Hz baseline descriptor consistency only; not a native C035 test.'},
        'baseline_h1_increment_error_rms_db_nonzero_drive':float(np.sqrt(np.mean((actual_native_increment-target_increment)[1:]**2))),
        'baseline_absolute_h1_error_rms_db_nonzero_drive':float(np.sqrt(np.mean((native-target)[1:]**2))),
        'reference_and_actual_native':observed,'models':models,
        'frozen_candidate_definition':DEFINITION,
        'scope':{'existing_scalar_report_reads':1,'captured_PCM_reads':0,'reference_binary_reads':0,
                 'new_hosts':0,'new_renders':0,'heldout_reads':0,'production_source_changes':0},
        'limitations':['Analytic periodic2400-sample/11-cycle sine synthesis excludes STFT float error, control startup, ladder history and natural material.',
            'H1 scalar least squares does not identify a vendor implementation and cannot establish fidelity or listening acceptance.',
            'Harmonic raw errors retain weak projections; union prominence uses adopted-80dBFS/-40dBc floors and preserves unilateral energy.',
            'Tanh leaves high-input H2 weak. Bias orientation remains a discrete own-source hypothesis, not fitted phase.',
            'No rate/block/alias/headroom/CPU/dynamics/natural-input qualification is claimed. Existing framework must evaluate native candidate before selection.']}
    destination=ROOT/'evidence/parameter-100/agent035-scalar-models.json'
    write_json(destination,result)
    summary={'schema':'voxshift-p100-agent035-summary-v1','status':result['status'],
        'baseline_prediction_max_abs_h1_error_db':result['baseline_source_prediction_validation_against_existing_actual_native']['h1_max_abs_delta_db'],
        'baseline_h1_increment_error_rms_db':result['baseline_h1_increment_error_rms_db_nonzero_drive'],
        'baseline_absolute_h1_error_rms_db':result['baseline_absolute_h1_error_rms_db_nonzero_drive'],
        'models':[{k:v for k,v in m.items() if k not in ('rows',)} for m in models],
        'C035_all_levels':[{'drive_percent':r['drive_percent'],
            'predicted_h1_gain_db':[w['prediction']['h1_gain_db'] for w in r['windows']],
            'absolute_h1_error_db':[w['absolute_h1_gain_error_db'] for w in r['windows']],
            'Drive_increment_h1_error_db':[w['Drive_increment_h1_error_db'] for w in r['windows']],
            'predicted_rms_gain_db':[w['prediction']['rms_gain_db'] for w in r['windows']],
            'absolute_rms_gain_error_db_left':[w['absolute_rms_gain_error_db_left'] for w in r['windows']],
            'predicted_h2_dbc':[w['prediction']['h2_h8_dbc'][0] for w in r['windows']],
            'predicted_h3_dbc':[w['prediction']['h2_h8_dbc'][1] for w in r['windows']],
            'union_prominent_ratio_rms_error_db':[w['union_prominent_ratio_rms_error_db'] for w in r['windows']],
            'h1_output_per_input_slopes':[i['h1_output_per_input_slope'] for i in r['intervals']]}
            for r in models[-1]['rows']],
        'full_scalar_report_sha256':sha256(destination),'scope':result['scope'],
        'decision':'Do not promote. C035 is a compiled exploration; small-signal/native/full-Drive evaluation and separate neutral-gain decision remain necessary.'}
    write_json(ROOT/'evidence/parameter-100/agent035-summary.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='C035_all_levels'},indent=2))


if __name__=='__main__':main()
