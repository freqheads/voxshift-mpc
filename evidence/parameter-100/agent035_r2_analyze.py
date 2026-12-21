#!/usr/bin/env python3
"""SS220+D220 scalar calibration and complete C035-r2 descriptor tradeoffs.

Consumes verified scalar reports only. No PCM/vendor binary/heldout reads,
plugin hosts, waveform matching or new measurements occur.
"""
import copy
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'comparison'))
from dsp_lab.provenance import sha256,write_json
from parameter100 import checked_file
import parameter100_drive_candidate as r1
import parameter100_drive_taper as r2

SS=Path('/private/tmp/voxshift-p100-runs/SS220-001/report.json')
SS_SHA='c1493b6e8d23f9bc925f19383b7350355a4761f92848238eb007dc72e8acbfab'
D220=ROOT/'evidence/parameter-100/agent031-drive-baseline.json'
D220_SHA='06f3b410f33837733679c831a2cbf1a3b2ebc6b4ca065f54d994edd5cf269934'
DRIVES=(0,5,10,25,50,75,100)
LEVELS=(-72,-60,-48,-36,-30,-18,-6)


def main():
    for path,digest in ((SS,SS_SHA),(D220,D220_SHA)):
        if sha256(path)!=digest:raise ValueError('Expected exact verified scalar source')
    small=json.loads(SS.read_text());core=json.loads(D220.read_text())
    if small['status']!='complete_measured_ss220_supplement' or small['completed_audio_outputs']!=14:
        raise ValueError('Complete14-output SS220 supplement required')
    scalars={side:[] for side in ('reference','native')};read_count=0
    for side in scalars:
        for capture in small['captures'][side]:
            measurement=json.loads(checked_file(capture['measurement']).read_text())['fixed_neutral_time']
            read_count+=1;windows=[]
            for row in measurement['windows']:
                channel=row['channels'][0]
                windows.append({'input_peak_dbfs':row['input_peak_dbfs'],
                    'h1_gain_db':channel['h1_gain_db'],'rms_gain_db':channel['rms_gain_db'],
                    'harmonic_levels_dbfs':channel['harmonic_levels_dbfs'],
                    'h2_h8_dbc':[v-channel['harmonic_levels_dbfs'][0] for v in channel['harmonic_levels_dbfs'][1:]],
                    'dc_linear':channel['dc_linear'],'peak_linear':channel['peak_linear']})
            scalars[side].append(windows)
    drows=[row for row in core['rows'] if row['profile']=='D220']
    if len(drows)!=7:raise ValueError('Seven D220 Drive settings required')
    for index,row in enumerate(drows):
        for side in scalars:
            for data,level in zip(row['existing_measurements'][side]['fixed_neutral_time']['windows'],LEVELS[-3:]):
                harm=data['drive_harmonic_levels_dbfs'];input_rms=10**(level/20)/math.sqrt(2)
                scalars[side][index].append({'input_peak_dbfs':level,
                    'h1_gain_db':harm[0]-level,'rms_gain_db':20*math.log10(data['rms_per_channel'][0]/input_rms),
                    'harmonic_levels_dbfs':harm,'h2_h8_dbc':[v-harm[0] for v in harm[1:]]})
    ref=np.array([[w['h1_gain_db'] for w in row] for row in scalars['reference']]);target=ref-ref[0]
    actual=np.array([[w['h1_gain_db'] for w in row] for row in scalars['native']]);actual_increment=actual-actual[0]
    def predictions(params):
        return [[r2.periodic_prediction(d,level,parameters=params) for level in LEVELS] for d in DRIVES]
    def values(pred):return np.array([[w['h1_gain_db'] for w in row] for row in pred])
    fits=[]
    for free in (2,3,4):
        initial=[4.2,1.9,.5,.5][:free];lower=[0,.3,.2,0][:free];upper=[30,6,2,1][:free]
        def parameters(p):
            result=copy.deepcopy(r2.PARAMETERS)
            result.update(compensation_scale=float(p[0]),compensation_power=float(p[1]))
            if free>=3:result['blend_power']=float(p[2])
            if free>=4:result['tanh_fraction']=float(p[3])
            return result
        def residual(p):return (values(predictions(parameters(p)))-target)[1:].ravel()
        fit=least_squares(residual,initial,bounds=(lower,upper),max_nfev=120,ftol=1e-9,xtol=1e-9,gtol=1e-9)
        pred=values(predictions(parameters(fit.x)));error=(pred-target)[1:]
        fits.append({'free_parameter_count':free,'parameters':parameters(fit.x),'initial':initial,
            'bounds':{'lower':lower,'upper':upper},'nfev':fit.nfev,'status':int(fit.status),
            'all42_increment_h1_rms_error_db':float(np.sqrt(np.mean(error**2))),
            'SS220_24_increment_h1_rms_error_db':float(np.sqrt(np.mean(error[:,:4]**2))),
            'D220_18_increment_h1_rms_error_db':float(np.sqrt(np.mean(error[:,4:]**2))),
            'h1_gain_db_all49':pred.tolist(),'increment_h1_error_db_all49':(pred-target).tolist()})
    frozen=predictions(r2.PARAMETERS);frozen_values=values(frozen);errors=(frozen_values-target)[1:]
    oldpred=[[r1.periodic_prediction(d,l) for l in LEVELS] for d in DRIVES]
    baselinepred=[[r1.periodic_prediction(d,l,baseline=True) for l in LEVELS] for d in DRIVES]
    baseline_prediction_delta=values(baselinepred)-actual
    r1error=(values(oldpred)-target)[1:]
    rows=[]
    for index,(d,pred) in enumerate(zip(DRIVES,frozen)):
        windows=[]
        for j,(level,p,reference,native) in enumerate(zip(LEVELS,pred,scalars['reference'][index],scalars['native'][index])):
            def flags(record):
                return [bool(h>=-80 and ratio>=-40) for h,ratio in zip(record['harmonic_levels_dbfs'][1:],record['h2_h8_dbc'])]
            rf,pf,nf=flags(reference),flags(p),flags(native)
            union=[a or b for a,b in zip(rf,pf)];ratio_errors=[a-b for a,b in zip(p['h2_h8_dbc'],reference['h2_h8_dbc'])]
            prominent=[e for e,active in zip(ratio_errors,union) if active]
            windows.append({'input_peak_dbfs':level,'profile':'SS220' if j<4 else 'D220',
                'prediction':p,'reference':reference,'actual_native_baseline':native,
                'absolute_h1_gain_error_db':p['h1_gain_db']-reference['h1_gain_db'],
                'Drive_increment_h1_error_db':p['h1_gain_db']-target[index,j],
                'absolute_rms_gain_error_db_left':p['rms_gain_db']-reference['rms_gain_db'],
                'h2_h8_ratio_error_db':ratio_errors,
                'absolute_h2_h8_level_error_db':[a-b for a,b in zip(p['harmonic_levels_dbfs'][1:],reference['harmonic_levels_dbfs'][1:])],
                'reference_h2_h8_prominent':rf,'predicted_h2_h8_prominent':pf,
                'actual_native_baseline_h2_h8_prominent':nf,'union_h2_h8_prominent':union,
                'union_prominent_ratio_rms_error_db':math.sqrt(sum(e*e for e in prominent)/len(prominent)) if prominent else None})
        intervals=[]
        for lo,hi in ((4,5),(5,6),(4,6)):
            span=LEVELS[hi]-LEVELS[lo]
            h1_slope=1+(pred[hi]['h1_gain_db']-pred[lo]['h1_gain_db'])/span
            ref_slope=1+(ref[index,hi]-ref[index,lo])/span
            native_slope=1+(actual[index,hi]-actual[index,lo])/span
            rms_slope=1+(pred[hi]['rms_gain_db']-pred[lo]['rms_gain_db'])/span
            ref_rms_slope=1+(scalars['reference'][index][hi]['rms_gain_db']-scalars['reference'][index][lo]['rms_gain_db'])/span
            intervals.append({'input_peak_dbfs':[LEVELS[lo],LEVELS[hi]],
                'predicted_h1_output_per_input_slope':h1_slope,'reference_h1_output_per_input_slope':ref_slope,
                'actual_native_baseline_h1_output_per_input_slope':native_slope,'h1_slope_error':h1_slope-ref_slope,
                'predicted_rms_output_per_input_slope':rms_slope,'reference_rms_output_per_input_slope':ref_rms_slope})
        rows.append({'drive_percent':d,'windows':windows,'D220_intervals':intervals})
    def rms_error(array):return float(np.sqrt(np.mean(array**2)))
    summary_metrics={
        'baseline_D220_18_increment_h1_rms_error_db':rms_error((actual_increment-target)[1:,4:]),
        'r1_D220_18_increment_h1_rms_error_db':rms_error(r1error[:,4:]),
        'r2_D220_18_increment_h1_rms_error_db':rms_error(errors[:,4:]),
        'baseline_SS220_24_increment_h1_rms_error_db':rms_error((actual_increment-target)[1:,:4]),
        'r1_SS220_24_increment_h1_rms_error_db':rms_error(r1error[:,:4]),
        'r2_SS220_24_increment_h1_rms_error_db':rms_error(errors[:,:4]),
        'r2_all42_increment_h1_rms_error_db':rms_error(errors),
        'r2_absolute_D220_h1_rms_error_db':rms_error((frozen_values-ref)[1:,4:]),
        'baseline_absolute_D220_h1_rms_error_db':rms_error((actual-ref)[1:,4:]),
        'baseline_analytic_vs_actual_h1_max_abs_error_db_all49':float(np.max(abs(baseline_prediction_delta))),
        'reference_SS220_neutral_h1_gain_db':ref[0,:4].tolist()}
    isolation={}
    for name in ('agent035-build.json','agent035-r2-build.json'):
        report=json.loads((ROOT/'evidence/parameter-100'/name).read_text())
        records=[report['binary'],report['manifest'],report['model_provenance'],*report['source_files'],
                 *report['framework_files'],report['parent_build_report'],*report['parent_files']]
        r1._verify(records)
        model=json.loads(Path(report['model_provenance']['path']).read_text());r1._verify([model['generator'],model['template']])
        source=Path(report['project'])
        original=Path(json.loads(r1.PARENT.read_text())['project'])
        expected=(r2 if name.startswith('agent035-r2') else r1).patch_header((original/'src/VoiceEngine.h').read_text())
        if (source/'src/VoiceEngine.h').read_text()!=expected:raise ValueError('Candidate source law differs')
        if (source/'src/VoxShift.cpp').read_bytes()!=(original/'src/VoxShift.cpp').read_bytes():raise ValueError('Entry changed')
        if (source/'plugin.json').read_bytes()!=(original/'plugin.json').read_bytes():raise ValueError('Manifest changed')
        isolation[name]={'binary_sha256':report['binary']['sha256'],'build_report_sha256':sha256(ROOT/'evidence/parameter-100'/name),
            'source_law_exact':True,'entry_and_manifest_identical_to_frozen_baseline':True,
            'source_provenance_records_verified':len(records)+2}
    production=ROOT/'plugins/VoxShift/src/VoiceEngine.h'
    c043=json.loads((ROOT/'evidence/parameter-100/agent043-build.json').read_text())
    expected_c043=next(r for r in c043['source_files'] if Path(r['path']).name=='VoiceEngine.h')['sha256']
    if sha256(production)!=expected_c043:raise ValueError('Production no longer equals source-attested C043')
    result={'schema':'voxshift-p100-agent035-r2-scalar-tradeoffs-v1',
        'status':'compiled_source_only_no_native_audio_selection',
        'reference_scalar_sources':{'core_report_sha256':D220_SHA,'SS220_report_sha256':SS_SHA},
        'summary_metrics':summary_metrics,'sensitivity_models':fits,'frozen_definition':r2.DEFINITION,
        'rows':rows,'source_isolation_verification':isolation,
        'current_production_header_equals_unmodified_C043':True,
        'helper_sha256':sha256(r2.__file__),'reproducer_sha256':sha256(__file__),
        'scope':{'SS220_verified_measurement_json_reads':read_count,'D220_scalar_report_reads':1,
            'captured_PCM_reads':0,'vendor_binary_reads':0,'new_hosts':0,'new_renders':0,'heldout_reads':0,
            'production_source_changes':0,'standalone_native_source_compiles':2},
        'objective':'Common17.2dB*d small-signal Drive law from SS220 plus two common compression constants; H1 increments only, no waveform fit.',
        'limitations':['No neutral gain correction is applied; absolute lower-Drive gain errors may worsen and cannot be hidden by relative scoring.',
            'Predictions are own-source settled periodic responses; C035-r2 native PCM/startup/transients/natural material remain unevaluated.',
            'Every raw H2..H8 ratio/error and union mask remains; weak harmonics are descriptive, phase/sonic identity are not adjudicated.',
            'High-input H2 remains substantially weak; high-level odd products and lower-Drive harmonics retain errors.',
            'No alias/headroom/CPU/rate/block/listening/dynamics claim. Extra per-sample transcendental work needs native CPU qualification.'],
        'decision':'Do not promote. Use compiled C035-r2 only as a bounded own-source candidate for existing full Drive evaluation after a separate neutral-gain decision.'}
    full=ROOT/'evidence/parameter-100/agent035-r2-scalar-tradeoffs.json';write_json(full,result)
    summary={'schema':'voxshift-p100-agent035-r2-summary-v1','status':result['status'],
        'metrics':summary_metrics,'candidate_build':isolation['agent035-r2-build.json'],
        'D220_all_levels':[{'drive_percent':r['drive_percent'],
            'predicted_h1_gain_db':[w['prediction']['h1_gain_db'] for w in r['windows'][4:]],
            'absolute_h1_error_db':[w['absolute_h1_gain_error_db'] for w in r['windows'][4:]],
            'Drive_increment_h1_error_db':[w['Drive_increment_h1_error_db'] for w in r['windows'][4:]],
            'absolute_rms_gain_error_db_left':[w['absolute_rms_gain_error_db_left'] for w in r['windows'][4:]],
            'predicted_h2_dbc':[w['prediction']['h2_h8_dbc'][0] for w in r['windows'][4:]],
            'predicted_h3_dbc':[w['prediction']['h2_h8_dbc'][1] for w in r['windows'][4:]],
            'union_prominent_ratio_rms_error_db':[w['union_prominent_ratio_rms_error_db'] for w in r['windows'][4:]],
            'h1_output_per_input_slopes':[v['predicted_h1_output_per_input_slope'] for v in r['D220_intervals']]}
            for r in rows],
        'SS220_h1_gain_all28':frozen_values[:,:4].tolist(),
        'SS220_increment_h1_error_all28':(frozen_values-target)[:,:4].tolist(),
        'full_scalar_report_sha256':sha256(full),'scope':result['scope'],'decision':result['decision']}
    write_json(ROOT/'evidence/parameter-100/agent035-r2-summary.json',summary)
    print(json.dumps(summary_metrics,indent=2))


if __name__=='__main__':main()
