"""First rejection screen for the source71 harmonic policy: tracker only.

DSP Lab owns signals, process execution, provenance and temporary workspaces.
Named voice fixtures, the detached current-engine analysis feed and strict
joint truth masks are VoxShift policy. No renderer, private audio or device.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time
import numpy as np
from dsp_lab.provenance import sha256,toolchain,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OWN=ROOT/'evidence/adaptive71'
ANCESTOR=ROOT/'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
RUNTIME='58b0d3df78611089b80d910fad3a3295360c69d2'
BASE='d0534bc85041d82897d0b4c1d97ba974b38f9f1451b6b92e355d7e4ec0aeb6c8'
CANDIDATE='7bf88cd08b53e2fac8832d98bb2bfe2c28fc0fac05964c506f0101973dd7c615'
MACRO='VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS'
SOURCE=Path('plugins/VoxShift/src')
LOAD=ROOT/'research/blocked-pitch/worker41/loading41.py'
DEPENDENCIES=ROOT/'research/blocked-pitch/worker41/heap_bridge41.py'
HASH_HELPER=ROOT/'research/blocked-pitch/dropout42/handoff48-observer01/handoff48.py'
ROLES=(dict(id='literal',project='baseline',selector=0),dict(id='OFF',project='candidate',selector=0),
       dict(id='ON',project='candidate',selector=1))
DIAGNOSTICS=('eligible_winner_publications','unsupported_selected_offset_publications','refused_fit_publications',
    'period_mismatch_publications','supported_fit_publications','reranked_publications')

def need(ok,message):
    if not ok:raise ValueError(message)

def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

def modules():
    old=load(ROOT/'research/adaptive68/fixtures68.py','fixtures68')
    return old,load(HERE/'fixtures71.py','tracker71_fixtures'),load(HERE/'metrics71.py','tracker71_metrics'),dict(
        inv=load(LOAD,'tracker71_existing_inventory'),dependencies=load(DEPENDENCIES,'tracker71_existing_dependencies'),
        hashes=load(HASH_HELPER,'tracker71_existing_hash_helper'))

def protected_columns(columns):
    return [name for name in columns if name.startswith(('analysis_','reference_','full_range_','crossings_','crossing_candidate_'))
        or name in ('frame','callback','callback_offset','samples_seen','yin_global_minimum','yin_near_minimum_troughs',
            'original_earliest_eligible_lag','original_eligible_troughs','selection_ready','selection_updated',
            'selection_rms','selection_samples_seen','selection_estimate_sample','selection_voiced')]

def prepare(args):
    need(toolchain()['source_commit']==TOOLS,'Exact tools316 required')
    old,fixtures,metrics,m=modules();ancestor=json.loads(ANCESTOR.read_text())
    need(ancestor['runtime_source_commit']==RUNTIME and len(ancestor['flags'])==32
        and m['inv'].inventory(Path(ancestor['include']))==ancestor['header_inventory'],'Actual runtime58/full32 required')
    need(sha256(ROOT/SOURCE/'AdaptiveVoiceTracker.h')==BASE and sha256(HERE/'src/AdaptiveVoiceTracker.h')==CANDIDATE,
        'Current69 baseline and reviewed isolated71 source required')
    source_plan=json.loads((HERE/'source-plan.json').read_text())
    need(source_plan['candidate']['sha256']==CANDIDATE,'Candidate source review changed')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh tracker71 plan required')
    out.mkdir(parents=True);freeze=out/'freeze';freeze.mkdir()
    inventories={}
    for role in ('baseline','candidate'):
        target=freeze/role;shutil.copytree(ROOT/SOURCE,target)
        if role=='candidate':shutil.copyfile(HERE/'src/AdaptiveVoiceTracker.h',target/'AdaptiveVoiceTracker.h')
        inventories[role]=m['inv'].inventory(target)
    changed=[name for name in inventories['baseline']if inventories['baseline'][name]!=inventories['candidate'].get(name)]
    need(changed==['AdaptiveVoiceTracker.h']and set(inventories['baseline'])==set(inventories['candidate']),
        'Only isolated tracker71 header may differ')
    cases=[];original={row['id']:old.generate(row)[2]for row in old.SPECS}
    for spec in fixtures.SPECS:
        source,truth,recipe=fixtures.generate(spec)
        need(source.shape==(recipe['frames'],2)and truth.shape==(recipe['frames'],)and source.dtype==np.dtype('<f4')
            and recipe['frames']%128==0 and np.isfinite(source).all(),'Declared finite Float32 source geometry changed')
        if recipe['cohort']=='original20':
            need(all(recipe[key]==original[recipe['id']][key]for key in original[recipe['id']]),'Original20 fixture changed')
        cases.append(recipe)
    need(len(cases)==74 and len({row['id']for row in cases})==74,'Fixed74 fixtures required')
    files=[Path(__file__),HERE/'probe71.cpp',HERE/'fixtures71.py',HERE/'metrics71.py',HERE/'test_metrics71.py',
        HERE/'source-plan.json',HERE/'HYPOTHESIS.md',HERE/'AdaptiveVoiceTracker.h.patch',HERE/'src/AdaptiveVoiceTracker.h',
        ROOT/'research/adaptive68/fixtures68.py',ANCESTOR,LOAD,DEPENDENCIES,HASH_HELPER,
        ROOT/'research/blocked-pitch/opt40/preserve40.py']
    framework=m['inv'].inventory(ROOT/'framework')
    p=dict(schema='voxshift-adaptive71-tracker-only-plan-v1',status='prepared_no_compile_or_capture',recipe=identity(__file__),
        inputs=[identity(path)for path in files],tools=toolchain(),compiler=ancestor['compiler'],system_include=ancestor['compiler_system_include'],
        projects={role:dict(source=str(freeze/role),inventory=inventories[role])for role in ('baseline','candidate')},
        include=ancestor['include'],header_inventory=ancestor['header_inventory'],runtime_source_commit=RUNTIME,
        framework=str(ROOT/'framework'),support_inventory=dict(framework=framework),
        flags=ancestor['flags']+['-DVOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=0'],
        FP=[dict(id='production',flags=[]),dict(id='off',flags=['-ffp-contract=off'])],roles=list(ROLES),
        builds=6,captures=444,case_FP_cells=148,fixtures=cases,pure_aliases=fixtures.PURE_GRID_ALIASES,noise_seed=fixtures.SEED,
        rates=[44100,48000],block=128,observer=identity(HERE/'probe71.cpp'),
        observations='Every public AdaptiveVoiceResult member, all8crossing candidates, analysis/reference fields and six diagnostic counters; nativeFloat64 trace and complete rawcurve/header bytes are temporary only.',
        metrics_spec=metrics.SPEC,
        policy=dict(literal_OFF='Whole full-field trace and all complete raw-curve/header bytes exact to frozen maintained69 literal, perFP.',
            ON_invariants='Raw provider confidence/rms/Hz/period/history, full curves, reference/filter streams, clocks, original eligibility/count/global minimum exact. Reranked selection confidence may change.',
            hard_quality='Whole-transport joint newwrong35/lostcorrect/newinvalid/newinactiveavailability zero in all5streams/all74cases; sameframes, no net-count cancellation.',
            response='Every baseline finite first/first10ms/final10ms correct recovery may not become missing or later; tail time-to-unavailable remains reported.',
            nonvacuity='Original weak-F0-dominant-H4-110 case must have accepted nonzero reranks and strict selected AND confirmed wrong35 reduction with newlycorrect>0 in bothFP.',
            diagnostics='Six cumulative counters monotonic, increments only on actual raw publication, eligible=unsupported+refused+mismatch+supported, reranked<=supported; actual changed chosenlags match rerank counter. Prepare/reset counters zero.',
            endpoint='Runtime58 fit supports[-.5,.5]only; actual current69 offsets outside explicitly abstain/count. Weak250 endpoint limitation remains visible, not a success.',
            absent_truth='The absent110 fundamental leaves physical440 truth, with fixed noise at0/1e-5/1e-3; an old110 anchor is not truth.',
            failures='Retain all failed quality outcomes and continue unchanged cohort; hard protocol/source failures retain incomplete suffix.'),
        CPP=dict(default_omitted_explicit0_full_TU_exact=True,invalid2_fsyntax_only_rejected=True,
            error='Yin_harmonic_distinctiveness_requires_0_or_1',runtime_omitted_capture=False),
        bounds=dict(outer_seconds=600,compile_seconds=90,capture_seconds=30,preprocess_seconds=20,serial=True),
        later_unrun_gates=['Fullengine/renderer/PCM','All45boundary69controls/modes','Policyarithmeticseams','CallbackCPU/deadlines',
            'Naturalvocal/listening/pulsing','Hardware/concurrentproject','Mono/stereoadapter/loading','Productionpromotion'],
        renderer=False,private_audio=False,device=False,CPU_timing=False,production_edited=False,
        cleanup='DSP Lab contexts own all source/header copies, binaries, inputbytes, fullfield traces and rawcurves. Per-case scalarJSON only is retained; no sample/stem/curve payloads in publicJSON.')
    shutil.copyfile(__file__,out/'tracker71.used.py');write_json(out/'plan.json',p);print(json.dumps(identity(out/'plan.json')))

def diagnostic_checks(trace,columns,metadata,selector,off=None):
    ix={name:i for i,name in enumerate(columns)};d=np.asarray(trace[:,[ix['harmonic_'+name]for name in DIAGNOSTICS]])
    delta=np.diff(d,axis=0,prepend=np.zeros((1,6)));publication=trace[:,ix['full_range_updated']]==1.
    tests=dict(initial_final_reset_zero=metadata['diagnostic_initial_reset_zero']and metadata['diagnostic_final_reset_zero'],
        finite_nonnegative_integer=bool(np.isfinite(d).all()and np.all(d>=0)and np.all(d==np.floor(d))),
        monotonic=bool(np.all(delta>=0)),increments_only_on_actual_publications=bool(np.all(delta[~publication]==0)),
        partition=bool(np.all(d[:,0]==d[:,1]+d[:,2]+d[:,3]+d[:,4])),reranks_not_above_supported=bool(np.all(d[:,5]<=d[:,4])),
        final_metadata_exact=bool(np.array_equal(d[-1],np.asarray([metadata['diagnostics'][name]for name in DIAGNOSTICS]))))
    details=dict(final_counts=metadata['diagnostics'],checks=tests)
    if not selector:tests['OFF_all_zero']=bool(np.all(d==0))
    if off is not None:
        before=off[:,ix['yin_selected_lag']];after=trace[:,ix['yin_selected_lag']]
        reranked=publication&(before!=after);unsupported=publication&(before>0)&((off[:,ix['selection_period_samples']]-before<-.5)|(off[:,ix['selection_period_samples']]-before>.5))
        tests['rerank_counter_matches_actual_changed_chosen_lag']=int(np.count_nonzero(reranked))==metadata['diagnostics']['reranked_publications']
        tests['reranks_only_to_later_eligible_lag']=bool(np.all(after[reranked]>before[reranked]))
        tests['eligible_counter_matches_original_winner_publications']=int(np.count_nonzero(publication&(before>0)))==metadata['diagnostics']['eligible_winner_publications']
        tests['unsupported_counter_matches_actual_OFF_offset']=int(np.count_nonzero(unsupported))==metadata['diagnostics']['unsupported_selected_offset_publications']
        details.update(actual_reranked_publications=int(np.count_nonzero(reranked)),
            first12_reranked_frame_indices=[int(n)for n in np.flatnonzero(reranked)[:12]])
    details['passed']=all(tests.values());return details

def execute(args):
    need(sha256(args.plan)==args.reviewed_plan_sha,'Exact root-reviewed71 plan required');p=json.loads(args.plan.read_text())
    need(p['recipe']==identity(__file__)and p['tools']==toolchain(),'Bound71 recipe/tools changed')
    for item in p['inputs']+[p['compiler']]:need(identity(item['path'])==item,'Bound71 input changed: '+item['path'])
    old,fixtures,metrics,m=modules()
    need(p['builds']==6 and p['captures']==444 and len(p['fixtures'])==74 and p['roles']==list(ROLES),'Fixed74/444 cohort changed')
    need(m['inv'].inventory(Path(p['include']))==p['header_inventory'],'Frozen runtime58 changed')
    for project in p['projects'].values():need(m['inv'].inventory(Path(project['source']))==project['inventory'],'Frozen71 source changed')
    out=args.output.resolve();need(out.is_relative_to(OWN)and not out.exists(),'Fresh71 result required');out.mkdir(parents=True)
    report=dict(schema='voxshift-adaptive71-tracker-only-result-v1',status='started',plan=identity(args.plan),
        builds=[],CPP=[],cases=[],checks=[],failures=[],captures_started=0,captures_completed=0,
        renderer=False,private_audio=False,device=False,CPU_timing=False,public_sample_payloads=False)
    save=lambda:write_json(out/'result.json',report)
    def check(ok,label,critical=False,**context):
        row=dict(passed=bool(ok),label=label,critical=critical,**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
        save()
        if critical:need(ok,label)
    started=time.monotonic();deadline=started+600;old_alarm=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE)
    work=None;mappings=[]
    def expire(signum,frame):raise TimeoutError('Declared600second tracker71 harness bound exhausted')
    def remaining(limit):
        left=deadline-time.monotonic()-2.;need(left>0.,'Declared71 harness window exhausted');return min(float(limit),left)
    signal.signal(signal.SIGALRM,expire);signal.alarm(600);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work);projects={}
            for name,project in p['projects'].items():
                sdk=work/name;shutil.copytree(project['source'],sdk/SOURCE);shutil.copytree(p['framework'],sdk/'framework');projects[name]=sdk
                need(m['inv'].inventory(sdk/SOURCE)==project['inventory']and m['inv'].inventory(sdk/'framework')==p['support_inventory']['framework'],'Exported source/framework changed')
            shutil.copytree(p['include'],work/'include');probe=work/'probe71.cpp';shutil.copyfile(p['observer']['path'],probe)
            column_contract=None
            for fp in p['FP']:
                binaries={}
                for role in p['roles']:
                    sdk=projects[role['project']];name=fp['id']+'-'+role['id'];binary=work/name;dep=out/(name+'.d')
                    flags=[*p['flags'],*fp['flags'],'-D'+MACRO+'='+str(role['selector'])]
                    common=[p['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*p['flags'],*fp['flags'],
                        '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-isystem',p['system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(work/'include')]
                    if role['id']=='OFF':
                        digests=[]
                        for label,value in (('omitted',None),('OFF',0),('invalid2',2)):
                            argv=[*common]+([]if value is None else['-D'+MACRO+'='+str(value)])+(['-fsyntax-only']if value==2 else['-E','-P'])+[str(probe)]
                            child=run_case(argv,capture_output=True,text=True,timeout=remaining(20))
                            row=dict(FP=fp['id'],role=label,argv=argv,returncode=child.returncode,stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(),stdout_bytes=len(child.stdout.encode()),stderr=child.stderr)
                            report['CPP'].append(row)
                            if value==2:check(child.returncode!=0 and p['CPP']['error']in child.stderr,'Invalid selector2 rejected',critical=True,FP=fp['id'])
                            else:child.check_returncode();digests.append(row['stdout_sha256'])
                        check(digests[0]==digests[1],'Omitted/explicitOFF preprocessed TU exact',critical=True,FP=fp['id'])
                    argv=[*common,'-D'+MACRO+'='+str(role['selector']),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
                    row=dict(id=name,argv=argv);report['builds'].append(row);save()
                    child=run_case(argv,capture_output=True,text=True,timeout=remaining(90));row.update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);save();child.check_returncode()
                    binding=m['dependencies'].Role(name,sdk,work/'include',RUNTIME,tuple(flags),p['projects'][role['project']]['inventory'],p['header_inventory'],p['support_inventory'])
                    row.update(binary_sha256=sha256(binary),dependencies=m['dependencies'].prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));binaries[role['id']]=binary;save()
                for spec,recipe in zip(fixtures.SPECS,p['fixtures']):
                    audio,truth,generated=fixtures.generate(spec);need(generated==recipe,'Frozen71 input/truth changed')
                    case=dict(id=recipe['id'],FP=fp['id'],input=recipe,roles=[]);case_path=out/(fp['id']+'-'+recipe['id']+'.json')
                    pointer=dict(id=recipe['id'],FP=fp['id'],case_file=str(case_path));report['cases'].append(pointer)
                    with audio_workspace()as scratch:
                        pointer['owned_workspace']=str(scratch);case['owned_workspace']=str(scratch);off=None;literal=None
                        for role in p['roles']:
                            trace=scratch/(role['id']+'.f64');curve=scratch/(role['id']+'.curves')
                            argv=[str(binaries[role['id']]),str(recipe['rate']),'128',str(trace),str(curve)]
                            report['active_capture']=dict(id=recipe['id'],FP=fp['id'],role=role['id'],status='before_run_case');save()
                            timeout=remaining(30);report['captures_started']+=1;report['active_capture']['status']='run_case_requested';save()
                            child=run_case(argv,input=audio.tobytes(order='C'),capture_output=True,timeout=timeout)
                            need(child.returncode==0,'Tracker child failure: '+child.stderr.decode(errors='replace'))
                            meta=json.loads(child.stdout.decode());report['captures_completed']+=1
                            columns=meta['columns'];column_contract=columns if column_contract is None else column_contract
                            check(meta['schema']=='voxshift-adaptive71-tracker-only-v1'and meta['rate']==recipe['rate']and meta['block']==128
                                and meta['frames']==len(audio)and not meta['truth_input']and not meta['renderer_called']and not meta['CPU_timing']
                                and meta['selector']==role['selector']and meta['actual_engine_Section']and meta['stable_energy_reference']
                                and meta['prefer_stable_YIN_on_crossing_conflict']and meta['RNE_each_callback']and columns==column_contract
                                and len(columns)==len(set(columns))and len(columns)>200
                                and trace.stat().st_size==len(audio)*len(columns)*8
                                and curve.stat().st_size==meta['curve_records']*(24+(meta['maximum_lag']+2)*8)
                                and meta['complete_curve_queries']==meta['curve_records']*(meta['maximum_lag']+2),
                                'Complete tracker-only metadata/fullfields/curves',critical=True,id=recipe['id'],FP=fp['id'],role=role['id'])
                            matrix=np.memmap(trace,dtype='=f8',mode='r',shape=(len(audio),len(columns)));mappings.append(matrix)
                            ix={name:i for i,name in enumerate(columns)}
                            check(np.array_equal(matrix[:,ix['frame']],np.arange(len(audio)))and np.array_equal(matrix[:,ix['samples_seen']],np.arange(1,len(audio)+1)),
                                'Complete chronological tracker clock',critical=True,id=recipe['id'],FP=fp['id'],role=role['id'])
                            protected=protected_columns(columns)
                            row=dict(role=role['id'],argv=argv,metadata=meta,complete_fullfield_sha256=sha256(trace),complete_curve_sha256=sha256(curve),
                                complete_fullfield_bytes=trace.stat().st_size,complete_curve_bytes=curve.stat().st_size,
                                protected_columns=protected,protected_sha256=m['hashes'].trace_hash(matrix,[ix[name]for name in protected]))
                            case['roles'].append(row)
                            if role['id']=='literal':literal=row;matrix._mmap.close();mappings=[item for item in mappings if item is not matrix];trace.unlink();curve.unlink()
                            elif role['id']=='OFF':
                                check(row['complete_fullfield_sha256']==literal['complete_fullfield_sha256']and row['complete_curve_sha256']==literal['complete_curve_sha256'],
                                    'Literal/OFF fullfields and completecurve exact before interpretation',critical=True,id=recipe['id'],FP=fp['id'])
                                row['diagnostic_gate']=diagnostic_checks(matrix,columns,meta,0);off=matrix
                                row['quality']=metrics.summarize(matrix,columns,truth,recipe)
                            else:
                                row['diagnostic_gate']=diagnostic_checks(matrix,columns,meta,1,off)
                                check(row['protected_sha256']==case['roles'][1]['protected_sha256']and row['complete_curve_sha256']==case['roles'][1]['complete_curve_sha256'],
                                    'OFF/ON rawprovider confidence/filter/reference/clocks/fullcurves exact',id=recipe['id'],FP=fp['id'])
                                check(np.array_equal(matrix[:,ix['yin_near_minimum_troughs']],matrix[:,ix['original_eligible_troughs']]),
                                    'Original eligible count retained separately from reranked choice',id=recipe['id'],FP=fp['id'])
                                row['quality']=metrics.summarize(matrix,columns,truth,recipe);case['joint']=metrics.joint_compare(off,matrix,columns,truth,recipe)
                                check(case['joint']['passed'],'Wholetransport jointquality/response rejection gate',id=recipe['id'],FP=fp['id'])
                                matrix._mmap.close();mappings=[item for item in mappings if item is not matrix]
                                off._mmap.close();mappings=[item for item in mappings if item is not off];off=None
                                for path in scratch.iterdir():path.unlink()
                            if role['id']!='literal':check(row['diagnostic_gate']['passed'],'Diagnostic publication/partition/reset contract',id=recipe['id'],FP=fp['id'],role=role['id'])
                            write_json(case_path,case);save()
                        if recipe['id']=='weak-F0-dominant-H4-110':
                            before=case['roles'][1]['quality'];after=case['roles'][2]['quality'];joint=case['joint']
                            nonvacuous=case['roles'][2]['metadata']['diagnostics']['reranked_publications']>0
                            for stream in ('selected','confirmed'):
                                nonvacuous&=after['streams'][stream]['body']['wrong_over35c_frames']<before['streams'][stream]['body']['wrong_over35c_frames']
                                nonvacuous&=joint['streams'][stream]['whole_transport']['newly_correct_frames']>0
                            check(nonvacuous,'Weak110 accepted reranks and strict selected/confirmed improvement',FP=fp['id'])
                            case['weak110_nonvacuity_passed']=bool(nonvacuous)
                    pointer['owned_workspace_removed']=not scratch.exists();case['owned_workspace_removed']=not scratch.exists()
                    write_json(case_path,case);pointer['case_identity']=identity(case_path);report['active_capture']=None;save()
            need(len(report['builds'])==6 and report['captures_completed']==444 and len(report['cases'])==148,'Fixed74/bothFP/three-role cohort incomplete')
            for item in p['inputs']:need(identity(item['path'])==item,'Bound71 input changed during execution')
            report.update(status='complete_tracker_rejection_screen_all_outcomes_retained',passed=not report['failures'],complete_cohort=True,
                production_acceptance=False,later_unrun_gates=p['later_unrun_gates'])
    except BaseException as error:
        report.update(status='failure_or_incomplete_retained',passed=False,complete_cohort=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        for matrix in mappings:
            if getattr(matrix,'_mmap',None)and not matrix._mmap.closed:matrix._mmap.close()
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists());save()

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='phase',required=True)
    q=sub.add_parser('prepare');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('execute');q.add_argument('--plan',type=Path,required=True);q.add_argument('--reviewed-plan-sha',required=True);q.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use -I -B');(prepare if args.phase=='prepare'else execute)(args)

if __name__=='__main__':main()
