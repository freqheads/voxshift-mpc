"""Original04/06 preservation bridge for guarded target-power59 selector2.

The plan phase reads source/JSON only. Execution makes exactly eight new59
captures, comparing them to retained58 ON observations within the same FP
policy. The unchanged Float host/169-field transient57 observer and DSP Lab
own transport, workspaces, process bounds and provenance. This is no ABI host.
No listening key, reference plugin, device, install, default or Git operation.

Build and capture helpers are shared by this plugin's later real-preset
adapter; they do not authorize that separate 48-capture/8-SDK-bridge cohort.
"""
from pathlib import Path
import argparse, ast, copy, hashlib, importlib.util, json, resource, shutil
import signal, sys, time, warnings
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent; DROP=HERE.parent; ROOT=DROP.parents[2]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
SOURCE=Path('plugins/VoxShift/src')
BASE_PLAN=OWN/'target-power58-natural-completion-plan04/plan.json'
FULL=DROP/'production-released-entry56-vocals'; TRANSIENT=DROP/'transient57'
OLD=DROP/'target-power58'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
BASE_SHA='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'
CANDIDATE=HERE/'src/LowLatencyVoiceEngine.h'
SOURCE_PLAN=HERE/'source-plan.json'; CONTRACT=HERE/'CONTRACT.md'
POWER_INCLUDE=HERE/'power59_observer.inc'
EXPECTED={
 CANDIDATE:'c7da13ba55883916b1a7386537cef2ef112a44de2d80a8dd74bd41a4bedc2a84',
 SOURCE_PLAN:'4fd0b8c0d5ada4fc193c4cdc226c3d719808c1094403e8d468fc35c26b6a0ec5',
 CONTRACT:'46bb57c79533ade39689e735d6c9ba017a01e63500439e74069cc9bba0cb7d9f',
 POWER_INCLUDE:'d6c31701484b8b36b4fee988eed712ee574f79eca4affb5abe780afb04b50db5',
 OWN/'target-power59-boundary-run01/result.json':'1e7ff6b48a8b90d2a0124d186103b6b47d942a9b54645ad2f41a00f7b56540d0',
 OWN/'target-power59-stress331-run01/result.json':'91f82f1aebfdbb9a394885e5cbd38bd129ac6bd0b8148d8553554f47961d4efb',
 OWN/'target-power58-natural-run01/result.json':'21ca37f79878686c53e852888ed4b15d4400ac871b7db3ef7b5fc4befb4df46d',
 OWN/'target-power58-natural-completion-run02/result.json':'c7b92b148100bec28ce8e7e086c87a3bd418fec9e1482ab78cdf5884e6257382',
}
REFS={'production':OWN/'target-power58-natural-run01/result.json',
      'off':OWN/'target-power58-natural-completion-run02/result.json'}
WIDTHS=(441,2205)
MATCH_MINIMUM=dict(matched_qualified_active_commits=10,
 matched_fraction_of_positive_energy_active_commits=.10,
 materially_changed_scale_commits=1,material_applied_scale_absolute_delta=1.e-6)


def need(ok,message):
    if not ok: raise ValueError(message)


def identity(path):
    p=Path(path).resolve(); return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec); sys.modules[name]=module
    spec.loader.exec_module(module); return module


def json_digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def modules():
    """Load pure existing summaries; never call old native56 bindings/execute."""
    full=load(FULL/'vocals56.py','natural59_full56')
    transient=load(TRANSIENT/'transient57.py','natural59_transient57')
    summary,_,_=transient.setup()
    return dict(full=full,summary=summary,
        inv=load(full.LOADING,'natural59_inventory'),
        dependencies=load(full.BRIDGE,'natural59_dependencies'),
        hasher=load(full.HASHER,'natural59_hashes'),
        old=load(OLD/'natural58.py','natural59_old_pure_metrics'),
        executor=load(OLD/'execute_natural58.py','natural59_old_pure_summaries'),
        levels=load(DROP/'confidence_release42.py','natural59_level_windows'),
        observer=load(HERE/'natural59_observer.py','natural59_observer'))


def references():
    result={}
    for policy,path in REFS.items():
        report=json.loads(path.read_text())
        need(report['owned_workspace_removed'],'Retained58 cleanup must be complete')
        cases=[case for case in report['cases'] if case['arithmetic']==policy
               and 'candidate58explicitON' in case['roles']]
        need(sorted(case['id'] for case in cases)==['splice-04','splice-06'],
             'Both original completed58 ON cases required within FP')
        result[policy]={case['id']:case for case in cases}
    return result


def prepare(args):
    need(toolchain()['source_commit']==TOOLS and not toolchain().get('editable_install'),
         'Immutable tools316 required independently of runtime58')
    for path,digest in EXPECTED.items(): need(sha256(path)==digest,'Frozen source/prerequisite changed: '+str(path))
    boundary=json.loads((OWN/'target-power59-boundary-run01/result.json').read_text())
    need(boundary['passed'] and boundary['owned_workspace_removed'], 'Completed same-source59 boundary controls required')
    m=modules(); inv=m['inv']; old=json.loads(BASE_PLAN.read_text()); refs=references()
    need(old['runtime_source_commit']==RUNTIME and len(old['header_inventory'])==65
         and len(old['flags'])==32,'Frozen full32/runtime58 composition required')
    need(inv.inventory(Path(old['include']))==old['header_inventory']
         and inv.inventory(Path(old['source_snapshot']))==old['baseline_inventory'],
         'Durable baseline/runtime closure changed')
    need(sha256(Path(old['source_snapshot'])/'LowLatencyVoiceEngine.h')==BASE_SHA,
         'Literal2cd baseline source required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned59 plan required');out.mkdir()
    freeze=out/'freeze'; freeze.mkdir()
    source=freeze/'source';shutil.copytree(old['source_snapshot'],source)
    include=freeze/'include';shutil.copytree(old['include'],include)
    candidate=freeze/'candidate/LowLatencyVoiceEngine.h';candidate.parent.mkdir();shutil.copyfile(CANDIDATE,candidate)
    power=freeze/'power59_observer.inc';shutil.copyfile(POWER_INCLUDE,power)
    generator=m['observer'];ast.parse((HERE/'natural59_observer.py').read_text())
    probe=freeze/'natural59.cpp';probe.write_text(generator.build((TRANSIENT/'observer57.cpp').read_text()))
    need(len(generator.POWER_FIELDS)==40 and len(generator.REASONS)==11
         and probe.read_text().count('#include "power59_observer.inc"')==1,'Version1 observer schema required')
    candidate_inventory=copy.deepcopy(old['baseline_inventory'])
    candidate_inventory['LowLatencyVoiceEngine.h']={k:identity(candidate)[k] for k in ('sha256','bytes')}
    inputs=[Path(__file__),HERE/'natural59_observer.py',POWER_INCLUDE,SOURCE_PLAN,CONTRACT,CANDIDATE,
        FULL/'vocals56.py',FULL/'observer56.py',FULL/'observer56.cpp',FULL/'columns.json',
        TRANSIENT/'transient57.py',TRANSIENT/'observer57.py',TRANSIENT/'observer57.cpp',
        OLD/'natural58.py',OLD/'execute_natural58.py',DROP/'confidence_release42.py',
        DROP/'gain_time42.py',m['full'].LOADING,m['full'].BRIDGE,m['full'].HASHER,BASE_PLAN,
        *EXPECTED.keys()]
    inputs=list(dict.fromkeys(inputs))
    reference_meta={}
    for policy,cases in refs.items():
        reference_meta[policy]={}
        for clip,case in cases.items():
            role=case['roles']['candidate58explicitON']
            captures=[c for c in case['captures'] if c['role']=='candidate58explicitON']
            need(len(captures)==2 and {c['trace'] for c in captures}=={False,True}
                 and all(c['complete_PCM_sha256']==role['complete_PCM_sha256'] for c in captures),
                 'Both retained58 trace variants must agree')
            reference_meta[policy][clip]=dict(state_digest=json_digest(role),
                complete_PCM_sha256=role['complete_PCM_sha256'],all169_hash=role['all169_hash'],
                source_table_sha256=role['tables']['source_sha256'],target_table_sha256=role['tables']['target_sha256'],
                controls={key:captures[0]['metadata'][key] for key in ('normalized_controls','plain_controls','engine_controls')})
    plan=dict(schema='voxshift-target-power59-original-preservation-plan-v1',
        status='frozen_plan_no_audio_decode_build_or_capture',recipe=identity(__file__),
        tools=toolchain(),sources=[identity(p) for p in inputs],
        candidate=identity(candidate),source_proposal=identity(SOURCE_PLAN),source_contract=identity(CONTRACT),
        prerequisites=[identity(path) for path in EXPECTED if 'result.json'==path.name and '59-' in str(path)],
        reference_results={key:identity(value) for key,value in REFS.items()},references=reference_meta,
        source_snapshot=str(source),baseline_inventory=old['baseline_inventory'],
        candidate_inventory=candidate_inventory,include=str(include),header_inventory=old['header_inventory'],
        runtime_source_commit=RUNTIME,flags=old['flags'],compiler=old['compiler'],
        compiler_system_include=old['compiler_system_include'],base_sdk=old['base_sdk'],support_inventory=old['support_inventory'],
        probe=identity(probe),power_include=identity(power),columns=old['columns'],
        protected_columns=json.loads((OWN/'production-entry56-vocals-plan03/plan.json').read_text())['protected_columns'],
        ON_exact_columns=old['invariants']['ON_exact_columns'],power_fields=generator.POWER_FIELDS,
        power_reasons=generator.REASONS,fixtures=old['fixtures'],FP=old['FP'],TRACE_variants=[0,1],
        roles=[dict(id='candidate59cap2',candidate=True,observer_API=1,actual_selector=2)],
        runtime=old['runtime'],profile='primaryDrive0Mix100',new_capture_count=8,new_build_count=4,
        preservation=dict(compare='WITHIN each FP against retained completed58explicitON; no old observation repeated',
            exact_original_fields=['complete_PCM_sha256','all169_hash','protected_hash','ON_protected157_hash',
                'accepted_birth_mask','observations','safety','model_table_bytes','tables','coverage','first_engagement',
                'energies','levels','raw_adjacent_steps','readonly_reads_exact','identical_context_rows'],
            power_common_fields='All retained old slim per-commit fields/requested/applied/energy/reason values and scale summaries match exactly; old full C1 rows unavailable, no invented witness',
            differences=['sidecar39→40 doubles','selector1→actual2','appended capLimited counter0'],
            no_audio_or_dense_trace_bytes_retained=True,
            metadata='Exact normalized/plain/engine mappings and original metadata within FP; cross-FP physical equality never assumed'),
        prospective_reporting_additions=dict(entry_output20ms='direct final output L/R peak+frame/RMS over each [entry,entry+882) bounded by transport',
            final_partial_body_windows='Every nonempty final10/50ms partial; frame count/source+wet+output peak+frame/RMS. Excluded only from unchanged full-window adjacency gates',
            power_finiteness='per scalar field finite/nonfinite count; explicit null for nonfinite telemetry and retained reasons'),
        continuity=old['continuity'],shifted_coverage=old['shifted_coverage'],
        bounds=dict(outer_seconds=300,compile_seconds=30,render_seconds=60,serial=True,core_soft_limit=0),
        later_profiles=dict(status='UNRUN_SEPARATE_AUTHORIZATION',profiles=['factoryDrive15Mix55','wetDrive15Mix100'],
            SDK_baseline_bridge_captures=8,role_captures=48,
            exact_SDK_mapping_result=identity(OWN/'preset-control59-mapping-execution-run01/result.json')),
        claims_excluded=['listening acceptance','all pulsing fixed','universal sonic parity','CPU/callback/miss/headroom acceptance',
            'ARM/MPC qualification','installed artifact','production/default/release promotion'],
        privacy=dict(private_vocals_local=True,no_listening_key_access=True,no_network_or_device=True),
        cleanup='DSP Lab audio_workspace owns all builds, source exports, Float PCM, dense traces and table dumps; retain only source/plan/hashes/scalars/failure logs')
    shutil.copyfile(__file__,out/'natural59.used.py')
    write_json(out/'plan.json',plan); print(json.dumps(identity(out/'plan.json')))


def build_role(p,arithmetic,role,work,out,m,remaining,report,save):
    """Build the existing observer against an explicit role/source inventory."""
    name=arithmetic['id']+'-'+role['id'];sdk=work/name
    shutil.copytree(p['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(p['source_snapshot'],sdk/SOURCE)
    if role['candidate']:shutil.copyfile(p['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
    expected=p['candidate_inventory'] if role['candidate'] else p['baseline_inventory']
    need(m['inv'].inventory(sdk/SOURCE)==expected and all(m['inv'].inventory(sdk/k)==v for k,v in p['support_inventory'].items()),
         'Actual59 role source/support differs')
    binding=m['dependencies'].Role(name,sdk,work/'include',p['runtime_source_commit'],tuple(p['flags']),
        expected,p['header_inventory'],p['support_inventory'])
    binaries={};probe=work/'natural59.cpp';power=work/'power59_observer.inc'
    for traced in p['TRACE_variants']:
        binary=work/(name+'-'+str(traced));dep=out/(name+'-'+str(traced)+'.d')
        argv=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*arithmetic['extra_flags'],
            '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE='+str(traced),
            '-DVOXSHIFT_TARGET_POWER58_OBSERVER_API='+str(role['observer_API']),
            '-DVOXSHIFT_NATURAL59_SELECTOR='+str(role['actual_selector']),
            '-isystem',p['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(work/'include'),
            '-MD','-MF',str(dep),str(probe),'-o',str(binary)]
        row=dict(id=binary.name,argv=argv);report['builds'].append(row);save()
        child=run_case(argv,capture_output=True,text=True,timeout=remaining(p['bounds']['compile_seconds']))
        row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
        row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,
            extra_sources={probe:sha256(probe),power:sha256(power)}));binaries[traced]=binary;save()
    return binaries


def decode_fixture(fixture):
    """Use the unchanged original full-file decoder/tail/framing policy."""
    original=Path(fixture['original']['local_path'])
    need(sha256(original)==fixture['original']['local_sha256'],'Local original source changed')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
    expected=fixture['input'];need(len(caught)==1 and len(source)==expected['body_frames']
        and hashlib.sha256(source.tobytes()).hexdigest()==expected['body_decoded_f32_sha256'],
        'Original full source decode/warning changed')
    transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)))
    need(len(transport)==expected['frames'] and hashlib.sha256(transport.tobytes()).hexdigest()==expected['decoded_f32_sha256'],
         'Original tail/framing changed')
    return source,transport


def capture(p,binary,fixture,transport,traced,path,metadata_path,expected_meta,remaining):
    """Capture the established Float host with frozen actual normalized bits."""
    argv=[str(binary),'44100','128',str(path) if traced else '-',str(metadata_path),
        *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']]]
    output=render_float32(argv,transport,timeout=remaining(p['bounds']['render_seconds']))
    meta=json.loads(metadata_path.read_text());digest=hashlib.sha256(np.ascontiguousarray(output,dtype='<f4').tobytes()).hexdigest()
    valid=output.shape==transport.shape and np.isfinite(output).all();del output
    trace0_clean=bool(traced or (not path.exists() and all(not Path(str(path)+suffix).exists()
        for suffix in ('.tables56','.transient57','.power59'))))
    # Return first: the caller retains every completed output hash/readback
    # before any failed validity gate can abort this no-retry cohort.
    return dict(trace=bool(traced),complete_PCM_sha256=digest,metadata=meta,argv=argv,new_observation=True,
        valid_output=bool(valid),metadata_exact=meta==expected_meta,TRACE0_observation_free=trace0_clean)


def added_descriptions(trace,index,source,body,entries):
    """Prospective missing descriptive fields, without changing any gate."""
    def scalar(x,start):
        at=int(np.argmax(np.abs(x)))
        return dict(frames=len(x),rms=float(rms(x,dtype=np.float64)),peak=float(np.max(np.abs(x))),peak_frame=start+at)
    output=[]
    for entry in entries:
        stop=min(len(trace),entry+882)
        output.append(dict(frame=entry,stop=stop,channels={ch:scalar(trace[entry:stop,index['output_'+ch]],entry) for ch in ('l','r')}))
    partial=[]
    for width in WIDTHS:
        start=(body//width)*width
        row=dict(width=width,start=start,stop=body,frames=body-start,included_in_adjacent_full_window_gate=False,channels={})
        if start<body:
            for ch_n,ch in enumerate(('l','r')):
                row['channels'][ch]={'source':scalar(source[start:body,ch_n],start),
                    **{stem:scalar(trace[start:body,index[stem+'_'+ch]],start) for stem in ('wet','output')}}
        partial.append(row)
    return dict(entry_output20ms=output,final_partial_body_windows=partial)


def summarize_state(p,path,fixture,source,pair,old_case,m):
    """All retained original fields plus version1 descriptive telemetry."""
    body=len(source);index={name:at for at,name in enumerate(p['columns'])}
    need(path.stat().st_size==fixture['input']['frames']*169*8,'Complete original169 trace size differs')
    trace=np.memmap(path,dtype='=f8',mode='r',shape=(fixture['input']['frames'],169))
    try:
        observations,birth,_,_=m['summary'].summarize(trace,index,fixture)
        h=m['hasher'].trace_hash;tables=m['executor'].table_summary(Path(str(path)+'.tables56'))
        safety={key:float(np.max(trace[:,index[key]])) for key in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
        coverage={key:h((trace[:,index[key]]==1.).astype(np.float64).reshape(-1,1),[0]) for key in ('render_active','render_eligible','render_confirmed','model_valid')}
        coverage['positive_voicing']=h((trace[:,index['voiced_weight']]>0.).astype(np.float64).reshape(-1,1),[0])
        state=dict(complete_PCM_sha256=pair[0],all169_hash=sha256(path),
            protected_hash=h(trace,[index[k] for k in p['protected_columns']]),
            ON_protected157_hash=h(trace,[index[k] for k in p['ON_exact_columns']]),
            accepted_birth_mask=h(birth.astype(np.float64).reshape(-1,1),[0]),observations=observations,safety=safety,
            model_table_bytes={key:tables[key] for key in ('sha256','bytes','records')},tables=tables,coverage=coverage,
            first_engagement=m['executor'].first_engagement(trace,index,observations['entry_frames']),
            energies={part:m['executor'].energy_partition(trace,index,a,z) for part,a,z in [('body',0,body),('suffix',body,len(trace)),('transport',0,len(trace))]},
            levels={str(width):m['old'].metric_summary(m['levels'].level_windows(source,trace[:body],index,width)) for width in WIDTHS},
            raw_adjacent_steps={stem:float(np.max(np.abs(np.diff(trace[:body,[index[stem+'_l'],index[stem+'_r']]],axis=0)))) for stem in ('wet','output')},
            readonly_reads_exact=bool(np.all(trace[:,index['h56_reader_success']]==1.) and np.all(trace[:,index['h56_reread_stems_exact']]==1.)))
        context=old_case['identical_context_frames'];fields=old_case['identical_context_fields']
        state['identical_context_rows']=[[float(v) if np.isfinite(v) else None for v in row] for row in trace[context][:,[index[k] for k in fields]]]
        need(np.array_equal(trace[:,index['frame']],np.arange(len(trace)))
            and np.array_equal(trace[:,index['h56_clock']],np.arange(1,len(trace)+1))
            and np.isnan(trace[:,index['yin_refined_global_minimum']]).all(),'Original source clocks/unavailable telemetry differs')
        additions=added_descriptions(trace,index,source,body,observations['entry_frames'])
        powerpath=Path(str(path)+'.power59');need(powerpath.stat().st_size%(40*8)==0,'Version1 power sidecar size differs')
        power=np.fromfile(powerpath,dtype='=f8').reshape(-1,40);fields=p['power_fields'];pi={key:at for at,key in enumerate(fields)}
        old_power=old_case['roles']['candidate58explicitON']['power_policy']
        selected=power[:,[pi[key] for key in old_power['fields']]]
        safe=lambda value:float(value) if np.isfinite(value) else None
        common=[[safe(v) for v in row] for row in selected]
        finite={key:dict(finite=int(np.isfinite(power[:,at]).sum()),nonfinite=int((~np.isfinite(power[:,at])).sum())) for at,key in enumerate(fields)}
        counters=[];previous=np.zeros(11)
        if len(power):
            frames,starts,counts=np.unique(power[:,0],return_index=True,return_counts=True)
            for frame,start,count in zip(frames,starts,counts):
                group=power[start:start+count];current=group[-1,-11:]
                reasons=np.bincount(group[:,14].astype(np.int64),minlength=11)
                if not np.all(group[:,-11:]==current) or not np.array_equal(current-previous,reasons):counters.append(int(frame))
                previous=current
        power_report=dict(schema_fields=fields,records=len(power),sha256=sha256(powerpath),
            actual_selector_values=np.unique(power[:,7]).tolist(),API_values=np.unique(power[:,6]).tolist(),
            reason_histogram={reason:int(np.count_nonzero(power[:,14]==at)) for at,reason in enumerate(p['power_reasons'])},
            final_reason_counts=power[-1,-11:].tolist() if len(power) else [],counter_mismatch_frames=counters,
            per_field_finiteness=finite,common_fields=old_power['fields'],common_rows_exact_retained58=common==old_power['rows'],
            common_rows_sha256=json_digest(common),reference_common_rows_sha256=json_digest(old_power['rows']),
            clocks6_sha256=hashlib.sha256(np.ascontiguousarray(power[:,:6],dtype='=f8').tobytes()).hexdigest(),
            no_cap_events=bool(len(power) and np.all(power[:,14]!=10.) and np.all(power[:,-1]==0.)),
            old_full_C1_rows_available=False,old_full_C1_not_reconstructed=True)
        power_report['schema_and_ledger_passed']=bool(len(power) and np.all(power[:,6]==1.) and np.all(power[:,7]==2.)
            and not counters and int(np.sum(power[-1,-11:]))==len(power))
        return state,additions,power_report
    finally:
        trace._mmap.close()


def execute(args):
    p=json.loads(args.plan.read_text());need(sha256(args.plan)==args.reviewed_plan_sha and p['recipe']==identity(__file__),
         'Exact peer-reviewed59 plan/recipe required')
    need(p['schema']=='voxshift-target-power59-original-preservation-plan-v1'
         and p['new_capture_count']==8 and p['roles']==[dict(id='candidate59cap2',candidate=True,observer_API=1,actual_selector=2)],
         'Only eight original59 selector2 captures authorized')
    need(toolchain()==p['tools'],'Tools changed')
    for item in p['sources']:need(identity(item['path'])==item,'Bound source changed: '+item['path'])
    need(identity(p['probe']['path'])==p['probe'] and identity(p['power_include']['path'])==p['power_include']
         and identity(p['candidate']['path'])==p['candidate'] and identity(p['compiler']['path'])==p['compiler'],
         'Frozen artifacts/compiler changed')
    refs=references();m=modules();need(m['inv'].inventory(Path(p['source_snapshot']))==p['baseline_inventory']
        and m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Frozen source/runtime changed')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned bridge result required');out.mkdir()
    report=dict(schema='voxshift-target-power59-original-preservation-result-v1',status='started',plan=identity(args.plan),
        source_sha256=p['candidate']['sha256'],actual_selector=2,power_columns=40,builds=[],cases=[],checks=[],failures=[],
        audio_retained=False,dense_trace_retained=False,table_bytes_retained=False,
        old_capture_repeated=False,device_action=False,CPU_timing_scored=False,listening_key_access=False)
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,**extra):
        row=dict(label=label,passed=bool(ok),**extra);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    started=time.monotonic();deadline=started+p['bounds']['outer_seconds'];work=None
    core=resource.getrlimit(resource.RLIMIT_CORE);old_signal=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Original59 bridge300s expired; remaining captures incomplete, no retry')
    def remaining(limit):
        value=deadline-time.monotonic()-2.;need(value>0,'Original59 bridge deadline exhausted');return min(float(limit),value)
    signal.signal(signal.SIGALRM,expired);signal.alarm(p['bounds']['outer_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace() as work:
            report['owned_workspace']=str(work);shutil.copytree(p['include'],work/'include')
            shutil.copyfile(p['probe']['path'],work/'natural59.cpp');shutil.copyfile(p['power_include']['path'],work/'power59_observer.inc')
            binaries={}
            for arithmetic in p['FP']:
                binaries[arithmetic['id']]=build_role(p,arithmetic,p['roles'][0],work,out,m,remaining,report,save)
            for arithmetic in p['FP']:
                for fixture in p['fixtures']:
                    prior=refs[arithmetic['id']][fixture['id']];old=prior['roles']['candidate58explicitON']
                    need(json_digest(old)==p['references'][arithmetic['id']][fixture['id']]['state_digest'],'Retained58 state changed')
                    case=dict(id=fixture['id'],arithmetic=arithmetic['id'],captures=[]);report['cases'].append(case);save()
                    with audio_workspace() as scratch:
                        case['owned_workspace']=str(scratch);source,transport=decode_fixture(fixture);pair=[]
                        path=scratch/'candidate59cap2.f64'
                        for traced in p['TRACE_variants']:
                            old_capture=next(c for c in prior['captures'] if c['role']=='candidate58explicitON' and c['trace'] is bool(traced))
                            result=capture(p,binaries[arithmetic['id']][traced],fixture,transport,traced,path,
                                scratch/('capture-'+str(traced)+'.json'),old_capture['metadata'],remaining)
                            case['captures'].append(result);pair.append(result['complete_PCM_sha256']);save()
                            valid=result['valid_output'] and result['metadata_exact'] and result['TRACE0_observation_free']
                            check(valid,'within-FP metadata/Float transport/TRACE0 observation policy',
                                clip=fixture['id'],arithmetic=arithmetic['id'],trace=bool(traced))
                            save();need(valid,'Actual within-FP Float metadata/controls/FP/transport differs; completed observation retained')
                            check(pair[-1]==old_capture['complete_PCM_sha256'],'complete padded Float PCM exact retained58',
                                clip=fixture['id'],arithmetic=arithmetic['id'],trace=bool(traced),actual=pair[-1],expected=old_capture['complete_PCM_sha256'])
                        check(pair[0]==pair[1],'TRACE0/1 complete Float PCM exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                        state,additions,power=summarize_state(p,path,fixture,source,pair,prior,m)
                        case.update(state=state,descriptive_additions=additions,power59=power)
                        exact={key:state[key]==old[key] for key in p['preservation']['exact_original_fields']}
                        case['original_field_equality']=exact
                        for key,ok in exact.items():check(ok,'original58 field exact: '+key,clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(power['common_rows_exact_retained58'],'retained common power per-commit fields exact',clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(power['schema_and_ledger_passed'] and power['no_cap_events'],
                            'version1 actual selector2/11-counter ledger/no-cap preservation scope',clip=fixture['id'],arithmetic=arithmetic['id'])
                        check(all(v==0. for v in state['safety'].values()) and state['readonly_reads_exact'],
                            'ordinary read/safety counters',clip=fixture['id'],arithmetic=arithmetic['id'])
                        del source,transport;save()
                    case.update(owned_workspace_removed=not scratch.exists(),status='complete_all_observations_retained');save()
            need(len(report['builds'])==4 and len(report['cases'])==4
                 and sum(len(c['captures']) for c in report['cases'])==8,'Declared eight-capture cohort incomplete')
            for item in p['sources']:need(identity(item['path'])==item,'Bound source changed during bridge')
            report.update(status='original04_06_preservation_complete',passed=not report['failures'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_signal);resource.setrlimit(resource.RLIMIT_CORE,core)
        report['elapsed_seconds']=time.monotonic()-started
        report['owned_workspace_removed']=work is not None and not work.exists()
        for case in report['cases']:
            if 'owned_workspace' in case:case['owned_workspace_removed']=not Path(case['owned_workspace']).exists()
        report['cleanup']=dict(owned_workspace_removed=report['owned_workspace_removed'],
            all_case_workspaces_removed=all(case.get('owned_workspace_removed',False) for case in report['cases']))
        save()


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B')
    if args.phase=='prepare':prepare(args)
    else:execute(args)


if __name__=='__main__':main()
