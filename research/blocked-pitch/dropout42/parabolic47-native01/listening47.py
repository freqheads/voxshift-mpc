"""Source-first local listening rerender for only full Splice04 and06.

Compose frozen native04 sources, existing SDK bridge/observer and DSP Lab audio
transport. All four complete PCM hashes must match run01 before WAV export.
No plugin-local host, I/O, deadline, Git exporter or listening-page machinery.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import resource
import shutil
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab import listening
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
OWN=REPO/'evidence/blocked-pitch/dropout42'
NATIVE=HERE/'native47.py'
NATIVE_SHA='73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'
NATIVE_PLAN=OWN/'parabolic47-native-plan04/plan.json'
NATIVE_PLAN_SHA='da6989da3d8838d52ae34bcfe52a9d0b0a296abfdbb6590658ffb16e3c1cdd86'
RUN=OWN/'parabolic47-native-run01/result.json'
RUN_SHA='9a71a56c2123e1b36a501367500fce51af3b535c63f6a1cc2ea57b37ff74da0a'
PUBLISHED=OWN/'parabolic47-provider06-published/result.json'
GIT_INSTALL=OWN/'parabolic47-provider06-published/git-install.json'
PUBLISHED_PIN='a84c476555ed2df72550e0854739cd9e94780cb2'
PRIVATE=Path('/private/tmp/voxshift-parabolic47-listening01')
IDS=('splice-04','splice-06')
ROLES=('api-old-global','refined-global')


def source_bindings():
    if sha256(NATIVE)!=NATIVE_SHA or sha256(NATIVE_PLAN)!=NATIVE_PLAN_SHA or sha256(RUN)!=RUN_SHA:
        raise ValueError('Exact frozen native04 recipe/plan and completed run01 required')
    spec=importlib.util.spec_from_file_location('listening47_frozen_native_composition',NATIVE)
    native=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=native
    spec.loader.exec_module(native)
    g,first,bridge=native.helpers()
    require,identity=g.old.require,g.old.identity
    plan=json.loads(NATIVE_PLAN.read_text())
    result=json.loads(RUN.read_text())
    publication=json.loads(PUBLISHED.read_text())
    installed=json.loads(GIT_INSTALL.read_text())
    for helper in plan['helpers']:
        require(identity(helper['path'])==helper,'Bound transitive native04 helper changed')
    require(result['status']=='all14_native_cases_actual_two_sdk_trace_guards_and_unfitted_aggregates_complete' and
        len(result['cases'])==14 and result['plan']['sha256']==NATIVE_PLAN_SHA,'Complete exact native cohort required')
    require(publication['status']=='published_draft_and_fresh_full_git_install_verified' and
        publication['commit']==installed['commit']==PUBLISHED_PIN and publication['fresh_noneditable_full_git_install_verified'] and
        installed['noneditable_full_commit_verified'] and installed['old64_headers_byte_identical_to_parent'] and
        installed['installed']['toolchain']['source_commit']==PUBLISHED_PIN and
        publication['final_header_sha256']==native.PROVIDER_SHA,'Published EE49 full-Git verification required')
    require({k:v['sha256'] for k,v in plan['header_inventory'].items()}==installed['installed']['headers'] and
        len(plan['header_inventory'])==65 and g.old.inventory(plan['selected_include'])==plan['header_inventory'],
        'Frozen native65 headers must exactly equal fresh published Git65 receipt')
    for role in plan['roles']:
        require(g.old.inventory(Path(role['sdk'])/native.SOURCE)==role['source_inventory'] and
            {part:g.old.inventory(Path(role['sdk'])/part) for part in ('framework','scripts')}==role['support_inventory'],
            'Frozen two-role SDK source/support changed')
    for item in plan['sdk_manifests']:
        require(identity(item['path'])==item,'Frozen native SDK manifest/version changed')
    require(identity(plan['probes']['sdk']['path'])==plan['probes']['sdk'],'Exact native04 SDK observer changed')
    fixtures=[]
    for name in IDS:
        fixture=next(f for f in plan['fixtures'] if f['id']==name)
        observed=next(c for c in result['cases'] if c['id']==name)
        require(fixture['native_rate']==44100 and fixture['source_kind']=='development-original' and
            fixture['controls']==plan['controls'] and observed['status']=='complete' and
            observed['interpretation_blocked'] is False and observed['all_complete_pcm_guards_passed'],
            'Only complete original native44100 mixed/worse fixtures permitted')
        role_rows={r['role']:r for r in observed['roles']}
        require(set(role_rows)==set(ROLES),'Exact two SDK roles required')
        for role in ROLES:
            require(role_rows[role]['trace_pcm_exact'] and role_rows[role]['actual_sdk_pcm_exact'] and
                (role!=ROLES[0] or role_rows[role]['original_sdk_pcm_exact']), 'Original native guards must remain passed')
        fixtures.append(dict(fixture,expected_full_pcm={role:role_rows[role]['output_sha256'] for role in ROLES},
            expected_normalized_controls={role:role_rows[role]['metadata']['normalized_controls'] for role in ROLES}))
    return native,g,bridge,plan,result,fixtures


def prepare(args):
    native,g,bridge,original,result,fixtures=source_bindings()
    require=g.old.require
    require(not PRIVATE.exists(),'Private listening root must be fresh and remains uncreated during prepare')
    out=g.old.output(args.output)
    api=None
    require(all(v is None for v in (args.listening_python,args.listening_receipt,args.listening_pin)) or
        all(v is not None for v in (args.listening_python,args.listening_receipt,args.listening_pin)),
        'Bind fresh listening interpreter, publication/install receipt and full pin together')
    if args.listening_python is not None:
        statement=('import json,importlib.metadata as m;from dsp_lab import listening;'
            'from dsp_lab.provenance import sha256,toolchain;'
            'print(json.dumps(dict(toolchain=toolchain(),module=listening.__file__,module_sha256=sha256(listening.__file__),'
            'prepare_ab_available=callable(getattr(listening,"prepare_ab",None)),'
            'direct_url=json.loads(m.distribution("freqheads-dsp-lab").read_text("direct_url.json")))))')
        child=run_case([str(args.listening_python),'-I','-B','-c',statement],capture_output=True,text=True,timeout=30)
        child.check_returncode()
        query=json.loads(child.stdout)
        require(len(args.listening_pin)==40 and query['prepare_ab_available'] and
            query['toolchain']['source_commit']==args.listening_pin and not query['toolchain'].get('editable_install') and
            query['direct_url']['vcs_info']['commit_id']==args.listening_pin and
            not query['direct_url'].get('dir_info',{}).get('editable'), 'Fresh full-Git installed prepare_ab API required')
        api=dict(python=native.identity(args.listening_python),receipt=g.old.identity(args.listening_receipt),
                 published_pin=args.listening_pin,installed=query)
    plan=dict(schema='voxshift-parabolic47-local-listening-source-plan-v1',
        status='source_frozen_not_built_or_rendered' if api else 'SDK_source_frozen_presentation_API_binding_pending',
        recipe=g.old.identity(__file__),native_recipe=g.old.identity(NATIVE),native_plan=g.old.identity(NATIVE_PLAN),
        native_result=g.old.identity(RUN),published_receipt=g.old.identity(PUBLISHED),published_git_receipt=g.old.identity(GIT_INSTALL),
        tools=g.old.tools(),bridge=g.old.identity(bridge.__file__),audio_module=g.old.identity(sys.modules[read_float32_stereo.__module__].__file__),
        listening_module=g.old.identity(listening.__file__),scipy_wav_writer='scipy.io.wavfile.write, same Float32 writer used by maintained DSP Lab capture_effect',
        roles=original['roles'],selected_include=original['selected_include'],header_inventory=original['header_inventory'],
        published_header_equivalence=dict(commit=PUBLISHED_PIN,all65_headers_exact_to_fresh_Git_receipt=True,
            compile_source='Unchanged native04 frozen65 snapshot; no new install or consumer pin change'),
        sdk_observer=original['probes']['sdk'],compiler=original['compiler'],zig_python=original['zig_python'],flags=original['flags'],
        sdk_metadata={row['role']:row['actual_sdk_build']['metadata'] for row in result['builds']},
        fixtures=fixtures,fixture_ids=list(IDS),role_ids=list(ROLES),sample_rate=44100,block=128,settings=original['settings'],
        retention=dict(private_root=str(PRIVATE),file_count=4,samples='All original frames only, no framing suffix in listening WAV. Entire padded output must hash-match before any audio export.',
            format='Stereo IEEE Float32 WAV, no normalize/trim/fade/alignment/gain/phase/delay fitting',
            reason='Active user-requested local listening comparison, pending user acceptance; all other owned build scratch removed',
            no_chat_attachment_upload_or_network=True),
        presentation=dict(objective='Qualitative voice-continuity preference on two predeclared mixed/worse full originals; no statistical or sonic-identity claim',
            cases=2,audio_assets=4,blind_AB=True,answer_key_outside_session=True,
            shared_API='dsp_lab.listening.prepare_ab(pairs,output_dir,answer_key=...,seed=...,metadata=...), existing id/first/second plus optional SHA fields',
            api=api,seed=470406,public_labels='Neutral Case1/2 only; source ids/roles/seed/hashes remain in outside private key',
            status='fresh published full-pin API bound' if api else 'Confirmed shared prepare_ab API; await its published/fresh-install binding before execute'),
        execution=dict(requires_separate_root_source_review=True,serial=True,per_renderer_compiler_API_timeout_seconds=60,
            coordinator_outer_wall_bound_seconds=180,core_soft_limit=0,
            SDK_builder='Unchanged bridge.build_sdk_role; coordinator invokes complete phase with outer DSP Lab run_case(timeout=180,capture_output=True), retaining complete inherited stderr. No separate SDK-descendant60-second claim.',
            full_pcm_hash_guard='All four complete padded SHA256 must equal run01 before writing any WAV'),
        causal_followup=dict(retained_scalar_limit='Aggregate counters/masks do not locate earliest cross-role selected/model divergence. Largest-step contexts are a selected descriptive subset, not earliest-event proof.',
            no_F0_truth_inference=True,no_new_event_captures_in_this_recipe=True),
        private_media_or_reference_rows_opened_during_prepare=False,build_load_render_or_listening_executed=False,
        production_pin_or_device_change=False)
    shutil.copyfile(__file__,out/'listening47.used.py')
    write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=g.old.identity(out/'plan.json'))))


def execute(args):
    native,g,bridge,original,retained,fixtures=source_bindings()
    old=g.old
    plan_id,plan=old.read_bound(args.plan)
    old.require(plan_id['sha256']==args.reviewed_plan_sha and old.identity(__file__)==plan['recipe'] and
        plan['schema']=='voxshift-parabolic47-local-listening-source-plan-v1' and plan['fixture_ids']==list(IDS) and
        plan['fixtures']==fixtures and plan['tools']==old.tools(),'Exact root-reviewed listening source plan required')
    old.require(plan['roles']==original['roles'] and plan['selected_include']==original['selected_include'] and
        plan['header_inventory']==original['header_inventory'] and plan['flags']==original['flags'] and
        plan['sdk_observer']==original['probes']['sdk'] and
        plan['sdk_metadata']=={row['role']:row['actual_sdk_build']['metadata'] for row in retained['builds']},
        'Listening plan must retain exact native04 roles/includes/65headers/32flags/observer/SDK metadata')
    api=plan['presentation']['api']
    old.require(api is not None and not PRIVATE.exists(),'Bind fresh published prepare_ab API and use fresh private listening root before execution')
    bound_records=(api['python'],api['receipt'],plan['sdk_observer'],plan['compiler'],plan['zig_python'],
                  plan['bridge'],plan['audio_module'],plan['listening_module'],plan['native_recipe'],plan['native_plan'],
                  plan['native_result'],plan['published_receipt'],plan['published_git_receipt'])
    for value in bound_records:
        old.require(native.identity(value['path'])==value,'Bound listening dependency changed')
    old.require(sha256(api['installed']['module'])==api['installed']['module_sha256'],'Fresh installed shared listening module changed')
    out=old.output(args.output)
    report=dict(schema='voxshift-parabolic47-local-listening-rerender-v1',status='started',plan=plan_id,
        builds=[],captures=[],exported_audio=[],device_action=False,timing_scored=False,listening_acceptance=False,
        private_listening_root=str(PRIVATE),owned_build_workspace_removed=False)
    previous_env=dict(os.environ)
    previous_core=resource.getrlimit(resource.RLIMIT_CORE)
    work=None
    private_created=False
    ready=False
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,previous_core[1]))
        with audio_workspace() as work:
            report['owned_build_workspace']=str(work)
            include=work/'include'
            shutil.copytree(plan['selected_include'],include)
            os.environ.update(PIP_NO_INDEX='1',PYTHONDONTWRITEBYTECODE='1',ZIG_GLOBAL_CACHE_DIR=str(work/'zig-global'),
                ZIG_LOCAL_CACHE_DIR=str(work/'zig-local'),PATH=str(Path(plan['compiler']['path']).parent)+os.pathsep+previous_env.get('PATH',''))
            roles=[]
            for declared in plan['roles']:
                sdk=work/declared['id']
                shutil.copytree(declared['sdk'],sdk)
                role=bridge.Role(declared['id'],sdk,include,original['base_shared_pin'],tuple(plan['flags']),
                    declared['source_inventory'],plan['header_inventory'],declared['support_inventory'])
                row=dict(role=role.name,status='sdk_build_started',role_source=bridge.role_record(role))
                report['builds'].append(row)
                write_json(out/'result.json',report)
                library,built=bridge.build_sdk_role(role,work,out,zig_python=plan['zig_python']['path'],contraction='default')
                old.require(built['metadata']==plan['sdk_metadata'][role.name],'Actual SDK13/7/UID metadata differs from retained role')
                row.update(status='sdk_built',build=built,library=native.identity(library))
                roles.append((role,library))
            probe=work/'native47_sdk.cpp'
            shutil.copyfile(plan['sdk_observer']['path'],probe)
            executable=work/'native47-sdk'
            dep=out/'native47-sdk.d'
            argv=[plan['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-I'+str(include),
                '-I'+str(roles[0][0].sdk/'scripts/host-sim'),'-MD','-MF',str(dep),str(probe),'-o',str(executable)]
            report['sdk_observer_build']=dict(status='compile_started',argv=argv)
            write_json(out/'result.json',report)
            child=run_case(argv,capture_output=True,text=True,timeout=60)
            report['sdk_observer_build'].update(status='compile_exited',returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
            child.check_returncode()
            report['sdk_observer_build'].update(executable=native.identity(executable),
                dependencies=bridge.prove_dependencies(dep,roles[0][0],extra_sources={probe:sha256(probe)}))
            guarded={}
            for fixture in fixtures:
                old.require(sha256(args.plan)==plan_id['sha256'] and sha256(RUN)==RUN_SHA,'Reviewed listening inputs changed')
                source=native.source_audio(fixture,g)
                transport=np.pad(source,((0,fixture['padding_frames']),(0,0)))
                controls=fixture['controls']
                for role,library in roles:
                    meta_path=work/(fixture['id']+'-'+role.name+'.json')
                    argv=[str(executable),str(library),'44100','128',str(meta_path),str(controls['Pitch']),str(controls['Formant']),'0',
                        str(controls['Drive']),str(controls['Mode']),str(controls['Mix']),str(controls['Bypass']),str(controls['Link']),str(controls['Output'])]
                    observed=dict(id=fixture['id'],role=role.name,status='capture_started',argv=argv,
                        stderr_inherited_shared_API=True,expected_full_pcm_sha256=fixture['expected_full_pcm'][role.name])
                    report['captures'].append(observed)
                    write_json(out/'result.json',report)
                    try:
                        rendered=render_float32(argv,transport,timeout=60)
                        metadata=json.loads(meta_path.read_text())
                        observed.update(metadata=metadata,full_pcm_sha256=old.decoded_hash(rendered))
                        old.require(rendered.shape==transport.shape and metadata['rate']==44100 and metadata['block']==128 and
                            metadata['frames']==len(transport) and metadata['latency_samples']==0 and metadata['timed'] is False and
                            metadata['fp_environment']['all_observed_round_to_nearest'] and metadata['fp_environment']['observed_caller_fpcr_preserved'] and
                            np.asarray(metadata['normalized_controls'],dtype='<f4').tobytes()==
                            np.asarray(fixture['expected_normalized_controls'][role.name],dtype='<f4').tobytes(), 'Rerender SDK transport/control/FP contract differs')
                        old.require(observed['full_pcm_sha256']==observed['expected_full_pcm_sha256'],'Complete padded PCM differs from retained run01; no WAV export')
                        guarded[(fixture['id'],role.name)]=np.ascontiguousarray(rendered[:fixture['frames']],dtype='<f4')
                        observed.update(status='complete_PCM_hash_match',original_frames=fixture['frames'],padding_frames=fixture['padding_frames'],
                            original_prefix_pcm_sha256=old.decoded_hash(guarded[(fixture['id'],role.name)]))
                    except BaseException as error:
                        observed.update(status='failure_retained',error_type=type(error).__name__,error=str(error))
                        if meta_path.exists() and 'metadata' not in observed:
                            observed['metadata_text']=meta_path.read_text(errors='replace')[:16384]
                        raise
                    finally:
                        write_json(out/'result.json',report)
                    del rendered
                del source,transport
            old.require(len(guarded)==4 and all(c['status']=='complete_PCM_hash_match' for c in report['captures']),
                'All four complete outputs must match before staging any WAV')
            source_bindings()
            old.require(sha256(args.plan)==plan_id['sha256'] and old.identity(__file__)==plan['recipe'] and
                all(native.identity(v['path'])==v for v in bound_records), 'Reviewed recipe/plan/source bindings changed before first WAV')
            report['all_four_complete_PCM_hashes_match_run01']=True
            pairs=[]
            expected_files={}
            for fixture in fixtures:
                pair=dict(id=fixture['id'])
                for field,role in zip(('first','second'),ROLES):
                    samples=guarded[(fixture['id'],role)]
                    destination=work/(fixture['id']+'-'+role+'.wav')
                    wavfile.write(destination,44100,samples)
                    decoded=read_float32_stereo(destination,sample_rate=44100)
                    old.require(decoded.shape==samples.shape and decoded.tobytes()==samples.tobytes(),'Float32 WAV sample roundtrip differs')
                    digest=sha256(destination)
                    pair[field]=str(destination)
                    pair[field+'_sha256']=digest
                    expected_files[digest]=dict(id=fixture['id'],role=role,frames=fixture['frames'],
                        original_prefix_pcm_sha256=old.decoded_hash(samples))
                    del decoded
                pairs.append(pair)
            old.require(len(expected_files)==4,'Two predeclared differing cases must yield exactly four unique WAV assets')
            del guarded
            PRIVATE.mkdir(mode=0o700)
            private_created=True
            arguments=work/'prepare-ab-arguments.json'
            api_result=work/'prepare-ab-result.json'
            write_json(arguments,dict(pairs=pairs,output_dir=str(PRIVATE/'session'),answer_key=str(PRIVATE/'answer-key.json'),
                seed=plan['presentation']['seed'],metadata=dict(native_result=plan['native_result'],
                    roles=list(ROLES),controls=original['controls'],policy='Raw whole original prefixes. Voice-continuity preference only; no statistical threshold or identity claim.')))
            statement=('import json,sys;from dsp_lab.listening import prepare_ab;from dsp_lab.provenance import toolchain,write_json;'
                'p=json.load(open(sys.argv[1]));r=prepare_ab(p["pairs"],p["output_dir"],answer_key=p["answer_key"],seed=p["seed"],metadata=p["metadata"]);'
                'write_json(sys.argv[2],dict(api=r,toolchain=toolchain()))')
            argv=[api['python']['path'],'-I','-B','-c',statement,str(arguments),str(api_result)]
            report['shared_listening_API']=dict(status='started',argv=argv,published_pin=api['published_pin'])
            write_json(out/'result.json',report)
            child=run_case(argv,capture_output=True,text=True,timeout=60)
            report['shared_listening_API'].update(returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)
            child.check_returncode()
            prepared=json.loads(api_result.read_text())
            old.require(prepared['toolchain']['source_commit']==api['published_pin'] and
                prepared['api']['case_count']==2 and prepared['api']['asset_count']==4,'Maintained listening API returned unexpected package/case/asset identity')
            public=Path(prepared['api']['index']).parent.resolve(strict=True)
            key=Path(prepared['api']['answer_key']).resolve(strict=True)
            old.require(public==(PRIVATE/'session').resolve(strict=True) and key==PRIVATE/'answer-key.json' and
                not key.is_relative_to(public), 'Private answer key must remain outside resolved public session')
            exported=sorted(public.rglob('*.wav'))
            old.require(len(exported)==4 and {sha256(path) for path in exported}==set(expected_files),'Exactly four unchanged local WAV copies required')
            for path in exported:
                item=expected_files[sha256(path)]
                decoded=read_float32_stereo(path,sample_rate=44100)
                old.require(decoded.shape==(item['frames'],2) and old.decoded_hash(decoded)==item['original_prefix_pcm_sha256'],
                    'Shared listening asset differs from exact original-prefix PCM')
                # Processor/source-to-public-asset mapping stays in the shared
                # API's outside private key, rather than this scalar receipt.
                report['exported_audio'].append(dict(file=native.identity(path),frames=item['frames'],wav_sample_roundtrip_exact=True))
                del decoded
            source_bindings()
            old.require(sha256(args.plan)==plan_id['sha256'] and old.identity(__file__)==plan['recipe'] and
                all(native.identity(v['path'])==v for v in bound_records) and
                sha256(api['installed']['module'])==api['installed']['module_sha256'], 'Reviewed bindings changed before final listening readiness')
            report.update(status='local_two_case_blind_AB_ready_pending_user_listening',shared_session=prepared,
                active_generated_audio_retention='Exactly four private local WAV assets remain for authorized user listening; no upload, network or chat attachment.')
            ready=True
        report['owned_build_workspace_removed']=not work.exists()
    except BaseException as error:
        report.update(status='failure_retained_no_listening_acceptance',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,previous_core)
        os.environ.clear()
        os.environ.update(previous_env)
        if private_created and not ready:
            shutil.rmtree(PRIVATE)
        report.update(owned_build_workspace_removed=work is not None and not work.exists(),
            partial_private_audio_removed=not PRIVATE.exists() if private_created and not ready else None,
            active_listening_files_retained=ready and PRIVATE.exists())
        write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    phases=parser.add_subparsers(dest='phase',required=True)
    p=phases.add_parser('prepare')
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--listening-python',type=Path)
    p.add_argument('--listening-receipt',type=Path)
    p.add_argument('--listening-pin')
    p=phases.add_parser('execute')
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--reviewed-plan-sha',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use isolated -I -B tools without optimization')
    (prepare if args.phase=='prepare' else execute)(args)


if __name__=='__main__':
    main()
