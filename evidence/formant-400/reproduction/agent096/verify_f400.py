#!/usr/bin/env python3
"""Read-only F400 post-run audit. Never invoke on F400 artifacts before root go.

This script does not import a host or plugin. The only shared measurement code
used is the sealed DSP Lab float32 reader and unchanged waveform comparator.
All matrix, delta, grouping, acceptance, ordering and evidence checks below are
independent of formant200_validation/formant300_validation.
"""
import argparse
from collections import Counter
from functools import cmp_to_key
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
import traceback

FORMANTS = (-12, -6, -3, 0, 3, 6, 12)
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')
PARAMETERS = [('Output', -24, 12), ('Pitch', -12, 12), ('Formant', -12, 12),
              ('Link', 0, 1), ('Mode', 0, 2), ('Drive', 0, 100),
              ('Mix', 0, 100), ('Bypass', 0, 1)]
PRIVATE_SHA = 'f6e871466514f919e6168cc15daf94c8c67f318880926c716b8b6776825b949f'
VERIFIED = {}
COUNTS = Counter()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def reject_constant(value):
    raise ValueError('Nonfinite JSON constant: ' + value)


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key: ' + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(Path(path).read_text(), parse_constant=reject_constant,
                      object_pairs_hook=no_duplicate_keys)


def check_file(path, expected):
    path = Path(path).resolve(strict=True)
    require(path.is_file(), 'Not a file: ' + str(path))
    require(isinstance(expected, str) and len(expected) == 64,
            'Malformed SHA-256 identity: ' + str(path))
    previous = VERIFIED.get(str(path))
    require(previous is None or previous == expected,
            'Conflicting identities: ' + str(path))
    if previous is None:
        require(digest(path) == expected, 'Hash mismatch: ' + str(path))
        VERIFIED[str(path)] = expected
    return path


def record(entry):
    return check_file(entry['path'], entry['sha256'])


def bundle(path):
    path = Path(path).resolve(strict=True)
    files = sorted(item for item in path.rglob('*') if item.is_file()) if path.is_dir() else [path]
    return {str(item.relative_to(path)) if path.is_dir() else item.name: digest(item) for item in files}


def equal(actual, expected, label, numeric_tolerance=False):
    """Compare all fields; booleans remain distinct from numbers."""
    if isinstance(actual, bool) or isinstance(expected, bool):
        valid = type(actual) is type(expected) and actual == expected
    elif isinstance(actual, dict) and isinstance(expected, dict):
        require(actual.keys() == expected.keys(), label + ': dictionary fields differ')
        for key in expected:
            equal(actual[key], expected[key], label + '/' + str(key), numeric_tolerance)
        return
    elif isinstance(actual, list) and isinstance(expected, list):
        require(len(actual) == len(expected), label + ': list lengths differ')
        for index, (left, right) in enumerate(zip(actual, expected)):
            equal(left, right, label + '/' + str(index), numeric_tolerance)
        return
    elif (numeric_tolerance and isinstance(actual, (int, float))
          and isinstance(expected, (int, float))):
        valid = math.isfinite(actual) and math.isfinite(expected) and math.isclose(
            actual, expected, rel_tol=1e-12, abs_tol=1e-9)
    else:
        valid = actual == expected
    require(valid, label + ': values differ: ' + repr(actual) + ' vs ' + repr(expected))


def finite_tree(value):
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    return True


def controls(formant):
    return dict(Output=0, Pitch=0, Formant=formant, Link=0, Mode=0,
                Drive=0, Mix=100, Bypass=0)


def reference_controls(formant):
    return dict(pitch_semitones=0, formant_semitones=formant, drive=0,
                mix=100, shiftmode='Transpose', formantlink=False, bypass=False)


def case_name(formant):
    return 'formant-' + ('m' if formant < 0 else 'p') + format(abs(formant), 'g')


def matrix(summary, labels, label):
    require(summary['rate'] == 48000 and summary['block'] == 128,
            label + ': rate/block differs')
    expected = {probe + '/' + case_name(formant) for probe in labels for formant in FORMANTS}
    rows = summary['rows']
    require(summary['case_count'] == 56 and len(rows) == 56,
            label + ': expected 56 rows')
    require({row['id'] for row in rows} == expected, label + ': matrix differs')
    require(finite_tree(rows), label + ': nonfinite scalar evidence')
    for row in rows:
        formant = row['settings']['Formant']
        equal(row['settings'], controls(formant), label + '/' + row['id'] + '/settings')
        equal(row['reference_settings'], reference_controls(formant),
              label + '/' + row['id'] + '/reference_settings')
        require(row['id'].split('/')[1] == case_name(formant), label + ': physical formant differs')
        require(row['path'] == row['id'], label + ': case path differs')
        for view in VIEWS:
            for metric in METRICS:
                value = row[view][metric]
                require(not isinstance(value, bool) and isinstance(value, (int, float))
                        and math.isfinite(value), label + ': invalid absolute core metric')
    COUNTS['matrix_rows'] += 56
    return {row['id']: row for row in rows}


def group(rows, view, comparator):
    require(bool(rows), 'Empty result group')
    values = {metric: [row['delta'][view][comparator][metric] for row in rows]
              for metric in METRICS}
    means = {metric: math.fsum(items) / len(items) for metric, items in values.items()}
    return {'case_count': len(rows), 'mean_change_db': means,
            'mixed_mean_db': math.fsum(means.values()) / 2,
            'median_change_db': {metric: statistics.median(items) for metric, items in values.items()},
            'worst': {metric: max(({'id': row['id'], 'change_db': row['delta'][view][comparator][metric]}
                                  for row in rows), key=lambda item: item['change_db'])
                      for metric in METRICS},
            'regression_count': {metric: sum(value > 0 for value in items) for metric, items in values.items()},
            'improvement_count': {metric: sum(value < 0 for value in items) for metric, items in values.items()}}


def aggregates(rows, labels):
    result = {}
    for view in VIEWS:
        result[view] = {}
        for comparator in ('original', 'B088'):
            result[view][comparator] = {}
            for kind in ('natural', 'synthetic'):
                members = [row for row in rows if row['class'] == kind]
                groups = {}
                for name, predicate in [('shifted', lambda row: row['formant'] != 0),
                                        ('neutral', lambda row: row['formant'] == 0),
                                        ('negative', lambda row: row['formant'] < 0),
                                        ('positive', lambda row: row['formant'] > 0)]:
                    groups[name] = group([row for row in members if predicate(row)], view, comparator)
                groups['per_probe_shifted'] = {
                    probe: group([row for row in members if row['probe'] == probe and row['formant'] != 0],
                                 view, comparator) for probe in labels if labels[probe] == kind}
                result[view][comparator][kind] = groups
    return result


def assessment(aggregate):
    result = {}
    for comparator in ('original', 'B088'):
        primary = aggregate['fixed_delay'][comparator]['natural']['shifted']
        require(primary['case_count'] == 36, 'Primary group is not 36 cases')
        means_pass = all(value < 0 for value in primary['mean_change_db'].values())
        guards_pass = all(item['change_db'] <= 1.0 for item in primary['worst'].values())
        result[comparator] = {'both_primary_components_improve': means_pass,
                              'all_natural_shifted_regressions_at_most_1db': guards_pass,
                              'meets_engineering_criteria': means_pass and guards_pass}
    return result


def order(candidates, comparator):
    eligible = [item for item in candidates if item['engineering_assessment']['meets_criteria']]
    def keys(candidate):
        groups = candidate['aggregate']['fixed_delay'][comparator]
        natural = groups['natural']['shifted']
        return (natural['mixed_mean_db'], max(item['change_db'] for item in natural['worst'].values()),
                groups['synthetic']['shifted']['mixed_mean_db'], candidate['id'])
    def compare(left, right):
        for index, (a, b) in enumerate(zip(keys(left), keys(right))):
            if index == 0 and abs(a-b) <= 1e-9:
                continue
            if a != b:
                return -1 if a < b else 1
        return 0
    return [item['id'] for item in sorted(eligible, key=cmp_to_key(compare))]


def discover_records(value):
    """Hash explicit path/sha records and source/binary maps, without hosting."""
    if isinstance(value, list):
        for item in value:
            discover_records(item)
    elif isinstance(value, dict):
        if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
            record(value)
        for field in ('source_sha256', 'external_candidate_source_files'):
            if isinstance(value.get(field), dict):
                for path, expected in value[field].items():
                    check_file(path, expected)
        for path_field, hash_field in [('binary', 'binary_sha256'),
                                       ('private_manifest_path', 'private_manifest_sha256'),
                                       ('compiler_path', 'compiler_sha256'),
                                       ('backend_path', 'backend_sha256')]:
            if isinstance(value.get(path_field), str) and isinstance(value.get(hash_field), str):
                check_file(value[path_field], value[hash_field])
        for item in value.values():
            discover_records(item)


def verify_run(root, summary, entry, frozen, inputs, labels, original_root=None):
    """Audit all native/reference manifests, audio, calibration, and absolutes."""
    import numpy as np
    from dsp_lab.audio import read_float32_stereo
    from dsp_lab.waveform import compare
    rows = matrix(summary, labels, str(root))
    equal(summary['candidate_sha256'], entry['binary_sha256'], 'run binary')
    equal(summary['external_candidate_source_files'], entry['source_sha256'], 'run sources')
    equal(summary['candidate_build_definitions'], entry['definitions'], 'run definitions')
    equal(summary['reference_sha256'], frozen['reference_sha256'], 'run reference bundle')
    equal(summary['user_inputs'], inputs, 'run input identities')
    equal(summary['dsp_lab'], frozen['dsp_lab'], 'run DSP Lab pin')
    checkout = Path(frozen['validation_adapter']['path']).resolve().parents[1]
    for path, expected in summary['source']['files_sha256'].items():
        check_file(checkout/path, expected)
    equal(read_json(root/'calibration.json'), summary['calibration'], 'calibration file')
    run = read_json(root/'run.json')
    for key, value in run.items():
        equal(summary[key], value, 'summary/run/' + key)
    if original_root is None:
        require(summary['reference_reuse'] is None, 'Original run reused a reference')
    else:
        equal(summary['reference_reuse'],
              {'run': str(original_root), 'summary_sha256': digest(original_root/'summary.json'),
               'original_source': read_json(original_root/'summary.json')['source']}, 'reference reuse')
    prepared = [read_float32_stereo(record(item), 48000) for item in inputs]
    for index, data in enumerate(prepared):
        archived = read_float32_stereo(root/'inputs'/('user-%02d.wav' % index), 48000)
        expected = np.pad(data, ((12000, 48000), (0, 0)))
        require(np.array_equal(archived, expected), 'Archived input/pre-roll/tail differs')
    calibration = summary['calibration']
    equal(calibration['policy'], 'one neutral impulse calibration fixed across all formant settings; no per-case fitting',
          'calibration policy')
    cases = [('calibration', controls(0), root/'inputs/impulse.wav', None)]
    cases.extend((row['path'], row['settings'], root/'inputs'/(row['id'].split('/')[0]+'.wav'), row)
                 for row in summary['rows'])
    evidence = {}
    for name, settings, input_path, row in cases:
        case = root/name
        native = read_json(case/'candidate-manifest.json')
        reference = read_json(case/'reference/manifest.json')
        source = read_float32_stereo(input_path, 48000)
        candidate_audio = read_float32_stereo(case/'candidate.wav', 48000)
        reference_audio = read_float32_stereo(case/'reference/output.wav', 48000)
        require(source.shape == candidate_audio.shape == reference_audio.shape, 'Capture lengths differ: '+name)
        require(finite_tree(native) and finite_tree(reference), 'Nonfinite native manifest: '+name)
        expected_native = {'settings': settings, 'plugin_sha256': entry['binary_sha256'],
                           'input_sha256': digest(input_path), 'output_sha256': digest(case/'candidate.wav'),
                           'sample_rate': 48000, 'block_size': 128, 'frames': len(source),
                           'normalization': 'none', 'host_latency_compensation': False,
                           'reset': 'fresh instance; controls before mains-on', 'dsp_lab': frozen['dsp_lab']}
        for key, value in expected_native.items():
            equal(native[key], value, name+'/native/'+key)
        require(set(native['readback']) == set(settings), 'Native readback controls differ: '+name)
        for control, lower, upper in PARAMETERS:
            actual = native['readback'][control]
            require(abs(actual['normalized'] - (settings[control]-lower)/(upper-lower)) <= 1e-6,
                    'Native normalized readback differs: '+name+'/'+control)
            require(abs(actual['units']-settings[control]) <= 1e-4,
                    'Native physical readback differs: '+name+'/'+control)
        require(len(native['ui_snapshot']) >= len(PARAMETERS), 'Incomplete post-render parameter snapshot')
        for index, (control, lower, upper) in enumerate(PARAMETERS):
            snapshot = native['ui_snapshot'][index]
            require(snapshot['index'] == index and snapshot['name'] == control,
                    'Post-render parameter order differs: '+name)
            require(abs(snapshot['normalized']-(settings[control]-lower)/(upper-lower)) <= 1e-6,
                    'Post-render physical parameter differs: '+name+'/'+control)
        expected_reference = {'status': 'captured', 'plugin_sha256': frozen['reference_sha256'],
                              'settings': reference_controls(settings['Formant']), 'sample_rate': 48000,
                              'block_size': 128, 'normalization': 'none', 'host_latency_compensation': False,
                              'reset': 'fresh instance, reset=False', 'input_sha256': digest(input_path),
                              'output_sha256': digest(case/'reference/output.wav')}
        for key, value in expected_reference.items():
            equal(reference[key], value, name+'/reference/'+key)
        for key, expected in reference_controls(settings['Formant']).items():
            actual = reference['readback'][key]
            if isinstance(expected, (bool, str)):
                equal(actual, expected, name+'/reference/readback/'+key)
            else:
                require(not isinstance(actual, bool) and isinstance(actual, (int, float))
                        and math.isfinite(actual) and abs(actual-expected) <= .05,
                        'Reference physical readback differs: '+name+'/'+key)
        equal(native['reported_latency_samples'], calibration['reported_latency_samples']['candidate'],
              name+'/candidate reported latency')
        equal(reference['reported_latency_samples'], calibration['reported_latency_samples']['reference'],
              name+'/reference reported latency')
        if original_root is not None:
            for filename in ('reference/output.wav', 'reference/manifest.json'):
                require(digest(case/filename) == digest(original_root/name/filename),
                        'Reference campaign bytes differ: '+name+'/'+filename)
            reuse = read_json(case/'reference-reuse.json')
            equal(reuse['source_case'], str(original_root/name), 'case reference reuse source')
            equal(reuse['source_manifest_sha256'], digest(original_root/name/'reference/manifest.json'),
                  'case reference reuse manifest')
        if row is None:
            impulse = np.zeros((96000, 2), dtype='float32'); impulse[12000] = .25
            require(np.array_equal(source, impulse), 'Neutral impulse recipe differs')
            peaks = {}
            for label, audio in [('reference', reference_audio), ('candidate', candidate_audio)]:
                measured = [int(np.argmax(np.abs(audio[:, channel])))-12000 for channel in range(2)]
                require(measured[0] == measured[1] and np.max(np.abs(audio)) >= 1e-6,
                        'Invalid independent impulse measurement')
                peaks[label] = measured[0]
            equal(calibration['measured_impulse_peak_delay_samples'], peaks, 'measured calibration')
            equal(calibration['candidate_offset_frames'], peaks['candidate']-peaks['reference'], 'fixed offset')
        else:
            equal(read_json(case/'comparison.json'), row, name+'/comparison file')
            for view, offset in [('raw', 0), ('fixed_delay', calibration['candidate_offset_frames'])]:
                measured = compare(reference_audio, candidate_audio, 48000, offset)
                equal(row[view], measured, name+'/'+view+'/recomputed absolute metrics', True)
                COUNTS['absolute_views_recomputed'] += 1
        evidence[name] = {'candidate_manifest_sha256': digest(case/'candidate-manifest.json'),
                          'reference_manifest_sha256': digest(case/'reference/manifest.json'),
                          'input_sha256': digest(input_path), 'candidate_sha256': digest(case/'candidate.wav'),
                          'reference_sha256': digest(case/'reference/output.wav')}
        COUNTS['native_and_reference_capture_pairs'] += 1
    if 'verified_capture_evidence' in summary:
        equal(summary['verified_capture_evidence'], evidence, 'capture adapter evidence')
    return rows


def audit(args):
    manifest_path = args.manifest.resolve(strict=True)
    execution = read_json(manifest_path)
    frozen_path = record(execution['frozen_root']); frozen = read_json(frozen_path)
    capture = read_json(args.capture_report)
    final = read_json(args.report)
    checkpoint = read_json(Path(__file__).with_name('prepared-checkpoint.json'))
    for entry in checkpoint['must_remain_unchanged']:
        record(entry)
    require(frozen['status'] == 'frozen_before_fresh_validation', 'Missing frozen status')
    require(capture['status'] == 'completed' and capture['completed'] is True
            and capture['attempts'] == 1 and capture['reference_capture_campaigns'] == 1,
            'Capture campaign incomplete or not one attempt/campaign')
    require(capture['all_attested_unchanged'] is True
            and capture['before_attestation_count'] == capture['after_attestation_count'],
            'Capture attestation incomplete')
    equal(capture['execution_manifest_identity'], {'path': str(manifest_path), 'sha256': digest(manifest_path)},
          'capture/execution identity')
    equal(execution['private_manifest_sha256'], PRIVATE_SHA, 'execution private reservation')
    equal(frozen['private_manifest_sha256'], PRIVATE_SHA, 'sealed private reservation')
    equal(execution['validation_protocol_sha256'], frozen['validation_protocol']['sha256'], 'protocol binding')
    require(final['status'] == 'fresh_validation' and final['completed'] is True, 'Final report incomplete')
    attestation = final['f300_source_attestation']
    equal(attestation['before'], attestation['after'], 'wrapper before/after attestation')
    require(bool(attestation['before']), 'Empty wrapper attestation')
    for path, expected in attestation['before'].items():
        check_file(path, expected)
    equal(attestation['adapter_sha256'], frozen['attestation_adapter']['sha256'], 'wrapper hash')
    core_path = args.report.with_name(args.report.stem+'-core.json')
    check_file(core_path, attestation['core_report_sha256'])
    core = read_json(core_path)
    equal({key: value for key, value in final.items() if key != 'f300_source_attestation'}, core, 'wrapper/core report')
    equal(final['identity']['manifest_sha256'], digest(manifest_path), 'report execution identity')
    equal(final['identity']['frozen_root_sha256'], digest(frozen_path), 'report freeze identity')
    equal(final['identity']['adapter_sha256'], frozen['validation_adapter']['sha256'], 'core hash')
    discover_records(execution); discover_records(frozen); discover_records(capture)
    for key in ('compiler_attestation', 'comparator_development_byte_check'):
        discover_records(read_json(record(frozen[key])))
    for entry in [*frozen['comparators'].values(), *frozen['candidates']]:
        discover_records(read_json(record(entry['build_provenance'])))
    equal(bundle(frozen['reference_path']), frozen['reference_sha256'], 'current reference bundle')
    reference_root = Path(frozen['reference_path']).resolve(strict=True)
    for path, expected in frozen['reference_sha256'].items():
        check_file(reference_root/path if reference_root.is_dir() else reference_root, expected)
    expected_policy = {'rate': 48000, 'block': 128, 'formants': list(FORMANTS),
                       'class_counts': {'natural': 6, 'synthetic': 2}, 'metrics': list(METRICS),
                       'primary': 'equal natural voices and six nonzero formants, fixed_delay',
                       'comparators': ['original', 'B088'], 'max_regression_db': 1.0,
                       'both_component_means_must_improve': True, 'tie_epsilon_db': 1e-9}
    equal(frozen['validation_policy'], expected_policy, 'unchanged frozen validation policy')
    compiler = read_json(record(frozen['compiler_attestation']))
    for name, entry in frozen['comparators'].items():
        build = read_json(record(entry['build_provenance']))
        for key in ('binary', 'binary_sha256', 'source_sha256', 'definitions',
                    'source_archive', 'framework_archive', 'sdk_archive'):
            equal(build[key], entry[key], name+'/complete build linkage/'+key)
        equal(build['name'], name, name+'/build name')
        equal(build['compiler'], compiler['compiler_command'], name+'/compiler command')
        equal(entry['project_manifest'],
              {'path': str(Path(build['source_project'])/'plugin.json'),
               'sha256': build['plugin_manifest_sha256']}, name+'/project manifest linkage')
    for entry in frozen['candidates']:
        build = read_json(record(entry['build_provenance']))
        project = Path(build['build_argv'][0]).resolve(strict=True)
        expected_sources = {str(project/'plugin.json'): digest(project/'plugin.json'),
                            **{str(project/'src'/path): expected for path, expected in bundle(project/'src').items()}}
        equal(entry['source_sha256'], expected_sources, entry['candidate_id']+'/complete compiled source tree')
        equal(build['build_argv'],
              [str(project), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system',
               *[item for define in entry['definitions'] for item in ('--define', define)]],
              entry['candidate_id']+'/exact build arguments')
        for key in ('binary', 'binary_sha256', 'definitions'):
            equal(build[key], entry[key], entry['candidate_id']+'/build linkage/'+key)
        equal(build['compiler'], compiler['compiler_command'], 'finalist compiler command')
        equal(build['compiler_path'], compiler['compiler_path'], 'finalist compiler path')
        equal(build['compiler_sha256'], compiler['compiler_sha256'], 'finalist compiler hash')
    agreement = read_json(record(frozen['comparator_development_byte_check']))
    expected_agreement = {(name, suite, 'user-%02d/' % index+case_name(formant))
                          for name in ('original', 'B088') for suite, count in (('f100', 6), ('f200', 8))
                          for index in range(count) for formant in FORMANTS}
    require(agreement['cases'] == len(agreement['rows']) == 196
            and agreement['all_samples_byte_equal'] is True
            and all(item['samples_byte_equal'] is True for item in agreement['rows'])
            and {(item['comparator'], item['suite'], item['id']) for item in agreement['rows']} == expected_agreement,
            'Scoped 196-case known-source comparator fixture evidence incomplete')
    for entry in frozen['dependency_files']:
        path = record(entry)
        equal(attestation['before'][str(path)], entry['sha256'], 'wrapper/dependency inventory binding')
    reserved = read_json(check_file(frozen['private_manifest_path'], PRIVATE_SHA))
    require(reserved['input_count'] == len(reserved['inputs']) == len(execution['inputs'])
            == len(execution['probes']) == 8, 'Reservation size differs')
    require(reserved['sample_rate_hz'] == 48000 and reserved['dtype'] == 'float32'
            and reserved['channels'] == 2, 'Reservation format differs')
    labels = {}
    for index, (entry, probe, identity) in enumerate(zip(reserved['inputs'], execution['probes'], execution['inputs'])):
        kind = 'natural' if entry['kind'] == 'dry_vocal' else (
            'synthetic' if entry['kind'].startswith('synthetic_') else None)
        equal(probe, {'id': 'user-%02d' % index, 'prepared_id': entry['id'], 'class': kind}, 'ordered probe')
        equal(identity, {'path': entry['prepared_path'], 'sha256': entry['prepared_sha256']}, 'prepared input')
        require(entry['prepared_frames'] > 0, 'Empty prepared input')
        from dsp_lab.audio import read_float32_stereo
        require(len(read_float32_stereo(record(identity), 48000)) == entry['prepared_frames'],
                'Prepared frame declaration differs')
        labels[probe['id']] = kind
    equal(dict(Counter(labels.values())), {'natural': 6, 'synthetic': 2}, 'natural/diagnostic count')
    equal(final['classes'], labels, 'report classes')
    require(len({entry['id'] for entry in reserved['inputs']}) == 8, 'Duplicate reserved IDs')
    require(len({entry['path'] for entry in execution['inputs']}) == 8
            and len({entry['sha256'] for entry in execution['inputs']}) == 8,
            'Prepared input identities must be distinct')
    require(list(labels.values()) == ['natural']*6+['synthetic']*2, 'Prepared class order differs')
    require(1 <= len(frozen['candidates']) <= 3, 'Invalid frozen finalist count')
    frozen_candidates = {entry['candidate_id']: entry for entry in frozen['candidates']}
    require(len(frozen_candidates) == len(frozen['candidates']), 'Duplicate frozen finalists')
    require(len({entry['binary_sha256'] for entry in frozen['candidates']}) == len(frozen_candidates),
            'Duplicate frozen binary finalists')
    equal([entry['id'] for entry in execution['candidates']], list(frozen_candidates), 'execution finalist order')
    equal([entry['id'] for entry in final['candidates']], list(frozen_candidates), 'reported finalist order')
    equal(set(execution['comparators']), {'original', 'B088'}, 'comparator names')
    baseline_summaries = {name: read_json(record(entry)) for name, entry in execution['comparators'].items()}
    original_root = record(execution['comparators']['original']).parent
    baseline_rows = {}
    for name in ('original', 'B088'):
        path = record(execution['comparators'][name]); summary = baseline_summaries[name]
        equal(capture['runs'][name]['summary'], execution['comparators'][name], 'capture comparator summary')
        require(capture['runs'][name]['cases'] == 56
                and capture['runs'][name]['verified_case_and_calibration_count'] == 57
                and capture['runs'][name]['readbacks_matrix_reference_and_files_verified'] is True,
                'Capture comparator count/readback evidence missing')
        baseline_rows[name] = verify_run(path.parent, summary, frozen['comparators'][name], frozen,
                                         execution['inputs'], labels, original_root if name == 'B088' else None)
    extras = {}
    for result in final['candidates']:
        identifier = result['id']; entry = frozen_candidates[identifier]
        root = Path(result['output']).resolve(strict=True)
        summary = read_json(root/'summary.json')
        current = verify_run(root, summary, entry, frozen, execution['inputs'], labels, original_root)
        equal(result['binary_sha256'], entry['binary_sha256'], 'reported candidate binary')
        equal(result['calibration'], summary['calibration'], 'reported calibration')
        require(result['case_count'] == 56 and result['all_core_metrics_finite'] is True,
                'Reported matrix completion missing')
        require(len(result['rows']) == 56 and [row['id'] for row in result['rows']] == sorted(current),
                'Reported row order/size differs')
        independent_rows = []
        for item in result['rows']:
            name = item['id']; probe = name.split('/')[0]; candidate_row = current[name]
            equal(item['candidate'], candidate_row, identifier+'/'+name+'/candidate absolutes')
            equal(item['class'], labels[probe], 'row class'); equal(item['probe'], probe, 'row probe')
            equal(item['formant'], candidate_row['settings']['Formant'], 'row formant')
            equal(item['split'], 'fresh_validation', 'row validation split')
            expected_delta = {view: {} for view in VIEWS}
            for comparator in ('original', 'B088'):
                baseline = baseline_rows[comparator][name]
                equal(item['comparators'][comparator], baseline, identifier+'/'+name+'/comparator absolutes')
                for view in VIEWS:
                    expected_delta[view][comparator] = {
                        metric: candidate_row[view][metric]-baseline[view][metric] for metric in METRICS}
                    COUNTS['component_deltas_recomputed'] += len(METRICS)
            equal(item['delta'], expected_delta, identifier+'/'+name+'/deltas', True)
            independent_rows.append({**item, 'delta': expected_delta})
        aggregate = aggregates(independent_rows, labels)
        equal(result['aggregate'], aggregate, identifier+'/all scalar groups', True)
        criteria = assessment(aggregate)
        equal(result['engineering_assessment']['comparators'], criteria, identifier+'/comparator criteria')
        equal(result['engineering_assessment']['meets_criteria'],
              all(item['meets_engineering_criteria'] for item in criteria.values()), identifier+'/qualification')
        extras[identifier] = {'qualifies': result['engineering_assessment']['meets_criteria'],
                              'comparators': criteria, 'primary': {}, 'all_formants_descriptive': {},
                              'per_probe_direction': {}, 'criterion_failures': {}}
        for comparator in ('original', 'B088'):
            extras[identifier]['primary'][comparator] = aggregate['fixed_delay'][comparator]['natural']['shifted']
            extras[identifier]['all_formants_descriptive'][comparator] = {
                view: {kind: group([row for row in independent_rows if row['class'] == kind], view, comparator)
                       for kind in ('natural', 'synthetic')} for view in VIEWS}
            extras[identifier]['per_probe_direction'][comparator] = {
                view: {probe: {direction: group([row for row in independent_rows if row['probe'] == probe
                                                and (row['formant'] < 0 if direction == 'negative' else row['formant'] > 0)],
                                               view, comparator)
                                for direction in ('negative', 'positive')} for probe in labels} for view in VIEWS}
            primary = extras[identifier]['primary'][comparator]
            extras[identifier]['criterion_failures'][comparator] = {
                'component_means_not_strictly_negative': {
                    metric: value for metric, value in primary['mean_change_db'].items() if value >= 0},
                'case_component_regressions_over_1db': [
                    {'id': row['id'], 'metric': metric, 'change_db': row['delta']['fixed_delay'][comparator][metric]}
                    for row in independent_rows if row['class'] == 'natural' and row['formant'] != 0
                    for metric in METRICS if row['delta']['fixed_delay'][comparator][metric] > 1.0]}
    expected_order = order(final['candidates'], 'B088')
    equal(final['descriptive_assessment_order']['eligible_order'], expected_order, 'predeclared eligible ranking')
    equal(final['descriptive_assessment_order']['research_incumbent_retained'], not expected_order, 'incumbent')
    equal(final['descriptive_assessment_order']['incumbent'], 'B088', 'incumbent name')
    for path, expected in VERIFIED.items():
        require(digest(path) == expected, 'Artifact changed during independent audit: '+path)
    return {'status': 'independent_audit_passed', 'completed': True,
            'manifest_sha256': digest(manifest_path), 'report_sha256': digest(args.report),
            'core_report_sha256': digest(core_path), 'frozen_root_sha256': digest(frozen_path),
            'capture_report_sha256': digest(args.capture_report), 'audit_script_sha256': digest(__file__),
            'verified_file_identity_count': len(VERIFIED), 'counts': dict(COUNTS),
            'candidates': extras, 'B088_eligible_order': expected_order,
            'original_comparator_descriptive_order': order(final['candidates'], 'original'),
            'limits': 'Fixed engineering criteria only; no listening, sonic-identity, MPC, deployment or release verdict.'}


def self_test():
    # Scalar-only fixtures. These create/read no audio, manifest or output data.
    labels = {'user-%02d' % index: ('natural' if index < 6 else 'synthetic') for index in range(8)}
    rows = []
    for probe, kind in labels.items():
        for formant in FORMANTS:
            rows.append({'id': probe+'/'+case_name(formant), 'probe': probe, 'class': kind,
                         'formant': formant, 'delta': {view: {name: {metric: -.5 for metric in METRICS}
                                                             for name in ('original', 'B088')} for view in VIEWS}})
    aggregate = aggregates(rows, labels)
    require(all(item['meets_engineering_criteria'] for item in assessment(aggregate).values()), 'Negative means fixture')
    primary_row = next(row for row in rows if row['class'] == 'natural' and row['formant'] != 0)
    primary_row['delta']['fixed_delay']['B088'][METRICS[0]] = 1.000001
    require(assessment(aggregates(rows, labels))['B088']['meets_engineering_criteria'] is False, 'Case guard fixture')
    primary_row['delta']['fixed_delay']['B088'][METRICS[0]] = 1.0
    require(assessment(aggregates(rows, labels))['B088']['meets_engineering_criteria'] is True, 'Inclusive +1 guard fixture')
    for row in rows:
        row['delta']['fixed_delay']['original'][METRICS[1]] = 0.0
    require(assessment(aggregates(rows, labels))['original']['meets_engineering_criteria'] is False, 'Strict negative mean fixture')
    summary = {'rate': 48000, 'block': 128, 'case_count': 56, 'rows': [
        {'id': row['id'], 'path': row['id'], 'settings': controls(row['formant']),
         'reference_settings': reference_controls(row['formant']),
         **{view: {metric: 0.0 for metric in METRICS} for view in VIEWS}} for row in rows]}
    matrix(summary, labels, 'self-test exact matrix')
    summary['rows'].pop()
    try:
        matrix(summary, labels, 'self-test missing case')
    except AssertionError:
        pass
    else:
        raise AssertionError('Missing-case fixture was not rejected')
    print('Scalar audit self-test passed; no F400 private or output data accessed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--capture-report', type=Path)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.manifest, args.capture_report, args.report, args.out)), 'Self-test accepts no F400 paths')
        self_test(); return
    require(all((args.manifest, args.capture_report, args.report, args.out)), 'All four audit paths are required')
    # Claim a fresh audit path first. On failure the error record is retained.
    with args.out.open('x') as stream:
        try:
            result = audit(args)
        except Exception as error:
            result = {'status': 'independent_audit_failed', 'completed': False,
                      'error': str(error), 'traceback': traceback.format_exc(),
                      'counts_before_failure': dict(COUNTS), 'verified_file_identity_count': len(VERIFIED)}
            json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n'); stream.flush()
            raise
        json.dump(result, stream, indent=2, allow_nan=False); stream.write('\n')
    print(json.dumps({'status': result['status'], 'audit': str(args.out),
                      'counts': result['counts'], 'B088_eligible_order': result['B088_eligible_order']}, indent=2))


if __name__ == '__main__':
    main()
