"""Explicit VoxShift snapshot32 policy; runtime30 and capture tooling are distinct.

Every operation creates and closes one shared ArtifactSnapshot. Helpers receive
the same context and parsed prerequisite records. No qualification runs on import.
"""
from pathlib import Path
from contextlib import contextmanager
from importlib import metadata
import ast
import hashlib
import json
import math
import re
import shlex
import sys

OUT=Path(__file__).resolve().parent
Q30=Path('/private/tmp/voxshift-interleave30-qualification')
SDK32=Path('/private/tmp/voxshift-snapshot32-sdk-preparation')
RUNTIME_ENV=Path('/private/tmp/voxshift-interleave30-published-env')
RUNTIME_PIN=PIN='8a2b8359943843c3a99485769f4d340724faedc1'
STUDY30='current14_full27_selector4_to5_deferred8_startup1'
STUDY='current14_runtime30_backend5_snapshot0_to1_full27_to28'
M30=Q30/'execution-manifest30.json';R30=Q30/'execution-binding30.json'
MANIFEST=OUT/'execution-manifest32.json';READY=OUT/'execution-binding32.json'
SOURCE=OUT/'source-binding32.json';TOOLS=OUT/'capture-tools31.json'
SNAPSHOT_FLAG='VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT'
COMMON5={'VOXSHIFT_STUDIO_RENDERER':0,'VOXSHIFT_GUIDED_STEREO_RENDERER':0,
         'VOXSHIFT_RUNTIME_PROFILE':3,'VOXSHIFT_RESEARCH_PAIRED_REAL_FFT':1,
         'VOXSHIFT_RESEARCH_CACHED_READ_SESSION':1}


def require_tools_config(value):
    """Fail closed before importing a prospective or source-tree tooling API."""
    package=value.get('package',{})
    if (value.get('schema')!='voxshift-snapshot32-capture-tools-v1'
            or value.get('status')!='published_bound'
            or package.get('package')!='freqheads-dsp-lab'
            or not isinstance(package.get('version'),str)
            or not re.fullmatch('[0-9a-f]{40}',package.get('source_commit') or '')
            or package.get('editable_install') or not value.get('environment')
            or not value.get('python') or not value.get('provenance_api')
            or not value.get('publication_evidence')):
        raise ValueError('Final immutable published capture-tools31 identity/environment/API evidence required; pending is not ready')
    environment=Path(value['environment'])
    if not environment.is_absolute() or Path(value['python'])!=environment/'bin/python':
        raise ValueError('Explicit capture tooling environment/python mismatch')
    return value


def digest(ctx,path):return ctx['snapshot'].sha256(path)
def ident(ctx,path):return ctx['snapshot'].identity(path)
def read_json(ctx,path):return ctx['snapshot'].read_json(path)


def match(ctx,row):
    if ident(ctx,row['path'])!={k:row[k] for k in ('path','sha256')}:
        raise ValueError('Bound source/artifact changed: '+row['path'])


def source_map(ctx,path):
    # Enumerate each declared directory at this boundary; no membership cache.
    return {p.name:digest(ctx,p) for p in sorted(Path(path).iterdir()) if p.is_file()}


def file_identity(path):
    """Record a completed output outside validation, without retaining a cache."""
    from dsp_lab.provenance import sha256
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def _function_hashes(path,names):
    text=Path(path).read_text();tree=ast.parse(text)
    found={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names}
    if set(found)!=set(names):raise ValueError('Required unchanged Python function source missing')
    return {name:hashlib.sha256(ast.get_source_segment(text,node).encode()).hexdigest()
            for name,node in found.items()}


def _tools(ctx):
    value=ctx['tools'];require_tools_config(value)
    from dsp_lab.provenance import toolchain
    import dsp_lab
    package=toolchain();environment=Path(value['environment']).resolve()
    if package!=value['package'] or Path(sys.prefix).resolve()!=environment or Path(sys.executable)!=Path(value['python']):
        raise ValueError('Actual capture interpreter/noneditable publication differs')
    module=Path(dsp_lab.__file__).resolve().parent
    if not module.is_relative_to(environment):raise ValueError('Capture package is outside its bound environment')
    # JSON first: identities below refer to the same bytes, not a second read.
    contract=ctx['python_contract']
    for name,expected in contract['module_sha256'].items():
        if digest(ctx,module/(name+'.py'))!=expected:raise ValueError('Tested30 Python semantics changed: '+name)
    provenance=module/'provenance.py'
    if _function_hashes(provenance,contract['provenance_existing_functions'])!=contract['provenance_existing_functions']:
        raise ValueError('Existing provenance function bodies changed')
    if ident(ctx,provenance)!=value['provenance_api']:
        raise ValueError('Final published ArtifactSnapshot API source differs')
    evidence=read_json(ctx,value['publication_evidence']['path']);match(ctx,value['publication_evidence'])
    if (evidence.get('status')!='passed_published_capture_tools'
            or evidence.get('package')!=package or evidence.get('ArtifactSnapshot_tests_passed') is not True
            or evidence.get('environment')!=value['environment'] or evidence.get('python')!=value['python']
            or evidence.get('provenance_api')!=value['provenance_api']):
        raise ValueError('Actual finalized published tooling/API-test evidence required')
    versions={'python':'.'.join(map(str,sys.version_info[:3]))}
    versions.update({name:metadata.version(name) for name in contract['versions'] if name!='python'})
    if versions!=contract['versions']:raise ValueError('Tested30 input/gate dependency versions differ')
    ctx['capture_tools']=dict(value,observed_versions=versions)


def _runtime_install(ctx):
    binding=ctx['binding30'];package=binding['dsp_lab']
    if package!={'package':'freqheads-dsp-lab','version':'1.2.0.dev30','source_commit':RUNTIME_PIN}:
        raise ValueError('Compiled runtime30 identity changed')
    include=Path(binding['installed_include']).resolve()
    if not include.is_relative_to(RUNTIME_ENV) or len(binding['shared_headers'])!=59:
        raise ValueError('Explicit runtime30 installed header closure required')
    site=include.parent.parent;direct=list(site.glob('freqheads_dsp_lab-*.dist-info/direct_url.json'))
    if len(direct)!=1:raise ValueError('Unique installed runtime30 distribution required')
    value=read_json(ctx,direct[0]);meta=direct[0].with_name('METADATA')
    if value.get('vcs_info',{}).get('commit_id')!=RUNTIME_PIN or value.get('dir_info',{}).get('editable'):
        raise ValueError('Runtime30 must retain its immutable noneditable installation')
    text=meta.read_text()
    if 'Version: 1.2.0.dev30\n' not in text:raise ValueError('Runtime30 distribution version differs')
    ctx['runtime30_installation']={'direct_url':ident(ctx,direct[0]),'metadata':ident(ctx,meta),'module':ident(ctx,site/'dsp_lab/__init__.py')}
    ctx['runtime30']=package


def role_definitions(build30,build32):
    """Validate actual role maps without rewriting either build receipt."""
    full=build30['projects']['candidate']['definitions']
    selected=build32['candidate32']['definitions']
    if (build30['projects']['quality_reference']['definitions']!=COMMON5
            or len(full)!=27 or full.get('VOXSHIFT_RESEARCH_PITCH_BACKEND')!=5
            or full.get('VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP')!=1
            or len(selected)!=28 or selected!=dict(full,**{SNAPSHOT_FLAG:1})):
        raise ValueError('Actual COMMON5/full27 backend5/full28 snapshot1 role definitions required')
    return {'quality-reference':COMMON5,'reference':full,'candidate':selected}


def backend_contract():
    return {'reference_selector':5,'candidate_selector':5,'compiled_arithmetic':2,
            'storage':1,'update':1,'startup':1,'maximum_pending':7,
            'reference_replay':1,'candidate_replay':1,'reference_snapshot':0,'candidate_snapshot':1}


def plan_contract(value):
    expected={'rate':44100,'block':128,'warmup':242,'iterations':2048,
              'deadline_seconds':128/44100,'candidate_composition':'full',
              'build_kind':'current14-runtime30-full27-to-full28-only-snapshot'}
    if any(value.get(k)!=v for k,v in expected.items()):
        raise ValueError('Original fixed source/rate/block/warmup/measured/deadline contract required')
    if value.get('candidate_backend')!=backend_contract():
        raise ValueError('Both actual backend5/replay1 partners and snapshot0/1 required')
    if value.get('orders')!=[['reference','candidate'],['candidate','reference']]*3:
        raise ValueError('Six original alternating AB/BA pairs required')
    if len(value.get('cases',[]))!=20 or len({r['id'] for r in value['cases']})!=20:
        raise ValueError('All original20 cases required')


def consumer_dependency_contract(hashes,source_root,source14,required):
    """Bind actually consumed consumer headers to this concrete SDK role."""
    root=Path(source_root);seen=set()
    for path,actual in hashes.items():
        name=Path(path).name
        if name in source14:
            if Path(path)!=root/name or actual!=source14[name]:
                raise ValueError('Actual consumer dependency origin/hash differs: '+name)
            seen.add(name)
    if not set(required)<=seen:raise ValueError('Required actual consumer dependencies missing')


def library_origin_contract(project,suffix,identity):
    expected=project.get('binaries',{}).get(suffix)
    if not expected or identity['sha256']!=expected:
        raise ValueError('Actual DLL digest differs from originating build record')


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


def _dep_paths(text):
    return {str(Path(p).resolve(strict=True)) for p in shlex.split(text.replace('\\\n',' ').partition(':')[2])}


def _compile_policy(ctx,row,definitions,contraction):
    argv=row['argv'];observed={t[2:].split('=',1)[0]:int(t.split('=',1)[1])
        for t in argv if t.startswith('-DVOXSHIFT_') and '=' in t}
    expected=dict(definitions)
    # These are test-only witness selectors, not extra sound composition flags.
    observed.pop('VOXSHIFT_REALTIME_TEST_ACCESS',None);observed.pop('VOXSHIFT_SNAPSHOT32_EXPECT_FLAG',None)
    if observed!=expected or [t for t in argv if t.startswith('-O')]!=['-O2']:
        raise ValueError('Actual witness composition or production optimization differs')
    allowed=['-ffp-contract=off'] if contraction=='off' else []
    if [t for t in argv if 'fp-contract' in t]!=allowed or any('fast-math' in t or 'denormal' in t or t in ('-Ofast','-flto') for t in argv):
        raise ValueError('Actual production/alternate FP policy changed')
    if row['returncode']!=0:raise ValueError('Actual witness compile did not succeed')


def _sdk32(ctx):
    build=ctx['build32'];before=ctx['build30'];prep=ctx['sdk_preparation']
    if (build.get('schema')!='voxshift-snapshot32-sdk-build-v1'
            or build.get('status')!='built_candidate_only_no_audio_no_timing'
            or build['dsp_lab']!=ctx['runtime30'] or build['shared_headers']!=ctx['binding30']['shared_headers']
            or build['compiler_files']!=ctx['binding30']['compiler_files'] or build['tool_versions']!=ctx['build30']['tool_versions']
            or build['source_binding30']!=ident(ctx,Q30/'source-binding30.json')
            or build['preparation32']!=ident(ctx,SDK32/'preparation32.json')
            or build['baseline30']['actual_build']!=ident(ctx,Q30/'build30.json')
            or build['baseline30']['actual_role']!='candidate' or build['baseline30']['project']!=before['projects']['candidate']
            or build['quality_reference30']['actual_role']!='quality_reference'
            or build['quality_reference30']['project']!=before['projects']['quality_reference']
            or build.get('owned_compiler_cache_removed') is not True):
        raise ValueError('Completed candidate-only SDK32 with truthful reused origins required')
    role_definitions(before,build)
    candidate=build['candidate32'];expected=dict(ctx['binding30']['source_files']['current'])
    expected['AdaptiveVoiceTracker.h']=ctx['source32']['snapshot_header_sha256']
    if (candidate['source14']!=expected or source_map(ctx,Path(candidate['path'])/'src')!=expected
            or candidate['definitions']!=ctx['composition32'] or candidate.get('returncode')!=0
            or len(candidate.get('binaries',{}))!=2):
        raise ValueError('Actual candidate32 source14/full28/compile exit differs')
    if prep['snapshot32']['header_sha256']!=expected['AdaptiveVoiceTracker.h']:
        raise ValueError('Reviewed immutable snapshot32 header lineage differs')
    for name in ('patch','whole_engine_summary'):match(ctx,prep['snapshot32'][name])
    match(ctx,candidate['build_log']);match(ctx,candidate['sdk_metadata_helper']);match(ctx,build['builder'])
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
        if digest(ctx,Path(candidate['path'])/relative)!=expected_hash:raise ValueError('Actual candidate32 SDK binary changed')
    if build['historical17_anchor']['identity']!=prep['roles']['historical17_anchor']:
        raise ValueError('Historical17 anchor origin differs')
    historical=ctx['historical17_build']
    if (build['historical17_anchor']['actual_metadata']!=historical
            or historical['dsp_lab']['source_commit']!=prep['roles']['historical17_anchor']['runtime_pin']
            or historical['projects']['reference']['source_headers']!=ctx['binding30']['source_files']['original17']
            or historical['definitions']!=[k+'='+str(v) for k,v in COMMON5.items()]):
        raise ValueError('Actual historical17 metadata/source/COMMON5/runtime origin differs')
    match(ctx,prep['roles']['historical17_anchor'])
    contract=build['metadata_contract']
    if contract['parameters']!=13 or contract['programs']!=7 or contract['complete_dump_equal'] is not True or contract['native_ID_and_state_roundtrip_proven'] is not False:
        raise ValueError('Exact metadata dump or its native-ID/state limitation changed')
    for key in ('baseline','candidate','unchanged_wrapper_source'):match(ctx,contract[key])
    dependencies=set()
    for target,flags in candidate['target_flags'].items():
        if flags[:2]!=['-MD','-MF'] or len(flags)!=3:raise ValueError('Actual SDK dependency flags differ')
        path=Path(flags[2]);digest(ctx,path);actual_paths=_dep_paths(path.read_text())
        consumer_dependency_contract({p:digest(ctx,p) for p in actual_paths},
            (Path(candidate['path'])/'src').resolve(),expected,
            ('VoxShift.cpp','AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h','VoxShiftRenderer.h'))
        dependencies.update(actual_paths)
    ctx['new_depfiles']={str(Path(flags[2]).resolve()):ident(ctx,flags[2]) for flags in candidate['target_flags'].values()}
    witnesses={}
    for contraction in ('production','off'):
        path=SDK32/('witness-build32-'+contraction+'.json');value=ctx['witness_builds'][contraction]
        names={role+'-'+target for role in ('baseline30','candidate32') for target in ('native','arm64')}
        if (value.get('schema')!='voxshift-snapshot32-actual-member-build-v1'
                or value.get('status')!='built_actual_member_witnesses_not_executed'
                or value['contraction']!=contraction or value['dsp_lab']!=ctx['runtime30']
                or value['shared_headers']!=ctx['binding30']['shared_headers']
                or value['compiler_files']!=ctx['binding30']['compiler_files'] or value['tool_versions']!=ctx['build30']['tool_versions']
                or value['sdk_build32']!=ident(ctx,SDK32/'build32.json')
                or value['actual_sdk_build30']!=ident(ctx,Q30/'build30.json')
                or set(value['builds'])!=names or value.get('owned_compiler_cache_removed') is not True):
            raise ValueError('Completed actual source-bound snapshot32 witness builds required')
        for key in ('source','allocation_hooks','builder'):match(ctx,value[key])
        for name,row in value['builds'].items():
            role=name.rsplit('-',1)[0];flag=int(role=='candidate32')
            definitions=dict(before['projects']['candidate']['definitions'],**{SNAPSHOT_FLAG:flag})
            if row['definitions']!=definitions or row['source14']!=(expected if flag else ctx['binding30']['source_files']['current']):
                raise ValueError('Actual witness source/role differs')
            _compile_policy(ctx,row,definitions,contraction);match(ctx,row['binary'])
            prefix=[ctx['binding30']['native_cxx_launch']] if name.endswith('-native') else [str(RUNTIME_ENV/'bin/python'),'-m','ziglang','c++']
            if row['argv'][:len(prefix)]!=prefix or '-I'+ctx['binding30']['installed_include'] not in row['argv']:
                raise ValueError('Actual witness compiler/include producer differs from runtime30')
            if hashlib.sha256(row['dependency_file']['text'].encode()).hexdigest()!=row['dependency_file']['sha256']:
                raise ValueError('Retained actual witness dependency text differs')
            actual_paths=_dep_paths(row['dependency_file']['text'])
            project=candidate if flag else before['projects']['candidate']
            actual_source14=expected if flag else ctx['binding30']['source_files']['current']
            consumer_dependency_contract({p:digest(ctx,p) for p in actual_paths},
                (Path(project['path'])/'src').resolve(),actual_source14,
                ('AdaptiveVoiceTracker.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h','VoxShiftRenderer.h'))
            dependencies.update(actual_paths)
        witnesses[contraction]={'receipt':ident(ctx,path),'value':value}
    ctx['witnesses']=witnesses
    include=Path(ctx['binding30']['installed_include']).resolve()
    shared={p for p in dependencies if '/dsp_lab/include/' in p}
    if not shared or any(not Path(p).is_relative_to(include) for p in shared):
        raise ValueError('Only explicit published30 C++ headers may be consumed')
    for path in shared:
        if digest(ctx,path)!=ctx['binding30']['shared_headers'][Path(path).name]:
            raise ValueError('Actual consumed runtime30 header differs')
    ctx['new_dependencies']={p:digest(ctx,p) for p in sorted(dependencies)}


def _observations(ctx):
    values=ctx['observations'];source=ctx['source32']
    if values.get('schema')!='voxshift-snapshot32-build-observation-inputs-v1':
        raise ValueError('Explicit32 delegated build observation input schema required')
    sdk=values.get('sdk32');verification=values.get('sdk32_verification')
    if not sdk or not verification:raise ValueError('Actual delegated SDK32 process and independent verification required')
    observed=read_json(ctx,sdk['path']);match(ctx,sdk);match(ctx,verification)
    if (observed.get('schema')!='voxshift-snapshot32-authorized-sdk-build-process-v1'
            or observed.get('returncode')!=0 or observed.get('actual_completed_process_args')!=observed.get('argv')
            or observed.get('run_case_returned_after_owned_workspace_cleanup') is not True
            or observed.get('build_receipt')!=ident(ctx,SDK32/'build32.json')
            or observed.get('dsp_lab')!=ctx['runtime30']
            or observed.get('old_project_files_unchanged') is not True or observed.get('old_project_file_count')!=60
            or [v for v in observed['argv'] if v!='-B']!=[str(RUNTIME_ENV/'bin/python'),str(SDK32/'build_sdk32.py')]):
        raise ValueError('Truthful delegated actual SDK32 run_case parent required')
    match(ctx,observed['log'])
    for name in ('sdk32','sdk32_verification'):
        if values[name]!=source['actual_sdk32_evidence'][name]:raise ValueError('Root supplied actual SDK32 evidence identity differs')
    for contraction in ('production','off'):
        key='witness-'+contraction;identity=values.get(key)
        if not identity:raise ValueError('Actual witness compiler parent observation pending: '+key)
        row=read_json(ctx,identity['path']);match(ctx,identity)
        if (row.get('schema')!='voxshift-snapshot32-authorized-witness-build-process-v1'
                or row.get('returncode')!=0 or row.get('actual_completed_process_args')!=row.get('argv')
                or row.get('run_case_returned_after_owned_workspace_cleanup') is not True
                or row.get('build_receipt')!=ident(ctx,SDK32/('witness-build32-'+contraction+'.json'))
                or row.get('contraction')!=contraction or row.get('dsp_lab')!=ctx['runtime30']
                or row.get('SDK_project_files_unchanged') is not True or row.get('SDK_project_file_count')!=80
                or not isinstance(row.get('started_unix'),(int,float)) or not isinstance(row.get('ended_unix'),(int,float))
                or row['ended_unix']<row['started_unix']
                or [v for v in row['argv'] if v!='-B']!=[str(RUNTIME_ENV/'bin/python'),str(SDK32/'build_witness32.py'),'--contraction',contraction]):
            raise ValueError('Actual delegated witness compiler parent required: '+key)
        match(ctx,row['log'])
    for name,expected in source['actual_delegated_evidence'].items():
        if values.get(name)!=expected:raise ValueError('Actual delegated compile evidence identity changed: '+name)
        match(ctx,expected)
    for row in source['actual_build_receipts32'].values():match(ctx,row)


def _manifest(ctx):
    manifest=ctx['manifest'];source=ctx['source32']
    if (manifest.get('schema')!='voxshift-snapshot32-execution-manifest-v1'
            or manifest['study']!=STUDY or manifest['source_binding']!=ident(ctx,SOURCE)
            or manifest['capture_tools']!=ident(ctx,TOOLS)
            or manifest['build_observations']!=ident(ctx,OUT/'build-observations32.json')
            or manifest['runtime30_origins']!=source['runtime30_origins']
            or manifest['runtime30_installation']!=ctx['runtime30_installation']
            or manifest['sdk32_build']!=ident(ctx,SDK32/'build32.json')
            or manifest['witness_builds']!={c:v['receipt'] for c,v in ctx['witnesses'].items()}
            or manifest['compiled_dependencies']!=ctx['new_dependencies']
            or manifest['sdk_depfiles']!=ctx['new_depfiles']):
        raise ValueError('Exact frozen32 source/runtime/tooling/build/dependency manifest required')
    for row in manifest['witness_builds'].values():match(ctx,row)


@contextmanager
def operation(*,require_ready=True,preparing=False):
    # Bootstrap only the fail-closed tooling selection before loading its API.
    initial=json.loads(TOOLS.read_text());require_tools_config(initial)
    from dsp_lab.provenance import ArtifactSnapshot
    with ArtifactSnapshot() as snapshot:
        ctx={'snapshot':snapshot}
        ctx['tools']=read_json(ctx,TOOLS)
        if ctx['tools']!=initial:raise ValueError('Tooling selection changed during bootstrap')
        ctx['python_contract']=read_json(ctx,OUT/'tested30-python-contract.json')
        ctx['source32']=read_json(ctx,SOURCE)
        if ctx['source32'].get('schema')!='voxshift-snapshot32-capture-source-binding-v1' or ctx['source32'].get('compiled_runtime_pin')!=RUNTIME_PIN:
            raise ValueError('Explicit reviewed32 source/compiled-runtime binding required')
        for name in ('source-binding30.json','execution-manifest30.json','preparation-manifest30.json','execution-binding30.json','build30.json'):
            key={'source-binding30.json':'binding30','execution-manifest30.json':'manifest30',
                 'preparation-manifest30.json':'preparation30','execution-binding30.json':'ready30','build30.json':'build30'}[name]
            ctx[key]=read_json(ctx,Q30/name)
        ctx['sdk_preparation']=read_json(ctx,SDK32/'preparation32.json')
        ctx['build32']=read_json(ctx,SDK32/'build32.json')
        ctx['composition32']=read_json(ctx,SDK32/'composition32-candidate.json')
        ctx['observations']=read_json(ctx,OUT/'build-observations32.json')
        ctx['witness_builds']={c:read_json(ctx,SDK32/('witness-build32-'+c+'.json')) for c in ('production','off')}
        ctx['quality_plan']=read_json(ctx,Q30/'quality-plan30.json')
        ctx['policy32']=read_json(ctx,OUT/'policy32.json')
        ctx['old_build_receipts']={key:(ctx['build30'] if Path(row['path'])==Q30/'build30.json' else read_json(ctx,row['path'])) for key,row in ctx['manifest30']['build_receipts'].items()}
        ctx['old_build_observations']={key:read_json(ctx,row['path']) for key,row in ctx['manifest30']['build_process_observations'].items()}
        ctx['whole_engine32']=read_json(ctx,ctx['sdk_preparation']['snapshot32']['whole_engine_summary']['path'])
        ctx['historical17_build']=read_json(ctx,ctx['sdk_preparation']['roles']['historical17_anchor']['path'])
        ctx['retained30']={name:read_json(ctx,Q30/name) for name in ('source-functional30.json','process-functional30.json','native-witness30.json','process-native-witness30.json','native-admission30.json','process-native-preflights30.json')}
        _tools(ctx);_runtime_install(ctx)
        for row in ctx['source32']['runtime30_origins'].values():match(ctx,row)
        for name,expected in ctx['source32']['local_source_files'].items():
            if digest(ctx,OUT/name)!=expected:raise ValueError('Reviewed32 adapter source changed: '+name)
        runtime30_bound(ctx);runtime30_build_artifacts(ctx);runtime30_ready(ctx)
        ctx['runtime30_functional']=runtime30_functional_receipt(ctx)
        ctx['runtime30_native_witness']=runtime30_witness_receipt(ctx,'native')
        runtime30_native80(ctx)
        _sdk32(ctx);_observations(ctx)
        if not preparing:
            ctx['manifest']=read_json(ctx,MANIFEST);_manifest(ctx)
            if require_ready:
                ctx['ready']=read_json(ctx,READY);ready(ctx)
        yield ctx


def bound(ctx):return ctx['binding30'],ctx['runtime30']
def build_artifacts(ctx):return ctx['build32']


def ready(ctx):
    row=ctx['ready'];manifest=ctx['manifest']
    if (row.get('schema')!='voxshift-snapshot32-execution-binding-v1' or row.get('study')!=STUDY
            or row['execution_manifest']!=ident(ctx,MANIFEST) or row['source_binding']!=ident(ctx,SOURCE)
            or row['compiled_runtime']!=ctx['runtime30'] or row['capture_tools']!=ctx['tools']['package']
            or row['sdk_build32']!=ident(ctx,SDK32/'build32.json')
            or row['role_origins']!=role_origins(ctx) or row['witness_builds']!=manifest['witness_builds']
            or row['remote_adapter']!=ctx['ready30']['remote_adapter']
            or row['transport_sdk_snapshot']!=ctx['ready30']['transport_sdk_snapshot']
            or row['quality_source_bindings']!=ctx['quality_plan']['frozen_named_quality_source_bindings']):
        raise ValueError('Exact32 runtime/tooling/source/role readiness required')
    return row


def role_origins(ctx):
    old=ctx['build30'];new=ctx['build32'];anchor=ctx['sdk_preparation']['roles']['historical17_anchor']
    return {'quality-reference':{'receipt':ident(ctx,Q30/'build30.json'),'role':'quality_reference','project':old['projects']['quality_reference']},
            'reference':{'receipt':ident(ctx,Q30/'build30.json'),'role':'candidate','project':old['projects']['candidate']},
            'candidate':{'receipt':ident(ctx,SDK32/'build32.json'),'role':'candidate32','project':new['candidate32']},
            'pin17-reference':{'receipt':{k:anchor[k] for k in ('path','sha256')},'role':'reference','project':new['historical17_anchor']['actual_metadata']['projects']['reference']}}


def libraries(ctx,target):
    suffix='build/native/voxshift.dylib' if target=='native' else 'build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
    result={}
    for label,row in role_origins(ctx).items():
        identity=ident(ctx,Path(row['project']['path'])/suffix)
        library_origin_contract(row['project'],suffix,identity)
        result[label]=identity
    return result


def process(ctx,stage):
    path=OUT/('process-'+stage+'32.json');row=read_json(ctx,path)
    if (row.get('schema')!='voxshift-snapshot32-process-exit-v1' or row.get('study')!=STUDY
            or row.get('stage')!=stage or row.get('returncode')!=0
            or row.get('execution_binding')!=ident(ctx,READY)
            or row.get('compiled_runtime')!=ctx['runtime30'] or row.get('capture_tools')!=ctx['tools']['package']
            or row.get('finalized_after_run_case_cleanup') is not True
            or row.get('actual_completed_process_args')!=row.get('argv')
            or not isinstance(row.get('started_unix'),(int,float))
            or not isinstance(row.get('ended_unix'),(int,float)) or row['ended_unix']<row['started_unix']):
        raise ValueError('Actual32 completed process args/exit/lifetime/cleanup required: '+stage)
    match(ctx,row['log']);match(ctx,row['artifact']);return row


def check_engine(value,flag,target):
    expected=(5,5,2,1,1,1,7,1,1)
    actual=tuple(value.get(k) for k in ('selector','requested','compiled','storage','update','startup','maximum_pending','replay_requested','replay_compiled'))
    if (target not in ('native','device') or value.get('schema')!='voxshift32-actual-engine-witness-v1'
            or value.get('passed') is not True or actual!=expected
            or value.get('snapshot_flag')!=flag or value.get('expected_snapshot_flag')!=flag
            or value.get('rate')!=44100 or value.get('frames')!=11025
            or value.get('floats_per_frame')!=10 or value.get('output_and_eight_stems_bytes')!=441000
            or value.get('latency_samples')!=0 or value.get('finite_output') is not True
            or value.get('adaptive_active') is not True
            or any(value.get(k)!=11025 for k in ('adaptive_samples','crossing_samples','yin_samples'))
            or not value.get('yin_estimate_sample',0)>0
            or any(not value.get(k,0)>0 for k in ('pitch_updates','model_updates','target_updates'))):
        raise ValueError('Actual32 selected tracker/adaptive activity/flag/full-stem contract differs')
    if any(value.get(k)!=0 for k in ('tick_allocations','tick_frees','reset_allocations','reset_frees','model_failures','filter_failures','future_reads','stale_reads')):
        raise ValueError('Actual processing/reset/allocation/read/model gate failed')
    if (value.get('RealtimeEngine_size')!=3012384 or value.get('RealtimeEngine_align')!=8
            or not all(math.isfinite(value[k]) for k in ('model_gain_l','model_gain_r'))
            or value.get('forced_allocation_control')):
        raise ValueError('Actual32 layout/model/positive-control gate failed')


def witness_builds(ctx):return ctx['witnesses']


def witness_receipt(ctx,target,authorization=None):
    name='native-witness' if target=='native' else 'arm-witness';path=OUT/(name+'32.json')
    row=read_json(ctx,path)  # JSON-first before process validates its identity.
    parent=process(ctx,name)
    expected=[ctx['tools']['python'],str(OUT/'run_witness32.py'),'--target',target]
    if authorization is not None:expected+=['--root-authorization',authorization['path']]
    if (row.get('schema')!='voxshift-snapshot32-actual-member-witness-v1'
            or row.get('status')!='passed_actual_source_bound_member_witness' or row.get('passed') is not True
            or row.get('target')!=target or row.get('compiled_runtime')!=ctx['runtime30']
            or row.get('capture_tools')!=ctx['tools']['package'] or row.get('execution_binding')!=ident(ctx,READY)
            or row.get('source_binding')!=ident(ctx,SOURCE) or row.get('sdk_build')!=ident(ctx,SDK32/'build32.json')
            or row.get('witness_source')!=ident(ctx,SDK32/'fixtures/engine32.cpp')
            or row.get('runner')!=ident(ctx,OUT/'run_witness32.py') or row.get('authorization')!=authorization
            or row.get('cleanup_passed') is not True or row.get('finalized_after_cleanup') is not True
            or parent['argv']!=expected or parent['artifact']!=ident(ctx,path)):
        raise ValueError('Actual source-bound32 witness/parent/origin/cleanup required')
    if target=='device' and row.get('architecture')!='aarch64':raise ValueError('Actual ARM32-study witness required')
    if set(row['runs'])!={c+'-'+str(f) for c in ('production','off') for f in (0,1)} or set(row['comparisons'])!={'production','off'}:
        raise ValueError('Both production/off and snapshot0/1 actual witnesses required')
    for key,run in row['runs'].items():
        contraction,flag_text=key.rsplit('-',1);flag=int(flag_text)
        build_key=('candidate32' if flag else 'baseline30')+('-native' if target=='native' else '-arm64')
        if run.get('returncode')!=0 or run.get('output_bytes')!=441000 or run.get('build_key')!=build_key or run['binary']!=ctx['witnesses'][contraction]['value']['builds'][build_key]['binary']:
            raise ValueError('Actual32 witness child/binary/full stream differs')
        check_engine(run['functional'],flag,target)
        if target=='native' and (run.get('argv')!=[run['binary']['path']] or run.get('actual_argv')!=run['argv']):
            raise ValueError('Actual native witness CompletedProcess argv differs')
    for value in row['comparisons'].values():
        if not all(value.get(k) is True for k in ('array_equal','full_output_bytes_exact','finite_output_eight_stem_shape','layout_exact','passed')):
            raise ValueError('Complete ten-float production/off witness equality required')
    return ident(ctx,path)


def functional_sources(ctx):
    value=ctx['whole_engine32']
    match(ctx,ctx['sdk_preparation']['snapshot32']['whole_engine_summary'])
    if (value.get('status')!='passed_bounded_whole_engine_and_lifecycle_group' or value.get('passed') is not True
            or value.get('all_original_rates_partitions_methods_thresholds_retained') is not True
            or value.get('method_runs')!=48 or value.get('normal_lifecycle_captures')!=234
            or len(value.get('lifecycle_cohorts',[]))!=6 or len(value.get('lifecycle_cross_source_matches',[]))!=4
            or not all(r.get('all_passed') is True and r.get('zero_tick_reset_allocations') is True and r.get('sources_and_cleanup_verified') is True for r in value['lifecycle_cohorts'])
            or not all(r.get('exact_hash_maps_equal') is True and r.get('complete_capture_metadata_output_trace_secondary_hash_matches')==39 for r in value['lifecycle_cross_source_matches'])):
        raise ValueError('Existing source-bound32 whole-engine/lifecycle lineage differs')
    match(ctx,value['eight_stem_receipt'])
    return {'runtime30_functional':ctx['runtime30_functional'],
            'snapshot32_whole_engine':ctx['sdk_preparation']['snapshot32']['whole_engine_summary']}


def functional_receipt(ctx):
    path=OUT/'source-functional32.json';row=read_json(ctx,path);parent=process(ctx,'functional')
    expected=functional_sources(ctx)
    if (row.get('schema')!='voxshift-snapshot32-functional-lineage-v1' or row.get('study')!=STUDY
            or row.get('passed') is not True or row.get('origins')!=expected
            or row.get('execution_binding')!=ident(ctx,READY)
            or parent['artifact']!=ident(ctx,path)
            or parent['argv']!=[ctx['tools']['python'],str(OUT/'source_functional32.py')]):
        raise ValueError('Actual32 functional-lineage verification parent required')
    return ident(ctx,path)


def arm_authorization(ctx,identity,native_witness):
    auth=read_json(ctx,identity['path']);match(ctx,identity)
    if (auth.get('schema')!='voxshift-snapshot32-root-arm-research-execution-v1'
            or auth.get('approved') is not True or auth['execution_binding']!=ident(ctx,READY)
            or auth['source_manifest']!=ident(ctx,MANIFEST)):
        raise ValueError('Separate root32 actual-artifact ARM authorization required')
    admission=read_json(ctx,auth['native_admission']['path']);match(ctx,auth['native_admission'])
    parent=process(ctx,'native-preflights')
    if (admission.get('schema')!='voxshift-snapshot32-admission-v1' or admission.get('study')!=STUDY
            or admission.get('target')!='native' or admission.get('full80_quality_pitch_bridge_gate_pass') is not True
            or admission.get('complete_ARM_callback_gate_pass') is not False
            or admission.get('source_process')!=ident(ctx,OUT/'process-native-preflights32.json')
            or admission.get('summary')!=parent['artifact'] or admission.get('native_member_witness')!=native_witness):
        raise ValueError('Completed new-study native80 admission required before ARM32-study execution')
    folder=Path(admission['summary']['path']).parent;match(ctx,admission['summary'])
    if parent['evidence_files']!={str(p.relative_to(folder)):digest(ctx,p) for p in sorted(folder.rglob('*.json')) if p.is_file()}:
        raise ValueError('Complete native32 raw evidence membership/digests changed')
    return auth


def prerequisites(ctx,target,authorization=None):
    quality=functional_receipt(ctx);native=witness_receipt(ctx,'native');device=None
    if target=='device':
        if not authorization:raise ValueError('Exact root32 ARM authorization required')
        arm_authorization(ctx,authorization,native);device=witness_receipt(ctx,'device',authorization)
    return {'quality':quality,'native_witness':native,'arm_witness':device}


# Exact original30 assertion bodies, with explicit context/runtime paths only.
def runtime30_bound(ctx):
    b = ctx['binding30']
    m = ctx['manifest30']
    package = ctx['runtime30']
    if package != b['dsp_lab'] or package.get('source_commit') != RUNTIME_PIN or package.get('editable_install'):
        raise ValueError('Fresh noneditable immutable published30 interpreter required')
    if m['preparation_manifest'] != ident(ctx, Q30 / 'preparation-manifest30.json') or m['source_binding'] != ident(ctx, Q30 / 'source-binding30.json'):
        raise ValueError('Original immutable minimal preparation changed')
    for name, expected_digest in ctx['preparation30']['files'].items():
        if digest(ctx, Q30 / name) != expected_digest:
            raise ValueError('Frozen minimal source changed: ' + name)
    for name, expected_digest in m['files'].items():
        if digest(ctx, Q30 / name) != expected_digest:
            raise ValueError('Frozen execution source changed: ' + name)
    if Path(ctx['binding30']['installed_include']).resolve() != Path(b['installed_include']).resolve() or source_map(ctx, Path(ctx['binding30']['installed_include']) / 'dsp_lab') != b['shared_headers'] or len(b['shared_headers']) != 59:
        raise ValueError('Actual installed59-header closure changed')
    for role, root in b['source_roots'].items():
        if source_map(ctx, root) != b['source_files'][role] or len(b['source_files'][role]) != 14:
            raise ValueError('Frozen source14 changed: ' + role)
    for name, target in b['sdk_source_links'].items():
        if (Q30 / name).resolve(strict=True) != Path(target).resolve(strict=True):
            raise ValueError('Frozen SDK source link changed: ' + name)
    for row in (*b['external_source_files'].values(), *b['compiler_files'].values(), *m['external_sources'].values()):
        match(ctx, row)
    if source_map(ctx, Path(m['previous29_include']) / 'dsp_lab') != m['previous29_shared_headers']:
        raise ValueError('Retained published29 reference header closure changed')
    for row in m['build_receipts'].values():
        match(ctx, row)
    for path, expected_digest in m['compiled_dependencies']['files'].items():
        if digest(ctx, Path(path)) != expected_digest:
            raise ValueError('Actual compiled dependency changed: ' + path)
    for row in m['compiled_dependencies']['depfiles'].values():
        match(ctx, row)
    full4 = b['definitions']['timing_reference']
    if len(full4) != 27 or full4['VOXSHIFT_RESEARCH_PITCH_BACKEND'] != 4 or full4['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP'] != 1 or b['definitions']['candidate'] != dict(full4, VOXSHIFT_RESEARCH_PITCH_BACKEND=5):
        raise ValueError('Current full27 may differ only by selector4-to5')
    return b, package


def runtime30_build_artifacts(ctx):
    b, package = ctx['binding30'], ctx['runtime30']
    manifest = ctx['manifest30']
    build = ctx['build30']
    if build.get('schema') != 'voxshift-interleave30-sdk-build-v1' or build.get('status') != 'built-standard-sdk-no-audio-no-timing' or build['dsp_lab'] != package or build['source_binding'] != ident(ctx, Q30 / 'source-binding30.json') or build['preparation_manifest'] != ident(ctx, Q30 / 'preparation-manifest30.json') or set(build['projects']) != {'quality_reference', 'timing_reference', 'candidate'}:
        raise ValueError('Finalized matching three-role SDK build required')
    for role, row in build['projects'].items():
        source = b['roles'][role]['source']
        if row['returncode'] != 0 or row['source14'] != b['source_files'][source] or source_map(ctx, Path(row['path']) / 'src') != row['source14'] or row['definitions'] != b['definitions'][role] or len(row['binaries']) != 2:
            raise ValueError('Built source14/definitions/exit differs: ' + role)
        match(ctx, row['build_log'])
        for path, expected_digest in row['binaries'].items():
            if digest(ctx, Path(row['path']) / path) != expected_digest:
                raise ValueError('Actual built SDK library changed')
    for key, expected in (('probe-production', ('probe', 'production', {'probe-native', 'probe-arm64'})), ('witness-production', ('witness', 'production', {'timing_reference-native', 'timing_reference-arm64', 'candidate-native', 'candidate-arm64'})), ('witness-off', ('witness', 'off', {'timing_reference-native', 'timing_reference-arm64', 'candidate-native', 'candidate-arm64'}))):
        data = ctx['old_build_receipts'][key]
        kind, contraction, names = expected
        if data.get('schema') != 'voxshift-interleave30-probe-witness-build-v1' or data.get('status') != 'built-not-executed' or (data['kind'], data['contraction']) != (kind, contraction) or data['dsp_lab'] != package or data['source_binding'] != ident(ctx, Q30 / 'source-binding30.json') or data['sdk_build'] != ident(ctx, Q30 / 'build30.json') or set(data['builds']) != names:
            raise ValueError('Finalized matching probe/witness builds required')
        match(ctx, data['source'])
        for row in data['builds'].values():
            if row['returncode'] != 0:
                raise ValueError('Actual probe/witness compile exit failed')
            match(ctx, row['binary'])
    for key, row in manifest['build_process_observations'].items():
        observed = ctx['old_build_observations'][key]
        match(ctx, row)
        if observed.get('schema') != 'voxshift-interleave30-root-tool-exit-observation-v1' or observed.get('actual_external_tool_exit_zero') is not True or observed['tool'] != 'exec_command' or observed['tool_result']['exit_code'] != 0 or observed['source_manifest'] != ident(ctx, Q30 / 'preparation-manifest30.json') or observed['artifact'] != manifest['build_receipts'][key]:
            raise ValueError('Truthful finalized root build tool-exit observation required')
        match(ctx, observed['script']); match(ctx, observed['tool_output_transcription'])
    return build


def runtime30_ready(ctx):
    b, package = ctx['binding30'], ctx['runtime30']
    row = ctx['ready30']
    if row.get('schema') != 'voxshift-interleave30-execution-binding-v1' or row.get('study') != STUDY30 or row.get('execution_manifest') != ident(ctx, M30) or row.get('preparation_manifest') != ident(ctx, Q30 / 'preparation-manifest30.json') or row.get('source_binding') != ident(ctx, Q30 / 'source-binding30.json') or row.get('dsp_lab') != package:
        raise ValueError('Reviewed exact-source30 execution binding required')
    manifest = ctx['manifest30']
    if row['build_receipts'] != manifest['build_receipts'] or row['build_process_observations'] != manifest['build_process_observations'] or row['remote_adapter'] != manifest['external_sources']['remote_adapter'] or row['transport_sdk_snapshot'] != str(Path(b['sdk_snapshot']).parent):
        raise ValueError('Bound execution role/build/transport identity changed')
    return row


def runtime30_process(ctx, stage):
    # The exact old readiness record was already checked in this boundary.
    path = Q30 / ('process-' + stage + '30.json')
    row = ctx['retained30'][path.name]
    if row.get('schema') != 'voxshift-interleave30-process-exit-v1' or row.get('study') != STUDY30 or row.get('stage') != stage or row.get('returncode') != 0 or row.get('execution_binding') != ident(ctx, R30) or row.get('finalized_after_run_case_cleanup') is not True:
        raise ValueError('Finalized actual run_case exit-zero required: ' + stage)
    if not isinstance(row.get('started_unix'), (int, float)) or not isinstance(row.get('ended_unix'), (int, float)) or row['ended_unix'] < row['started_unix'] or row.get('actual_completed_process_args') != row.get('argv'):
        raise ValueError('Actual parent process argv/lifetime missing: ' + stage)
    match(ctx, row['log']); match(ctx, row['artifact'])
    return row


def runtime30_check_engine(ctx, value, selector, target):
    expected = (selector, selector, 2, 1, 1, 1, 7, int(selector == 5), int(selector == 5))
    actual = tuple(value.get(k) for k in ('selector', 'requested', 'compiled', 'storage', 'update', 'startup', 'maximum_pending', 'replay_requested', 'replay_compiled'))
    if target not in ('native', 'device') or value.get('schema') != 'voxshift30-actual-engine-witness-v1' or value.get('passed') is not True or actual != expected:
        raise ValueError('Actual selected tracker/replay traits differ')
    if value['rate'] != 44100 or value['frames'] != 11025 or value['latency_samples'] != 0 or value['finite_output'] is not True or any(value[k] <= 0 for k in ('pitch_updates', 'model_updates', 'target_updates')):
        raise ValueError('Actual processed engine witness failed')
    if any(value[k] != 0 for k in ('tick_allocations', 'tick_frees', 'reset_allocations', 'reset_frees', 'model_failures', 'filter_failures', 'future_reads', 'stale_reads')):
        raise ValueError('Actual processing/reset/allocation/model witness failed')
    if not all(math.isfinite(value[k]) for k in ('model_gain_l', 'model_gain_r')) or value.get('forced_allocation_control'):
        raise ValueError('Actual model gain or positive allocation control invalid')


def runtime30_witness_receipt(ctx, target, authorization=None):
    name = 'native-witness' if target == 'native' else 'arm-witness'
    path = Q30 / (name + '30.json')
    row = ctx['retained30'][path.name]
    parent = runtime30_process(ctx, name)
    binding, package = ctx['binding30'], ctx['runtime30']
    expected_argv = [str(RUNTIME_ENV/'bin/python'), str(Q30 / 'run_witness30.py'), '--target', target]
    if authorization is not None:
        expected_argv += ['--root-authorization', authorization['path']]
    if row.get('schema') != 'voxshift-interleave30-actual-member-witness-v1' or row.get('status') != 'passed_actual_source_bound_member_witness' or row.get('passed') is not True or row.get('target') != target or row.get('execution_binding') != ident(ctx, R30) or parent['artifact'] != ident(ctx, path) or parent['argv'] != expected_argv or row.get('authorization') != authorization or row.get('cleanup_passed') is not True or row.get('finalized_after_cleanup') is not True or row.get('dsp_lab') != package or row.get('source_binding') != ident(ctx, Q30 / 'source-binding30.json') or row.get('sdk_build') != ident(ctx, Q30 / 'build30.json') or row.get('witness_source') != ident(ctx, Q30 / 'fixtures/engine30.cpp') or row.get('runner') != ident(ctx, Q30 / 'run_witness30.py'):
        raise ValueError('Completed actual source-bound member witness required')
    if target == 'device' and row.get('architecture') != 'aarch64':
        raise ValueError('Actual ARM member witness required')
    if set(row['runs']) != {c + '-' + str(s) for c in ('production', 'off') for s in (4, 5)} or set(row['comparisons']) != {'production', 'off'}:
        raise ValueError('Complete production/off four-process member cohort required')
    for key, run in row['runs'].items():
        if run['returncode'] != 0 or run['output_bytes'] != 11025 * 2 * 4:
            raise ValueError('Actual complete witness child exit-zero required')
        runtime30_check_engine(ctx, run['functional'], int(key.rsplit('-', 1)[1]), target)
        contraction, selector = key.rsplit('-', 1)
        build_path = Q30 / ('witness-build30-' + contraction + '.json')
        build = ctx['old_build_receipts']['witness-'+contraction]
        build_key = ('timing_reference' if selector == '4' else 'candidate') + ('-native' if target == 'native' else '-arm64')
        if row['builds'][contraction] != ident(ctx, build_path) or run['binary'] != build['builds'][build_key]['binary'] or run.get('build_key') != build_key:
            raise ValueError('Actual member process target/build role differs')
        if target == 'native' and (run.get('argv') != [run['binary']['path']] or run.get('actual_argv') != run['argv']):
            raise ValueError('Actual native witness CompletedProcess argv differs')
    for comparison in row['comparisons'].values():
        if not all(comparison.get(k) is True for k in ('array_equal', 'full_output_bytes_exact', 'finite_stereo_shape', 'layout_exact', 'passed')):
            raise ValueError('Actual complete witness streams/layout differ')
    return ident(ctx, path)


def runtime30_functional_receipt(ctx):
    path = Q30 / 'source-functional30.json'
    row = ctx['retained30'][path.name]
    parent = runtime30_process(ctx, 'functional')
    names = {c + '-' + b for c in ('production', 'off') for b in ('previous29-to-current4', 'current4-to-candidate5')}
    if parent['artifact'] != ident(ctx, path) or parent['argv'] != [str(RUNTIME_ENV/'bin/python'), str(Q30 / 'source_functional30.py')] or row.get('schema') != 'voxshift-interleave30-routing-functional-v1' or row.get('study') != STUDY30 or row.get('status') != 'passed_complete_production_off_stream_bridges' or row.get('passed') is not True or row.get('execution_binding') != ident(ctx, R30) or row.get('sdk_build') != ident(ctx, Q30 / 'build30.json') or set(row['comparisons']) != names:
        raise ValueError('Actual complete old29/current4/current5 source stream bridges required')
    for item in row['comparisons'].values():
        if item.get('passed') is not True or item.get('all_compile_and_run_exits_zero') is not True or item.get('helper_workspace_closed') is not True or item['comparison'].get('equal') is not True or len(item['comparison']['variants']) != 2:
            raise ValueError('Exact complete routing comparison failed')
        if not all(v['functional'].get('passed') is True and v.get('actual_compile_exit_zero_via_check_true') is True and v.get('actual_run_exit_zero_via_check_true') is True for v in item['comparison']['variants']):
            raise ValueError('Every actual routing child exit/assertion must pass')
    return ident(ctx, path)


def runtime30_native80(ctx):
    """Preserve the reused baseline's original native evidence, without relabeling."""
    path=Q30/'native-admission30.json';admission=ctx['retained30'][path.name]
    parent=runtime30_process(ctx,'native-preflights')
    if (admission.get('schema')!='voxshift-interleave30-admission-v1'
            or admission.get('study')!=STUDY30 or admission.get('target')!='native'
            or admission.get('full80_quality_pitch_bridge_gate_pass') is not True
            or admission.get('complete_ARM_callback_gate_pass') is not False
            or admission.get('source_process')!=ident(ctx,Q30/'process-native-preflights30.json')
            or admission.get('summary')!=parent['artifact']
            or admission.get('native_member_witness')!=ctx['runtime30_native_witness']):
        raise ValueError('Original completed native30 baseline80 evidence differs')
    folder=Path(admission['summary']['path']).parent
    if parent['evidence_files']!={str(p.relative_to(folder)):digest(ctx,p) for p in sorted(folder.rglob('*.json')) if p.is_file()}:
        raise ValueError('Original native30 raw evidence membership/digests changed')
