"""Thin source-first staging for two matched Drive0 qualitative A/B cases.

prepare reads receipts/source and opaque file hashes only. execute decodes only
the two selected reference WAVs for the declared fixed Float view and verifies
shared final assets. Published prepare_ab owns all page/player/copy logic. No
host, render, build, normalization, fitted offset or answer-key read exists.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import resource
import shutil
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import audio_workspace,run_case

HERE=Path(__file__).resolve().parent
DROP=HERE.parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SEED=HERE/'SOURCE_PLAN.json'
SEED_SHA='0cc7141b18dfda4399b7b7a93dffb5a0be18c018b4dbd292e00e4c988feb1036'
AUDIT=OWN/'reference48-capture-audit01/audit.json'
AUDIT_SHA='07c1d0d883e67db77ce431ae9d06755dd0d9464fa6776f58d06c0cc19d9b9fa9'
SDK=OWN/'sdk48-counterpart-run01/result.json'
SDK_SHA='e03c1a28121e671f74101ea33a5e1c42699743c9385313c4a17d4931c740e6ce'
SDK_AUDIT=OWN/'sdk48-counterpart-audit01/result.json'
SDK_AUDIT_SHA='8a05499668253bca674479970bb14d71b35c7bf61a7437a05f5d3e210eba05fc'
API=OWN/'reference48-listening-install01.json'
API_SHA='08c93e3b7debc37b26c84f861383c543cf78bd009fdb5cd36b088b57d168f7e0'
NATIVE=DROP/'parabolic47-native01/native47.py'
NATIVE_SHA='73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'
PIN='3160e600016fb92effabd4c3dd222598dac817c8'
MODULE_SHA='fe36fb8a39690b646f574f787b1a1fc069b55873c102b83fa97d61e390b495f6'
PRIVATE=Path('/private/tmp/voxshift-reference48-listening01')
GAIN=0.707945704460144
IDS=('splice-04/drive0','splice-06/drive0')
SDK_IDS=('cal-neutral','splice-04/drive0','splice-04/drive15','splice-06/drive0','splice-06/drive15')


def bindings():
    for path,expected in ((SEED,SEED_SHA),(AUDIT,AUDIT_SHA),(SDK,SDK_SHA),(SDK_AUDIT,SDK_AUDIT_SHA),(API,API_SHA),(NATIVE,NATIVE_SHA)):
        if sha256(path)!=expected:raise ValueError('Exact completed receipt/source required: '+str(path))
    spec=importlib.util.spec_from_file_location('listening48_frozen_native47',NATIVE)
    n=importlib.util.module_from_spec(spec);sys.modules[spec.name]=n;spec.loader.exec_module(n)
    g,_,_=n.helpers()
    need=g.old.require
    seed=json.loads(SEED.read_text());audit=json.loads(AUDIT.read_text())
    need(audit['assertions']==181 and audit['all_passed'] is True and
        len(audit['checks'])==181 and all(c['passed'] is True for c in audit['checks']),
        'Exact181 independent retained-reference checks required')
    for name in ('successful_result','successful_input_freeze','capture_plan02','capture_recipe'):
        need(n.identity(audit[name]['path'])==audit[name],'Audited reference lineage changed')
    reference=json.loads(Path(audit['successful_result']['path']).read_text())
    need(reference['status']=='all8_reference_only_captures_complete_no_candidate_pairing' and
        len(reference['cases'])==8 and reference['owned_scratch_removed'], 'Successful full reference acquisition required')
    ref={c['id']:c for c in reference['cases']}
    sdk=json.loads(SDK.read_text())
    sdk_audit=json.loads(SDK_AUDIT.read_text())
    need(sdk_audit['status']=='passed' and sdk_audit['actual_result']==n.identity(SDK),
        'Exact independent successful SDK metadata/hash/cleanup audit required')
    need(sdk['schema']=='voxshift-sdk48-counterpart-result-v1' and
        sdk['status']=='all5_SDK_captures_and4_raw_fixed_reference_pairs_complete' and
        sdk['all5_source_gates_passed'] is True and sdk['voice_pairing_qualified'] is True and
        sdk['owned_scratch_removed'] is True and tuple(c['id'] for c in sdk['cases'])==SDK_IDS and
        len(sdk['pairs'])==4 and sdk['device_action'] is False and sdk['timing_scored'] is False,
        'Successful exact five-case SDK acquisition/pairing required before staging')
    need(n.identity(sdk['plan']['path'])==sdk['plan'],'Actual SDK plan changed')
    sdk_plan=json.loads(Path(sdk['plan']['path']).read_text())
    need(sdk_plan['schema']=='voxshift-sdk48-executable-plan-v1' and
        sdk_plan['bindings']['reference_result']==audit['successful_result'] and
        sdk_plan['bindings']['reference_input_freeze']==audit['successful_input_freeze'] and
        n.identity(sdk_plan['recipe']['path'])==sdk_plan['recipe'], 'SDK source or matched reference binding changed')
    for name,expected in (('library',seed['SDK_gate']['required_existing_library_sha256']),
                          ('probe',seed['SDK_gate']['required_existing_observer_sha256'])):
        bound=sdk_plan['artifacts'][name]
        need(bound['sha256']==expected and n.identity(bound['path'])==bound,'Qualified retained SDK artifact changed')
    inputs=json.loads(Path(audit['successful_input_freeze']['path']).read_text())
    reference_inputs={Path(row['path']).stem:row for row in inputs['inputs']}
    sdk_freeze=SDK.parent/'input-freeze.json';prepared=json.loads(sdk_freeze.read_text())
    need(prepared['reference']==audit['successful_input_freeze'] and prepared['all_frozen_before_first_SDK'] is True,
        'SDK matched input-freeze provenance differs')
    fields=('frames','body_frames','old_transport_frames','decoded_f32_sha256','body_decoded_f32_sha256',
            'old_transport_prefix_decoded_f32_sha256','suffix_decoded_f32_sha256','suffix_all_zero')
    for name,row in prepared['prepared'].items():
        wanted=reference_inputs[name]
        need(row['proof']=={k:wanted[k] for k in fields} and row['wav']['sha256']==wanted['wav']['sha256'] and
            row['wav']['bytes']==wanted['wav']['bytes'],'Complete prepared SDK/reference input differs')
    need(set(prepared['prepared'])==set(reference_inputs),'All three matched prepared inputs required')
    sdk_rows={c['id']:c for c in sdk['cases']}
    for declared in sdk_plan['cases']:
        row=sdk_rows[declared['id']];meta=row['metadata'];frames=row['input']['proof']['frames']
        need(row['status']=='complete_all_source_metadata_FP_shape_hash_gates' and
            row['input']==prepared['prepared'][declared['input_id']] and meta['rate']==44100 and meta['block']==128 and
            meta['frames']==frames and meta['timed'] is False and meta['latency_samples']==0 and
            row['disabled_timing_callback_rows_verified']==frames//128 and
            np.asarray(meta['normalized_controls'],dtype='<f4').tobytes()==
                np.asarray(declared['expected_normalized_f32'],dtype='<f4').tobytes(),
            'Actual SDK case/control/complete-support gate differs')
        fp=meta['fp_environment']
        need(fp['all_observed_round_to_nearest'] is True and fp['observed_caller_fpcr_preserved'] is True,
            'Actual SDK caller FP guard differs')
        if declared['old_output_hash'] is not None:
            prefix=row['historical_Drive15_prefix']
            need(prefix['exact'] is True and prefix['sha256']==declared['old_output_hash'] and
                prefix['frames']==reference_inputs[declared['input_id']]['old_transport_frames'],
                'Both complete historical Drive15 transport prefixes must pass')
    all_raw=[]
    for result in (reference,sdk):
        cache=result['private_cache'];root=Path(cache['root'])
        need(cache['active_fixture_retained'] is True and len(cache['retained_raw_voice'])==4 and
            root.stat().st_mode&0o777==0o700,'Four active private raw captures required')
        wanted=set()
        for row in cache['retained_raw_voice']:
            path=Path(row['file']['path']);wanted.add(path.name)
            need(path.is_file() and not path.is_symlink() and path.stat().st_mode&0o777==0o600 and
                n.identity(path)==row['file'],'Live retained raw capture changed')
            all_raw.append(row['file'])
        need({p.name for p in root.iterdir()}==wanted,'No extra raw-cache files allowed')
    selected=[]
    for declared in seed['first_session']['cases']:
        name=declared['reference_case'];s=sdk_rows[name]['retained_raw_voice'];r=ref[name]
        pair=next(p for p in sdk['pairs'] if p['id']==name)
        need(name in IDS and r['retained_raw_voice']['file']==declared['reference_raw_WAV'] and
            s['frames']==declared['frames'] and s['decoded_f32_sha256']==sdk_rows[name]['complete_output_decoded_f32_sha256'] and
            s['fixed_gain_applied_to_SDK'] is False and pair['offset_frames']==0 and pair['fitted_gain'] is False and
            pair['fitted_delay'] is False and pair['reference_fixed_gain']==GAIN and
            pair['fixed_reference_view_f32_sha256']==declared['expected_fixedFloat_reference_pcm_sha256'],
            'Only actual matched Drive0 rawSDK and declared fixedFloat reference views permitted')
        selected.append(dict(declared,SDK_WAV_binding=s['file'],SDK_raw=s))
    need(tuple(p['reference_case'] for p in selected)==IDS,'Exactly two declared Drive0 pairs required')
    api=json.loads(API.read_text());module=Path(api['listening_module'])
    direct_files=list(module.parent.parent.glob('freqheads_dsp_lab-*.dist-info/direct_url.json'))
    need(api['toolchain']['source_commit']==PIN and not api['toolchain'].get('editable_install') and
        api['direct_url']['vcs_info']['commit_id']==PIN and api['direct_url']['vcs_info']['requested_revision']==PIN and
        api['prepare_ab_callable'] is True and api['listening_sha256']==MODULE_SHA and sha256(module)==MODULE_SHA and
        len(direct_files)==1 and json.loads(direct_files[0].read_text())==api['direct_url'] and
        not api['direct_url'].get('dir_info',{}).get('editable'),'Fresh noneditable published3160 API binding required')
    fixed=[SEED,AUDIT,SDK,SDK_AUDIT,API,NATIVE,Path(sdk['plan']['path']),Path(sdk_plan['recipe']['path']),sdk_freeze,
           Path(audit['successful_result']['path']),Path(audit['successful_input_freeze']['path']),
           Path(audit['capture_plan02']['path']),Path(audit['capture_recipe']['path']),module,direct_files[0],Path(api['python'])]
    fixed += [Path(sys.modules[function.__module__].__file__) for function in
              (read_float32_stereo,sha256,run_case)]
    bound=dict(sources=[n.identity(p) for p in sorted(set(fixed))],all8_raw_files=all_raw,
        SDK_result=n.identity(SDK),SDK_plan=sdk['plan'],SDK_independent_audit=n.identity(SDK_AUDIT),reference_audit=n.identity(AUDIT),
        reference_result=audit['successful_result'],api_receipt=n.identity(API),
        api_python=n.identity(api['python']),api_module=n.identity(module),tools=g.old.tools())
    return n,g,seed,selected,api,bound


def prepare(args):
    n,g,seed,pairs,api,bound=bindings()
    g.old.require(not PRIVATE.exists(),'Fresh listening root required; prepare never creates it')
    out=g.old.output(args.output)
    plan=dict(schema='voxshift-reference48-listening-executable-plan-v1',status='source_frozen_not_staged',
        recipe=n.identity(__file__),bindings=bound,pairs=pairs,published_pin=PIN,
        presentation=dict(seed['shared_presentation'],fresh_API_install_binding=dict(receipt=bound['api_receipt'],
            python=bound['api_python'],listening_module=bound['api_module'])),
        source_policy=seed['first_session'],fixed_view=seed['reference_fixed_view'],
        private_root=str(PRIVATE),public_session=str(PRIVATE/'session'),answer_key=str(PRIVATE/'answer-key.json'),
        retention=seed['staging_and_storage'],listener_context=seed['listener_context'],
        execution=dict(root_exact_review_required=True,outer_shared_run_case_timeout_seconds=90,
            API_child_run_case_timeout_seconds=60,core_soft_limit=0,no_host_render_or_build=True),
        audit181_passed=True,all5_SDK_and2_prefix_guards_passed=True,
        no_audio_decoded_or_staged_during_prepare=True,answer_key_read=False,device_action=False)
    shutil.copyfile(__file__,out/'listening48.used.py');write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=n.identity(out/'plan.json'))))


def execute(args):
    n,g,seed,pairs,api,bound=bindings();need=g.old.require
    plan_id,plan=g.old.read_bound(args.plan)
    need(plan_id['sha256']==args.reviewed_plan_sha and plan['schema']=='voxshift-reference48-listening-executable-plan-v1' and
        n.identity(__file__)==plan['recipe'] and plan['bindings']==bound and plan['pairs']==pairs and
        not PRIVATE.exists(),'Exact root-reviewed eligible source plan and fresh destination required')
    out=g.old.output(args.output)
    report=dict(schema='voxshift-reference48-listening-stage-v1',status='started',plan=plan_id,
        exported_audio=[],answer_key_read=False,host_loaded=False,renderer_run=False,device_action=False,
        listening_acceptance=False,active_session_retained=False,temporary_views_removed=False)
    previous_core=resource.getrlimit(resource.RLIMIT_CORE)
    work=None;created=False;ready=False
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,previous_core[1]))
        with audio_workspace() as work:
            report['owned_temporary_workspace']=str(work)
            arguments=[];expected={}
            for pair in pairs:
                raw=read_float32_stereo(pair['reference_raw_WAV']['path'],44100)
                need(raw.shape==(pair['frames'],2) and g.old.decoded_hash(raw)==pair['reference_raw_pcm_sha256'],
                    'Selected complete reference PCM differs')
                fixed=np.multiply(raw,np.float32(GAIN),dtype=np.float32)
                need(np.float32(GAIN).tobytes().hex()=='ee3b353f' and
                    g.old.decoded_hash(fixed)==pair['expected_fixedFloat_reference_pcm_sha256'],
                    'Explicit fixedFloat view differs from actual reference scalar receipt')
                destination=work/(pair['source_id']+'-fixedFloat-reference.wav')
                wavfile.write(destination,44100,fixed)
                check=read_float32_stereo(destination,44100)
                need(check.shape==fixed.shape and check.tobytes()==fixed.tobytes(),'FixedFloat WAV roundtrip differs')
                digest=sha256(destination);sdk=pair['SDK_raw']
                arguments.append(dict(id=pair['reference_case'],first=sdk['file']['path'],
                    first_sha256=sdk['file']['sha256'],second=str(destination),second_sha256=digest))
                expected[sdk['file']['sha256']]=dict(frames=pair['frames'],pcm=sdk['decoded_f32_sha256'])
                expected[digest]=dict(frames=pair['frames'],pcm=pair['expected_fixedFloat_reference_pcm_sha256'])
                del raw,fixed,check
            need(len(expected)==4,'Four distinct declared final assets required')
            PRIVATE.mkdir(mode=0o700);created=True;PRIVATE.chmod(0o700)
            config=work/'prepare-ab-arguments.json';api_result=work/'prepare-ab-result.json'
            write_json(config,dict(pairs=arguments,output_dir=plan['public_session'],answer_key=plan['answer_key'],
                seed=480406,metadata=dict(reference_audit=bound['reference_audit'],SDK_result=bound['SDK_result'],
                    reference_result=bound['reference_result'],policy='Complete matched Drive0 inputs; raw SDK versus explicit fixed Float reference; offset0, no normalization/fitting; qualitative only.')))
            statement=('import json,sys;from dsp_lab.listening import prepare_ab;from dsp_lab.provenance import toolchain,write_json;'
                'p=json.load(open(sys.argv[1]));r=prepare_ab(p["pairs"],p["output_dir"],answer_key=p["answer_key"],seed=p["seed"],metadata=p["metadata"]);'
                'write_json(sys.argv[2],dict(api=r,toolchain=toolchain()))')
            argv=[api['python'],'-I','-B','-c',statement,str(config),str(api_result)]
            report['shared_API']=dict(argv=argv,published_pin=PIN)
            child=run_case(argv,capture_output=True,text=True,timeout=60)
            report['shared_API'].update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
            child.check_returncode();prepared=json.loads(api_result.read_text())
            need(prepared['toolchain']['source_commit']==PIN and prepared['api']['case_count']==2 and
                prepared['api']['asset_count']==4,'Published API identity or pair/asset counts differ')
            public=Path(prepared['api']['index']).parent.resolve(strict=True)
            key=Path(prepared['api']['answer_key']).resolve(strict=True)
            need(public==(PRIVATE/'session').resolve(strict=True) and key==PRIVATE/'answer-key.json' and
                key.is_file() and key.stat().st_mode&0o777==0o600 and not key.is_relative_to(public),
                'Private answer-key path/mode differs; key contents are never read')
            session=json.loads(Path(prepared['api']['session']).read_text())
            need(set(session)=={'schema','session_id','cases'} and len(session['cases'])==2 and
                all(set(c)=={'id','label','audio'} and c['label']=='Case '+str(i) and
                    set(c['audio'])=={'A','B'} for i,c in enumerate(session['cases'],1)),
                'Only neutral shared public case metadata permitted')
            files=sorted(public.rglob('*.wav'))
            need(len(files)==4 and {sha256(p) for p in files}==set(expected),'Exact final SDK/fixedFloat asset byte identities differ')
            for path in files:
                item=expected[sha256(path)];samples=read_float32_stereo(path,44100)
                need(samples.shape==(item['frames'],2) and g.old.decoded_hash(samples)==item['pcm'],
                    'Complete final listening asset PCM differs')
                report['exported_audio'].append(dict(file=n.identity(path),frames=item['frames'],PCM_roundtrip_exact=True))
                del samples
            need(sha256(args.plan)==plan_id['sha256'] and n.identity(__file__)==plan['recipe'] and
                all(n.identity(v['path'])==v for v in bound['sources']+bound['all8_raw_files']),
                'Reviewed sources/API or retained raw fixtures changed during staging')
            report.update(status='two_Drive0_qualitative_AB_ready_pending_user_listening',shared_session=prepared,
                active_session_retained=True,no_additional_Drive15_or_intermediate_WAVs=True)
            ready=True
    except BaseException as error:
        ready=False;report['active_session_retained']=False
        report.update(status='failure_retained_not_ready',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,previous_core)
        report['temporary_views_removed']=work is not None and not work.exists()
        if created and not ready:
            try:shutil.rmtree(PRIVATE)
            except OSError as error:report['partial_session_cleanup_error']=str(error)
            report['partial_private_session_removed']=not PRIVATE.exists()
        write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare');p.add_argument('--output',type=Path,required=True)
    p=sub.add_parser('execute');p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--reviewed-plan-sha',required=True);p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use isolated -I -B qualified coordinator without -O')
    (prepare if args.command=='prepare' else execute)(args)


if __name__=='__main__':main()
