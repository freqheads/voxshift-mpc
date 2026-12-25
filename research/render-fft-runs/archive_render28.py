"""Prospective compact VoxShift study28 archive; root executes after review/end.

Only named source/receipt maps and VoxShift scalar projections live here. Shared
provenance owns streaming hashes, bundles and atomic JSON; workspace owns text
staging/cleanup. No campaign module imports, render/build/device/Git/network,
binary/audio copying, deletion, or change to the bound experiments.
"""
from pathlib import Path
import argparse
from collections import Counter
import csv
import io
import json
import re
import shutil
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

OUT = Path('/private/tmp/voxshift-finite-render28')
ROOT = Path('/private/tmp/voxshift-rolling-startup')
DEFAULT = Path('/private/tmp/voxshift-default28-preservation')
STUDIO = Path('/private/tmp/voxshift-vst-link-ci-audit/corrected28-001')
PIN = '6fd999b8fa89183fc27d8815918e4b2e60a3b5ca'
BASE = 'db261ca10d7c7db6efe448fb203400171a056f49'
DESTINATIONS = {'research': ROOT/'research/render-fft-runs',
                'evidence': ROOT/'evidence/render-fft-runs'}
STUDIES = {'finite-only': OUT/'studies/finite-only',
           'plan-bank-only': OUT/'studies/plan-bank-only'}
RECIPE_NAMES = ('COMMANDS.md', 'admit_render_fft28.py', 'alternative_quality28.py',
    'alternative_telemetry_probe.cpp', 'build_render_fft28.py',
    'build_telemetry_probe28.py', 'compare_render_fft28.py',
    'composition-definitions28-full.json', 'original20-inputs-controls28.json',
    'prospective-execution28.json', 'render-fft-trial-policy28.json',
    'source-changes28.patch', 'source_functional28.py', 'study28_policy.py',
    'telemetry-probe-source28.json')
BINDING_NAMES = ('preparation-manifest28.json', 'published-binding28.json',
    'execution-binding28.json', 'source-binding28.json', 'source-comparison28.json',
    'build28-full.json', 'source-functional28-full.json', 'probe-build28.json',
    'native-plan28.json', 'native-admission28.json')
PROCESS_STAGES = ('build', 'functional', 'probe-build', 'guard-tests',
                  'native-preflights')
ROOT_SOURCE_NAMES = ('QUALIFICATION-RECIPES28.md', 'bind_published28.py',
    'study28_admission_template.py', 'shared-api-source-audit28.json',
    'original20-inputs-controls28.json', 'original-recipe-identities28.json',
    'source-preparation-verification28.json', 'preparation-recipes-manifest28.json',
    'independent-review-binding28.json', 'baseline-source14.json',
    'source-review-render-fft28.json', 'source-manifest-render-fft28.json',
    'render-fft28-consumer.patch', 'render-fft28-consumer-reverse.patch')
PROPOSAL_NAMES = ('finite-only-finite-render28-consumer.patch',
    'finite-only-source-manifest-finite-render28.json',
    'finite-only-source-review-finite-render28.json')
DEFAULT_NAMES = ('README.md', 'RESULTS.md', 'default_preservation28.py',
    'run_default_preservation28.py', 'source-binding28.json',
    'source-readiness28.json', 'preparation-manifest28.json',
    'execution-closure28.json', 'process28.json')
STUDIO_TEXT_NAMES = ('receipt.json', 'records/actual-host-result.json',
    'records/native-parity-result.json', 'records/retained27-cohort-binding.json',
    'records/source-binding-before.json', 'records/source-binding-after.json',
    'records/exports.json', 'records/cleanup-results.json', 'records/log-index.json')
STUDIO_LOCAL_INDEX_NAMES = (*STUDIO_TEXT_NAMES,
    'records/dependency-closure.json', 'records/compile_commands.json')
STUDIO_SOURCE_NAMES = ('comparison/candidate_host.py', 'tests/test_vst3_host.py')
ROOT_STUDY_RECORDS = ('root-arm-research-admission28.json', 'root-cost-read28.json',
    'process-admit-device28.json', 'process-admit-device28.log')
SUMMARY_KEYS = ('schema', 'status', 'target', 'scope', 'candidate_render_plan',
    'preflights_only', 'no_timing_or_cpu_admission', 'timing_started', 'cpu_admission',
    'all_declared_preflights_completed', 'all_untimed_output_pitch_gates_pass',
    'preflight_case_order', 'timing_case_order', 'recorded_timing_case_starts',
    'prospective_early_stop', 'all_declared_cases_timed', 'absolute_headroom_pass',
    'comparative_no_increase_observed', 'deadline_count_no_increase_observed',
    'deadline_count_no_increase_observed_among_timed_cases', 'error',
    'started_unix', 'ended_unix', 'temporary_cleanup')
FORBIDDEN_REFERENCE = re.compile(r'workers/(?:070|094|060)(?:/|\b)')
ALLOWED_TEXT = {'.py', '.cpp', '.h', '.hpp', '.json', '.md', '.txt', '.patch', '.log', '.d', '.csv'}


def load(path):
    return json.loads(Path(path).read_text())


def ident(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError('Expected exact regular text record: '+str(path))
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def bound(row):
    actual = ident(row['path'])
    if actual['sha256'] != row['sha256']:
        raise ValueError('Completed receipt changed: '+row['path'])
    return actual


def numeric_scalars(value):
    """Same declared local/jump scalar projection as the earlier FFT archive."""
    result = {k: v for k, v in value.items() if k not in ('local10ms', 'raw_jumps')}
    result['raw_jumps'] = [{key: row[key] for key in
        ('channel', 'reference_max_fs', 'candidate_max_fs')} |
        {'reference_over_0_5fs_count': len(row['reference_over_0_5fs']),
         'candidate_over_0_5fs_count': len(row['candidate_over_0_5fs'])}
        for row in value['raw_jumps']]
    local = value['local10ms']
    result['local10ms'] = {k: v for k, v in local.items() if k != 'supports'}
    result['local10ms']['support_count'] = len(local['supports'])
    result['local10ms']['worst_channel_metrics'] = []
    for channel in (0, 1):
        for metric in ('nrms', 'max_abs_error_fs', 'residual_dc_fs',
                       'peak_increase_fs', 'level_delta_db',
                       'adjacent_residual_rms_fs', 'max_adjacent_residual_difference_fs'):
            cells = [(row, next(c for c in row['channels'] if c['channel'] == channel))
                     for row in local['supports']]
            if not cells:
                continue
            row, cell = max(cells, key=lambda item: abs(item[1][metric]))
            result['local10ms']['worst_channel_metrics'].append({
                'channel': channel, 'metric': metric, 'start_frame': row['start_frame'],
                'stop_frame': row['stop_frame'], 'signed_value': cell[metric]})
    return result


def spectral_scalars(value):
    result = {k: value[k] for k in ('channels', 'worst_active_cells',
        'worst_inactive_cells', 'broadband_pass', 'designated_grid_harmonic_pass',
        'failures', 'pass')}
    regions = []
    for row in value.get('harmonics', []):
        compact = {k: v for k, v in row.items() if not isinstance(v, (list, dict))}
        active = [(i, row['delta_db'][i]) for i, flag in enumerate(row['active']) if flag]
        inactive = [(i, row['candidate_db'][i]-row['inactive_ceiling_db'][i])
                    for i, flag in enumerate(row['active']) if not flag]
        compact['active_harmonic_count'] = len(active)
        compact['inactive_harmonic_count'] = len(inactive)
        compact['worst_active_abs_delta'] = None
        compact['worst_inactive_excess_over_ceiling'] = None
        if active:
            i, delta = max(active, key=lambda cell: abs(cell[1]))
            compact['worst_active_abs_delta'] = {'harmonic_index_1': i+1,
                'signed_delta_db': delta, 'abs_delta_db': abs(delta)}
        if inactive:
            i, excess = max(inactive, key=lambda cell: cell[1])
            compact['worst_inactive_excess_over_ceiling'] = {'harmonic_index_1': i+1,
                'candidate_db': row['candidate_db'][i],
                'inactive_ceiling_db': row['inactive_ceiling_db'][i], 'excess_db': excess}
        regions.append(compact)
    result['harmonic_regions'] = regions
    return result


def program_scalars(result):
    """Keep actual compiler/command/OWN hashes; omit repeated diagnostic bulk."""
    return {key: result[key] for key in ('equal', 'first_differing_byte',
        'source_sha256', 'compiler') if key in result} | {'variants': [
        {key: row[key] for key in ('variant', 'build_argv', 'binary_sha256',
            'bytes', 'sha256', 'layout', 'functional') if key in row}
        for row in result.get('variants', [])]}


def clock_counts(metadata, deadline):
    rows = metadata.get('callbacks', [])
    misses = [i for i, row in enumerate(rows) if row[0] >= deadline]
    return {'columns': ['wall_seconds', 'process_cpu_seconds', 'cpu_before', 'cpu_after'],
        'row_count': len(rows), 'wall_nonzero_rows': sum(row[0] != 0 for row in rows),
        'cpu_nonzero_rows': sum(row[1] != 0 for row in rows),
        'wall_misses_ge_deadline': len(misses),
        'cpu_before_counts': dict(Counter(str(row[2]) for row in rows)),
        'cpu_after_counts': dict(Counter(str(row[3]) for row in rows)),
        'miss_excerpts_first_12_only': [{'absolute_callback_index_0': i,
            'values': rows[i]} for i in misses[:12]],
        'all_raw_rows_and_all_misses_retained_locally': True,
        'endpoint_observations_do_not_establish_scheduling_cause': True}


class Archive:
    """Only this experiment's named destinations and scalar projections."""
    def __init__(self, staging, named_text_inputs):
        self.roots = {key: staging/key for key in DESTINATIONS}
        self.named_text_inputs = named_text_inputs
        self.copies = []
        for path in self.roots.values():
            path.mkdir()

    def save(self, side, name, value):
        target = self.roots[side]/name
        if '..' in Path(name).parts or target.exists():
            raise ValueError('Fresh named archive destination required: '+name)
        write_json(target, value)

    def copy(self, source, side, name, expected=None):
        source = Path(source)
        row = ident(source)
        expected = expected or self.named_text_inputs.get(str(source))
        if not expected or row['sha256'] != expected:
            raise ValueError('Named source hash changed: '+str(source))
        if source.suffix not in ALLOWED_TEXT:
            raise ValueError('Only named source/receipt text may be copied')
        if source.suffix == '.hpp' and not source.is_relative_to(DEFAULT/'fixtures/poison'):
            raise ValueError('Only owned poison fixtures, never shared headers, may be copied')
        text = source.read_text()
        if '\0' in text or FORBIDDEN_REFERENCE.search(text):
            raise ValueError('Nontext or excluded source reference')
        if source.suffix == '.csv':
            rows = list(csv.reader(io.StringIO(text)))
            if len(text.encode()) > 100000 or len(rows) > 4097 or any(len(row) > 32 for row in rows):
                raise ValueError('Only tiny scalar audit CSV tables may be archived')
        target = self.roots[side]/name
        if '..' in Path(name).parts or target.exists():
            raise ValueError('Fresh named text destination required')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        self.copies.append({'source': row, 'archive':
            str(DESTINATIONS[side]/name), 'archive_sha256': sha256(target)})

    def platform(self, study, label, directory, process_path, plan_path):
        """Archive failures as failures; raw JSON stays at its exact indexed path."""
        process = load(process_path)
        summary_path = directory/'summary.json'
        summary = load(summary_path)
        plan = load(plan_path)
        if process.get('returncode') is None or summary.get('ended_unix') is None:
            raise ValueError('An active/incomplete process must never be archived')
        if process.get('artifact', {}).get('sha256') != sha256(summary_path):
            raise ValueError('Final process/summary hash mismatch')
        if summary['plan']['sha256'] != sha256(plan_path):
            raise ValueError('Final summary/plan hash mismatch')
        index = {}
        for relative, digest in process['evidence_files'].items():
            path = directory/relative
            if '..' in Path(relative).parts or path.suffix != '.json':
                raise ValueError('Unexpected local result index entry')
            row = ident(path)
            if row['sha256'] != digest:
                raise ValueError('Completed raw JSON changed: '+str(path))
            index[relative] = row
        if index.get('summary.json', {}).get('sha256') != sha256(summary_path):
            raise ValueError('The final process index must bind its summary')
        prefix = study+'/'+label
        compact_records = []
        for case in plan['cases']:
            cid = case['id']
            names = [cid+'-'+role+'-preflight.json' for role in
                     ('reference', 'pin17-reference', 'candidate')]
            names += [cid+'-pair'+str(pair)+'-'+role+'.json'
                for pair, order in enumerate(plan['orders']) for role in order]
            for name in names:
                if name not in index:
                    continue
                raw = load(directory/name)
                metadata = raw['metadata']
                compact_records.append({'record': index[name], 'argv': raw['argv'],
                    'own': raw['own'], 'metadata': {k: v for k, v in metadata.items()
                        if k not in ('callbacks', 'cpu_boundaries')},
                    'clocks': clock_counts(metadata, plan['deadline_seconds'])})
        qualities = {}
        for case in plan['cases']:
            relative = 'numerical-quality/'+case['id']+'-quality.json'
            if relative not in index:
                continue
            q = load(directory/relative)
            qualities[case['id']] = {'record': index[relative], 'case': q['case'],
                'reference_context': q['reference_context'], 'pass': q['pass'],
                'exact_complete_output_descriptive_only': q['exact_complete_output'],
                'numeric': numeric_scalars(q['numeric']),
                'spectral': spectral_scalars(q['spectral']), 'limits': q['limits'],
                'harmonic_metric_scope': {
                    'full_nested_harmonic_errors_and_gains_local_record': index[relative],
                    'full_nested_harmonics_preserved_locally': True,
                    'compact_archive': 'Gate outcomes and worst active-delta/inactive-ceiling scalar witnesses per region/channel; full nested values remain indexed locally.'}}
        timing_order = plan['timing_case_order']
        completed = list(summary.get('comparisons', {}))
        attempted = summary.get('recorded_timing_case_starts', [])
        self.save('evidence', prefix+'/summary.json', {
            'original_summary': ident(summary_path), 'plan': ident(plan_path),
            'process': ident(process_path), 'actual_process_exit': process['returncode'],
            'outcome': {key: summary.get(key) for key in SUMMARY_KEYS},
            'observer_calibration': summary.get('observer_calibration'),
            'device_metadata': summary.get('device'),
            'preflights': summary.get('preflights'),
            'numerical_quality': summary.get('numerical_quality'),
            'per_case_cohorts': summary.get('comparisons', {}),
            'six_pair_statistics': summary.get('pairs', {}),
            'completed_six_pair_cases': completed,
            'attempted_timing_cases': attempted,
            'not_started_timing_cases': [cid for cid in timing_order if cid not in attempted],
            'not_completed_timing_cases': [cid for cid in timing_order if cid not in completed],
            'original_prospective_untimed_list':
                (summary.get('prospective_early_stop') or {}).get('remaining_cases_not_timed'),
            'raw_record_count': len(index), 'no_untimed_case_receives_admission': True,
            'scope': 'Archived outcome only; does not independently requalify or alter gates.'})
        self.save('evidence', prefix+'/commands-own-clocks.json', compact_records)
        self.save('evidence', prefix+'/quality-scalars.json', qualities)
        self.save('evidence', prefix+'/local-record-index.json', {'root': str(directory),
            'records': index, 'full_raw_reports_retained_locally': True,
            'scope': 'Exact process-captured JSON set; later independent audits are bound separately.',
            'dense_callback_support_spectral_arrays_not_copied': True,
            'nothing_deleted': True})
        return {'summary': ident(summary_path), 'process': ident(process_path),
                'status': summary['status'], 'actual_process_exit': process['returncode']}

    def source_reconstruction(self, base_commit, binding):
        baseline = load(OUT/'baseline-source14.json')
        if base_commit != BASE:
            raise ValueError('The sole source14 base must be the full db261ca commit')
        source_maps = binding['source_files']
        old = load(ROOT/'research/fft-pitch-runs/tested-source-map.json')
        if old['projects']['reference']['source_headers'] != source_maps['reference']:
            raise ValueError('Original17 reconstruction map changed')
        reference = old['projects']['reference']['reconstruction_files']
        for row in reference.values():
            if sha256(ROOT/row['archive']) != row['sha256']:
                raise ValueError('Durable original17 source anchor changed')
        current = {}
        snapshot = Path(binding['source_roots']['candidate'])
        for name, digest in source_maps['candidate'].items():
            if sha256(snapshot/name) != digest:
                raise ValueError('Frozen tested source14 changed')
            if baseline['source14'][name] == digest:
                current[name] = {'base_commit': base_commit,
                    'repository_path': 'plugins/VoxShift/src/'+name, 'sha256': digest}
            else:
                destination = 'tested-source/current-overlay/'+name
                self.copy(snapshot/name, 'research', destination, digest)
                current[name] = {'archive': str(DESTINATIONS['research']/destination),
                                 'sha256': digest}
        self.save('research', 'tested-source/reconstruction.json', {
            'sole_consumer_base_commit': base_commit,
            'baseline14': baseline['source14'], 'current14': source_maps['candidate'],
            'current14_reconstruction': current, 'original17_reference': reference,
            'shared_pin': PIN, 'shared_header_hashes': binding['shared_headers'],
            'shared_implementation_not_vendored': True,
            'branch_HEAD_is_not_the_source14_base': True,
            'source_only_prior_proposal_is_separate': True})

    def Studio(self, owner):
        if Path(owner['path']) != STUDIO/'receipt.json':
            raise ValueError('Only the named finalized Studio28 owner receipt is admitted')
        bound(owner)
        receipt = load(STUDIO/'receipt.json')
        if receipt['toolchain']['source_commit'] != PIN:
            raise ValueError('Studio28 source/package identity differs')
        for name in STUDIO_TEXT_NAMES:
            self.copy(STUDIO/name, 'evidence', 'Studio28/'+name)
        local_index = {name: ident(STUDIO/name) for name in STUDIO_LOCAL_INDEX_NAMES}
        closure = load(STUDIO/'records/dependency-closure.json')
        commands = load(STUDIO/'records/compile_commands.json')
        if sha256(STUDIO/'records/compile_commands.json') != closure['compile_commands_sha256']:
            raise ValueError('Studio compile/dependency closure binding changed')
        before = load(STUDIO/'records/source-binding-before.json')
        after = load(STUDIO/'records/source-binding-after.json')
        if before['source14'] != after['source14'] or before['host_test_sha256'] != after['host_test_sha256'] or before['headers'] != after['headers']:
            raise ValueError('Studio owner source postcheck differs')
        for relative, digest in before['source_files'].items():
            if sha256(ROOT/relative) != digest:
                raise ValueError('Named Studio adapter/control/state source changed since owner binding')
        self.save('evidence', 'Studio28/source-binary-dependency-closure.json', {
            'owner': ident(STUDIO/'receipt.json'), 'source14': before['source14'],
            'adapter_fixture_control_state_source_hashes': before['source_files'],
            'owner_after_record_checks': ['source14', 'host_test_sha256', 'headers'],
            'named_adapter_sources_match_before_at_archive_time': True,
            'candidate_artifact_identities_only_not_copied': receipt['candidate_artifacts'],
            'native_and_vst3_public_C_exports': receipt['exports'],
            'dependency_counts': {key: closure[key] for key in
                ('file_count', 'native_dependency_count', 'vst_dependency_count')},
            'compiled_shared_headers': closure['shared_headers_from_published_env_only'],
            'native_compile_argv': closure['native_compile_argv'],
            'native_dependency_query_argv': closure['native_dependency_query_argv'],
            'plugin_compile_commands': [row for row in commands if str(ROOT) in row.get('file', '')],
            'full4315_file_closure_and_all_compile_commands_local_index': local_index,
            'full_local_dependency_records_not_deleted': True,
            'limits': receipt['limits']})
        for name in STUDIO_SOURCE_NAMES:
            path = ROOT/name
            expected = before['host_test_sha256'] if name == 'tests/test_vst3_host.py' else before['source_files'][name]
            self.copy(path, 'research', 'Studio28/recipes/'+name, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--completed-inputs', type=Path, required=True)
    parser.add_argument('--code-review', type=Path, required=True)
    args = parser.parse_args()
    completed = load(args.completed_inputs)
    review = load(args.code_review)
    if completed.get('schema') != 'voxshift-render28-completed-archive-inputs-v1' or \
            completed.get('quiet_window_active') is not False or \
            completed.get('all_archive_inputs_finalized') is not True:
        raise ValueError('Root final completed-input/end-of-window receipt required')
    if review.get('approved_for_archive_execution') is not True or \
            review.get('archive_source_sha256') != sha256(Path(__file__)):
        raise ValueError('Actual current archiver source approval is required')
    if completed.get('production_default_promotion') is not False or \
            not completed.get('GCC_CI_red_blocker'):
        raise ValueError('Shared28 GCC/default-contraction promotion blocker must remain explicit')
    if toolchain().get('source_commit') != PIN:
        raise ValueError('Use the bound published28 interpreter; no environment upgrade')
    if set(completed['studies']) != set(STUDIES):
        raise ValueError('Both separate study dispositions are mandatory')
    if any(path.exists() for path in DESTINATIONS.values()):
        raise FileExistsError('Fresh render-fft-runs archive roots required; no refresh/overwrite')
    with audio_workspace() as temporary:
        archive = Archive(Path(temporary), completed['named_text_inputs'])
        for name in ROOT_SOURCE_NAMES:
            archive.copy(OUT/name, 'research', 'source-preparation/'+name)
        for name in PROPOSAL_NAMES:
            archive.copy(OUT/'history'/name, 'research', 'unexecuted-prior-proposal/'+name)
        archive.save('research', 'unexecuted-prior-proposal/status.json', {
            'source_only_proposal': True, 'not_the_tested_source14': True})
        outcomes = {}
        first_binding = None
        for name, study in STUDIES.items():
            selected = completed['studies'][name]
            for key, filename in (('source_binding', 'source-binding28.json'),
                    ('execution_binding', 'execution-binding28.json'),
                    ('published_binding', 'published-binding28.json'),
                    ('native_admission', 'native-admission28.json')):
                if Path(selected[key]['path']) != study/filename:
                    raise ValueError('Unexpected named finalized study binding')
                bound(selected[key])
            binding = load(study/'source-binding28.json')
            if binding['shared_pin'] != PIN or len(binding['shared_headers']) != 61:
                raise ValueError('Bound shared28 source/header identity changed')
            execution = load(study/'execution-binding28.json')
            published = load(study/'published-binding28.json')
            execution_id = ident(study/'execution-binding28.json')
            native_admission = load(study/'native-admission28.json')
            bound(native_admission['source_process'])
            for relative, digest in execution['recipes'].items():
                if sha256(study/relative) != digest:
                    raise ValueError('Executed recipe/source binding changed')
            for relative, digest in published['post_binding_files'].items():
                if sha256(study/relative) != digest:
                    raise ValueError('Published bound preparation changed')
            first_binding = first_binding or binding
            for recipe in RECIPE_NAMES:
                archive.copy(study/recipe, 'research', name+'/bound-recipes/'+recipe,
                             published['post_binding_files'][recipe])
            for relative, digest in load(study/'preparation-manifest28.json')['files'].items():
                old = study/'prospective-snapshots'/relative
                path = old if old.is_file() else study/relative
                archive.copy(path, 'research', name+'/prospective-recipes/'+relative, digest)
            artifact_hashes = {'preparation-manifest28.json': published['prepared_manifest']['sha256'],
                'published-binding28.json': selected['published_binding']['sha256'],
                'execution-binding28.json': selected['execution_binding']['sha256'],
                'source-binding28.json': execution['recipes']['source-binding28.json'],
                'source-comparison28.json': published['post_binding_files']['source-comparison28.json'],
                'native-admission28.json': selected['native_admission']['sha256']}
            for stage in PROCESS_STAGES:
                process = load(study/('process-'+stage+'28.json'))
                if process['execution_binding']['sha256'] != execution_id['sha256']:
                    raise ValueError('Actual stage used a different execution binding')
                if process.get('artifact'):
                    bound(process['artifact'])
                    artifact_hashes[Path(process['artifact']['path']).name] = process['artifact']['sha256']
                archive.copy(study/('process-'+stage+'28.json'), 'evidence',
                             name+'/processes/process-'+stage+'28.json')
            native_summary = load(study/'native-preflights28/summary.json')
            artifact_hashes['native-plan28.json'] = native_summary['plan']['sha256']
            for receipt in BINDING_NAMES:
                archive.copy(study/receipt, 'evidence', name+'/bindings/'+receipt,
                             artifact_hashes[receipt])
            outcomes[name] = {'native': archive.platform(name, 'native',
                study/'native-preflights28', study/'process-native-preflights28.json',
                study/'native-plan28.json')}
            device = selected['device']
            if device['state'] == 'not-run':
                if not device.get('reason'):
                    raise ValueError('Unexecuted device study requires an explicit reason')
                outcomes[name]['device'] = device
            elif device['state'] == 'completed':
                for key in ('summary', 'process', 'plan'):
                    bound(device[key])
                if Path(device['summary']['path']).parent != study/'device28':
                    raise ValueError('Only the named frozen study device root is admitted')
                if load(device['process']['path'])['execution_binding']['sha256'] != execution_id['sha256']:
                    raise ValueError('Device process used a different execution binding')
                outcomes[name]['device'] = archive.platform(name, 'device', study/'device28',
                    Path(device['process']['path']), Path(device['plan']['path']))
                archive.copy(device['plan']['path'], 'evidence', name+'/bindings/device-plan28.json')
                archive.copy(device['process']['path'], 'evidence', name+'/processes/process-device28.json')
            else:
                raise ValueError('Device disposition must be completed or explicitly not-run')
            expected_root_records = set(ROOT_STUDY_RECORDS) if device['state'] == 'completed' else set()
            if set(selected['root_records']) != expected_root_records:
                raise ValueError('Root research/cost/refused-admission records must all be retained')
            for filename in selected['root_records']:
                row = selected['root_records'][filename]
                if Path(row['path']) != study/filename:
                    raise ValueError('Unexpected root study record path')
                bound(row)
                archive.copy(row['path'], 'evidence', name+'/root-records/'+filename, row['sha256'])
            if device['state'] == 'completed':
                refusal = load(study/'process-admit-device28.json')
                if refusal.get('returncode') in (None, 0) or refusal.get('expected_refusal') is not True or refusal.get('CPU_admitted') is not False:
                    raise ValueError('Failed CPU-admission refusal must remain a failed result')
                if refusal['log']['sha256'] != selected['root_records']['process-admit-device28.log']['sha256']:
                    raise ValueError('Refusal process/log binding changed')
                cost = load(study/'root-cost-read28.json')
                if cost['source_process']['sha256'] != device['process']['sha256'] or cost['summary']['sha256'] != device['summary']['sha256']:
                    raise ValueError('Root final cost/process identity changed')
            for row in selected['independent_reviews']:
                bound(row)
                archive.copy(row['path'], 'evidence', name+'/reviews/'+row['archive_name'], row['sha256'])
        archive.source_reconstruction(completed['consumer_base_commit'], first_binding)
        for name in DEFAULT_NAMES:
            side = 'research' if name.endswith(('.py', '.md')) else 'evidence'
            archive.copy(DEFAULT/name, side, 'default28/'+name)
        for relative, row in load(DEFAULT/'source-binding28.json')['fixtures'].items():
            archive.copy(row['path'], 'research', 'default28/'+relative, row['sha256'])
        default = load(DEFAULT/'result28.json')
        archive.save('evidence', 'default28/exact-output-layout-summary.json', {
            'local_full_result': ident(DEFAULT/'result28.json'),
            'status': default['status'], 'passed': default['passed'],
            'pin': default['pin'], 'source_binding': default['source_binding'],
            'compiler': default['compiler'], 'compiler_flags': default['compiler_flags'],
            'preprocessor': default['preprocessor'],
            'layouts': {fp: {name: program_scalars(row) for name, row in rows.items()}
                        for fp, rows in default['layouts'].items()},
            'render_full_outputs': {fp: program_scalars(row)
                        for fp, row in default['render_full_outputs'].items()},
            'Studio_full_outputs': {fp: {name: program_scalars(row)
                        for name, row in rows.items()}
                        for fp, rows in default['Studio_full_outputs'].items()},
            'scope': default['scope'], 'temporary_cleanup': default['temporary_cleanup']})
        # The Studio owner supplies one named final receipt; source, binary
        # identities and local dependency closure use the fixed path maps above.
        archive.Studio(completed['Studio28']['owner_receipt'])
        for row in completed['independent_reviews_and_shared_CI']:
            bound(row)
            archive.copy(row['path'], 'evidence', 'independent-and-CI/'+row['archive_name'], row['sha256'])
        archive.save('research', 'upstream-shared.json', {
            'pin': PIN, 'version': '1.2.0.dev28',
            'API': 'https://github.com/freqheads/dsp-lab/blob/'+PIN+'/docs/RUNTIME_DSP.md',
            'commit': 'https://github.com/freqheads/dsp-lab/commit/'+PIN,
            'shared_header_hashes': first_binding['shared_headers'],
            'shared_headers_or_implementation_copied': False,
            'quality_function_bindings_only': first_binding['quality_source_bindings']})
        archive.save('evidence', 'summary.json', {
            'schema': 'voxshift-render28-compact-archive-v1', 'shared_pin': PIN,
            'study_outcomes': outcomes, 'completed_input_receipt': ident(args.completed_inputs),
            'code_review': ident(args.code_review),
            'production_default_promotion': False,
            'GCC_CI_red_blocker': completed['GCC_CI_red_blocker'],
            'main_or_default_status_unchanged': True,
            'scope': 'Declared source-bound research evidence only; no listening/physical-delay/default promotion.',
            'raw_metadata_retained_local_exact_index': True, 'nothing_deleted': True})
        archive.copy(Path(__file__), 'research', 'archive_render28.py')
        archive.copy(OUT/'ARCHIVE-RENDER28.md', 'research', 'README.md')
        archive.save('evidence', 'copy-provenance.json', archive.copies)
        for side, directory in archive.roots.items():
            for path in directory.rglob('*'):
                if not path.is_file():
                    continue
                text = path.read_text()
                if path.suffix not in ALLOWED_TEXT or '\0' in text or FORBIDDEN_REFERENCE.search(text):
                    raise ValueError('Archive must contain approved source/scalar text only')
            hashes = bundle_hashes(directory)
            write_json(directory/'manifest.json', {'excludes_only': 'manifest.json',
                'files': {name: {'sha256': digest, 'bytes': (directory/name).stat().st_size}
                          for name, digest in hashes.items()}})
        # Publication is text-only and happens only after all completed inputs
        # have been checked and both new compact trees have been staged.
        for side, destination in DESTINATIONS.items():
            shutil.copytree(archive.roots[side], destination)
        print(json.dumps({'research': str(DESTINATIONS['research']),
            'evidence': str(DESTINATIONS['evidence']), 'nothing_deleted': True,
            'production_default_promotion': False}))


if __name__ == '__main__':
    main()
