"""Source/text-only archive of the completed failed dev27 experimental FFT-pitch study.

No campaign imports, DSP/build/test/timing, Git/network/device operations,
recording manifests/payloads, private workers, live shared helper copies or
deletion. All writes are confined to these two new archive directories.
"""
from pathlib import Path
import ast
import hashlib
import json
import re
import shlex
import sys
from dsp_lab.provenance import sha256, write_json

ROOT = Path('/private/tmp/voxshift-rolling-startup')
OUT = Path('/private/tmp/voxshift-fft-pitch27')
RUN = OUT / 'device27-001'
NATIVE = OUT / 'native-preflights27-001'
RESEARCH = ROOT / 'research/fft-pitch-runs'
EVIDENCE = ROOT / 'evidence/fft-pitch-runs'
PIN = '000e7576c145216fbe9337f85f4b565112726754'
CHECKS = []
COPIES = []
REUSED = []


def check(ok, message):
    if not ok:
        raise AssertionError(message)
    CHECKS.append(message)


def sha(path):
    return sha256(path)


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
        write_json(path, value)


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


def platform_quality(directory, label, index=None):
    """Retain all declared controls/pitch and scalar gates, never output audio."""
    summary = load(directory / 'summary.json')
    check(summary['all_declared_preflights_completed'] and len(summary['preflights']) == 20,
          label + ' all20 preflight groups completed')
    check(summary['all_untimed_output_pitch_gates_pass'], label + ' declared pitch gates pass')
    preflights = []
    if index is None:
        # Native qualification has no timing audit index: make its one archive
        # index once. Device raw hashes are reused from the completed audit.
        index = {str(path.relative_to(directory)): ident(path) for path in sorted(directory.rglob('*.json'))
                 if not path.is_relative_to(directory / 'audit')}
    def report_identity(path):
        row = index[str(path.relative_to(directory))]
        return {'path': str(path), 'sha256': row['sha256'], 'bytes': row['bytes']}
    for case in summary['preflight_case_order']:
        for role in ('reference', 'pin17-reference', 'candidate'):
            path = directory / (case + '-' + role + '-preflight.json')
            raw = load(path)
            check(not raw['metadata']['timed'], label + ' untimed ' + path.name)
            check(raw['own'] == summary['preflights'][case][role]['own'], label + ' OWN identity ' + path.name)
            metadata = {k: v for k, v in raw['metadata'].items() if k not in ('callbacks', 'cpu_boundaries')}
            preflights.append({'record': report_identity(path), 'argv': raw['argv'], 'own': raw['own'],
                'metadata': metadata, 'callback_row_count': len(raw['metadata']['callbacks']),
                'full_callback_metadata_retained_locally': True})
    check(len(preflights) == 60, label + ' all60 control/quality/pitch identities retained')
    save(EVIDENCE / label / 'preflights-controls-pitch.json', {'preflights': preflights,
        'observer_calibration': summary['observer_calibration'],
        'all_declared_preflights_completed': True, 'all_untimed_output_pitch_gates_pass': True})
    quality = summary['numerical_quality']
    check(quality['pass'] and quality['actual_cases'] == 20 and quality['pin17_pin27_exact_pass'],
          label + ' all20 prospective scalar/band gates and original17 reference bridge pass')
    compact = {}
    for case, row in quality['cases'].items():
        path = Path(row['path']); check(report_identity(path)['sha256'] == row['sha256'], label + ' quality binding ' + case)
        data = load(path)
        compact[case] = {'source': report_identity(path), 'pass': data['pass'],
            'exact_complete_output_descriptive_only': data['exact_complete_output'],
            'numeric': numeric_scalars(data['numeric']), 'spectral': spectral_scalars(data['spectral']),
            'limits': data['limits']}
    save(EVIDENCE / label / 'quality-scalar-summary.json', {'summary': quality, 'cases': compact,
        'candidate_is_declared_approximation': True,
        'bulk_arrays': 'Full local supports, jumps and spectral/harmonic records remain local and hash-indexed. No thresholds or gate outcomes changed.'})
    calibration = directory / 'numerical-quality/calibration.json'
    calibration_data = load(calibration)
    check(calibration_data['pass'], label + ' numeric/spectral calibration passes')
    copy(calibration, EVIDENCE / label / 'calibration/numeric-and-spectral.json')
    spectral = Path(calibration_data['spectral']['path'])
    check(sha(spectral) == calibration_data['spectral']['sha256'], label + ' spectral calibration binding')
    check(calibration_data['spectral']['pass'] and load(spectral)['pass'], label + ' full spectral controls pass')
    copy(spectral, EVIDENCE / label / 'calibration/spectral-controls.json')
    save(EVIDENCE / label / 'local-record-index.json', {'root': str(directory), 'records': index,
        'summary': ident(directory / 'summary.json'), 'no_raw_report_deleted': True,
        'audio_not_copied': True})
    return summary, index


def source_map(build):
    """Copy maps, reuse durable/current consumer source; never vendor shared headers."""
    old_path = ROOT / 'research/bounded-magnitude/tested-source/binding.json'
    old = load(old_path); reuse(old_path, purpose='durable original17/reference and prior candidate reconstruction map')
    projects = {}
    for role, project in build['projects'].items():
        expected = project['source_headers']; check(len(expected) == 14, role + ' tested14 map')
        snapshot = Path(project['path']) / 'src'
        check({p.name: sha(p) for p in snapshot.iterdir() if p.is_file()} == expected,
              role + ' actual compiled14 snapshot binding')
        files = {}
        for name, digest in expected.items():
            choices = [ROOT / 'plugins/VoxShift/src' / name] if role == 'candidate' else []
            choices += [ROOT / old['projects'][role]['files'][name]['archive']]
            durable = next((p for p in choices if p.is_file() and sha(p) == digest), None)
            check(durable is not None, role + ' exact durable/current reconstruction ' + name)
            files[name] = reuse(durable, digest, 'tested27/' + role + '/' + name)
        metadata = old['projects'][role]['plugin_json']
        check(sha(Path(project['path']) / 'plugin.json') == metadata['sha256'], role + ' compiled plugin metadata unchanged')
        projects[role] = {'original_compiled_source': str(snapshot),
                          'source_headers': expected, 'reconstruction_files': files,
                          'plugin_json': reuse(ROOT / metadata['archive'], metadata['sha256'], 'unchanged tested plugin metadata')}
    # Reuse earlier already-public telemetry/routing and AST quality dependencies.
    for row in load(ROOT / 'research/bounded-magnitude/reused-durable-source.json')['references']:
        if row['archive'].startswith(('research/rolling-startup/recipes/', 'research/rolling-startup/quality-source/',
                                      'research/rolling-startup/sdk-source-binding.json')):
            reuse(ROOT / row['archive'], row['sha256'], 'unchanged declared recipe/quality dependency')
    save(RESEARCH / 'tested-source-map.json', {'schema': 'voxshift-fft27-tested14-reconstruction-v1',
        'projects': projects, 'shared_pin': PIN, 'shared_header_hashes': build['shared_headers'],
        'shared_implementation_not_vendored': True,
        'candidate_reconstruction': 'Exact maintained/current consumer files identified by hashes; original17 reference uses existing durable public research files.',
        'no_candidate_equality_or_span_assertion': True})
    save(RESEARCH / 'reused-durable-source.json', REUSED)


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
        check(not RESEARCH.exists() and not EVIDENCE.exists(), 'both new archive directories absent')
    plan = load(OUT / 'device-plan27.json')
    build = load(OUT / 'build27-full.json')
    binding = load(OUT / 'source-binding27.json')
    summary = load(RUN / 'summary.json')
    audit_path = RUN / 'audit/audit-result.json'; audit = load(audit_path)
    for name in ('audit-result.json', 'audit-completion.json', 'file-index.json', 'miss-index.json', 'audit-adaptation.json', 'audit_raw.py'):
        check((RUN / 'audit' / name).is_file(), 'completed independent audit artifact ' + name)
    check(plan['package']['source_commit'] == binding['shared_pin'] == PIN, 'immutable published dev27 pin')
    check(audit['passed'] and audit['checks'] == 2630 and not audit['mismatches'], '2630 independent audit checks pass')
    check(sha(RUN / 'summary.json') == audit['summary']['sha256'] and ident(OUT / 'device-plan27.json')['sha256'] == audit['plan']['sha256'], 'audited executed summary/plan exact')
    check(build['dsp_lab'] == plan['package'] and len(build['shared_headers']) == 59, 'fresh actual27 build/all59 header binding')
    for key in ('adapter', 'quality_adapter', 'probe_source', 'probe_recipe', 'build_receipt', 'quality_receipt', 'remote_adapter', 'parent_input_plan'):
        check(sha(plan[key]['path']) == plan[key]['sha256'], 'executed plan artifact ' + key)
    timed = list(summary['pairs']); untimed = summary['prospective_early_stop']['remaining_cases_not_timed']
    check(len(timed) == 2 and len(untimed) == 18 and timed + untimed == plan['timing_case_order'], 'two timed/eighteen untimed in prospective order')
    check(audit['timed_files'] == 24 and audit['untimed_preflight_files'] == 60 and audit['all_raw_callback_rows_included'] == 54960, 'audited24 timed/60 preflight/54960 callback rows')
    check(not summary['absolute_headroom_pass'] and not summary['all_declared_cases_timed'], 'failed conditional outcome retained')
    candidate_misses = [row for row in audit['misses'] if row['label'] == 'candidate']
    check(len(candidate_misses) == 3 and all(row['absolute_callback_index_0'] < plan['warmup'] for row in candidate_misses), 'all three candidate misses are cold and retained')
    check(max(row['wall_ms'] for row in candidate_misses) == 8.285034, 'announced candidate wall maximum retained')

    RESEARCH.mkdir(parents=True, exist_ok=refresh); EVIDENCE.mkdir(parents=True, exist_ok=refresh)
    copy(Path(__file__), RESEARCH / 'archive_fft27.py')
    for name in ('build_fft_pitch27.py', 'source_functional27.py', 'build_telemetry_probe27.py',
                 'compare_fft_pitch27.py', 'alternative_quality27.py', 'alternative_telemetry_probe.cpp',
                 'composition-definitions27-full.json', 'fft-pitch-trial-policy27.json',
                 'source-changes27.patch', 'audit-device-plan27-independent.py'):
        copy(OUT / name, RESEARCH / 'recipes' / name)
    future_memos = ('next-options-source-review.md', 'strict-o3-source-review.md',
                    'float-fft-source-review.md', 'bounded-complex-source-review.md')
    for name in future_memos:
        copy(OUT / name, RESEARCH / 'source-review-options' / name)
    save(RESEARCH / 'source-review-options/status.json', {
        'status': 'UNEXECUTED future-options source-review memos only', 'files': list(future_memos),
        'candidate_results': False, 'implementation_or_measurement': False,
        'scope': 'These memos are not executed experiments, candidate results or an implementation.'})
    copy(OUT / 'qualify_vocals27.py', RESEARCH / 'unexecuted-vocal-source/qualify_vocals27.py')
    save(EVIDENCE / 'unexecuted-vocal-source.json', {'source': ident(OUT / 'qualify_vocals27.py'),
        'status': 'Source retained only; no recording manifest, payload or private vocal result opened or copied. Failed callback candidate has no vocal admission.'})
    for name in ('preparation-manifest27.json', 'archive-source-amendment.json', 'published-install-binding27.json', 'original25-recipe-identities.json',
                 'original20-inputs-controls27.json', 'source-binding27.json', 'build27-full.json', 'source-comparison27.json',
                 'source-functional27-full.json', 'consumer-build-validation27.json', 'probe-build27.json',
                 'telemetry-probe-source27.json', 'native-plan-attempt001.json', 'native-plan27.json', 'device-plan27.json',
                 'root-device-admission27.json', 'renderer-selection-validation27.json', 'full-reference-build27.log', 'full-candidate-build27.log'):
        copy(OUT / name, EVIDENCE / 'bindings' / name)
    for path in sorted(OUT.glob('independent-*.json')):
        copy(path, EVIDENCE / 'reviews' / path.name)
    for path in sorted((RUN / 'audit').iterdir()):
        if path.suffix == '.py':
            copy(path, RESEARCH / 'audit-source' / path.name, audit['audit_source_sha256'])
        elif path.suffix == '.json':
            copy(path, EVIDENCE / 'audit' / path.name)
    for path in sorted(OUT.glob('*.d')):
        copy(path, EVIDENCE / 'bindings/dependencies' / path.name)
    source_map(build)

    index = load(RUN / 'audit/file-index.json')
    check(sha(RUN / 'audit/file-index.json') == audit['raw_file_index']['sha256'], 'completed independent raw index exact')
    native, native_index = platform_quality(NATIVE, 'native')
    device, device_index = platform_quality(RUN, 'device', index)
    check(not native['timing_started'] and native['preflights_only'], 'native run was qualification only, no CPU result')
    save(EVIDENCE / 'local-retained-records.json', {'native_root': str(NATIVE), 'native_index': native_index,
        'device_root': str(RUN), 'device_index': device_index, 'independent_device_index': index,
        'raw_timed_callback_rows': 54960, 'all_raw_arrays_stay_local': True, 'nothing_deleted': True})
    save(EVIDENCE / 'per-case-callbacks.json', {'comparisons': summary['comparisons'],
        'six_pair_statistics': summary['pairs'], 'global_statistics': audit['global_statistics'],
        'audited_cases': audit['cases'], 'timed_cases': timed, 'untimed_cases': untimed})

    wanted = {}
    for miss in audit['misses']:
        for role in ('reference', 'candidate'):
            name = miss['case_id'] + '-pair' + str(miss['pair_index']) + '-' + role + '.json'
            wanted.setdefault(name, set()).update(range(max(0, miss['absolute_callback_index_0'] - 2), miss['absolute_callback_index_0'] + 3))
    identities, excerpts = [], []
    for path in sorted(RUN.glob('*-pair*-*.json')):
        raw = load(path); rows = raw['metadata']['callbacks']
        case, suffix = path.name.split('-pair', 1); role = suffix.rsplit('-', 1)[1][:-5]
        check(raw['metadata']['timed'] and len(rows) == plan['warmup'] + plan['iterations'], 'complete timed stream ' + path.name)
        check(raw['own'] == summary['preflights'][case][role]['own'], 'timed OWN equals exact preflight ' + path.name)
        row = index[path.name]
        record_identity = {'path': str(path), 'sha256': row['sha256'], 'bytes': row['bytes']}
        identities.append({'record': record_identity, 'argv': raw['argv'], 'own': raw['own']})
        if path.name in wanted:
            excerpts.append({'record': record_identity, 'argv': raw['argv'], 'own': raw['own'],
                'columns': ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after'],
                'rows': [{'absolute_callback_index_0': n, 'sample_start_0': n * plan['block'], 'values': rows[n],
                          'cohort': 'cold_warmup' if n < plan['warmup'] else 'measured'}
                         for n in sorted(wanted[path.name]) if n < len(rows)]})
    check(len(identities) == 24, 'all24 actual timed process identities retained')
    save(EVIDENCE / 'timed-identities.json', identities)
    save(EVIDENCE / 'all-misses.json', audit['misses'])
    save(EVIDENCE / 'miss-excerpts.json', {'misses': audit['misses'], 'neighbors_and_same_index_paired_records': excerpts,
        'scope': 'All original cold/measured streams remain indexed. CPU endpoint observations do not establish a migration or scheduling cause.'})

    for name in ('owner_lifecycle.cpp', 'run_owner_probe.py', 'README.md', 'attempt001/result.json'):
        copy(OUT / 'owner-validation' / name, (RESEARCH if name.endswith(('.py', '.cpp')) else EVIDENCE) / 'owner-validation' / name)
    owner = load(OUT / 'owner-validation/attempt001/result.json')
    check(owner['status'] == 'passed-owner-lifecycle' and owner['source_postcheck'] and owner['scratch_removed'], 'actual consumer owner probe succeeded and cleaned')
    for row in owner['runs']:
        check(row['observed'][-1]['checks'] == 46 and not row['observed'][-1]['failures'], 'owner default/off46 checks pass')
    validations = [
        Path('/private/tmp/dsp-lab-rolling-startup/docs/api/fft-yin-validation.json'),
        Path('/private/tmp/dsp-lab-fft27-package-verification.json'),
        Path('/private/tmp/dsp-lab-fft27-existing-header-preservation.json'),
        Path('/private/tmp/voxshift-fft-yin-proposal/independent-maintained27-source-review.json')]
    for path in validations:
        copy(path, EVIDENCE / 'shared-validation' / path.name)
    copy(OUT / 'dev27-ci-observation.json', EVIDENCE / 'shared-validation/dev27-ci-observation.json')
    copy(OUT / 'REPORT-draft.md', EVIDENCE / 'REPORT.md')
    commands = {'compiler_log_argv': {}, 'functional_compilers': [], 'probe_build': load(OUT / 'probe-build27.json'),
                'native_plan_timeout': load(OUT / 'native-plan-attempt001.json'),
                'actual_device_process_argv': 'timed-identities.json',
                'no_reconstructed_outer_command_is_claimed_as_saved_shell_trace': True}
    for role in ('reference', 'candidate'):
        log = (OUT / ('full-' + role + '-build27.log')).read_text()
        commands['compiler_log_argv'][role] = [shlex.split(line.strip()[2:]) for line in log.splitlines() if line.strip().startswith('$ ')]
    commands['functional_compilers'] = [row['build_argv'] for row in load(OUT / 'source-functional27-full.json')['comparison']['variants']]
    save(EVIDENCE / 'commands.json', commands)
    save(EVIDENCE / 'summary.json', {'schema': 'voxshift-failed-fft27-archive-summary-v1', 'shared_pin': PIN,
        'status': summary['status'], 'candidate_backend': summary['candidate_backend'], 'candidate_is_approximation': True,
        'original_summary': ident(RUN / 'summary.json'), 'scope': summary['scope'], 'timed_cases': timed, 'untimed_cases': untimed,
        'prospective_early_stop': summary['prospective_early_stop'], 'candidate_cold_misses': candidate_misses,
        'all_declared_cases_timed': False, 'absolute_headroom_pass': False, 'native_all60_preflights': True,
        'device_all60_preflights': True, 'native20_scalar_quality_pass': True, 'device20_scalar_quality_pass': True,
        'reference17_to27_bridge_pass': True, 'independent_audit_checks': 2630, 'timed_records': 24, 'all_timed_rows': 54960,
        'full_per_case_pair_cohort_stats': 'per-case-callbacks.json', 'no_admission_for_18_untimed_cases': True,
        'no_scheduling_cause_inferred': True, 'no_candidate_exactness_or_span_preservation_claim': True,
        'temporary_cleanup': summary['temporary_cleanup'], 'nothing_deleted_by_archive': True})
    save(RESEARCH / 'README.md', '# Failed dev27 experimental FFT-pitch study\n\n'
        'The actual alternative uses immutable shared pin `' + PIN + '`. Shared headers remain upstream, not vendored. '
        'The candidate is approximate; quality gates and reference17 bridge passing do not imply exact candidate preservation. '
        'Two cases were timed before prospective stop; 18 remain untimed, with three candidate cold misses and an 8.285034 ms wall maximum. '
        'CPU boundary IDs do not establish a cause.\n\n'
        '[Scalar evidence](../../evidence/fft-pitch-runs/summary.json) · [source reconstruction](tested-source-map.json) · '
        '[commands](../../evidence/fft-pitch-runs/commands.json)\n\n'
        'Recipes and prepared/unexecuted vocal source are text only. Historical preparation receipts retain their original pending/source-only labels; actual pin and run bindings are separate. Historical absolute paths remain provenance. '
        'No recording manifest/payload, audio, binary, cache, environment or live shared implementation is copied. '
        'All full raw records remain local and indexed; root owns separate reporting, cleanup and publication.\n')
    save(EVIDENCE / 'copy-provenance.json', COPIES)
    allowed = {'.py', '.cpp', '.json', '.md', '.txt', '.patch', '.log', '.d'}
    scanned = []
    for directory in (RESEARCH, EVIDENCE):
        for path in sorted(directory.rglob('*')):
            if not path.is_file():
                continue
            check(not path.is_symlink() and path.suffix in allowed, 'allowed regular archive text ' + path.name)
            data = path.read_bytes(); text = data.decode('utf-8')
            check(b'\0' not in data and not data.startswith((b'RIFF', b'fLaC', b'OggS', b'\x7fELF', b'MThd')), 'no audio/binary magic ' + path.name)
            check(not re.search(r'workers/(?:070|094|060)(?:/|\b)', text), 'no excluded worker payload/reference ' + path.name)
            if path.suffix == '.json': json.loads(text)
            if path.suffix == '.py': ast.parse(text)
            scanned.append(str(path.relative_to(ROOT)))
    save(EVIDENCE / 'archive-validation.json', {'passed': True, 'checks': len(CHECKS), 'files_scanned': scanned,
        'all_wall_or_CPU_misses_from_bound_independent_audit_retained': True,
        'independent_device_raw_index_reused_not_reaudited': True,
        'native_and_device_all60_preflights_and20_scalar_cases_retained': True,
        'tested14_maps_and_reconstruction_verified': True, 'shared_headers_not_copied': True,
        'only_two_new_archive_directories_written': True, 'no_DSP_test_build_timing_device_network_Git_audio_manifest_or_deletion': True})
    for directory in (RESEARCH, EVIDENCE):
        files = {str(path.relative_to(directory)): {'sha256': sha(path), 'bytes': path.stat().st_size}
                 for path in sorted(directory.rglob('*')) if path.is_file() and path.name != 'manifest.json'}
        save(directory / 'manifest.json', {'excludes_only': 'manifest.json', 'files': files})
        check(all(sha(directory / name) == row['sha256'] for name, row in files.items()), 'archive manifest verified ' + str(directory))
    total = sum(path.stat().st_size for directory in (RESEARCH, EVIDENCE) for path in directory.rglob('*') if path.is_file())
    print(json.dumps({'research': str(RESEARCH), 'evidence': str(EVIDENCE), 'bytes': total, 'checks': len(CHECKS),
                      'timed_cases': 2, 'untimed_cases': 18, 'candidate_cold_misses': 3, 'nothing_deleted': True}))


if __name__ == '__main__':
    main()
