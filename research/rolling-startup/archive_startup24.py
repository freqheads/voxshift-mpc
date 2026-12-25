"""One-shot source-only archive of the two completed startup24 experiments.

Reads explicitly named source/JSON/log records; writes only the two new archive
directories. Does not import experiment drivers, execute DSP, invoke Git, build,
time callbacks, contact devices, or delete artifacts. Historical absolute paths
in frozen recipes are provenance, not permission to rerun them.
"""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import re
import shlex
import sys
from dsp_lab.provenance import sha256, write_json

OUT = Path('/private/tmp/voxshift-pitch-band-alternatives')
ROOT = Path('/private/tmp/voxshift-rolling-startup')
RESEARCH = ROOT / 'research/rolling-startup'
EVIDENCE = ROOT / 'evidence/rolling-startup'
PIN = '279796c2c4cf8f6195e7198a7105fdbc92a2ae02'
COPIED = []
CHECKS = []


def check(ok, message):
    if not ok:
        raise AssertionError(message)
    CHECKS.append(message)


def load(path):
    return json.loads(Path(path).read_text())


def save(path, value):
    path = Path(path)
    check(path.is_relative_to(RESEARCH) or path.is_relative_to(EVIDENCE), 'archive write is scoped: ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, str):
        path.write_text(value)
    else:
        write_json(path, value)


def identity(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def copy(source, destination, expected=None):
    source = Path(source)
    data = source.read_bytes()
    data.decode('utf-8')
    check(b'\x00' not in data, 'copied text contains no NUL: ' + source.name)
    digest = hashlib.sha256(data).hexdigest()
    if expected is not None:
        check(digest == expected, 'source binding matches: ' + source.name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    check(destination.is_relative_to(RESEARCH) or destination.is_relative_to(EVIDENCE), 'copy is scoped: ' + str(destination))
    destination.write_bytes(data)
    COPIED.append({'original': str(source), 'archive': str(destination.relative_to(ROOT)), 'sha256': digest, 'bytes': len(data)})


def compact_numeric(value):
    result = {k: v for k, v in value.items() if k != 'local10ms'}
    local = value['local10ms']
    result['local10ms'] = {k: v for k, v in local.items() if k != 'supports'}
    result['local10ms']['support_count'] = len(local['supports'])
    result['local10ms']['full_support_rows'] = 'Retained in the indexed original quality JSON; not copied as bulk arrays.'
    return result


def compact_spectral(value):
    omit = {'candidate_band_db', 'raw_band_delta_db', 'inactive_ceiling_db', 'inactive_margin_db',
            'active_window', 'scored_active_cells', 'scored_inactive_cells'}
    return {k: v for k, v in value.items() if k not in omit}


def source_patch(reference, candidate):
    chunks = []
    changed = []
    for name in sorted(reference):
        before = reference[name].read_text().splitlines(keepends=True)
        after = candidate[name].read_text().splitlines(keepends=True)
        if before == after:
            continue
        changed.append(name)
        patch = list(difflib.unified_diff(before, after, fromfile='a/src/' + name, tofile='b/src/' + name))
        # Apply the generated hunk payload in memory; no scratch source mutations.
        rebuilt = []
        pos = 0
        index = 2
        while index < len(patch):
            match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', patch[index])
            check(bool(match), 'patch hunk parses: ' + name)
            start = int(match[1]) - 1
            rebuilt.extend(before[pos:start])
            pos = start
            index += 1
            while index < len(patch) and not patch[index].startswith('@@ '):
                line = patch[index]
                if line.startswith((' ', '-')):
                    check(before[pos] == line[1:], 'patch old context matches: ' + name)
                    pos += 1
                if line.startswith((' ', '+')):
                    rebuilt.append(line[1:])
                index += 1
        rebuilt.extend(before[pos:])
        check(rebuilt == after, 'patch reconstructs exact candidate bytes: ' + name)
        chunks.extend(patch)
    return ''.join(chunks), changed


def main():
    refresh = sys.argv[1:] == ['--refresh']
    check(not sys.argv[1:] or refresh, 'only the explicit own-archive refresh option is accepted')
    if refresh:
        for folder in (RESEARCH, EVIDENCE):
            manifest = load(folder / 'manifest.json')
            for name, row in manifest['files'].items():
                if folder == RESEARCH and name == Path(__file__).name:
                    continue  # This archive-only builder may be revised before refresh.
                check(sha256(folder / name) == row['sha256'], 'pre-refresh own archive exact: ' + str(folder / name))
    else:
        # This file is the only permitted preexisting member of the new research dir.
        check(set(RESEARCH.iterdir()) == {Path(__file__)}, 'research archive starts with builder only')
    EVIDENCE.mkdir(parents=True, exist_ok=refresh)
    plans = {study: load(OUT / ('device-plan24-' + study + '.json')) for study in ('simple', 'full')}
    builds = {study: load(OUT / ('build24-' + study + '.json')) for study in plans}
    for study, plan in plans.items():
        check(plan['package']['source_commit'] == PIN, study + ' immutable shared pin')
        for key in ('adapter', 'quality_adapter', 'probe_source', 'probe_recipe', 'build_receipt', 'quality_receipt', 'remote_adapter', 'parent_input_plan'):
            check(sha256(Path(plan[key]['path'])) == plan[key]['sha256'], study + ' bound input: ' + key)

    recipes = [
        'build_startup24.py', 'source_functional24.py', 'build_telemetry_probe24.py',
        'compare_software_alternative.py', 'compare_full_startup24.py', 'alternative_quality.py',
        'alternative_telemetry_probe.cpp', 'composition-definitions24-simple.json',
        'composition-definitions24-full.json', 'composition-definitions.json',
        'full-priority-driver-source.json', 'full-priority-driver.patch',
        'startup24-adapter-metadata.patch', 'README-startup24.md',
    ]
    for name in recipes:
        copy(OUT / name, RESEARCH / 'recipes' / name)
    preparation = load(OUT / 'startup24-source-preparation.json')
    for name, digest in preparation['scripts'].items():
        check(sha256(RESEARCH / 'recipes' / name) == digest, 'prepared script exact: ' + name)
    full_derivation = load(OUT / 'full-priority-driver-source.json')
    check(sha256(RESEARCH / 'recipes/compare_full_startup24.py') == full_derivation['derived']['sha256'], 'full driver exact')

    bindings = ['source-binding24.json', 'startup24-source-preparation.json', 'pin24-install-verification.json',
                'requirements-pin24-verification.txt', 'probe-build24.json', 'telemetry-probe-source24.json',
                'build24-simple.json', 'build24-full.json', 'source-functional24-simple.json',
                'source-functional24-full.json', 'device-plan24-simple.json', 'device-plan24-full.json',
                'quiet-startup24-001.json', 'resume-startup24-001.json', 'quiet-startup24-002.json',
                'resume-startup24-002.json', 'device24-simple001.log', 'device24-full001.log', 'pin24-install.log']
    for name in bindings:
        copy(OUT / name, EVIDENCE / 'bindings' / name)
    for study in plans:
        for label in ('reference', 'candidate'):
            log = OUT / (study + '-' + label + '-build24.log')
            copy(log, EVIDENCE / 'bindings' / log.name, builds[study]['projects'][label]['build_log']['sha256'])

    # Preserve the exact safe quality functions, never historical module top levels.
    quality_fragments = {}
    for source, binding in plans['simple']['quality_source_binding'].items():
        source = Path(source)
        check(sha256(source) == binding['sha256'], 'quality source file exact: ' + source.name)
        if 'functions' not in binding:
            copy(source, RESEARCH / 'quality-source' / source.name, binding['sha256'])
            continue
        text = source.read_text()
        nodes = {node.name: node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}
        records = {}
        for name, digest in binding['functions'].items():
            node = nodes[name]
            check(not node.decorator_list, 'quality function has no decorators: ' + name)
            segment = ast.get_source_segment(text, node)
            check(hashlib.sha256(segment.encode()).hexdigest() == digest, 'quality function text exact: ' + name)
            filename = source.parent.name + '-' + name + '.py'
            save(RESEARCH / 'quality-source' / filename, segment)
            records[name] = {'sha256': digest, 'archive': 'quality-source/' + filename,
                             'original_start_line': node.lineno, 'original_end_line': node.end_lineno}
        quality_fragments[str(source)] = {'source_sha256': binding['sha256'], 'functions': records,
                                          'module_top_level_not_copied_or_executed': True}
    save(RESEARCH / 'quality-source/binding.json', quality_fragments)

    # The two studies used identical frozen files; compile definitions differ.
    mapping = {}
    source_paths = {}
    for label in ('reference', 'candidate'):
        source_paths[label] = {}
        for study in plans:
            project = builds[study]['projects'][label]
            source = Path(project['path']) / 'src'
            files = {p.name: sha256(p) for p in source.iterdir() if p.is_file()}
            check(len(files) == 14 and files == project['source_headers'], study + ' ' + label + ' frozen14 source exact')
            if study == 'simple':
                for name, digest in files.items():
                    copy(source / name, RESEARCH / 'tested-source' / label / 'src' / name, digest)
                    source_paths[label][name] = source / name
                copy(Path(project['path']) / 'plugin.json', RESEARCH / 'tested-source' / label / 'plugin.json')
            else:
                check(files == builds['simple']['projects'][label]['source_headers'], label + ' shared snapshot equal across simple/full')
                check(sha256(Path(project['path']) / 'plugin.json') == sha256(RESEARCH / 'tested-source' / label / 'plugin.json'), label + ' plugin manifest equal across studies')
            mapping[study + '-' + label] = {'original': str(source), 'archive': 'tested-source/' + label + '/src', 'files': files,
                                          'plugin_json_sha256': sha256(Path(project['path']) / 'plugin.json')}
    patch, changed = source_patch(source_paths['reference'], source_paths['candidate'])
    save(RESEARCH / 'tested-source/reference-to-candidate.patch', patch)
    save(RESEARCH / 'tested-source/binding.json', {'schema': 'voxshift-startup24-frozen-snapshot-map-v1', 'projects': mapping,
         'changed_files': changed, 'patch_verified_in_memory': True,
         'shared_blocks': {'immutable_pin': PIN, 'vendored_into_plugin_fallback': False, 'header_hashes': builds['simple']['shared_headers']}})

    probe_binding = load(OUT / 'source-functional24-simple.json')['probe']
    copy(Path(probe_binding['path']), RESEARCH / 'recipes/rolling110_gate_probe.cpp', probe_binding['sha256'])
    remote = plans['simple']['remote_adapter']
    copy(Path(remote['path']), RESEARCH / 'recipes/rolling100_arm_functional.py', remote['sha256'])
    source_binding = load(OUT / 'source-binding24.json')
    # SDK dependencies remain in their existing repository; bind them without a plugin fallback.
    sdk_bindings = {key: source_binding[key] for key in ('SDK_framework', 'SDK_host_include_in_probe')}
    for name, entry in sdk_bindings.items():
        check(sha256(Path(entry['path'])) == entry['sha256'], 'SDK dependency exact: ' + name)
    save(RESEARCH / 'sdk-source-binding.json', sdk_bindings)

    dependency_records = {}
    dependency_names = [f'{study}-{label}24-{target}.d' for study in plans for label in ('reference', 'candidate') for target in ('native', 'arm64')]
    dependency_names += [f'functional24-{study}-{label}.d' for study in plans for label in ('reference', 'candidate')]
    dependency_names += ['probe24-native.d', 'probe24-arm64.d']
    for name in dependency_names:
        file = OUT / name
        dependency_records[name] = identity(file)
        # These text dependency receipts are small enough to preserve exactly.
        copy(file, EVIDENCE / 'bindings/dependencies' / name)
    save(EVIDENCE / 'dependency-receipts.json', dependency_records)

    combined = {'schema': 'voxshift-startup24-archive-summary-v1', 'shared_pin': PIN,
                'studies_are_separate_quiet_windows': True, 'studies': {},
                'qualification': 'Both candidates failed absolute cold callback admission; no default promotion, universal readiness, installed-host underrun, listening, or all20 timing claim.',
                'pin_ci': 'Pin24 macOS CI failed in tests/test_adaptive_runtime.py. The coordinator diagnosed mixed hardcoded Command Line Tools libc++ and Xcode26.6 SDK headers, not a startup-kernel failure; a locally passing harness correction remains unpublished dev25 source and still needs fresh CI. This archive does not certify shared cross-platform CI.',
                'archive_operations': 'Read/hash/parse/copy retained text only. No DSP, build, callback timing, device, network, Git or deletion.'}
    commands = {'schema': 'voxshift-startup24-command-record-v1', 'exact_build_and_process_argv': {},
                'outer_invocations_are_reconstructions': True,
                'replay_requires_explicit_new_authorization_and_fresh_paths': True}
    retained = {'schema': 'voxshift-startup24-local-retention-index-v1', 'nothing_deleted': True, 'runs': {}}
    all_misses = []
    for study, plan in plans.items():
        run = OUT / ('device24-' + study + '001')
        summary = load(run / 'summary.json')
        audit = load(run / 'audit/audit-result.json')
        check(sha256(run / 'summary.json') == audit['summary']['sha256'], study + ' audited summary exact')
        check(sha256(Path(audit['plan']['path'])) == audit['plan']['sha256'], study + ' audited plan exact')
        check(audit['passed'] and audit['mismatches'] == [], study + ' independent audit passed without mismatch')
        timed = list(summary['pairs'])
        untimed = summary['prospective_early_stop']['remaining_cases_not_timed']
        case_ids = [case['id'] for case in plan['cases']]
        order = plan.get('timing_case_order', case_ids)
        check(len(case_ids) == 20 and len(set(case_ids)) == 20, study + ' exactly20 declared cases')
        check(timed == order[:len(timed)] and untimed == order[len(timed):], study + ' prospective timed/untimed order preserved')
        check(list(summary['preflights']) == case_ids, study + ' preflights original order')
        check(timed == audit['timed_cases'] and untimed == audit['untimed_cases'], study + ' audit coverage exact')
        check(all(summary['pairs'][case]['pair_count'] == 6 for case in timed), study + ' six completed pairs per timed case')
        prefix = EVIDENCE / study
        copy(run / 'audit/audit-result.json', prefix / 'audit-result.json')
        copy(run / 'audit/audit_raw.py', RESEARCH / 'audit-source' / (study + '-audit_raw.py'), audit['audit_source_sha256'])
        copy(run / 'audit/file-index.json', prefix / 'audit-file-index.json', audit['raw_file_index']['sha256'])
        raw_index = load(run / 'audit/file-index.json')
        for name, entry in raw_index.items():
            file = run / name
            check(sha256(file) == entry['sha256'] and file.stat().st_size == entry['bytes'], study + ' indexed local record exact: ' + name)
        retained['runs'][study] = {'root': str(run), 'audit_indexed_records': len(raw_index),
                                  'files': {str(file.relative_to(run)): identity(file) for file in sorted(run.rglob('*')) if file.is_file()},
                                  'raw_callbacks_and_full_quality_arrays_remain_local': True}
        preflights = summary['preflights']
        check(len(preflights) == 20 and all(set(value) == {'reference', 'pin17-reference', 'candidate'} for value in preflights.values()), study + ' all60 own preflights present')
        quality = summary['numerical_quality']
        check(quality['pass'] and quality['actual_cases'] == 20 and quality['pin17_pin24_exact_pass'], study + ' all20 numeric spectral bridge gates pass')
        save(prefix / 'preflight-identities-and-pitch.json', {'preflights': preflights, 'observer_calibration': summary['observer_calibration'],
             'all_untimed_output_pitch_gates_pass': summary['all_untimed_output_pitch_gates_pass'],
             'numeric_quality_summary': quality, 'raw_identity_verification': 'Independent audit verifies all timed OWN records against each own preflight; generated audio was discarded and is not independently rehashed here.'})
        quality_compact = {}
        for case in case_ids:
            file = Path(quality['cases'][case]['path'])
            report = load(file)
            check(sha256(file) == quality['cases'][case]['sha256'], study + ' quality binding exact: ' + case)
            quality_compact[case] = {'source': identity(file), 'pass': report['pass'],
                'exact_complete_output': report['exact_complete_output'], 'numeric': compact_numeric(report['numeric']),
                'spectral': compact_spectral(report['spectral']), 'limits': report['limits']}
        calibration = load(run / 'numerical-quality/calibration.json')
        spectral_calibration = load(Path(calibration['spectral']['path']))
        spectral_calibration = dict(spectral_calibration)
        spectral_calibration['source'] = identity(Path(calibration['spectral']['path']))
        spectral_calibration['controls'] = [
            {**{key: value for key, value in row.items() if key not in ('context', 'report')},
             'report': compact_spectral(row['report']),
             'context': {**{key: row['context'][key] for key in ('nperseg', 'hop', 'edges_hz', 'power_floor', 'stft_window', 'boundary', 'padded', 'stft_total_windows')},
                         'complete_window_count': len(row['context']['complete_windows']),
                         'full_context': 'Retained in the indexed original calibration JSON.'}}
            for row in spectral_calibration['controls']]
        save(prefix / 'quality-compact.json', {'cases': quality_compact,
            'numeric_calibration': [{'control': x['control'], 'expected_pass': x['expected_pass'], 'observed_pass': x['observed_pass'], 'correct_outcome': x['correct_outcome']} for x in calibration['numeric_controls']],
            'spectral_calibration': spectral_calibration,
            'bulk_rows': 'Full local10ms supports and complete band arrays retained locally and hash-indexed; compact report retains gates and worst band cells.'})

        identity_rows = []
        excerpts = []
        miss_by_file = {}
        for miss in audit['misses']:
            miss_by_file.setdefault(miss['raw_file'], set()).update(range(max(0, miss['absolute_callback_index_0'] - 2), miss['absolute_callback_index_0'] + 3))
            other = miss['case_id'] + '-pair' + str(miss['pair_index']) + ('-reference.json' if miss['label'] == 'candidate' else '-candidate.json')
            miss_by_file.setdefault(other, set()).update(range(max(0, miss['absolute_callback_index_0'] - 2), miss['absolute_callback_index_0'] + 3))
        timed_files = []
        for file in sorted(run.glob('*-pair*-*.json')):
            raw = load(file)
            metadata = raw['metadata']
            rows = metadata['callbacks']
            check(len(rows) == plan['warmup'] + plan['iterations'], study + ' complete cold+measured stream: ' + file.name)
            check(all(len(row) == 4 for row in rows), study + ' four callback columns: ' + file.name)
            timed_files.append(file)
            identity_rows.append({'file': identity(file), 'argv': raw['argv'], 'own': raw['own']})
            if file.name in miss_by_file:
                excerpts.append({'file': identity(file), 'own': raw['own'], 'argv': raw['argv'],
                    'columns': ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after'],
                    'rows': [{'absolute_callback_index_0': index, 'sample_start_0': index * plan['block'],
                              'cohort': 'cold_warmup' if index < plan['warmup'] else 'measured', 'values': rows[index]}
                             for index in sorted(miss_by_file[file.name])]})
        check(len(timed_files) == audit['timed_files'] == len(timed) * 12, study + ' actual timed file count')
        save(prefix / 'timed-identities.json', identity_rows)
        save(prefix / 'miss-excerpts.json', {'deadline_seconds': plan['deadline_seconds'], 'misses': audit['misses'], 'neighbor_and_same_index_paired_rows': excerpts,
             'row_policy': 'Every observed miss retained; nearby and same-index opposite-side rows are explanatory excerpts, never replacements for the complete retained streams.',
             'cpu_limit': audit['limits'][2:5]})
        save(prefix / 'per-case-callbacks.json', {'comparisons': summary['comparisons'], 'six_pair_statistics': summary['pairs']})
        function = load(OUT / ('source-functional24-' + study + '.json'))
        result = {key: summary[key] for key in ('schema', 'status', 'scope', 'all_declared_cases_timed',
                   'deadline_count_no_increase_observed_among_timed_cases', 'deadline_count_no_increase_observed',
                   'comparative_no_increase_observed', 'absolute_headroom_pass', 'prospective_early_stop',
                   'quiet_window', 'started_unix', 'ended_unix', 'temporary_cleanup')}
        result.update({'source_summary': identity(run / 'summary.json'), 'plan': identity(OUT / ('device-plan24-' + study + '.json')),
            'timed_cases': timed, 'not_timed_cases': untimed, 'preflight_cases': case_ids,
            'preflight_files': audit['untimed_preflight_files'], 'timed_files': audit['timed_files'],
            'timed_callback_rows_both_sides': audit['all_raw_callback_rows_included'],
            'global_statistics_descriptive_this_window_only': audit['global_statistics'],
            'audit': {'source': identity(run / 'audit/audit-result.json'), 'passed': audit['passed'], 'checks': audit['checks'], 'mismatches': audit['mismatches']},
            'source_functional_passed': function['passed'], 'source_functional_complete_cross_output_exact': function['comparison']['equal'],
            'preflight_exact_complete_output_cases': sum(x['exact_complete_output'] for x in quality_compact.values()),
            'preflight_numeric_spectral_pass_cases': sum(x['pass'] for x in quality_compact.values()),
            'policy': plan['policy'], 'device': summary['device'], 'misses': audit['misses'],
            'clock_and_FP_limit': audit['limits']})
        combined['studies'][study] = result
        save(prefix / 'summary.json', result)
        all_misses.extend([dict(study=study, **miss) for miss in audit['misses']])
        exact_argv = {}
        for label in ('reference', 'candidate'):
            log = (OUT / (study + '-' + label + '-build24.log')).read_text()
            exact_argv[label] = [shlex.split(line.strip()[2:]) for line in log.splitlines() if line.strip().startswith('$ ')]
        commands['exact_build_and_process_argv'][study] = {'build_log_commands': exact_argv,
             'functional_builds': [x['build_argv'] for x in function['comparison']['variants']],
             'all_timed_process_argv_file': study + '/timed-identities.json',
             'probe_builds': load(OUT / 'probe-build24.json')['builds']}
        python = '/private/tmp/voxshift-startup-published24-env/bin/python'
        driver = plan['adapter']['path']
        commands.setdefault('reconstructed_outer_invocations', {})[study] = [
            [python, str(OUT / 'build_startup24.py'), '--composition', study],
            [python, str(OUT / 'source_functional24.py'), '--composition', study],
            [python, driver, 'plan', '--baseline', plan['libraries']['reference']['path'], '--candidate', plan['libraries']['candidate']['path'],
             '--pin17-reference', plan['libraries']['pin17-reference']['path'], '--probe', plan['probe']['path'],
             '--build-receipt', plan['build_receipt']['path'], '--quality-receipt', plan['quality_receipt']['path'],
             '--root', plan['source_root'], '--parent-input-plan', plan['parent_input_plan']['path'],
             '--remote-adapter', plan['remote_adapter']['path'], '--sdk-snapshot', plan['sdk_snapshot'], '--output', str(OUT / ('device-plan24-' + study + '.json'))],
            [python, driver, 'run', '--plan', str(OUT / ('device-plan24-' + study + '.json')), '--target', 'device',
             '--quiet-window', summary['quiet_window'], '--output', str(run)],
        ]
    save(EVIDENCE / 'summary.json', combined)
    save(EVIDENCE / 'commands.json', commands)
    save(EVIDENCE / 'all-misses.json', all_misses)
    save(EVIDENCE / 'local-retained-records.json', retained)

    candidates = [OUT / f'projects24/{study}/{label}/build' for study in plans for label in ('reference', 'candidate')]
    candidates += [OUT / ('zig24-' + name + '-' + side) for name in ('simple', 'full', 'probe') for side in ('global', 'local')]
    cleanup = []
    for directory in candidates:
        files = [p for p in directory.rglob('*') if p.is_file()] if directory.exists() else []
        cleanup.append({'path': str(directory), 'exists': directory.is_dir(), 'regular_files': len(files),
                        'logical_bytes': sum(p.stat().st_size for p in files), 'removed': False})
    save(EVIDENCE / 'cleanup-candidates.json', {'schema': 'voxshift-startup24-owned-cleanup-candidates-v1', 'directories': cleanup,
         'status': 'Report only. Nothing deleted. Owner must confirm no active dependency before a separate authorized cleanup.',
         'preserved': 'Exact source14 snapshots per role, compiler definitions, build/source/probe receipts, command logs, named quality source fragments, raw record indexes and failure excerpts.',
         'dependency_limit': 'Frozen plans/drivers name built libraries and probe binaries. Removing build outputs prevents immediate replay until rebuilt; retained source/recipes do not themselves authorize cleanup or rerunning device measurements.',
         'not_candidates': ['published24 environment', 'all raw device evidence', 'current bounded-magnitude-proposal', 'Git stores/worktrees', 'original references', 'shared toolchains', 'probe24 binary files (directory report only)']})

    simple = combined['studies']['simple']
    full = combined['studies']['full']
    save(RESEARCH / 'README.md', '''# Startup24 frozen research recipes

This source-only archive preserves the executed simple24 and full24 startup
experiments. Both failed the declared absolute cold callback gate. It contains
no promotion or readiness claim.

The immutable shared DSP Lab pin is `279796c2c4cf8f6195e7198a7105fdbc92a2ae02`
(`1.2.0.dev24`). Shared mechanisms remain supplied by that package; header hashes
are bound in the build receipts and source map, without a plugin-local fallback.
Pin24 macOS CI failed in `tests/test_adaptive_runtime.py`. The coordinator
diagnosed mixed hardcoded Command Line Tools libc++ and Xcode 26.6 SDK headers,
rather than a startup-kernel failure. A locally passing harness correction
remains unpublished dev25 source and still needs fresh CI. The recorded local
runs do not certify that CI.

[Evidence and scope](../../evidence/rolling-startup/REPORT.md),
[commands](../../evidence/rolling-startup/commands.json),
[frozen project map](tested-source/binding.json), and
[reference-to-candidate patch](tested-source/reference-to-candidate.patch)
describe the actual artifacts. Simple and full used the same 14 source files
per role, verified against all four build snapshots; their definitions differ.
The patch reconstructs the exact candidate from the archived reference in
memory. The manifests hash every archive file other than themselves.

`recipes/` contains the unchanged executed build, functional, callback and
quality drivers, telemetry probe, routing probe and compile definitions.
Their historical absolute paths are deliberately preserved. Preparation
receipts with “unexecuted” or “pending” statuses describe their original stage;
the later bound build/run/audit receipts establish what actually ran.

`quality-source/` retains only the ten named AST function texts consumed by
the quality adapter plus the unchanged safe policy. Entire historical worker
modules, top-level code and private cohorts are not copied or executed. Its
binding records original file/function hashes and source lines. Reproduction
requires staging those fragments at the source paths expected by the frozen
adapter, or an explicitly versioned relocation with new provenance; the
archived driver must not silently be edited and represented as the old run.

`sdk-source-binding.json` binds the existing SDK/host source dependencies.
Obtain them from the original repository and verify these exact hashes when
rebuilding; this archive does not bundle SDK builds or environments. Outer
shell invocations are reconstructed from plans and argument parsers and are
explicitly labeled. Compiler and device-process argv are retained exactly in
logs/receipts and the compact identity index. Use fresh paths for any future
authorized run; the original output paths are immutable history.

Original 80 Hz high-pass / 10 kHz low-pass detection, 65–1000 Hz search,
confirmed estimated 110 Hz rendering gate, all 13 source controls and zero
audio output queue remain the design. These are source/fixture facts, not a
claim that 20 static synthetic diagnostics cover every control transition,
independent formant behavior, listening, or complete low-delay acceptance.
Callback execution time and added algorithmic delay are separate quantities.

No audio, binaries, caches, environments or private payloads are archived.
All raw JSON evidence and transient builds remain local. The exact owned
build/cache directories are listed as cleanup candidates only; this task
performs no deletion, build, render, timing, device, network or Git operation.
''')
    rows = []
    for name, value in combined['studies'].items():
        stats = value['global_statistics_descriptive_this_window_only']
        c = stats['candidate']['all_callbacks_including_cold']
        r = stats['reference']['all_callbacks_including_cold']
        rows.append(f"| {name}24 | {len(value['timed_cases'])}/20 | {len(value['not_timed_cases'])} | {value['timed_files']} + 60 | {c['callbacks']:,} | {c['wall']['misses_ge_deadline']} / {r['wall']['misses_ge_deadline']} | {c['wall']['max'] * 1000:.6f} | {value['audit']['checks']:,} / 0 |")
    report = '''# Startup24 callback evidence

Both candidates failed absolute cold callback admission and stopped by their
prospective case gate. All 20 untimed numerical/quiet-HF/applicable harmonic
quality cases, the exact old17-to-pin24 reference bridge, all 60 own preflights,
and the declared independent pitch checks passed before timing. No remaining
untimed case is admitted by those output checks.

| Study | Timed cases | Untimed cases | Timed + preflight records | Callbacks per side, cold included | Candidate / reference wall misses | Candidate wall max, ms | Audit checks / mismatches |
| --- | --- | --- | --- | --- | --- | --- | --- |
''' + '\n'.join(rows) + '''

The deadline is `128/44100 = 2.9024943310657597 ms`: actual SDK processing at
44.1 kHz and 128 frames, 242 cold/warmup plus 2048 measured callbacks per
process, six alternating AB/BA pairs per completed case. All callback rows,
including cold failures, remain in the independent audits and raw local files.
Untimed preflight rows have timing disabled and do not add deadline evidence.
Observed SDK callback durations do not count installed MPC app/audio underruns.

Simple24 stopped after `rich-110.5-p-12` with 7 timed and 13 untimed cases.
Candidate pair 0 callback 11 was 6.015218 ms wall / 5.978875 ms process CPU
(CPU 0→0); callback 12 was 5.814545 / 5.783459 ms (CPU 0→6). Reference had
zero misses in this window. The reference process reached CPU 6 by callback 6.
CPU 0 maps to Cortex-A55 and CPU 6 to Cortex-A76 in the retained cpuinfo. These
boundary samples do not establish migration timing, per-core frequency/load,
or a scheduling cause, and they justify no exclusion or revised threshold.

Full24 stopped after `rich-110.5-p+12` with 11 timed and 9 untimed cases.
Candidate pair 0 callback 11 was 3.045054 ms wall / 2.976458 ms CPU (CPU 0→6).
Three reference cold misses are also retained: callbacks 11/12 of
`rich-110.5-p-12` and callback 11 of `rich-110.5-p+12`. The candidate still
failed the absolute zero-miss gate. Zero measured-cohort misses per side
(86,016 callbacks for simple; 135,168 for full) does not erase cold failures.

The full candidate/plan prospectively prioritized `rich-110.5-p-12`,
`recovery110.5-p+12`, `recovery220-p-12`, `rich220-hf-robot-drive100`, then
the remaining original IDs once in original order. Its all60 preflights
retained original order. This is a different candidate in a separate quiet
window; do not pool the studies or attribute a cumulative speedup to them.
The exact remaining/timed IDs, all case/cohort wall and CPU statistics,
paired reductions and comparative gate failures are in each study's summary
and `per-case-callbacks.json`. Both comparative readiness and absolute
headroom outcomes remain false. Full's aggregate deadline-count comparison
among its timed cases alone passed; that narrower fact is not full admission.

Simple's 20/20 complete preflight outputs were byte-exact, and its native
functional source comparison was exact. Full passed 20/20 numerical gates
with 8/20 complete outputs byte-exact; its complete native source comparison
was nonexact. Both passed the unchanged source routing/lifecycle fixture.
These diagnostics are unfitted preservation checks under the recorded policy,
not independent formant accuracy, listening, automation or universal stability.
Static modes/controls only were measured; presets, per-callback automation and
Link changes were not part of this declared cohort. No backend execution
counters or exhaustive 61-case / worst-case bound is claimed.

Telemetry records wall/process CPU seconds and CPU before/after columns.
CPU sampling occurs outside the clocks. FP snapshots before load, after
prepare and after the loop all observed round-to-nearest and preserved caller
FPCR. They are outside callbacks. Existing SDK `ScopedDenormalsOff` sets FZ
bit 24 inside `internalProcess` and restores caller FPCR according to the bound
source; this is a source inference, not an internal FPCR measurement.

The published DSP Lab pin is `279796c2c4cf8f6195e7198a7105fdbc92a2ae02`
(`1.2.0.dev24`). Pin24 macOS CI failed in `tests/test_adaptive_runtime.py`.
The coordinator diagnosed mixed hardcoded Command Line Tools libc++ and Xcode
26.6 SDK headers, rather than a startup-kernel failure. A locally passing
harness correction remains unpublished dev25 source and still needs fresh CI.
This is a coordinator-reported diagnosis, not a CI rerun by the archivist.
Local installed-header/build/device evidence does not certify shared
cross-platform CI or promote that pin/defaults.

[Combined scalar summary](summary.json) · [all misses](all-misses.json) ·
[simple audit](simple/audit-result.json) · [full audit](full/audit-result.json) ·
[source and recipes](../../research/rolling-startup/README.md) ·
[commands](commands.json) · [local retention index](local-retained-records.json).

Small neighbor and same-index paired raw excerpts are in each study's
`miss-excerpts.json`; the complete raw streams, full numerical arrays and
recorded OWN output/control/FP identities remain at their indexed local paths.
Discarded synthetic audio cannot be independently rehashed now. Archived
hashes verify the retained records and their recorded output identities.
No audio, binaries, caches, environments or private payloads were copied.
[Cleanup candidates](cleanup-candidates.json) are a report only: nothing was
deleted, rebuilt, rendered, timed, merged, installed or deployed by this task.
'''
    save(EVIDENCE / 'REPORT.md', report)
    save(EVIDENCE / 'copy-provenance.json', COPIED)

    # Untracked-inclusive text/suffix/magic validation; no Git subprocess.
    permitted = {'.md', '.json', '.txt', '.py', '.cpp', '.h', '.patch', '.log', '.d'}
    inspected = []
    for folder in (RESEARCH, EVIDENCE):
        for file in sorted(folder.rglob('*')):
            if not file.is_file():
                continue
            check(not file.is_symlink(), 'archive has no symlink: ' + str(file.relative_to(folder)))
            check(file.suffix in permitted, 'source/text suffix: ' + str(file.relative_to(folder)))
            data = file.read_bytes()
            data.decode('utf-8')
            check(b'\x00' not in data, 'UTF8 text without NUL: ' + str(file.relative_to(folder)))
            check(not any(part in {'build', '__pycache__', '.git', '.venv', '.zig-cache'} for part in file.relative_to(folder).parts), 'no build/cache/environment component: ' + str(file.relative_to(folder)))
            if file.suffix == '.json':
                json.loads(data)
            if file.suffix == '.py':
                ast.parse(data)
            if file.suffix == '.md':
                for target in re.findall(r'\]\(([^)]+)\)', data.decode()):
                    if '://' not in target and not target.startswith('#'):
                        check((file.parent / target).exists(), 'archive Markdown link exists: ' + target)
            inspected.append(str(file.relative_to(ROOT)))
    save(EVIDENCE / 'archive-validation.json', {'schema': 'voxshift-startup24-archive-validation-v1', 'passed': True,
         'checks': len(CHECKS), 'check_messages': CHECKS,
         'files_scanned_before_validation_and_manifests': inspected,
         'no_audio_or_generated_binaries': 'All regular files including untracked scanned for allowed source/text suffixes, UTF8 decoding, NUL and excluded directory components.',
         'frozen_patch_verified_in_memory': True, 'source_files_per_role': 14,
         'all_four_executed_source_snapshots_exact': True, 'all_indexed_original_records_hash_verified': True,
         'original_experiment_drivers_not_executed': True, 'nothing_deleted': True})
    for folder in (RESEARCH, EVIDENCE):
        files = {str(file.relative_to(folder)): {'sha256': sha256(file), 'bytes': file.stat().st_size}
                 for file in sorted(folder.rglob('*')) if file.is_file() and file.name != 'manifest.json'}
        save(folder / 'manifest.json', {'schema': 'voxshift-startup24-text-archive-manifest-v1', 'excludes_only': 'manifest.json', 'files': files})
        check(all(sha256(folder / name) == row['sha256'] for name, row in files.items()), 'manifest hashes verify: ' + folder.name)
    print(json.dumps({'research': str(RESEARCH), 'evidence': str(EVIDENCE), 'checks': len(CHECKS),
          'research_files': len(list(RESEARCH.rglob('*'))), 'evidence_files': len(list(EVIDENCE.rglob('*'))),
          'simple_timed_cases': len(simple['timed_cases']), 'full_timed_cases': len(full['timed_cases']),
          'all_misses_retained': len(all_misses), 'nothing_deleted': True}))


if __name__ == '__main__':
    main()
