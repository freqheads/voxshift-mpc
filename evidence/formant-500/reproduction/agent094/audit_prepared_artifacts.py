"""Public identity/transform audit of F500 prepared own-native artifacts.

Uses existing engineering/telemetry source transformations and DSP Lab hashes.
It never executes an engineering family, loads a binary or reads audio.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
sys.path.insert(0, str(ROOT / 'evidence/formant-500/reproduction/agent093'))
from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant200_validation import checked_file
import engineering
import telemetry

CORE_SHA = '54339b531b7b494d047cbc73a9e2f6808164df26fc2cd4fbe6c60a9a51507dab'
PREPARED_SHA = '91fe376b9af83ad4c9706fd05acc469261c158459610c69bd60f068906abaf22'
OLD = Path('/private/tmp/voxshift-formant-400')
HELPERS = [OLD / p for p in ('comparison/run.py', 'comparison/probe_recipes.py',
    'framework/mpc_plugin.h', 'framework/mpc_vst2_abi.h',
    'plugins/VoxShift/src/VoxShift.cpp', 'requirements-dsp-lab.txt', 'docs/DSP_LAB.md',
    'evidence/formant-400/PROTOCOL.md')]
HELPERS.append(ROOT / 'mpc-skin/tests/test_concept_ui.py')


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def read(record_):
    return json.loads(checked_file(record_).read_text())


def definitions(source):
    return {node.name: ast.dump(node, include_attributes=False) for node in ast.parse(source).body
            if isinstance(node, (ast.FunctionDef, ast.ClassDef))}


def check():
    manifest_path = ROOT / 'evidence/formant-500/agent093-prepared-artifacts.json'
    manifest = read({'path': str(manifest_path), 'sha256': PREPARED_SHA})
    if manifest['core_seal']['sha256'] != CORE_SHA:
        raise ValueError('Prepared core binding differs')
    core = read(manifest['core_seal'])
    runtime = read(manifest['functional_runtime'])
    source_inventory = read(manifest['immutable_public_source_freeze'])
    for item in source_inventory['files']:
        checked_file(item)
    candidates = core['candidates']
    if [c['candidate_id'] for c in candidates] != ['T045', 'T040', 'T077']:
        raise ValueError('Exact immutable finalist roster differs')
    files = manifest['complete_prepared_file_inventory']
    declared = {str(checked_file(item)): item['sha256'] for item in files}
    root = Path('/private/tmp/voxshift-f500-final-functional-v1')
    actual = {str(p.resolve()): sha256(p) for folder in ('engineering', 'observational')
              for p in (root / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
    if actual != declared or len(actual) != 36:
        raise ValueError('Complete prepared engineering/observational file inventory differs')
    if any(Path(p).suffix.lower() in ('.wav', '.aif', '.aiff', '.flac', '.mp3') for p in actual):
        raise ValueError('Prepared tree unexpectedly contains audio')
    plan = read(manifest['engineering_plan'])
    for item in plan['tracked_files']:
        checked_file(item)
    if read(plan['baselines']) != engineering.bind_baselines(core['comparators']):
        raise ValueError('Historical baseline bindings or explicit inherited gaps differ')
    transformations = []
    excluded = {'abi': {'run'}, 'rates': {'main'}, 'neutral': {'Runner', 'main'}}
    for family, row in plan['source_proof'].items():
        original_path = checked_file(row['original'])
        if row['recipe_change'] is not False or row['threshold_change'] is not False:
            raise ValueError('Historical recipe or threshold change declared')
        if 'derived' in row:
            derived = checked_file(row['derived']).read_text()
            if derived != engineering.derived(family, original_path.read_text()):
                raise ValueError('Prepared driver is not exact declared metadata transformation')
            before, after = definitions(original_path.read_text()), definitions(derived)
            if any(before[name] != after[name] for name in before if name not in excluded[family]):
                raise ValueError('Inherited native worker/measurement function changed')
        transformations.append({'family': family, **row, 'exact_declared_transformation': True})
    common = [{'id': c['candidate_id'], 'role': 'finalist', 'binary': c['binary'],
               'binary_sha256': c['binary_sha256'], 'source_sha256': c['source_sha256']} for c in candidates]
    for family, item in plan['commands'].items():
        if item['baseline_renders'] != 0 or item['finalist_only'] is not True:
            raise ValueError('Prepared engineering command may render a baseline')
        command = item['command']
        if command[0] != runtime['python']:
            raise ValueError('Prepared engineering command uses another interpreter')
        if family == 'neutral':
            if [command[i+1] for i, v in enumerate(command) if v == '--candidate'] != [c['candidate_id'] + '=' + c['binary'] for c in candidates]:
                raise ValueError('Neutral command roster differs')
            if [command[i+1] for i, v in enumerate(command) if v == '--expected-sha'] != [c['candidate_id'] + '=' + c['binary_sha256'] for c in candidates]:
                raise ValueError('Neutral command binary identities differ')
        elif family == 'abi':
            data = json.loads((root / 'engineering/abi-manifest.json').read_text())
            if data['candidates'] != candidates or data['comparators'] != core['comparators']:
                raise ValueError('ABI exact candidates/comparator identity differs')
        elif family in ('reset', 'levels'):
            if json.loads((root / 'engineering' / (family + '-manifest.json')).read_text())['processors'] != common:
                raise ValueError('Prepared reset/levels roster differs')
        elif family == 'rates':
            expected = [{'id': c['candidate_id'], 'role': 'finalist', 'path': c['binary'], 'sha256': c['binary_sha256']} for c in candidates]
            if json.loads((root / 'engineering/rates-manifest.json').read_text())['binaries'] != expected:
                raise ValueError('Prepared rate roster differs')
        if Path(item['output']).exists():
            raise ValueError('Prepared engineering output already exists; audit expected zero captures')
    observed = read(manifest['telemetry_plan'])
    builds = read(manifest['telemetry_builds'])
    for item in observed['frozen_files']:
        checked_file(item)
    if builds['plan_sha256'] != manifest['telemetry_plan']['sha256']:
        raise ValueError('Observational builds/plan linkage differs')
    compiler = read(core['compiler_attestation'])
    observations = []
    for candidate, row, build in zip(candidates, observed['rows'], builds['rows'], strict=True):
        if row['id'] != candidate['candidate_id'] or row['parent'] != candidate:
            raise ValueError('Observational parent is not exact core candidate')
        if any(build[key] != value for key, value in row.items()):
            raise ValueError('Observational build row differs from prepared source plan')
        project = Path(row['project'])
        parent = Path(read(candidate['build_provenance'])['build_argv'][0])
        if bundle_hashes(parent / 'src') != row['parent_sources'] or bundle_hashes(project / 'src') != row['instrumented_sources']:
            raise ValueError('Complete parent/observational source inventory differs')
        if (project / 'plugin.json').read_bytes() != (parent / 'plugin.json').read_bytes():
            raise ValueError('Observational manifest differs')
        if (project / 'src/VoiceEngine.h').read_text() != telemetry.instrument((parent / 'src/VoiceEngine.h').read_text()):
            raise ValueError('Observational header is not exact immutable transform')
        if (project / 'src/VoxShift.cpp').read_text() != (parent / 'src/VoxShift.cpp').read_text() + telemetry.EXPORTS:
            raise ValueError('Observational ABI exports differ')
        if (project / 'src/ReferenceWet.h').read_bytes() != (parent / 'src/ReferenceWet.h').read_bytes():
            raise ValueError('Observational noninstrumented source differs')
        expected_argv = [str(project), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system',
                         *[part for definition in candidate['definitions'] for part in ('--define', definition)]]
        if build['definitions'] != candidate['definitions'] or build['build_argv'] != expected_argv or build['compiler'] != compiler['compiler_command']:
            raise ValueError('Observational exact native build argv/macros/compiler differ')
        checked_file({'path': build['binary'], 'sha256': build['binary_sha256']}); checked_file(build['build_log'])
        observations.append({'candidate_id': candidate['candidate_id'], 'parent_binary_sha256': candidate['binary_sha256'],
                             'observational_binary_sha256': build['binary_sha256'], 'exact_source_transform': True,
                             'exact_sdk_argv_macros_compiler': True})
    helpers = [record(p) for p in HELPERS]
    return {'schema': 'voxshift-f500-agent094-prepared-artifact-audit-v1',
            'status': 'prepared_sources_builds_transforms_passed_transitive_dependency_gaps_explicit',
            'artifact_checks_passed': True, 'final_private_gate_passed': False,
            'core_seal': manifest['core_seal'], 'prepared_artifacts': record(manifest_path),
            'functional_runtime': manifest['functional_runtime'], 'prepared_file_count': len(actual),
            'engineering_transformations': transformations, 'observational_transformations': observations,
            'engineering_tracked_file_count': len(plan['tracked_files']), 'telemetry_frozen_file_count': len(observed['frozen_files']),
            'additional_helper_records_needed_in_final_execution_seal': helpers,
            'PIL_available_in_executing_functional_runtime': importlib.util.find_spec('PIL') is not None,
            'blockers': ['Pillow absent from frozen runtimev2; required by ABI/reset and event/dirty-reset telemetry helper imports',
                         'Final execution seal must bind complete transitive old/current helper records and final runtime decision'],
            'native_audio_captures': 0, 'plugin_loads': 0, 'private_contents_accessed': False,
            'reproducer': record(__file__)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError('Artifact audit output must be new')
    result = check()
    write_json(args.report, result)
    print(json.dumps({'report': record(args.report), 'artifact_checks_passed': result['artifact_checks_passed'],
                      'private_contents_accessed': False, 'final_private_gate_passed': False}, indent=2))
