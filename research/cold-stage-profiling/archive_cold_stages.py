"""Source/text archive adapter for completed cold-stage01/02 diagnostics.

REVIEW BEFORE EXECUTION. No recipe imports, builds, capture, timing, network,
device, cleanup or Git mutations. Only the two new archive directories are
written. Git show reads the sole exact current14 source anchor. Failed01 raw
metadata is hashed, never parsed. Shared runtime implementation stays upstream.
"""
from pathlib import Path
import argparse
import ast
import difflib
import json
import subprocess

from dsp_lab.provenance import sha256, toolchain


OLD = Path('/private/tmp/voxshift-cold-stage-diagnostic')
NEW = Path('/private/tmp/voxshift-cold-stage02')
PIN = '000e7576c145216fbe9337f85f4b565112726754'
SOURCE_COMMIT = 'db261ca10d7c7db6efe448fb203400171a056f49'
DEVICE_SUMMARY_SHA = '17a9b094537bc0103db0acb1b50aa9b701ac46fae16c99a2532f2d67f5e18bc5'
CHECKS, COPIES, LOCAL = [], [], []


def check(ok, description):
    if not ok:
        raise AssertionError(description)
    CHECKS.append(description)


def load(path):
    return json.loads(Path(path).read_text())


def ident(path):
    path = Path(path)
    check(path.is_file(), 'existing local artifact ' + str(path))
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def bound(entry):
    check(sha256(entry['path']) == entry['sha256'], 'bound artifact ' + entry['path'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('/private/tmp/voxshift-rolling-startup'))
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    research = repo / 'research/cold-stage-profiling'
    evidence = repo / 'evidence/cold-stage-profiling'
    check(not research.exists() and not evidence.exists(), 'new archive destinations absent')
    check(toolchain().get('source_commit') == PIN, 'archive interpreter uses published000e pin')

    def save(path, value, compact=False):
        check(path.is_relative_to(research) or path.is_relative_to(evidence), 'scoped archive write ' + str(path))
        check(not path.exists(), 'no overwrite ' + str(path))
        text = value if isinstance(value, str) else json.dumps(value, allow_nan=False,
            indent=None if compact else 2, separators=(',', ':') if compact else None) + '\n'
        check('\0' not in text, 'text without NUL ' + path.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def copy(source, destination):
        source = Path(source)
        data = source.read_bytes()
        check(b'\0' not in data, 'text source ' + str(source))
        save(destination, data.decode('utf-8'))
        COPIES.append({'local': ident(source), 'archive': str(destination.relative_to(repo))})

    def index(path, purpose):
        row = ident(path) | {'purpose': purpose, 'copied_payload': False}
        LOCAL.append(row)
        return row

    # Read small gates/receipts first. No failed01 raw capture metadata is loaded.
    bindings = {version: load(base / ('source-binding-cold-stage' + version + '.json'))
                for version, base in [('01', OLD), ('02', NEW)]}
    check(all(item['shared_pin'] == PIN for item in bindings.values()), 'both frozen source pins exact')
    original = bindings['02']['original14']
    check(len(original) == 14 and original == bindings['01']['original14'], '01/02 same original14 map')
    check(sha256(NEW / 'device-run02/summary.json') == DEVICE_SUMMARY_SHA, 'announced device02 summary exact')
    admission = load(NEW / 'root-device-cost-read-admission02.json')
    bound(admission['summary'])
    check(all(admission[name] is True for name in ('all_four_process_exit_zero',
        'both_validator_exit_and_json_gates_pass', 'full_output_controls_lifecycle_queue_and_clock_gates_pass',
        'instrumentation_cost_reading_allowed')), 'root02 cost-read prerequisites pass')
    check(admission['production_cpu_or_deadline_admission'] is False, 'diagnostic observation is not CPU admission')
    source_review = load(NEW / 'review-independent-lifecycle02.json')
    artifact_review = load(NEW / 'review-artifact-native-admission02.json')
    check(source_review['source_review_passed'] and len(source_review['checks']) == 49
          and not source_review['failed_checks'], 'independent49 source checks pass')
    check(artifact_review['passed'] and len(artifact_review['checks']) == 117
          and not artifact_review['failed_checks'], 'independent117 artifact/native checks pass')
    bound(source_review['manifest'])
    for name in ('source_review', 'build', 'probe_build', 'native_summary', 'device_plan'):
        bound(artifact_review[name])
    failed = load(OLD / 'device-run01/summary.json')
    failure_detail = load(OLD / 'failure-details01/result.json')
    check(failed['status'] == 'failed_retained' and failed['error'] == "SshError('')", 'original01 SSH failure retained')
    check(failure_detail['child_status'] == '139' and failure_detail['returned_bytes'] == 131072
          and failure_detail['cost_interpretation'] is False, 'separate01 child139/full-output diagnostic retained')
    check(sha256(OLD / 'failure-details01/metadata.json') == failure_detail['metadata_sha256'],
          'failed01 metadata bytes bound without parsing')

    # Verify source reconstruction in memory; no original14/shared source copy.
    source_map = {'schema': 'voxshift-cold-stage-source-reconstruction-v1', 'source_commit': SOURCE_COMMIT,
        'shared_pin': PIN, 'original14': original, 'versions': {}, 'shared_implementation_vendored': False,
        'sole_exact14_anchor': True, 'older_parent_all14_equality_claimed': False}
    for version, base in [('01', OLD), ('02', NEW)]:
        binding = bindings[version]
        expected_diff = ''
        for name, digest in original.items():
            relative = 'plugins/VoxShift/src/' + name
            data = subprocess.run(['git', '-C', str(repo), 'show', SOURCE_COMMIT + ':' + relative],
                                  check=True, capture_output=True).stdout
            check(data == (base / 'source/uninstrumented/src' / name).read_bytes(),
                  version + ' plain source reconstructed from Git ' + name)
            check(sha256(base / 'source/uninstrumented/src' / name) == digest,
                  version + ' original hash ' + name)
            check(sha256(repo / relative) == digest, 'current exact14 anchor ' + name)
            instrumented = base / 'source/instrumented/src' / name
            check(sha256(instrumented) == binding['source_roles']['instrumented'][name],
                  version + ' bound instrumented source ' + name)
            if name in ('LowLatencyVoiceEngine.h', 'VoxShift.cpp'):
                expected_diff += ''.join(difflib.unified_diff(instrumented.read_text().splitlines(True),
                    data.decode().splitlines(True), fromfile='a/' + name, tofile='b/' + name))
            else:
                check(instrumented.read_bytes() == data, version + ' unchanged source ' + name)
        reverse = base / ('reverse-instrumentation-cold-stage' + version + '.patch')
        check(reverse.read_text() == expected_diff, version + ' reverse patch exactly binds source delta')
        source_map['versions'][version] = {
            'source_roles': binding['source_roles'],
            'reverse_patch': 'stage' + version + '/reverse-instrumentation-cold-stage' + version + '.patch',
            'reconstruction': 'Extract original14 from source_commit; apply the archived reverse patch with patch -R -p1.',
            'shared_header_hashes': binding['installed_shared_headers'],
            'shared_profile_API': binding['profile_api'],
            'source_binding': ident(base / ('source-binding-cold-stage' + version + '.json'))}
        manifest = load(base / ('preparation-manifest-cold-stage' + version + '.json'))
        for name, item in manifest['files'].items():
            check(sha256(base / name) == item['sha256'], version + ' frozen prepared file ' + name)

    research.mkdir(parents=True)
    evidence.mkdir(parents=True)
    copy(Path(__file__), research / 'archive_cold_stages.py')
    for name in ('archive-source-ready.json', 'ARCHIVE_REVIEW.md'):
        copy(NEW / name, evidence / 'archive-source-review' / name)
    save(research / 'tested-source-map.json', source_map)

    # Preserve exact local fixture recipes. Historical absolute paths remain provenance.
    for version, base in [('01', OLD), ('02', NEW)]:
        r = research / ('stage' + version)
        e = evidence / ('stage' + version)
        for prefix in ('build_cold_stage', 'build_probe_cold_stage', 'case_cold_stage',
                       'execute_cold_stage', 'validate_cold_stage'):
            copy(base / (prefix + version + '.py'), r / (prefix + version + '.py'))
        for name in ('alternative_telemetry_probe_cold_stage' + version + '.cpp',
                     'cold_stage' + version + '_abi.hpp',
                     'reverse-instrumentation-cold-stage' + version + '.patch', 'plugin.json',
                     'diagnostic-plan-cold-stage' + version + '.json',
                     'composition-full26-cold-stage' + version + '.json',
                     'composition-fft27-cold-stage' + version + '.json', 'README.md', 'EXECUTION.md'):
            copy(base / name, r / name)
        for role in ('uninstrumented', 'instrumented'):
            for name in ('VERSION', 'scripts/exports.map'):
                copy(base / 'sdk' / role / name, r / 'sdk-policy' / role / name)
        scalar_names = ['preparation-manifest-cold-stage' + version + '.json',
            'source-binding-cold-stage' + version + '.json', 'source-review-cold-stage' + version + '.json',
            'build-cold-stage' + version + '.json', 'probe-build-cold-stage' + version + '.json',
            'original20-inputs-controls-cold-stage' + version + '.json',
            'plan-native' + version + '.json', 'plan-device' + version + '.json']
        for name in scalar_names:
            copy(base / name, e / 'bindings' / name)
        for path in sorted(base.glob('review-*.json')):
            copy(path, e / 'reviews' / path.name)
        for path in sorted((base / 'dependencies').glob('*.d')):
            copy(path, e / 'dependencies' / path.name)
        for name in ('probe-cold-stage' + version + '-native.d', 'probe-cold-stage' + version + '-arm64.d'):
            copy(base / name, e / 'dependencies' / name)
        for path in sorted(base.glob('*-build-cold-stage' + version + '.log')):
            copy(path, e / 'build-logs' / path.name)
        build = load(base / ('build-cold-stage' + version + '.json'))
        check(build['dsp_lab']['source_commit'] == PIN and len(build['projects']) == 4,
              version + ' four frozen composition/role builds')
        check(len(build['shared_headers']) == 59
              and build['shared_headers'] == bindings[version]['installed_shared_headers'],
              version + ' all59 shared header hashes retained without implementation copy')
        artifact_index = {}
        for key, project in build['projects'].items():
            check(project['returncode'] == 0 and len(project['binaries']) == 2, version + ' successful partner build ' + key)
            source = Path(project['path']) / 'src'
            check({path.name: sha256(path) for path in source.iterdir() if path.is_file()}
                  == project['source14'] == bindings[version]['source_roles'][project['role']],
                  version + ' actual compiled14 closure ' + key)
            bound(project['definitions_file']); bound(project['export_map'])
            for relative, digest in project['binaries'].items():
                path = Path(project['path']) / relative
                check(sha256(path) == digest, version + ' exact local library ' + key + '/' + relative)
                artifact_index[key + '/' + relative] = index(path, 'local compiled library; never copied')
        probes = load(base / ('probe-build-cold-stage' + version + '.json'))
        for target, item in probes['builds'].items():
            check(item['returncode'] == 0, version + ' successful probe build ' + target)
            bound(item)
            artifact_index['instrumented-probe-' + target] = index(item['path'], 'local probe; never copied')
        save(e / 'artifact-hash-index.json', artifact_index)
        for target in ('native', 'device'):
            directory = base / (target + '-run' + version)
            copy(directory / 'summary.json', e / target / 'summary.json')
            for path in sorted(directory.glob('*-capture.json')):
                index(path, 'full raw capture/metadata stays local; version' + version)
            for pattern in ('*-output-identity.json', '*-identity-command.json'):
                for path in sorted(directory.glob(pattern)):
                    copy(path, e / target / path.name)

    copy(OLD / 'inspection-export-symbols-cold-stage01.json', evidence / 'stage01/bindings/export-symbols.json')
    copy(NEW / 'inspection-export-symbols02.json', evidence / 'stage02/bindings/export-symbols.json')
    copy(OLD / 'probe-changes-cold-stage01.patch', research / 'stage01/probe-changes-cold-stage01.patch')
    copy(NEW / 'lifecycle-only-normalized01-to02.patch', research / 'history/lifecycle-only-normalized01-to02.patch')
    history = {}
    for path in sorted((NEW / 'history').iterdir()):
        if path.is_file():
            check(path.read_bytes() == (OLD / path.name).read_bytes(), 'preserved01 history matches original ' + path.name)
            history[path.name] = {'source': ident(path), 'same_archive_bytes': 'stage01/' + path.name}
    save(research / 'history/binding.json', history)

    # Failed01 costs remain wholly uninterpreted. Preserve only wrapper/policy facts.
    copy(OLD / 'failure-details01/result.json', evidence / 'stage01/failure-details/result.json')
    index(OLD / 'failure-details01/metadata.json', 'failed child139 metadata; hash only, never parsed/interpreted')
    for name in ('root-native-admission01.json', 'execution-source-delivery01.json',
                 'failure-core-policy01.json', 'failure-core-handler01.json', 'failure-core-handler02.json'):
        copy(OLD / name, evidence / 'stage01/bindings' / name)
    for name in ('diagnose_failed_process01.py', 'read_failure_core_policy01.py', 'read_failure_core_handler01.py'):
        copy(OLD / name, research / 'stage01/failure-source' / name)
    for path in sorted((OLD / 'core-inventory01').iterdir()):
        if path.is_file():
            destination = research if path.suffix == '.py' else evidence
            copy(path, destination / 'stage01/core-inventory' / path.name)
    rejection = load(OLD / 'core-inventory01/fallback-metadata03-auto-review-rejection.json')
    check(rejection['bypass_attempted'] is False and 'Rejected before process creation' in rejection['outcome'],
          'broader fallback rejection retained; no scan executed or bypassed')
    save(evidence / 'stage01/failure-scope.json', {
        'original_run_status': failed['status'], 'original_error': failed['error'],
        'separate_child_status': failure_detail['child_status'], 'complete_output_bytes': failure_detail['returned_bytes'],
        'failed_stage_costs_parsed_or_interpreted': False, 'cost_claims': False,
        'root_cause_confirmed': False, 'late_teardown_hypothesis_only': True,
        'core_inventory_scope': 'Configured handler paths only; absent configured directories do not prove absence elsewhere.',
        'broader_fallback': 'Automatic review rejected before execution; retained without a new scan.',
        'deleted_anything': False})

    # Fresh02: all128 rows, all five stage delta fields, exact identity/lifecycle.
    for target in ('native', 'device'):
        directory = NEW / (target + '-run02')
        summary = load(directory / 'summary.json')
        check(summary['all_partner_identity_pass'] and len(summary['captures']) == 4,
              target + ' all four fresh02 captures completed')
        for composition in ('full26', 'fft27'):
            command = load(directory / (composition + '-identity-command.json'))
            gate = load(directory / (composition + '-output-identity.json'))
            check(command['returncode'] == 0 and gate['pass'] and all(gate['checks'].values()),
                  target + '/' + composition + ' validator exit0 AND every JSON check')
            bound(command['validator']); bound(command['gate'])
            for role in ('uninstrumented', 'instrumented'):
                key = composition + '-' + role
                process = summary['captures'][key]
                bound(process['record'])
                capture_path = directory / (key + '-capture.json')
                capture = load(capture_path)
                check(process['returncode'] == 0 and capture['output_bytes'] == 131072
                      and process.get('returned_bytes', 131072) == 131072,
                      target + '/' + key + ' process exit0/full bytes')
                meta = capture['metadata']
                check(len(meta['callbacks']) == len(meta['cpu_boundaries']) == 128, target + '/' + key + ' all128 callbacks')
                check(all(list(row[2:]) == list(cpu) for row, cpu in zip(meta['callbacks'], meta['cpu_boundaries'])),
                      target + '/' + key + ' endpoint arrays agree')
                own = {k: v for k, v in capture.items() if k != 'metadata'}
                own['process'] = process
                own['metadata_contract'] = {k: v for k, v in meta.items()
                    if k not in ('callbacks', 'cpu_boundaries', 'cold_stage02')}
                data = {'source': ident(capture_path), 'own_identity': own,
                    'outer_columns': ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after']}
                if role == 'uninstrumented':
                    data['all128_outer_rows'] = meta['callbacks']
                else:
                    stage = meta['cold_stage02']
                    initial, snapshots, terminal = stage['initial'], stage['after_each_callback'], stage['released']
                    state_keys = sorted(k for k in initial if k != 'stages')
                    check(len(snapshots) == 128 and stage['release_ack'] == 1
                          and stage['released_before_mpc_close'] is True, target + '/' + key + ' explicit release acknowledged')
                    check(terminal['stages'] == snapshots[-1]['stages'], target + '/' + key + ' terminal stage POD unchanged')
                    check(terminal['owner_allocations'] == terminal['owner_releases'] == terminal['terminal_read'] == 1
                          and terminal['owner_live'] == terminal['dropped'] == terminal['invalid']
                          == terminal['owner_allocation_failures'] == terminal['lifecycle_errors'] == 0,
                          target + '/' + key + ' terminal lifecycle exact')
                    rows, previous = [], initial['stages']
                    for number, snap in enumerate(snapshots):
                        check(snap['owner_allocations'] == snap['owner_live'] == 1 and snap['owner_releases']
                              == snap['owner_allocation_failures'] == snap['lifecycle_errors']
                              == snap['terminal_read'] == snap['dropped'] == snap['invalid'] == 0,
                              target + '/' + key + ' live owner/queue callback' + str(number))
                        delta = [[value - old for value, old in zip(now, before)]
                                 for now, before in zip(snap['stages'], previous)]
                        check(len(delta) == 6 and all(len(row) == 5 and all(isinstance(v, int) and v >= 0 for v in row)
                                                     for row in delta), target + '/' + key + ' complete five-field delta' + str(number))
                        rows.append({'callback': number, 'outer': meta['callbacks'][number],
                                     'stage_delta': delta, 'snapshot_state': [snap[k] for k in state_keys]})
                        previous = snap['stages']
                    data.update(stage_names=stage['stage_names'], stage_delta_columns=stage['stage_columns'],
                        stage_delta_rule='Current cumulative snapshot minus immediately previous snapshot, including all five fields.',
                        snapshot_state_columns=state_keys, initial=initial, terminal=terminal,
                        release_ack=stage['release_ack'], released_before_mpc_close=stage['released_before_mpc_close'],
                        all128_stage_delta_rows=rows)
                save(evidence / 'stage02' / target / (key + '-scalar-record.json'), data, compact=True)

    copy(NEW / 'root-device-cost-read-admission02.json', evidence / 'stage02/root-cost-read-admission.json')
    observation = load(NEW / 'stage-cost-observation02.json')
    check(observation['admission'] == admission and observation['production_cpu_admission'] is False,
          'existing stage observation bound to root admission')
    for composition, value in observation['compositions'].items():
        bound(value['capture'])
        check(len(value['all_128_rows']) == 128, composition + ' existing all128 stage observations retained')
    save(evidence / 'stage02/stage-cost-observation02.json', observation, compact=True)

    # Resolve unchanged public recipe dependencies by durable archive path/hash.
    reused = []
    for name in ('research/fft-pitch-runs/tested-source-map.json',
                 'research/fft-pitch-runs/reused-durable-source.json',
                 'research/fft-pitch-runs/recipes/compare_fft_pitch27.py',
                 'research/fft-pitch-runs/recipes/alternative_telemetry_probe.cpp',
                 'research/fft-pitch-runs/recipes/build_telemetry_probe27.py',
                 'evidence/fft-pitch-runs/bindings/probe-build27.json',
                 'research/rolling-startup/recipes/rolling100_arm_functional.py',
                 'research/rolling-startup/sdk-source-binding.json'):
        reused.append({'archive': name, 'sha256': sha256(repo / name), 'purpose': 'existing public unchanged dependency'})
    save(research / 'reused-durable-source.json', reused)
    save(evidence / 'local-retained-record-index.json', {'records': LOCAL,
        'raw_metadata_remains_local': True, 'failed01_raw_metadata_never_parsed': True,
        'nothing_deleted': True, 'libraries_probes_audio_caches_environments_not_copied': True}, compact=True)
    save(evidence / 'copy-provenance.json', COPIES, compact=True)
    save(evidence / 'summary.json', {
        'schema': 'voxshift-cold-stage-profiling-archive-v1', 'shared_pin': PIN,
        'source_commit': SOURCE_COMMIT, 'stage01': 'Failed retained SshError; separate child139 after full output and metadata; no stage-cost interpretation.',
        'stage02': 'Four native and four device partner processes exit0; own-composition byte equality, controls, clocks, queues and explicit owner lifecycle gates pass.',
        'source_review_checks': 49, 'artifact_native_review_checks': 117,
        'all_stage_delta_fields_retained': 5, 'instrumented_rows_each': 128, 'instrumented_records': 4,
        'device_stage_observation': 'stage02/stage-cost-observation02.json',
        'original_A55_callback11_condition_replicated': False,
        'reason': 'Later02 device work observed cores6/7; it does not replicate the original A55 cold-callback11 condition.',
        'stages_are_nested': True, 'diagnostic_overhead_included': True,
        'exclusive_subtraction_or_overhead_correction': False,
        'production_deadline_or_zero_queued_latency_admission': False,
        'failed01_timing_pooled_or_interpreted': False, 'root_cause_confirmed': False,
        'all_shared_profile_source_upstream_unchanged': True, 'nothing_deleted': True})
    save(research / 'README.md', '''# Cold-stage profiling diagnostics

This archive retains failed01 and fresh02 separately. Shared clocks, queues and
Session implementation stay at published DSP Lab pin `''' + PIN + '''`.
Local source adds timing labels/hooks, a POD ABI, lifecycle control and gates.

The failed01 run reported SshError; a separate wrapper returned child139 after
complete output/metadata. Its stage costs remain local, indexed and uninterpreted.
The configured core-handler locations were absent. A broader fallback scan was
rejected by automatic review before execution; no broad scan or deletion followed.

Fresh02 uses explicit Session ownership and release before DSO close. All four
native and all four device partner processes exited0 and passed exact own-partner
output/control/clock/queue/lifecycle gates. All128 stage delta rows, all five fields,
identities, lifecycle observations and gates survive in the scalar evidence.
These are nested diagnostic costs with overhead, without exclusive subtraction.
The later core6/7 observations do not replicate the original A55 callback11 case.
No production CPU, callback deadline, zero-latency or sonic admission is claimed.

[Evidence](../../evidence/cold-stage-profiling/summary.json) ·
[Source map](tested-source-map.json) · [Reconstruction](SOURCE_RECONSTRUCTION.md)

Original recipe absolute paths and source-only/pending labels are retained as
historical provenance; completed execution receipts are separate. No raw PCM,
library, probe binary, cache, environment, original14 copy or shared header is
vendored. Full raw metadata stays local under exact hashes. No archive action
builds, captures, changes a device or removes files.
''')
    save(research / 'SOURCE_RECONSTRUCTION.md', '''# Exact source reconstruction

Use only VoxShift commit `''' + SOURCE_COMMIT + '''` as the exact original14
anchor. The source map binds all14 hashes to both uninstrumented studies. No
claim is made that all14 equal an earlier parent revision; optional backend3
source preparation changed policy/renderer headers before these diagnostics.

In a fresh owned workspace, extract the listed original14 files from that commit.
For instrumented01 or02, apply its archived reverse-instrumentation patch in
reverse with the standard `patch -R -p1` command inside that src directory. Add
the matching local ABI header, compositions, plugin metadata and export map.
The archive adapter checks the exact forward diff against each retained reverse
patch in memory, and binds the resulting source map. It writes no source copies.

Obtain shared headers from immutable DSP Lab `''' + PIN + '''`; verify the
recorded hashes rather than copying an implementation into this repository.
The original SDK/build/probe/plan/execute/validator recipes retain their exact
historical paths. Recreate their owned workspace layout deliberately before
any future execution, and obtain a new authorized hardware window separately.
Core-inventory scripts are historical source only; archiving never executes them.
''')

    allowed = {'.py', '.cpp', '.hpp', '.json', '.md', '.txt', '.patch', '.log', '.d', '.map', ''}
    scanned = []
    for directory in (research, evidence):
        for path in sorted(directory.rglob('*')):
            if not path.is_file():
                continue
            check(not path.is_symlink() and path.suffix in allowed, 'allowed archive text ' + str(path))
            text = path.read_text()
            check('\0' not in text, 'no binary archive payload ' + str(path))
            check(path.suffix != '.hpp' or path.name in ('cold_stage01_abi.hpp', 'cold_stage02_abi.hpp'),
                  'only local POD ABI headers archived ' + path.name)
            if path.suffix == '.json':
                json.loads(text)
            if path.suffix == '.py':
                ast.parse(text)
            scanned.append(str(path.relative_to(repo)))
    save(evidence / 'archive-validation.json', {'passed': True, 'checks': len(CHECKS),
        'files_scanned': scanned, 'source14_reconstructed_in_memory': True,
        'shared_headers_not_copied': True, 'failed01_costs_not_parsed': True,
        'all02_native_device_identity_lifecycle_gates_retained': True,
        'only_two_new_archive_directories_written': True, 'archive_builder_does_not_execute_recipes': True})
    for directory in (research, evidence):
        files = {str(path.relative_to(directory)): {'sha256': sha256(path), 'bytes': path.stat().st_size}
                 for path in sorted(directory.rglob('*')) if path.is_file()}
        save(directory / 'manifest.json', {'excludes_only': 'manifest.json', 'files': files})
        check(all(sha256(directory / name) == item['sha256'] for name, item in files.items()),
              'completed manifest exact ' + str(directory))
    print(json.dumps({'research': str(research), 'evidence': str(evidence), 'checks': len(CHECKS),
        'nothing_deleted': True, 'failed01_costs_interpreted': False, 'stage02_instrumented_records': 4}))


if __name__ == '__main__':
    main()
