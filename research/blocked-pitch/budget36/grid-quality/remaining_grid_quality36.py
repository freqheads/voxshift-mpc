"""Continue the declared original20 order; preserve the first-case checkpoint."""
from pathlib import Path
import importlib.util
import json
import sys
import time

sys.dont_write_bytecode=True
OUT=Path('/private/tmp/voxshift-budget36/grid-quality36')
spec=importlib.util.spec_from_file_location('grid36_initial_recipe',OUT/'grid_quality36.py')
initial=importlib.util.module_from_spec(spec);spec.loader.exec_module(initial)
np=initial.np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms,band_energy_db,harmonic_levels
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.waveform import compare,stats
from dsp_lab.provenance import sha256,write_json
from dsp_lab.signals import time_axis,tone,stereo
from dsp_lab.workspace import audio_workspace,run_case
import hashlib

def write(record):write_json(OUT/'remaining-progress.json',record)

def main():
    plan=json.loads((OUT/'plan.json').read_text())
    checkpoint=json.loads((OUT/'result.json').read_text())
    assert checkpoint['status']=='first_case_passed_checkpoint_only' and checkpoint['pass_first_case']
    assert checkpoint['complete_output_bytes_exact'] and checkpoint['calibration']['pass'] and checkpoint['calibration']['spectral_pass']
    assert initial.bind()==plan['binding'] and initial.ident(OUT/'grid_quality36.py')==plan['driver']
    assert not (OUT/'remaining-progress.json').exists()
    q=initial.quality();g=initial.generators(q);c=initial.compactors(q)
    declared=g['cases']();assert len(declared)==20
    statuses=[{'case':case['id'],'status':'passed_initial_checkpoint','quality_pass':True,'complete_output_bytes_exact':True,
               'receipt':initial.ident(OUT/'result.json')}if index==0 else {'case':case['id'],'status':'not_executed'}for index,case in enumerate(declared)]
    record={'schema':'voxshift-grid36-remaining-original-order-progress-v1','status':'running','started_unix':time.time(),
            'scope':plan['scope'],'plan':initial.ident(OUT/'plan.json'),'initial_checkpoint':initial.ident(OUT/'result.json'),
            'binding':plan['binding'],'driver':initial.ident(Path(__file__)),'original20_statuses':statuses,
            'calibration_reuse':{'receipt':initial.ident(OUT/'result.json'),'pass':True,
               'reason':'Same bound unchanged source bodies and shared metric bytes; use the completed eight scalar/twenty spectral controls without duplicating calibration.'},
            'policy':'Original order and exact input hashes, thresholds and reference-only masks unchanged. First required gate failure stops further captures.',
            'new_scope_not_historical_admission':True,'executed_original_cases':1,'complete_exact_cases':1}
    write(record);scratch=None;source=reference=candidate=None
    try:
        with audio_workspace() as scratch:
            record['owned_workspace']=str(scratch)
            # Reuse only the existing named pure observer bodies. No historical
            # readiness, cohort, calibration or admission entry point is called.
            numeric=q.functions(q.SCALAR,q.SCALAR_NAMES,dict(np=np,rms=rms,windowed_residual_metrics=windowed_residual_metrics,compare=compare,stats=stats))
            spectral=q.functions(q.SPECTRAL,q.SPECTRAL_NAMES,dict(np=np,rms=rms,band_energy_db=band_energy_db,harmonic_levels=harmonic_levels,
                time_axis=time_axis,tone=tone,stereo=stereo,write_json=write_json,hashlib=hashlib,OWN=scratch))
            policy=json.loads(q.POLICY.read_text())
            probe=scratch/'existing-telemetry-probe'
            command=[str(initial.COMPILER),'-std=c++17','-O2','-I'+str(initial.BASE/'dsp-lab/src/dsp_lab/include'),str(initial.PROBE),'-o',str(probe)]
            built=run_case(command,capture_output=True,text=True,timeout=120)
            record['probe_build']={'actual_argv':list(built.args),'returncode':built.returncode,'stdout':built.stdout,'stderr':built.stderr}
            built.check_returncode();record['probe_build']['binary_sha256']=sha256(probe);write(record)
            stopped=False
            for index,case in enumerate(declared[1:],1):
                assert initial.bind()==plan['binding']
                status=statuses[index];status.update(status='running',captures=[]);write(record)
                source=reference=candidate=None;numeric_context=spectral_context=None
                with audio_workspace() as case_scratch:
                    try:
                        source=g['source'](case)
                        assert initial.digest(source)==plan['original20_order_and_inputs'][index]['generated_synthetic_sha256']
                        refmeta=None
                        for role,library in initial.LIBRARIES.items():
                            assert initial.bind()==plan['binding']
                            metadata=case_scratch/(role+'.json')
                            argv=[str(probe),str(library),str(initial.RATE),str(initial.BLOCK),str(metadata),str(case['pitch']),str(case['formant']),'0',str(case['drive']),str(case['mode']),str(case['mix']),str(case['bypass']),str(case['link']),str(case['output'])]
                            audio=render_float32(argv,source,timeout=120);meta=json.loads(metadata.read_text())
                            assert (meta['rate'],meta['block'],meta['frames'],meta['latency_samples'],meta['timed'])==(initial.RATE,initial.BLOCK,initial.FRAMES,0,False)
                            assert meta['fp_environment']['all_observed_round_to_nearest'] and meta['fp_environment']['observed_caller_fpcr_preserved']
                            status['captures'].append({'role':role,'actual_argv':argv,'input_sha256':initial.digest(source),'output_sha256':initial.digest(audio),
                                'output_bytes':audio.nbytes,'raw_metadata_sha256':sha256(metadata),'metadata':{k:v for k,v in meta.items()if k not in ('callbacks','cpu_boundaries')},
                                'omitted_untimed_callback_rows':len(meta['callbacks'])})
                            if role=='sdk34-baseline':
                                reference=audio;refmeta=meta
                                numeric_context=numeric['context'](source,reference,initial.RATE)
                                spectral_context=spectral['reference_context'](source,reference,initial.RATE,None,q.harmonic_plan(case,len(reference),initial.RATE))
                                context={'schema':'voxshift-grid36-reference-only-context-v1','case':case,'numeric':numeric_context,'spectral':spectral_context,
                                    'before_candidate_output_access':True,'source_sha256':initial.digest(source),'reference_sha256':initial.digest(reference)}
                                raw_context=case_scratch/'reference-context.json';write_json(raw_context,context)
                                context_file=OUT/(case['id']+'-reference-context.compact.json');write_json(context_file,c['compact_quality'](context))
                                status['reference_context']={'raw_sha256':sha256(raw_context),'compact':initial.ident(context_file),'frozen_before_candidate_output':True}
                                write(record)
                            else:
                                candidate=audio
                                keys=('schema','rate','block','frames','latency_samples','timed','clock','normalized_controls','fp_environment')
                                status['controls_and_relevant_metadata_exact']=all(meta[key]==refmeta[key]for key in keys)
                                assert status['controls_and_relevant_metadata_exact']
                            audio=None
                        numeric_result=numeric['numeric_report'](reference,candidate,numeric_context,initial.RATE,policy)
                        spectral_result=spectral['apply_gate'](candidate,initial.RATE,spectral_context)
                        report={'schema':'voxshift-grid36-new-scope-unfitted-case-v1','case':case,'reference_context':status['reference_context'],
                            'numeric':numeric_result,'spectral':spectral_result,'complete_output_bytes_exact':reference.tobytes()==candidate.tobytes(),
                            'pass':bool(numeric_result['pass'] and spectral_result['pass'])}
                        raw=case_scratch/'quality.json';write_json(raw,report)
                        compact=OUT/(case['id']+'-quality.compact.json');write_json(compact,c['compact_quality'](report))
                        status.update(status='passed'if report['pass']else'required_gate_failed',quality_pass=report['pass'],numeric_pass=numeric_result['pass'],spectral_pass=spectral_result['pass'],
                            complete_output_bytes_exact=report['complete_output_bytes_exact'],compact_quality=initial.ident(compact),raw_quality_sha256=sha256(raw),
                            numerical_failure_count=len(numeric_result['failures']),spectral_failure_count=len(spectral_result['failures']),
                            first_required_failure=(numeric_result['failures']+spectral_result['failures']or[None])[0])
                        if not report['pass']:stopped=True
                    finally:
                        source=reference=candidate=numeric_context=spectral_context=None
                status['case_workspace_removed']=not case_scratch.exists()
                record['executed_original_cases']=sum(row['status']in('passed_initial_checkpoint','passed','required_gate_failed')for row in statuses)
                record['complete_exact_cases']=sum(bool(row.get('complete_output_bytes_exact'))for row in statuses)
                write(record);print(case['id']+' '+status['status'],flush=True)
                if stopped:break
        assert initial.bind()==plan['binding']
        record['status']='stopped_at_first_required_quality_failure'if stopped else'all20_original_cases_passed_new_grid_scope'
        record['remaining_not_executed']=[row['case']for row in statuses if row['status']=='not_executed']
    except BaseException as error:
        record.update(status='execution_or_binding_failure_retained',error=repr(error));raise
    finally:
        source=reference=candidate=None
        record.update(ended_unix=time.time(),owned_workspace_removed=scratch is not None and not scratch.exists(),
            initial_checkpoint_unchanged=initial.ident(OUT/'result.json')==record['initial_checkpoint'],
            cleanup='Per-case generated input/output arrays, raw/dense observer/metadata scratch and the outer probe executable were removed by DSP Lab audio_workspace. Original initial checkpoint is unchanged; all pending cases remain explicitly unexecuted.')
        write(record)

if __name__=='__main__':main()
