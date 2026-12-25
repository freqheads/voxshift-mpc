"""Thin VoxShift dev30 numerical policy adapter; no historical cohort/policy imports.

Only named function definitions from retained plugin policy SOURCE are loaded.
Their imports, top-level statements, historical paths, fixtures and entry points
never execute. DSP Lab supplies all residual, STFT-band and harmonic metrics.
"""
from pathlib import Path
import ast
import hashlib
import json
import numpy as np
from dsp_lab.metrics import rms, band_energy_db, harmonic_levels
from dsp_lab.provenance import sha256, write_json
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.waveform import compare, stats
from dsp_lab.signals import time_axis, tone, stereo

POLICY=Path('/private/tmp/voxshift-latency2/root/safe-unfitted-arithmetic-policy.json')
SCALAR=Path('/private/tmp/voxshift-throughput100/workers/010/evaluate.py')
SPECTRAL=Path('/private/tmp/voxshift-throughput100/workers/024/run.py')
SCALAR_NAMES=('context','apply_numeric_policy','numeric_report')
SPECTRAL_NAMES=('settings','band_values','baseline_flags','reference_context','apply_gate','bytes_sha','calibration')


def source_binding():
    result={}
    for path,names in ((SCALAR,SCALAR_NAMES),(SPECTRAL,SPECTRAL_NAMES)):
        text=path.read_text();tree=ast.parse(text)
        found={node.name:node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names}
        if set(found)!=set(names):raise ValueError('Named quality policy source changed')
        result[str(path)]={'sha256':sha256(path),'functions':{name:hashlib.sha256(ast.get_source_segment(text,found[name]).encode()).hexdigest() for name in names}}
    result[str(POLICY)]={'sha256':sha256(POLICY)}
    return result


def functions(path,names,namespace):
    # Function-source reuse only: no imports/top-level historical reads execute.
    tree=ast.parse(path.read_text())
    selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
    if {node.name for node in selected}!=set(names) or any(node.decorator_list for node in selected):raise ValueError('Unexpected source function set')
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),namespace)
    return namespace


def harmonic_plan(case,frames,rate):
    if case['mode']!=0 or case['fixture'] not in ('rich','boundary-hf'):
        return {'applicable':False,'reason':'Prospectively nonstationary/noise/alternate-mode diagnostic; every scalar/local/broadband support remains scored'}
    hz=case['hz'] if case['hz']<110. else case['hz']*2.**(case['pitch']/12.)
    return {'applicable':True,'frequency_hz':hz,'max_harmonics':min(32,int((rate/2-1)/hz)),
            'grid':'Declared current110Hz route policy; differential designated-grid preservation, not independent F0/source-grid rejection',
            'regions':[{'name':'steady-final-half-second','start_frame':frames-rate//2,'stop_frame':frames}]}


class Quality:
    def __init__(self,output,rate,expected_binding):
        self.output=Path(output);self.output.mkdir(parents=True,exist_ok=False)
        self.rate=rate;self.policy=json.loads(POLICY.read_text());self.pending={};self.results={};self.bridge={}
        if source_binding()!=expected_binding:raise ValueError('Frozen quality source functions/policy changed')
        self.numeric=functions(SCALAR,SCALAR_NAMES,dict(np=np,rms=rms,windowed_residual_metrics=windowed_residual_metrics,compare=compare,stats=stats))
        spectral_out=self.output/'spectral-calibration';spectral_out.mkdir()
        self.spectral=functions(SPECTRAL,SPECTRAL_NAMES,dict(np=np,rms=rms,band_energy_db=band_energy_db,harmonic_levels=harmonic_levels,
            time_axis=time_axis,tone=tone,stereo=stereo,write_json=write_json,hashlib=hashlib,OWN=spectral_out))
        self.calibration=self.calibrate()
        if not self.calibration['pass']:raise ValueError('Unchanged numeric/spectral gate calibration failed before plugin outputs')

    def calibrate(self):
        # Same eight scalar positive/negative controls as retained010, without
        # its historical policy/fixture/generic-calibration file reads.
        t=np.arange(4800)/48000
        reference=np.column_stack((.1*np.sin(2*np.pi*220*t),.07*np.sin(2*np.pi*220*t+.7))).astype(np.float32)
        controls={'identity':reference.copy(),'gain_0_2db':reference*10**(.2/20),'delay1':np.roll(reference,1,axis=0),
            'isolated_0_02fs':reference.copy(),'stereo_right_gain_0_2db':reference.copy(),'stereo_right_phase_2deg':reference.copy(),
            'boundary_0_02fs':reference.copy(),'quiet_identity':np.zeros_like(reference)}
        controls['isolated_0_02fs'][700,0]+=.02;controls['boundary_0_02fs'][480,1]+=.02
        controls['stereo_right_gain_0_2db'][:,1]*=10**(.2/20)
        controls['stereo_right_phase_2deg'][:,1]=.07*np.sin(2*np.pi*220*t+.7+np.deg2rad(2))
        rows=[]
        for name,candidate in controls.items():
            ref=np.zeros_like(reference) if name=='quiet_identity' else reference
            result=self.numeric['numeric_report'](ref,candidate,self.numeric['context'](ref,ref,48000),48000,self.policy)
            expected=name in ('identity','quiet_identity')
            rows.append({'control':name,'expected_pass':expected,'observed_pass':result['pass'],'correct_outcome':result['pass']==expected,'report':result})
        spectral=self.spectral['calibration']()
        result={'schema':'voxshift-alternative-frozen-policy-calibration-v1','numeric_controls':rows,
                'spectral':{'path':str(self.output/'spectral-calibration/calibration.json'),'sha256':sha256(self.output/'spectral-calibration/calibration.json'),'pass':spectral['pass']},
                'pass':all(row['correct_outcome'] for row in rows) and spectral['pass'],'source_functions':source_binding(),
                'scope':'Existing scalar+complete-band/quiet-HF calibration; not listening, independent formant or fine-bin alias admission.'}
        write_json(self.output/'calibration.json',result);return result

    def accept(self,case,label,source,audio,own):
        key=case['id']
        if label=='reference':
            numeric=self.numeric['context'](source,audio,self.rate)
            spectral=self.spectral['reference_context'](source,audio,self.rate,None,harmonic_plan(case,len(audio),self.rate))
            context={'schema':'voxshift-alternative-pre-candidate-reference-v1','case':case,'numeric':numeric,'spectral':spectral,
                'before_candidate_output_access':True,'reference_own':own,'policy_source':source_binding()}
            path=self.output/(key+'-reference-context.json');write_json(path,context)
            self.pending[key]={'audio':audio.copy(),'context':context,'context_receipt':{'path':str(path),'sha256':sha256(path)}}
            return
        if key not in self.pending:raise ValueError('Reference context must precede other output access')
        reference=self.pending[key]
        if label=='pin17-reference':
            same=bool(np.array_equal(reference['audio'],audio)) and reference['audio'].tobytes()==audio.tobytes()
            controls=own['normalized_controls']==reference['context']['reference_own']['normalized_controls']
            result={'schema':'voxshift-alternative-pin17-pin30-reference-bridge-v1','case':key,'full_output_bytes_exact':same,'accepted_controls_exact':controls,'pass':same and controls}
            write_json(self.output/(key+'-pin17-bridge.json'),result);self.bridge[key]=result
            return
        if label!='candidate':raise ValueError('Unknown declared quality role')
        r=reference['audio'];context=reference['context']
        numeric=self.numeric['numeric_report'](r,audio,context['numeric'],self.rate,self.policy)
        spectral=self.spectral['apply_gate'](audio,self.rate,context['spectral'])
        result={'schema':'voxshift-alternative-full-output-numerical-quality-v1','case':case,'reference_context':reference['context_receipt'],
            'numeric':numeric,'spectral':spectral,'exact_complete_output':r.tobytes()==audio.tobytes(),
            'pass':bool(numeric['pass'] and spectral['pass']),
            'limits':['Unfitted complete scalar/local/broadband/quiet-HF/applicable designated-grid harmonic preservation only.','No stems or complete suspended state/diagnostics exported by this static native fixture.','Independent output pitch gates are separate; no listening/physical/response/default admission.']}
        write_json(self.output/(key+'-quality.json'),result)
        self.results[key]={'path':str(self.output/(key+'-quality.json')),'sha256':sha256(self.output/(key+'-quality.json')),'pass':result['pass']}
        del self.pending[key]

    def summary(self,expected=20):
        value={'schema':'voxshift-alternative-all-case-numerical-gate-v1','expected_cases':expected,'actual_cases':len(self.results),
               'cases':self.results,'pin17_bridge':self.bridge,'calibration_pass':self.calibration['pass'],
               'numeric_spectral_pass':len(self.results)==expected and all(row['pass'] for row in self.results.values()),
               'pin17_pin30_exact_pass':len(self.bridge)==expected and all(row['pass'] for row in self.bridge.values()),
               'no_private_historical_policy_cohort_or_payload_opened':True,'named_function_sources':source_binding()}
        value['pass']=value['calibration_pass'] and value['numeric_spectral_pass'] and value['pin17_pin30_exact_pass']
        write_json(self.output/'summary.json',value);return value
