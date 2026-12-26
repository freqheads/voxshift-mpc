"""Fixed native-only port of the completed snapshot32 witness transport/checks."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.metrics import rms
from dsp_lab.provenance import ArtifactSnapshot,sha256,toolchain,write_json
from dsp_lab.quality import windowed_residual_metrics
from dsp_lab.waveform import compare,stats
from dsp_lab.workspace import audio_workspace,run_case

OUT=Path(__file__).resolve().parent
RESULTS=OUT/'native-witness-results34'
PLAN=OUT/'native-witness-plan34.json'


def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def load_module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def require(condition,message):
    if not condition: raise ValueError(message)


def check_diagnostic(d,role,forced=False):
    candidate=role.startswith('candidate34')
    expected={'schema':'voxshift34-actual-active-member-witness-v1','passed':not forced,
        'selector':6 if candidate else 5,'snapshot':1,'startup_macro':1,'profile':3,
        'cache31_combination':False,'actual_active_type_exact':True,'frames':11025,'rate':44100,
        'floats_per_frame':10,'output_and_eight_stems_bytes':441000,
        'layout':['periodicL','periodicR','innovationL','innovationR','wetL','wetR','dryL','dryR','left','right'],
        'finite_output':True,'actual_adaptive_active':True,'legacy_yin_samples':0,'yin_samples':11025,
        'yin_estimate_sample':11011,'yin_queries':333,'required_history':1383,'window':704,
        'minimum_lag':45,'maximum_lag':678,'actual_clock_exact':True,'actual_published_result_bits_exact':True,
        'member_state_reset_valid':True,'layout_in_owner_bounds':True,'latency_samples':0,
        'model_failures':0,'filter_failures':0,'future_reads':0,'stale_reads':0,
        'forced_allocation_control':forced,'shared_backend_encoding':None}
    if candidate:
        expected.update(actual_active_type='dsp_lab::runtime::experimental::BlockedRollingYin8',block_size=8,
            compiled_lanes=4 if platform.machine().lower() in ('arm64','aarch64') else 1,
            preservesAccumulatorSequence=False,state_scope='public_result_and_listed_private_members',
            actual_phase_exact=True,member_storage_stable_across_reset=True)
    else:
        expected.update(actual_active_type='NeumaierRollingYin<neon4SoATwoSumInterleaved4,deferred8,deferred8>',
            block_size=None,compiled_lanes=None,preservesAccumulatorSequence=None,state_scope='public_result_only',
            actual_phase_exact=None,member_storage_stable_across_reset=None,initial_state=None,active_state=None,reset_state=None)
    for key,value in expected.items(): require(key in d and d[key]==value,'Witness diagnostic differs: '+key)
    for key in ('pitch_updates','model_updates','target_updates'): require(isinstance(d.get(key),int) and d[key]>0,'Inactive witness: '+key)
    for key in ('tick_allocations','tick_frees','reset_allocations','reset_frees'):
        require(isinstance(d.get(key),int) and (d[key]>0 if forced else d[key]==0),'Allocation witness differs: '+key)
    require(d['tick_allocations']==d['tick_frees'] and d['reset_allocations']==d['reset_frees'],'Allocation positive-control balance')
    for owner in ('engine','adaptive','active_yin'):
        size,alignment=d.get(owner+'_bytes'),d.get(owner+'_align')
        require(isinstance(size,int) and size>0 and isinstance(alignment,int) and alignment>0 and alignment&(alignment-1)==0,'Actual owner layout invalid')
    for key in ('adaptive_member_offset','yin_member_offset','crossings_member_offset'):
        require(isinstance(d.get(key),int) and d[key]>=0,'Actual member offset invalid')
    require(d['adaptive_member_offset']+d['adaptive_bytes']<=d['engine_bytes'] and
        d['yin_member_offset']+d['active_yin_bytes']<=d['adaptive_bytes'] and
        d['crossings_member_offset']<d['adaptive_bytes'],'Actual member outside owner')
    require(d['adaptive_member_offset']%d['adaptive_align']==0 and d['yin_member_offset']%d['active_yin_align']==0,'Actual member alignment invalid')
    if candidate:
        states=[d['initial_state'],d['active_state'],d['reset_state']]
        for index,state in enumerate(states):
            expected_state={'ring_count':1392,'ring_write':1281,'phase':1,'since_estimate':14} if index==1 else {'ring_count':0,'ring_write':0,'phase':0,'since_estimate':0,'nonzero_energy_terms':0}
            for key,value in expected_state.items(): require(state.get(key)==value,'Actual blocked member state differs: '+key)
            require(state.get('expected_shapes') is True and state.get('reset_vector_values') is (index!=1),'Actual blocked reset/vector state')
            require(isinstance(state.get('vectors'),list) and len(state['vectors'])==5,'Actual blocked vector inventory')
            for vector,size in zip(state['vectors'],(1392,680,680,680,680)):
                require(vector.get('size')==size and isinstance(vector.get('capacity'),int) and vector['capacity']>=size and
                    isinstance(vector.get('data_address'),int) and vector['data_address']>0,'Actual blocked vector layout')
        require(isinstance(states[1].get('nonzero_energy_terms'),int) and 0<states[1]['nonzero_energy_terms']<=704,'Actual blocked energy activity')
        require(states[0]['vectors']==states[1]['vectors']==states[2]['vectors'],'Actual member vector storage moved')
    return True


def bind(plan):
    with ArtifactSnapshot() as view:
        def checked(row):
            require(view.identity(row['path'])==row,'Bound witness input identity changed')
            return view.read_json(row['path'])
        runtime=checked(plan['runtime_binding']);sdk=checked(plan['sdk_build']);compiled=checked(plan['compile_summary'])
        require(toolchain()==plan['package']==runtime['package'],'Actual published witness package differs')
        require(get_include().resolve()==Path(runtime['include']).resolve() and Path(sys.prefix).resolve()==Path(runtime['environment']).resolve(),'Actual published witness environment differs')
        require(view.identity(sys.executable)==runtime['python'],'Actual witness interpreter differs')
        headers={p.name:view.sha256(p) for p in sorted((get_include()/'dsp_lab').glob('*.hpp'))}
        require(len(headers)==60 and headers==runtime['headers60'],'Actual published header60 differs')
        modules={name:view.sha256(get_include().parent/(name+'.py')) for name in ('cpp','provenance','workspace','metrics','quality','waveform')}
        require(all(modules[name]==digest for name,digest in runtime['python_modules'].items()),'Actual published build/provenance APIs differ')
        for path,digest in plan['required_sources'].items(): require(view.sha256(path)==digest,'Frozen witness/policy source changed')
        require(sdk['status']=='built_candidate_only_no_audio_no_timing' and sdk['bindings_unchanged'] and sdk['owned_compiler_cache_removed'],'Admitted SDK build differs')
        require(compiled['status']=='compiled_only_not_executed' and compiled['actual_builds']==12,'Admitted compilation summary differs')
        binaries={}
        expected={role+'-'+target for role in ('baseline32','candidate34','candidate34-forced') for target in ('native','arm64')}
        for contraction,row in plan['compile_receipts'].items():
            receipt=checked(row)
            require(receipt['status']=='built_actual_active_member_witnesses_not_executed' and receipt['bindings_unchanged'] and
                receipt['owned_compiler_cache_removed'] and receipt['sdk_build34']==plan['sdk_build'] and receipt['before']['package']==plan['package'] and
                set(receipt['builds'])==expected,'Actual witness compile role/binding differs')
            for key,entry in receipt['builds'].items():
                require(entry['returncode']==0 and view.identity(entry['binary']['path'])==entry['binary'] and
                    view.identity(entry['dependency_file']['path'])==entry['dependency_file'],'Actual witness binary/dependency differs')
                for path,digest in entry['compiled_dependencies'].items(): require(view.sha256(path)==digest,'Actual compiled witness source dependency changed')
                binaries[contraction+'-'+key]={'binary':entry['binary'],'dependency_file':entry['dependency_file'],
                    'compiled_dependencies':entry['compiled_dependencies'],'compiled_receipt':row,'target':entry['target'],
                    'runtime_role':entry['runtime_role'],'definitions28':entry['definitions28']}
        require(len(binaries)==12,'All12 compiled witnesses must be bound')
        return {'runtime_binding':plan['runtime_binding'],'sdk_build':plan['sdk_build'],'compile_summary':plan['compile_summary'],
            'compile_receipts':plan['compile_receipts'],'package':plan['package'],'headers60':headers,'python_modules':modules,
            'numpy_version':np.__version__,'binaries':binaries,
            'required_sources':plan['required_sources']}


def main():
    require(sys.argv[1:]==['--root-authorized-native-only'],'Root native witness authorization required')
    release=json.loads((OUT/'execution-release34.json').read_text())
    require(release.get('authorized') is True and 'native-witness-run' in release.get('allowed_stages',[]),'Native witness stage is not released')
    freeze=release.get('native_run_source_freeze')
    require(isinstance(freeze,dict) and ident(freeze['path'])==freeze and Path(freeze['path']).resolve()==OUT/'native-witness-source-freeze-sha256.txt','Reviewed native source freeze required')
    for line in Path(freeze['path']).read_text().splitlines():
        digest,relative=line.split('  ',1);require(sha256(OUT/relative)==digest,'Reviewed native runner source changed')
    plan=json.loads(PLAN.read_text())
    require(release.get('admitted_witness_compilations')==plan['compile_receipts'],'Root-admitted witness receipts required')
    require(sys.byteorder=='little','Native fixture byte order must be little endian')
    common=load_module(OUT/'common34.py','blocked34_native_common');context=common.prepared('native-witness-run')
    RESULTS.mkdir(exist_ok=False);summary=RESULTS/'summary.json'
    report={'schema':'voxshift-blocked34-native-witness-run-v1','target':'native','status':'running','pass':False,
        'plan':ident(PLAN),'native_source_freeze':freeze,'driver':ident(__file__),'driver_argv':[sys.executable,*sys.argv],
        'driver_process_evidence':'Self-observed interpreter/sys.argv; actual parent argv/exit are retained separately in '+plan['external_parent_process']+'.',
        'source_context':context,'normal_rows':{},'forced_controls':{},'comparisons':{},'cleanup_passed':False,
        'finalized_after_cleanup':False,'scope':plan['scope']}
    write_json(summary,report);failure=None
    def save(): write_json(summary,report)
    def run_one(contraction,role,replay,forced,binding):
        key=contraction+'-'+role;binary=binding['binaries'][key+'-native']
        require(binary['target']=='native','Only native witness binaries may execute')
        label=key+'-'+str(replay);log=RESULTS/(label+'.stderr.log')
        entry={'argv':[binary['binary']['path']],'binary':binary['binary'],'compiled_receipt':binary['compiled_receipt'],
            'transport':'dsp_lab.workspace.run_case','scratch_removed':False,'returncode':None}
        row={'contraction':contraction,'role':role,'binary':binary['binary'],'compiled_receipt':binary['compiled_receipt'],'runs':[]}
        target=report['forced_controls'].setdefault(key,row) if forced else report['normal_rows'].setdefault(key,row)
        target['runs'].append(entry);save();scratch=None
        try:
            require(bind(plan)==binding,'Bound native cohort changed before child')
            with audio_workspace() as scratch:
                stdout=scratch/'complete10.f32'
                try:
                    with stdout.open('wb') as output,log.open('wb') as errors:
                        ran=run_case(entry['argv'],stdout=output,stderr=errors,timeout=240,
                            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1'))
                except BaseException:
                    if log.exists(): entry.update(stderr=ident(log),stderr_text=log.read_text(errors='replace'))
                    if stdout.exists(): entry['stdout_before_cleanup']={**ident(stdout),'bytes':stdout.stat().st_size}
                    save();raise
                entry.update(actual_completed_process_args=list(ran.args),returncode=ran.returncode,
                    stderr=ident(log),stderr_text=log.read_text(),stdout_before_cleanup={**ident(stdout),'bytes':stdout.stat().st_size})
                save()
                diagnostics=[json.loads(line) for line in log.read_text().splitlines() if line.startswith('{')]
                if len(diagnostics)==1: entry['diagnostic']=diagnostics[0]
                save()
                require(list(ran.args)==entry['argv'] and ran.returncode==(23 if forced else 0),'Native witness process exit/argv differs')
                require(len(diagnostics)==1,'Exactly one actual witness diagnostic required')
                check_diagnostic(entry['diagnostic'],role,forced)
                require(stdout.stat().st_size==441000,'Complete native witness byte length differs')
                samples=np.fromfile(stdout,dtype='<f4').reshape(11025,10)
                require(np.isfinite(samples).all(),'Native witness is not finite10cols')
                entry.update(finite_shape=[11025,10],output_sha256=hashlib.sha256(samples[:,8:10].tobytes()).hexdigest(),
                    raw_dry_sha256=hashlib.sha256(samples[:,6:8].tobytes()).hexdigest(),diagnostic_gate_pass=True)
                if forced: target.update({'expected_exit':23,'positive_allocation_control':True,'pass':True})
                save();return samples
        except BaseException as error:
            entry['error']=repr(error);raise
        finally:
            entry['scratch_removed']=scratch is not None and not scratch.exists();save()
    try:
        report['before']=bind(plan);save()
        adapter=load_module(plan['numeric_adapter'],'blocked34_native_numeric_adapter')
        numeric=adapter.functions(Path(plan['numeric_source']),adapter.SCALAR_NAMES,
            dict(np=np,rms=rms,windowed_residual_metrics=windowed_residual_metrics,compare=compare,stats=stats))
        policy=json.loads(Path(plan['numeric_policy']).read_text())
        calibration_source=load_module(plan['numeric_calibration_source'],'blocked34_existing_numeric_calibration')
        calibration=calibration_source.calibration(numeric,policy);calibration_path=RESULTS/'numeric-calibration.json'
        write_json(calibration_path,calibration);report['numeric_calibration']={**ident(calibration_path),'pass':calibration['pass']};save()
        require(calibration['pass'],'Existing numeric calibration failed before native outputs')
        for contraction in plan['contractions']:
            streams={};reference=candidate=forced_samples=None
            try:
                for role in plan['normal_roles']:
                    key=contraction+'-'+role
                    for replay in range(2):
                        samples=run_one(contraction,role,replay,False,report['before'])
                        if replay==0: streams[role]=samples
                        else:
                            same=streams[role].tobytes()==samples.tobytes()
                            report['normal_rows'][key].update({'own_replay_all10_bits_exact':same,'pass':same})
                            require(same,'Same-native complete10 replay differs');samples=None
                    if role=='baseline32':
                        reference=streams[role];frozen_context=numeric['context'](reference[:,6:8],reference[:,8:10],44100)
                        path=RESULTS/(contraction+'-reference-context.json')
                        write_json(path,{'before_candidate_output_access':True,'context':frozen_context,
                            'source':'Reference raw sanitized dry stems6:8','reference_run':report['normal_rows'][key]['runs'][0]})
                        report['comparisons'][contraction]={'reference_context':ident(path)};save()
                reference,candidate=streams['baseline32'],streams['candidate34']
                numeric_report=numeric['numeric_report'](reference[:,8:10],candidate[:,8:10],frozen_context,44100,policy)
                path=RESULTS/(contraction+'-numeric.json');write_json(path,numeric_report)
                dry=reference[:,6:8].tobytes()==candidate[:,6:8].tobytes()
                report['comparisons'][contraction].update({'numeric':{**ident(path),'pass':numeric_report['pass']},
                    'raw_dry_bits_exact':dry,'cross_role_output_exact_descriptive':reference[:,8:10].tobytes()==candidate[:,8:10].tobytes(),
                    'pass':bool(numeric_report['pass'] and dry)});save()
                require(report['comparisons'][contraction]['pass'],'Frozen native numeric/raw-dry gate failed')
                forced_samples=run_one(contraction,plan['forced_role'],0,True,report['before']);forced_samples=None
            finally:
                streams.clear();samples=reference=candidate=forced_samples=None
        require(set(report['normal_rows'])==set(plan['normal_row_keys']) and set(report['forced_controls'])==set(plan['forced_control_keys']),'All native normal and forced rows required')
        require(sum(len(row['runs']) for row in [*report['normal_rows'].values(),*report['forced_controls'].values()])==10,'Exactly10 native processes required')
    except BaseException as error:
        failure=error;report['error']=repr(error)
    finally:
        try:
            report['after']=bind(plan);report['bindings_unchanged']=report.get('before')==report['after']
            require(report['bindings_unchanged'],'Native cohort binding changed after children')
            report['source_context_after']=common.prepared('native-witness-run')
            require(report['source_context_after']==context,'Native SDK/runtime/compiler context changed')
        except BaseException as error:
            report['final_binding_error']=repr(error)
            if failure is None: failure=error
        runs=[run for row in [*report['normal_rows'].values(),*report['forced_controls'].values()] for run in row['runs']]
        report['cleanup_passed']=all(run['scratch_removed'] for run in runs)
        if not report['cleanup_passed'] and failure is None: failure=RuntimeError('Owned native scratch cleanup failed')
        report['finalized_after_cleanup']=True;report['pass']=failure is None
        report['status']='completed_native_witness_only' if failure is None else 'failed_native_witness_retained'
        if failure is not None: report['error']=repr(failure)
        save()
    if failure is not None: raise failure
    print(summary)


if __name__=='__main__': main()
