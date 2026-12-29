"""Two complete natural clips: exact baseline guards, then entry chronology.

prepare is metadata/source-copy only. The coordinator must separately review
the resulting plan and bound execute to 180 seconds through DSP Lab run_case.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import resource
import shutil
import sys
import warnings

import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
DROP = HERE.parent
REPO = DROP.parents[2]
OWN = REPO/'evidence/blocked-pitch/dropout42'
CONSUMER = DROP/'natural-chronology50-consumer01'
RESTORE = DROP/'listening-recovery50/sdk_restore50.py'
RESTORE_SHA = '2ed58357c047c332103586dff7dbbc1d827f85d579b3b992c671117d2a708c2f'
HANDOFF = DROP/'handoff48-observer01/handoff48.py'
HANDOFF_SHA = '06fc43d8c4fb1ee7f00b7da625861ce6b2e845a1b90551548ca451bb86fa65c5'
SPLICE = DROP/'diagnostic42_splice.py'
SPLICE_SHA = '29544b69c972cd74e85a6956dba86f18560abdc9e5aca234542c128832253e4e'
ENGINE_SHA = 'bcf60804fc809bf2ac9ed65a8f8839f19140815a756b397ae3ef5de2b9e571e7'
OBSERVER_SHA = 'ee55c41a5649d7097cf4bb72378106e755166fa1cfdb49f510f14b1f23219f17'
PIN = '3160e600016fb92effabd4c3dd222598dac817c8'
IDS = ('splice-04','splice-06')
RATE, BLOCK = 44100, 128
LEAD, FOLLOW = 2205, 1103
OFFSETS = (-1,0,1,16,32,64,128)
ROLES = (('original97',1),('natural197',0),('natural197',1))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(path):
    path = Path(path)
    return dict(path=str(path.absolute()),sha256=sha256(path),bytes=path.stat().st_size)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def bindings():
    need(sha256(RESTORE)==RESTORE_SHA and sha256(HANDOFF)==HANDOFF_SHA and sha256(SPLICE)==SPLICE_SHA,
         'Frozen maintained consumer compositions changed')
    restore = load(RESTORE,'natural50_retained_restore_helpers')
    base,role,inputs,originals,actual = restore.bindings()
    h = load(HANDOFF,'natural50_retained_trace_hash')
    need(toolchain()['source_commit']==PIN and
         sha256(CONSUMER/'src/LowLatencyVoiceEngine.h')==ENGINE_SHA and
         sha256(HERE/'observer50.cpp')==OBSERVER_SHA,'Natural50 source/tools changed')
    return restore,h,base,role,inputs,originals,actual


def inventory(root):
    return {str(p.relative_to(root)):dict(sha256=sha256(p),bytes=p.stat().st_size)
            for p in sorted(root.rglob('*')) if p.is_file()}


def prepare(args):
    restore,h,base,role,inputs,originals,actual = bindings()
    need(not args.output.exists(),'A fresh source plan directory is required')
    args.output.mkdir(parents=True)
    freeze=args.output/'freeze';freeze.mkdir()
    include=freeze/'include';shutil.copytree(base['selected_include'],include)
    projects={}
    for name in ('original97','natural197'):
        sdk=freeze/name;shutil.copytree(role['sdk'],sdk)
        wanted=copy.deepcopy(role['source_inventory'])
        if name=='natural197':
            target=sdk/'plugins/VoxShift/src/LowLatencyVoiceEngine.h'
            shutil.copyfile(CONSUMER/'src/LowLatencyVoiceEngine.h',target)
            wanted['LowLatencyVoiceEngine.h']={k:identity(target)[k] for k in ('sha256','bytes')}
        need(inventory(sdk/'plugins/VoxShift/src')==wanted,'Unexpected source role delta')
        projects[name]=dict(sdk=str(sdk),source_inventory=wanted,support_inventory=role['support_inventory'])
    probes={}
    for name,path in [('original97',Path(base['probes']['direct']['path'])),('natural197',HERE/'observer50.cpp')]:
        target=freeze/(name+'.cpp');shutil.copyfile(path,target);probes[name]=identity(target)
    fixed=[RESTORE,HANDOFF,SPLICE,CONSUMER/'source-plan.json',CONSUMER/'CONTRACT.md',HERE/'PLAN.md',
           HERE/'observer50.py',HERE/'observer50.cpp',REPO/'evidence/blocked-pitch/dropout42/parabolic47-native-plan04/plan.json']
    fixtures=[]
    for name in IDS:
        row=actual[name]
        fixtures.append(dict(id=name,original=originals[name],input=inputs[name],
            expected_PCM=row['complete_output_decoded_f32_sha256'],
            normalized_controls=row['metadata']['normalized_controls']))
    plan=dict(schema='voxshift-natural50-executable-source-plan-v1',status='prepared_not_compiled_or_run',
        recipe=identity(__file__),sources=[identity(p) for p in fixed],tools=toolchain(),
        compiler=identity('/usr/bin/clang++'),flags=base['flags'],projects=projects,
        include=str(include),header_inventory=base['header_inventory'],probes=probes,
        roles=[dict(role=r,trace=bool(t)) for r,t in ROLES],fixtures=fixtures,
        sample_rate=RATE,block=BLOCK,request_arm=0,natural_requests_always_disabled=True,
        all_complete_outputs_must_match_actual_SDK=True,original97_trace_prefix_exact=True,
        chronology=dict(boundary_offsets=list(OFFSETS),lead_frames=LEAD,follow_frames=FOLLOW,
            existing_active_context=dict(window_frames=441,source_rms_dbfs=-45),
            exact_gain_clamps=[0,4],reference_update_threshold=1e-12,
            whole_clips_and_zero_suffix=True,no_natural_pitch_truth=True,
            no_RMS_alone_artifact_verdict=True),
        bounds=dict(outer_seconds=180,explicit_child_seconds=30,serial=True,core_soft_limit=0),
        private_preview_modified=False,reference_host_load=False,device_action=False,
        audio_or_dense_trace_retained=False,quality_or_CPU_acceptance=False)
    shutil.copyfile(__file__,args.output/'natural50.used.py')
    write_json(args.output/'plan.json',plan)
    print(json.dumps(identity(args.output/'plan.json')))


def preflight(path):
    restore,h,base,role,inputs,originals,actual=bindings()
    plan=json.loads(path.read_text())
    need(plan['schema']=='voxshift-natural50-executable-source-plan-v1' and
         plan['recipe']==identity(__file__) and plan['tools']==toolchain() and
         plan['flags']==base['flags'] and plan['request_arm']==0,'Reviewed source/role policy changed')
    for item in [*plan['sources'],plan['compiler'],*plan['probes'].values()]:
        need(identity(item['path'])==item,'Bound source/tool changed: '+item['path'])
    need(inventory(Path(plan['include']))==plan['header_inventory'],'Frozen shared headers changed')
    for project in plan['projects'].values():
        sdk=Path(project['sdk'])
        need(inventory(sdk/'plugins/VoxShift/src')==project['source_inventory'] and
             all(inventory(sdk/p)==v for p,v in project['support_inventory'].items()),'Frozen role closure changed')
    return plan,restore,h


def finite(value):
    value=float(value)
    return value if math.isfinite(value) else None


def edges(mask):
    return np.flatnonzero(mask & ~np.r_[False,mask[:-1]])


def chronology(data,index,fixture):
    """VoxShift stage association, not an audible-pulse or pitch detector."""
    n=len(data);body=fixture['input']['body_frames'];frames=np.arange(n)
    c=lambda name:data[:,index[name]]
    b=lambda name:c(name)==1.
    need(np.array_equal(c('frame'),frames) and np.array_equal(c('observation_samples'),frames+1),
         'Actual source clock changed')
    need(np.all(c('h48_view_requested')==0.) and np.all(c('h48_view_synthetic')==0.) and
         np.all(c('h48_view_has_publication')==0.),'Natural guidance must stay off')
    for name in ('updated','sample','samples_seen','hz','period','confidence','ready','voiced'):
        a=c('h48_effective_'+name);z=c('h48_arbitrated_'+name)
        need(np.array_equal(a.view('u8'),z.view('u8')),'Diagnostic changed a natural estimate: '+name)
    ready=b('h48_effective_ready');voiced=b('h48_effective_voiced')
    confirmed=ready&voiced&b('h48_natural_confirmed')&~b('h48_natural_provisional')
    hz=c('render_evidence_hz');valid_hz=np.isfinite(hz)
    eligible=confirmed&valid_hz&(hz>=110.)&(hz<=1000.)
    need(np.array_equal(confirmed,b('render_confirmed')) and np.array_equal(eligible,b('render_eligible')),
         'Natural confirmation/gate decomposition differs from actual route')
    model=b('model_valid');active=b('render_active');published=b('pitch_voiced')
    masks=dict(analysis_not_ready=~ready,ready_current_unvoiced=ready&~voiced,
        confirmation_wait=ready&voiced&(~b('h48_natural_confirmed')|b('h48_natural_provisional')),
        confirmed_below110=confirmed&valid_hz&(hz<110.),
        confirmed_other_range=confirmed&(~valid_hz|(hz>1000.)),
        eligible_cached_unvoiced=eligible&~published,
        eligible_without_model=eligible&published&~model,
        model_voicing_ramp=model&(c('voiced_weight')<1.))
    kinds={}
    def mark(mask,name):
        for frame in edges(mask):kinds.setdefault(int(frame),[]).append(name)
    mark(model,'model_entry');mark(eligible,'gate_open');mark(active,'voicing_active_entry')
    for channel in ('l','r'):
        gain=c('model_gain_'+channel);ref=c('h48_reference_'+channel)
        mark((gain>0.)&np.r_[False,gain[:-1]==0.]&active,'gain_zero_to_positive_'+channel)
        mark((gain==4.)&active,'gain_clip4_entry_'+channel)
        update=ref>1e-12
        mark(update&np.r_[True,~update[:-1]]&active,'reference_update_reentry_'+channel)
    correction={channel:c('wet_'+channel)-c('dry_'+channel) for channel in ('l','r')}
    active_context={};intervals={}
    for channel in ('l','r'):
        count=body//441
        dry=c('dry_'+channel)[:count*441].reshape(count,441)
        levels=np.sqrt(np.mean(dry*dry,axis=1,dtype=np.float64))
        where=np.flatnonzero(levels>=10.**(-45./20.))
        active_context[channel]=dict(window_frames=441,source_active_dbfs=-45.,
            first_support=[int(where[0]*441),int((where[0]+1)*441)] if len(where) else None,
            active_full_windows=int(len(where)),partial_body_frames=body-count*441,
            sample_accurate_onset_claim=False)
        gain=c('model_gain_'+channel);ref=c('h48_reference_'+channel)
        for label,mask in [('gain_zero',gain==0.),('gain_four',gain==4.),('reference_update',ref>1e-12)]:
            bounds=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(np.int8)))
            intervals[label+'_'+channel]=[dict(start_frame=int(a),stop_frame=int(z),
                body_frames=max(0,min(int(z),body)-min(int(a),body))) for a,z in bounds.reshape(-1,2)]
    event_rows=[];sample_frames=set();last_model=np.maximum.accumulate(np.where(model,frames,-1))
    for frame,names in sorted(kinds.items()):
        entry=dict(frame=frame,seconds=frame/RATE,kinds=names,partition='body' if frame<body else 'zero_suffix')
        for offset in OFFSETS:
            at=frame+offset
            if 0<=at<n:sample_frames.add(at)
        start=max(0,frame-LEAD);stop=min(n,frame+FOLLOW)
        entry['context']=[start,stop]
        if 'model_entry' in names:
            closed_start=int(last_model[frame-1]+1) if frame else 0
            entry['preceding_model_closed_support']=[closed_start,frame]
            entry['preceding_state_exposures']={}
            remaining=np.ones(frame-closed_start,dtype=bool)
            for name,mask in masks.items():
                local=mask[closed_start:frame];where=np.flatnonzero(local)
                first_fail=local&remaining;remaining&=~local
                entry['preceding_state_exposures'][name]=dict(frames=int(np.count_nonzero(local)),
                    first_frame=int(closed_start+where[0]) if len(where) else None,
                    last_frame=int(closed_start+where[-1]) if len(where) else None,
                    source_order_first_failure_frames=int(np.count_nonzero(first_fail)))
            entry['unclassified_closed_frames']=int(np.count_nonzero(remaining))
        channels={}
        for channel in ('l','r'):
            p=c('periodic_'+channel)[start:stop];i=c('innovation_'+channel)[start:stop]
            wet=c('wet_'+channel)[start:stop];dry=c('dry_'+channel)[start:stop]
            post_stop=min(n,frame+FOLLOW);g0=c('model_gain_'+channel)[frame-1] if frame else None
            gain=c('model_gain_'+channel)[frame:min(n,frame+128)]
            post=c('output_'+channel)[frame:post_stop]
            peak=int(frame+np.argmax(np.abs(post)))
            sample_frames.update(x for x in (peak-1,peak,peak+1) if 0<=x<n)
            first=lambda values: next((int(frame+j) for j,v in enumerate(values) if v!=0.),None)
            predicted=p+i
            a=max(0,int(math.ceil(c('h48_new_start')[frame])))
            z=min(n,int(math.ceil(c('h48_new_start')[frame]+c('h48_new_period')[frame])))
            historical=c('dry_'+channel)[a:z]
            channels[channel]=dict(input_rms=rms(dry,dtype=np.float64),input_peak=float(np.max(np.abs(dry))),
                nominal_generation_raw_input_support=[a,z],
                nominal_generation_raw_input_rms=rms(historical,dtype=np.float64) if len(historical) else None,
                nominal_support_is_not_interpolated_table_RMS=True,
                periodic_energy=float(np.dot(p,p)),innovation_energy=float(np.dot(i,i)),
                signed_cross_term=float(2*np.dot(p,i)),wet_energy=float(np.dot(wet,wet)),
                wet_Float32_narrowing_energy_residual=float(np.dot(wet,wet)-np.dot(predicted,predicted)),
                final_postentry_peak=float(np.max(np.abs(post))),final_postentry_peak_frame=peak,
                model_gain_positive_rise_first128=float(max(0.,np.max(gain)-g0)) if g0 is not None else None,
                technical_first_nonzero_periodic=first(c('periodic_'+channel)[frame:post_stop]),
                technical_first_nonzero_correction=first(correction[channel][frame:post_stop]))
        entry['channels']=channels;event_rows.append(entry)
    # Sparse co-occurrences only; full private traces/audio are disposable.
    selected=[dict(frame=int(frame),values={name:finite(data[frame,pos]) for name,pos in index.items()})
              for frame in sorted(sample_frames)]
    deeper={}
    for channel in ('l','r'):
        first=active_context[channel]['first_support'];entries=[e for e in event_rows if 'model_entry' in e['kinds']]
        matching=[e['frame'] for e in entries if first is not None and e['frame']>=first[0]]
        deeper['first_model_entry_after_source_active_'+channel]=matching[0] if matching else None
        for family,key in [('largest_technical_event_gain_rise','model_gain_positive_rise_first128'),('largest_technical_event_post_peak','final_postentry_peak')]:
            values=[(e['channels'][channel][key],e['frame']) for e in event_rows if e['channels'][channel][key] is not None]
            maximum=max((value for value,frame in values),default=None)
            tied=[frame for value,frame in values if value==maximum]
            deeper[family+'_'+channel]=dict(frame=tied[0] if tied else None,value=maximum,exact_tie_count=len(tied))
    return dict(schema='voxshift-natural50-entry-chronology-v1',events=event_rows,sparse_rows=selected,
        full_input_frames=n,original_body_frames=body,event_count=len(event_rows),
        existing_source_active_context=active_context,exact_gain_and_reference_intervals=intervals,
        deeper_selected_contexts=deeper,
        exposure_masks={name:dict(body_frames=int(np.count_nonzero(mask[:body])),
            zero_suffix_frames=int(np.count_nonzero(mask[body:]))) for name,mask in masks.items()},
        body_first_nonzero={name:next((int(j) for j,v in enumerate(c(name)[:body]) if v!=0.),None)
            for name in ('dry_l','dry_r','periodic_l','periodic_r')},
        body_first_nonzero_correction={channel:next((int(j) for j,v in enumerate(correction[channel][:body]) if v!=0.),None)
            for channel in ('l','r')},
        interpretation='Technical stage clocks and selected sparse co-occurrences, not true onset/F0, audible artifact labels or zero transformed-response latency. Contexts overlap; counts are not independent trials.')


def execute(args):
    plan,restore,h=preflight(args.plan)
    need(sha256(args.plan)==args.reviewed_plan_sha and not args.output.exists(),'Exact reviewed plan and fresh result required')
    args.output.mkdir(parents=True)
    report=dict(schema='voxshift-natural50-result-v1',status='started',plan=identity(args.plan),builds=[],cases=[],
        audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False,interpretation_blocked=True)
    core=resource.getrlimit(resource.RLIMIT_CORE);work=None
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            report['owned_workspace']=str(work);binaries={}
            splice=load(SPLICE,'natural50_maintained_metadata_validator')
            for role,traced in ROLES:
                project=plan['projects'][role];sdk=Path(project['sdk'])
                binary=work/(role+'-trace'+str(traced))
                argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                    '-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),
                    *(['-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1'] if role=='natural197' else []),
                    '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                    '-I'+str(sdk/'plugins/VoxShift/src'),'-I'+str(sdk/'framework'),'-I'+plan['include'],
                    plan['probes'][role]['path'],'-o',str(binary)]
                child=run_case(argv,capture_output=True,text=True,timeout=30)
                report['builds'].append(dict(role=role,trace=bool(traced),argv=argv,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr))
                child.check_returncode();binaries[(role,traced)]=binary
            for fixture in plan['fixtures']:
                with audio_workspace() as casework:
                    original=fixture['original'];expected=fixture['input']
                    path=Path(original['local_path'])
                    need(sha256(path)==original['local_sha256'],'Original local audio changed')
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(path,RATE),dtype='<f4')
                    need(len(caught)==1 and len(source)==expected['body_frames'] and restore.pcm_hash(source)==expected['body_decoded_f32_sha256'],'Original decoded source differs')
                    transport=np.pad(source,((0,RATE+(-(len(source)+RATE))%BLOCK),(0,0)))
                    need(len(transport)==expected['frames'] and restore.pcm_hash(transport)==expected['decoded_f32_sha256'],'Complete extended input differs')
                    row=dict(id=fixture['id'],status='started',captures=[]);report['cases'].append(row);maps={};metadata={}
                    for role,traced in ROLES:
                        trace=casework/(role+'.f64');meta=casework/(role+'-'+str(traced)+'.json')
                        argv=[str(binaries[(role,traced)]),'44100','128',str(trace) if traced else '-',str(meta),
                            *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035',
                            *(['0'] if role=='natural197' else [])]
                        output=render_float32(argv,transport,timeout=30);m=json.loads(meta.read_text());digest=restore.pcm_hash(output)
                        need(output.shape==transport.shape and digest==fixture['expected_PCM'],'Complete output differs from actual SDK Drive0')
                        splice.validate_engine(m,traced,dict(id='installed110',minimum_render_pitch_hz=110.,model_gain_seconds=.00035),fixture['normalized_controls'],len(transport))
                        if role=='natural197':
                            need(m['natural50_readonly_observer'] is True and m['handoff48_arm']==0 and m['handoff48_compile_enabled']==1,'Natural observer/request role differs')
                        row['captures'].append(dict(role=role,trace=bool(traced),metadata=m,complete_PCM_sha256=digest,actual_SDK_exact=True))
                        if traced:
                            need(trace.stat().st_size==len(transport)*m['trace_column_count']*8,'Detached trace dimensions differ')
                            maps[role]=np.memmap(trace,dtype='=f8',mode='r',shape=(len(transport),m['trace_column_count']));metadata[role]=m
                        del output
                    need(len(metadata['original97']['trace_columns'])==97 and len(metadata['natural197']['trace_columns'])==197 and
                        metadata['natural197']['trace_columns'][:97]==metadata['original97']['trace_columns'],'Original97 trace prefix differs')
                    old_hash=h.trace_hash(maps['original97'],list(range(97)));new_hash=h.trace_hash(maps['natural197'],list(range(97)))
                    need(old_hash==new_hash,'Original97 numerical trace differs under natural observation')
                    index={name:i for i,name in enumerate(metadata['natural197']['trace_columns'])}
                    row.update(status='complete_exact_guards',original97_full_trace_sha256=old_hash,natural97_full_trace_sha256=new_hash,
                        chronology=chronology(maps['natural197'],index,fixture))
                    maps.clear();write_json(args.output/'result.json',report)
                row['owned_case_workspace_removed']=not casework.exists()
            need(preflight(args.plan)[0]==plan,'Frozen source/plan changed during execution')
            report.update(status='both_full_clips_exact_and_entry_chronology_complete',interpretation_blocked=False)
    except BaseException as error:
        report.update(status='failure_retained_interpretation_blocked',error_type=type(error).__name__,error=str(error));raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        report['owned_workspace_removed']=work is not None and not work.exists()
        write_json(args.output/'result.json',report)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use -I -B without -O')
    (prepare if a.phase=='prepare' else execute)(a)
