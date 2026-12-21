#!/usr/bin/env python3
"""Read-only independent F500 recalc; no host, build, retry or fitting path.

The plugin's frozen adapters own capture validation and grouping. DSP Lab owns
audio/metrics/hash/JSON mechanisms. This script selects identity-safe public
fields and independently spells out the unchanged 36-case endpoint, including
every individual component, equal input/direction weights and frozen tie rules.
Run only after root's explicit private-access grant and agent096 completion.
"""
import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500_capture as capture
import formant500_validation as validation
from dsp_lab.provenance import bundle_hashes, sha256, write_json

common, study = capture.common, capture.study
FINAL_SHA = 'a9a2f473541627b2ae20ce91abf1acd9a41d72be2fd9fa67c95e86b3b7ddcbe1'
SELECTION_SHA = 'b2b21d43d64f3508b9b36b6ee08b06d37b0e6961945fb922ea342e1548aeb3a1'
IDS = ['T045', 'T040', 'T077']


def endpoint(assessment, comparator):
    """Independent literal strict endpoint, never using a mixed-mean pass."""
    selected = [r for r in assessment['rows'] if r['class'] == 'natural' and r['formant'] != 0]
    probes = sorted({r['probe'] for r in selected})
    if len(selected) != 36 or len(probes) != 6:
        raise ValueError('The complete six-natural by six-nonzero matrix is required')
    components = {}
    failures = []
    for metric in common.METRICS:
        per_input = []
        for probe in probes:
            directions = []
            for negative in (True, False):
                values = [r['delta']['fixed_delay'][comparator][metric] for r in selected
                          if r['probe'] == probe and (r['formant'] < 0) == negative]
                if len(values) != 3 or not all(math.isfinite(v) for v in values):
                    raise ValueError('Missing or nonfinite primary direction group')
                directions.append(sum(values) / 3)
            per_input.append(sum(directions) / 2)
        # This deliberately follows the human protocol's nested equal weights.
        mean = sum(per_input) / 6
        flat = sum(r['delta']['fixed_delay'][comparator][metric] for r in selected) / 36
        published = assessment['aggregate']['fixed_delay'][comparator]['natural']['shifted']['mean_change_db'][metric]
        if flat != published or not math.isclose(mean, published, rel_tol=1e-14, abs_tol=1e-14):
            raise ValueError('Independent equal-input/direction mean differs')
        # Qualification uses the original frozen arithmetic, with no epsilon.
        every = True
        for row in selected:
            value = row['delta']['fixed_delay'][comparator][metric]
            if not math.isfinite(value) or value > 1.0:
                every = False
                failures.append({'id': row['id'], 'metric': metric, 'change_db': value})
        components[metric] = {'mean_change_db': published,
                              'nested_equal_input_direction_mean_db': mean,
                              'strictly_below_zero': published < 0,
                              'every_individual_at_most_1db': every}
    passes = all(c['strictly_below_zero'] and c['every_individual_at_most_1db']
                 for c in components.values())
    expected = assessment['engineering_assessment']['comparators'][comparator]['meets_engineering_criteria']
    if passes != expected:
        raise ValueError('Independent literal endpoint differs from frozen policy')
    return {'natural_shifted_cases': 36, 'components': components,
            'individual_guard_failures': failures, 'qualifies_against_comparator': passes}


def safe_rows(assessment, secondary):
    """Public-only anonymous rows; never copy source, file or PCM identities."""
    second = {r['id']: r for r in secondary['rows']}
    rows = []
    for row in assessment['rows']:
        item = {k: row[k] for k in ('id', 'probe', 'class', 'formant')}
        item['absolute_components'] = {}
        for processor, absolute in [('candidate', row['candidate']),
                                    *row['comparators'].items(),
                                    ('S003', second[row['id']]['comparator'])]:
            item['absolute_components'][processor] = {
                view: {m: absolute[view][m] for m in common.METRICS} for view in common.VIEWS}
        item['delta'] = {view: {**row['delta'][view], 'S003': second[row['id']]['delta'][view]['S003']}
                         for view in common.VIEWS}
        rows.append(item)
    return rows


def new_path(path):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError('Audit destination already exists')
    return path


def audit(args):
    # Guard publication destinations without touching any private path first.
    complete_path, public_path = new_path(args.local_complete), new_path(args.public_report)
    if not args.root_authorized_private_access:
        raise ValueError('Explicit root private-access authorization is required')
    seal_record = {'path': str(args.seal), 'sha256': FINAL_SHA}
    frozen = study.read_json(common.checked_file(seal_record))
    before = capture.attest(frozen)
    selected = study.read_json(common.checked_file({'path': str(ROOT / 'evidence/formant-500/agent091-selection.json'),
                                                   'sha256': SELECTION_SHA}))
    if [c['candidate_id'] for c in frozen['candidates']] != IDS:
        raise ValueError('Exact frozen finalist order differs')
    capture_report_record = capture.record(args.capture_report)
    validation_report_record = capture.record(args.validation_report)
    capture_report = study.read_json(capture_report_record['path'])
    report = study.read_json(validation_report_record['path'])
    if (capture_report.get('completed') is not True or capture_report.get('attempts') != 1
            or report.get('completed') is not True or report.get('secondary_affects_qualification_or_ties') is not False):
        raise ValueError('One complete fresh campaign and final validation are required')
    manifest_record = capture.record(args.manifest)
    manifest = study.read_json(common.checked_file(manifest_record))
    if (manifest['frozen_root'] != seal_record
            or capture_report.get('execution_manifest_identity') != manifest_record
            or capture_report.get('reference_capture_campaigns') != 1
            or report['identity']['frozen_root_sha256'] != FINAL_SHA):
        raise ValueError('Execution differs from exact final seal')
    reserved, inputs, identities, probes, labels = capture.reserved_inputs(frozen)
    if (manifest['inputs'] != identities or manifest['probes'] != probes
            or manifest.get('private_manifest_sha256') != capture.PRIVATE_SHA256
            or manifest.get('validation_protocol_sha256') != frozen['validation_protocol']['sha256']
            or manifest.get('capture_adapter') != frozen['capture_adapter']
            or manifest.get('secondary_validation_adapter') != frozen['secondary_validation_adapter']
            or manifest.get('reference_path') != frozen['reference_path']):
        raise ValueError('Execution/private/protocol/adapter binding differs')
    common.execution_labels(manifest, reserved)
    expected_candidates = [{'id': c['candidate_id'],
                            'binary': {'path': c['binary'], 'sha256': c['binary_sha256']},
                            'sources': [{'path': p, 'sha256': h} for p, h in c['source_sha256'].items()],
                            'defines': c['definitions']} for c in frozen['candidates']]
    if manifest['candidates'] != expected_candidates:
        raise ValueError('Execution candidates differ from preaccess frozen exact identities')
    if set(manifest['comparators']) != {'original', 'B088'} or set(manifest['secondary_comparators']) != {'S003'}:
        raise ValueError('Primary or secondary comparator roles differ')
    records = {**manifest['comparators'], **manifest['secondary_comparators']}
    entries = {**frozen['comparators'], **frozen['secondary_comparators']}
    summaries = {name: study.read_json(common.checked_file(record)) for name, record in records.items()}
    original = Path(records['original']['path']).resolve().parent
    runs, inventories, local_assessments, public_candidates = {}, {}, {}, []
    for name in ('original', 'B088', 'S003'):
        root = Path(records[name]['path']).resolve().parent
        evidence = capture.verify_run(root, summaries[name], entries[name], frozen, identities, labels,
                                      None if name == 'original' else original)
        if evidence != summaries[name]['verified_capture_evidence']:
            raise ValueError('Comparator retained evidence differs')
        runs[name] = {'summary': records[name], 'verified': evidence, 'calibration': summaries[name]['calibration']}
        inventories[name] = bundle_hashes(root)
    final_by_id = {c['id']: c for c in report['candidates']}
    if list(final_by_id) != IDS:
        raise ValueError('Final result IDs/order differ from frozen finalists')
    primary_summaries = {name: summaries[name] for name in ('original', 'B088')}
    for entry in frozen['candidates']:
        name = entry['candidate_id']
        root = Path(args.finalists) / name
        summary = study.read_json(root / 'summary.json')
        evidence = capture.verify_run(root, summary, entry, frozen, identities, labels, original)
        assessed = common.assess(summary, primary_summaries, labels)
        secondary = validation.secondary_assess(summary, summaries['S003'], labels)
        retained = final_by_id[name]
        for key in assessed:
            if retained[key] != assessed[key]:
                raise ValueError('Independent full primary assessment differs: ' + name + ' ' + key)
        if retained['verified_capture_evidence'] != evidence or retained['secondary_comparators'] != {'S003': secondary}:
            raise ValueError('Independent native/archive or S003 evidence differs: ' + name)
        endpoints = {c: endpoint(assessed, c) for c in ('original', 'B088')}
        qualifies = all(e['qualifies_against_comparator'] for e in endpoints.values())
        if qualifies != assessed['engineering_assessment']['meets_criteria']:
            raise ValueError('Independent combined endpoint differs')
        runs[name] = {'summary': capture.record(root / 'summary.json'), 'verified': evidence,
                      'calibration': summary['calibration']}
        inventories[name] = bundle_hashes(root)
        local_assessments[name] = {'id': name, **assessed, 'secondary_comparators': {'S003': secondary}}
        rows = safe_rows(assessed, secondary)
        regressions = [{'id': row['id'], 'class': row['class'], 'formant': row['formant'],
                        'view': view, 'comparator': comp, 'metric': metric, 'change_db': value}
                       for row in rows for view in common.VIEWS for comp, values in row['delta'][view].items()
                       for metric, value in values.items() if value > 0]
        public_candidates.append({'id': name, 'qualifies': qualifies, 'independent_strict_endpoint': endpoints,
                                  'aggregate': assessed['aggregate'], 'rows': rows, 'all_regressions': regressions,
                                  'secondary_S003': {k: secondary[k] for k in
                                    ('role', 'case_count', 'primary_weight', 'affects_qualification_or_ties',
                                     'aggregate', 'descriptive_natural_shifted_guards')}})
    order = common.assessment_order(list(local_assessments.values()))
    if order != report['descriptive_assessment_order']:
        raise ValueError('Independent primary rank/ties differ')
    # The same unchanged function must ignore the added secondary data exactly.
    stripped = [{k: v for k, v in row.items() if k != 'secondary_comparators'} for row in local_assessments.values()]
    if common.assessment_order(stripped) != order:
        raise ValueError('S003 affected ranking or tie-breaking')
    for name, files in inventories.items():
        root = Path(runs[name]['summary']['path']).parent
        if bundle_hashes(root) != files:
            raise ValueError('Retained capture tree changed during independent audit')
    after = capture.attest(frozen)
    if before != after:
        raise ValueError('Public source/build/runtime/reference identities changed during audit')
    for item in (seal_record, manifest_record, capture_report_record, validation_report_record,
                 *identities, *records.values(),
                 {'path': frozen['private_manifest_path'], 'sha256': capture.PRIVATE_SHA256}):
        common.checked_file(item)
    complete = {'schema': 'voxshift-f500-agent097-complete-local-v1', 'completed': True,
                'created_utc': datetime.now(timezone.utc).isoformat(), 'rerenders': 0, 'host_loads': 0,
                'seal': seal_record, 'selection_sha256': SELECTION_SHA, 'execution': manifest_record,
                'capture_report': capture_report_record, 'validation_report': validation_report_record,
                'private_manifest': reserved, 'prepared_inputs': identities, 'public_attestation_before': before,
                'public_attestation_after': after, 'runs': runs, 'capture_tree_inventories': inventories,
                'assessments': local_assessments, 'descriptive_assessment_order': order}
    write_json(complete_path, complete)
    public = {'schema': 'voxshift-f500-agent097-independent-fresh-audit-v1', 'completed': True,
              'created_utc': complete['created_utc'], 'rerenders': 0, 'host_loads': 0,
              'final_seal_sha256': FINAL_SHA, 'selection_sha256': SELECTION_SHA,
              'complete_local_audit_file_sha256': sha256(complete_path),
              'execution_file_sha256': manifest_record['sha256'],
              'capture_report_file_sha256': sha256(args.capture_report),
              'validation_report_file_sha256': sha256(args.validation_report),
              'public_artifacts_verified': len(before), 'processors_independently_reread': 6,
              'case_and_calibration_pairs_independently_verified': 342,
              'unique_reference_captures': 57, 'licensed_reference_campaigns': 1,
              'raw_and_fixed_metrics_recomputed_exactly': True,
              'complete_capture_trees_rehashed_before_after': True,
              'strict_qualification_and_order_unchanged': True,
              'S003_affects_qualification_or_ties': False,
              'policy': common.policy(), 'descriptive_assessment_order': order,
              'calibrations': {name: run['calibration'] for name, run in runs.items()},
              'candidates': public_candidates,
              'development_phase_adverse_finding': 'All 16 declared phase diagnostic alternatives had worse phase MAE than B088; 212 per-contrast regressions remain adverse evidence.',
              'scope': {'natural_stems': 6, 'song_groups': 6, 'conservative_collection_groups': 4,
                        'within_collection_linked_pairs': 2, 'independent_singers_established': False,
                        'all_F100_through_F400': 'development', 'listening_verdict': None,
                        'hardware_qualification': False, 'release_approval': False},
              'limitations': ['Fidelity engineering results only; no sonic identity or perceptual equivalence claim.',
                              'Functional/native results are audited separately; numeric fidelity cannot erase their failures.',
                              'Public rows use anonymous prepared labels; full source identities/audio remain local.']}
    write_json(public_path, public)
    print({'completed': True, 'local_complete': str(complete_path), 'local_sha256': sha256(complete_path),
           'public_report': str(public_path), 'public_sha256': sha256(public_path),
           'eligible_order': order['eligible_order'], 'rerenders': 0})
    return public


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seal', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--capture-report', type=Path, required=True)
    p.add_argument('--validation-report', type=Path, required=True)
    p.add_argument('--finalists', type=Path, required=True)
    p.add_argument('--local-complete', type=Path, required=True)
    p.add_argument('--public-report', type=Path, required=True)
    p.add_argument('--root-authorized-private-access', action='store_true')
    audit(p.parse_args())


if __name__ == '__main__':
    main()
