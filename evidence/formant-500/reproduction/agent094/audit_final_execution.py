"""Independent F500 final execution freeze audit; public artifacts only.

The unchanged F500/F300 APIs attest the capture environment in its exact
interpreter. This adapter checks the plugin-specific V3 prepared execution
graph, preserving actual old C++ build facts and complete source clones.
No native library, host, capture, audio or private manifest is opened.
"""
import sys
sys.dont_write_bytecode = True

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path('/private/tmp/voxshift-formant-500')
PUBLIC = ROOT / 'evidence/formant-500'
HERE = PUBLIC / 'reproduction/agent094'
sys.path.insert(0, str(ROOT / 'comparison'))
sys.path.insert(0, str(PUBLIC / 'reproduction/agent093'))
from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant200_validation import checked_file
import engineering
import telemetry
import native75
from types import SimpleNamespace

SEAL = PUBLIC / 'finalists-frozen-execution.json'
SEAL_SHA = 'a9a2f473541627b2ae20ce91abf1acd9a41d72be2fd9fa67c95e86b3b7ddcbe1'
CORE_SHA = '54339b531b7b494d047cbc73a9e2f6808164df26fc2cd4fbe6c60a9a51507dab'
RUNTIME_SHA = 'b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331'
PREPARED_SHA = '298dd98da6a367987bd63b9be8a21cc069596bcfad6388867779a7301352bf18'
API_PROOF = PUBLIC / 'agent094-final-execution-public-api-preflight.json'
API_SHA = '01a86f755d2039633e24692cdc3681185c08fd5027f84b1a2824b940b83b2630'
OLD = Path('/private/tmp/voxshift-f500-final-functional-v1')
NEW = Path('/private/tmp/voxshift-f500-final-functional-v2')


def record(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def read(item):
    return json.loads(checked_file(item).read_text())


def require(condition, error):
    if not condition:
        raise ValueError(error)


def public_attest():
    program = '''import sys;sys.dont_write_bytecode=True
import json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from formant200_validation import checked_file
from formant500_capture import attest
seal=checked_file({'path':sys.argv[2],'sha256':sys.argv[3]})
proof=json.loads(checked_file({'path':sys.argv[4],'sha256':sys.argv[5]}).read_text())
identities=attest(json.loads(seal.read_text()))
assert identities==proof['existing_f500_f300_public_attestation']['identities']
assert not any('voxshift-f500-private' in p for p in identities)
print(json.dumps({'passed':True,'identity_count':len(identities),'exactly_matches_independent_archive_source_compiler_runtime_preflight':True,'private_contents_accessed':False}))
'''
    result = subprocess.run(['/private/tmp/voxshift-formant-env/bin/python', '-B', '-c', program,
                             str(ROOT / 'comparison'), str(SEAL), SEAL_SHA, str(API_PROOF), API_SHA],
                            check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def audit():
    require(Path(sys.prefix).resolve() == Path('/private/tmp/dsp-lab-yin-f500-env-v3'), 'Exact separate V3 prefix required')
    frozen = read({'path': str(SEAL), 'sha256': SEAL_SHA})
    proof = read({'path': str(API_PROOF), 'sha256': API_SHA})
    require(proof['passed'] and not proof['private_contents_accessed'], 'Independent source/archive preflight incomplete')
    before = public_attest()
    require(frozen['parent_core_seal']['sha256'] == CORE_SHA, 'Parent core seal digest differs')
    core = read(frozen['parent_core_seal'])
    preserved = [key for key in core if key not in ('created_utc', 'functional_runtime', 'development_amendments')]
    require(all(frozen[key] == core[key] for key in preserved), 'Original core selection/source/build/protocol/policy identity changed')
    require(frozen['functional_runtime']['sha256'] == RUNTIME_SHA, 'Exact V3 runtime required')
    require(frozen['prepared_functional_artifacts']['sha256'] == PREPARED_SHA, 'Exact V3 prepared artifacts required')
    runtime = read(frozen['functional_runtime'])
    prepared = read(frozen['prepared_functional_artifacts'])
    require(prepared['parent_core_seal'] == frozen['parent_core_seal'], 'Prepared parent core differs')
    require(prepared['active_runtime_v3'] == frozen['functional_runtime'], 'Prepared active runtime differs')
    require(prepared['helper_closure'] == frozen['transitive_functional_helpers'], 'Prepared helper closure differs')
    require(all(prepared[k] == 0 for k in ('new_observational_builds', 'plugin_loads', 'native_audio_captures', 'reference_loads'))
            and prepared['private_access'] is False, 'Prepared graph declares unexpected execution')
    bound = {str(checked_file(item)): item['sha256'] for item in frozen['development_amendments']}
    flat = read(prepared['flat_complete_records'])
    require(len(flat) == prepared['flat_record_count'] == 5058, 'Complete prepared flat inventory count differs')
    flat_map = {}
    for item in flat:
        require('voxshift-f500-private' not in item['path'] and Path(item['path']).suffix.lower() not in ('.wav', '.aif', '.aiff', '.flac', '.mp3'),
                'Prepared inventory unexpectedly includes fresh private/audio data')
        path = str(checked_file(item))
        require(path not in flat_map and bound.get(path) == item['sha256'], 'Prepared inventory repeated or not exactly sealed')
        flat_map[path] = item['sha256']
    helpers = read(frozen['transitive_functional_helpers'])
    for item in [*helpers['additional_records'], *helpers['all_observed_project_import_records'], *helpers['smoke_reports']]:
        require(bound.get(str(checked_file(item))) == item['sha256'], 'Transitive helper/import proof is not sealed')
    require(not helpers['further_unaccounted_executed_helpers'] and not helpers['additional_missing_packages'], 'Unresolved transitive helper/package gap')
    for item in helpers['smoke_reports']:
        smoke = read(item)
        require(not smoke['forbidden_calls_attempted'] and smoke['plugin_loads'] == smoke['host_calls'] == smoke['audio_reads'] == 0,
                'Read-only helper smoke attempted an excluded operation')
    old_prepared = read(prepared['preserved_v1_prepared_manifest'])
    for item in old_prepared['complete_prepared_file_inventory']:
        checked_file(item)
    raw_engineering = read(prepared['new_raw_engineering_prepare'])
    engineering_plan = read(prepared['new_bound_engineering_plan'])
    require(all(raw_engineering[key] == engineering_plan[key] for key in raw_engineering if key != 'tracked_files'),
            'Bound engineering metadata changes a raw prepared field')
    require(read(engineering_plan['baselines']) == engineering.bind_baselines(core['comparators']), 'Historical baseline identity/explicit failure scope differs')
    old_engineering = read(old_prepared['engineering_plan'])
    for family, item in engineering_plan['commands'].items():
        require(item['baseline_renders'] == 0 and item['finalist_only'] is True, 'Engineering graph may rerender a comparator')
        require(item['command'][0] == runtime['python'] and item['command'][0] == sys.executable, 'Engineering command uses another interpreter')
        expected = [value.replace(str(OLD), str(NEW)).replace('/private/tmp/dsp-lab-yin-f500-env/bin/python', runtime['python'])
                    for value in old_engineering['commands'][family]['command']]
        require(item['command'] == expected, 'Engineering command changed beyond explicit environment/path relocation')
        require(not Path(item['output']).exists(), 'Engineering results already exist before this audit')
        source_proof = engineering_plan['source_proof'][family]
        require(source_proof['recipe_change'] is False and source_proof['threshold_change'] is False, 'Native recipe/threshold changed')
        if 'derived' in source_proof:
            original = checked_file(source_proof['original']).read_text()
            derived = checked_file(source_proof['derived']).read_text()
            require(derived == engineering.derived(family, original), 'Prepared driver is not exact declared metadata transform')
            require(source_proof['derived']['sha256'] == old_engineering['source_proof'][family]['derived']['sha256'], 'Derived driver source changed from frozen V1')
    for item in engineering_plan['tracked_files']:
        require(flat_map.get(str(checked_file(item))) == item['sha256'], 'Engineering tracked execution file not in final flat graph')
    transition = engineering_plan['metadata_runtime_transition']
    require(transition['runtime_v3'] == frozen['functional_runtime'] and transition['code_changes'] is False
            and transition['recipe_or_threshold_changes'] is False, 'Engineering V3 transition differs')
    raw_observer = read(prepared['new_raw_observational_prepare'])
    observer = read(prepared['new_bound_observational_plan'])
    require(all(raw_observer[key] == observer[key] for key in raw_observer if key != 'frozen_files'), 'Bound observational plan changes a raw prepared field')
    for item in observer['frozen_files']:
        require(flat_map.get(str(checked_file(item))) == item['sha256'], 'Observational dependency not in final flat graph')
    old_builds = read(old_prepared['telemetry_builds'])
    builds = read(prepared['new_bound_observational_builds'])
    require(builds['rows'] == old_builds['rows'], 'Actual successful old build facts changed')
    require(builds['plan_sha256'] == prepared['new_bound_observational_plan']['sha256'], 'Observational plan/build hash differs')
    compiler = read(core['compiler_attestation'])
    observations = []
    require(len(observer['rows']) == len(builds['rows']) == len(core['candidates']) == 3, 'Exact observational roster count differs')
    for candidate, clone, build, reuse in zip(core['candidates'], observer['rows'], builds['rows'], prepared['observational_reuse_proofs'], strict=True):
        require(candidate == clone['parent'] == build['parent'], 'Observational parent candidate identity differs')
        require(candidate['candidate_id'] == clone['id'] == build['id'] == reuse['candidate_id'], 'Observational candidate order differs')
        actual_project, clone_project = Path(build['project']), Path(clone['project'])
        parent = Path(read(candidate['build_provenance'])['build_argv'][0])
        require(bundle_hashes(actual_project / 'src') == bundle_hashes(clone_project / 'src') == build['instrumented_sources'] == clone['instrumented_sources'],
                'Complete actual-build/new-clone source bytes differ')
        require(bundle_hashes(parent / 'src') == build['parent_sources'] == clone['parent_sources'], 'Complete original parent source bytes differ')
        require((actual_project / 'plugin.json').read_bytes() == (clone_project / 'plugin.json').read_bytes() == (parent / 'plugin.json').read_bytes(), 'Manifest clone differs')
        require((actual_project / 'src/VoiceEngine.h').read_text() == telemetry.instrument((parent / 'src/VoiceEngine.h').read_text()), 'Observational header transformation differs')
        require((actual_project / 'src/VoxShift.cpp').read_text() == (parent / 'src/VoxShift.cpp').read_text() + telemetry.EXPORTS, 'Observational exports differ')
        require((actual_project / 'src/ReferenceWet.h').read_bytes() == (parent / 'src/ReferenceWet.h').read_bytes(), 'Noninstrumented source differs')
        require(not (clone_project / 'build').exists(), 'New source clone unexpectedly contains a rebuild')
        expected_argv = [str(actual_project), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system',
                         *[part for definition in candidate['definitions'] for part in ('--define', definition)]]
        require(build['build_argv'] == expected_argv and build['compiler'] == compiler['compiler_command']
                and build['definitions'] == clone['definitions'] == candidate['definitions'], 'Actual compile argv/macros/compiler differ')
        binary = {'path': build['binary'], 'sha256': build['binary_sha256']}
        checked_file(binary); checked_file(build['build_log'])
        require(reuse['reused_original_observational_binary'] == binary and reuse['actual_compiled_project'] == str(actual_project)
                and reuse['new_source_clone_project'] == str(clone_project) and reuse['old_build_argv'] == expected_argv
                and reuse['compiler'] == compiler['compiler_command'] and reuse['new_observational_builds'] == 0,
                'Observational metadata reuse proof differs from actual old build')
        observations.append({'candidate_id': candidate['candidate_id'], 'original_binary_sha256': candidate['binary_sha256'],
                             'actual_observational_binary': binary, 'actual_compiled_project': str(actual_project),
                             'source_clone': str(clone_project), 'full_sources_and_manifest_equal': True,
                             'exact_declared_instrumentation': True, 'actual_old_build_argv_macros_compiler_preserved': True})
    ready = read(prepared['ready_commands'])
    require(ready['runtime'] == frozen['functional_runtime'] and ready['python'] == runtime['python']
            and ready['parent_core_seal'] == frozen['parent_core_seal'], 'Ready commands runtime/core differ')
    require(ready['code_or_threshold_changes'] is False and ready['new_native_builds'] == 0, 'Ready commands change code/build policy')
    require(ready['ordinary'][0] == ready['telemetry'][0] == runtime['python'], 'Functional command interpreter differs')
    require(str(Path(ready['ordinary'][ready['ordinary'].index('--runtime-record') + 1])) == frozen['functional_runtime']['path'], 'Ordinary runtime override differs')
    require(ready['telemetry'][ready['telemetry'].index('--builds') + 1] == prepared['new_bound_observational_builds']['path'], 'Telemetry actual builds binding differs')
    for command in ready['engineering_families']:
        require(command[0] == runtime['python'] and command[command.index('--plan') + 1] == prepared['new_bound_engineering_plan']['path'], 'Engineering ready plan binding differs')
    require(not (NEW / 'ordinary75').exists() and not (NEW / 'telemetry-results').exists(), 'Functional audio results already exist before audit')
    pillow = read(runtime['Pillow_package'])
    require(pillow['package'] == 'Pillow' and pillow['version'] == '13.0.0' and pillow['prefix_validated'], 'Exact Pillow package/prefix differs')
    for path, digest in pillow['installed_files'].items():
        checked_file({'path': path, 'sha256': digest})
    site = Path(sys.prefix) / 'lib/python3.13/site-packages'
    with zipfile.ZipFile(checked_file(pillow['wheel'])) as wheel:
        members = [name for name in wheel.namelist() if name.startswith('PIL/') and not name.endswith('/')]
        for name in members:
            require(wheel.read(name) == (site / name).read_bytes(), 'Pillow installed payload differs from exact wheel')
    baseline = json.loads(Path('/private/tmp/voxshift-f500-functional-dependency-install-002/before.json').read_text())
    unchanged = {}
    for name, files in baseline['package_files'].items():
        for prefix in (Path('/private/tmp/dsp-lab-yin-f500-env'), Path(sys.prefix)):
            folder = prefix / 'lib/python3.13/site-packages' / name
            actual = {str(p.relative_to(folder)): sha256(p) for p in folder.rglob('*')
                      if p.is_file() and '__pycache__' not in p.parts and p.suffix != '.pyc'}
            require(actual == files, 'Prior/current full package payload changed: ' + name)
        unchanged[name] = len(files)
    sealed, runtime_actual, native_records = native75.preflight(SimpleNamespace(
        seal=SEAL, seal_sha=SEAL_SHA, runtime_record=Path(frozen['functional_runtime']['path']),
        output=Path('/private/tmp/voxshift-f500-agent094-final-v3-preflight-no-output')))
    require(sealed['candidates'] == core['candidates'], 'Existing native75 preflight candidate equality differs')
    after = public_attest()
    require(before == after and sha256(SEAL) == SEAL_SHA, 'Final public seal/runtime artifacts changed during independent audit')
    return {
        'schema': 'voxshift-f500-agent094-independent-final-execution-attestation-v1',
        'status': 'passed_independent_public_only_final_execution_freeze', 'passed': True, 'blockers': [],
        'public_freeze_prerequisite_passed': True,
        'seal': record(SEAL), 'parent_core_seal': frozen['parent_core_seal'],
        'prepared_functional_artifacts': frozen['prepared_functional_artifacts'],
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'all_parent_core_fields_preserved_except_explicit_runtime_amendment_timestamp': preserved,
        'existing_f500_f300_public_attestation_before': before, 'existing_f500_f300_public_attestation_after': after,
        'existing_api_archive_source_compiler_runtime_proof': record(API_PROOF),
        'existing_api_identities': proof['existing_f500_f300_public_attestation']['identities'],
        'exact_finalists': proof['exact_finalists'], 'selection': frozen['selection'],
        'compiler': proof['compiler'], 'archive_actual_content_checks': proof['archive_actual_content_checks'],
        'complete_source_transformations': True,
        'reference_bundle_identity': {'path': frozen['reference_path'], 'file_count': len(frozen['reference_sha256']),
                                      'normal_identity_hashing_only': True},
        'functional_runtime': proof['functional_runtime'],
        'functional_runtime_transition': frozen['functional_runtime_transition'],
        'full_Pillow_installed_files_checked': len(pillow['installed_files']), 'Pillow_wheel': pillow['wheel'],
        'existing_full_payloads_unchanged_in_v2_and_v3': unchanged,
        'native75_public_preflight_v3': {'checked_records': len(native_records), 'dependency_count': len(runtime_actual['dependency_files']), 'passed': True},
        'flat_prepared_records_independently_checked_and_sealed': len(flat_map),
        'transitive_helper_freeze': frozen['transitive_functional_helpers'],
        'additional_helper_records': helpers['additional_records'], 'unaccounted_executed_helpers': [],
        'engineering_families_exact_environment_path_relocations_only': list(engineering_plan['commands']),
        'observational_actual_build_and_clone_proofs': observations,
        'ready_commands': prepared['ready_commands'],
        'baseline_limitations_preserved': engineering_plan['baseline_limitations'],
        'private_contents_accessed': False, 'fresh_private_paths_resolved': False,
        'new_audio_reads': 0, 'plugin_loads': 0, 'new_captures': 0, 'new_builds': 0,
        'source_or_environment_mutations_during_audit': False,
        'limitations': ['This audit establishes a complete public freeze prerequisite, not fresh qualification or a functional audio pass.',
                       'Native75, observational audio equivalence, inherited strict engineering gates and listening remain separate results.',
                       'Disposed historical raw functional audio cannot supply an unequal-output numerical bound; incomplete/failed baselines stay explicit.',
                       'All16 phase diagnostic MAEs remain worse than B088; the mechanistic slot is not a superiority claim.',
                       'The 196 historical comparator byte checks retain only their original fixture scope.',
                       'Local YIN source remains an unpublished ca4-base patch with null new commit; no publication/pin, release/MPC or promotion claim.',
                       'Executable dependency/compiler/SDK identity is not a whole operating-system snapshot.'],
        'reproducer': record(__file__),
    }


if __name__ == '__main__':
    destination = PUBLIC / 'agent094-final-execution-attestation.json'
    markdown = destination.with_suffix('.md')
    if destination.exists() or markdown.exists():
        raise FileExistsError('Final independent attestation evidence must be new')
    try:
        result = audit()
    except Exception as error:
        result = {'schema': 'voxshift-f500-agent094-independent-final-execution-attestation-v1',
                  'status': 'blocked_independent_final_execution_freeze', 'passed': False,
                  'blockers': [{'type': type(error).__name__, 'error': str(error)}],
                  'seal_expected_sha256': SEAL_SHA, 'private_contents_accessed': False,
                  'plugin_loads': 0, 'new_audio_reads': 0, 'new_captures': 0, 'reproducer': record(__file__)}
    write_json(destination, result)
    if result['passed']:
        markdown.write_text('# Agent094 final independent public execution freeze attestation\n\n'
            'PASS. The exact final execution seal passed unchanged F500/F300 public attestation before and after the independent audit, with 6,656 file identities. No blockers remain in this public freeze prerequisite.\n\n'
            f'Final seal SHA: `{SEAL_SHA}`. Parent core SHA: `{CORE_SHA}`.\n\n'
            'The core candidates, comparators, S003 linkage, source/build/compiler records, reference identity, private public strings, protocol, policy and selection are unchanged. T045, T040 and T077 retain their exact binary identities. Complete source archives and exact generator transformations, compiler frontend/backend/SDK, separately identified AppleDouble metadata, full V3 runtime and all 5,058 prepared execution records agree.\n\n'
            'The V3 runtime has 3,448 executing dependencies and exact Pillow 13.0.0. Its 39 DSP Lab, 902 NumPy and 1,425 SciPy payload files remain byte-identical to preserved V2. All additional helper records and safe import proofs are sealed. Existing native75 public preflight passed in V3. The three actual observational build rows/binaries remain unchanged; new source clones match their complete source/manifests, literal macros and actual compiler/build argv. No clone was rebuilt.\n\n'
            'No private path was resolved, opened or hashed; no plugin was loaded, audio read beyond allowed normal reference-bundle identity hashing, capture performed or source/environment changed during this audit.\n\n'
            'This is a public freeze prerequisite. Actual functional audio, fresh qualification, listening and release/MPC acceptance remain separate. Inherited strict failures, incomplete baseline coverage and disposed raw-data limits are preserved. No sonic identity or promotion claim is made.\n')
    else:
        markdown.write_text('# Agent094 final independent execution freeze attestation\n\nBLOCKED.\n\n' + json.dumps(result['blockers'], indent=2) + '\n\nNo private access, plugin load or audio capture occurred.\n')
    print(json.dumps({'status': result['status'], 'passed': result['passed'], 'report': record(destination),
                      'markdown': record(markdown), 'blockers': result['blockers'], 'private_contents_accessed': False}, indent=2))
    if not result['passed']:
        raise SystemExit(1)
