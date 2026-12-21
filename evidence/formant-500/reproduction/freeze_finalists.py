"""Assemble F500's public seal from immutable selected native development builds.

Plugin-specific adaptation of the retained F400 freezer. Existing SDK builds,
DSP Lab hashing/runtime inventory and F500 public attestation remain authoritative.
No plugin is loaded and no private manifest path is resolved/read/hashed here.
Source archives remain local; reviewable source snapshots and scalar seal remain
in the research checkout. Existing destinations are errors, never overwritten.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import shutil
import subprocess
import sys

ROOT = Path('/private/tmp/voxshift-formant-500')
OUT = ROOT/'evidence/formant-500'
sys.path.insert(0, str(ROOT/'comparison'))
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
import formant300_validation as wrapper
import formant200_validation as common
import formant500_capture as capture
import formant500_validation as secondary
import formant500_models as models


def record(path):
    return {'path': str(Path(path).resolve(strict=True)), 'sha256': sha256(path)}


def main():
    selection_path = OUT/'agent091-selection.json'
    seal_path = OUT/'finalists-frozen.json'
    if seal_path.exists():
        raise FileExistsError('Final public seal already exists')
    selection = json.loads(selection_path.read_text())
    if (sha256(selection_path) != 'b2b21d43d64f3508b9b36b6ee08b06d37b0e6961945fb922ea342e1548aeb3a1'
            or selection['status'] != 'finalists_selected_before_reserved_access'
            or [c['candidate_id'] for c in selection['candidates']] != ['T045','T040','T077']):
        raise ValueError('Exact complete independent final selection required')
    prior_path = ROOT/'evidence/formant-400/finalists-frozen.json'
    if sha256(prior_path) != capture.F400_SEAL_SHA256:
        raise ValueError('Historical source/binary seal changed')
    prior = json.loads(prior_path.read_text())
    manifest_path = Path('/private/tmp/voxshift-f500-models-v3/candidates.json')
    model_manifest = json.loads(manifest_path.read_text())
    functional_sources_path = OUT/'agent093-public-source-freeze.json'
    functional_sources = json.loads(functional_sources_path.read_text())
    for item in functional_sources['files']:
        common.checked_file(item)
    runtime_path = common.checked_file(functional_sources['runtime'])
    if sha256(runtime_path) != '1e1c53796e0f8c1f48b11a70a8a54497c376f50fc6e29f323bea8e980586a8b2':
        raise ValueError('Exact local unpublished functional runtime required')
    candidates = []
    for selected in selection['candidates']:
        summary_path = common.checked_file(selected['summary'])
        summary = json.loads(summary_path.read_text())
        build_path = summary_path.parent/'build.json'
        if sha256(build_path) != summary['build_provenance_sha256']:
            raise ValueError('Selected native build provenance changed')
        build = json.loads(build_path.read_text())
        project, binary = Path(build['build_argv'][0]), Path(build['binary'])
        if (sha256(binary) != selected['binary_sha256']
                or sha256(binary) != summary['candidate_sha256']
                or summary['separate_control'] or not summary['development_eligible']):
            raise ValueError('Selected exact native binary or eligibility changed')
        declaration = next(c for c in model_manifest['candidates']
                           if c['candidate_id'] == selected['candidate_id'])
        models.validate_project(declaration, model_manifest)
        if bundle_hashes(project/'src') != bundle_hashes(Path(declaration['project_dir'])/'src'):
            raise ValueError('Compiled source differs from exact generator output')
        sources = {str(project/'plugin.json'): sha256(project/'plugin.json'),
                   **{str(project/'src'/p): h for p,h in bundle_hashes(project/'src').items()}}
        if sources != {str(summary_path.parent/p): h for p,h in summary['source_sha256'].items()}:
            raise ValueError('Compiled source records differ')
        archive = summary_path.parent/'project-source-F500-finalist.tar.gz'
        destination = OUT/'sources'/selected['candidate_id']
        if archive.exists() or destination.exists():
            raise FileExistsError('Preserve existing finalist archive/snapshot')
        subprocess.run(['tar','-czf',str(archive),'-C',str(project),'plugin.json','src'],check=True)
        destination.mkdir(parents=True,exist_ok=False)
        shutil.copy2(project/'plugin.json',destination/'plugin.json')
        shutil.copytree(project/'src',destination/'src')
        candidates.append({'candidate_id':selected['candidate_id'],
            'selection_role':selected['selection_role'], 'binary':str(binary),
            'binary_sha256':sha256(binary),'source_sha256':sources,
            'definitions':summary['definitions'], 'summary':str(summary_path),
            'summary_sha256':sha256(summary_path),'source_archive':record(archive),
            'build_provenance':record(build_path),
            'framework_archive':prior['comparators']['original']['framework_archive'],
            'sdk_archive':prior['comparators']['original']['sdk_archive']})
    if len(candidates) != 3 or len({c['binary_sha256'] for c in candidates}) != 3:
        raise ValueError('Require the three exact distinct selected binaries')
    reference = Path(prior['reference_path'])
    if bundle_hashes(reference) != prior['reference_sha256']:
        raise ValueError('Normally installed reference bundle changed')
    old_s003 = next(c for c in prior['candidates'] if c['candidate_id']=='S003')
    s003 = {k:old_s003[k] for k in ('binary','binary_sha256','definitions','source_sha256',
            'build_provenance','source_archive','framework_archive','sdk_archive')}
    s003['frozen_source'] = record(prior_path)
    metadata = json.loads((OUT/'reserved-metadata.json').read_text())
    amendment_names = (
        'PROTOCOL.md','development-seal.json','precontrol-seal.json',
        'framework-sdk-archive-equivalence.json','agent002-proposal.md',
        'agent002-source-preflight-freeze-v3.json','agent002-provenance-v3-source-equivalence.json',
        'agent085-native-audit-report.json','agent087-preflight-review.json',
        'agent088-reset-report.json','agent089-controls-report.json','source-controls.json',
        'combined-development.json','agent091-report.json','phase-selection-plan.json',
        'agent091-selection.json','agent091-diagnostic-audit.json','agent092-diagnostics.json',
        'root-phase-review-authorization.json','agent090-functional-plan.json',
        'agent090-dsp-lab-package.json','agent093-public-source-freeze.json',
        'reproduction/agent094/functional-runtime-binding.json',
        'reproduction/agent094/audit_public_freeze.py')
    amendments = [record(OUT/name) for name in amendment_names]
    amendments.extend(functional_sources['files'])
    amendments.extend([record(runtime_path),record(models.__file__),record(manifest_path),record(__file__)])
    amendments = list({r['path']:r for r in amendments}.values())
    frozen = {'status':'frozen_before_fresh_validation',
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'base_commit':'9a69337ce1ea06d95eaa67ff705db175c52d78bb',
        'source_state':'staged_uncommitted; user requested leave changes staged',
        'candidates':candidates,'comparators':prior['comparators'],
        'secondary_comparators':{'S003':s003},
        'reference_path':str(reference),'reference_sha256':prior['reference_sha256'],
        'private_manifest_path':metadata['private_manifest_path'],
        'private_manifest_sha256':metadata['private_manifest_sha256'],
        'validation_protocol':record(OUT/'validation-protocol.md'),
        'validation_adapter':record(common.__file__),'validation_policy':common.policy(),
        'attestation_adapter':record(wrapper.__file__),'capture_adapter':record(capture.__file__),
        'secondary_validation_adapter':record(secondary.__file__),
        'reserved_metadata':record(OUT/'reserved-metadata.json'),
        'reserved_manifest_schema':record(OUT/'reserved-manifest-schema.json'),
        'experiment_protocol':record(OUT/'PROTOCOL.md'),
        'compiler_attestation':prior['compiler_attestation'],
        'comparator_development_byte_check':prior['comparator_development_byte_check'],
        'dependency_files':[record(p) for p in wrapper.dependency_paths()],
        'dsp_lab':toolchain(),'development_amendments':amendments,
        'functional_runtime':record(runtime_path),
        'functional_source_inventory':record(functional_sources_path),
        'model_generator':record(models.__file__),'model_manifest':record(manifest_path),
        'selection':record(selection_path),
        'known_limitations':[
            'No new private F500 manifest/audio accessed during development, selection or sealing.',
            'All F100-F400 formerly reserved recordings are development, never fresh qualification.',
            'Six natural song groups span four conservative collection groups, including two linked pairs; singers/sessions are not established.',
            'Successful broad-search audio was disposed after independent readback; scalar reconstruction is not raw-audio rehash.',
            'All16 diagnostic phase MAEs are worse than existing B088; every regression retained.',
            'Source/compiler/SDK/dependency inventories do not snapshot the entire operating system.',
            'Functional, listening, fidelity and MPC acceptance are distinct; no automatic promotion/install.',
            'Local functional YIN runtime is unpublished exact base+patch+wheel, not a published commit or consumer pin.',
            'No candidate retuning, replacement, reselection, excluded failures or relaxed criteria after new private access.']}
    identities = capture.attest(frozen)
    write_json(seal_path,frozen)
    write_json(OUT/'final-freeze-preflight.json',{
        'status':'root_public_only_complete_seal_preflight_passed',
        'seal':record(seal_path),'attested_files':len(identities),
        'private_contents_accessed':False,'independent094_attestation_pending':True,
        'finalists':[c['candidate_id'] for c in candidates],
        'script':record(__file__),'dsp_lab':toolchain()})
    print({'seal':record(seal_path),'attested_files':len(identities),'private_access':False})


if __name__ == '__main__':
    main()
