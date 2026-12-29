"""One original scripted220 witness for physical110 rate/birth continuity.

prepare is metadata/source-only. Root reviews plan and enforces180-second outer
execute bound; compiler/render children30seconds. No natural media/device/CPU
or listening/default claim. Original51, observe-only54 and physical54 are tested
with TRACE0/1; no oracle/projection/admission/entry intervention is combined.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,math,resource,shutil,sys
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256,write_json
from dsp_lab.signals import time_axis
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;REPO=DROP.parents[2];OWN=REPO/'evidence/blocked-pitch/dropout42'
CONTROL=DROP/'source-clock51-runner01/source51.py';CONTROL_SHA='bea06befd29365c529b53fd3d157cfa0b24cfc186223a87f528a4dbb617d684c'
RESULT51=OWN/'source-clock51-run02/result.json';RESULT51_SHA='b28690109131d4b8848fe8aa1da8a5d870a68943ac6e5780f0bee43c395944ed'
CONSUMER=DROP/'physical-phase54-consumer01';SOURCE_PLAN=CONSUMER/'source-plan.json';SOURCE_PLAN_SHA='99993eff9c961df2bc367e422985210599dde8362f26c2b1c367e088210f49fd'
OBSERVER=DROP/'physical54-observer01/observer54.cpp';OBSERVER_SHA='5005ab7115bfd9301171ce2010da46dba0770ad6f1304ca6c34ceb356b60dc0f'
SOURCE=Path('plugins/VoxShift/src')
ROLES=(dict(id='frozen51',project='frozen51',observe=0,clock=0),dict(id='observe54',project='physical54',observe=1,clock=0),dict(id='physical54',project='physical54',observe=1,clock=1))
BASE,OBS,ON=(x['id'] for x in ROLES)
CHANGED=[name+'_'+c for name in ('periodic','wet','output') for c in ('l','r')]
CHANGED+=['h48_read_'+g+'_target_'+c for g in ('new','old') for c in ('l','r')]
CHANGED+=['h48_read_out_model_'+c for c in ('l','r')]
PHASE_LIMIT=2e-8
READER_REL_LIMIT=.001


def need(ok,message):
    if not ok:raise ValueError(message)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def identity(path):
    path=Path(path);return dict(path=str(path.absolute()),sha256=sha256(path),bytes=path.stat().st_size)


def bindings():
    for path,digest in ((CONTROL,CONTROL_SHA),(RESULT51,RESULT51_SHA),(SOURCE_PLAN,SOURCE_PLAN_SHA),(OBSERVER,OBSERVER_SHA)):
        need(sha256(path)==digest,'Frozen physical54 input changed: '+str(path))
    control=load(CONTROL,'physical54_existing_source51_composition')
    cap,n,b,bridge,old,columns232,protected51,gen51,baseinv,sourceinv,tools=control.bindings()
    original=json.loads(RESULT51.read_text());physical=json.loads(SOURCE_PLAN.read_text())
    need(original['status']=='single_controlled_case_guards_and_observations_complete' and original['owned_workspace_removed'],'Completed source51 controlled result required')
    pcm=next(x['complete_PCM_sha256'] for x in original['captures'] if x['id']=='source51-enabled-trace0')
    for key in ('engine','tracker','policy','contract','engine_patch','mathematical_witness_source','witness_contract'):
        need(identity(physical[key]['path'])==physical[key],'Physical54 source identity changed: '+key)
    for item in physical['shared_experimental']['files']:need(identity(item['path'])==item,'Supplemental shared54 source changed')
    need(identity(physical['shared_experimental']['durable_patch']['path'])==physical['shared_experimental']['durable_patch'],'Durable shared patch changed')
    gen=load(OBSERVER.with_suffix('.py'),'physical54_readonly_witness_generator')
    need(gen.source(control.OBSERVER.read_text())==OBSERVER.read_text(),'Observer is not literal derivative of frozen51 observer')
    columns=columns232+gen51.FIELDS;protected=[x for x in columns if x not in CHANGED]
    need(len(columns)==243 and len(CHANGED)==12 and len(protected)==231,'Explicit243/12/231 field budget required')
    return control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm


def prepare(args):
    control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=bindings()
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh physical54 plan child required');out.mkdir(parents=True)
    inventory=copy.deepcopy(sourceinv);inventory['LowLatencyVoiceEngine.h']={k:physical['engine'][k] for k in ('sha256','bytes')}
    inventory['PhysicalPhaseBirth54.h']={k:physical['policy'][k] for k in ('sha256','bytes')}
    headers=copy.deepcopy(old['header_inventory']);extra=physical['shared_experimental']['files'][0]
    headers['dsp_lab/runtime_harmonic_phase_alignment.hpp']={k:extra[k] for k in ('sha256','bytes')}
    field_names=['h54_'+g+'_'+name for g in ('new','old') for name in ('witness_available','witness_harmonic','captured_partial_hz','coefficient_l_real','coefficient_l_imag','coefficient_r_real','coefficient_r_imag')]
    plan=dict(schema='voxshift-physical54-single-script-plan-v1',status='source_prepared_not_compiled_or_run',recipe=identity(__file__),
        control_helper=identity(CONTROL),source51_result=identity(RESULT51),consumer_source_plan=identity(SOURCE_PLAN),
        observer=identity(OBSERVER),observer_generator=identity(OBSERVER.with_suffix('.py')),tools=tools,compiler=old['compiler'],compiler_system_include=old['compiler_system_include'],
        flags=old['flags'],base_project=old['base_project'],baseline_source_inventory=sourceinv,candidate_source_inventory=inventory,
        baseline_header=identity(control.CONSUMER/'src/LowLatencyVoiceEngine.h'),candidate_header=physical['engine'],candidate_policy=physical['policy'],
        include=old['include'],header_inventory=headers,shared_header_origin=old['shared_header_origin'],supplemental_shared_header=extra,
        baseline_complete_PCM_sha256=pcm,fixture=old['fixture'],normalized_controls=old['normalized_controls'],roles=list(ROLES),
        common_columns=columns,appended_columns=gen.FIELDS,protected_columns=protected,permitted_columns=CHANGED,cache_exact_columns=field_names,
        coverage=old['coverage'],numerical_safety_zero=old['numerical_safety_zero'],fixed_events=old['fixed_events'],steady_supports=old['steady_supports'],
        steady_functional_guard=dict(frequency_hz=110.,relative_magnitude_limit=.001,reference='same-run frozen51 wet magnitude, all three1s supports/bothchannels',no_phase_gain_fit=True),
        phase_state_guard=dict(physical_hz=110.,common_fft_scale=2048.,positive_partial_amplitude='2*C/2048, Nindependent',
            anchors=[dict(id='script_down',frame=66166,edge=66167,stop_frame=70577),dict(id='script_up',frame=132322,edge=132323,stop_frame=136733)],
            equation='Z(n)=sum(old/new cachedC_h*exp(i*2pi*h*(actualtargetcarrier+unchangedphaseOffset))*actualcachedreadweight; expected=Z(anchor)*exp(i*2pi*110*(n-anchor)/44100)',
            phase_error_limit_cycles=PHASE_LIMIT,per_sample_increment_error_limit_cycles=PHASE_LIMIT,
            minimum_component_common_coefficient=1e-12,anchor='fixededge-1 causal actualcoefficient/carrierstate, no fitted phase/gain/delay/polarity',
            baseline='Report unchanged clockoff errors/unavailability, do not require continuity; activecandidate must pass bothchannels/bothspans',
            critical_birth_guard='Every accepted birth in the two fixed phase spans must have qualified status0; no fallback counted as continuity acceptance',
            waveform_check=dict(absolute_limit=READER_REL_LIMIT*(.1*math.sqrt(2.)),reference='unfittedactualoutModel versus2*real(Z)/2048',
                meaning='Explicit lowtone analyticpartial reader functional guard at0.1percent of knowninputpeak, not natural sound acceptance')),
        retention='Only scalar rawprojections/levels, phaseerrors/availability and fixed anchor/edge/acceptedbirth summaries. No fullaudio or dense trace.',
        bounds=dict(outer_seconds=180,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        no_private_audio_or_device=True,no_oracle_projection_admission_entry_combination=True,no_quality_CPU_default_or_production_acceptance=True)
    need(len(columns+gen.FIELDS)==280,'Exact280 column schema required')
    shutil.copyfile(__file__,out/'pilot54.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))


def preflight(path):
    parts=bindings();control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=parts
    plan=json.loads(Path(path).read_text())
    need(plan['schema']=='voxshift-physical54-single-script-plan-v1' and plan['recipe']==identity(__file__) and plan['tools']==tools
        and plan['roles']==list(ROLES) and plan['flags']==old['flags'] and plan['fixture']==old['fixture'] and plan['normalized_controls']==old['normalized_controls']
        and plan['common_columns']==columns and plan['appended_columns']==gen.FIELDS and plan['protected_columns']==protected and plan['permitted_columns']==CHANGED
        and plan['baseline_complete_PCM_sha256']==pcm,'Reviewed physical54 plan/source changed')
    for key in ('control_helper','source51_result','consumer_source_plan','observer','observer_generator','compiler','baseline_header','candidate_header','candidate_policy','supplemental_shared_header'):
        need(identity(plan[key]['path'])==plan[key],'Bound input changed: '+key)
    return plan,parts


def partial(trace,index,channel):
    c=lambda name:trace[:,index[name]]
    pieces=[];available=np.ones(len(trace),dtype=bool)
    for generation in ('old','new'):
        valid=c('h54_'+generation+'_witness_available')==1.
        h=c('h54_'+generation+'_witness_harmonic');carrier=c('h54_'+generation+'_target_carrier');offset=c('h48_'+generation+'_phase_offset')
        coefficient=c('h54_'+generation+'_coefficient_'+channel+'_real')+1j*c('h54_'+generation+'_coefficient_'+channel+'_imag')
        finite=valid&np.isfinite(h)&np.isfinite(carrier)&np.isfinite(coefficient.real)&np.isfinite(coefficient.imag)
        piece=np.full(len(trace),complex(np.nan,np.nan),dtype=np.complex128)
        piece[finite]=coefficient[finite]*np.exp(2j*np.pi*h[finite]*(carrier[finite]+offset[finite]));pieces.append(piece)
        available &= finite
    weight=c('h48_read_weight');z=pieces[0]*(1.-weight)+pieces[1]*weight
    return z,available


def phase_metrics(trace,index,plan,role):
    result=[];candidate_pass=True
    for channel in ('l','r'):
        z,available=partial(trace,index,channel)
        for support in plan['phase_state_guard']['anchors']:
            a,stop=support['frame'],support['stop_frame'];actual=z[a:stop];valid=available[a:stop]&np.isfinite(actual.real)&np.isfinite(actual.imag)&(np.abs(actual)>1e-12)
            row=dict(role=role,channel=channel,event=support['id'],anchor_frame=a,stop_frame=stop,frames=len(actual),defined_frames=int(np.count_nonzero(valid)),
                undefined_frames=[a+int(f) for f in np.flatnonzero(~valid)],fully_defined=bool(np.all(valid)))
            if valid[0]:
                expected=z[a]*np.exp(2j*np.pi*110.*np.arange(len(actual),dtype=np.float64)/44100.)
                errors=np.full(len(actual),np.nan);errors[valid]=np.angle(actual[valid]*np.conj(expected[valid]))/(2*np.pi)
                phase_errors=np.unwrap(errors*2*np.pi)/(2*np.pi) if np.all(valid) else errors
                pairs=valid[1:]&valid[:-1];increments=np.full(len(actual)-1,np.nan)
                increments[pairs]=np.angle(actual[1:][pairs]*np.conj(actual[:-1][pairs])*np.exp(-2j*np.pi*110./44100.))/(2*np.pi)
                model=trace[a:stop,index['h48_read_out_model_'+channel]];wave=2.*actual.real/2048.;residual=model-wave
                phase_max=float(np.nanmax(np.abs(phase_errors)));increment_max=float(np.nanmax(np.abs(increments)))
                wave_max=float(np.nanmax(np.abs(residual[valid])));wave_limit=plan['phase_state_guard']['waveform_check']['absolute_limit']
                row.update(anchor_complex=[float(z[a].real),float(z[a].imag)],anchor_phase_cycles=float(np.angle(z[a])/(2*np.pi)),
                    phase_error_max_cycles=phase_max,phase_error_last_cycles=float(phase_errors[-1]) if valid[-1] else None,
                    increment_error_max_cycles=increment_max,increment_frequency_error_max_hz=increment_max*44100.,
                    raw_reader_partial_error_max=wave_max,raw_reader_partial_error_rms=rms(residual[valid],dtype=np.float64),
                    common_coefficient_magnitude_min=float(np.min(np.abs(actual[valid]))),common_coefficient_magnitude_max=float(np.max(np.abs(actual[valid]))),
                    phase_state_passed=bool(np.all(valid) and phase_max<=PHASE_LIMIT),increment_passed=bool(np.all(valid) and increment_max<=PHASE_LIMIT),
                    reader_partial_passed=bool(np.all(valid) and wave_max<=wave_limit),
                    passed=bool(np.all(valid) and phase_max<=PHASE_LIMIT and increment_max<=PHASE_LIMIT and wave_max<=wave_limit),
                    exact_edge_context=[dict(frame=f,actual_complex=[float(z[f].real),float(z[f].imag)],
                        expected_complex=[float(expected[f-a].real),float(expected[f-a].imag)],phase_error_cycles=float(phase_errors[f-a]),
                        actual_out_model=float(trace[f,index['h48_read_out_model_'+channel]])) for f in (a,support['edge'],support['edge']+1,support['edge']+32,support['edge']+128,stop-1) if a<=f<stop and valid[f-a]])
            else:row.update(passed=False,meaning='Fixed causal anchor undefined, no favorablezero or fitted replacement')
            if role==ON:candidate_pass &= row['passed']
            result.append(row)
    return result,candidate_pass


def execute(args):
    plan,parts=preflight(args.plan);control,cap,n,b,bridge,old,columns,protected,gen,sourceinv,tools,physical,pcm=parts
    need(sha256(args.plan)==args.reviewed_plan_sha,'Root must review exact physical54 plan')
    out=args.output.absolute();need(out.is_relative_to(OWN) and not out.exists(),'Fresh physical54 output child required');out.mkdir(parents=True)
    report=dict(schema='voxshift-physical54-single-script-result-v1',status='started',plan=identity(args.plan),builds=[],captures=[],roles={},
        interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,timing_scored=False,device_action=False,quality_promotion=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None;maps={}
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            shutil.copyfile(plan['supplemental_shared_header']['path'],include/'dsp_lab/runtime_harmonic_phase_alignment.hpp')
            need(b.inventory(include)==plan['header_inventory'],'Actual sharedheader closure differs');projects={}
            for name in ('frozen51','physical54'):
                sdk=work/name;shutil.copytree(plan['base_project']['sdk'],sdk)
                shutil.copyfile(plan['baseline_header' if name=='frozen51' else 'candidate_header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
                if name=='physical54':shutil.copyfile(plan['candidate_policy']['path'],sdk/SOURCE/'PhysicalPhaseBirth54.h')
                inv=plan['baseline_source_inventory' if name=='frozen51' else 'candidate_source_inventory']
                need(b.inventory(sdk/SOURCE)==inv and all(b.inventory(sdk/p)==v for p,v in plan['base_project']['support_inventory'].items()),'Actual isolated source/support differs')
                projects[name]=sdk
            probe=work/'physical54.cpp';shutil.copyfile(OBSERVER,probe);binaries={}
            for spec in ROLES:
                inv=plan['baseline_source_inventory' if spec['project']=='frozen51' else 'candidate_source_inventory']
                role=bridge.Role(spec['id'],projects[spec['project']],include,plan['shared_header_origin'],tuple(plan['flags']),inv,plan['header_inventory'],plan['base_project']['support_inventory'])
                for traced in (0,1):
                    name=spec['id']+'-trace'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1',
                        '-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=1','-DVOXSHIFT_TEST_SOURCE_CLOCK51=1','-DVOXSHIFT_OBSERVE_PHYSICAL_PHASE54='+str(spec['observe']),
                        '-DVOXSHIFT_TEST_PHYSICAL_PHASE54='+str(spec['clock']),'-DVOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54=0','-DVOXSHIFT_TEST_FRESH_ENTRY52=0','-DVOXSHIFT_TEST_RELEASED_ENTRY53=0',
                        '-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),'-isystem',plan['compiler_system_include'],'-I'+str(role.sdk/SOURCE),'-I'+str(role.sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv,status='compile_started');report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(status='compiled',binary=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[(spec['id'],traced)]=binary
            source=n.source_audio(plan['fixture'],None);transport=np.pad(source,((0,plan['fixture']['padding_frames']),(0,0)))
            report['input_complete_f32_sha256']=hashlib.sha256(transport.astype('<f4').tobytes()).hexdigest()
            need(report['input_complete_f32_sha256']==json.loads(RESULT51.read_text())['input_complete_f32_sha256'],'Original scripted input differs')
            digests={};hashes={};cache_hash=None;metrics=cap.load(cap.HELPERS['metrics'][0],'physical54_existing_fixed_projection');phase55=55.*time_axis(44100,plan['fixture']['frames']);bases={};steady_all=[]
            for spec in ROLES:
                name=spec['id'];tracepath=work/(name+'.f64');pair={};meta=None
                for traced in (0,1):
                    metapath=work/(name+'-'+str(traced)+'.json')
                    argv=[str(binaries[(name,traced)]),'44100','128',str(tracepath) if traced else '-',str(metapath),*[format(float(np.float32(v)),'.9g') for v in plan['normalized_controls']],'110','.00035','3']
                    row=dict(role=name,trace=bool(traced),argv=argv,status='capture_started');report['captures'].append(row);write_json(out/'result.json',report)
                    audio=render_float32(argv,transport,timeout=30);meta=json.loads(metapath.read_text());digest=hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest();pair[traced]=digest
                    row.update(metadata=meta,complete_PCM_sha256=digest)
                    expected=plan['common_columns']+plan['appended_columns']
                    need(audio.shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==len(transport) and meta['latency_samples']==0 and meta['timed'] is False
                        and meta['handoff48_arm']==3 and meta['handoff48_compile_enabled']==1 and meta['capture_representation50_compile_enabled']==1 and meta['capture_stage50_available']==1 and meta['source_clock51_compile_enabled']==1
                        and meta['physical54_observe_enabled']==spec['observe'] and meta['physical54_clock_enabled']==spec['clock'] and meta['trace_enabled'] is bool(traced)
                        and meta['trace_columns']==expected and meta['trace_column_count']==280 and meta['trace_rows']==(len(transport) if traced else 0)
                        and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(plan['normalized_controls'],dtype='<f4').tobytes(),'Physical54 role/control/schema differs')
                    need(meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable'],'FP lifecycle failed')
                    if name!=ON:need(digest==pcm,'Frozen51 or observationonly PCM differs from retained51')
                    if traced:
                        need(pair[0]==pair[1] and tracepath.stat().st_size==len(transport)*280*8,'TRACEpair/dimensions differ')
                        maps[name]=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),280))
                    row['status']='capture_complete';del audio
                trace=maps[name];ix={n:i for i,n in enumerate(meta['trace_columns'])};c=lambda key:trace[:,ix[key]]
                hashset=dict(common243=cap.trace_hash(trace,list(range(243))),protected231=cap.trace_hash(trace,[ix[n] for n in protected]))
                cover={key:bool(np.all(c(key)[11025:220500]==1.)) for key in plan['coverage']['required_one']};safety={key:float(np.max(c(key))) for key in plan['numerical_safety_zero']}
                state=dict(status='guarding',complete_PCM_sha256=pair[1],hashes=hashset,coverage=cover,safety=safety);report['roles'][name]=state;hashes[name]=hashset
                need(all(cover.values()) and all(v==0. for v in safety.values()),'Processingcoverage or numerical safety failed')
                need(np.array_equal(c('frame'),np.arange(len(trace))) and np.array_equal(c('observation_samples'),np.arange(1,len(trace)+1)),'Source clock differs')
                need(np.all(c('h54_observe_available')==float(spec['observe'])) and np.all(c('h54_clock_available')==float(spec['clock'])) and np.all(c('h54_common_fft_scale')==2048.),'Physical54 availability/scale differs')
                if name==BASE:baseline_protected=hashset['protected231'];baseline_common=hashset['common243']
                else:
                    need(hashset['protected231']==baseline_protected,'Protected source/gain/innovation/construction/global/gate field changed')
                    if name==OBS:need(hashset['common243']==baseline_common,'Observation-only common243 differs')
                    cache=cap.trace_hash(trace,[ix[key] for key in plan['cache_exact_columns']]);state['cache_hash']=cache
                    if name==OBS:cache_hash=cache
                    else:need(cache==cache_hash,'Actual target-coefficient/cache geometry differs across clock intervention')
                accepted=(c('h48_new_valid')==1.)&(c('h48_new_capture_sample')==c('frame'))
                need(np.any(accepted) and np.array_equal(accepted,c('h50_stage_accepted')==1.),'Accepted capturebirth ledger differs')
                state['accepted_captures']=int(np.count_nonzero(accepted));state['actual_capture_attempts']=dict(attempted=int(np.count_nonzero(c('h50_stage_attempted')==1.)),accepted=int(np.count_nonzero(accepted)),
                    failed=int(np.count_nonzero((c('h50_stage_attempted')==1.)&~accepted)),legacy_fallback=int(np.count_nonzero((c('h50_stage_attempted')==1.)&(c('h50_stage_legacy_fallback')==1.))))
                if spec['clock']:
                    birth_frames=np.flatnonzero(accepted);qualified=c('h54_new_birth_status')[accepted]==0.;delta=c('h54_new_birth_delta_coordinate')[accepted]
                    seeded=c('output_phase')[accepted]+np.where(qualified,delta,0.);expected_phase=seeded-np.floor(seeded)
                    need(np.array_equal(c('h54_new_target_carrier')[accepted],expected_phase),'Target carrier birth does not match declared causal seed/delta')
                    state['birth_status_counts']={str(int(v)):int(np.count_nonzero(c('h54_new_birth_status')[accepted]==v)) for v in np.unique(c('h54_new_birth_status')[accepted])}
                    state['target_birth_seeds_exact']=True
                    for g in ('new','old'):
                        mask=c('h48_'+g+'_valid')==1.;ph=c('h54_'+g+'_target_carrier')[mask];need(np.isfinite(ph).all() and np.all(ph>=0.) and np.all(ph<1.),'Valid target carrier outside[0,1)')
                phase_passed=True
                if spec['observe']:
                    ph,phase_passed=phase_metrics(trace,ix,plan,name);state['phase_continuity']=ph
                    selected=set()
                    critical=np.zeros(len(trace),dtype=bool)
                    for support in plan['phase_state_guard']['anchors']:
                        a,z=support['frame'],support['stop_frame'];critical[a:z]=True
                        selected.update(f for f in (a,support['edge'],support['edge']+1,support['edge']+32,support['edge']+128,z-1) if a<=f<z)
                    selected.update(int(f) for f in np.flatnonzero(accepted&critical))
                    witness_fields=['frame','output_phase','h48_read_weight','h48_new_source_hz','h48_old_source_hz','h48_new_pitch_ratio','h48_old_pitch_ratio',
                        'h48_new_phase_offset','h48_old_phase_offset','h48_new_capture_sample','h48_old_capture_sample','h50_stage_accepted',
                        'h48_read_out_model_l','h48_read_out_model_r',*plan['appended_columns']]
                    state['coefficient_carrier_witness']=dict(fields=witness_fields,rows=[[f,[cap.finite(trace[f,ix[key]]) for key in witness_fields]] for f in sorted(selected)],
                        selection='All acceptedbirths in declaredphase spans plusfixed anchor/edge offsets, no favorable sample choice')
                    if name==ON:
                        critical_births=accepted&critical;qualified_critical=c('h54_new_birth_status')[critical_births]==0.
                        state['critical_births']=dict(count=int(np.count_nonzero(critical_births)),qualified=int(np.count_nonzero(qualified_critical)),
                            unqualified_frames=[int(f) for f in np.flatnonzero(critical_births&(c('h54_new_birth_status')!=0.))])
                        phase_passed=phase_passed and bool(np.any(critical_births) and np.all(qualified_critical))
                raw=[];peaks=[]
                for stem in ('dry','periodic','innovation','wet','output'):
                    values=np.column_stack((c(stem+'_l')[:plan['fixture']['frames']],c(stem+'_r')[:plan['fixture']['frames']]))
                    peaks.append(dict(stem=stem,peak_per_channel=[float(np.max(np.abs(values[:,ch]))) for ch in (0,1)],rms_per_channel=[rms(values[:,ch],dtype=np.float64) for ch in (0,1)]))
                    for event in plan['fixed_events']:
                        a,z=event['start_frame'],event['stop_frame'];raw.append(dict(stem=stem,event=event['id'],raw_projection=metrics._projection(values,phase55,a,z,(1,2,4),'event-'+event['id'],bases)))
                    if stem=='wet':
                        for support in plan['steady_supports']:
                            a,z=support['start_frame'],support['stop_frame'];steady_all.append(dict(role=name,support=support['id'],components=metrics._projection(values,phase55,a,z,(1,2,4),'steady-'+support['id'],bases)))
                state.update(status='guards_and_raw_observations_complete',raw_fixed_event_projections=raw,whole_original_levels=peaks)
                if name==ON:need(phase_passed,'Physical110 phase/frequency/reader or criticalbirth guard failed')
                del c,trace;mapping=maps.pop(name);mapping._mmap.close();del mapping;tracepath.unlink();write_json(out/'result.json',report)
            ref={(v['support'],ch):v['components']['channels'][ch]['magnitudes'][1] for v in steady_all if v['role']==BASE for ch in (0,1)}
            checks=[]
            for v in steady_all:
                for ch in (0,1):
                    value=v['components']['channels'][ch]['magnitudes'][1];base=ref[(v['support'],ch)];error=abs(value-base)/base
                    checks.append(dict(role=v['role'],support=v['support'],channel=ch,raw110_magnitude=value,baseline110_magnitude=base,relative_error=error,passed=error<=.001))
            report['steady_checks']=checks;report['raw_steady_projections']=steady_all
            need(all(x['passed'] for x in checks),'Knownphysical110 steady0.1percent magnitude guard failed')
            need(preflight(args.plan)[0]==plan,'Physical54 source/plan changed before completion')
            report.update(status='one_script_physical_phase_and_unfitted_guards_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        for m in maps.values():m._mmap.close()
        maps.clear();resource.setrlimit(resource.RLIMIT_CORE,core);report['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O');(prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':main()
