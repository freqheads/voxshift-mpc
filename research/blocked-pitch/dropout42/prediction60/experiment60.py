"""Causal current-input prediction ablation over literal current2cd.

Three roles preserve all model reads, gain recurrences, phase, tables and the
periodic term. Only the subtracted predictor changes in the two diagnostic
oracles. This is a source/prediction intervention, not a quality/release fix.
The existing transient57 Float host/169-field observer and DSP Lab own the
transport, signals, builds/process bounds, provenance and scratch lifecycle.

Primary scope: exactly12 full04/06 captures, six builds, production FP. Six
short synthetic TRACE1 and nine TRACE0 identity/Mix0/Bypass controls use the
same binaries. Every capture is once, all under one300s outer window. Private
audio stays local; no key/reference/device/install/default/Git operation.
"""
from pathlib import Path
import argparse, copy, hashlib, importlib.util, json, math, os, resource
import shutil, signal, sys, time, warnings
import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;ROOT=DROP.parents[2]
OWN=ROOT/'evidence/blocked-pitch/dropout42';SOURCE=Path('plugins/VoxShift/src')
OLD=DROP/'target-power58';FULL=DROP/'production-released-entry56-vocals';TRANSIENT=DROP/'transient57'
BASE_PLAN=OWN/'target-power58-natural-completion-plan04/plan.json'
OLD_RESULT=OWN/'target-power58-natural-run01/result.json'
OLD_RESULT_SHA='21ca37f79878686c53e852888ed4b15d4400ac871b7db3ef7b5fc4befb4df46d'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8';RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
BASE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
ALLOWED=[stem+'_'+channel for stem in ('innovation','wet','output') for channel in ('l','r')]
WIDTHS=(441,882,2205)
CONTINUITY_WIDTHS=(441,2205)
ROLES=[dict(id='literal2cd',selector=0,candidate=False),
       dict(id='currentInputWithGain',selector=1,candidate=True),
       dict(id='currentInputNoPredictionGain',selector=2,candidate=True)]


def need(ok,message):
    if not ok:raise ValueError(message)


def ident(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module


def modules():
    full=load(FULL/'vocals56.py','prediction60_full56')
    summary,_,_=load(TRANSIENT/'transient57.py','prediction60_transient57').setup()
    return dict(full=full,summary=summary,inv=load(full.LOADING,'prediction60_inventory'),
        dependencies=load(full.BRIDGE,'prediction60_dependencies'),
        hasher=load(full.HASHER,'prediction60_hasher'),
        old=load(OLD/'natural58.py','prediction60_existing_metrics'),
        executor=load(OLD/'execute_natural58.py','prediction60_existing_table_summary'),
        levels=load(DROP/'confidence_release42.py','prediction60_existing_levels'))


def smoke_checks(columns,m):
    """Small in-memory metric/schema compatibility check, never a host run."""
    index={name:at for at,name in enumerate(columns)};n=5003;t=time_axis(44100,n)
    source=np.ascontiguousarray(stereo(tone(t,220,.2),tone(t,220,.18)),dtype='<f4')
    data=np.zeros((n,len(columns)),dtype=np.float64)
    for at,ch in enumerate(('l','r')):
        for name,scale in (('dry',1.),('periodic',.6),('innovation',.4),('wet',1.),('output',.7)):
            data[:,index[name+'_'+ch]]=source[:,at].astype(np.float64)*scale
    cross={str(width):cross_rows(source,data,index,0,n,width) for width in WIDTHS}
    continuous={str(width):m['old'].metric_summary(m['levels'].level_windows(source,data,index,width)) for width in CONTINUITY_WIDTHS}
    need(tuple(m['levels'].LEVEL_WINDOWS)==CONTINUITY_WIDTHS,'Existing continuity API width contract changed')
    need(len(columns)==169 and len(ALLOWED)==6 and all(len(value['channels']['l'])==math.ceil(n/int(width))
        and value['partial_frames']==n%int(width) for width,value in cross.items()),'Fixed cross-energy/schema smoke failed')
    need(all(cell['count']>0 and cell['all_finite'] for value in continuous.values() for stem in value.values() for cell in stem.values()),
         'Supported continuity API returned empty/nonfinite smoke cells')
    return dict(status='in_memory_metric_schema_smoke_passed',frames=n,columns=len(columns),
        capture_count=0,audio_file_read=False,host_called=False,cross_widths=list(WIDTHS),continuity_widths=list(CONTINUITY_WIDTHS),
        cross_row_counts={width:{ch:len(rows) for ch,rows in value['channels'].items()} for width,value in cross.items()},
        continuity=continuous,sidecar_columns=5)


def prepare(args):
    need(toolchain()['source_commit']==TOOLS and not toolchain().get('editable_install'),'Immutable tools316 required')
    need(sha256(OLD_RESULT)==OLD_RESULT_SHA,'Retained production baseline changed')
    m=modules();old=json.loads(BASE_PLAN.read_text());sourceplan=json.loads((HERE/'source-plan.json').read_text())
    need(old['runtime_source_commit']==RUNTIME and len(old['header_inventory'])==65 and len(old['flags'])==32,
         'Exact full32/runtime58/65 required')
    need(m['inv'].inventory(Path(old['source_snapshot']))==old['baseline_inventory']
         and sha256(Path(old['source_snapshot'])/'LowLatencyVoiceEngine.h')==BASE_SHA
         and m['inv'].inventory(Path(old['include']))==old['header_inventory'],'Literal2cd/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned prediction60 plan required');out.mkdir()
    freeze=out/'freeze';freeze.mkdir();source=freeze/'source';shutil.copytree(old['source_snapshot'],source)
    include=freeze/'include';shutil.copytree(old['include'],include)
    candidate=freeze/'candidate/LowLatencyVoiceEngine.h';candidate.parent.mkdir();shutil.copyfile(HERE/'src/LowLatencyVoiceEngine.h',candidate)
    probe=freeze/'observer60.cpp';shutil.copyfile(HERE/'observer60.cpp',probe)
    candidate_inventory=copy.deepcopy(old['baseline_inventory'])
    candidate_inventory['LowLatencyVoiceEngine.h']={key:ident(candidate)[key] for key in ('sha256','bytes')}
    inputs=[Path(__file__),HERE/'src/LowLatencyVoiceEngine.h',HERE/'source-plan.json',HERE/'CONTRACT.md',
        HERE/'observer60.py',HERE/'observer60.cpp',FULL/'vocals56.py',FULL/'observer56.py',FULL/'observer56.cpp',FULL/'columns.json',
        TRANSIENT/'transient57.py',TRANSIENT/'observer57.py',TRANSIENT/'observer57.cpp',OLD/'natural58.py',OLD/'execute_natural58.py',
        DROP/'confidence_release42.py',DROP/'gain_time42.py',m['full'].LOADING,m['full'].BRIDGE,m['full'].HASHER,BASE_PLAN,OLD_RESULT]
    observer=load(HERE/'observer60.py','prediction60_observer_generator')
    need(probe.read_text()==observer.build((TRANSIENT/'observer57.cpp').read_text()),'Exact prediction60 generated observer required')
    prior=json.loads(OLD_RESULT.read_text());references={}
    for case in prior['cases']:
        if case['arithmetic']=='production' and 'clean2cd' in case['roles']:
            role=case['roles']['clean2cd'];references[case['id']]=dict(
                complete_PCM_sha256=role['complete_PCM_sha256'],all169_hash=role['all169_hash'],
                model_table_bytes=role['model_table_bytes'],coverage=role['coverage'],
                metadata=[c['metadata'] for c in case['captures'] if c['role']=='clean2cd'])
    need(sorted(references)==['splice-04','splice-06'],'Both original production baselines required')
    synthetic=[dict(id=name,carrier_hz=220,harmonics=6,amplitude=.22,
        harmonic_gains=[1.,.5,1/3,.25,.2,1/6],right_gain=.9,body_frames=88200,
        AM_frequency_hz=5,AM_offset=.65 if name=='AM5Hz' else 1.,AM_depth=.35 if name=='AM5Hz' else 0.,
        suffix_frames=44100,steady_start=26460,steady_stop=79380,complete_cycle_frames=8820,
        steady_source_cycles=264,nominal_shifted_cycles=132,steady_AM_cycles=6) for name in ('stationary220','AM5Hz')]
    controls=[dict(id='identity',changes={1:.5,2:.5},expected='Float(source*acceptedOutputGain)'),
        dict(id='Mix0',changes={6:0.},expected='Float(source*acceptedOutputGain)'),
        dict(id='Bypass1',changes={7:1.},expected='sourceFloat_exact')]
    exports=args.exports.resolve();need(exports.is_relative_to(ROOT/'measurements') and not exports.exists(),
        'Fresh local measurements export root required; no private audio transfer')
    smoke=smoke_checks(old['columns'],m);write_json(out/'metric-schema-smoke.json',smoke)
    plan=dict(schema='voxshift-prediction60-causal-plan-v1',recipe=ident(__file__),status='prepared_no_build_decode_capture',
        sources=[ident(path) for path in inputs],source_plan=ident(HERE/'source-plan.json'),contract=ident(HERE/'CONTRACT.md'),
        sourceplan=sourceplan,tools=toolchain(),source_snapshot=str(source),baseline_inventory=old['baseline_inventory'],
        candidate=ident(candidate),candidate_inventory=candidate_inventory,include=str(include),header_inventory=old['header_inventory'],
        runtime_source_commit=RUNTIME,flags=old['flags'],compiler=old['compiler'],compiler_system_include=old['compiler_system_include'],
        base_sdk=old['base_sdk'],support_inventory=old['support_inventory'],probe=ident(probe),columns=old['columns'],
        sidecar_fields=['frame','original_predicted_l','used_predicted_l','original_predicted_r','used_predicted_r'],
        roles=ROLES,TRACE_variants=[0,1],FP=dict(id='production',extra_flags=[]),fixtures=old['fixtures'],
        runtime=old['runtime'],references=references,primary_capture_count=12,build_count=6,
        metric_schema_smoke=ident(out/'metric-schema-smoke.json'),
        synthetic=synthetic,synthetic_trace_variants=[1],synthetic_capture_count=6,
        contract_controls=controls,contract_trace_variants=[0],contract_capture_count=9,total_capture_count=27,
        invariant_columns=[name for name in old['columns'] if name not in ALLOWED],allowed_columns=ALLOWED,
        invariants=['Literal2cd whole169 trace and complete paddedPCM equal retained production baseline',
            'Each primary role TRACE0/1 completePCM exact',
            'All163 original columns other than innovation/wet/output are bitexact between roles',
            'All source/target Float tables and headers exact; ordinary rereads and role-aware stems exact',
            'Original read-only reconstructed predictor sidecars exact; selected branch reported actual0/1/2',
            'All safety counters zero; caller/callback FP preserved; no external guidance; queue0',
            'Identity/Mix0/Bypass exact expected outputs and crossrole equality'],
        descriptive_measurements=dict(body_windows=list(WIDTHS),alignment=0,
            maintained_continuity_widths=list(CONTINUITY_WIDTHS),
            optional20ms_continuity='Unavailable: maintained helper supports only441/2205; required20ms cross-energy retained independently',
            partial='Retain final nonempty partial explicitly; no excluded quiet or undefined rows',
            cross_term='2*mean(periodic*innovation) from actual Float stems in Float64; also wet energy and Float closure',
            normalization='No phase/gain/delay/polarity/loudness fit',
            synthetic_complete_cycle='Measure complete[.6,1.8) and six consecutive8820-frame cells; known220/5Hz fixture cycles and nominal110Hz shifted cycles. Actual retained pitch/model coverage governs interpretation; no exact output phase-cycle claim.',
            hypotheses_only=True,no_128sample_pulsing_inference=True),
        audio_exports=dict(root=str(exports),after_all_invariants_pass_only=True,
            files_per_clip=['literal2cd_output','literal2cd_periodic_at_output_gain','literal2cd_innovation_at_output_gain',
                'derived_nonproduction_W_outModel_no_modelGain_at_output_gain',
                'currentInputWithGain_output','currentInputNoPredictionGain_output'],
            gain='Same accepted actual production engine Output gain; no peak/RMS normalization. Full body+tail+128framing. Component exports separately Float-rounded; their offline sum need not bitmatch final Float output.',
            derived_component='Read-only same literal baseline trace: voiced_weight*outModel*acceptedOutputGain, modelGain omitted only here. Not a fourth DSP treatment, no state/capture/gate change.',
            retention_reason='Explicitly requested local component/oracle diagnosis; preserve until root completes listening analysis; do not check in audio'),
        bounds=dict(outer_seconds=300,compile_seconds=30,render_seconds=60,serial=True,core_soft_limit=0),
        interpretation='Diagnostic current-input oracle may remove consonants/voice residue. No release/default/quality/CPU/miss/ARM/MPC or audible-fix claim.',
        prohibited=['listening keys','reference plugin','device','install','restart','Git','network','dependency installation'],
        cleanup='DSP Lab audio_workspace owns all source/build/include/bin/trace/table/tempPCM scratch; only requested local labeled diagnosisWAVs and scalar/provenance remain')
    if args.completion_prior_result:
        previous=json.loads(args.completion_prior_result.read_text())
        need(previous['status']=='failure_or_incomplete_retained' and previous['error']=='Prospectively declared RMS size required'
            and previous['owned_workspace_removed'] and previous['all_case_workspaces_removed'] and not previous['failures']
            and len(previous['cases'])==1 and previous['cases'][0]['id']=='splice-04'
            and len(previous['cases'][0]['captures'])==2 and not previous['cases'][0]['roles']
            and not previous['synthetic'] and not previous['contracts'],'Exact retained harness-only interrupted prefix required')
        captures=previous['cases'][0]['captures']
        need({c['trace'] for c in captures}=={False,True} and all(c['role']=='literal2cd' and c['valid'] and c['TRACE0_observation_free'] for c in captures)
            and len({c['complete_PCM_sha256'] for c in captures})==1,'Two valid completed literal captures only')
        previous_plan=json.loads(Path(previous['plan']['path']).read_text())
        need(ident(previous['plan']['path'])==previous['plan']
            and all(plan['candidate'][key]==previous_plan['candidate'][key] for key in ('sha256','bytes'))
            and plan['probe']['sha256']==previous_plan['probe']['sha256']
            and all(json.loads(json.dumps(plan[key]))==previous_plan[key]
            for key in ('candidate_inventory','baseline_inventory','header_inventory','flags','columns','roles','FP','runtime','fixtures','synthetic','contract_controls')),
             'Completion must preserve all C++/source/FP/fixtures/controls/synthetic recipes')
        plan['completion']=dict(prior_result=ident(args.completion_prior_result),prior_plan=previous['plan'],
            prior_capture_count=2,reused_completed_captures=copy.deepcopy(captures),missing_logical_captures=25,
            analysis_rehydration_count=1,new_physical_captures=26,combined_physical_captures=28,
            rehydration=dict(clip='splice-04',role='literal2cd',trace=True,
                purpose='Recreate deleted dense trace/tables/components for analysis only; never replace either original observation',
                require_exact=['prior full PCM','prior complete metadata','any prior retained sidecar/table hash'],
                prior_sidecar_table_hashes_retained=False,prior_sidecar_bytes_retained=captures[1].get('prediction_sidecar_bytes')),
            harness_correction='Only maintained continuity widths441/2205; optional882 continuity unavailable in failed attempt. Required cross-energy441/882/2205 unchanged.',
            no_oracle_or_synthetic_or_contract_data_existed=True,no_sound_result_from_harness_failure=True,
            bounds=dict(outer_seconds=300,serial=True))
        plan['sources'].append(ident(args.completion_prior_result))
    shutil.copyfile(__file__,out/'experiment60.used.py');write_json(out/'plan.json',plan);print(json.dumps(ident(out/'plan.json')))


def build(p,role,work,out,m,remaining,report,save):
    sdk=work/role['id'];shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(p['source_snapshot'],sdk/SOURCE)
    if role['candidate']:shutil.copyfile(p['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
    inventory=p['candidate_inventory'] if role['candidate'] else p['baseline_inventory']
    need(m['inv'].inventory(sdk/SOURCE)==inventory and all(m['inv'].inventory(sdk/k)==v for k,v in p['support_inventory'].items()),
        'Actual source/support closure differs')
    binding=m['dependencies'].Role(role['id'],sdk,work/'include',RUNTIME,tuple(p['flags']),inventory,p['header_inventory'],p['support_inventory'])
    binaries={};probe=work/'observer60.cpp'
    for traced in p['TRACE_variants']:
        binary=work/(role['id']+'-'+str(traced));dep=out/(binary.name+'.d')
        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],
            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE='+str(traced),
            '-DVOXSHIFT_TEST_INNOVATION_PREDICTOR='+str(role['selector']),
            '-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(work/'include'),
            '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
        record=dict(id=binary.name,argv=argv);report['builds'].append(record);save()
        child=run_case(argv,capture_output=True,text=True,timeout=remaining(30))
        record.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
        record.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}))
        binaries[traced]=binary;save()
    return binaries


def original_input(fixture):
    original=Path(fixture['original']['local_path']);need(sha256(original)==fixture['original']['local_sha256'],'Local original changed')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
    body=len(source);need(body==fixture['input']['body_frames'] and len(caught)==1
        and hashlib.sha256(source.tobytes()).hexdigest()==fixture['input']['body_decoded_f32_sha256'],'Original decode/warning changed')
    transport=np.pad(source,((0,44100+(-(body+44100))%128),(0,0)))
    need(len(transport)==fixture['input']['frames'] and hashlib.sha256(transport.tobytes()).hexdigest()==fixture['input']['decoded_f32_sha256'],
        'Original tail/framing changed')
    return source,transport


def synthetic_input(recipe):
    t=time_axis(44100,recipe['body_frames']);carrier=sum(tone(t,recipe['carrier_hz']*(at+1),recipe['amplitude']*gain)
        for at,gain in enumerate(recipe['harmonic_gains']))
    envelope=recipe['AM_offset']+tone(t,recipe['AM_frequency_hz'],recipe['AM_depth'])
    source=np.ascontiguousarray(stereo(carrier*envelope,carrier*envelope*recipe['right_gain']),dtype='<f4')
    transport=np.pad(source,((0,recipe['suffix_frames']+(-(len(source)+recipe['suffix_frames']))%128),(0,0)))
    return source,transport


def capture(p,binary,role,controls,source,traced,path,metapath,remaining):
    argv=[str(binary),'44100','128',str(path) if traced else '-',str(metapath),
        *[format(float(np.float32(value)),'.9g') for value in controls]]
    output=render_float32(argv,source,timeout=remaining(60));meta=json.loads(metapath.read_text())
    sidecar=Path(str(path)+'.prediction60')
    valid=bool(output.shape==source.shape and np.isfinite(output).all() and meta['rate']==44100 and meta['block']==128
        and meta['frames']==len(source) and meta['latency_samples']==0 and meta['timed'] is False
        and meta['trace_enabled'] is bool(traced) and meta['trace_rows']==(len(source) if traced else 0)
        and meta['trace_column_count']==169 and meta['trace_columns']==p['columns']
        and meta['prediction_selector']==role['selector'] and meta['prediction_sidecar_columns']==5
        and meta['analysis_band_hz']==[70,15000] and meta['minimum_render_pitch_hz']==110
        and meta['model_gain_seconds']==.00035 and meta['synthetic_guidance'] is False
        and meta['production_header_instrumented'] is False and meta['refined_global_minimum_available'] is False
        and meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable']
        and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(controls,dtype='<f4').tobytes())
    trace0_clean=bool(traced or not any(Path(str(path)+suffix).exists() for suffix in ('','.tables56','.transient57','.prediction60')))
    result=dict(role=role['id'],selector=role['selector'],trace=bool(traced),argv=argv,metadata=meta,
        complete_PCM_sha256=hashlib.sha256(output.tobytes()).hexdigest(),valid=valid,TRACE0_observation_free=trace0_clean)
    if traced:result['prediction_sidecar_bytes']=sidecar.stat().st_size if sidecar.exists() else None
    return output,result


def cross_rows(source,trace,index,start,stop,width):
    """Fixed source-aligned actual component cross terms; every row retained."""
    fields=['start','stop','source_rms','periodic_rms','innovation_rms','wet_rms',
        'twice_cross_mean','component_correlation','wet_vs_incoherent_sum_db','wet_source_relative_db','Float_sum_closure_peak']
    channels={}
    for chn,ch in enumerate(('l','r')):
        rows=[]
        for begin in range(start,stop,width):
            end=min(stop,begin+width);p=np.asarray(trace[begin:end,index['periodic_'+ch]],dtype=np.float64)
            i=np.asarray(trace[begin:end,index['innovation_'+ch]],dtype=np.float64);w=np.asarray(trace[begin:end,index['wet_'+ch]],dtype=np.float64)
            s=np.asarray(source[begin:end,chn],dtype=np.float64)
            pe=float(np.mean(p*p));ie=float(np.mean(i*i));we=float(np.mean(w*w));se=float(np.mean(s*s));cross=float(2*np.mean(p*i))
            rows.append([begin,end,math.sqrt(se),math.sqrt(pe),math.sqrt(ie),math.sqrt(we),cross,
                cross/(2*math.sqrt(pe*ie)) if pe*ie>0 else None,
                10*math.log10(we/(pe+ie)) if we>0 and pe+ie>0 else None,
                10*math.log10(we/se) if we>0 and se>0 else None,float(np.max(np.abs(w-(p+i))))])
        channels[ch]=rows
    return dict(fields=fields,width=width,start=start,stop=stop,channels=channels,
        full_windows=(stop-start)//width,partial_frames=(stop-start)%width,no_quiet_row_excluded=True)


def summarize(p,role,path,source,fixture,m):
    frames=fixture['input']['frames'];need(path.stat().st_size==frames*169*8,'Complete169 trace size differs')
    trace=np.memmap(path,dtype='=f8',mode='r',shape=(frames,169));index={name:at for at,name in enumerate(p['columns'])}
    try:
        h=m['hasher'].trace_hash;observations,birth,_,_=m['summary'].summarize(trace,index,fixture)
        tables=m['executor'].table_summary(Path(str(path)+'.tables56'))
        safety={name:float(np.max(trace[:,index[name]])) for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
        sidepath=Path(str(path)+'.prediction60');need(sidepath.stat().st_size==frames*5*8,'Complete5column prediction60 sidecar required')
        side=np.memmap(sidepath,dtype='=f8',mode='r',shape=(frames,5))
        try:
            clocks_exact=np.array_equal(side[:,0],np.arange(frames));sidefinite=bool(np.isfinite(side).all())
            before=h(side,[1,3]);used=h(side,[2,4])
            delta=np.asarray(side[:,[2,4]])-np.asarray(side[:,[1,3]])
            side_state=dict(sha256=sha256(sidepath),bytes=sidepath.stat().st_size,rows=frames,fields=p['sidecar_fields'],
                clocks_exact=bool(clocks_exact),all_finite=sidefinite,original_prediction_hash=before,used_prediction_hash=used,
                used_vs_original_changed_frames=int(np.count_nonzero(np.any(delta!=0.,axis=1))),
                used_vs_original_maximum_absolute_difference=float(np.max(np.abs(delta))),
                role0_original_used_exact=bool(np.array_equal(side[:,[1,3]].view(np.uint64),side[:,[2,4]].view(np.uint64))) if role['selector']==0 else None)
        finally:side._mmap.close()
        state=dict(all169_hash=sha256(path),invariant163_hash=h(trace,[index[name] for name in p['invariant_columns']]),
            periodic_hash=h(trace,[index['periodic_l'],index['periodic_r']]),
            innovation_hash=h(trace,[index['innovation_l'],index['innovation_r']]),tables=tables,
            model_table_bytes={key:tables[key] for key in ('sha256','bytes','records')},
            coverage={name:h((trace[:,index[name]]==1.).astype(np.float64).reshape(-1,1),[0]) for name in ('render_active','render_eligible','render_confirmed','model_valid')},
            safety=safety,readonly_reads_exact=bool(np.all(trace[:,index['h56_reader_success']]==1.) and np.all(trace[:,index['h56_reread_stems_exact']]==1.)),
            birth_count=observations['birth_count'],entry_frames=observations['entry_frames'],
            entry128=observations['entry128'],raw_levels=observations['raw_levels'],
            model_gain_body={ch:dict(minimum=float(np.min(trace[:len(source),index['model_gain_'+ch]])),
                maximum=float(np.max(trace[:len(source),index['model_gain_'+ch]]))) for ch in ('l','r')},
            prediction=side_state,
            fixed_cross_energy={str(width):cross_rows(source,trace,index,0,len(source),width) for width in WIDTHS},
            source_relative_continuity={str(width):m['old'].metric_summary(m['levels'].level_windows(source,trace[:len(source)],index,width)) for width in CONTINUITY_WIDTHS},
            optional20ms_continuity=dict(available=False,reason='Maintained API supports441/2205 only; independent20ms cross-energy remains available'))
        state['coverage']['positive_voicing']=h((trace[:,index['voiced_weight']]>0.).astype(np.float64).reshape(-1,1),[0])
        need(np.array_equal(trace[:,index['frame']],np.arange(frames)) and np.array_equal(trace[:,index['h56_clock']],np.arange(1,frames+1))
            and np.isnan(trace[:,index['yin_refined_global_minimum']]).all(),'Source clocks/unavailable telemetry differs')
        return state
    finally:trace._mmap.close()


def diagnostic_wavs(p,fixture,tracepath,output_path,staging,metadata):
    """Stage labeled requested components at exact accepted Output gain."""
    prefix=fixture['id'];gain=metadata['engine_controls']['gain'];frames=fixture['input']['frames']
    staged=[];target=staging/(prefix+'__literal2cd_output.wav');shutil.copyfile(output_path,target);staged.append(target)
    trace=np.memmap(tracepath,dtype='=f8',mode='r',shape=(frames,169));index={name:at for at,name in enumerate(p['columns'])}
    try:
        for stem in ('periodic','innovation'):
            values=np.ascontiguousarray(trace[:,[index[stem+'_l'],index[stem+'_r']]]*gain,dtype='<f4')
            target=staging/(prefix+'__literal2cd_'+stem+'_at_output_gain.wav');wavfile.write(target,44100,values);staged.append(target)
        derived=np.ascontiguousarray(trace[:,index['voiced_weight']:index['voiced_weight']+1]
            *trace[:,[index['h56_read_out_model_l'],index['h56_read_out_model_r']]]*gain,dtype='<f4')
        target=staging/(prefix+'__derived_nonproduction_W_outModel_no_modelGain_at_output_gain.wav')
        wavfile.write(target,44100,derived);staged.append(target)
        body=fixture['input']['body_frames'];scalars={}
        for at,ch in enumerate(('l','r')):
            values=derived[:body,at].astype(np.float64);peak=int(np.argmax(np.abs(values)))
            scalars[ch]=dict(body_frames=body,rms=float(rms(values,dtype=np.float64)),peak=float(np.max(np.abs(values))),peak_frame=peak,
                fixed_window_RMS={str(width):[float(rms(values[start:min(body,start+width)],dtype=np.float64))
                    for start in range(0,body,width)] for width in WIDTHS})
    finally:trace._mmap.close()
    return dict(label='derived_nonproduction_W_outModel_no_modelGain_at_output_gain',
        formula='Float(voiced_weight*outModel*acceptedOutputGain)',acceptedOutputGain=gain,
        diagnostic_only=True,fourth_DSP_treatment=False,runtime_or_capture_changed=False,channels=scalars)


def execute(args):
    started=time.monotonic();p=json.loads(args.plan.read_text())
    need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==ident(__file__) and p['schema']=='voxshift-prediction60-causal-plan-v1',
        'Exact peer-reviewed prediction60 plan required')
    need(p['roles']==ROLES and p['primary_capture_count']==12 and p['total_capture_count']==27 and p['build_count']==6,
        'Exact one-shot declared cohort required')
    need(toolchain()==p['tools'],'Bound tools changed')
    for item in p['sources']:need(ident(item['path'])==item,'Bound source changed: '+item['path'])
    for key in ('probe','candidate','compiler'):need(ident(p[key]['path'])==p[key],'Frozen artifact/compiler changed')
    m=modules();need(m['inv'].inventory(Path(p['source_snapshot']))==p['baseline_inventory']
        and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Frozen source/runtime changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned experiment result required');out.mkdir()
    exports=Path(p['audio_exports']['root']);need(not exports.exists(),'Requested diagnostic export directory must be fresh')
    completion=p.get('completion')
    if completion:need(completion['missing_logical_captures']==25 and completion['analysis_rehydration_count']==1
        and completion['new_physical_captures']==26,'Exact completion-only physical accounting required')
    report=dict(schema='voxshift-prediction60-causal-result-v1',status='started',plan=ident(args.plan),
        builds=[],cases=[],synthetic=[],contracts=[],checks=[],failures=[],audio_exports=[],
        listening_key_access=False,device_action=False,CPU_timing_scored=False,release_candidate=False)
    if completion:report['completion']=completion
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,**extra):
        row=dict(label=label,passed=bool(ok),**extra);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    deadline=started+300;work=None;core=resource.getrlimit(resource.RLIMIT_CORE);old_signal=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Original300second prediction60 window expired; unfinished cells incomplete/no retry')
    def remaining(limit):
        value=deadline-time.monotonic()-2.;need(value>0,'Original prediction60 deadline exhausted');return min(float(limit),value)
    signal.signal(signal.SIGALRM,expired);signal.alarm(max(1,int(deadline-time.monotonic())));resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);shutil.copytree(p['include'],work/'include');shutil.copyfile(p['probe']['path'],work/'observer60.cpp')
            staging=work/'staged-diagnostic-wavs';staging.mkdir()
            binaries={role['id']:build(p,role,work,out,m,remaining,report,save) for role in p['roles']}
            for fixture in p['fixtures']:
                case=dict(id=fixture['id'],captures=[],roles={});report['cases'].append(case);save()
                with audio_workspace() as scratch:
                    case['owned_workspace']=str(scratch);source,transport=original_input(fixture)
                    for role in p['roles']:
                        tracepath=scratch/(role['id']+'.f64');pair=[]
                        for traced in p['TRACE_variants']:
                            reused=bool(completion and fixture['id']=='splice-04' and role['id']=='literal2cd')
                            if reused:
                                c=copy.deepcopy(next(c for c in completion['reused_completed_captures'] if c['trace']==bool(traced)))
                                c.update(reused_completed_observation=True,prior_result=completion['prior_result'])
                                case['captures'].append(c);pair.append(c['complete_PCM_sha256']);save()
                                if traced:
                                    output,reproduction=capture(p,binaries[role['id']][1],role,fixture['normalized_controls'],transport,1,tracepath,
                                        scratch/'literal2cd-analysis-rehydration.json',remaining)
                                    reproduction.update(analysis_rehydration_only=True,not_a_new_or_replacement_observation=True)
                                    case['analysis_rehydrations']=[reproduction];save()
                                    exact=reproduction['complete_PCM_sha256']==c['complete_PCM_sha256'] and reproduction['metadata']==c['metadata']
                                    size_equal=reproduction.get('prediction_sidecar_bytes')==c.get('prediction_sidecar_bytes')
                                    check(reproduction['valid'] and exact and size_equal,'baseline TRACE1 analysis rehydration exact retained prefix',clip=fixture['id'])
                                    save();need(reproduction['valid'] and exact and size_equal,'Analysis rehydration differs from original completed observation')
                                    outputpath=scratch/(role['id']+'.wav');wavfile.write(outputpath,44100,output);del output
                                continue
                            output,c=capture(p,binaries[role['id']][traced],role,fixture['normalized_controls'],transport,traced,tracepath,
                                scratch/(role['id']+'-'+str(traced)+'.json'),remaining)
                            case['captures'].append(c);pair.append(c['complete_PCM_sha256']);save()
                            check(c['valid'] and c['TRACE0_observation_free'],'actual metadata/Float transport',clip=fixture['id'],role=role['id'],trace=bool(traced))
                            save();need(c['valid'] and c['TRACE0_observation_free'],'Capture contract failed; completed observation retained')
                            if traced:
                                outputpath=scratch/(role['id']+'.wav');wavfile.write(outputpath,44100,output)
                            del output
                        check(pair[0]==pair[1],'TRACE0/1 complete paddedPCM exact',clip=fixture['id'],role=role['id'])
                        state=summarize(p,role,tracepath,source,fixture,m);state['complete_PCM_sha256']=pair[0];case['roles'][role['id']]=state
                        check(all(v==0. for v in state['safety'].values()) and state['readonly_reads_exact'] and state['prediction']['all_finite']
                            and state['prediction']['clocks_exact'],'ordinary read/stem/prediction/safety witnesses',clip=fixture['id'],role=role['id'])
                        if role['selector']==0:
                            ref=p['references'][fixture['id']]
                            for key in ('complete_PCM_sha256','all169_hash','model_table_bytes','coverage'):
                                check(state[key]==ref[key],'literal baseline retained production exact: '+key,clip=fixture['id'])
                            for c in case['captures']:
                                if c['role']==role['id']:
                                    stripped={key:value for key,value in c['metadata'].items() if key not in ('prediction_selector','prediction_sidecar_columns')}
                                    expected=next(meta for meta in ref['metadata'] if meta['trace_enabled']==c['trace'])
                                    check(stripped==expected,'literal baseline retained within-FP metadata exact',clip=fixture['id'],trace=c['trace'])
                            check(state['prediction']['role0_original_used_exact'],'baseline original/used predictor exact',clip=fixture['id'])
                            state['derived_nonproduction_without_modelGain']=diagnostic_wavs(p,fixture,tracepath,outputpath,staging,c['metadata'])
                        else:
                            base=case['roles']['literal2cd']
                            for key in ('invariant163_hash','periodic_hash','tables','coverage','birth_count','entry_frames'):
                                check(state[key]==base[key],'prediction-only invariant exact: '+key,clip=fixture['id'],role=role['id'])
                            check(state['prediction']['original_prediction_hash']==base['prediction']['original_prediction_hash'],
                                'original predictor observation exact',clip=fixture['id'],role=role['id'])
                            for actual_capture in (capture for capture in case['captures'] if capture['role']==role['id']):
                                base_metadata=next(capture['metadata'] for capture in case['captures']
                                    if capture['role']=='literal2cd' and capture['trace']==actual_capture['trace'])
                                actual_metadata=actual_capture['metadata']
                                check(all(actual_metadata[key]==base_metadata[key] for key in ('normalized_controls','plain_controls','engine_controls')),
                                    'actual within-FP control mappings exact',clip=fixture['id'],role=role['id'],trace=actual_capture['trace'])
                            check(state['prediction']['used_vs_original_changed_frames']>0 and pair[0]!=base['complete_PCM_sha256'],
                                'nonvacuous predictor/output intervention',clip=fixture['id'],role=role['id'])
                            target=staging/(fixture['id']+'__'+role['id']+'_output.wav');shutil.copyfile(outputpath,target)
                        save()
                    del source,transport
                case['owned_workspace_removed']=not scratch.exists();save()
            controls=p['fixtures'][0]['normalized_controls']
            for recipe in p['synthetic']:
                cell=dict(id=recipe['id'],captures=[],roles={});report['synthetic'].append(cell);save()
                with audio_workspace() as scratch:
                    cell['owned_workspace']=str(scratch);source,transport=synthetic_input(recipe)
                    fixture=dict(id=recipe['id'],input=dict(body_frames=len(source),frames=len(transport)),fixed_context_frames=[])
                    cell['input']=dict(body_frames=len(source),frames=len(transport),sha256=hashlib.sha256(transport.tobytes()).hexdigest())
                    for role in p['roles']:
                        path=scratch/(role['id']+'.f64');output,c=capture(p,binaries[role['id']][1],role,controls,transport,1,path,scratch/(role['id']+'.json'),remaining)
                        cell['captures'].append(c);del output;save();need(c['valid'],'Synthetic completed capture contract failed')
                        state=summarize(p,role,path,source,fixture,m)
                        trace=np.memmap(path,dtype='=f8',mode='r',shape=(len(transport),169));index={name:at for at,name in enumerate(p['columns'])}
                        try:
                            a,z=recipe['steady_start'],recipe['steady_stop']
                            state['complete_cycle_cross_energy']=cross_rows(source,trace,index,a,z,recipe['complete_cycle_frames'])
                            state['steady_cross_energy']=cross_rows(source,trace,index,a,z,z-a)
                            hz=np.asarray(trace[a:z,index['source_hz']]);valid=hz>0
                            state['steady_pitch']=dict(positive_frames=int(np.count_nonzero(valid)),frames=z-a,
                                median_hz=float(np.median(hz[valid])) if np.any(valid) else None,
                                maximum_absolute_cents=float(np.max(np.abs(1200*np.log2(hz[valid]/recipe['carrier_hz'])))) if np.any(valid) else None,
                                model_valid_frames=int(np.count_nonzero(trace[a:z,index['model_valid']]==1.)))
                        finally:trace._mmap.close()
                        cell['roles'][role['id']]=state
                        check(all(v==0. for v in state['safety'].values()) and state['readonly_reads_exact'],
                            'synthetic ordinary reads/safety exact',case=recipe['id'],role=role['id'])
                        if role['selector']:
                            base=cell['roles']['literal2cd']
                            check(all(state[key]==base[key] for key in ('invariant163_hash','periodic_hash','tables','coverage')),
                                'synthetic prediction-only state invariant exact',case=recipe['id'],role=role['id'])
                        save()
                cell['owned_workspace_removed']=not scratch.exists();save()
            # Contract vectors run once per role through TRACE0. A known actual
            # synthetic input is reused; there is no new audio fixture or host.
            source,transport=synthetic_input(p['synthetic'][0])
            for contract in p['contract_controls']:
                row=dict(id=contract['id'],captures=[]);report['contracts'].append(row);save();digests=[]
                vector=list(controls)
                for at,value in contract['changes'].items():vector[int(at)]=value
                with audio_workspace() as scratch:
                    for role in p['roles']:
                        output,c=capture(p,binaries[role['id']][0],role,vector,transport,0,scratch/(role['id']+'.f64'),scratch/(role['id']+'.json'),remaining)
                        row['captures'].append(c);digests.append(c['complete_PCM_sha256']);save()
                        expected=transport if contract['id']=='Bypass1' else np.ascontiguousarray(transport.astype(np.float64)*c['metadata']['engine_controls']['gain'],dtype='<f4')
                        exact=output.tobytes()==expected.tobytes();del output
                        check(c['valid'] and c['TRACE0_observation_free'] and exact,'identity/Mix0/Bypass complete output contract',control=contract['id'],role=role['id'])
                    check(len(set(digests))==1,'contract complete PCM exact between roles',control=contract['id'])
                row['owned_workspace_removed']=not scratch.exists();save()
            count=sum(len(case['captures']) for group in ('cases','synthetic','contracts') for case in report[group])
            need(count==27 and len(report['builds'])==6,'Declared27capture/6build cohort incomplete')
            if completion:
                reused=sum(bool(c.get('reused_completed_observation')) for case in report['cases'] for c in case['captures'])
                reproductions=sum(len(case.get('analysis_rehydrations',[])) for case in report['cases'])
                need(reused==2 and reproductions==1,'Exact two retained observations plus one analysis reproduction required')
                report['capture_accounting']=dict(logical_observations=27,retained_original_observations=reused,
                    new_missing_observations=count-reused,analysis_reproductions=reproductions,
                    new_physical_captures=count-reused+reproductions,total_physical_including_prior=count+reproductions,
                    original_observation_replaced=False)
            for item in p['sources']:need(ident(item['path'])==item,'Bound source changed during experiment')
            report.update(captures_completed=count,all_invariants_passed=not report['failures'])
            if not report['failures']:
                exports.mkdir(parents=True);staged=sorted(staging.glob('*.wav'));need(len(staged)==12,'Exactly requested12 labeled diagnosisWAVs required')
                for path in staged:
                    target=exports/path.name;shutil.copyfile(path,target);report['audio_exports'].append(ident(target));save()
                write_json(exports/'manifest.json',dict(plan=ident(args.plan),files=report['audio_exports'],
                    labeled_diagnostic_only=True,no_normalization_or_fit=True,not_a_release_candidate=True,
                    retention_reason=p['audio_exports']['retention_reason']))
            report['status']='causal_cohort_complete_all_failures_retained';save()
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',all_invariants_passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_signal);resource.setrlimit(resource.RLIMIT_CORE,core)
        report['elapsed_seconds']=time.monotonic()-started;report['owned_workspace_removed']=work is not None and not work.exists()
        report['all_case_workspaces_removed']=all(row.get('owned_workspace_removed',not Path(row.get('owned_workspace','/')).exists())
            for group in ('cases','synthetic','contracts') for row in report[group])
        save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True);q.add_argument('--exports',type=Path,required=True);q.add_argument('--completion-prior-result',type=Path)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    if args.phase=='prepare':prepare(args)
    else:execute(args)


if __name__=='__main__':main()
