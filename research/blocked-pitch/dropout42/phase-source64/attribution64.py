"""Thin four-role64 attribution using immutable60/63 helpers and DSP Lab.

Preparation reads sources/JSON and runs in-memory metric smoke only. Execution
requires the exact independently reviewed plan and a root release. All private
vocals remain local. No key, device, normalization, fitted alignment or default
change. No native ABI, generic process framework or duplicate runtime is added.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,json,math,resource,shutil,signal,sys,time
import numpy as np
from scipy.io import wavfile
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components,rms
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];DROP=HERE.parent
OWN=ROOT/'evidence/blocked-pitch/dropout42'
ANCESTRY=OWN/'prediction60-completion-plan06/plan.json'
PREVIOUS=OWN/'target-power58-natural-run01/result.json'
ARCHIVE=ANCESTRY.parent/'experiment60.used.py'
CLOCK=DROP/'source-clock-current63/controlled63.py'
GATE=DROP/'render-gate-scalar01/gate_reasons.py'
GATE_PLAN=GATE.parent/'source-plan.json'
GATE_SHA='04672b52b44d4a99484da9a087746cc827a587396ad374aea937fdc604ccd73d'
COMPOSITION=HERE/'source-plan.json';OBSERVER_PLAN=HERE/'contract-observer-plan.json'
COMPOSITION_SHA='c31b3a162ec1b5b4988884cfacec76d470af33cc5b5bc87df3bd24423ae2a5aa'
OBSERVER_PLAN_SHA='aa9c7ff90ba07d6acbb21a938da394655a2d5bd0910007a27529bb31ddf211f3'
PREREQUISITES={OWN/'birth-c1-phase61-controlled-run01/result.json':'3fccc907597feff11d8ee56071729ef605a795be08db2eb61f05ff669b82d708',
    OWN/'source-clock63-controlled-run01/result.json':'4684d7709a2f907cefa170cbfc9257056991b719893fe881919e3e1244ea6ded'}
ROLES=[dict(id='00',birth=0,selector=0,candidate=True),dict(id='10',birth=1,selector=0,candidate=True),
       dict(id='01',birth=0,selector=1,candidate=True),dict(id='11',birth=1,selector=1,candidate=True)]
BIRTH_DEPENDENT=['h56_new_target_phase_offset','h56_old_target_phase_offset']
BIRTH_DEPENDENT += ['h56_read_'+name+'_'+ch for name in ('new_target','old_target','out_model')for ch in ('l','r')]
BIRTH_DEPENDENT += [stem+'_'+ch for stem in ('periodic','wet','output')for ch in ('l','r')]
WIDTHS=(441,882,2205);CONTINUITY_WIDTHS=(441,2205)


def need(value,message):
    if not value:raise ValueError(message)


def ident(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module);return module


def adapters():
    a=load(ARCHIVE,'attribution64_frozen60');a.DROP=DROP;a.FULL=DROP/'production-released-entry56-vocals';a.TRANSIENT=DROP/'transient57';a.OLD=DROP/'target-power58'
    return a,a.modules(),load(CLOCK,'attribution64_reused63'),load(GATE,'attribution64_gate_reasons')


def digest(values):return hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()


def prepare(args):
    need(sha256(COMPOSITION)==COMPOSITION_SHA and sha256(OBSERVER_PLAN)==OBSERVER_PLAN_SHA,'Reviewed64 composition and explicit observer amendment required')
    s=json.loads(COMPOSITION.read_text());o=json.loads(OBSERVER_PLAN.read_text());base=json.loads(ANCESTRY.read_text())
    need(o['composition_plan']==ident(COMPOSITION) and o['unchanged_engine']==s['candidate'],'Observer amendment must retain exact64 header')
    for item in (s['candidate'],s['observer'],o['observer'],o['recipe']):need(ident(item['path'])==item,'Bound64 source/observer changed')
    for path,expected in PREREQUISITES.items():
        need(sha256(path)==expected,'Accepted controlled receipt changed');result=json.loads(path.read_text())
        need(result['passed'] and not result['failures'] and result['owned_workspace_removed'],'Completed same-source61/63 prerequisites required')
    need(toolchain()==base['tools'],'Pinned tools316 required separately from runtime58')
    need(sha256(GATE)==GATE_SHA,'Exact read-only gate helper required')
    gate_plan=json.loads(GATE_PLAN.read_text());need(gate_plan['helper']==ident(GATE),'Gate helper source-plan mismatch')
    a,m,c,gate=adapters();need(m['inv'].inventory(Path(base['source_snapshot']))==base['baseline_inventory']
        and m['inv'].inventory(Path(base['include']))==base['header_inventory'],'Existing source/runtime closure changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned64 plan required');out.mkdir()
    smoke=a.smoke_checks(base['columns'],m)
    tiny,_=a.synthetic_input(dict(base['synthetic'][0],body_frames=4410,suffix_frames=0))
    harmonics=harmonic_components(tiny,110.,44100,max_harmonics=4,channel=0)
    need(len(harmonics)==4 and np.isfinite(harmonics).all(),'Existing harmonic projection schema smoke failed')
    smoke['harmonic_projection_smoke']=dict(frequency_hz=110,components=4,finite=True,no_host_capture=True)
    # Exercise the integration contract on tiny scalar arrays, not recordings.
    index={name:at for at,name in enumerate(base['columns'])};tiny_trace=np.zeros((15,169),dtype=np.float64)
    tiny_trace[:,index['frame']]=np.arange(15);tiny_trace[:,index['render_minimum_hz']]=110.
    tiny_trace[:12,index['render_confirmed']]=1.;tiny_trace[:3,index['render_eligible']]=1.
    tiny_trace[:,index['render_evidence_hz']]=np.repeat([220.,100.,1001.,np.nan,220.],3)
    before=digest(tiny_trace);small=gate.summarize(tiny_trace,index,15,'integration-smoke')
    need(all(small['per_reason'][name]['body_frames']==3 for name in gate.REASONS)
        and small['original_body_source_energy_lr']==[0.,0.] and digest(tiny_trace)==before,'Gate helper five-class/read-only smoke failed')
    bad=tiny_trace.copy();bad[0,index['render_eligible']]=0.;negative=False
    try:gate.summarize(bad,index,15,'integration-smoke')
    except gate.GatePredicateMismatch as error:negative=bool(error.details['interpretation_blocked']and error.details['mismatch_count']==1)
    need(negative,'Gate mismatch negative control failed')
    smoke['gate_integration_smoke']=dict(five_classes_three_frames_each=True,zero_energy_unavailable=True,input_unchanged=True,fatal_mismatch_negative_passed=True,host_captures=0)
    write_json(out/'metric-schema-smoke.json',smoke)
    previous=json.loads(PREVIOUS.read_text());references={}
    for case in previous['cases']:
        if case['arithmetic']=='production' and 'clean2cd'in case['roles']:
            state=case['roles']['clean2cd']
            references[case['id']]=dict(state={key:state[key]for key in ('complete_PCM_sha256','all169_hash')},
                captures=[{key:q[key]for key in ('trace','metadata','complete_PCM_sha256')}for q in case['captures']if q['role']=='clean2cd'])
    need(sorted(references)==['splice-04','splice-06'],'Two retained original production baselines required')
    candidate_inventory=copy.deepcopy(base['baseline_inventory']);candidate_inventory['LowLatencyVoiceEngine.h']={key:s['candidate'][key]for key in ('sha256','bytes')}
    clock_plan=json.loads((OWN/'source-clock63-controlled-plan01/plan.json').read_text())
    source_dependent=c.DEPENDENT;union=set(source_dependent+BIRTH_DEPENDENT)
    files=[Path(__file__),COMPOSITION,OBSERVER_PLAN,Path(o['observer']['path']),Path(s['candidate']['path']),CLOCK,ARCHIVE,ANCESTRY,PREVIOUS,
        DROP/'source-clock-current63/clock-columns.json',m['full'].LOADING,m['full'].BRIDGE,m['full'].HASHER,
        m['full'].__file__,DROP/'transient57/transient57.py',DROP/'transient57/observer57.py',DROP/'transient57/observer57.cpp',
        DROP/'target-power58/natural58.py',DROP/'target-power58/execute_natural58.py',DROP/'confidence_release42.py',GATE,GATE_PLAN,GATE.parent/'CONTRACT.md',*PREREQUISITES]
    exports=args.exports.resolve();need(exports.is_relative_to(ROOT/'measurements') and not exports.exists(),'Fresh local requested output directory required')
    p=dict(schema='voxshift-phase-source64-attribution-plan-v1',status='prepared_no_build_capture_or_private_audio_decode',recipe=ident(__file__),
        inputs=[ident(path)for path in files],composition=ident(COMPOSITION),observer_amendment=ident(OBSERVER_PLAN),
        prerequisites=[ident(path)for path in PREREQUISITES],tools=toolchain(),source_snapshot=base['source_snapshot'],baseline_inventory=base['baseline_inventory'],
        candidate=s['candidate'],candidate_inventory=candidate_inventory,include=base['include'],header_inventory=base['header_inventory'],runtime_source_commit=base['runtime_source_commit'],
        flags=base['flags'],compiler=base['compiler'],compiler_system_include=base['compiler_system_include'],base_sdk=base['base_sdk'],support_inventory=base['support_inventory'],
        probe=o['observer'],columns=base['columns'],clock_columns=clock_plan['clock_columns'],roles=ROLES,TRACE=[0,1],FP=base['FP'],
        fixtures=base['fixtures'],synthetic=base['synthetic'],contract_controls=base['contract_controls'],references=references,
        source_dependent_fields=source_dependent,birth_dependent_fields=BIRTH_DEPENDENT,
        common_columns=[name for name in base['columns']if name not in union],
        birth_pair_columns=[name for name in base['columns']if name not in BIRTH_DEPENDENT],
        source_pair_columns=[name for name in base['columns']if name not in source_dependent],
        target_read_columns=c.TARGET_READS,required_nonempty_paths=clock_plan['required_nonempty_paths'],
        field_policy='Birth bit first, source bit second. Innovation/gain exact10vs00 and11vs01; target offsets/raw target reads exact01vs00 and11vs10; common tracker/geometry/W/tables exact allroles.',
        builds=8,vocal_captures=16,synthetic_captures=8,contract_captures=12,total_captures=36,
        metrics=dict(cross_energy_widths=list(WIDTHS),continuity_widths=list(CONTINUITY_WIDTHS),all_windows_and_partial_retained=True,
            no_gain_phase_delay_polarity_or_loudness_fit=True,no_crop=True,
            synthetic_support=[26460,79380],expected_source_hz=220,expected_shifted_hz=110,
            source_F0_gate='Existing25cent bound on00 source_hz in complete support; otherroles inherit only through bitexact full source trajectory',
            output_observations='Unfitted DSP Lab110Hz complex harmonic projection (20harmonics), raw local90..130Hz/global50..2000Hz FFT peaks and magnitudes; no invented output quality threshold',
            entry_output='All model entry[entry,min(entry+882,transport)) actual final-output L/R peak/frame/RMS'),
        metric_schema_smoke=ident(out/'metric-schema-smoke.json'),bounds=dict(outer_seconds=300,compile_seconds=30,render_seconds=30,serial=True),
        gate_helper=ident(GATE),gate_policy='Read-only exact current eligibility predicate, five labels only; whole reason-clock ledger and original-body raw stereo source energy without activity cutoff. Fatal mismatch details retained and interpretation blocked.',
        audio_exports=dict(root=str(exports),after_all_structural_checks_only=True,files=8,
            retained='Each full actual engine output, including body+tail+framing, once perclip/role; same accepted controls, no normalization',
            reason='Root requested local qualified outputs for a possible later audition; no stage or question is created'),
        no_keys=True,no_device=True,no_CPU_or_listening_or_release_claim=True,
        cleanup='DSP Lab owns complete source/include/SDK/bin/trace/table/clock/intermediatePCM scratch; retain scalar evidence and only explicitly requested local8outputWAVs')
    shutil.copyfile(__file__,out/'attribution64.used.py');write_json(out/'plan.json',p);print(json.dumps(ident(out/'plan.json')))


def build_role(p,role,work,out,m,c,remaining,report,save):
    # Reuse the existing63 builder unchanged: exported filename is a transport
    # detail; its bytes/proof are the explicit amended64 observer above.
    selected=dict(p,flags=[*p['flags'],'-DVOXSHIFT_TEST_BIRTH_C1_PHASE61='+str(role['birth'])])
    result=c.build_role(selected,role,work,out,m,remaining,report,save)
    for record in report['builds'][-2:]:
        argv=record['argv']
        need(argv.count('-DVOXSHIFT_TEST_BIRTH_C1_PHASE61='+str(role['birth']))==1
            and argv.count('-DVOXSHIFT_TEST_GENERATION_SOURCE_CLOCK='+str(role['selector']))==1,'Actual two-switch compiler binding differs')
    return result


def output_spectrum(output,recipe):
    a,z=recipe['steady_start'],recipe['steady_stop'];result={}
    for channel in (0,1):
        values=harmonic_components(output,110.,44100,start_frame=a,stop_frame=z,max_harmonics=20,channel=channel)
        selected=output[a:z,channel].astype(np.float64);fft=np.fft.rfft(selected);frequencies=np.fft.rfftfreq(len(selected),1/44100.);magnitude=2*np.abs(fft)/len(selected)
        peaks={}
        for label,low,high in [('local90_130',90.,130.),('global50_2000',50.,2000.)]:
            bins=np.flatnonzero((frequencies>=low)&(frequencies<=high));at=int(bins[np.argmax(magnitude[bins])])
            peaks[label]=dict(frequency_hz=float(frequencies[at]),peak_amplitude=float(magnitude[at]),bin=at,resolution_hz=44100./len(selected))
        result['lr'[channel]]=dict(start=a,stop=z,frames=z-a,projection_fundamental_hz=110.,
            complex_peak_harmonics=[dict(harmonic=k+1,real=float(value.real),imag=float(value.imag),magnitude=float(abs(value)))for k,value in enumerate(values)],
            raw_FFT_peaks=peaks,no_fit_or_DC_subtraction=True,projection_not_an_independent_F0_estimator=True)
    return result


def summarize(p,role,path,source,fixture,a,m,c,gate,synthetic=None):
    frames=fixture['input']['frames'];need(path.stat().st_size==frames*169*8,'Complete169 trace required')
    trace=np.memmap(path,dtype='=f8',mode='r',shape=(frames,169));index={name:at for at,name in enumerate(p['columns'])}
    try:
        observations,_,_,_=m['summary'].summarize(trace,index,fixture);h=m['hasher'].trace_hash
        entry=[]
        for frame in observations['entry_frames']:
            stop=min(frames,frame+882);channels={}
            for ch in ('l','r'):
                x=trace[frame:stop,index['output_'+ch]];at=int(np.argmax(np.abs(x)))
                channels[ch]=dict(frames=stop-frame,rms=float(rms(x,dtype=np.float64)),peak=float(np.max(np.abs(x))),peak_frame=frame+at)
            entry.append(dict(frame=frame,stop=stop,channels=channels))
        gate_reasons=gate.summarize(trace,index,len(source),fixture['id'])
        state=dict(all169_sha256=sha256(path),common_hash=h(trace,[index[name]for name in p['common_columns']]),
            birth_pair_hash=h(trace,[index[name]for name in p['birth_pair_columns']]),source_pair_hash=h(trace,[index[name]for name in p['source_pair_columns']]),
            innovation_hash=h(trace,[index['innovation_l'],index['innovation_r']]),target_reads_hash=h(trace,[index[name]for name in p['target_read_columns']]),
            target_offsets_hash=h(trace,[index['h56_new_target_phase_offset'],index['h56_old_target_phase_offset']]),
            source_reads_hash=h(trace,[index['h56_read_in_model_l'],index['h56_read_in_model_r']]),source_hz_hash=h(trace,[index['source_hz']]),
            tables=m['executor'].table_summary(Path(str(path)+'.tables56')),
            safety={name:float(np.max(trace[:,index[name]]))for name in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')},
            readonly_stems_exact=bool(np.all(trace[:,index['h56_reader_success']]==1.)and np.all(trace[:,index['h56_reread_stems_exact']]==1.)),
            entry_frames=observations['entry_frames'],birth_count=observations['birth_count'],raw_levels=observations['raw_levels'],entry_output20ms=entry,
            gate_reasons=gate_reasons,
            clocks=c.clock_summary(p,role,Path(str(path)+'.source-clock63'),trace,index),
            continuity={str(width):m['old'].metric_summary(m['levels'].level_windows(source,trace[:len(source)],index,width))for width in CONTINUITY_WIDTHS},
            cross_energy={str(width):a.cross_rows(source,trace,index,0,len(source),width)for width in WIDTHS})
        birth=(trace[:,index['h56_new_valid']]==1.)&(trace[:,index['h56_new_capture_sample']]==trace[:,index['frame']])
        difference=trace[:,index['h56_new_target_phase_offset']]-trace[:,index['h56_new_phase_offset']]
        at_birth=np.asarray(difference[birth]);circular=np.remainder(at_birth+.5,1.)-.5
        state['birth_phase_observability']=dict(actual_capture_births=int(np.count_nonzero(birth)),
            births_with_target_offset_differing_literal_source_offset=int(np.count_nonzero(at_birth!=0.)),
            maximum_absolute_circular_offset_difference=float(np.max(np.abs(circular)))if len(circular)else None,
            finite_birth_offset_differences=bool(np.isfinite(at_birth).all()),
            not_exact_solver_qualified_or_fallback_counts=True,
            no_audible_improvement_inferred=True)
        if synthetic:
            start,stop=synthetic['steady_start'],synthetic['steady_stop'];hz=trace[start:stop,index['source_hz']];positive=hz>0
            state['source_F0']=dict(frames=stop-start,positive_frames=int(np.count_nonzero(positive)),
                max_absolute_cents=float(np.max(np.abs(1200*np.log2(hz[positive]/220.))))if np.any(positive)else None,
                model_valid_frames=int(np.count_nonzero(trace[start:stop,index['model_valid']]==1.)))
            state['complete_cycle_cross_energy']=a.cross_rows(source,trace,index,start,stop,synthetic['complete_cycle_frames'])
        return state
    finally:trace._mmap.close()


def execute(args):
    started=time.monotonic();p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==ident(__file__),'Exact reviewed64 attribution plan required')
    need(p['roles']==ROLES and p['total_captures']==36 and p['builds']==8,'Fixed36/8 scope required')
    for item in p['inputs']+[p['compiler'],p['probe'],p['metric_schema_smoke']]:need(ident(item['path'])==item,'Bound64 input changed')
    need(toolchain()==p['tools'],'Bound tools changed');a,m,c,gate=adapters()
    need(m['inv'].inventory(Path(p['source_snapshot']))==p['baseline_inventory']and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Source/runtime changed')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh owned result required');out.mkdir()
    exports=Path(p['audio_exports']['root']);need(not exports.exists(),'Requested local exports must be fresh')
    report=dict(schema='voxshift-phase-source64-attribution-result-v1',status='started',plan=ident(args.plan),builds=[],cases=[],synthetic=[],contracts=[],checks=[],failures=[],audio_exports=[],keys_accessed=False,device_action=False,CPU_timing_scored=False)
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,**context):
        row=dict(label=label,passed=bool(ok),**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    deadline=started+300;work=None;previous=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    def expire(signum,frame):raise TimeoutError('Original300second attribution window expired; unfinished suffix retained/no retry')
    def remaining(limit):
        left=deadline-time.monotonic()-2.;need(left>0,'Original300second bound exhausted');return min(float(limit),left)
    signal.signal(signal.SIGALRM,expire);signal.alarm(max(1,int(deadline-time.monotonic())));resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work);shutil.copytree(p['include'],work/'include');shutil.copyfile(p['probe']['path'],work/'observer63.cpp');staging=work/'staged-outputs';staging.mkdir()
            binaries={role['id']:build_role(p,role,work,out,m,c,remaining,report,save)for role in p['roles']}
            for group,fixtures in [('cases',p['fixtures']),('synthetic',p['synthetic'])]:
                for item in fixtures:
                    is_synthetic=group=='synthetic';cell=dict(id=item['id'],captures=[],roles={});report[group].append(cell);save()
                    with audio_workspace()as scratch:
                        cell['owned_workspace']=str(scratch)
                        source,transport=a.synthetic_input(item)if is_synthetic else a.original_input(item)
                        fixture=dict(id=item['id'],input=dict(frames=len(transport),body_frames=len(source)),fixed_context_frames=[])if is_synthetic else item
                        cell['input']=dict(frames=len(transport),body_frames=len(source),decoded_f32_sha256=digest(transport))
                        for role in p['roles']:
                            path=scratch/(role['id']+'.f64');pair=[]
                            for traced in ([1]if is_synthetic else p['TRACE']):
                                output,row=c.capture(p,binaries[role['id']][traced],role,p['fixtures'][0]['normalized_controls'],transport,traced,path,remaining)
                                row['birth_selector_bound_by_compiler_argv']=role['birth'];cell['captures'].append(row);pair.append(row['PCM_sha256']);save()
                                check(row['valid']and row['TRACE0_clean'],'actual metadata/Float/TRACE policy',case=cell['id'],role=role['id'],trace=bool(traced));save()
                                need(row['valid']and row['TRACE0_clean'],'Completed capture contract failed; record retained')
                                if traced and is_synthetic:cell.setdefault('output_harmonics',{})[role['id']]=output_spectrum(output,item)
                                if traced and not is_synthetic:wavfile.write(staging/(item['id']+'__role'+role['id']+'_output.wav'),44100,output)
                                del output
                            state=summarize(p,role,path,source,fixture,a,m,c,gate,item if is_synthetic else None);state['PCM_sha256']=pair[0];cell['roles'][role['id']]=state
                            if not is_synthetic:check(pair[0]==pair[1],'TRACE0/1 completePCM exact',case=cell['id'],role=role['id'])
                            check(not any(state['safety'].values())and state['readonly_stems_exact']and state['clocks']['recurrence_passed'],'safety/read/direct-clock witnesses',case=cell['id'],role=role['id'])
                            if role['selector']:check(all(state['clocks']['path_counts'][key]>0 for key in p['required_nonempty_paths']),'source-clock lifecycle paths nonempty',case=cell['id'],role=role['id'])
                            if role['id']=='00'and not is_synthetic:
                                ref=p['references'][item['id']];check(state['PCM_sha256']==ref['state']['complete_PCM_sha256']and state['all169_sha256']==ref['state']['all169_hash'],'00 retained literal fullPCM/all169 exact',case=cell['id'])
                                for row in cell['captures']:
                                    actual={key:value for key,value in row['metadata'].items()if key not in ('generation_source_clock_enabled','source_clock_sidecar_columns')}
                                    expected=next(q['metadata']for q in ref['captures']if q['trace']==row['trace'])
                                    check(actual==expected,'00 complete retained same-TRACE metadata exact',case=cell['id'],trace=row['trace'])
                            if role['id']!='00':
                                base=cell['roles']['00']
                                for key in ('common_hash','tables','entry_frames','birth_count','source_hz_hash','gate_reasons'):check(state[key]==base[key],'all-role tracker/geometry/W/table invariant: '+key,case=cell['id'],role=role['id'])
                                for row in (q for q in cell['captures']if q['role']==role['id']):
                                    old_meta=next(q['metadata']for q in cell['captures']if q['role']=='00'and q['trace']==row['trace'])
                                    actual={key:value for key,value in row['metadata'].items()if key!='generation_source_clock_enabled'}
                                    expected={key:value for key,value in old_meta.items()if key!='generation_source_clock_enabled'}
                                    check(actual==expected,'complete same-TRACE metadata/mappings bridge',case=cell['id'],role=role['id'],trace=row['trace'])
                            save()
                        for left,right in [('10','00'),('11','01')]:
                            x,y=cell['roles'][left],cell['roles'][right]
                            check(x['birth_pair_hash']==y['birth_pair_hash']and x['innovation_hash']==y['innovation_hash']and x['clocks']['sidecar_sha256']==y['clocks']['sidecar_sha256'],
                                'birth-only gain/source/innovation/clock exact',case=cell['id'],pair=[left,right])
                            cell.setdefault('birth_intervention_observability',[]).append(dict(pair=[left,right],
                                target_offsets_changed=x['target_offsets_hash']!=y['target_offsets_hash'],
                                target_reads_changed=x['target_reads_hash']!=y['target_reads_hash'],
                                status='observed_target_read_change'if x['target_reads_hash']!=y['target_reads_hash']else'no_observed_target_read_change',
                                no_unqualified_zero_claim=True))
                        for left,right in [('01','00'),('11','10')]:
                            x,y=cell['roles'][left],cell['roles'][right]
                            check(x['source_pair_hash']==y['source_pair_hash']and x['target_reads_hash']==y['target_reads_hash'],'source-only raw target/offset invariant exact',case=cell['id'],pair=[left,right])
                            check(x['source_reads_hash']!=y['source_reads_hash']and x['clocks']['observed_phase_differs_global_samples']>0,'nonvacuous source read intervention',case=cell['id'],pair=[left,right])
                        if is_synthetic:
                            f0=cell['roles']['00']['source_F0'];check(f0['positive_frames']==f0['frames']and f0['max_absolute_cents']<=25.,'inherited25cent source-F0 control via exact trajectory',case=cell['id'])
                        save();del source,transport
                    cell['owned_workspace_removed']=not scratch.exists();save()
            source,transport=a.synthetic_input(p['synthetic'][0])
            for contract in p['contract_controls']:
                cell=dict(id=contract['id'],captures=[]);report['contracts'].append(cell);controls=list(p['fixtures'][0]['normalized_controls'])
                for key,value in contract['changes'].items():controls[int(key)]=value
                with audio_workspace()as scratch:
                    cell['owned_workspace']=str(scratch)
                    for role in p['roles']:
                        output,row=c.capture(p,binaries[role['id']][0],role,controls,transport,0,scratch/(role['id']+'.f64'),remaining)
                        cell['captures'].append(row);save();expected=transport if contract['id']=='Bypass1'else np.ascontiguousarray(transport.astype(np.float64)*row['metadata']['engine_controls']['gain'],dtype='<f4')
                        check(row['valid']and row['TRACE0_clean']and output.tobytes()==expected.tobytes(),'identity/Mix0/Bypass completeFloat contract',control=cell['id'],role=role['id']);del output;save()
                    check(len({q['PCM_sha256']for q in cell['captures']})==1,'contract completePCM exact across roles',control=cell['id'])
                cell['owned_workspace_removed']=not scratch.exists();save()
            count=sum(len(cell['captures'])for group in ('cases','synthetic','contracts')for cell in report[group]);need(count==36 and len(report['builds'])==8,'Declared36capture/8build cohort incomplete')
            for item in p['inputs']:need(ident(item['path'])==item,'Bound source changed during attribution')
            report.update(captures_completed=count,all_structural_checks_passed=not report['failures'])
            if not report['failures']:
                staged=sorted(staging.glob('*.wav'));need(len(staged)==8,'Exactly8 requested full outputs required');exports.mkdir(parents=True)
                for path in staged:
                    target=exports/path.name;shutil.copyfile(path,target);report['audio_exports'].append(ident(target));save()
                write_json(exports/'manifest.json',dict(plan=ident(args.plan),files=report['audio_exports'],no_normalization=True,no_listening_stage=True,not_a_release=True))
            report['status']='full_attribution_complete_all_failures_retained'
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',all_structural_checks_passed=False,error_type=type(error).__name__,error=str(error))
        if hasattr(error,'details'):report['fatal_gate_predicate_mismatch_details']=error.details
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists(),
            all_case_workspaces_removed=all(not Path(cell['owned_workspace']).exists()for group in ('cases','synthetic','contracts')for cell in report[group]if'owned_workspace'in cell));save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True);q.add_argument('--exports',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare'else execute)(args)


if __name__=='__main__':main()
