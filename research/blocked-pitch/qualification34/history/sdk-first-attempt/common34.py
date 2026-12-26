"""Thin frozen SDK34 binding; no install, fallback, publication or capture layer."""
from pathlib import Path
import json
import os
import re
import shlex
import shutil
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain
from dsp_lab.workspace import run_case

OUT=Path(__file__).resolve().parent


def ident(path):
    path=Path(path).resolve(strict=True)
    return {'path':str(path),'sha256':sha256(path)}


def source_map(path):
    return {p.name:sha256(p) for p in sorted(Path(path).iterdir()) if p.is_file()}


def require_identity(row):
    if not isinstance(row,dict) or set(row)!={'path','sha256'} or ident(row['path'])!=row:
        raise ValueError('Required immutable file identity differs or is pending')
    return Path(row['path'])


def prepared(stage):
    release=json.loads((OUT/'execution-release34.json').read_text())
    if release.get('authorized') is not True or stage not in release.get('allowed_stages',[]):
        raise ValueError('SOURCE ONLY: root must separately release this exact stage')
    freeze=require_identity(release['source_freeze'])
    if freeze.resolve()!=(OUT/'source-freeze-sha256.txt').resolve(): raise ValueError('Wrong source freeze')
    for line in freeze.read_text().splitlines():
        digest,relative=line.split('  ',1)
        if sha256(OUT/relative)!=digest: raise ValueError('Reviewed source changed: '+relative)
    plan=json.loads((OUT/'preparation34.json').read_text())
    runtime_path=require_identity(release['runtime_binding']);runtime=json.loads(runtime_path.read_text())
    package=runtime.get('package',{});pin=package.get('source_commit','')
    if (runtime.get('status')!='published_fresh_install_bound' or
        package.get('package')!='freqheads-dsp-lab' or package.get('version')!='1.2.0.dev32' or
        not re.fullmatch('[0-9a-f]{40}',pin) or pin=='0'*40 or toolchain()!=package):
        raise ValueError('Actual immutable published32 package binding required; PENDING is rejected')
    if Path(sys.prefix).resolve()!=Path(runtime['environment']).resolve() or ident(sys.executable)!=runtime['python']:
        raise ValueError('Actual fresh32 environment/interpreter differs')
    if get_include().resolve()!=Path(runtime['include']).resolve(): raise ValueError('Actual installed32 include differs')
    direct=json.loads(require_identity(runtime['direct_url']).read_text())
    if (direct.get('vcs_info',{}).get('commit_id')!=pin or direct.get('vcs_info',{}).get('requested_revision')!=pin or
        direct.get('dir_info',{}).get('editable',False) or direct.get('url')!='https://github.com/freqheads/dsp-lab.git'):
        raise ValueError('Fresh installation must name the exact published Git commit')
    require_identity(runtime['publication_install_receipt'])
    headers=source_map(get_include()/'dsp_lab')
    if len(headers)!=60 or headers!=runtime['headers60'] or headers.get('runtime_blocked_yin.hpp')!=plan['runtime']['blocked_header_sha256']:
        raise ValueError('Actual installed60-header inventory differs; overlays are not accepted')
    modules={name:sha256(get_include().parent/(name+'.py')) for name in ('cpp','provenance','workspace')}
    if modules!=runtime['python_modules']: raise ValueError('Actual published32 build APIs differ')
    fixed=('reference_build32','legacy_sdk_compiler_binding30','original_preparation32','source_origin32','selector_patch33','validated_fullconsumer33','allocation_hooks')
    for key in fixed: require_identity(plan[key])
    for row in plan['adapted_recipe_origins'].values(): require_identity(row)
    if sha256(plan['plugin_json'])!=plan['plugin_json_sha256']: raise ValueError('Original plugin metadata source differs')
    legacy=json.loads(Path(plan['legacy_sdk_compiler_binding30']['path']).read_text())
    baseline=json.loads(Path(plan['reference_build32']['path']).read_text())
    source_origin=json.loads(Path(plan['source_origin32']['path']).read_text())['candidate_payload14_hashes']
    fullconsumer=json.loads(Path(plan['validated_fullconsumer33']['path']).read_text())
    base=baseline['candidate32'];candidate=source_map(OUT/plan['candidate_source14'])
    selected=json.loads((OUT/'composition34-candidate.json').read_text())
    base_defs=json.loads(Path(plan['baseline_composition28']).read_text())
    if (baseline['status']!='built_candidate_only_no_audio_no_timing' or baseline['dsp_lab']!={'package':'freqheads-dsp-lab','version':'1.2.0.dev30','source_commit':'8a2b8359943843c3a99485769f4d340724faedc1'} or
        len(source_origin)!=14 or base['source14']!=source_origin or source_map(Path(base['path'])/'src')!=source_origin or
        source_map(plan['baseline_source14'])!=source_origin or base['definitions']!=base_defs or len(base_defs)!=28 or
        selected!=dict(base_defs,VOXSHIFT_RESEARCH_PITCH_BACKEND=6) or base_defs['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']!=1 or
        fullconsumer['status']!='passed_bounded_native_numeric_only' or not fullconsumer['bindings_unchanged'] or
        len(candidate)!=14 or candidate!=fullconsumer['after']['source14']['candidate'] or candidate!=source_map(plan['candidate_source_origin14'])):
        raise ValueError('Actual SDK32 full28 snapshot1 reference or exact selector6 source lineage differs')
    for relative,digest in base['binaries'].items():
        if sha256(Path(base['path'])/relative)!=digest: raise ValueError('Reused actual SDK32 library changed')
    old_headers=source_map(Path(plan['baseline_runtime30_include'])/'dsp_lab')
    if len(old_headers)!=59 or old_headers!=baseline['shared_headers']: raise ValueError('Actual reference runtime30 inventory differs')
    if candidate['VoxShift.cpp']!=plan['native_contract_source']['sha256'] or candidate['VoxShift.cpp']!=source_origin['VoxShift.cpp']:
        raise ValueError('Native IDs/program/state/control wrapper source changed')
    for row in (*legacy['compiler_files'].values(),*legacy['external_source_files'].values()): require_identity(row)
    for relative,target in legacy['sdk_source_links'].items():
        if relative.startswith('sdk/candidate/') and (Path(plan['legacy_sdk_compiler_binding30']['path']).parent/relative).resolve(strict=True)!=Path(target).resolve(strict=True):
            raise ValueError('Frozen SDK source link changed')
    prefix=legacy['environment_bin'];os.environ['PATH']=os.pathsep.join([prefix,*[p for p in os.environ.get('PATH','').split(os.pathsep) if p!=prefix]])
    if shutil.which('c++')!=legacy['native_cxx_launch'] or ident(shutil.which('c++'))!=legacy['compiler_files']['native_wrapper']:
        raise ValueError('Actual native launch differs')
    tool_python=str(Path(prefix)/'python')
    if ident(tool_python)!=legacy['compiler_files']['python']: raise ValueError('Existing Zig Python launcher differs')
    def output(argv):
        result=run_case(argv,capture_output=True,text=True,timeout=30);result.check_returncode();return result.stdout
    xcrun=shutil.which('xcrun')
    if ident(xcrun)!=legacy['compiler_files']['xcrun'] or output([xcrun,'--show-sdk-path']).strip()!=legacy['mac_sdk']:
        raise ValueError('Actual xcrun/SDK selection differs')
    if ident(output([xcrun,'--find','clang++']).strip())!=legacy['compiler_files']['clang']:
        raise ValueError('Actual clang selection differs')
    versions={'native_cxx':output([legacy['native_cxx_launch'],'--version']),
        'zig':output([legacy['compiler_files']['zig']['path'],'version']).strip()}
    if versions['native_cxx']!=legacy['tool_versions']['native_cxx_version_stdout'] or versions['zig']!=legacy['tool_versions']['zig']:
        raise ValueError('Actual established compiler versions differ')
    return {'plan':plan,'runtime_binding':ident(runtime_path),'source_freeze':ident(freeze),'package':package,
        'headers60':headers,'python_modules':modules,'legacy':legacy,'baseline_build32':ident(plan['reference_build32']['path']),
        'baseline32':base,'baseline_headers59':old_headers,'candidate_source14':candidate,'definitions28':selected,
        'tool_versions':versions,'zig_python_launch':tool_python,'actual_python':ident(sys.executable)}


def dependencies(path,source_root,include_root,blocked,required_sources=()):
    result={};source_root=Path(source_root).resolve();shared=(Path(include_root)/'dsp_lab').resolve()
    names=set(source_map(source_root))
    all_paths=[]
    for token in shlex.split(Path(path).read_text().replace('\\\n',' '))[1:]:
        item=Path(token).resolve(strict=True)
        all_paths.append(item)
        if item.parent.name=='dsp_lab' and item.suffix=='.hpp':
            if item.parent!=shared: raise ValueError('Unexpected shared include fallback or overlay')
            result[str(item)]=sha256(item)
        elif item.name in names:
            if item.parent!=source_root: raise ValueError('Unexpected consumer source fallback')
            result[str(item)]=sha256(item)
    if (str(shared/'runtime_blocked_yin.hpp') in result)!=blocked: raise ValueError('Actual blocked header dependency differs')
    if str(source_root/'VoxShiftRuntimePolicy.h') not in result: raise ValueError('Actual selected policy dependency missing')
    for source in required_sources:
        source=Path(source).resolve(strict=True)
        if source not in all_paths: raise ValueError('Required actual witness/hook dependency missing')
        result[str(source)]=sha256(source)
    return result
