"""Source/text-only archive of the completed failed dev26 cache-span study.

No campaign imports, DSP/build/test/timing, Git/network/device operations,
recording manifests/payloads, private workers, live shared helper copies or
deletion. All writes are confined to these two new archive directories.
"""
from pathlib import Path
import ast
import copy as deepcopy_module
import difflib
import hashlib
import json
import re
import shlex
import sys

ROOT = Path('/private/tmp/voxshift-rolling-startup')
OUT = Path('/private/tmp/voxshift-span-startup26')
RUN = OUT / 'device26-001'
RESEARCH = ROOT / 'research/cache-span-runs'
EVIDENCE = ROOT / 'evidence/cache-span-runs'
PIN = '6dc91ba3e5f86f51a395425db09dfcb7249752be'
CHECKS = []
COPIES = []
REUSED = []


def check(ok, message):
    if not ok:
        raise AssertionError(message)
    CHECKS.append(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def ident(path):
    path = Path(path)
    return {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size}


def save(path, value, compact=False):
    path = Path(path)
    check(path.is_relative_to(RESEARCH) or path.is_relative_to(EVIDENCE), 'scoped write ' + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, str):
        path.write_text(value)
    else:
        path.write_text(json.dumps(value, indent=None if compact else 2,
                                  separators=(',', ':') if compact else None) + '\n')


def copy(source, destination, expected=None):
    source = Path(source)
    data = source.read_bytes()
    check(b'\0' not in data, 'copied text without NUL ' + source.name)
    text = data.decode('utf-8')
    if expected:
        check(sha(source) == expected, 'copy binding ' + source.name)
    save(destination, text)
    COPIES.append({'source': ident(source), 'archive': str(destination.relative_to(ROOT))})


def reuse(path, expected=None, purpose='durable unchanged dependency'):
    path = Path(path)
    check(path.is_relative_to(ROOT) and path.is_file() and not path.is_symlink(), 'durable regular dependency ' + str(path))
    if expected:
        check(sha(path) == expected, 'durable binding ' + str(path.relative_to(ROOT)))
    row = {'archive': str(path.relative_to(ROOT)), 'sha256': sha(path),
           'bytes': path.stat().st_size, 'purpose': purpose}
    REUSED.append(row)
    return row


def numeric_scalars(value):
    result = {k: v for k, v in value.items() if k not in ('local10ms', 'raw_jumps')}
    result['raw_jumps'] = [{key: row[key] for key in ('channel', 'reference_max_fs', 'candidate_max_fs')}
        | {'reference_over_0_5fs_count': len(row['reference_over_0_5fs']),
           'candidate_over_0_5fs_count': len(row['candidate_over_0_5fs'])} for row in value['raw_jumps']]
    local = value['local10ms']
    result['local10ms'] = {k: v for k, v in local.items() if k != 'supports'}
    result['local10ms']['support_count'] = len(local['supports'])
    result['local10ms']['worst_channel_metrics'] = []
    for channel in (0, 1):
        for metric in ('nrms', 'max_abs_error_fs', 'residual_dc_fs', 'peak_increase_fs',
                       'level_delta_db', 'adjacent_residual_rms_fs', 'max_adjacent_residual_difference_fs'):
            cells = [(row, next(c for c in row['channels'] if c['channel'] == channel)) for row in local['supports']]
            row, cell = max(cells, key=lambda item: abs(item[1][metric]))
            result['local10ms']['worst_channel_metrics'].append({'channel': channel, 'metric': metric,
                'start_frame': row['start_frame'], 'stop_frame': row['stop_frame'], 'signed_value': cell[metric]})
    return result


def spectral_scalars(value):
    result = {k: value[k] for k in ('channels', 'worst_active_cells', 'worst_inactive_cells',
        'broadband_pass', 'designated_grid_harmonic_pass', 'failures', 'pass')}
    result['harmonic_regions'] = [{k: v for k, v in row.items() if not isinstance(v, (list, dict))}
                                   for row in value.get('harmonics', [])]
    return result


def main():
    refresh = sys.argv[1:] == ['--refresh']
    check(not sys.argv[1:] or refresh, 'only explicit own-archive refresh accepted')
    if refresh:
        for directory in (RESEARCH, EVIDENCE):
            for name, row in load(directory / 'manifest.json')['files'].items():
                if directory == RESEARCH and name == Path(__file__).name:
                    continue
                check(sha(directory / name) == row['sha256'], 'pre-refresh own archive exact ' + name)
    else:
        check(set(RESEARCH.iterdir()) == {Path(__file__)}, 'new research directory contains only this builder')
    EVIDENCE.mkdir(parents=True, exist_ok=refresh)
    plan = load(OUT / 'device-plan26-reviewed.json')
    initial = load(OUT / 'device-plan26.json')
    build = load(OUT / 'build26-full.json')
    source = load(OUT / 'source-binding26.json')
    summary = load(RUN / 'summary.json')
    audit = load(RUN / 'audit/audit-result.json')
    parent = load(RUN / 'audit/parent-validation.json')
    review = load(OUT / 'independent-bound-plan-review26.json')
    check(plan['package']['source_commit'] == PIN, 'immutable dev26 pin')
    check(audit['passed'] and audit['checks'] == 12279 and audit['mismatches'] == [], '12279 independent checks, no mismatch')
    check(sha(RUN / 'audit/audit-result.json') == '193cf3910a4a5b869cd3f913535c9d41157c494ed7d86e282893e2380dd3e7e2', 'announced independent audit exact')
    check(parent['passed'] and not parent['failed_checks'], 'parent raw audit passes')
    check(summary['plan'] == review['plan'] == audit['plan'], 'same executed reviewed plan')
    check(sha(RUN / 'summary.json') == audit['summary']['sha256'], 'audited summary exact')
    for key in ('adapter', 'quality_adapter', 'probe_source', 'probe_recipe', 'build_receipt', 'quality_receipt', 'remote_adapter', 'parent_input_plan'):
        check(sha(plan[key]['path']) == plan[key]['sha256'], 'executed plan artifact ' + key)

    recipes = ['build_span26.py', 'source_functional26.py', 'build_telemetry_probe26.py',
               'compare_span26.py', 'alternative_quality26.py', 'PREPARATION.txt']
    for name in recipes:
        copy(OUT / name, RESEARCH / 'recipes' / name)
    copy(OUT / 'qualify_vocals26.py', RESEARCH / 'unexecuted-vocal-source/qualify_vocals26.py')
    save(EVIDENCE / 'unexecuted-vocal-source.json', {
        'source': ident(OUT / 'qualify_vocals26.py'),
        'status': 'Prepared source only; no vocal acquisition manifest or payload opened/copied and no vocal qualification execution claimed for this failed span study.',
        'scope': 'Preserve the unique26 recipe without including private recording inputs, manifests, environments or results.'})
    # Reconstruct only from the coordinator's exact retained replacement text.
    current = (OUT / 'compare_span26.py').read_text()
    begin = current.index('                raw_record = dict(')
    end = current.index('                return record,own', begin)
    old_block = '''                if label == 'candidate':
                    expected_span = value['span_preservation']['required_candidate_outputs'][case['id']]
                    if {key: own[key] for key in expected_span} != expected_span:
                        raise ValueError('Shared span traversal changed a complete candidate output/control record')
                if not timed:quality.accept(case,label,data,output_audio,own)
                write_json(out/(tag+'.json'),dict(argv=argv,output_scope='Only generated synthetic float32; discarded after digest/finite checks',own=own,metadata=record))
'''
    reconstructed = current[:begin] + old_block + current[end:]
    check(hashlib.sha256(reconstructed.encode()).hexdigest() == initial['adapter']['sha256'], 'initial unexecuted driver reconstruction exact')
    save(RESEARCH / 'history/compare_span26-initial-unexecuted.py', reconstructed)
    save(RESEARCH / 'history/failure-retention-fix.patch', ''.join(difflib.unified_diff(
        reconstructed.splitlines(keepends=True), current.splitlines(keepends=True),
        fromfile='a/compare_span26.py', tofile='b/compare_span26.py')))
    save(RESEARCH / 'history/reconstruction.json', {'status': 'exact_source_SHA_verified',
        'initial_plan': ident(OUT / 'device-plan26.json'), 'initial_adapter_sha256': initial['adapter']['sha256'],
        'executed_plan': ident(OUT / 'device-plan26-reviewed.json'), 'executed_adapter_sha256': plan['adapter']['sha256'],
        'method': 'Reverse only the current raw_record reporting/retention block using the exact old replacement text retained by the coordinator; verify original plan SHA.',
        'initial_plan_unexecuted': True, 'retention_failure_branch_exercised': False})
    a = deepcopy_module.deepcopy(initial)
    a['adapter']['sha256'] = plan['adapter']['sha256']
    check(a == plan, 'initial/executed plans differ only in rebound adapter SHA')

    bindings = ['device-plan26.json', 'device-plan26-reviewed.json', 'build26-full.json',
        'source-binding26.json', 'source-functional26-full.json', 'pin26-install-verification.json',
        'probe-build26.json', 'telemetry-probe-source26.json', 'quiet-span26-001.json',
        'resume-span26-001.json', 'full-reference-build26.log', 'full-candidate-build26.log',
        'prepare26-step0.log', 'prepare26-step1.log', 'prepare26-step2.log', 'device26-001.log']
    for name in bindings:
        copy(OUT / name, EVIDENCE / 'bindings' / name)
    copy(Path('/private/tmp/voxshift-span26-pin-install.log'), EVIDENCE / 'bindings/pin26-install.log')
    for name in ['independent-binding-review26-initial.json', 'independent-bound-plan-review26.json',
                 'independent-span-preservation-source-review-initial.json', 'independent-span-preservation-source-review-final.json']:
        copy(OUT / name, EVIDENCE / 'reviews' / name)
    for file in sorted((RUN / 'audit').iterdir()):
        if file.suffix == '.py':
            copy(file, RESEARCH / 'audit-source' / file.name, audit['audit_source_sha256'])
        elif file.suffix == '.json':
            copy(file, EVIDENCE / 'audit' / file.name)

    # Reuse durable25 source14/metadata/27 definitions; no source-tree duplicates.
    old_map_path = ROOT / 'research/bounded-magnitude/tested-source/binding.json'
    old_map = load(old_map_path)
    reuse(old_map_path, purpose='durable dev25 tested source14 maps')
    mapping = {}
    for role, project in build['projects'].items():
        check(len(project['source_headers']) == 14, role + ' source14')
        saved = old_map['projects'][role]
        check(project['source_headers'] == {name: item['sha256'] for name, item in saved['files'].items()}, role + ' source14 exact dev25')
        for name, item in saved['files'].items():
            check(sha(Path(project['path']) / 'src' / name) == item['sha256'], 'executed source26 frozen ' + role + '/' + name)
            reuse(ROOT / item['archive'], item['sha256'], 'same tested source26/' + role)
        reuse(ROOT / saved['plugin_json']['archive'], saved['plugin_json']['sha256'], 'same plugin metadata')
        mapping[role] = saved
    definitions = ROOT / 'research/bounded-magnitude/recipes/composition-definitions25-full.json'
    check(sha(definitions) == sha(OUT / 'composition-definitions26-full.json') and len(load(definitions)) == 27, 'all27 definitions exact dev25')
    reuse(definitions, purpose='same full27 definitions, immutable names retain25')
    old_reused = load(ROOT / 'research/bounded-magnitude/reused-durable-source.json')['references']
    allowed_prefixes = ('research/rolling-startup/recipes/', 'research/rolling-startup/quality-source/', 'research/rolling-startup/sdk-source-binding.json')
    for row in old_reused:
        if row['archive'].startswith(allowed_prefixes):
            reuse(ROOT / row['archive'], row['sha256'], 'unchanged telemetry/routing/safe quality dependency')
    check(len(build['shared_headers']) == 55, 'all55 shared headers bound')
    changed = [name for name in build['shared_headers'] if build['shared_headers'][name] != old_map['shared_header_hashes'][name]]
    check(changed == ['runtime_cached_chebyshev_history.hpp'], 'sole shared helper change from25')
    save(RESEARCH / 'tested-source-map.json', {'schema': 'voxshift-span26-reused-source-v1',
        'projects': mapping, 'definitions': ident(definitions), 'source14_and_definitions_exact25': True,
        'shared_pin': PIN, 'shared_header_hashes': build['shared_headers'], 'only_shared_change': changed,
        'shared_implementation_not_vendored': True})
    save(RESEARCH / 'reused-durable-source.json', REUSED)

    dependencies = [file for file in OUT.glob('*.d') if file.is_file()]
    for file in dependencies:
        copy(file, EVIDENCE / 'bindings/dependencies' / file.name)
    command_record = {'exact_compiler_log_commands': {}, 'functional_compilers': [],
                      'probe_builds': load(OUT / 'probe-build26.json'),
                      'exact_device_process_argv': 'timed-identities.json',
                      'outer_invocation_reconstruction': [
                          ['/private/tmp/voxshift-span-published26-env/bin/python', str(OUT / 'build_span26.py'), '--composition', 'full'],
                          ['/private/tmp/voxshift-span-published26-env/bin/python', str(OUT / 'source_functional26.py'), '--composition', 'full'],
                          ['/private/tmp/voxshift-span-published26-env/bin/python', str(OUT / 'compare_span26.py'), 'run', '--plan', str(OUT / 'device-plan26-reviewed.json'), '--target', 'device', '--quiet-window', summary['quiet_window'], '--output', str(RUN)]],
                      'outer_commands_are_reconstructed_not_a_saved_shell_trace': True}
    for role in ('reference', 'candidate'):
        log = (OUT / ('full-' + role + '-build26.log')).read_text()
        command_record['exact_compiler_log_commands'][role] = [shlex.split(line.strip()[2:]) for line in log.splitlines() if line.strip().startswith('$ ')]
    functional = load(OUT / 'source-functional26-full.json')
    command_record['functional_compilers'] = [row['build_argv'] for row in functional['comparison']['variants']]
    save(EVIDENCE / 'commands.json', command_record)

    timed = list(summary['pairs'])
    untimed = summary['prospective_early_stop']['remaining_cases_not_timed']
    check(len(timed) == 12 and len(untimed) == 8 and timed + untimed == plan['timing_case_order'], '12timed/8untimed exact prospective order')
    check(len(summary['preflights']) == 20 and summary['all20_exact_span_preservation_passed'], 'all20 preflight span checks')
    check(audit['timed_files'] == 144 and audit['untimed_preflight_files'] == 60 and audit['all_raw_callback_rows_included'] == 329760, 'actual file/row counts')
    save(EVIDENCE / 'preflight-identities-and-pitch.json', {'preflights': summary['preflights'],
        'observer_calibration': summary['observer_calibration'], 'output_pitch_gates_pass': summary['all_untimed_output_pitch_gates_pass'],
        'all20_exact_span_preservation_passed': True, 'required_candidate_outputs': plan['span_preservation']['required_candidate_outputs']})
    save(EVIDENCE / 'per-case-callbacks.json', {'comparisons': summary['comparisons'], 'six_pair_statistics': summary['pairs']})
    index = load(RUN / 'audit/file-index.json')
    for name, row in index.items():
        file = RUN / name
        check(sha(file) == row['sha256'] and file.stat().st_size == row['bytes'], 'indexed raw/quality record exact ' + name)
    save(EVIDENCE / 'local-retained-records.json', {'root': str(RUN), 'indexed_records': index,
        'summary': ident(RUN / 'summary.json'), 'raw_timing_rows': 329760, 'nothing_deleted': True,
        'full_raw_timing_and_quality_arrays_remain_local': True})
    wanted = {}
    for miss in audit['misses']:
        for label in ('reference', 'candidate'):
            name = miss['case_id'] + '-pair' + str(miss['pair_index']) + '-' + label + '.json'
            wanted.setdefault(name, set()).update(range(max(0, miss['absolute_callback_index_0'] - 2), miss['absolute_callback_index_0'] + 3))
    identities = []
    span_records = []
    excerpts = []
    scanned_misses = []
    for file in sorted(RUN.glob('*.json')):
        if file.name == 'summary.json':
            continue
        raw = load(file)
        if 'span_preservation' in raw:
            span_records.append({'record': ident(file), **raw['span_preservation']})
            check(raw['span_preservation']['passed'], 'every recorded candidate span gate pass ' + file.name)
        if not raw['metadata']['timed']:
            continue
        rows = raw['metadata']['callbacks']
        check(len(rows) == 2290 and raw['own'] == summary['preflights'][file.name.split('-pair')[0]][file.name.split('-')[-1][:-5]]['own'], 'complete timed OWN matches preflight ' + file.name)
        identities.append({'record': ident(file), 'argv': raw['argv'], 'own': raw['own']})
        for number, row in enumerate(rows):
            if row[0] >= plan['deadline_seconds'] or row[1] >= plan['deadline_seconds']:
                scanned_misses.append((file.name, number))
        if file.name in wanted:
            excerpts.append({'record': ident(file), 'own': raw['own'], 'argv': raw['argv'],
                'columns': ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after'],
                'rows': [{'absolute_callback_index_0': n, 'sample_start_0': n * 128, 'values': rows[n],
                          'cohort': 'cold_warmup' if n < 242 else 'measured'} for n in sorted(wanted[file.name])]})
    check(sorted(scanned_misses) == sorted((m['raw_file'], m['absolute_callback_index_0']) for m in audit['misses']), 'every wall OR CPU miss retained')
    check(len(identities) == 144 and len(span_records) == 92, '144timed records/92candidate span checks')
    save(EVIDENCE / 'timed-identities.json', identities)
    save(EVIDENCE / 'all-span-preservation-records.json', span_records)
    save(EVIDENCE / 'all-misses.json', audit['misses'])
    save(EVIDENCE / 'miss-excerpts.json', {'misses': audit['misses'], 'neighbors_and_same_index_paired_records': excerpts,
        'scope': 'Excerpts explain failures; complete cold streams remain mandatory and indexed locally. CPU endpoint observations do not establish a scheduling cause.'})

    quality = summary['numerical_quality']
    check(quality['pass'] and quality['actual_cases'] == 20 and quality['pin17_pin26_exact_pass'], 'all20 quality and old17 reference bridge pass')
    compact_cases = {}
    for case, row in quality['cases'].items():
        file = Path(row['path'])
        check(sha(file) == row['sha256'], 'quality result binding ' + case)
        data = load(file)
        compact_cases[case] = {'source': ident(file), 'pass': data['pass'], 'exact_complete_output': data['exact_complete_output'],
            'numeric': numeric_scalars(data['numeric']), 'spectral': spectral_scalars(data['spectral']), 'limits': data['limits']}
    calibration = load(RUN / 'numerical-quality/calibration.json')
    spectral_calibration = load(calibration['spectral']['path'])
    save(EVIDENCE / 'quality-scalar-summary.json', {'summary': quality, 'cases': compact_cases,
        'numeric_calibration': [{k: row[k] for k in ('control', 'expected_pass', 'observed_pass', 'correct_outcome')} for row in calibration['numeric_controls']],
        'spectral_calibration': [{k: row[k] for k in ('rate', 'control', 'expected_pass', 'observed_pass', 'correct_outcome')} for row in spectral_calibration['controls']],
        'bulk_arrays': 'Full local10ms supports, jump indices and spectral/harmonic arrays stay in the exact indexed original reports. No thresholds or gate outcomes changed.'}, compact=True)

    # Lossless factoring of duplicated SDK dependency maps preserves both full
    # public runtime summaries semantically AND byte-exactly after expansion.
    dependency_maps = {}
    runtime_records = {}
    for contraction in ('compiler-default', 'off'):
        file = Path('/private/tmp/voxshift-runtime26-' + contraction) / 'summary.json'
        data = load(file)
        check(data['passed'] and len(data['comparisons']) == 9 and all(row['equal'] for row in data['comparisons']), 'public runtime ' + contraction + ' all9 comparisons pass')
        factored = deepcopy_module.deepcopy(data)
        for comparison in factored['comparisons']:
            for variant in comparison['variants']:
                maps = variant['emitted_dependencies']['files_sha256']
                token = hashlib.sha256(json.dumps(maps, separators=(',', ':')).encode()).hexdigest()
                dependency_maps[token] = maps
                variant['emitted_dependencies']['files_sha256'] = {'dependency_map_sha256': token}
        rebuilt = deepcopy_module.deepcopy(factored)
        for comparison in rebuilt['comparisons']:
            for variant in comparison['variants']:
                token = variant['emitted_dependencies']['files_sha256']['dependency_map_sha256']
                variant['emitted_dependencies']['files_sha256'] = dependency_maps[token]
        check(rebuilt == data, 'runtime semantic reconstruction ' + contraction)
        reconstructed_bytes = (json.dumps(rebuilt, indent=2) + '\n').encode()
        check(hashlib.sha256(reconstructed_bytes).hexdigest() == sha(file), 'runtime original byte reconstruction ' + contraction)
        save(EVIDENCE / 'public-runtime' / (contraction + '-summary-factored.json'), factored, compact=True)
        runtime_records[contraction] = {'original': ident(file), 'comparisons': 9, 'passed': True,
            'lossless_factored_summary': contraction + '-summary-factored.json', 'byte_exact_after_expansion': True}
    save(EVIDENCE / 'public-runtime/dependency-maps.json', dependency_maps, compact=True)
    save(EVIDENCE / 'public-runtime/reconstruction.json', {'summaries': runtime_records,
        'recipe': 'Deep-copy each factored summary. Replace every comparisons[*].variants[*].emitted_dependencies.files_sha256 reference with dependency-maps[token]. Serialize json.dumps(indent=2)+newline. The original source SHA is verified exactly.',
        'not_new_runtime_or_CPU_execution': True})

    for file in (ROOT / 'tests/throughput_runtime.py', ROOT / 'tests/throughput_runtime_probe.cpp'):
        copy(file, RESEARCH / 'public-runtime-recipes' / file.name)
    runtime_first = load(Path('/private/tmp/voxshift-runtime26-compiler-default/summary.json'))
    check(sha(ROOT / 'tests/throughput_runtime.py') == runtime_first['runner_sha256'] and sha(ROOT / 'tests/throughput_runtime_probe.cpp') == runtime_first['probe_sha256'], 'public runtime executed source exact')
    for name in ('policy', 'build_mapping'):
        reuse(runtime_first[name]['path'], runtime_first[name]['sha256'], 'public runtime policy/build mapping')
    save(RESEARCH / 'reused-durable-source.json', REUSED)

    result = {key: summary[key] for key in ('schema', 'status', 'plan', 'quiet_window', 'started_unix', 'ended_unix',
        'scope', 'all20_exact_span_preservation_passed', 'all_untimed_output_pitch_gates_pass', 'all_declared_cases_timed',
        'deadline_count_no_increase_observed_among_timed_cases', 'deadline_count_no_increase_observed',
        'comparative_no_increase_observed', 'absolute_headroom_pass', 'prospective_early_stop', 'temporary_cleanup')}
    result.update(shared_pin=PIN, timed_cases=timed, not_timed_cases=untimed, timing_case_order=plan['timing_case_order'],
        preflight_case_order=summary['preflight_case_order'], timed_files=144, preflight_files=60,
        all_timed_rows_both_sides=329760, independent_audit_checks=12279, independent_audit_mismatches=[],
        parent_validation_pass=True, global_statistics=audit['global_statistics'], device=summary['device'],
        recorded_candidate_span_gates=92, exact_candidate_preflight_outputs_and_controls_vs25=20,
        all20_quality_pass=True, original_summary=ident(RUN / 'summary.json'), public_runtime=runtime_records,
        qualification='Failed absolute cold callback admission;12 timed cases do not admit8 untimed. No universal quality, installed-MPC underrun, response or listening claim.',
        retention='All raw timing/quality records remain local; no audio, generated binaries/caches/environments or recording manifests are copied. No deletion.')
    save(EVIDENCE / 'summary.json', result)
    candidates = [OUT / 'projects26/full/reference/build', OUT / 'projects26/full/candidate/build']
    candidates += [OUT / ('zig26-' + kind + '-' + locality) for kind in ('full', 'probe') for locality in ('global', 'local')]
    cleanup = []
    for directory in candidates:
        files = [file for file in directory.rglob('*') if file.is_file()] if directory.is_dir() else []
        cleanup.append({'path': str(directory), 'type': 'directory', 'exists': directory.is_dir(),
            'files': len(files), 'logical_bytes': sum(file.stat().st_size for file in files), 'removed': False})
    for file in (OUT / 'probe26-native', OUT / 'probe26-arm64'):
        cleanup.append({'path': str(file), 'type': 'file', 'exists': file.is_file(), 'logical_bytes': file.stat().st_size if file.exists() else 0, 'removed': False})
    save(EVIDENCE / 'cleanup-candidates.json', {'status': 'Report only; no deletion. Owner must check active dependencies before separate cleanup.',
        'candidates': cleanup, 'not_candidates': 'All raw evidence, source, durable maps, installed environments/toolchains, private vocal preparation/manifests, Git stores and other experiments.',
        'replay_dependency': 'Frozen plans name these generated artifacts. Removing them prevents immediate replay until rebuilt from retained recipes; this report does not authorize execution or deletion.'})
    save(EVIDENCE / 'copy-provenance.json', COPIES)
    save(RESEARCH / 'README.md', '''# Frozen dev26 cache-span study

This archive preserves a completed failed callback study using immutable DSP
Lab `6dc91ba3e5f86f51a395425db09dfcb7249752be` (`1.2.0.dev26`).
Its only shared change from dev25 is internal cache push span traversal. No
live shared helper is vendored here. The 14 source files per role and full 27
definitions are exactly dev25 and are reused through the
[durable source map](tested-source-map.json) and
[verified dependency index](reused-durable-source.json).

[Evidence and failure scope](../../evidence/cache-span-runs/REPORT.md) ·
[commands](../../evidence/cache-span-runs/commands.json).

`recipes/` preserves the executed dev26 driver/build/functional/probe/quality
scripts. Unchanged telemetry/routing/safe quality sources are hashed durable
dependencies. Historical absolute paths remain provenance; use fresh paths and
new authorization for any later execution. This archive executes no driver.
The preparation receipts retain their original pending/unbuilt labels.

The initial plan was unexecuted. Its exact driver is reconstructed in
`history/compare_span26-initial-unexecuted.py` by reversing only the retained
reporting block; its source SHA matches the initial plan. The
[retention patch](history/failure-retention-fix.patch) and
[reconstruction receipt](history/reconstruction.json) preserve that transition.
The reviewed driver saves failed raw OWN/metadata and expected/observed fields
before raising. All actual span checks passed, so this source-reviewed failure
branch was not exercised in the run.

`unexecuted-vocal-source/` retains the prepared26 runner as source only. No
recording acquisition manifest/payload or private vocal result is included or
opened by this archive; the failed hardware candidate has no vocal admission.

The public runtime source recipes and losslessly factored default/off summaries
retain their separate scopes. Original summary bytes can be reconstructed and
their original SHA checked using the documented dependency-map expansion.
No audio, binaries, caches, environments or private recording manifests are
included. All raw evidence remains local and indexed; nothing is deleted.
''')
    save(EVIDENCE / 'REPORT.md', '''# Failed dev26 cache-span callback study

The candidate failed absolute cold callback admission at 44.1 kHz / 128 frames
(`128/44100 = 2.902494331 ms`). It completed 12 of 20 cases with six alternating
AB/BA pairs each, then stopped prospectively after `rich-220-p-12`; 8 cases
remain untimed. Every process retained 242 cold/warmup plus 2048 measured
callbacks. The archive retains 144 timed and 60 untimed preflight identities;
329,760 timed rows remain local and hash-indexed.

The candidate has one cold wall+CPU miss: `rich-220-p-12`, pair 5, zero-based
callback 11, 4.296645 ms wall / 4.279334 ms process CPU, CPU 0→4. The reference has
nine cold wall+CPU misses; all ten rows, neighboring callbacks and same-index
paired records are preserved. Both measured cohorts have zero misses among
147,456 callbacks per side. Those zeros do not erase cold failures. CPU boundary
IDs do not prove a scheduling cause or justify exclusions.

All 20 exact candidate complete-output/accepted-control preflights match dev25;
all 72 timed candidate span checks also pass. All 60 own preflights, independent
pitch checks, all 20 unchanged numerical/local/quiet-HF/applicable harmonic
gates and the old17-to26 reference bridge passed before timing. Exact span
preservation is a comparison with dev25; the bounded Natural magnitude policy
already inherited from25 remains an explicit approximation relative to the
older reference. These checks are not listening or universal formant evidence.

The independent raw audit passed 12,279 checks with zero mismatches, and its
parent validation passed. Candidate deadline-count comparison among the timed
cases passed, while comparative readiness, absolute headroom and all 20 timing
completion flags remain false. Each per-case/cohort wall and processCPU
distribution and all six-pair differences remain in the retained scalar report.
Do not combine this window with earlier windows into a cumulative CPU claim.
These SDK observations do not count installed MPC app/audio-device underruns.

Immutable shared pin: `6dc91ba3e5f86f51a395425db09dfcb7249752be`.
The tested 14 source files per role and 27 definitions are exactly dev25.
The sole changed shared header is `runtime_cached_chebyshev_history.hpp`;
the shared implementation remains in its immutable package, without a local
fallback. The public native runtime default/off summaries each passed all 9
declared comparisons, including their emitted stream and independent probe
assertions. Their duplicated SDK dependency maps are factored losslessly and
original summary byte reconstruction is SHA-verified. Those finite native
checks do not qualify this failed MPC callback or untimed cases.

The initial unexecuted plan and blocked reviews are retained. Its old driver
source is reconstructed and SHA-verified. The reporting correction ensures a
failed span observation is persisted before raising; the fresh plan binds that
reviewed correction. No actual span mismatch occurred, so only source review
supports that failure-retention branch. FPCR/rounding snapshots are outside
callbacks: observed caller FPCR preservation does not directly measure internal
FPCR. SDK FZ scope remains a bound-source inference.

[Scalar summary](summary.json) · [all misses](all-misses.json) ·
[raw excerpts](miss-excerpts.json) · [all 92 span checks](all-span-preservation-records.json) ·
[independent audit](audit/audit-result.json) · [parent validation](audit/parent-validation.json) ·
[per-case/pair data](per-case-callbacks.json) · [quality scalars](quality-scalar-summary.json) ·
[public runtime reconstruction](public-runtime/reconstruction.json) ·
[source recipes](../../research/cache-span-runs/README.md) ·
[local raw index](local-retained-records.json) · [cleanup candidates](cleanup-candidates.json).

The discarded generated audio cannot be rehashed here; recorded OWN output
identities are verified against retained preflights and indexed raw records.
No audio/private recording manifests, binaries, caches or environments are
archived. Nothing was deleted, built, rendered, timed, installed, merged or
deployed by this archival task. Cleanup entries are candidates only.
''')

    allowed = {'.py', '.cpp', '.json', '.md', '.txt', '.patch', '.log', '.d'}
    scanned = []
    for directory in (RESEARCH, EVIDENCE):
        for file in sorted(directory.rglob('*')):
            if not file.is_file():
                continue
            check(not file.is_symlink() and file.suffix in allowed, 'allowed regular text file ' + file.name)
            data = file.read_bytes()
            text = data.decode('utf-8')
            check(b'\0' not in data and not data.startswith((b'RIFF', b'fLaC', b'OggS', b'\x7fELF', b'MThd')), 'no audio/binary magic ' + file.name)
            check(not re.search(r'workers/(?:070|094|060)(?:/|\b)', text), 'no excluded worker payload/reference ' + file.name)
            if file.suffix == '.json':
                json.loads(text)
            if file.suffix == '.py':
                ast.parse(text)
            if file.suffix == '.md':
                for link in re.findall(r'\]\(([^)]+)\)', text):
                    check((file.parent / link).exists(), 'Markdown link exists ' + link)
            scanned.append(str(file.relative_to(ROOT)))
    save(EVIDENCE / 'archive-validation.json', {'passed': True, 'checks': len(CHECKS), 'files_scanned_before_validation_and_manifests': scanned,
        'initial_driver_source_SHA_reconstructed': True, 'all_indexed_raw_hashes_verified': True,
        'all_wall_or_CPU_misses_verified': True, 'runtime_summaries_lossless_byte_reconstruction_verified': True,
        'durable_source14_and27_definitions_verified': True, 'shared_helper_not_vendored': True,
        'only_new_archive_directories_written': True, 'no_DSP_build_test_timing_device_network_Git_or_deletion': True})
    for directory in (RESEARCH, EVIDENCE):
        files = {str(file.relative_to(directory)): {'sha256': sha(file), 'bytes': file.stat().st_size}
                 for file in sorted(directory.rglob('*')) if file.is_file() and file.name != 'manifest.json'}
        save(directory / 'manifest.json', {'excludes_only': 'manifest.json', 'files': files})
        check(all(sha(directory / name) == row['sha256'] for name, row in files.items()), 'manifest verified ' + str(directory))
    total = sum(file.stat().st_size for directory in (RESEARCH, EVIDENCE) for file in directory.rglob('*') if file.is_file())
    check(total < 6 * 1024 * 1024, 'compact archive under6MiB')
    print(json.dumps({'research': str(RESEARCH), 'evidence': str(EVIDENCE), 'bytes': total,
        'checks': len(CHECKS), 'timed_cases': 12, 'untimed_cases': 8, 'misses_retained': len(audit['misses']), 'nothing_deleted': True}))


if __name__ == '__main__':
    main()
