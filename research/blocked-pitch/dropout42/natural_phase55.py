"""VoxShift-specific full-vocal phase55 qualification; shared transport is DSP Lab.

prepare freezes sources/controls without reading audio. execute needs the exact
reviewed plan. Full local04/06, untouched accepted controls, no fitted comparison,
no retained audio/dense traces, no device or callback-timing claim.
"""
from pathlib import Path
from collections import Counter
import argparse, copy, difflib, importlib.util, json, resource, shutil, sys, warnings
import numpy as np
from dsp_lab.audio import read_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

DROP=Path(__file__).resolve().parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=Path('plugins/VoxShift/src')
CONSUMER=DROP/'physical-phase55-consumer01'
PHYSICAL=OWN/'physical54-plan01/plan.json'
RELEASED=OWN/'released53-plan01/plan.json'
NATURAL=OWN/'natural51-plan05/plan.json'
OLD_OBSERVER=DROP/'natural51-consumer-bridge01/observer/natural51.cpp'
GEN54=DROP/'physical54-observer01/observer54.py'
GEN55=CONSUMER/'observer55.py'
OBSERVER=DROP/'natural-phase55-observer.cpp'
BRIDGE=REPO/'research/blocked-pitch/worker41/heap_bridge41.py'
LOADING=REPO/'research/blocked-pitch/worker41/loading41.py'
HASHES=DROP/'natural-chronology50-observer01/natural50.py'
RETAINED=OWN/'released53-run01/result.json'
ROLES=(dict(id='SDK',project='SDK',capture=0,source=0,physical=0,integrated=0,observe=0),
       dict(id='physical54',project='physical54',capture=1,source=1,physical=1,integrated=0,observe=0),
       dict(id='integrated55-off',project='integrated55',capture=1,source=1,physical=1,integrated=0,observe=1),
       dict(id='integrated55-on',project='integrated55',capture=1,source=1,physical=1,integrated=1,observe=1))

def need(ok,message):
    if not ok: raise ValueError(message)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return module

def identity(path):
    path=Path(path);return dict(path=str(path.resolve()),sha256=sha256(path),bytes=path.stat().st_size)

def bindings():
    p=json.loads(PHYSICAL.read_text());n=json.loads(NATURAL.read_text());r=json.loads(RELEASED.read_text())
    g54=load(GEN54,'natural55_generator54');g55=load(GEN55,'natural55_generator55')
    columns=n['common_columns']+n['appended_columns']+g54.FIELDS+g55.FIELDS
    need(len(columns)==312 and len(set(columns))==312,'Literal312-field schema required')
    need(sha256(PHYSICAL)=='661264299afc26ca7d1fd5c32fdfab6f7d1fd9db79485e336d2dcf40b6ded95c'
         and sha256(NATURAL)=='1955cd157c8e811fcb6867e8dbea752df4ebfb60b81f3fe5e6de7433c2b458a3'
         and sha256(RELEASED)=='e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e',
         'Historical recipes changed')
    return p,n,r,g54,g55,columns

def prepare(args):
    p,n,r,g54,g55,columns=bindings();out=args.output.resolve()
    need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned plan root required')
    need((CONSUMER/'source-plan.json').is_file(),'Sealed55 source plan required')
    observer=g55.source(g54.source(OLD_OBSERVER.read_text()))
    if OBSERVER.exists():need(OBSERVER.read_text()==observer,'Do not replace a prepared observer')
    else:OBSERVER.write_text(observer)
    base=n['projects']['baseline'];projects={}
    for name,header,policy in [('SDK',None,None),('physical54',Path(p['candidate_header']['path']),Path(p['candidate_policy']['path'])),
                               ('integrated55',CONSUMER/'src/LowLatencyVoiceEngine.h',CONSUMER/'src/PhysicalPhaseBirth55.h')]:
        if header:
            # Controlled54/55 inherited a separate refined-trough selection
            # experiment. Restore the actual SDK's unchanged integer-global
            # selection in explicit natural-only copies; never waive its hash.
            original=header.read_text()
            line='            adaptive.yinSelection=VoiceYinSelection::earliestNearRefinedGlobalMinimum;\n'
            need(original.count(line)==1,'Exactly one inherited selector override required')
            corrected=original.replace(line,'',1)
            directory=DROP/'natural-original-selection55'/name;directory.mkdir(parents=True,exist_ok=True)
            derivative=directory/'LowLatencyVoiceEngine.h'
            patch=directory/'original-selector.patch'
            patch_text=''.join(difflib.unified_diff(original.splitlines(True),corrected.splitlines(True),fromfile=str(header),tofile=str(derivative)))
            if derivative.exists():need(derivative.read_text()==corrected and patch.read_text()==patch_text,'Natural-only selector derivative changed')
            else:derivative.write_text(corrected);patch.write_text(patch_text)
            header=derivative
        inventory=copy.deepcopy(base['source_inventory']);extra=[]
        for path in (header,policy):
            if path:inventory[path.name]={k:identity(path)[k] for k in ('sha256','bytes')};extra.append(identity(path))
        projects[name]=dict(base_sdk=base['base_sdk'],source_inventory=inventory,support_inventory=base['support_inventory'],overlays=extra)
    header_inventory=copy.deepcopy(n['header_inventory']);supplement=p['supplemental_shared_header']
    header_inventory['dsp_lab/runtime_harmonic_phase_alignment.hpp']={k:supplement[k] for k in ('sha256','bytes')}
    protected=n['protected50_columns']+['render_active','model_valid','voiced_weight']
    source_protected=['h48_current_index','h48_last_capture','h48_last_retune']
    source_protected += ['h48_new_'+k for k in ('valid','id','N','period','source_hz','start','phase_offset','capture_sample','pitch_ratio','formant_ratio','max_harmonic')]
    source_protected += [k for k in columns if k.startswith(('h50_stage_','h50_new_source_','h51_new_source_','h48_read_new_source_'))]
    need(all(k in columns for k in source_protected),'Exact source/capture field names required')
    context_fields=['frame','source_hz','model_valid','voiced_weight',*[k+'_'+ch for k in ('dry','periodic','innovation','wet','output','model_gain') for ch in ('l','r')]]
    files=[Path(__file__),PHYSICAL,NATURAL,RELEASED,RETAINED,OLD_OBSERVER,GEN54,GEN55,OBSERVER,BRIDGE,LOADING,HASHES,
           CONSUMER/'source-plan.json',CONSUMER/'CONTRACT.md',Path(supplement['path'])]
    files += [Path(p['candidate_header']['path']),CONSUMER/'src/LowLatencyVoiceEngine.h',
              DROP/'natural-original-selection55/physical54/original-selector.patch',
              DROP/'natural-original-selection55/integrated55/original-selector.patch']
    for project in projects.values():files += [Path(x['path']) for x in project['overlays']]
    plan=dict(schema='voxshift-natural-phase55-plan-v1',recipe=identity(__file__),sources=[identity(x) for x in dict.fromkeys(files)],
        tools=toolchain(),compiler=n['compiler'],flags=n['flags'],include=n['include'],header_inventory=header_inventory,
        supplemental_shared_header=supplement,shared_header_origin=n['shared_header_origin'],projects=projects,roles=list(ROLES),
        fixtures=r['fixtures'],columns=columns,protected=protected,source_protected=source_protected,peak_context_fields=context_fields,
        runtime=dict(rate=44100,block=128,arm=0,analysis_band_hz=[80,10000],model_gain_seconds=.00035,minimum_render_hz=110,
                     full_originals_and_suffix=True,no_pitch_guidance=True,
                     yin_selection='ActualSDK earliestNearGlobalMinimum in all roles; explicit one-line natural-only reversion of inherited controlled-source refined selector'),
        guards=['ActualSDK fullPCM and common243 match retained actualSDK baseline',
                'TRACE0/TRACE1 completePCM exact, all312 metadata columns and physicalcontrols exact',
                'physical54 and integrated55-off fullPCM/common280 exact',
                'All declared tracker/control/coverage fields exact across all four roles',
                'No model/filter/future/stale failures; all natural effective estimates remain actual arbitration',
                'Every accepted55 birth has independent finite metadata, no fixed110 availability shortcut',
                'All previous fixed entry contexts and complete unclipped raw output levels retained'],
        sound_acceptance='Descriptive complete signals. No automatic level reduction/fitting or zero-pulsing claim from these guards.',
        bounds=dict(outer_seconds=420,child_seconds=30),audio_retained=False,dense_trace_retained=False,
        no_reference_host=True,no_CPU_timing=True,no_device=True,no_production_promotion=True)
    out.mkdir();shutil.copyfile(__file__,out/'natural_phase55.used.py');write_json(out/'plan.json',plan);print(json.dumps(identity(out/'plan.json')))

def preflight(path):
    plan=json.loads(path.read_text());need(plan['schema']=='voxshift-natural-phase55-plan-v1' and plan['tools']==toolchain()
        and plan['roles']==list(ROLES),'Exact reviewed natural55 policy required')
    for item in [plan['compiler'],*plan['sources']]:need(identity(item['path'])==item,'Bound source changed: '+item['path'])
    _,_,_,g54,g55,columns=bindings()
    need(plan['columns']==columns and OBSERVER.read_text()==g55.source(g54.source(OLD_OBSERVER.read_text())),
         'Observer must remain literal natural243 +54 +55')
    return plan

def summarize(trace,columns,fixture):
    index={k:i for i,k in enumerate(columns)};c=lambda k:trace[:,index[k]]
    births=np.flatnonzero((c('h48_new_valid')==1)&(c('h48_new_capture_sample')==c('frame')))
    entries=np.flatnonzero((c('model_valid')==1)&~np.r_[False,c('model_valid')[:-1]==1])
    fields=['frame','source_hz','render_evidence_hz','render_eligible','model_valid','voiced_weight',
            *[k+'_'+ch for k in ('dry','periodic','innovation','wet','output','model_gain') for ch in ('l','r')],
            *[k for k in columns if k.startswith('h55_new_')]]
    positions=[index[k] for k in fields];fixed=fixture['fixed_context_frames']
    # All original first128-entry windows are retained, even if overlapping.
    windows=[]
    for at in fixture['fixed_model_entry_frames']:
        stop=min(len(trace),at+128);row=dict(frame=at,stop=stop,channels={})
        for ch in ('l','r'):
            row['channels'][ch]={}
            for stem in ('periodic','innovation','wet','output','dry'):
                x=c(stem+'_'+ch)[at:stop];row['channels'][ch][stem]=dict(peak=float(np.max(np.abs(x))),rms=rms(x,dtype=np.float64))
        windows.append(row)
    levels=[]
    for part,a,b in [('body',0,fixture['input']['body_frames']),('suffix',fixture['input']['body_frames'],len(trace))]:
        for stem in ('dry','periodic','innovation','wet','output'):
            for ch in ('l','r'):
                x=c(stem+'_'+ch)[a:b];at=int(np.argmax(np.abs(x)))
                levels.append(dict(partition=part,stem=stem,channel=ch,peak=float(np.max(np.abs(x))),peak_frame=a+at,rms=rms(x,dtype=np.float64)))
    observe=bool(c('h55_observe_available')[0])
    birth_fields=[k for k in columns if k.startswith('h55_new_')]
    bdata=trace[np.ix_(births,[index[k] for k in birth_fields])]
    birth_valid=not observe or bool(len(births)>0 and np.all(np.isfinite(bdata)) and np.all(c('h55_new_birth_metadata_available')[births]==1.))
    clean=lambda x:[[float(v) if np.isfinite(v) else None for v in row] for row in x]
    counts={}
    if observe:
        for k in ('birth_status','birth_ordinary_drift','birth_released_entry','birth_partial_release_entry'):
            counts[k]={str(int(a)):int(b) for a,b in Counter(c('h55_new_'+k)[births]).items()}
    context=set(fixed)
    for level in levels:
        if level['partition']=='body':context.update(f for f in range(level['peak_frame']-1,level['peak_frame']+2) if 0<=f<len(trace))
    if observe:context.update(int(f) for f in births if c('h55_new_birth_status')[f]!=0.)
    context=sorted(context)
    return dict(birth_count=len(births),all_birth_metadata_valid=birth_valid,entry_frames=[int(x) for x in entries],birth_counts=counts,
                birth_fields=birth_fields,birth_rows=clean(bdata),fixed_fields=fields,
                fixed_frames=fixed,fixed_rows=clean(trace[np.ix_(fixed,positions)]),
                own_peak_and_fallback_frames=context,own_peak_and_fallback_rows=clean(trace[np.ix_(context,positions)]),
                original_entry128=windows,raw_levels=levels)

def execute(args):
    plan=preflight(args.plan);need(sha256(args.plan)==args.reviewed_plan_sha,'Exact reviewed plan hash required')
    out=args.output.resolve();need(out.is_relative_to(OWN) and not out.exists(),'Fresh owned result root required');out.mkdir()
    loading=load(LOADING,'natural55_inventory');bridge=load(BRIDGE,'natural55_dependency_proof')
    # Existing natural helper supplies the unchanged chunked/canonical trace hash.
    helper=load(HASHES,'natural55_historical_trace_composition');_,restore,h=helper.preflight(OWN/'natural-chronology50-plan02/plan.json')
    result=dict(schema='voxshift-natural-phase55-result-v1',status='started',plan=identity(args.plan),builds=[],cases=[],
                interpretation_blocked=True,audio_retained=False,dense_trace_retained=False,timing_scored=False,device_action=False)
    work=None;mapping=None;core=resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        with audio_workspace() as work:
            result['owned_workspace']=str(work);include=work/'include';shutil.copytree(plan['include'],include)
            shutil.copyfile(plan['supplemental_shared_header']['path'],include/'dsp_lab/runtime_harmonic_phase_alignment.hpp')
            need(loading.inventory(include)==plan['header_inventory'],'Complete runtime header closure differs');projects={}
            for name,project in plan['projects'].items():
                sdk=work/name;shutil.copytree(project['base_sdk'],sdk)
                for overlay in project['overlays']:shutil.copyfile(overlay['path'],sdk/SOURCE/Path(overlay['path']).name)
                need(loading.inventory(sdk/SOURCE)==project['source_inventory'] and all(loading.inventory(sdk/p)==v for p,v in project['support_inventory'].items()),'Source/support closure differs')
                projects[name]=sdk
            probe=work/'natural-phase55.cpp';shutil.copyfile(OBSERVER,probe)
            need(sha256(probe)==sha256(OBSERVER),'Frozen observer scratch copy differs')
            binaries={}
            for spec in ROLES:
                project=plan['projects'][spec['project']];sdk=projects[spec['project']]
                role=bridge.Role(spec['id'],sdk,include,plan['shared_header_origin'],tuple(plan['flags']),project['source_inventory'],plan['header_inventory'],project['support_inventory'])
                flags={'VOXSHIFT_REALTIME_TEST_ACCESS':1,'VOXSHIFT_TEST_APPLIED_PITCH48':1,
                    'VOXSHIFT_TEST_CAPTURE_REPRESENTATION50':spec['capture'],'VOXSHIFT_TEST_SOURCE_CLOCK51':spec['source'],
                    'VOXSHIFT_OBSERVE_PHYSICAL_PHASE54':spec['physical'],'VOXSHIFT_TEST_PHYSICAL_PHASE54':spec['physical'],
                    'VOXSHIFT_OBSERVE_INTEGRATED_PHASE55':spec['observe'],'VOXSHIFT_TEST_INTEGRATED_PHASE55':spec['integrated'],
                    'VOXSHIFT_TEST_CURRENT_SOURCE_ORACLE54':0,'VOXSHIFT_TEST_FRESH_ENTRY52':0,'VOXSHIFT_TEST_RELEASED_ENTRY53':0}
                for traced in (0,1):
                    name=spec['id']+'-'+str(traced);binary=work/name;dep=out/(name+'.d')
                    argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*plan['flags'],
                        *['-D'+k+'='+str(v) for k,v in flags.items()],'-DVOXSHIFT_DROPOUT42_TRACE='+str(traced),
                        '-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                        '-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv);result['builds'].append(row);write_json(out/'result.json',result)
                    child=run_case(argv,capture_output=True,text=True,timeout=30);row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);child.check_returncode()
                    row.update(binary_sha256=sha256(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)}));binaries[name]=binary
            old=json.loads(RETAINED.read_text());oldcases={c['id']:c for c in old['cases']}
            for fixture in plan['fixtures']:
                case=dict(id=fixture['id'],roles={},captures=[]);result['cases'].append(case)
                with audio_workspace() as scratch:
                    source_path=Path(fixture['original']['local_path']);need(sha256(source_path)==fixture['original']['local_sha256'],'Local vocal original changed')
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(source_path,44100),dtype='<f4')
                    need(len(caught)==1 and len(source)==fixture['input']['body_frames'] and restore.pcm_hash(source)==fixture['input']['body_decoded_f32_sha256'],'Original decoded input changed')
                    transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)));del source
                    need(len(transport)==fixture['input']['frames'] and restore.pcm_hash(transport)==fixture['input']['decoded_f32_sha256'],'Full transport changed')
                    for spec in ROLES:
                        role=spec['id'];digests=[];tracepath=scratch/(role+'.f64')
                        for traced in (0,1):
                            metapath=scratch/(role+'-'+str(traced)+'.json')
                            argv=[str(binaries[role+'-'+str(traced)]),'44100','128',str(tracepath) if traced else '-',str(metapath),
                                  *[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']],'110','.00035','0']
                            output=render_float32(argv,transport,timeout=30);meta=json.loads(metapath.read_text());digest=restore.pcm_hash(output);digests.append(digest)
                            case['captures'].append(dict(role=role,trace=bool(traced),complete_PCM_sha256=digest,metadata=meta))
                            write_json(out/'result.json',result)
                            need(output.shape==transport.shape and meta['rate']==44100 and meta['block']==128 and meta['frames']==len(transport)
                                 and meta['latency_samples']==0 and meta['timed'] is False and meta['natural51_readonly'] is True
                                 and meta['synthetic_guidance_allowed'] is False and meta['handoff48_arm']==0
                                 and meta['trace_columns']==plan['columns'] and meta['trace_rows']==(len(transport) if traced else 0)
                                 and meta['integrated55_compile_enabled']==spec['integrated'] and meta['integrated55_observe_enabled']==spec['observe']
                                 and meta['capture_representation50_compile_enabled']==spec['capture'] and meta['source_clock51_compile_enabled']==spec['source']
                                 and meta['physical54_clock_enabled']==spec['physical'] and meta['physical54_observe_enabled']==spec['physical']
                                 and np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==np.asarray(fixture['normalized_controls'],dtype='<f4').tobytes()
                                 and meta['fp_environment']['caller_controls_preserved'] and meta['fp_environment']['callback_controls_stable'],'Actual controls/role/transport/FP differ')
                            del output
                        need(digests[0]==digests[1] and tracepath.stat().st_size==len(transport)*312*8,'TRACE observation bridge/dimensions differ')
                        mapping=np.memmap(tracepath,dtype='=f8',mode='r',shape=(len(transport),312));index={k:i for i,k in enumerate(plan['columns'])}
                        safety={k:float(np.max(mapping[:,index[k]])) for k in ('model_failures','filter_failures','future_read_attempts','stale_read_attempts')}
                        hashfields=lambda keys:h.trace_hash(mapping,[index[k] for k in keys])
                        state=dict(complete_PCM_sha256=digests[0],common243=h.trace_hash(mapping,list(range(243))),common280=h.trace_hash(mapping,list(range(280))),
                                   protected=hashfields(plan['protected']),source_protected=hashfields(plan['source_protected']),
                                   accepted_birth_mask=h.trace_hash(np.asarray((mapping[:,index['h48_new_valid']]==1)&(mapping[:,index['h48_new_capture_sample']]==mapping[:,index['frame']]),dtype=np.float64).reshape(-1,1),[0]),
                                   safety=safety,observations=summarize(mapping,plan['columns'],fixture))
                        case['roles'][role]=state
                        write_json(out/'result.json',result)
                        need(all(v==0. for v in safety.values()),'Numerical/model/history failure')
                        need(state['observations']['all_birth_metadata_valid'],'Every accepted birth needs independent finite metadata')
                        if role=='SDK':need(digests[0]==fixture['expected_PCM'] and state['common243']==oldcases[fixture['id']]['roles']['SDK-oldglobal']['hashes']['common243'],'ActualSDK preservation bridge failed')
                        else:need(state['protected']==case['roles']['SDK']['protected'],'Tracker/control/gate/coverage changed')
                        if role=='integrated55-off':need(digests[0]==case['roles']['physical54']['complete_PCM_sha256'] and state['common280']==case['roles']['physical54']['common280'],'Integrated55 macro0 bridge failed')
                        if role.startswith('integrated55'):
                            need(state['source_protected']==case['roles']['physical54']['source_protected'] and state['accepted_birth_mask']==case['roles']['physical54']['accepted_birth_mask'],'Current source/capture geometry or birth cadence changed')
                        cache=scratch/(role+'.context.f64')
                        np.ascontiguousarray(mapping[:,[index[k] for k in plan['peak_context_fields']]],dtype='=f8').tofile(cache)
                        mapping._mmap.close();mapping=None;tracepath.unlink();write_json(out/'result.json',result)
                    peak_frames=set()
                    for state in case['roles'].values():
                        for level in state['observations']['raw_levels']:
                            if level['partition']=='body':peak_frames.update(f for f in range(level['peak_frame']-1,level['peak_frame']+2) if 0<=f<len(transport))
                    peak_frames=sorted(peak_frames);case['all_role_body_peak_context_frames']=peak_frames;case['all_role_body_peak_context_fields']=plan['peak_context_fields']
                    for role,state in case['roles'].items():
                        cache=scratch/(role+'.context.f64');mapping=np.memmap(cache,dtype='=f8',mode='r',shape=(len(transport),len(plan['peak_context_fields'])))
                        state['all_role_body_peak_context_rows']=[[float(v) if np.isfinite(v) else None for v in row] for row in mapping[peak_frames]]
                        mapping._mmap.close();mapping=None;cache.unlink()
                case['owned_workspace_removed']=not scratch.exists();write_json(out/'result.json',result)
            need(preflight(args.plan)==plan,'Bound sources changed during execution')
            result.update(status='full_natural_signals_and_unfitted_guards_complete',interpretation_blocked=False)
    except BaseException as error:
        result.update(status='failure_retained_interpretation_blocked',error=repr(error));raise
    finally:
        if mapping is not None:mapping._mmap.close()
        resource.setrlimit(resource.RLIMIT_CORE,core);result['owned_workspace_removed']=work is not None and not work.exists();write_json(out/'result.json',result)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='phase',required=True)
    a=s.add_parser('prepare');a.add_argument('--output',type=Path,required=True)
    a=s.add_parser('execute');a.add_argument('--plan',type=Path,required=True);a.add_argument('--reviewed-plan-sha',required=True);a.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B');(prepare if args.phase=='prepare' else execute)(args)

if __name__=='__main__':main()
