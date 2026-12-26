"""New nominal-grid scope; unchanged original20 generators and pure observers."""
from pathlib import Path
import ast
import copy
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
import time

sys.dont_write_bytecode=True
REPO=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
BASE=Path('/private/tmp/voxshift-budget36')
OUT=BASE/'grid-quality36'
sys.path.insert(0,str(BASE/'dsp-lab/src'))
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,write_json
from dsp_lab.signals import time_axis,tone,stereo,normal_noise,log_sweep
from dsp_lab.workspace import audio_workspace,run_case

CAPTURE=REPO/'research/blocked-pitch/qualification34/capture'
ORIGINAL_PLAN=REPO/'evidence/blocked-pitch/qualification34/bindings-and-processes/native-plan34.json'
SOURCE=CAPTURE/'compare_blocked34.py'
ADAPTER=CAPTURE/'alternative_quality30.py'
COMPACTOR=REPO/'research/blocked-pitch/qualification34/retain_completed34.py'
PROBE=Path('/private/tmp/voxshift-interleave30-qualification/alternative_telemetry_probe.cpp')
COMPILER=Path('/private/tmp/voxshift-interleave30-published-env/bin/c++')
RATE,BLOCK,WARMUP,ITERATIONS=44100,128,242,2048
FRAMES=(WARMUP+ITERATIONS)*BLOCK
LIBRARIES={
    'sdk34-baseline':Path('/private/tmp/voxshift-blocked34-sdk-successor/projects34/candidate34/build/native/voxshift.dylib'),
    'nominal-final':BASE/'projects/nominal-final/build/native/voxshift.dylib'}

def ident(path):return {'path':str(path),'sha256':sha256(path)}
def digest(audio):return hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result
def function_hashes(path,names):
    text=path.read_text();tree=ast.parse(text)
    found={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names}
    assert set(found)==set(names)
    return {name:hashlib.sha256(ast.get_source_segment(text,found[name]).encode()).hexdigest()for name in names}
def quality():return module(ADAPTER,'grid36_unchanged_quality_adapter')
def generators(q):
    # No historical driver import, readiness alias, top-level policy/cohort read
    # or producer role substitution. Only these unchanged pure generators run.
    return q.functions(SOURCE,('source','cases'),dict(np=np,RATE=RATE,FRAMES=FRAMES,
        time_axis=time_axis,tone=tone,stereo=stereo,normal_noise=normal_noise,log_sweep=log_sweep))
def compactors(q):
    tree=ast.parse(COMPACTOR.read_text())
    dense=next(ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='DENSE_SPECTRAL'for t in n.targets))
    return q.functions(COMPACTOR,('array_description','compact_spectral','compact_numeric','compact_quality'),
        dict(copy=copy,math=math,json=json,hashlib=hashlib,DENSE_SPECTRAL=dense))
def bind():
    q=quality();original=json.loads(ORIGINAL_PLAN.read_text())
    assert q.source_binding()==original['quality_source_binding']
    maintained=REPO/'research/blocked-pitch/qualification34/quality-policy/safe-unfitted-arithmetic-policy.json'
    assert json.loads(maintained.read_text())==json.loads(q.POLICY.read_text())
    oldbuild=Path('/private/tmp/voxshift-blocked34-sdk-successor/build34.json')
    newbuild=BASE/'build36-zero-final-aligned-final-nominal-final.json'
    old=json.loads(oldbuild.read_text());new=json.loads(newbuild.read_text())
    assert sha256(LIBRARIES['sdk34-baseline'])==old['candidate34']['binaries']['build/native/voxshift.dylib']
    assert sha256(LIBRARIES['nominal-final'])==new['roles']['nominal-final']['artifacts']['build/native/voxshift.dylib']['sha256']
    oldsrc=Path(old['candidate34']['path'])/'src';newsrc=Path(new['roles']['nominal-final']['project'])/'src'
    assert {p.name:sha256(p)for p in oldsrc.iterdir()if p.is_file()}==old['candidate34']['source14']
    assert {p.name:sha256(p)for p in newsrc.iterdir()if p.is_file()}==new['roles']['nominal-final']['source14']
    return {'libraries':{name:ident(path)for name,path in LIBRARIES.items()},'baseline_build':ident(oldbuild),'candidate_build':ident(newbuild),
            'baseline_source14':old['candidate34']['source14'],'candidate_source14':new['roles']['nominal-final']['source14'],
            'candidate_grid':'nominalCadenceAtBlockBoundary, 24/32 gaps averaging29; no hidden synthesis/output queue',
            'generator_file':ident(SOURCE),'generator_function_sha256':function_hashes(SOURCE,('source','cases')),
            'original20_plan':ident(ORIGINAL_PLAN),'quality_adapter':ident(ADAPTER),'pure_observers_and_policy':q.source_binding(),
            'retention_functions':{'file':ident(COMPACTOR),'functions':function_hashes(COMPACTOR,('array_description','compact_spectral','compact_numeric','compact_quality'))},
            'existing_probe_source':ident(PROBE),'existing_host_source':ident(REPO/'scripts/host-sim/host_sim.cpp'),
            'compiler':ident(COMPILER),'shared_metric_sources':{name:ident(BASE/'dsp-lab/src/dsp_lab'/name)for name in ('quality.py','metrics.py','waveform.py','signals.py','hosts.py')},
            'python':sys.executable,'numpy':np.__version__}

def prepare():
    assert not (OUT/'plan.json').exists()
    binding=bind();q=quality();g=generators(q);old=json.loads(ORIGINAL_PLAN.read_text());cases=[]
    for expected,case in zip(old['cases'],g['cases']()):
        source=None
        try:
            source=g['source'](case);value=digest(source)
            assert {k:v for k,v in expected.items()if k!='generated_synthetic_sha256'}==case
            assert value==expected['generated_synthetic_sha256']
            cases.append(dict(case,generated_synthetic_sha256=value))
        finally:source=None
    assert len(cases)==20
    plan={'schema':'voxshift-grid36-new-scope-quality-plan-v1','status':'prepared_before_any_plugin_capture',
          'scope':'New SDK34-to-nominal-final grid candidate comparison, reusing unchanged original20 inputs and calibrated pure numeric/spectral policy. No historical admission/readiness assertion or bypass; no CPU/device/listening/default claim.',
          'binding':binding,'driver':ident(Path(__file__)),'rate':RATE,'block':BLOCK,'warmup':WARMUP,'iterations':ITERATIONS,'frames':FRAMES,
          'original20_order_and_inputs':cases,'initial_case_only':cases[0]['id'],
          'transport':{'timed':False,'latency_samples':0,'fit':'none','offset':0,'raw_levels':True,'all_startup_preroll_tail_frames_retained':True},
          'acceptance':'All unchanged applicable numeric, local10ms, broadband, quiet-HF and designated-grid harmonic inequalities must pass. Stop at first required failure; report first-case checkpoint if it passes.',
          'reference_context':'Freeze/write/hash source and SDK34-only activity/masks before nominal-final output is captured.',
          'unfitted_arithmetic_policy':json.loads(q.POLICY.read_text()),
          'spectral_thresholds':{'active_rms_delta_db':.1,'active_p99_absolute_delta_db':.3,'active_max_absolute_delta_db':.5,
             'inactive_band_candidate_ceiling':'max(reference_db+0.5,-80)','active_harmonic_absolute_delta_db':.25,'inactive_harmonic_candidate_ceiling':'max(reference_db+0.5,-80)',
             'origin':'Unchanged settings/reference_context/apply_gate and harmonic_plan functions; listed values summarize those source bodies.'},
          'stages':['calibrate unchanged observers before plugin outputs','compile existing telemetry probe without plugin rebuild','capture SDK34 first case','freeze reference-only activity/masks','capture nominal-final first case','apply unchanged observers once','retain raw scalar/failure/worst-support witnesses and clean arrays/probe/dense scratch']}
    write_json(OUT/'plan.json',plan);print(OUT/'plan.json')

def run_first():
    plan=json.loads((OUT/'plan.json').read_text());assert bind()==plan['binding']
    assert ident(Path(__file__))==plan['driver']
    assert not (OUT/'result.json').exists()
    q=quality();c=compactors(q);g=generators(q);case=g['cases']()[0]
    assert case['id']==plan['initial_case_only']
    record={'schema':'voxshift-grid36-first-case-new-scope-result-v1','status':'running','plan':ident(OUT/'plan.json'),
            'case':case,'scope':plan['scope'],'transport':plan['transport'],'captures':[],'started_unix':time.time()}
    write_json(OUT/'result.json',record);scratch=None;source=reference=candidate=None;observer=None
    try:
        with audio_workspace() as scratch:
            record['owned_workspace']=str(scratch)
            observer=q.Quality(scratch/'quality',RATE,plan['binding']['pure_observers_and_policy'])
            calibration=observer.calibration
            record['calibration']={'pass':calibration['pass'],'raw_sha256':sha256(scratch/'quality/calibration.json'),
                'numeric_controls':[{k:v for k,v in row.items()if k!='report'}for row in calibration['numeric_controls']],
                'spectral_pass':calibration['spectral']['pass']}
            assert record['calibration']['pass']
            probe=scratch/'existing-telemetry-probe'
            command=[str(COMPILER),'-std=c++17','-O2','-I'+str(BASE/'dsp-lab/src/dsp_lab/include'),str(PROBE),'-o',str(probe)]
            built=run_case(command,capture_output=True,text=True,timeout=120)
            record['probe_build']={'actual_argv':list(built.args),'returncode':built.returncode,'stdout':built.stdout,'stderr':built.stderr}
            built.check_returncode();record['probe_build']['binary_sha256']=sha256(probe)
            source=g['source'](case);assert digest(source)==plan['original20_order_and_inputs'][0]['generated_synthetic_sha256']
            refmeta=None
            for role,library in LIBRARIES.items():
                assert bind()==plan['binding']
                metadata=scratch/(role+'.json')
                argv=[str(probe),str(library),str(RATE),str(BLOCK),str(metadata),str(case['pitch']),str(case['formant']),'0',str(case['drive']),str(case['mode']),str(case['mix']),str(case['bypass']),str(case['link']),str(case['output'])]
                audio=render_float32(argv,source,timeout=120);meta=json.loads(metadata.read_text())
                assert (meta['rate'],meta['block'],meta['frames'],meta['latency_samples'],meta['timed'])==(RATE,BLOCK,FRAMES,0,False)
                assert meta['fp_environment']['all_observed_round_to_nearest'] and meta['fp_environment']['observed_caller_fpcr_preserved']
                capture={'role':role,'actual_argv':argv,'input_sha256':digest(source),'output_sha256':digest(audio),'output_bytes':audio.nbytes,
                         'raw_metadata_sha256':sha256(metadata),'metadata':{k:v for k,v in meta.items()if k not in ('callbacks','cpu_boundaries')},
                         'omitted_untimed_callback_rows':len(meta['callbacks'])}
                record['captures'].append(capture)
                if role=='sdk34-baseline':
                    reference=audio;refmeta=meta
                    observer.accept(case,'reference',source,reference,{'normalized_controls':meta['normalized_controls'],'actual_library_role':role})
                    context_path=scratch/'quality'/(case['id']+'-reference-context.json')
                    context=json.loads(context_path.read_text())
                    record['reference_context']={'raw_sha256':sha256(context_path),'frozen_before_candidate_output':True,'harmonic_plan':q.harmonic_plan(case,FRAMES,RATE)}
                    write_json(OUT/'reference-context.compact.json',c['compact_quality'](context))
                    write_json(OUT/'result.json',record)
                else:
                    candidate=audio
                    relevant=('schema','rate','block','frames','latency_samples','timed','clock','normalized_controls','fp_environment')
                    record['controls_and_relevant_metadata_exact']=all(meta[k]==refmeta[k]for k in relevant)
                    assert record['controls_and_relevant_metadata_exact']
                    observer.accept(case,'candidate',source,candidate,{'normalized_controls':meta['normalized_controls'],'actual_library_role':role})
                audio=None
            raw=scratch/'quality'/(case['id']+'-quality.json');report=json.loads(raw.read_text())
            compact=c['compact_quality'](report)
            write_json(OUT/'first-case-quality.compact.json',compact)
            record.update(status='required_quality_gate_failed_stopped'if not report['pass']else'first_case_passed_checkpoint_only',
                          pass_first_case=report['pass'],numeric_pass=report['numeric']['pass'],spectral_pass=report['spectral']['pass'],
                          complete_output_bytes_exact=report['exact_complete_output'],raw_quality_sha256_before_compaction=sha256(raw),
                          compact_quality=ident(OUT/'first-case-quality.compact.json'),
                          numerical_failure_count=len(report['numeric']['failures']),spectral_failure_count=len(report['spectral']['failures']),
                          first_required_failure=(report['numeric']['failures']+report['spectral']['failures']or[None])[0],
                          completed_original20_cases=1,remaining_original20_cases_not_run=19)
            assert bind()==plan['binding']
    except BaseException as error:
        record.update(status='execution_or_binding_failure_retained',error=repr(error));raise
    finally:
        source=reference=candidate=observer=None
        record.update(ended_unix=time.time(),owned_workspace_removed=scratch is not None and not scratch.exists(),
            cleanup='DSP Lab workspace removed generated synthetic arrays, probe executable, raw metadata, dense quality/calibration intermediates. Only plan, hashes, controls, scalar/failure/worst-support metrics and compact reference-only context retained.')
        write_json(OUT/'result.json',record)
    print(json.dumps({k:record[k]for k in ('status','numeric_pass','spectral_pass','numerical_failure_count','spectral_failure_count','first_required_failure')}))

if __name__=='__main__':
    if sys.argv[1:]==['prepare']:prepare()
    elif sys.argv[1:]==['run-first']:run_first()
    else:raise SystemExit('prepare | run-first')
