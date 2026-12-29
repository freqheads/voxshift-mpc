"""Short-gap smoother-only diagnostic. Prepare copies source; execute needs root review.

Existing frozen gain/confidence helpers own fixtures and aggregate semantics;
DSP Lab owns native transport, processes, scratch and provenance. No old module
globals or helpers are changed. No private input is opened during prepare.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import resource
import signal
import shutil
import sys
import time
import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
PATCH_ROOT=HERE/'short-gap46'
PATCH_PLAN_SHA='395ff2df6a5303ca6add6e1ab2f15657f3e9f00ef7465829521876f256c412c0'
NEW_ENGINE_SHA='659197939c5eef998340eb55ef36dd2fa76c81709e920e9c2ac26f9477898021'
NEW_RENDERER_SHA='7d14eb5f5218a2eb8165d0f41ad9d14c36dcf96ad401667a1cd9de042a017908'
GAIN_PLAN=REPO/'evidence/blocked-pitch/dropout42/gain-time-plan01/plan.json'
GAIN_PLAN_SHA='7e5da29545c709420802d02de16eb796de98a779b25a760a23d7aac733be94b0'
CONFIDENCE_PLAN=REPO/'evidence/blocked-pitch/dropout42/confidence-release-plan01/plan.json'
GAIN_RECIPE=HERE/'gain_time42.py'
GAIN_RECIPE_SHA='e9b9bf29a49c2774686a3f4ca54132fcebf62bdaf5df9b7199cecdf050cf37e2'
ROLE_IDS=('api-default0','renderer5ms')
SETTINGS=dict(id='installed110',minimum_render_pitch_hz=110.,model_gain_seconds=.00035)

def helpers():
    # Source-identified import; no module-global substitution or old-helper edit.
    import hashlib
    if hashlib.sha256(GAIN_RECIPE.read_bytes()).hexdigest()!=GAIN_RECIPE_SHA:raise ValueError('Sealed gain helper changed')
    spec=importlib.util.spec_from_file_location('voxshift_reentry46_sealed_gain_helpers',GAIN_RECIPE)
    g=importlib.util.module_from_spec(spec);sys.modules[spec.name]=g;spec.loader.exec_module(g)
    return g

EXTRA_FIELDS=(
    ('local_samples_seen','double(local.samplesSeen)'),
    ('full_range_period_samples','local.fullRange.periodSamples'),
    ('full_range_samples_seen','double(local.fullRange.samplesSeen)'),
    ('selection_period_samples','local.fullRangeSelection.periodSamples'),
    ('confirmed_period_samples','local.confirmed.periodSamples'),
    ('confirmed_yin_confidence','local.confirmed.yinConfidence'),
    ('confirmed_evidence_sample','double(local.confirmed.evidenceSample)'),
    ('selected_period_samples','local.selected.periodSamples'),
    ('selected_yin_confidence','local.selected.yinConfidence'),
    ('selected_evidence_sample','double(local.selected.evidenceSample)'),
    ('pre_smoother_initialized','pre[0]'),('pre_smoother_armed','pre[1]'),
    ('pre_smoother_gap_closed_samples','pre[2]'),('pre_smoother_limit_samples','pre[3]'),
    ('smoother_initialized','after[0]'),('smoother_armed','after[1]'),
    ('smoother_gap_closed_samples','after[2]'),('smoother_limit_samples','after[3]'),
)

def observer_source(text,require):
    def replace(a,b):
        nonlocal text
        require(text.count(a)==1,'Observer edit must have one exact context: '+a[:50]);text=text.replace(a,b,1)
    replace('#include "mpc_plugin.h"','#define VOXSHIFT_REALTIME_TEST_ACCESS 1\n#include "mpc_plugin.h"')
    friend='''namespace vox {
struct RealtimeEngineTestAccess {
    static std::array<double,4> smoother(const RealtimeEngine& e) noexcept {
        return {double(e.pitchInitialized_),double(e.pitchSmootherReentryArmed_),
            double(e.pitchSmootherReentryGapSamples_),double(e.pitchSmootherReentryMaxGapSamples_)};
    }
};
}
'''
    replace('namespace dropout42 {',friend+'\nnamespace dropout42 {')
    suffix=' \\\n'.join(' X("'+name+'",'+value+')' for name,value in EXTRA_FIELDS)
    replace(' X("output_r",double(st.outputR))',' X("output_r",double(st.outputR)) \\\n'+suffix)
    replace('void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination){',
        'void observe(vox::RealtimeEngine& engine,std::size_t frame,double* destination,const std::array<double,4>& pre){\n    const auto after=vox::RealtimeEngineTestAccess::smoother(engine);')
    tick='                engine->tick(source[2*frame],source[2*frame+1],output[2*frame],output[2*frame+1],current);'
    replace(tick,'#if VOXSHIFT_DROPOUT42_TRACE\n                const auto pre=vox::RealtimeEngineTestAccess::smoother(*engine);\n#endif\n'+tick)
    replace('observe(*engine,frame,trace.data()+frame*Columns);','observe(*engine,frame,trace.data()+frame*Columns,pre);')
    return text

def cold80(g):
    t=g.gain.time_axis(44100,52920);x=g.gain.tone(t,80.,.2)
    return np.ascontiguousarray(g.gain.stereo(x,x),dtype='<f4')

def prepare(args,g):
    old,levels=g.old,g.levels
    source_id,base,installed=g.binding()
    gain_id,gain_plan=old.read_bound(GAIN_PLAN);policy_id,_=old.read_bound(PATCH_ROOT/'PROSPECTIVE_PLAN.json')
    old.require(gain_id['sha256']==GAIN_PLAN_SHA and policy_id['sha256']==PATCH_PLAN_SHA,'Sealed source/fixture plans changed')
    old.require(old.identity(PATCH_ROOT/'candidate/src/LowLatencyVoiceEngine.h')['sha256']==NEW_ENGINE_SHA and
        old.identity(PATCH_ROOT/'candidate/src/VoxShiftRenderer.h')['sha256']==NEW_RENDERER_SHA,'Reviewed two-header policy changed')
    confidence_id,confidence=old.read_bound(CONFIDENCE_PLAN)
    out=old.output(args.output);shared=out/'freeze/shared/include';shutil.copytree(installed['candidate']['identity']['include'],shared)
    probe=out/'freeze/reentry46_probe.cpp';probe.write_text(observer_source(Path(gain_plan['probe']['path']).read_text(),old.require))
    roles=[]
    for name in ROLE_IDS:
        role=copy.deepcopy(installed);root=out/'freeze'/name
        shutil.copytree(Path(installed['freeze'])/old.SOURCE_RELATIVE,root/old.SOURCE_RELATIVE)
        shutil.copytree(Path(installed['freeze'])/'framework',root/'framework')
        shutil.copyfile(PATCH_ROOT/'candidate/src/LowLatencyVoiceEngine.h',root/old.SOURCE_RELATIVE/'LowLatencyVoiceEngine.h')
        if name=='renderer5ms':shutil.copyfile(PATCH_ROOT/'candidate/src/VoxShiftRenderer.h',root/old.SOURCE_RELATIVE/'VoxShiftRenderer.h')
        role.update(id=name,freeze=str(root),frozen_probe=old.identity(probe),source_inventory=old.inventory(root/old.SOURCE_RELATIVE),reentry_ms=5. if name=='renderer5ms' else 0.)
        role['candidate']['identity']['include']=str(shared);levels.check_role(role);roles.append(role)
    changed=[name for name in roles[0]['source_inventory'] if roles[0]['source_inventory'][name]!=roles[1]['source_inventory'][name]]
    old.require(changed==['VoxShiftRenderer.h'],'Roles must share the new API and differ only in Renderer opt-in')
    expected=copy.deepcopy(installed['source_inventory']);expected['LowLatencyVoiceEngine.h']=roles[0]['source_inventory']['LowLatencyVoiceEngine.h']
    old.require(roles[0]['source_inventory']==expected,'Default0 role changed another installed source')
    fixtures=copy.deepcopy(gain_plan['fixtures'])
    for row in confidence['synthetic']:
        if row['kind'] in ('silence','note') or (row['kind']=='burst' and row['noise_peak']==.12):
            fixtures.append(dict(row,controls=copy.deepcopy(gain_plan['controls']),source_kind='existing-confidence-synthetic'))
    x=cold80(g);fixtures.append(dict(id='cold80-below-gate',frames=len(x),padding_frames=(-len(x))%128,
        decoded_f32_sha256=old.decoded_hash(x),controls=copy.deepcopy(gain_plan['controls']),source_kind='fixed-cold80-control'));del x
    old.require(len(fixtures)==12,'Fixed five plus six phase controls plus cold80 required')
    import re
    columns=re.findall(r' X\("([^"]+)"',Path(gain_plan['probe']['path']).read_text())
    protected=[v for v in columns[:columns.index('model_valid')] if v!='source_hz']+['dry_l','dry_r']
    protected += [name for name,_ in EXTRA_FIELDS if not name.startswith(('pre_smoother','smoother_'))]
    plan=dict(schema='voxshift-reentry46-source-plan-v1',status='source_frozen_not_built_or_rendered',recipe=old.identity(__file__),
        gain_recipe=old.identity(GAIN_RECIPE),gain_plan=gain_id,confidence_fixture_plan=confidence_id,policy_plan=policy_id,
        policy_patch=old.identity(PATCH_ROOT/'short-gap-smoother46.patch'),source_plan=source_id,tools=old.tools(),
        roles=roles,probe=old.identity(probe),original_probe=gain_plan['probe'],sdk_observer=gain_plan['sdk_observer'],
        installed_sdk=gain_plan['installed_sdk'],fixtures=fixtures,settings=SETTINGS,rate=44100,block=128,
        protected_trace_columns=protected,extra_trace_fields=list(EXTRA_FIELDS),
        metadata_label_scope='Inherited default_installed_settings describes gate/gain only. Source hashes and private prepared-limit trace distinguish API0/Renderer5ms.',
        source_policy='Same new LowLatency API with literal default0 versus only Renderer5ms. Tracker/entry/gate/evidence/voicing law/control mapping and phase flags/gain350us unchanged. Closed models remain invalidated.',
        smoother_contract='Only hz smoother initialization can survive after a prior eligible initialized run. For reentry: elapsed interval=prior closed samples+1; retain only elapsed<ceil(rate*5ms), cold/reset/long loss must reinitialize. No held evidence or model.',
        lead_metrics='All full source-aligned10/50ms wet/source and output/source relative-level changes, correction RMS/energy; same active-source and union-loss semantics as sealed helpers. No dense RMS series retained.',
        equality='API0 complete TRACE0=TRACE1=actual installed SDK;5ms TRACE0=TRACE1. All protected tracker/evidence/gate/voiced_weight columns exact across roles before interpretation.',
        framing='Only declared128-frame zero suffix; complete PCM guards include it, original-prefix level metrics exclude it; original partial RMS supports separate.',
        reset_scope='Existing prepare/two accepted resets/first-callback reset plus cold/long-silence source controls; no additional mid-stream host-reset claim. Tiny separate bridge unit covers explicit state reset.',
        build_run_requires_root_review=True,execute_wall_bound_seconds=240,core_soft_limit=0,audio_retained=False,
        dense_trace_retained=False,private_media_opened_during_prepare=False,device_action=False,timing_scored=False)
    shutil.copyfile(__file__,out/Path(__file__).name);write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=old.identity(out/'plan.json'))))

def fixtures(plan,g):
    _,base,_=g.binding()
    for item in g.gain.fixtures(base):yield item
    for f in plan['fixtures'][5:]:
        source=cold80(g) if f['source_kind']=='fixed-cold80-control' else g.levels.synthetic_source(f)
        yield f['id'],source,f['controls'],dict(source_kind=f['source_kind'])

def smoother_summary(data,index,g):
    on=data[:,index['render_eligible']]==1.;pre=data[:,index['pre_smoother_initialized']]==1.
    post=data[:,index['smoother_initialized']]==1.;armed=data[:,index['smoother_armed']]==1.
    previous=np.r_[False,on[:-1]];starts=np.flatnonzero(on&~previous)
    last=np.maximum.accumulate(np.where(on,np.arange(len(on)),-1));prior=np.r_[-1,last[:-1]][starts]
    has=prior>=0;elapsed=starts[has]-prior[has];short=elapsed<math.ceil(44100*.005)
    # Prefix/reset absence and long-gap refusal are checked from source-clock
    # masks; no dependence on an event label or nominal synthetic F0.
    cold_bad=int(np.count_nonzero(pre[starts[~has]]))
    long_bad=int(np.count_nonzero(pre[starts[has][~short]]))
    cold_armed=int(np.count_nonzero(armed & (last<0)))
    cold_initialized=int(np.count_nonzero(post & (last<0)))
    return dict(eligible_entries=len(starts),cold_entries=int((~has).sum()),short_returns=int(short.sum()),long_returns=int((~short).sum()),
        pre_initialized_short_returns=int(np.count_nonzero(pre[starts[has][short]])),
        cold_preinitialized_violations=cold_bad,long_preinitialized_violations=long_bad,
        cold_armed_violations=cold_armed,cold_initialized_violations=cold_initialized,
        prepared_limit_samples=g.old.distribution(data[:,index['smoother_limit_samples']]),
        armed_frames=int(armed.sum()),first_frame_pre_initialized=bool(pre[0]),first_frame_pre_armed=bool(data[0,index['pre_smoother_armed']]),
        elapsed_return_intervals=g.old.distribution(elapsed),post_initialized_frames=int(post.sum()))

def execute(args,g):
    # This entry point is deliberately not invoked by prepare. Root review of
    # the frozen source plan precedes the user's/coordinator's explicit call.
    old,levels=g.old,g.levels;plan_id,plan=old.read_bound(args.plan)
    old.require(old.identity(__file__)==plan['recipe'],'Recipe changed after source freeze')
    old.require(plan['schema']=='voxshift-reentry46-source-plan-v1' and len(plan['fixtures'])==12,'Exact reviewed source plan required')
    for role in plan['roles']:levels.check_role(role)
    out=old.output(args.output);started=time.monotonic();work=None
    report=dict(schema='voxshift-reentry46-result-v1',status='started',plan=plan_id,builds=[],cases=[],audio_retained=False,dense_trace_retained=False,device_action=False,timing_scored=False)
    old_core=resource.getrlimit(resource.RLIMIT_CORE);old_alarm=signal.getsignal(signal.SIGALRM)
    def alarm(signum,frame):raise TimeoutError('Declared reentry46 complete wall bound expired')
    def remaining():
        value=plan['execute_wall_bound_seconds']-(time.monotonic()-started)
        if value<=0:raise TimeoutError('Declared reentry46 complete wall bound expired')
        return value
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,old_core[1]));signal.signal(signal.SIGALRM,alarm);signal.alarm(plan['execute_wall_bound_seconds'])
        with audio_workspace() as work:
            binaries={}
            for role in plan['roles']:
                for traced in (0,1):
                    binary=work/(role['id']+'-trace'+str(traced));dep=out/(binary.name+'.d')
                    argv=[role['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*role['flags'],'-D'+old.TRACE_MACRO+'='+str(traced),
                        '-I'+str(Path(role['freeze'])/old.SOURCE_RELATIVE),'-I'+str(Path(role['freeze'])/'framework'),'-I'+role['candidate']['identity']['include'],
                        '-MD','-MF',str(dep),role['frozen_probe']['path'],'-o',str(binary)]
                    row=dict(role=role['id'],trace=bool(traced),argv=argv);report['builds'].append(row);write_json(out/'result.json',report)
                    child=run_case(argv,capture_output=True,text=True,timeout=remaining());row.update(returncode=child.returncode,stderr=child.stderr);child.check_returncode()
                    row.update(executable=old.identity(binary),dependencies=old.prove_dependencies(dep,role));binaries[(role['id'],traced)]=binary
            for expected,(name,source,controls,binding) in zip(plan['fixtures'],fixtures(plan,g),strict=True):
                old.require(name==expected['id'] and len(source)==expected['frames'] and old.decoded_hash(source)==expected['decoded_f32_sha256'] and controls==expected['controls'],'Frozen fixture changed')
                padding=expected['padding_frames'];transport=np.pad(source,((0,padding),(0,0)));case=dict(id=name,original_frames=len(source),framing_zero_frames=padding,roles=[]);report['cases'].append(case)
                with audio_workspace() as scratch:
                    c=controls;meta_path=scratch/'sdk.json';sdk=render_float32([plan['sdk_observer']['path'],plan['installed_sdk']['path'],'44100','128',str(meta_path),str(c['Pitch']),str(c['Formant']),'0',str(c['Drive']),str(c['Mode']),str(c['Mix']),str(c['Bypass']),str(c['Link']),str(c['Output'])],transport,timeout=remaining())
                    sm=json.loads(meta_path.read_text())
                    old.require(sdk.shape==transport.shape and sm['rate']==44100 and sm['block']==128 and sm['frames']==len(transport) and sm['latency_samples']==0 and sm['timed'] is False and sm['fp_environment']['all_observed_round_to_nearest'] and sm['fp_environment']['observed_caller_fpcr_preserved'],'Actual SDK contract differs')
                    normalized=sm['normalized_controls'];accepted=[format(float(np.float32(v)),'.9g') for v in normalized]
                    level_rows={w:{} for w in levels.LEVEL_WINDOWS};losses={};traces={};outputs={}
                    for role in plan['roles']:
                        role_id=role['id'];captures={};trace=scratch/(role_id+'.f64')
                        for traced in (0,1):
                            meta_path=scratch/(role_id+str(traced)+'.json');argv=[str(binaries[(role_id,traced)]),'44100','128',str(trace) if traced else '-',str(meta_path),*accepted,'110','.00035']
                            captures[traced]=render_float32(argv,transport,timeout=remaining())
                            old.require(captures[traced].shape==transport.shape and np.isfinite(captures[traced]).all(),'Complete finite role PCM required before TRACE comparison')
                            meta=json.loads(meta_path.read_text());g.splice.validate_engine(meta,traced,SETTINGS,normalized,len(transport))
                        old.require(captures[0].tobytes()==captures[1].tobytes(),'TRACE changed role PCM')
                        if role_id==ROLE_IDS[0]:old.require(captures[0].tobytes()==sdk.tobytes(),'API0 differs from actual installed SDK')
                        index={v:i for i,v in enumerate(meta['trace_columns'])};shape=(len(transport),len(index));old.require(trace.stat().st_size==len(transport)*len(index)*8,'Incomplete trace')
                        data=np.memmap(trace,mode='r',dtype=np.float64,shape=shape);prefix=data[:len(source)]
                        try:
                            row=dict(role=role_id,trace0_trace1_exact=True,baseline_actual_sdk_exact=True if role_id==ROLE_IDS[0] else None,metadata=meta,
                                output_sha256=old.decoded_hash(captures[1]),fullband_stems=g.fullband_stems(prefix,index),
                                smoother=smoother_summary(prefix,index,g),framing_suffix=g.splice.audio_scalars(captures[1][len(source):]) if padding else dict(frames=0))
                            case['roles'].append(row) # Preserve diagnostic context if a guard below fails.
                            failure_fields=('model_failures','filter_failures','future_read_attempts','stale_read_attempts','capture_schedule_failures')
                            row['failure_counters_maximum']={key:int(np.max(data[:,index[key]])) for key in failure_fields}
                            old.require(not any(row['failure_counters_maximum'].values()),'Model/filter/read/capture failure counter is nonzero; signal interpretation blocked')
                            row['correction_energy_sum_squares_from_rms']=row['fullband_stems']['correction_pre_drive_wet_minus_dry']['rms']**2*(2*len(source))
                            old.require(not any(row['smoother'][key] for key in ('cold_preinitialized_violations','long_preinitialized_violations','cold_armed_violations','cold_initialized_violations')) and not row['smoother']['first_frame_pre_initialized'] and not row['smoother']['first_frame_pre_armed'],'Cold/reset/expired smoother state survived')
                            limits=row['smoother']['prepared_limit_samples'];expected_limit=math.ceil(44100*role['reentry_ms']*.001)
                            old.require(limits['minimum']==expected_limit and limits['maximum']==expected_limit,'Wrong source policy prepared limit')
                            if binding.get('identity_null'):
                                wet=np.asarray(data[:,[index['wet_l'],index['wet_r']]],dtype=np.float32);gain=float(meta['engine_controls']['gain'])
                                row['identity_wet_exact']=wet.tobytes()==transport.tobytes();row['identity_accepted_gain_exact']=captures[1].tobytes()==(transport.astype(np.float64)*gain).astype(np.float32).tobytes()
                                old.require(row['identity_wet_exact'] and row['identity_accepted_gain_exact'],'Identity accepted-gain null failed');del wet
                            for width in levels.LEVEL_WINDOWS:level_rows[width][role_id]=levels.level_windows(source,prefix,index,width)
                            losses[role_id]=levels.eligibility_losses(prefix,index).tolist()
                        finally:del prefix,data
                        traces[role_id]=(trace,shape,index);outputs[role_id]=row['output_sha256'];del captures
                    old.require(case['roles'][0]['metadata']['trace_columns']==case['roles'][1]['metadata']['trace_columns'],'Role trace schemas differ')
                    if binding.get('identity_null'):
                        case['identity_two_role_output_exact']=outputs[ROLE_IDS[0]]==outputs[ROLE_IDS[1]]
                        old.require(case['identity_two_role_output_exact'],'Identity roles differ in complete output')
                    a=np.memmap(traces[ROLE_IDS[0]][0],mode='r',dtype=np.float64,shape=traces[ROLE_IDS[0]][1]);b=np.memmap(traces[ROLE_IDS[1]][0],mode='r',dtype=np.float64,shape=a.shape)
                    try:
                        index=traces[ROLE_IDS[0]][2];mismatch={v:0 for v in plan['protected_trace_columns']};keep=[index[v] for v in mismatch]
                        for start in range(0,len(transport),16384):
                            counts=np.count_nonzero(a[start:start+16384,keep].view(np.uint64)!=b[start:start+16384,keep].view(np.uint64),axis=0)
                            for key,n in zip(mismatch,counts):mismatch[key]+=int(n)
                        case['protected_trace_bit_mismatches']=mismatch;old.require(not any(mismatch.values()),'Tracker/gate/evidence/voicing weight changed')
                    finally:del a,b
                    case['relative_level_eligibility_loss_associations']={str(w):levels.associate_union_windows(level_rows[w],losses,len(source),w) for w in levels.LEVEL_WINDOWS}
                    case['status']='complete';del source,transport,sdk,level_rows
                case['owned_case_workspace_removed']=not scratch.exists();write_json(out/'result.json',report)
            report['status']='twelve_fixture_two_role_reentry46_complete'
    except BaseException as error:report.update(status='failure_retained',error=repr(error));raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,old_core)
        report.update(owned_workspace_removed=work is not None and not work.exists(),all_owned_binaries_absent=all('executable' not in v or not Path(v['executable']['path']).exists() for v in report['builds']),elapsed_wall_seconds_not_CPU_measurement=time.monotonic()-started);write_json(out/'result.json',report)

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();g=helpers();(prepare if args.phase=='prepare' else execute)(args,g)

if __name__=='__main__':main()
