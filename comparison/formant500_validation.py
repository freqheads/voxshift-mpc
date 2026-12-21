#!/usr/bin/env python3
"""Unchanged F300/F200 primary validation with separate secondary S003 evidence.

This adapter never changes qualification or finalist order. It adds complete
capture readback and S003 absolute components/deltas after the unchanged primary
runner has completed. See docs/FORMANT500_CAPTURE_API.md.
"""
import argparse
from pathlib import Path
from types import SimpleNamespace

from dsp_lab.provenance import sha256, write_json
import formant500_capture as capture

study = capture.study
common = capture.common
wrapper = capture.wrapper


def secondary_assess(candidate, secondary, labels):
    """Describe all 56 S003 pairs in raw/fixed views, with zero selection weight.

    All controls, absolute components, deltas, means, medians, worst regressions,
    improvement/regression counts, directions and per-input groups are retained.
    The 36 natural shifted guards are descriptive and cannot qualify, disqualify
    or break a tie. Missing/nonfinite rows raise ValueError through common.matrix.
    """
    current = common.matrix(candidate, labels)
    baseline = common.matrix(secondary, labels)
    rows = []
    for identifier, row in sorted(current.items()):
        previous = baseline[identifier]
        if (row['settings'] != previous['settings']
                or row['reference_settings'] != previous['reference_settings']):
            raise ValueError('Secondary comparator controls differ: ' + identifier)
        probe = identifier.split('/')[0]
        rows.append({'id': identifier, 'probe': probe, 'class': labels[probe],
                     'formant': row['settings']['Formant'], 'candidate': row,
                     'comparator': previous,
                     'delta': {view: {'S003': {metric: row[view][metric] - previous[view][metric]
                                             for metric in common.METRICS}}
                               for view in common.VIEWS}})
    aggregate = {}
    for view in common.VIEWS:
        aggregate[view] = {}
        for kind in ('natural', 'synthetic'):
            members = [r for r in rows if r['class'] == kind]
            subsets = {'shifted': [r for r in members if r['formant'] != 0],
                       'neutral': [r for r in members if r['formant'] == 0],
                       'negative': [r for r in members if r['formant'] < 0],
                       'positive': [r for r in members if r['formant'] > 0]}
            groups = {name: common.group(selected, view, 'S003') for name, selected in subsets.items()}
            groups['per_probe_shifted'] = {
                probe: common.group([r for r in members if r['probe'] == probe and r['formant'] != 0],
                                    view, 'S003') for probe in labels if labels[probe] == kind}
            aggregate[view][kind] = groups
    primary = aggregate['fixed_delay']['natural']['shifted']
    return {'role': 'secondary_only', 'case_count': 56, 'primary_weight': 0,
            'affects_qualification_or_ties': False, 'aggregate': aggregate, 'rows': rows,
            'descriptive_natural_shifted_guards': {
                'both_component_means_below_zero': all(v < 0 for v in primary['mean_change_db'].values()),
                'every_component_at_most_1db': all(v['change_db'] <= common.MAX_REGRESSION_DB
                                                  for v in primary['worst'].values())}}


def destinations(args):
    """Guard all primary/final destinations before reading an execution manifest."""
    report = Path(args.report)
    primary = report.with_name(report.stem + '-primary.json')
    internal = primary.with_name(primary.stem + '-core.json')
    output, primary, report = capture.destinations(SimpleNamespace(
        output_root=args.output_root, execution_manifest=primary, report=report))
    capture.destinations(SimpleNamespace(output_root=output, execution_manifest=internal, report=report))
    return output, primary, report


def execute(args):
    """Validate once with unchanged primary criteria; preserve all failure partials.

    The final report is completed only after complete candidate/comparator audio
    readback, secondary measurement and before/after full seal checks. Caller owns
    retained audio, both primary reports and failed/partial status records.
    """
    output, primary_path, report_path = destinations(args)
    manifest_record = capture.record(args.manifest)
    manifest = study.read_json(manifest_record['path'])
    seal = manifest['frozen_root']
    frozen = study.read_json(common.checked_file(seal))
    before = capture.attest(frozen)
    if (manifest.get('capture_adapter') != frozen['capture_adapter']
            or manifest.get('secondary_validation_adapter') != frozen['secondary_validation_adapter']
            or manifest.get('reference_path') != frozen['reference_path']
            or set(manifest['comparators']) != {'original', 'B088'}
            or set(manifest['secondary_comparators']) != {'S003'}):
        raise ValueError('F500 execution adapter/reference/comparator policy differs')
    common.checked_file(manifest_record)
    common.checked_file(seal)
    report = {'status': 'started', 'completed': False, 'attempts': 1,
              'manifest': manifest_record, 'frozen_root': seal,
              'primary_policy': common.policy(), 'secondary_affects_qualification_or_ties': False}
    owned_report = False
    core_args = SimpleNamespace(manifest=Path(args.manifest), output_root=output, report=primary_path)
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.touch(exist_ok=False)
        owned_report = True
        write_json(report_path, report)
        reserved, inputs, identities, probes, labels = capture.reserved_inputs(frozen)
        if (manifest['inputs'] != identities or manifest['probes'] != probes
                or manifest.get('private_manifest_sha256') != capture.PRIVATE_SHA256
                or manifest.get('validation_protocol_sha256') != frozen['validation_protocol']['sha256']):
            raise ValueError('F500 execution private-input/protocol bindings differ')
        common.execution_labels(manifest, reserved)
        records = {**manifest['comparators'], **manifest['secondary_comparators']}
        entries = {**frozen['comparators'], **frozen['secondary_comparators']}
        summaries = {name: study.read_json(common.checked_file(record)) for name, record in records.items()}
        original = Path(records['original']['path']).resolve().parent
        evidence = {}
        for name in ('original', 'B088', 'S003'):
            root = Path(records[name]['path']).resolve().parent
            evidence[name] = capture.verify_run(root, summaries[name], entries[name], frozen,
                                                identities, labels, None if name == 'original' else original)
            if evidence[name] != summaries[name]['verified_capture_evidence']:
                raise ValueError('Comparator capture evidence differs: ' + name)
        # No policy or comparator substitution: these are the original modules.
        primary = wrapper.execute(core_args)
        if primary.get('completed') is not True:
            raise ValueError('Unchanged primary validator did not complete')
        order = primary['descriptive_assessment_order']
        for result in primary['candidates']:
            identifier = result['id']
            selected = next(c for c in frozen['candidates'] if c['candidate_id'] == identifier)
            root = output / identifier
            summary = study.read_json(root / 'summary.json')
            verified = capture.verify_run(root, summary, selected, frozen, identities, labels, original)
            result['verified_capture_evidence'] = verified
            result['secondary_comparators'] = {
                'S003': secondary_assess(summary, summaries['S003'], labels)}
        if common.assessment_order(primary['candidates']) != order:
            raise ValueError('Secondary evidence changed unchanged primary ordering')
        for name in ('original', 'B088', 'S003'):
            common.checked_file(records[name])
            root = Path(records[name]['path']).resolve().parent
            if capture.verify_run(root, summaries[name], entries[name], frozen, identities, labels,
                                  None if name == 'original' else original) != evidence[name]:
                raise ValueError('Comparator files changed during finalist validation')
        after = capture.attest(frozen)
        if before != after:
            raise ValueError('Frozen artifacts changed during finalist validation')
        for item in (manifest_record, seal, *identities, *records.values(),
                     {'path': frozen['private_manifest_path'], 'sha256': capture.PRIVATE_SHA256}):
            common.checked_file(item)
        report = {**primary, 'status': 'fresh_validation', 'completed': True,
                  'f500_capture_attestation': {'before': before, 'after': after,
                                               'adapter': capture.record(__file__),
                                               'primary_report': capture.record(primary_path)},
                  'secondary_comparators': {'S003': {'summary': records['S003'],
                      'binary_sha256': entries['S003']['binary_sha256'],
                      'frozen_source': entries['S003']['frozen_source'],
                      'role': 'secondary_only', 'affects_qualification_or_ties': False}},
                  'secondary_affects_qualification_or_ties': False}
        write_json(report_path, report)
        return report
    except BaseException as error:
        failure = {**report, 'status': 'failed', 'completed': False,
                   'error': str(error), 'error_type': type(error).__name__}
        if output.is_dir():
            write_json(output / 'f500-failure.json', failure)
        if owned_report:
            write_json(report_path, failure)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    execute(parser.parse_args())


if __name__ == '__main__':
    main()
