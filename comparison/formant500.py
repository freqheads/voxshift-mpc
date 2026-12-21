#!/usr/bin/env python3
"""F500 four-archive DEVELOPMENT policy; SDK/study/DSP Lab own mechanisms.

No new F500 reserved data is consumed. Successful audio is predeclared disposable:
all four complete studies receive independent metric/manifest/hash readback before
cleanup. Scalar evidence, exact manifests, source and native build remain retained.
"""
import argparse
import contextlib
import importlib
import importlib.util
import json
from pathlib import Path
import shlex
import shutil
import statistics
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace
from dsp_lab.waveform import compare
from candidate_host import PARAMETERS
from formant100 import finite_tree
from formant200_validation import checked_file
from formant300_validation import dependency_paths
import formant400 as historical
import formant_study as study
from run import ROOT, REFERENCE, SUFFIX, reference_controls

SUITES = {'f100': {'inputs': 6, 'natural': 4},
          'f200': {'inputs': 8, 'natural': 6},
          'f300': {'inputs': 8, 'natural': 6},
          'f400': {'inputs': 8, 'natural': 6}}
COMPARATORS = ('original', 'B088', 'S003')
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')
CATALOG = ROOT / 'evidence/formant-500/development-catalog.json'
CATALOG_SCHEMA = 'voxshift-f500-development-catalog-v1'
F400_SEAL_SHA256 = 'f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
AUDIO_RETENTION = {'policy': 'disposable_after_independent_complete_readback',
                   'retained_audio_subset': [], 'available_for_later_rehash': False,
                   'failure_policy': 'move_entire_owned_audio_workspace_before_cleanup',
                   'capture_passes': 1, 'independent_readback_passes': 1,
                   'automatic_retry': False}


def validate_matrix(summary, suite):
    """Require every declared case, finite metrics, and explicit control readback."""
    spec = SUITES[suite]
    expected = {f'user-{i:02}/' + study.case_name(float(f))
                for i in range(spec['inputs']) for f in study.FORMANTS.split(',')}
    rows = summary['rows']
    if ((summary['rate'], summary['block']) != (48000, 128)
            or len(rows) != len(expected) or {r['id'] for r in rows} != expected):
        raise ValueError('Incomplete or wrong-rate ' + suite + ' matrix')
    for row in rows:
        settings = study.controls(row['settings']['Formant'])
        if (row['id'].split('/', 1)[1] != study.case_name(settings['Formant'])
                or row['settings'] != settings
                or row['reference_settings'] != reference_controls(settings)):
            raise ValueError('Physical isolated-formant controls/readback differ')
        if not finite_tree(row) or any(not np.isfinite(row[v][m])
                                      for v in VIEWS for m in METRICS):
            raise ValueError('Nonfinite scalar evidence')
    return {r['id']: r for r in rows}


def aggregate(results, comparators):
    """Return 210 rows; equally weight 22 natural inputs and six shifts (132 cases).

    comparators is suite -> name -> completed study summary. Neutral/diagnostic
    rows contribute no primary weight. Raw and fixed-offset absolute metrics,
    component deltas, medians, counts, groups and failures remain inspectable.
    """
    if set(results) != set(SUITES) or set(comparators) != set(SUITES):
        raise ValueError('All four declared development suites are required')
    rows = []
    for suite in SUITES:
        if set(comparators[suite]) != set(COMPARATORS):
            raise ValueError('Use comparators[suite][name] for all three processors')
        current = validate_matrix(results[suite], suite)
        old = {name: validate_matrix(summary, suite)
               for name, summary in comparators[suite].items()}
        if any(results[suite].get('reference_sha256') != summary.get('reference_sha256')
               for summary in comparators[suite].values()):
            raise ValueError('Reference bundle identity differs between studies')
        for identifier, row in sorted(current.items()):
            probe = identifier.split('/')[0]
            item = {'id': suite + '/' + identifier, 'suite': suite, 'probe': probe,
                    'settings': row['settings'], 'split': 'development',
                    'actual_input_class': ('natural' if int(probe[-2:]) < SUITES[suite]['natural']
                                           else 'synthetic')}
            for view in VIEWS:
                item[view] = {'candidate': row[view], 'comparator_metrics': {}}
                for name, baseline in old.items():
                    previous = baseline[identifier]
                    if (row['settings'] != previous['settings']
                            or row['reference_settings'] != previous['reference_settings']):
                        raise ValueError('Comparator controls differ: ' + item['id'])
                    delta = {m: row[view][m] - previous[view][m] for m in METRICS}
                    item[view]['vs_' + name] = {'change_db': delta,
                                                'mixed_score_db': sum(delta.values()) / 2}
                    item[view]['comparator_metrics'][name] = {m: previous[view][m] for m in METRICS}
            rows.append(item)

    def group(selected, view, name):
        if not selected:
            return None  # e.g. no negative-formant cases in the neutral subset
        key = 'vs_' + name
        values = {m: [r[view][key]['change_db'][m] for r in selected] for m in METRICS}
        means = {m: statistics.mean(v) for m, v in values.items()}
        return {'case_count': len(selected), 'mean_change_db': means,
                'dR_db': means[METRICS[0]], 'dS_db': means[METRICS[1]],
                'mixed_score_db': statistics.mean(means.values()),
                'median_change_db': {m: statistics.median(v) for m, v in values.items()},
                'worst_metric_regressions': {
                    m: {'id': max(selected, key=lambda r: r[view][key]['change_db'][m])['id'],
                        'change_db': max(values[m]),
                        'regression_count': sum(v > 0 for v in values[m]),
                        'improvement_count': sum(v < 0 for v in values[m])} for m in METRICS},
                'worst_mixed': max(({'id': r['id'], 'change_db': r[view][key]['mixed_score_db']}
                                    for r in selected), key=lambda r: r['change_db']),
                'per_input_mixed_score_db': {
                    p: statistics.mean(r[view][key]['mixed_score_db'] for r in selected
                                       if r['suite'] + '/' + r['probe'] == p)
                    for p in sorted({r['suite'] + '/' + r['probe'] for r in selected})}}

    groups = {}
    for subset in ('shifted', 'neutral', 'all'):
        members = [r for r in rows if subset == 'all'
                   or (r['settings']['Formant'] != 0) == (subset == 'shifted')]
        groups[subset] = {}
        for view in VIEWS:
            groups[subset][view] = {}
            for name in COMPARATORS:
                kinds = {k: [r for r in members if r['actual_input_class'] == k]
                         for k in ('natural', 'synthetic')}
                result = {k: group(rs, view, name) for k, rs in kinds.items()}
                result['all'] = group(members, view, name)
                result['by_suite'] = {s: {k: group([r for r in rs if r['suite'] == s], view, name)
                                          for k, rs in kinds.items()} for s in SUITES}
                result['by_direction'] = {direction: {
                    k: group([r for r in rs if (r['settings']['Formant'] < 0 if direction == 'negative'
                                               else r['settings']['Formant'] > 0)], view, name)
                    for k, rs in kinds.items()} for direction in ('negative', 'positive')}
                result['natural_mixed_score_db'] = result['natural']['mixed_score_db']
                groups[subset][view]['vs_' + name] = result
    primary = groups['shifted']['fixed_delay']['vs_B088']['natural']
    return {'case_count': 210, 'natural_input_count': 22, 'diagnostic_input_count': 8,
            'rankable': True, 'all_metrics_finite': True, 'all_audio_finite': True,
            'audio_finite_evidence': 'DSP Lab render_float32/read_float32_stereo reject nonfinite audio',
            'selection_score': 'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db',
            'score_db': primary['mixed_score_db'], 'dR_db': primary['dR_db'], 'dS_db': primary['dS_db'],
            'score_policy': '0.5*(residual RMS dBFS delta + spectral magnitude RMSE dB delta); lower improves, no perceptual-distance interpretation',
            'weight_policy': '22 natural inputs equally, each six nonzero formants equally (132 cases); neutral and eight diagnostics have zero primary weight',
            'aggregate': groups, 'rows': rows}


def load_catalog(path):
    """Bind four old suites to exact known-source comparators and runtime.

    Return catalog, suite/name summaries, ordered input paths, and verified path
    hashes. Only the explicitly declared historical manifests are opened.
    """
    path = Path(path).resolve(strict=True)
    catalog = study.read_json(path)
    if (catalog.get('schema') != CATALOG_SCHEMA or set(catalog['suites']) != set(SUITES)
            or set(catalog['comparators']) != set(COMPARATORS)
            or catalog['dsp_lab'] != toolchain()):
        raise ValueError('Expected exact F500 four-suite development catalog/runtime')
    tracked = {path: sha256(path)}

    def checked(record):
        p = checked_file(record)
        if p in tracked and tracked[p] != record['sha256']:
            raise ValueError('Conflicting historical artifact identities')
        tracked[p] = record['sha256']
        return p

    old_path = checked(catalog['historical_catalog'])
    old_catalog, _, _, old_tracked = historical.load_catalog(old_path)
    tracked.update(old_tracked)
    for name in ('original', 'B088'):
        if catalog['comparators'][name] != old_catalog['comparators'][name]:
            raise ValueError('Original/B088 historical source declaration differs')
    seal_path = checked(catalog['frozen_source'])
    if sha256(seal_path) != F400_SEAL_SHA256:
        raise ValueError('Require exact final F400 source/binary freeze')
    seal = study.read_json(seal_path)
    candidates = [r for r in seal['candidates'] if r['candidate_id'] == 'S003']
    if len(candidates) != 1:
        raise ValueError('Final F400 seal must contain S003')
    entry = candidates[0]
    if catalog['comparators']['S003'] != {'binary': {'path': entry['binary'], 'sha256': entry['binary_sha256']},
                                        'frozen_source': catalog['frozen_source']}:
        raise ValueError('S003 comparator differs from final frozen source/binary')
    checked({'path': entry['binary'], 'sha256': entry['binary_sha256']})
    retained_s003_path = checked({'path': entry['summary'], 'sha256': entry['summary_sha256']})
    retained_s003 = study.read_json(retained_s003_path)
    build = study.read_json(checked(entry['build_provenance']))
    if (build['binary'] != entry['binary'] or build['binary_sha256'] != entry['binary_sha256']
            or build['definitions'] != entry['definitions']):
        raise ValueError('S003 compiled binary/build linkage differs')
    project = Path(build['build_argv'][0]).resolve(strict=True)
    expected_sources = {str(project / 'plugin.json'): sha256(project / 'plugin.json'),
                        **{str(project / 'src' / p): h for p, h in bundle_hashes(project / 'src').items()}}
    if expected_sources != entry['source_sha256']:
        raise ValueError('S003 source/project manifest linkage differs')
    for source, digest in entry['source_sha256'].items():
        checked({'path': source, 'sha256': digest})
    for key in ('source_archive', 'framework_archive', 'sdk_archive'):
        checked(entry[key])
    compiler = study.read_json(checked(seal['compiler_attestation']))
    for field, digest in (('compiler_path', 'compiler_sha256'), ('backend_path', 'backend_sha256')):
        checked({'path': compiler[field], 'sha256': compiler[digest]})
    checked(compiler['sdk_settings'])
    if (build['compiler'] != compiler['compiler_command']
            or build['compiler_path'] != compiler['compiler_path']
            or build['compiler_sha256'] != compiler['compiler_sha256']):
        raise ValueError('S003 compiler differs from final seal')

    comparators, inputs = {}, {}
    for suite, spec in SUITES.items():
        declared = catalog['suites'][suite]
        if any(declared[k] != spec[k] for k in ('inputs', 'natural')):
            raise ValueError('Historical input class counts differ: ' + suite)
        if suite == 'f400' and declared['manifest'] != {'path': seal['private_manifest_path'], 'sha256': seal['private_manifest_sha256']}:
            raise ValueError('Old F400 prepared manifest differs from final F400 seal')
        prepared = study.read_json(checked(declared['manifest']))['inputs']
        if (len(prepared) != spec['inputs']
                or [e['kind'] == 'dry_vocal' for e in prepared]
                != [True] * spec['natural'] + [False] * (spec['inputs'] - spec['natural'])):
            raise ValueError('Historical ordered input classes differ: ' + suite)
        inputs[suite] = [checked({'path': e['prepared_path'], 'sha256': e['prepared_sha256']}) for e in prepared]
        if len(set(inputs[suite])) != spec['inputs'] or len({sha256(p) for p in inputs[suite]}) != spec['inputs']:
            raise ValueError('Historical inputs must be distinct: ' + suite)
        archive = Path(declared['archive']).resolve(strict=True)
        archive_summary = archive / 'summary.json'
        tracked[archive_summary] = sha256(archive_summary)
        if set(declared['summaries']) != set(COMPARATORS):
            raise ValueError('All three comparator summaries are required')
        comparators[suite] = {}
        for name in COMPARATORS:
            summary = study.read_json(checked(declared['summaries'][name]))
            validate_matrix(summary, suite)
            if (summary['status'] != 'measured'
                    or summary['candidate_sha256'] != catalog['comparators'][name]['binary']['sha256']
                    or [e['sha256'] for e in summary['user_inputs']] != [e['prepared_sha256'] for e in prepared]
                    or summary['dsp_lab'] != toolchain()):
                raise ValueError('Comparator build/input/runtime linkage differs: ' + name + '/' + suite)
            if suite == 'f400':
                bound_seal = (summary.get('frozen_validation', {}).get('frozen_root_sha256')
                              if name == 'S003' else summary.get('frozen_root_sha256'))
                if bound_seal != F400_SEAL_SHA256:
                    raise ValueError('Old F400 summary differs from final F400 seal')
            comparators[suite][name] = summary
        if suite != 'f400':
            if declared['summaries']['S003'] != {
                    'path': str(retained_s003_path.parent / 'studies' / suite / 'summary.json'),
                    'sha256': retained_s003['study_summary_sha256'][suite]}:
                raise ValueError('S003 study summary differs from sealed completed development run')
            previous = old_catalog['suites'][suite]
            if (declared['manifest'] != previous['manifest'] or str(archive) != previous['archive']
                    or any(declared['summaries'][name] != previous['summaries'][name] for name in ('original', 'B088'))):
                raise ValueError('Old suite identity differs from F400 catalog')
        elif archive != Path(declared['summaries']['original']['path']).resolve().parent:
            raise ValueError('Old F400 archive must be the declared original comparator capture')
    return catalog, comparators, inputs, tracked


def load_candidate(path, identifier):
    """Use the frozen new-family loader; it owns exact declarations/source law."""
    return importlib.import_module('formant500_models').load_candidate(path, identifier)


def verify_capture(case, input_path, settings, binary):
    """Read candidate/reference manifests and finite float arrays independently.

    Candidate physical readbacks allow 1e-4 units (float32 normalized ABI).
    Returns retained scalar/hash evidence and both arrays for shared metrics.
    """
    case, input_path, binary = Path(case), Path(input_path), Path(binary)
    reference_manifest = study.validate_reference(case, input_path, 48000, 128, settings, REFERENCE)
    manifest = study.read_json(case / 'candidate-manifest.json')
    candidate = study.read_float32_stereo(case / 'candidate.wav', 48000)
    reference = study.read_float32_stereo(case / 'reference/output.wav', 48000)
    source = study.read_float32_stereo(input_path, 48000)
    if (candidate.shape != source.shape or reference.shape != source.shape
            or manifest['settings'] != settings or manifest['plugin_sha256'] != sha256(binary)
            or manifest['sample_rate'] != 48000 or manifest['block_size'] != 128
            or manifest['frames'] != len(source) or manifest['program'] != 0
            or manifest['normalization'] != 'none' or manifest['host_latency_compensation'] is not False
            or manifest['reset'] != 'fresh instance; controls before mains-on'
            or manifest['dsp_lab'] != toolchain()
            or manifest['input_sha256'] != sha256(input_path)
            or manifest['output_sha256'] != sha256(case / 'candidate.wav')):
        raise ValueError('Independent candidate capture verification failed: ' + str(case))
    if set(manifest['readback']) != set(settings):
        raise ValueError('Candidate control readback names differ')
    ranges = {name: (lower, upper) for name, lower, upper in PARAMETERS}
    for name, value in settings.items():
        readback = manifest['readback'][name]
        lower, upper = ranges[name]
        if (not finite_tree(readback) or abs(readback['units'] - value) > 1e-4
                or abs(readback['normalized'] - (value - lower) / (upper - lower)) > 1e-6):
            raise ValueError('Candidate physical control readback differs: ' + name)
    evidence = {'audio_sha256': {'input': sha256(input_path), 'candidate': sha256(case / 'candidate.wav'),
                                'reference': sha256(case / 'reference/output.wav')},
                'capture_manifest_sha256': {'candidate': sha256(case / 'candidate-manifest.json'),
                                            'reference': sha256(case / 'reference/manifest.json')},
                'frames': len(source), 'all_audio_finite': True,
                'candidate_readback': manifest['readback'],
                'reference_readback': reference_manifest['readback'],
                'reported_latency_samples': {'candidate': manifest['reported_latency_samples'],
                                             'reference': reference_manifest['reported_latency_samples']}}
    return evidence, reference, candidate


def verify_studies(studies_root, results, binary, catalog, comparators, exact_anchor=None):
    """Second pass: all 210 raw/fixed metrics, calibrations, manifests and hashes.

    No render occurs here. Exact controls additionally compare every sample array
    to its declared historical comparator. All scalar fields must reproduce exactly.
    """
    root = Path(studies_root)
    if set(results) != set(SUITES):
        raise ValueError('All four studies required before independent readback')
    evidence, calibration_rows, replay_rows = {}, {}, []
    offsets = set()
    for suite in SUITES:
        summary = results[suite]
        validate_matrix(summary, suite)
        study_root = root / suite
        if study.read_json(study_root / 'summary.json') != summary:
            raise ValueError('On-disk study summary differs from returned study')
        calibration = summary['calibration']
        evidence_row, ref, cand = verify_capture(study_root / 'calibration', study_root / 'inputs/impulse.wav', study.controls(0), binary)
        at = 48000 // 4
        delays = {}
        for name, audio in (('reference', ref), ('candidate', cand)):
            peaks = [int(np.argmax(np.abs(audio[:, ch]))) - at for ch in range(2)]
            if peaks[0] != peaks[1] or np.max(np.abs(audio)) < 1e-6:
                raise ValueError('Independent impulse calibration failed')
            delays[name] = peaks[0]
        offset = delays['candidate'] - delays['reference']
        if (calibration['measured_impulse_peak_delay_samples'] != delays
                or calibration['candidate_offset_frames'] != offset
                or calibration['reported_latency_samples'] != evidence_row['reported_latency_samples']
                or study.read_json(study_root / 'calibration.json') != calibration):
            raise ValueError('Independent calibrated timing differs')
        offsets.add(offset)
        calibration_rows[suite] = evidence_row
        previous = ({r['id']: r for r in comparators[suite][exact_anchor]['rows']} if exact_anchor else {})
        previous_root = (Path(catalog['suites'][suite]['summaries'][exact_anchor]['path']).parent if exact_anchor else None)
        for row in summary['rows']:
            identifier = suite + '/' + row['id']
            if row['path'] != row['id']:
                raise ValueError('Case capture path differs from exact ID')
            case = study_root / row['path']
            input_path = study_root / 'inputs' / (row['id'].split('/')[0] + '.wav')
            capture, ref, cand = verify_capture(case, input_path, row['settings'], binary)
            if capture['reported_latency_samples'] != calibration['reported_latency_samples']:
                raise ValueError('Per-case reported latency differs from calibration: ' + identifier)
            recomputed = {'raw': compare(ref, cand, 48000), 'fixed_delay': compare(ref, cand, 48000, offset)}
            if any(recomputed[view] != row[view] for view in VIEWS):
                raise ValueError('Independent raw/fixed metric readback differs: ' + identifier)
            capture['all_metrics_finite'] = finite_tree(recomputed)
            if not capture['all_metrics_finite']:
                raise ValueError('Nonfinite independent scalar evidence')
            evidence[identifier] = capture
            if exact_anchor:
                prior = previous_root / previous[row['id']]['path'] / 'candidate.wav'
                prior_audio = study.read_float32_stereo(prior, 48000)
                replay_rows.append({'id': identifier, 'samples_byte_equal': cand.tobytes() == prior_audio.tobytes(),
                                    'new_wav_sha256': capture['audio_sha256']['candidate'], 'existing_wav_sha256': sha256(prior)})
    if len(evidence) != 210 or len(offsets) != 1:
        raise ValueError('Incomplete readback or cross-suite calibration mismatch')
    replay = None
    if exact_anchor:
        replay = {'anchor': exact_anchor, 'cases': len(replay_rows),
                  'all_samples_byte_equal': all(r['samples_byte_equal'] for r in replay_rows), 'rows': replay_rows}
        write_json(root.parent / 'control-replay.json', replay)
        if len(replay_rows) != 210 or not replay['all_samples_byte_equal']:
            raise ValueError('Exact control failed 210-case sample-byte replay')
    return {'case_count': 210, 'calibration_case_count': 4, 'rows': evidence,
            'calibration': calibration_rows, 'all_metrics_equal': True, 'control_replay': replay}


def capture_development(root, binary, sources, definitions, catalog, comparators, inputs, exact_anchor=None, finalize=None):
    """Own one DSP Lab audio workspace; retain all failed scratch before exit.

    On success keep all JSON records at root/studies and readback.json, with no
    retained audio subset. This policy deliberately forbids later audio rehash.
    """
    root = Path(root)
    with audio_workspace() as scratch:
        try:
            studies_root = scratch / 'studies'
            results = {}
            for suite, spec in SUITES.items():
                results[suite] = study.run(SimpleNamespace(
                    rate=48000, block=128, formants=study.FORMANTS, split='all',
                    probes=','.join(f'user-{i:02}' for i in range(spec['inputs'])), input=inputs[suite],
                    plan=False, candidate=Path(binary), reference=REFERENCE,
                    reuse_reference=Path(catalog['suites'][suite]['archive']), output=studies_root / suite,
                    candidate_source=sources, candidate_define=definitions))
            verified = verify_studies(studies_root, results, binary, catalog, comparators, exact_anchor)
            measured = aggregate(results, comparators)
            for row in measured['rows']:
                row.update(verified['rows'][row['id']])
            # JSON captures are retained verbatim, including the exact manifests.
            for path in sorted(studies_root.rglob('*.json')):
                destination = root / 'studies' / path.relative_to(studies_root)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
                if sha256(destination) != sha256(path):
                    raise ValueError('Capture scalar snapshot changed')
            write_json(root / 'readback.json', verified)
            if verified['control_replay'] is not None:
                write_json(root / 'control-replay.json', verified['control_replay'])
            write_json(root / 'audio-retention.json', {**AUDIO_RETENTION, 'status': 'verified_then_disposed',
                                                       'case_count': 210, 'calibration_case_count': 4,
                                                       'original_workspace': str(scratch)})
            return finalize(results, measured, verified) if finalize else (results, measured, verified)
        except BaseException as error:
            destination = root / 'failed-audio-workspace'
            # Move, do not selectively copy or delete: partial audio/diagnostics
            # survive even KeyboardInterrupt/SystemExit before DSP Lab cleanup.
            shutil.move(str(scratch), str(destination))
            write_json(root / 'audio-retention.json', {**AUDIO_RETENTION, 'status': 'entire_failure_workspace_retained',
                                                       'available_for_later_rehash': True,
                                                       'retained_workspace': str(destination), 'error': str(error)})
            raise

def run(args, *, model_loader=None):
    """Build once, run each old case once, independently verify before cleanup.

    Required args: manifest, candidate_id, catalog, output, plan. The explicit
    loader returns (models_module, manifest, candidate); models.validate_project
    owns the declared source law. Existing output roots are never modified.
    """
    if not args.plan and args.output is not None and Path(args.output).exists():
        raise FileExistsError('Output directory already exists')
    models, manifest, candidate = (load_candidate if model_loader is None else model_loader)(args.manifest, args.candidate_id)
    defines = candidate['definitions']
    if not isinstance(defines, dict) or any(not isinstance(k, str) or type(v) is not int for k, v in defines.items()):
        raise ValueError('Definitions must be an integer macro mapping')
    definitions = [f'{k}={v}' for k, v in sorted(defines.items())]
    project = Path(candidate['project_dir']).resolve(strict=True)
    is_control = candidate['candidate_id'] in {r['candidate_id'] for r in manifest['separate_controls']}
    exact_anchor = candidate.get('exact_anchor')
    if (is_control and exact_anchor not in ('S003', 'B088')) or (not is_control and exact_anchor is not None):
        raise ValueError('Only separate exact S003/B088 controls may request replay')
    plan = {'candidate': candidate, 'definitions': definitions, 'split': 'development',
            'separate_control': is_control, 'rate': 48000, 'block': 128, 'case_count': 210,
            'natural_input_count': 22, 'primary_case_count': 132, 'diagnostic_input_count': 8,
            'catalog': str(Path(args.catalog).resolve()), 'new_reference_capture': False,
            'source_project': str(project), 'policy': study.POLICY,
            'selection_score': '132 shifted natural cases, fixed-delay mixed change versus B088',
            'audio_retention': AUDIO_RETENTION, 'dsp_lab': toolchain()}
    if args.plan:
        print(json.dumps(plan, indent=2))
        return plan
    if args.output is None:
        raise ValueError('--output is required unless --plan is selected')
    root = Path(args.output).resolve()
    root.mkdir(parents=True, exist_ok=False)
    try:
        catalog, comparators, inputs, tracked = load_catalog(args.catalog)
        # The generator validator checks the exact source transformation, parent
        # identities and provenance; it must fail before any build or render.
        model_identity = models.validate_project(candidate, manifest)
        model = study.read_json(project / 'model-provenance.json')
        tracked.update({Path(p).resolve(): sha256(p) for p in dependency_paths()})
        tracked.update({Path(args.manifest).resolve(): sha256(args.manifest),
                        Path(models.__file__).resolve(): sha256(models.__file__),
                        project / 'model-provenance.json': sha256(project / 'model-provenance.json'),
                        project / 'plugin.json': sha256(project / 'plugin.json')})
        tracked.update({project / 'src' / p: h for p, h in bundle_hashes(project / 'src').items()})
        snapshot = root / 'project'
        shutil.copytree(project / 'src', snapshot / 'src')
        shutil.copy2(project / 'plugin.json', snapshot / 'plugin.json')
        shutil.copy2(args.manifest, root / 'manifest.json')
        shutil.copy2(project / 'model-provenance.json', root / 'model-provenance.json')
        if (bundle_hashes(snapshot / 'src') != bundle_hashes(project / 'src')
                or sha256(snapshot / 'plugin.json') != sha256(project / 'plugin.json')
                or sha256(root / 'manifest.json') != sha256(args.manifest)):
            raise ValueError('Declared source snapshot changed')
        sources = sorted(p for p in snapshot.rglob('*') if p.is_file())
        frozen = {**plan, 'source_sha256': {str(p.relative_to(root)): sha256(p) for p in sources},
                  'tracked_sha256': {str(p): h for p, h in tracked.items()},
                  'generator_sha256': sha256(models.__file__), 'manifest_sha256': sha256(root / 'manifest.json'),
                  'catalog_sha256': sha256(args.catalog), 'framework_sha256': bundle_hashes(ROOT / 'framework'),
                  'model_provenance_sha256': sha256(root / 'model-provenance.json'),
                  'model_identity': model_identity}
        write_json(root / 'frozen.json', frozen)
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('f500_sdk_build', ROOT / 'scripts/build.py')
        sdk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sdk)
        argv = [str(snapshot), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system',
                *[item for definition in definitions for item in ('--define', definition)]]
        binary = snapshot / 'build/native' / ('voxshift' + SUFFIX)
        with (root / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            builder = sdk.Builder(sdk.parse_args(argv), str(snapshot), sdk.load_manifest(str(snapshot)))
            if not builder.build_native(str(binary)):
                raise RuntimeError('SDK native build failed')
        compiler = shlex.split(builder.system_cxx) if isinstance(builder.system_cxx, str) else list(builder.system_cxx)
        compiler_path = Path(shutil.which(compiler[0])).resolve(strict=True)
        build = {'binary': str(binary), 'binary_sha256': sha256(binary), 'definitions': definitions,
                 'build_argv': argv, 'compiler': compiler, 'compiler_path': str(compiler_path),
                 'compiler_sha256': sha256(compiler_path),
                 'compiler_version': subprocess.run([*compiler, '--version'], check=True, capture_output=True, text=True).stdout,
                 'host_sim': 'not invoked; existing isolated candidate_host worker'}
        write_json(root / 'build.json', build)

        def finalize(results, measured, verified):
            # Every source/runtime/build check happens while complete audio still
            # exists, so a late failure also preserves the entire owned workspace.
            for path, digest in tracked.items():
                if sha256(path) != digest:
                    raise ValueError('Frozen execution input changed: ' + str(path))
            for path in sources:
                if sha256(path) != frozen['source_sha256'][str(path.relative_to(root))]:
                    raise ValueError('Compiled source snapshot changed')
            if sha256(binary) != build['binary_sha256'] or sha256(compiler_path) != build['compiler_sha256']:
                raise ValueError('Candidate/compiler binary changed')
            if models.validate_project(candidate, manifest) != model_identity:
                raise ValueError('Declared project identity changed')
            worst = measured['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions']
            report = {**frozen, **measured, 'status': 'measured_development',
                      'development_eligible': not is_control and measured['score_db'] < 0,
                      'control_replay': verified['control_replay'], 'candidate_sha256': sha256(binary),
                      'build_provenance_sha256': sha256(root / 'build.json'),
                      'worst_shifted_metric_regression_vs_B088_db': max(v['change_db'] for v in worst.values()),
                      'calibration': {s: r['calibration'] for s, r in results.items()},
                      'study_summary_sha256': {s: sha256(root / 'studies' / s / 'summary.json') for s in SUITES},
                      'independent_readback_sha256': sha256(root / 'readback.json'),
                      'historical_split_note': 'All F100/F200/F300/F400 recordings and former reservations are DEVELOPMENT.',
                      'conclusion': 'Development reference-fidelity evidence only; no sonic identity/listening/hardware verdict.'}
            write_json(root / 'summary.json', report)
            return report

        report = capture_development(root, binary, sources, definitions, catalog, comparators, inputs,
                                     exact_anchor=exact_anchor, finalize=finalize)
        print(json.dumps({'candidate_id': candidate['candidate_id'], 'score_db': report['score_db'],
                          'summary': str(root / 'summary.json')}), flush=True)
        return report
    except BaseException as error:
        if (root / 'summary.json').exists():
            (root / 'summary.json').rename(root / 'failed-summary.json')
        write_json(root / 'failure.json', {'status': 'failed', 'candidate_id': candidate['candidate_id'],
                                          'rankable': False, 'error': str(error)})
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-id', required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--catalog', type=Path, default=CATALOG)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--plan', action='store_true')
    args = parser.parse_args()
    try:
        run(args)
    except Exception as error:
        parser.exit(1, f'{type(error).__name__}: {error}\n')


if __name__ == '__main__':
    main()
