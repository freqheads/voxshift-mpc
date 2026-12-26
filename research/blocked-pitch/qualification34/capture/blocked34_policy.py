"""Thin explicit SDK32-to-blocked34 adapter over frozen snapshot32 prerequisites.

No qualification work runs on import. Historical32 policy/evidence is read-only;
new root inputs remain pending until actual completed witness evidence is bound.
"""
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import math
import platform
import shlex
from retired_sdk32 import (EXPECTED as SDK32_RETIRED,sdk32_retired_dependency_contract,
    sdk32_physical_hash_contract,sdk32_physical_file_map)
from pathlib import Path

OUT=Path(__file__).resolve().parent
Q32=Path('/private/tmp/voxshift-snapshot32-qualification')
Q30=Path('/private/tmp/voxshift-interleave30-qualification')
SDK34=Path('/private/tmp/voxshift-blocked34-sdk-successor')
SOURCE=OUT/'source-binding34.json';INPUTS=OUT/'root-inputs34.json'
MANIFEST=OUT/'execution-manifest34.json';READY=OUT/'execution-binding34.json'
SDK32_PROOF=OUT/'historical-sdk32-dependency-proof34.json'
TOOLS=Q32/'capture-tools31.json'
PIN='f3918c06f135b2a4a621f492a584627b6115c55f'
STUDY='current14_sdk32_snapshot1_selector5_runtime30_to_sdk34_selector6_blocked8_runtime32'
LAYOUT=['periodicL','periodicR','innovationL','innovationR','wetL','wetR','dryL','dryR','left','right']


def require_inputs_config(value):
    if value.get('status')!='authorized_completed_native_witnesses_bound':
        raise ValueError('SOURCE ONLY: completed root-bound34 witness/build observations and stage release pending')
    for name in ('authorized_source_freeze','native_witness','native_witness_check','native_witness_parent','native_witness_driver'):
        row=value.get(name)
        if (not isinstance(row,dict) or set(row)!={'path','sha256'} or not Path(row['path']).is_absolute()
                or not isinstance(row['sha256'],str) or len(row['sha256'])!=64):
            raise ValueError('Concrete completed34 binding pending: '+name)
    return value


def _legacy():
    declaration=json.loads(SOURCE.read_text())
    row=declaration['frozen_snapshot32_policy']
    path=Path(row['path'])
    if path!=Q32/'snapshot32_policy.py' or hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
        raise ValueError('Frozen historical snapshot32 policy source differs')
    spec=importlib.util.spec_from_file_location('voxshift_frozen_snapshot32_policy_origin',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def digest(ctx,path):return ctx['snapshot'].sha256(path)
def ident(ctx,path):return ctx['snapshot'].identity(path)
def read_json(ctx,path):return ctx['snapshot'].read_json(path)
def file_identity(path):
    from dsp_lab.provenance import sha256
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}
def match(ctx,row):
    if not isinstance(row,dict) or set(row)!={'path','sha256'} or ident(ctx,row['path'])!=row:
        raise ValueError('Concrete immutable input identity is missing or changed')
def source_map(ctx,path):
    return {p.name:digest(ctx,p) for p in sorted(Path(path).iterdir()) if p.is_file()}
def bound(ctx):return ctx['binding30'],ctx['runtime30']
def library_origin_contract(project,suffix,identity):
    if identity['sha256']!=project['binaries'].get(suffix):raise ValueError('Actual originating DLL hash differs')
def plan_origin_contract(value,identity,*,expected_identity=None,expected_target=None,
                         expected_origins=None,expected_libraries=None):
    if expected_identity is not None and identity!=expected_identity:
        raise ValueError('Initial complete plan identity changed between children')
    if expected_target is not None and value.get('target_identity')!=expected_target:
        raise ValueError('Initial target identity changed between children')
    if expected_origins is not None and value.get('role_origins')!=expected_origins:
        raise ValueError('Initial complete role origins changed between children')
    if expected_libraries is not None and value.get('libraries')!=expected_libraries:
        raise ValueError('Initial target libraries changed between children')


def tracker_contract():
    return {'reference_selector':5,'candidate_selector':6,'reference_snapshot':1,'candidate_snapshot':1,
            'candidate_actual_active_type':'dsp_lab::runtime::experimental::BlockedRollingYin8',
            'candidate_block_size':8,'candidate_preserves_accumulator_sequence':False,
            'cross_role_output_exactness':'descriptive; unchanged numeric/spectral/pitch gates required'}


def plan_contract(value):
    expected={'rate':44100,'block':128,'warmup':242,'iterations':2048,'deadline_seconds':128/44100,
              'candidate_composition':'full','build_kind':'current14-sdk32-snapshot1-selector5-to6-blocked8-runtime30-to32'}
    if any(value.get(k)!=v for k,v in expected.items()) or value.get('tracker_contract')!=tracker_contract():
        raise ValueError('Original callback contract and actual blocked34 tracker identity required')
    if value.get('orders')!=[['reference','candidate'],['candidate','reference']]*3:
        raise ValueError('Original six alternating pairs required')
    if len(value.get('cases',[]))!=20 or len({row['id'] for row in value['cases']})!=20:
        raise ValueError('All original20 cases required')


def _sdk34(ctx):
    source=ctx['source34']
    build=read_json(ctx,source['sdk_build34']['path']);runtime=read_json(ctx,source['runtime32_binding']['path'])
    match(ctx,source['sdk_build34']);match(ctx,source['runtime32_binding'])
    package={'package':'freqheads-dsp-lab','version':'1.2.0.dev32','source_commit':PIN}
    if (build.get('schema')!='voxshift-blocked34-sdk-build-v1' or build.get('status')!='built_candidate_only_no_audio_no_timing'
            or build.get('bindings_unchanged') is not True or build['before']!=build['after']
            or runtime.get('status')!='published_fresh_install_bound' or runtime['package']!=package
            or build['after']['package']!=package or build['after']['runtime_binding']!=source['runtime32_binding']
            or build['baseline32']['project']!=ctx['build32']['candidate32']):
        raise ValueError('Actual SDK32 baseline and f391 published32 candidate build/runtime closure required')
    for row in (runtime['direct_url'],runtime['publication_install_receipt'],build['after']['source_freeze']):match(ctx,row)
    direct=read_json(ctx,runtime['direct_url']['path'])
    if direct.get('vcs_info',{}).get('commit_id')!=PIN or direct.get('dir_info',{}).get('editable'):
        raise ValueError('Candidate runtime must retain immutable published installation')
    headers=source_map(ctx,Path(runtime['include'])/'dsp_lab')
    if (len(headers)!=60 or headers!=runtime['headers60'] or headers!=build['after']['headers60']
            or headers.get('runtime_blocked_yin.hpp')!=source['blocked_header_sha256']):
        raise ValueError('Actual installed60-header candidate inventory differs')
    modules={name:digest(ctx,Path(runtime['include']).parent/(name+'.py')) for name in ('cpp','provenance','workspace')}
    if modules!=runtime['python_modules'] or modules!=build['after']['python_modules']:
        raise ValueError('Actual candidate build API identities differ')
    candidate=build['candidate34'];base=ctx['build32']['candidate32']
    if (len(candidate['definitions'])!=28 or candidate['definitions']!=dict(base['definitions'],VOXSHIFT_RESEARCH_PITCH_BACKEND=6)
            or base['definitions'].get('VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT')!=1
            or source_map(ctx,Path(candidate['path'])/'src')!=candidate['source14']):
        raise ValueError('Only actual selector5-to6 with snapshot1 source/composition required')
    for relative,expected in candidate['binaries'].items():
        if digest(ctx,Path(candidate['path'])/relative)!=expected:raise ValueError('Actual candidate library changed')
    for dependencies in candidate['compiled_dependencies'].values():
        for path,expected in dependencies.items():
            if digest(ctx,path)!=expected:raise ValueError('Actual compiled consumer/shared dependency changed')
    full=build['after']['plan']['validated_fullconsumer33'];match(ctx,full)
    proof=read_json(ctx,full['path'])
    if (proof.get('status')!='passed_bounded_native_numeric_only' or not proof.get('bindings_unchanged')
            or candidate['source14']!=proof['after']['source14']['candidate']):
        raise ValueError('Existing actual full-consumer33 numeric lineage required')
    ctx.update(build34=build,runtime34=package,fullconsumer33=full)
    ctx['compiled_runtimes']={'quality-reference':ctx['runtime30'],
        'pin17-reference':ctx['build32']['historical17_anchor']['actual_metadata']['dsp_lab'],
        'reference':ctx['build32']['dsp_lab'],'candidate':package}



def _retired_sdk32_inputs(ctx,legacy):
    source=read_json(ctx,SOURCE)
    row=source['historical_sdk32_dependency_declaration']
    declaration=read_json(ctx,row['path']);match(ctx,row)
    if (declaration.get('schema')!='voxshift-blocked34-retired-sdk32-dependency-declaration-v1'
            or declaration.get('expected_retired')!=SDK32_RETIRED):
        raise ValueError('Exact reviewed SDK32 retirement declaration required')
    records={}
    for name,record in declaration['records'].items():
        records[name]=read_json(ctx,record['path']);match(ctx,record)
    manifest=records['execution_manifest32'];verification=records['sdk_verification32']
    admission=records['native_admission32'];parent=records['native_process32']
    if (records['build32']!=ctx['build32'] or manifest!=legacy.read_json(ctx,legacy.MANIFEST)
            or declaration['records']['sdk_verification32']['sha256']!=ctx['source32']['actual_sdk32_evidence']['sdk32_verification']['sha256']
            or verification.get('status')!='candidate_only_SDK32_build_verified_idle'
            or verification.get('outer_returncode')!=0 or verification.get('sdk_returncode')!=0
            or any(verification.get(key) is not True for key in ('source14_exact','installed59_exact','reviewed_source_files_unchanged','old_project_files_unchanged'))):
        raise ValueError('Completed original SDK32 build/verification/manifest evidence differs')
    if (admission.get('schema')!='voxshift-snapshot32-admission-v1' or admission.get('study')!=legacy.STUDY
            or admission.get('target')!='native' or admission.get('full80_quality_pitch_bridge_gate_pass') is not True
            or admission.get('complete_ARM_callback_gate_pass') is not False
            or admission.get('CPU_admission_for_declared_synthetic_standalone_callback_cohort_only') is not False
            or admission['source_process']['sha256']!=declaration['records']['native_process32']['sha256']
            or admission['source_process']['path']!=str(legacy.OUT/'process-native-preflights32.json')
            or parent.get('returncode')!=0 or parent.get('actual_completed_process_args')!=parent.get('argv')
            or parent.get('finalized_after_run_case_cleanup') is not True or parent['artifact']!=admission['summary']):
        raise ValueError('Completed original SDK32 native80 admission and actual process required')
    retired=sdk32_retired_dependency_contract(manifest,verification,records['cleanup32'])
    return {'declaration':row,'record_ids':declaration['records'],'manifest':manifest,
            'verification':verification,'retired_rows':retired}


def _retained_sdk32(ctx,legacy):
    Q30=legacy.Q30;SDK32=legacy.SDK32;RUNTIME_ENV=legacy.RUNTIME_ENV
    COMMON5=legacy.COMMON5;SNAPSHOT_FLAG=legacy.SNAPSHOT_FLAG
    build=ctx['build32'];before=ctx['build30'];prep=ctx['sdk_preparation']
    if (build.get('schema')!='voxshift-snapshot32-sdk-build-v1'
            or build.get('status')!='built_candidate_only_no_audio_no_timing'
            or build['dsp_lab']!=ctx['runtime30'] or build['shared_headers']!=ctx['binding30']['shared_headers']
            or build['compiler_files']!=ctx['binding30']['compiler_files'] or build['tool_versions']!=ctx['build30']['tool_versions']
            or build['source_binding30']!=legacy.ident(ctx,Q30/'source-binding30.json')
            or build['preparation32']!=legacy.ident(ctx,SDK32/'preparation32.json')
            or build['baseline30']['actual_build']!=legacy.ident(ctx,Q30/'build30.json')
            or build['baseline30']['actual_role']!='candidate' or build['baseline30']['project']!=before['projects']['candidate']
            or build['quality_reference30']['actual_role']!='quality_reference'
            or build['quality_reference30']['project']!=before['projects']['quality_reference']
            or build.get('owned_compiler_cache_removed') is not True):
        raise ValueError('Completed candidate-only SDK32 with truthful reused origins required')
    legacy.role_definitions(before,build)
    candidate=build['candidate32'];expected=dict(ctx['binding30']['source_files']['current'])
    expected['AdaptiveVoiceTracker.h']=ctx['source32']['snapshot_header_sha256']
    if (candidate['source14']!=expected or legacy.source_map(ctx,Path(candidate['path'])/'src')!=expected
            or candidate['definitions']!=ctx['composition32'] or candidate.get('returncode')!=0
            or len(candidate.get('binaries',{}))!=2):
        raise ValueError('Actual candidate32 source14/full28/compile exit differs')
    if prep['snapshot32']['header_sha256']!=expected['AdaptiveVoiceTracker.h']:
        raise ValueError('Reviewed immutable snapshot32 header lineage differs')
    for name in ('patch','whole_engine_summary'):legacy.match(ctx,prep['snapshot32'][name])
    legacy.match(ctx,candidate['build_log']);legacy.match(ctx,candidate['sdk_metadata_helper']);legacy.match(ctx,build['builder'])
    commands=[shlex.split(line.strip()[2:]) for line in Path(candidate['build_log']['path']).read_text().splitlines()
              if line.lstrip().startswith('$ ') and '/src/VoxShift.cpp' in line]
    if len(commands)!=2:raise ValueError('Both actual native/ARM SDK32 compile commands required')
    for command in commands:
        observed={t[2:].split('=',1)[0]:int(t.split('=',1)[1]) for t in command if t.startswith('-DVOXSHIFT_') and '=' in t}
        if observed!=candidate['definitions'] or [t for t in command if t.startswith('-O')]!=['-O2'] or any('fast-math' in t or 'fp-contract' in t or 'denormal' in t or t in ('-Ofast','-flto') for t in command):
            raise ValueError('Actual SDK32 composition/production FP command differs')
        expected_prefix=[ctx['binding30']['native_cxx_launch']] if '-dynamiclib' in command else [str(RUNTIME_ENV/'bin/python'),'-m','ziglang','c++']
        if command[:len(expected_prefix)]!=expected_prefix:
            raise ValueError('Actual SDK32 compiler producer differs from runtime30')
    for relative,expected_hash in candidate['binaries'].items():
        if legacy.digest(ctx,Path(candidate['path'])/relative)!=expected_hash:raise ValueError('Actual candidate32 SDK binary changed')
    if build['historical17_anchor']['identity']!=prep['roles']['historical17_anchor']:
        raise ValueError('Historical17 anchor origin differs')
    historical=ctx['historical17_build']
    if (build['historical17_anchor']['actual_metadata']!=historical
            or historical['dsp_lab']['source_commit']!=prep['roles']['historical17_anchor']['runtime_pin']
            or historical['projects']['reference']['source_headers']!=ctx['binding30']['source_files']['original17']
            or historical['definitions']!=[k+'='+str(v) for k,v in COMMON5.items()]):
        raise ValueError('Actual historical17 metadata/source/COMMON5/runtime origin differs')
    legacy.match(ctx,prep['roles']['historical17_anchor'])
    contract=build['metadata_contract']
    if contract['parameters']!=13 or contract['programs']!=7 or contract['complete_dump_equal'] is not True or contract['native_ID_and_state_roundtrip_proven'] is not False:
        raise ValueError('Exact metadata dump or its native-ID/state limitation changed')
    for key in ('baseline','candidate','unchanged_wrapper_source'):legacy.match(ctx,contract[key])
    retired=_retired_sdk32_inputs(ctx,legacy)
    dependencies=set();per_target={}
    for target,flags in candidate['target_flags'].items():
        if flags[:2]!=['-MD','-MF'] or len(flags)!=3:raise ValueError('Actual SDK dependency flags differ')
        if target not in SDK32_RETIRED or flags[2]!=SDK32_RETIRED[target]['path']:
            raise ValueError('Unknown or relabeled retired SDK32 dependency path')
        recorded=retired['verification']['compiled_dependencies'][target]['all_actual_dependency_sha256']
        actual=sdk32_physical_file_map(recorded,lambda path:legacy.digest(ctx,path))
        per_target[target]=actual
        actual_paths=set(actual)
        legacy.consumer_dependency_contract({p:legacy.digest(ctx,p) for p in actual_paths},
            (Path(candidate['path'])/'src').resolve(),expected,
            ('VoxShift.cpp','AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h','VoxShiftRenderer.h'))
        dependencies.update(actual_paths)
    if set(per_target)!=set(SDK32_RETIRED):raise ValueError('Both original SDK32 target dependency maps required')
    # These are explicitly recorded retired identities, not live file identities.
    ctx['new_depfiles']=retired['manifest']['sdk_depfiles']
    witnesses={}
    for contraction in ('production','off'):
        path=SDK32/('witness-build32-'+contraction+'.json');value=ctx['witness_builds'][contraction]
        names={role+'-'+target for role in ('baseline30','candidate32') for target in ('native','arm64')}
        if (value.get('schema')!='voxshift-snapshot32-actual-member-build-v1'
                or value.get('status')!='built_actual_member_witnesses_not_executed'
                or value['contraction']!=contraction or value['dsp_lab']!=ctx['runtime30']
                or value['shared_headers']!=ctx['binding30']['shared_headers']
                or value['compiler_files']!=ctx['binding30']['compiler_files'] or value['tool_versions']!=ctx['build30']['tool_versions']
                or value['sdk_build32']!=legacy.ident(ctx,SDK32/'build32.json')
                or value['actual_sdk_build30']!=legacy.ident(ctx,Q30/'build30.json')
                or set(value['builds'])!=names or value.get('owned_compiler_cache_removed') is not True):
            raise ValueError('Completed actual source-bound snapshot32 witness builds required')
        for key in ('source','allocation_hooks','builder'):legacy.match(ctx,value[key])
        for name,row in value['builds'].items():
            role=name.rsplit('-',1)[0];flag=int(role=='candidate32')
            definitions=dict(before['projects']['candidate']['definitions'],**{SNAPSHOT_FLAG:flag})
            if row['definitions']!=definitions or row['source14']!=(expected if flag else ctx['binding30']['source_files']['current']):
                raise ValueError('Actual witness source/role differs')
            legacy._compile_policy(ctx,row,definitions,contraction);legacy.match(ctx,row['binary'])
            prefix=[ctx['binding30']['native_cxx_launch']] if name.endswith('-native') else [str(RUNTIME_ENV/'bin/python'),'-m','ziglang','c++']
            if row['argv'][:len(prefix)]!=prefix or '-I'+ctx['binding30']['installed_include'] not in row['argv']:
                raise ValueError('Actual witness compiler/include producer differs from runtime30')
            if hashlib.sha256(row['dependency_file']['text'].encode()).hexdigest()!=row['dependency_file']['sha256']:
                raise ValueError('Retained actual witness dependency text differs')
            actual_paths=legacy._dep_paths(row['dependency_file']['text'])
            project=candidate if flag else before['projects']['candidate']
            actual_source14=expected if flag else ctx['binding30']['source_files']['current']
            legacy.consumer_dependency_contract({p:legacy.digest(ctx,p) for p in actual_paths},
                (Path(project['path'])/'src').resolve(),actual_source14,
                ('AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h','VoxShiftRenderer.h'))
            dependencies.update(actual_paths)
        witnesses[contraction]={'receipt':legacy.ident(ctx,path),'value':value}
    ctx['witnesses']=witnesses
    include=Path(ctx['binding30']['installed_include']).resolve()
    shared={p for p in dependencies if '/dsp_lab/include/' in p}
    if not shared or any(not Path(p).is_relative_to(include) for p in shared):
        raise ValueError('Only explicit published30 C++ headers may be consumed')
    for path in shared:
        if legacy.digest(ctx,path)!=ctx['binding30']['shared_headers'][Path(path).name]:
            raise ValueError('Actual consumed runtime30 header differs')
    ctx['new_dependencies']={p:legacy.digest(ctx,p) for p in sorted(dependencies)}
    # Original per-target maps were physically hashed above; also require the
    # exact original complete SDK+witness union and full source/header/DLL sets.
    sdk32_physical_hash_contract(retired['manifest']['compiled_dependencies'],ctx['new_dependencies'])
    actual_source=legacy.source_map(ctx,Path(candidate['path'])/'src')
    sdk32_physical_hash_contract(candidate['source14'],actual_source)
    actual_headers=legacy.source_map(ctx,include/'dsp_lab')
    if len(actual_source)!=14 or len(actual_headers)!=59:raise ValueError('Original SDK32 source14/shared59 inventory differs')
    sdk32_physical_hash_contract(build['shared_headers'],actual_headers)
    recorded_libraries={str(Path(candidate['path'])/relative):value for relative,value in candidate['binaries'].items()}
    actual_libraries=sdk32_physical_file_map(recorded_libraries,lambda path:legacy.digest(ctx,path))
    def map_hash(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    ctx['retired_sdk32_proof34']={'schema':'voxshift-blocked34-historical-sdk32-dependency-proof-v1','pass':True,
        'scope':'Historical SDK32 prerequisite proof only; no new signal/CPU/device admission.',
        'declaration':retired['declaration'],'evidence_records':retired['record_ids'],
        'retired_raw_depfiles':retired['retired_rows'],'raw_dependency_text_recovered':False,
        'raw_depfile_live_presence_required':False,
        'per_target_physical_dependencies':{target:{'count':len(value),'canonical_json_map_sha256':map_hash(value),'all_physical_hashes_match':True} for target,value in per_target.items()},
        'physical_compiled_union':{'count':len(ctx['new_dependencies']),'canonical_json_map_sha256':map_hash(ctx['new_dependencies']),'all_physical_hashes_match':True},
        'source14':actual_source,'shared59':actual_headers,'candidate32_libraries':actual_libraries}


@contextmanager
def _retained_historical32_operation(legacy):
    require_ready=True;preparing=False
    OUT=legacy.OUT;SOURCE=legacy.SOURCE;TOOLS=legacy.TOOLS;Q30=legacy.Q30;SDK32=legacy.SDK32
    RUNTIME_PIN=legacy.RUNTIME_PIN;MANIFEST=legacy.MANIFEST;READY=legacy.READY
    # Bootstrap only the fail-closed tooling selection before loading its API.
    initial=json.loads(TOOLS.read_text());legacy.require_tools_config(initial)
    from dsp_lab.provenance import ArtifactSnapshot
    with ArtifactSnapshot() as snapshot:
        ctx={'snapshot':snapshot}
        ctx['tools']=legacy.read_json(ctx,TOOLS)
        if ctx['tools']!=initial:raise ValueError('Tooling selection changed during bootstrap')
        ctx['python_contract']=legacy.read_json(ctx,OUT/'tested30-python-contract.json')
        ctx['source32']=legacy.read_json(ctx,SOURCE)
        if ctx['source32'].get('schema')!='voxshift-snapshot32-capture-source-binding-v1' or ctx['source32'].get('compiled_runtime_pin')!=RUNTIME_PIN:
            raise ValueError('Explicit reviewed32 source/compiled-runtime binding required')
        for name in ('source-binding30.json','execution-manifest30.json','preparation-manifest30.json','execution-binding30.json','build30.json'):
            key={'source-binding30.json':'binding30','execution-manifest30.json':'manifest30',
                 'preparation-manifest30.json':'preparation30','execution-binding30.json':'ready30','build30.json':'build30'}[name]
            ctx[key]=legacy.read_json(ctx,Q30/name)
        ctx['sdk_preparation']=legacy.read_json(ctx,SDK32/'preparation32.json')
        ctx['build32']=legacy.read_json(ctx,SDK32/'build32.json')
        ctx['composition32']=legacy.read_json(ctx,SDK32/'composition32-candidate.json')
        ctx['observations']=legacy.read_json(ctx,OUT/'build-observations32.json')
        ctx['witness_builds']={c:legacy.read_json(ctx,SDK32/('witness-build32-'+c+'.json')) for c in ('production','off')}
        ctx['quality_plan']=legacy.read_json(ctx,Q30/'quality-plan30.json')
        ctx['policy32']=legacy.read_json(ctx,OUT/'policy32.json')
        ctx['old_build_receipts']={key:(ctx['build30'] if Path(row['path'])==Q30/'build30.json' else legacy.read_json(ctx,row['path'])) for key,row in ctx['manifest30']['build_receipts'].items()}
        ctx['old_build_observations']={key:legacy.read_json(ctx,row['path']) for key,row in ctx['manifest30']['build_process_observations'].items()}
        ctx['whole_engine32']=legacy.read_json(ctx,ctx['sdk_preparation']['snapshot32']['whole_engine_summary']['path'])
        ctx['historical17_build']=legacy.read_json(ctx,ctx['sdk_preparation']['roles']['historical17_anchor']['path'])
        ctx['retained30']={name:legacy.read_json(ctx,Q30/name) for name in ('source-functional30.json','process-functional30.json','native-witness30.json','process-native-witness30.json','native-admission30.json','process-native-preflights30.json')}
        legacy._tools(ctx);legacy._runtime_install(ctx)
        for row in ctx['source32']['runtime30_origins'].values():legacy.match(ctx,row)
        for name,expected in ctx['source32']['local_source_files'].items():
            if legacy.digest(ctx,OUT/name)!=expected:raise ValueError('Reviewed32 adapter source changed: '+name)
        legacy.runtime30_bound(ctx);legacy.runtime30_build_artifacts(ctx);legacy.runtime30_ready(ctx)
        ctx['runtime30_functional']=legacy.runtime30_functional_receipt(ctx)
        ctx['runtime30_native_witness']=legacy.runtime30_witness_receipt(ctx,'native')
        legacy.runtime30_native80(ctx)
        _retained_sdk32(ctx,legacy);legacy._observations(ctx)
        if not preparing:
            ctx['manifest']=legacy.read_json(ctx,MANIFEST);legacy._manifest(ctx)
            if require_ready:
                ctx['ready']=legacy.read_json(ctx,READY);legacy.ready(ctx)
        yield ctx

@contextmanager
def operation(*,require_ready=True,preparing=False):
    initial=json.loads(INPUTS.read_text());require_inputs_config(initial)
    legacy=_legacy()
    # Historical source/runtime/tooling/original17/32 contracts remain untouched.
    with _retained_historical32_operation(legacy) as ctx:
        ctx['legacy32_policy']=legacy
        ctx['source34']=read_json(ctx,SOURCE);ctx['inputs34']=read_json(ctx,INPUTS)
        inputs=ctx['inputs34'];freeze=inputs.get('authorized_source_freeze')
        if inputs!=initial:raise ValueError('Root input binding changed during operation bootstrap')
        require_inputs_config(inputs)
        match(ctx,freeze)
        if Path(freeze['path'])!=OUT/'source-freeze-sha256.txt':raise ValueError('Wrong reviewed34 source freeze')
        for line in Path(freeze['path']).read_text().splitlines():
            expected,relative=line.split('  ',1)
            if digest(ctx,OUT/relative)!=expected:raise ValueError('Reviewed34 source changed: '+relative)
        _sdk34(ctx);ctx['policy34']=read_json(ctx,OUT/'policy34.json')
        witness_receipt(ctx,'native')
        if not preparing:
            ctx['manifest34']=read_json(ctx,MANIFEST)
            proof=read_json(ctx,SDK32_PROOF)
            if proof!=ctx['retired_sdk32_proof34']:raise ValueError('Actual immutable historical SDK32 physical proof differs')
            if ctx['manifest34']!={'schema':'voxshift-blocked34-execution-manifest-v1','study':STUDY,
                    'source_binding':ident(ctx,SOURCE),'root_inputs':ident(ctx,INPUTS),
                    'compiled_runtimes':ctx['compiled_runtimes'],'capture_tools':ident(ctx,TOOLS),
                    'sdk_build34':ident(ctx,SDK34/'build34.json'),'role_origins':role_origins(ctx),
                    'native_witness':witness_receipt(ctx,'native'),
                    'historical_sdk32_dependency_proof':ident(ctx,SDK32_PROOF)}:
                raise ValueError('Exact34 source/runtime/tooling/role/witness manifest required')
            if require_ready:ctx['ready34']=read_json(ctx,READY);ready(ctx)
        yield ctx


def role_origins(ctx):
    result=ctx['legacy32_policy'].role_origins(ctx)
    result['reference']=dict(result['candidate'])
    result['candidate']={'receipt':ident(ctx,SDK34/'build34.json'),'role':'candidate34','project':ctx['build34']['candidate34']}
    return {label:dict(row,compiled_runtime=ctx['compiled_runtimes'][label]) for label,row in result.items()}


def libraries(ctx,target):
    suffix='build/native/voxshift.dylib' if target=='native' else 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
    result={}
    for label,row in role_origins(ctx).items():
        value=ident(ctx,Path(row['project']['path'])/suffix);library_origin_contract(row['project'],suffix,value);result[label]=value
    return result


def ready(ctx):
    row=ctx['ready34']
    if (row.get('schema')!='voxshift-blocked34-execution-binding-v1' or row.get('study')!=STUDY
            or row['execution_manifest']!=ident(ctx,MANIFEST) or row['source_binding']!=ident(ctx,SOURCE)
            or row['compiled_runtimes']!=ctx['compiled_runtimes'] or row['capture_tools']!=ctx['tools']['package']
            or row['sdk_build34']!=ident(ctx,SDK34/'build34.json') or row['role_origins']!=role_origins(ctx)
            or row['native_witness']!=witness_receipt(ctx,'native')
            or row['historical_sdk32_dependency_proof']!=ident(ctx,SDK32_PROOF)
            or row['remote_adapter']!=ctx['ready30']['remote_adapter']
            or row['transport_sdk_snapshot']!=ctx['ready30']['transport_sdk_snapshot']
            or row['quality_source_bindings']!=ctx['quality_plan']['frozen_named_quality_source_bindings']):
        raise ValueError('Exact blocked34 source/runtime/role readiness required')
    return row


def process(ctx,stage):
    row=read_json(ctx,OUT/('process-'+stage+'34.json'))
    if (row.get('schema')!='voxshift-blocked34-process-exit-v1' or row.get('study')!=STUDY or row.get('stage')!=stage
            or row.get('returncode')!=0 or row['execution_binding']!=ident(ctx,READY)
            or row['compiled_runtimes']!=ctx['compiled_runtimes'] or row['capture_tools']!=ctx['tools']['package']
            or row.get('actual_completed_process_args')!=row.get('argv') or not row.get('finalized_after_run_case_cleanup')
            or not isinstance(row.get('started_unix'),(int,float))
            or not isinstance(row.get('ended_unix'),(int,float)) or row['ended_unix']<row['started_unix']):
        raise ValueError('Actual34 parent args/exit/cleanup required')
    match(ctx,row['artifact']);match(ctx,row['log']);return row


def functional_sources(ctx):
    return dict(ctx['legacy32_policy'].functional_sources(ctx),baseline32_build=ident(ctx,Q32.parent/'voxshift-snapshot32-sdk-preparation/build32.json'),
                candidate34_fullconsumer33=ctx['fullconsumer33'],native_actual_member34=witness_receipt(ctx,'native'),
                historical_sdk32_dependency_proof=ident(ctx,SDK32_PROOF))


def prerequisites(ctx,target,authorization=None):
    path=OUT/'source-functional34.json';row=read_json(ctx,path);parent=process(ctx,'functional')
    if (row.get('schema')!='voxshift-blocked34-functional-lineage-v1' or row.get('study')!=STUDY or not row.get('passed')
            or row['origins']!=functional_sources(ctx) or row['execution_binding']!=ident(ctx,READY)
            or parent['artifact']!=ident(ctx,path) or parent['argv']!=[ctx['tools']['python'],str(OUT/'source_functional34.py')]):
        raise ValueError('Completed34 source-functional parent required')
    native=witness_receipt(ctx,'native');device=None
    if target=='device':
        if not authorization:raise ValueError('Fresh separate root ARM authorization/coordination required')
        arm_authorization(ctx,authorization,native);device=witness_receipt(ctx,'device',authorization)
    elif target!='native' or authorization:raise ValueError('Separate native target required')
    return {'quality':ident(ctx,path),'native_witness':native,'arm_witness':device}


def arm_authorization(ctx,identity,native_witness):
    match(ctx,identity);row=read_json(ctx,identity['path'])
    if (row.get('schema')!='voxshift-blocked34-root-arm-research-execution-v1' or row.get('approved') is not True
            or row['execution_binding']!=ident(ctx,READY) or row['source_manifest']!=ident(ctx,MANIFEST)
            or row.get('fresh_coordination_complete') is not True):
        raise ValueError('Fresh exact34 ARM stage authorization and coordination required')
    match(ctx,row['native_admission']);admission=read_json(ctx,row['native_admission']['path'])
    if (admission.get('schema')!='voxshift-blocked34-admission-v1' or admission.get('study')!=STUDY
            or admission.get('target')!='native' or not admission.get('full80_quality_pitch_bridge_gate_pass')
            or admission.get('complete_ARM_callback_gate_pass') is not False
            or admission['native_member_witness']!=native_witness):
        raise ValueError('Completed34 native80 admission required first')
    parent=process(ctx,'native-preflights');match(ctx,admission['summary'])
    if admission['source_process']!=ident(ctx,OUT/'process-native-preflights34.json') or admission['summary']!=parent['artifact']:
        raise ValueError('Actual native80 parent/summary required')
    return row


def require(condition,message):
    if not condition: raise ValueError(message)


def check_diagnostic(d,role,forced=False):
    candidate=role.startswith('candidate34')
    expected={'schema':'voxshift34-actual-active-member-witness-v1','passed':not forced,
        'selector':6 if candidate else 5,'snapshot':1,'startup_macro':1,'profile':3,
        'cache31_combination':False,'actual_active_type_exact':True,'frames':11025,'rate':44100,
        'floats_per_frame':10,'output_and_eight_stems_bytes':441000,
        'layout':['periodicL','periodicR','innovationL','innovationR','wetL','wetR','dryL','dryR','left','right'],
        'finite_output':True,'actual_adaptive_active':True,'legacy_yin_samples':0,'yin_samples':11025,
        'yin_estimate_sample':11011,'yin_queries':333,'required_history':1383,'window':704,
        'minimum_lag':45,'maximum_lag':678,'actual_clock_exact':True,'actual_published_result_bits_exact':True,
        'member_state_reset_valid':True,'layout_in_owner_bounds':True,'latency_samples':0,
        'model_failures':0,'filter_failures':0,'future_reads':0,'stale_reads':0,
        'forced_allocation_control':forced,'shared_backend_encoding':None}
    if candidate:
        expected.update(actual_active_type='dsp_lab::runtime::experimental::BlockedRollingYin8',block_size=8,
            compiled_lanes=4 if platform.machine().lower() in ('arm64','aarch64') else 1,
            preservesAccumulatorSequence=False,state_scope='public_result_and_listed_private_members',
            actual_phase_exact=True,member_storage_stable_across_reset=True)
    else:
        expected.update(actual_active_type='NeumaierRollingYin<neon4SoATwoSumInterleaved4,deferred8,deferred8>',
            block_size=None,compiled_lanes=None,preservesAccumulatorSequence=None,state_scope='public_result_only',
            actual_phase_exact=None,member_storage_stable_across_reset=None,initial_state=None,active_state=None,reset_state=None)
    for key,value in expected.items(): require(key in d and d[key]==value,'Witness diagnostic differs: '+key)
    for key in ('pitch_updates','model_updates','target_updates'): require(isinstance(d.get(key),int) and d[key]>0,'Inactive witness: '+key)
    for key in ('tick_allocations','tick_frees','reset_allocations','reset_frees'):
        require(isinstance(d.get(key),int) and (d[key]>0 if forced else d[key]==0),'Allocation witness differs: '+key)
    require(d['tick_allocations']==d['tick_frees'] and d['reset_allocations']==d['reset_frees'],'Allocation positive-control balance')
    for owner in ('engine','adaptive','active_yin'):
        size,alignment=d.get(owner+'_bytes'),d.get(owner+'_align')
        require(isinstance(size,int) and size>0 and isinstance(alignment,int) and alignment>0 and alignment&(alignment-1)==0,'Actual owner layout invalid')
    for key in ('adaptive_member_offset','yin_member_offset','crossings_member_offset'):
        require(isinstance(d.get(key),int) and d[key]>=0,'Actual member offset invalid')
    require(d['adaptive_member_offset']+d['adaptive_bytes']<=d['engine_bytes'] and
        d['yin_member_offset']+d['active_yin_bytes']<=d['adaptive_bytes'] and
        d['crossings_member_offset']<d['adaptive_bytes'],'Actual member outside owner')
    require(d['adaptive_member_offset']%d['adaptive_align']==0 and d['yin_member_offset']%d['active_yin_align']==0,'Actual member alignment invalid')
    if candidate:
        states=[d['initial_state'],d['active_state'],d['reset_state']]
        for index,state in enumerate(states):
            expected_state={'ring_count':1392,'ring_write':1281,'phase':1,'since_estimate':14} if index==1 else {'ring_count':0,'ring_write':0,'phase':0,'since_estimate':0,'nonzero_energy_terms':0}
            for key,value in expected_state.items(): require(state.get(key)==value,'Actual blocked member state differs: '+key)
            require(state.get('expected_shapes') is True and state.get('reset_vector_values') is (index!=1),'Actual blocked reset/vector state')
            require(isinstance(state.get('vectors'),list) and len(state['vectors'])==5,'Actual blocked vector inventory')
            for vector,size in zip(state['vectors'],(1392,680,680,680,680)):
                require(vector.get('size')==size and isinstance(vector.get('capacity'),int) and vector['capacity']>=size and
                    isinstance(vector.get('data_address'),int) and vector['data_address']>0,'Actual blocked vector layout')
        require(isinstance(states[1].get('nonzero_energy_terms'),int) and 0<states[1]['nonzero_energy_terms']<=704,'Actual blocked energy activity')
        require(states[0]['vectors']==states[1]['vectors']==states[2]['vectors'],'Actual member vector storage moved')
    return True



def witness_receipt(ctx,target,authorization=None):
    key='native_witness' if target=='native' else 'arm_witness'
    row=ctx['inputs34'].get(key)
    if row is None:raise ValueError('Completed actual34 '+key+' binding pending')
    value=read_json(ctx,row['path']);match(ctx,row)
    if target!='native':
        raise ValueError('SOURCE ONLY: actual ARM witness receipt interface requires separate root binding/review')
    if (value.get('schema')!='voxshift-blocked34-native-witness-run-v1'
            or value.get('status')!='completed_native_witness_only' or value.get('target')!='native'
            or not all(value.get(k) is True for k in ('pass','cleanup_passed','finalized_after_cleanup','bindings_unchanged'))):
        raise ValueError('Actual owner-produced34 native witness receipt required')
    inputs=ctx['inputs34'];driver=inputs['native_witness_driver']
    if Path(row['path'])!=SDK34/'native-witness-results34/summary.json' or Path(driver['path'])!=SDK34/'run_native_witness34.py':
        raise ValueError('Actual successor34 witness origin required')
    match(ctx,driver)
    if value['driver']!=driver or driver!=ctx['source34']['native_witness_driver_source']:
        raise ValueError('Actual34 witness driver source differs')
    # Reuse exactly the owner's pure diagnostic helper body. Syntax-only fixes
    # outside that body cannot change the qualified diagnostic policy.
    import ast
    def diagnostic_body(path):
        tree=ast.parse(Path(path).read_text())
        return {n.name:ast.dump(n,include_attributes=False) for n in tree.body
                if isinstance(n,ast.FunctionDef) and n.name in ('require','check_diagnostic')}
    if diagnostic_body(driver['path'])!=diagnostic_body(__file__):
        raise ValueError('Owner diagnostic helper body changed')
    plan=read_json(ctx,value['plan']['path']);match(ctx,value['plan']);match(ctx,value['native_source_freeze'])
    if (value['plan']!=ctx['source34']['native_witness_plan_source']
            or value['native_source_freeze']!=ctx['source34']['native_witness_source_freeze']
            or Path(value['plan']['path'])!=SDK34/'native-witness-plan34.json'
            or plan['sdk_build']!=ctx['source34']['sdk_build34'] or plan['runtime_binding']!=ctx['source34']['runtime32_binding']
            or plan['layout']!=LAYOUT or plan['contractions']!=['production','off']):
        raise ValueError('Actual34 witness plan/SDK/runtime/layout differs')
    for line in Path(value['native_source_freeze']['path']).read_text().splitlines():
        expected,relative=line.split('  ',1)
        if digest(ctx,SDK34/relative)!=expected:raise ValueError('Owner frozen witness source changed')
    check=read_json(ctx,inputs['native_witness_check']['path']);match(ctx,inputs['native_witness_check'])
    if (check.get('schema')!='voxshift-blocked34-native-witness-receipt-check-v1'
            or check.get('status')!='passed_native_witness_receipt_check' or check.get('pass') is not True
            or check['summary']!=row or check.get('actual_native_runs')!=10
            or check.get('all12_compiled_binaries_bound') is not True or check.get('ARM_binaries_executed') is not False
            or check['parent_process']!=inputs['native_witness_parent']):
        raise ValueError('Completed independently checked native34 witness required')
    match(ctx,check['checker'])
    if check['checker']!=ctx['source34']['native_witness_checker_source']:raise ValueError('Actual owner checker source required')
    parent=read_json(ctx,inputs['native_witness_parent']['path']);match(ctx,inputs['native_witness_parent'])
    runtime=read_json(ctx,ctx['source34']['runtime32_binding']['path'])
    expected=[str(Path(runtime['environment'])/'bin/python'),'-B','-I',str(SDK34/'run_native_witness34.py'),'--root-authorized-native-only']
    if (parent.get('schema')!='voxshift-blocked34-outer-native-witness-process-v1' or parent.get('attempt')!=1
            or parent.get('argv')!=expected or parent.get('actual_exec_command_result',{}).get('exit_code')!=0):
        raise ValueError('Actual external native34 witness parent argv/exit required')
    binding=value['before']
    if (binding!=value['after'] or binding['sdk_build']!=ctx['source34']['sdk_build34']
            or binding['runtime_binding']!=ctx['source34']['runtime32_binding'] or binding['package']!=ctx['runtime34']
            or binding['headers60']!=ctx['build34']['after']['headers60'] or len(binding['binaries'])!=12):
        raise ValueError('Actual before/after native34 source/runtime/binary binding differs')
    for binary in binding['binaries'].values():
        for name in ('binary','dependency_file','compiled_receipt'):match(ctx,binary[name])
        for path,expected_hash in binary['compiled_dependencies'].items():
            if digest(ctx,path)!=expected_hash:raise ValueError('Actual compiled witness dependency changed')
    normal={c+'-'+r for c in ('production','off') for r in ('baseline32','candidate34')}
    forced={c+'-candidate34-forced' for c in ('production','off')}
    if set(value['normal_rows'])!=normal or set(value['forced_controls'])!=forced:raise ValueError('All actual native34 roles required')
    for is_forced,rows in ((False,value['normal_rows']),(True,value['forced_controls'])):
        for key,item in rows.items():
            binary=binding['binaries'][key+'-native']
            if (not item.get('pass') or item['binary']!=binary['binary'] or item['compiled_receipt']!=binary['compiled_receipt']
                    or len(item['runs'])!=(1 if is_forced else 2)):
                raise ValueError('Actual native34 row/binary/replay count differs')
            for run in item['runs']:
                if (run['argv']!=run['actual_completed_process_args'] or run['argv']!=[binary['binary']['path']]
                        or run['returncode']!=(23 if is_forced else 0) or not run.get('scratch_removed')
                        or run['stdout_before_cleanup']['bytes']!=441000 or run.get('finite_shape')!=[11025,10]
                        or not run.get('diagnostic_gate_pass') or Path(run['stdout_before_cleanup']['path']).exists()):
                    raise ValueError('Actual native34 process/full10/cleanup contract differs')
                match(ctx,run['stderr'])
                if Path(run['stderr']['path']).read_text()!=run['stderr_text']:raise ValueError('Actual witness stderr bytes differ')
                diagnostics=[json.loads(line) for line in run['stderr_text'].splitlines() if line.startswith('{')]
                if diagnostics!=[run['diagnostic']]:raise ValueError('Actual diagnostic source JSON differs')
                check_diagnostic(run['diagnostic'],item['role'],is_forced)
            if is_forced:
                if item.get('expected_exit')!=23 or not item.get('positive_allocation_control'):raise ValueError('Allocation positive control failed')
            elif (not item.get('own_replay_all10_bits_exact')
                    or item['runs'][0]['stdout_before_cleanup']['sha256']!=item['runs'][1]['stdout_before_cleanup']['sha256']):
                raise ValueError('Native34 own replay differs')
    calibration=value['numeric_calibration'];calibrated=read_json(ctx,calibration['path'])
    match(ctx,{k:calibration[k] for k in ('path','sha256')})
    if not calibration['pass'] or not calibrated['pass'] or len(calibrated['controls'])!=8 or not all(r['correct_outcome'] for r in calibrated['controls']):
        raise ValueError('Frozen witness numeric calibration failed')
    if set(value['comparisons'])!={'production','off'}:raise ValueError('Both witness contractions required')
    for contraction,comparison in value['comparisons'].items():
        baseline=value['normal_rows'][contraction+'-baseline32']['runs'][0]
        candidate=value['normal_rows'][contraction+'-candidate34']['runs'][0]
        numeric=comparison['numeric'];measured=read_json(ctx,numeric['path'])
        match(ctx,{k:numeric[k] for k in ('path','sha256')})
        reference=read_json(ctx,comparison['reference_context']['path']);match(ctx,comparison['reference_context'])
        if (not comparison['pass'] or not comparison['raw_dry_bits_exact'] or baseline['raw_dry_sha256']!=candidate['raw_dry_sha256']
                or comparison['cross_role_output_exact_descriptive']!=(baseline['output_sha256']==candidate['output_sha256'])
                or not numeric['pass'] or not measured['pass'] or measured['failures']
                or not reference['before_candidate_output_access'] or reference['reference_run']!=baseline):
            raise ValueError('Unchanged numeric/raw-dry/reference-context witness gate failed')
    return row
