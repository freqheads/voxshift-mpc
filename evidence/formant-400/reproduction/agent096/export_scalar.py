#!/usr/bin/env python3
"""Allowlist-only public F400 evidence export; reads retained local results."""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path('/private/tmp/voxshift-formant-400')
SCRATCH = Path('/private/tmp/voxshift-f400-agent096')
REPORT = Path('/private/tmp/voxshift-f400-validation-report.json')
CORE = Path('/private/tmp/voxshift-f400-validation-report-core.json')
AUDIT = SCRATCH/'independent-audit.json'
TARGET = ROOT/'evidence/formant-400'
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def scalar_row(row, classes):
    probe = row['id'].split('/')[0]
    return {'id': row['id'], 'probe': probe, 'class': classes[probe],
            'formant': row['settings']['Formant'],
            'settings': copy.deepcopy(row['settings']),
            'reference_readback': copy.deepcopy(row['reference_settings']),
            **{view: copy.deepcopy(row[view]) for view in VIEWS}}


def inspect_public(value):
    """Public rows may contain generic probe IDs, no source/file identities."""
    forbidden_keys = {'path', 'source', 'source_path', 'source_sha256', 'source_archive',
                      'user_inputs', 'inputs', 'prepared_id', 'prepared_path', 'prepared_sha256',
                      'private_manifest_path', 'private_manifest_sha256', 'reference_path',
                      'frozen_root', 'execution_manifest', 'execution_manifest_identity',
                      'external_candidate_source_files', 'dependency_files', 'source_project',
                      'binary', 'build_provenance', 'reference_sha256', 'output'}
    if isinstance(value, dict):
        assert not forbidden_keys.intersection(value), forbidden_keys.intersection(value)
        for item in value.values():
            inspect_public(item)
    elif isinstance(value, list):
        for item in value:
            inspect_public(item)
    elif isinstance(value, str):
        assert '/private/' not in value and '/Users/' not in value and '/Library/' not in value


def main():
    destinations = [TARGET/'fresh-validation.json', TARGET/'agent096-report.json', TARGET/'agent096-report.md']
    for path in destinations:
        assert not path.exists() and not path.is_symlink(), str(path)
    report = read(REPORT); audit = read(AUDIT)
    assert report['completed'] is True and audit['completed'] is True
    assert audit['status'] == 'independent_audit_passed'
    assert [candidate['id'] for candidate in report['candidates']] == ['S003', 'S007', 'R067']
    identities = {'full_local_report_sha256': sha(REPORT), 'full_local_core_report_sha256': sha(CORE),
                  'full_local_independent_audit_sha256': sha(AUDIT),
                  'independent_audit_script_sha256': sha(SCRATCH/'verify_f400.py'),
                  'wrapper_sha256': sha(ROOT/'comparison/formant300_validation.py'),
                  'core_adapter_sha256': sha(ROOT/'comparison/formant200_validation.py')}
    matrix = {'sample_rate_hz': 48000, 'block_frames': 128,
              'formants_semitones': [-12, -6, -3, 0, 3, 6, 12],
              'natural_input_count': 6, 'diagnostic_input_count': 2,
              'case_count_per_processor': 56, 'primary_case_count_per_finalist': 36,
              'primary_view': 'fixed_delay', 'natural_neutral_primary_weight': 0,
              'diagnostic_primary_weight': 0}
    acceptance = {'comparators': ['original', 'B088'],
                  'both_primary_component_means_strictly_less_than_zero': True,
                  'each_primary_case_component_regression_at_most_db': 1.0,
                  'missing_nonfinite_or_error_case_blocks_qualification': True,
                  'unchanged_predeclared_criteria': True}
    comparators = {}
    first = report['candidates'][0]
    for name in ('original', 'B088'):
        summary = read(Path('/private/tmp/voxshift-f400-execution.json'))['comparators'][name]
        baseline = read(Path(summary['path']))
        comparators[name] = {'case_count': 56, 'calibration': copy.deepcopy(baseline['calibration']),
                             'rows': [scalar_row(row, report['classes']) for row in baseline['rows']]}
    candidates = []
    table = []
    for candidate in report['candidates']:
        identifier = candidate['id']
        item = {'id': identifier, 'case_count': candidate['case_count'],
                'all_core_metrics_finite': candidate['all_core_metrics_finite'],
                'calibration': copy.deepcopy(candidate['calibration']),
                'aggregate': copy.deepcopy(candidate['aggregate']),
                'engineering_assessment': copy.deepcopy(candidate['engineering_assessment']),
                'criterion_failures': copy.deepcopy(audit['candidates'][identifier]['criterion_failures']),
                'all_formants_descriptive': copy.deepcopy(audit['candidates'][identifier]['all_formants_descriptive']),
                'per_probe_direction': copy.deepcopy(audit['candidates'][identifier]['per_probe_direction']),
                'rows': []}
        for row in candidate['rows']:
            current = scalar_row(row['candidate'], report['classes'])
            current['delta'] = copy.deepcopy(row['delta'])
            item['rows'].append(current)
        candidates.append(item)
        for name in ('original', 'B088'):
            primary = candidate['aggregate']['fixed_delay'][name]['natural']['shifted']
            table.append({'candidate': identifier, 'comparator': name, 'primary_case_count': 36,
                          'mean_residual_change_db': primary['mean_change_db'][METRICS[0]],
                          'mean_spectral_change_db': primary['mean_change_db'][METRICS[1]],
                          'mixed_mean_change_db': primary['mixed_mean_db'],
                          'worst_residual_change_db': primary['worst'][METRICS[0]]['change_db'],
                          'worst_residual_case': primary['worst'][METRICS[0]]['id'],
                          'worst_spectral_change_db': primary['worst'][METRICS[1]]['change_db'],
                          'worst_spectral_case': primary['worst'][METRICS[1]]['id'],
                          **copy.deepcopy(candidate['engineering_assessment']['comparators'][name]),
                          'qualifies_against_both_comparators': candidate['engineering_assessment']['meets_criteria']})
    public = {'schema': 'voxshift-f400-public-fresh-validation-v1', 'agent': 96,
              'status': 'completed', 'completed': True, 'validator_attempts': 1, 'retries': 0,
              'finalists_frozen_before_reserved_access': ['S003', 'S007', 'R067'],
              'matrix': matrix, 'acceptance': acceptance,
              'full_local_artifact_hashes': identities,
              'independent_audit': {'status': audit['status'],
                                    'verified_file_identity_count': audit['verified_file_identity_count'],
                                    'counts': copy.deepcopy(audit['counts']),
                                    'all_absolute_views_recomputed': True,
                                    'all_deltas_groups_guards_recomputed': True,
                                    'readbacks_lengths_fixed_calibration_and_audio_identities_verified': True,
                                    'runtime_source_build_hashes_verified_before_and_after': True,
                                    'core_and_wrapper_report_equality_verified': True},
              'comparators': comparators, 'candidates': candidates,
              'primary_table': table,
              'descriptive_assessment_order': copy.deepcopy(report['descriptive_assessment_order']),
              'original_comparator_descriptive_eligible_order': audit['original_comparator_descriptive_order'],
              'decision': {'qualifying_finalists': [], 'research_incumbent': 'B088',
                           'production': 'released original/default remains unchanged',
                           'promotion_or_deployment': False},
              'limitations': ['Measurements supply no listening, sonic-identity, perceptual-equivalence, MPC, deployment or release verdict.',
                              'The six source-family labels do not establish independent singers, recording sessions or library origins.',
                              'Natural and diagnostic neutral cases and shifted diagnostics have zero primary weight.',
                              'Small metric differences are descriptive engineering evidence; the +1 dB guard is not an audibility threshold.'],
              'privacy': 'Source identities, individual input hashes, audio, private execution metadata and absolute paths remain local.'}
    inspect_public(public)
    write_new(destinations[0], public)
    summary = {'schema': 'voxshift-f400-agent096-report-v1', 'agent': 96,
               'status': 'completed', 'completed': True,
               'validator_attempts': 1, 'retries': 0, 'candidate_cases_completed': 168,
               'matrix': matrix, 'acceptance': acceptance, 'primary_table': table,
               'independent_audit': copy.deepcopy(public['independent_audit']),
               'full_local_artifact_hashes': identities,
               'fresh_validation_scalar_evidence_sha256': sha(destinations[0]),
               'qualification': {candidate['id']: candidate['engineering_assessment']['meets_criteria']
                                 for candidate in report['candidates']},
               'qualifying_finalists': [], 'research_incumbent': 'B088',
               'released_original_unchanged': True, 'source_or_protocol_edits': False,
               'plugin_installations': 0, 'finalist_replacements': 0,
               'result': 'No frozen finalist qualifies under the unchanged predeclared engineering criteria.',
               'limitations': copy.deepcopy(public['limitations']), 'privacy': public['privacy']}
    inspect_public(summary)
    write_new(destinations[1], summary)
    lines = ['# F400 agent 096 independent frozen-finalist validation', '',
             'No frozen finalist qualifies under the unchanged predeclared engineering criteria. '
             'S003, S007 and R067 each completed all 56 cases in one validator attempt. '
             'No retries, tuning, replacement, reselection, source/protocol edits or installation occurred.', '',
             'The primary endpoint is the fixed-neutral-offset view on 36 natural shifted cases per finalist. '
             'Both component means must be strictly below zero against both original and B088; '
             'every natural shifted component change must also be at most +1 dB against each comparator. '
             'The two diagnostics and neutral cases have zero primary weight. Lower changes improve.', '',
             '| Finalist | Comparator | Mean residual Δ dB | Mean spectral Δ dB | Worst residual Δ dB | Worst spectral Δ dB | Means pass | Case guard passes |',
             '| --- | --- | ---: | ---: | ---: | ---: | --- | --- |']
    for row in table:
        lines.append('| {candidate} | {comparator} | {mean_residual_change_db:+.6f} | {mean_spectral_change_db:+.6f} | '
                     '{worst_residual_change_db:+.6f} | {worst_spectral_change_db:+.6f} | {means} | {guard} |'.format(
                         **row, means='yes' if row['both_primary_components_improve'] else 'no',
                         guard='yes' if row['all_natural_shifted_regressions_at_most_1db'] else 'no'))
    lines += ['', 'S003 and R067 improve both primary component means against both comparators but fail '
              'the individual-case guard against both. S007 fails the original-comparator case guard; '
              'its B088 spectral mean increases by 0.018846 dB. There are no qualifying finalists to rank. '
              'B088 remains the research incumbent and the released original/default remains in production.', '',
              'The independent audit passed: 3,622 file identities, 280 matrix rows, 285 native/reference '
              'capture pairs including calibrations, 560 recomputed absolute metric views and 1,344 '
              'component deltas. It checked all scalar groups and guards, raw/fixed measurements, '
              'physical controls/readbacks, finite stereo lengths, reported latency, independently '
              'measured neutral-impulse offsets, unchanged reference bytes, source/build/runtime identities, '
              'and final/core report equality. Finalists reused the completed single reference campaign.', '',
              'The public scalar evidence retains every raw/fixed absolute metric component, delta, '
              'aggregate, neutral/diagnostic result, per-input/direction group and qualification failure. '
              'Source identities, individual input hashes, audio, private execution metadata and absolute '
              'paths remain local.', '',
              '| Retained local artifact | SHA-256 |', '| --- | --- |',
              '| Full validator report | `'+identities['full_local_report_sha256']+'` |',
              '| Core report | `'+identities['full_local_core_report_sha256']+'` |',
              '| Independent audit | `'+identities['full_local_independent_audit_sha256']+'` |', '',
              'Public scalar evidence SHA-256: `'+sha(destinations[0])+'`.', '',
              'These measurements provide no listening, sonic-identity, perceptual-equivalence, MPC, '
              'deployment or release verdict. The +1 dB engineering guard is not an audibility threshold.', '']
    text = '\n'.join(lines)
    assert '/private/' not in text and '/Users/' not in text and '/Library/' not in text
    with destinations[2].open('x') as stream:
        stream.write(text)
    print(json.dumps({'status': 'public_scalar_exports_written',
                      'files': [{'file': path.name, 'sha256': sha(path)} for path in destinations],
                      'full_local_artifact_hashes': identities, 'primary_table': table}, indent=2))


if __name__ == '__main__':
    main()
