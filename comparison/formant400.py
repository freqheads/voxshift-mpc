#!/usr/bin/env python3
"""F400's three-archive isolated-formant development policy and thin runner.

SDK Builder compiles the declared own-source plugin. formant_study and DSP Lab
own capture reuse, float transport, finite audio validation and all measurements.
Only VoxShift's 154-case accounting, source identities and ranking live here.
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
from formant100 import finite_tree
from formant200_validation import checked_file
from formant300 import validate_comparator_check
from formant300_validation import dependency_paths
import formant_study as study
from run import ROOT, REFERENCE, SUFFIX, reference_controls

SUITES = {'f100': {'inputs': 6, 'natural': 4},
          'f200': {'inputs': 8, 'natural': 6},
          'f300': {'inputs': 8, 'natural': 6}}
COMPARATORS = ('original', 'B088', 'P001')
METRICS = ('residual_rms_dbfs', 'spectral_magnitude_rmse_db')
VIEWS = ('raw', 'fixed_delay')
CATALOG = ROOT / 'evidence/formant-400/development-catalog.json'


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
    """Return 154 rows; equally weight 16 natural inputs and six shifts (96 cases).

    comparators is suite -> name -> completed study summary. Neutral/diagnostic
    rows contribute no primary weight. Raw and fixed-offset absolute metrics,
    component deltas, medians, counts, groups and failures remain inspectable.
    """
    if set(results) != set(SUITES) or set(comparators) != set(SUITES):
        raise ValueError('All three declared development suites are required')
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
    return {'case_count': 154, 'natural_input_count': 16, 'diagnostic_input_count': 6,
            'rankable': True, 'all_metrics_finite': True, 'all_audio_finite': True,
            'audio_finite_evidence': 'DSP Lab render_float32/read_float32_stereo reject nonfinite audio',
            'selection_score': 'aggregate.shifted.fixed_delay.vs_B088.natural.mixed_score_db',
            'score_db': primary['mixed_score_db'], 'dR_db': primary['dR_db'], 'dS_db': primary['dS_db'],
            'score_policy': '0.5*(residual RMS dBFS delta + spectral magnitude RMSE dB delta); lower improves, no perceptual-distance interpretation',
            'weight_policy': '16 natural inputs equally, each six nonzero formants equally (96 cases); neutral and six diagnostics have zero primary weight',
            'aggregate': groups, 'rows': rows}


def load_catalog(path):
    """Verify explicit historical source/build/archive/input identities, without F400 data."""
    path = Path(path).resolve(strict=True)
    catalog = study.read_json(path)
    if set(catalog['suites']) != set(SUITES) or set(catalog['comparators']) != set(COMPARATORS):
        raise ValueError('Catalog must name three suites and original/B088/P001')
    tracked = {path: sha256(path)}

    def checked(record):
        p = checked_file(record)
        if p in tracked and tracked[p] != record['sha256']:
            raise ValueError('Conflicting evidence identity')
        tracked[p] = record['sha256']
        return p

    for name, entry in catalog['comparators'].items():
        binary = checked(entry['binary'])
        if name == 'P001':
            seal = study.read_json(checked(entry['frozen_source']))
            matches = [r for r in seal['candidates'] if r['candidate_id'] == name]
            if len(matches) != 1:
                raise ValueError('Exact P001 source declaration is missing')
            build = matches[0]
            compiled = study.read_json(checked(build['build_provenance']))
            if compiled['binary_sha256'] != build['binary_sha256']:
                raise ValueError('P001 build record differs from frozen source declaration')
            agreement = study.read_json(checked(seal['comparator_development_byte_check']))
            validate_comparator_check(agreement)
            compiler = study.read_json(checked(seal['compiler_attestation']))
            checked({'path': compiler['compiler_path'], 'sha256': compiler['compiler_sha256']})
            checked({'path': compiler['backend_path'], 'sha256': compiler['backend_sha256']})
            checked(compiler['sdk_settings'])
        else:
            build = study.read_json(checked(entry['build_provenance']))
            if build['name'] != name:
                raise ValueError('Comparator build name differs')
            checked({'path': str(Path(build['source_project']) / 'plugin.json'),
                     'sha256': build['plugin_manifest_sha256']})
        if str(binary) != build['binary'] or entry['binary']['sha256'] != build['binary_sha256']:
            raise ValueError('Comparator binary/source linkage differs: ' + name)
        for source, digest in build['source_sha256'].items():
            checked({'path': source, 'sha256': digest})
        for key in ('source_archive', 'framework_archive', 'sdk_archive'):
            checked(build[key])

    comparators, inputs = {}, {}
    for suite, spec in SUITES.items():
        declared = catalog['suites'][suite]
        if any(declared[k] != spec[k] for k in ('inputs', 'natural')):
            raise ValueError('Catalog class counts differ: ' + suite)
        prepared = study.read_json(checked(declared['manifest']))['inputs']
        if (len(prepared) != spec['inputs']
                or [e['kind'] == 'dry_vocal' for e in prepared]
                != [True] * spec['natural'] + [False] * (spec['inputs'] - spec['natural'])):
            raise ValueError('Historical ordered input classes differ: ' + suite)
        inputs[suite] = [checked({'path': e['prepared_path'], 'sha256': e['prepared_sha256']})
                         for e in prepared]
        archive_summary = Path(declared['archive']) / 'summary.json'
        tracked[archive_summary] = sha256(archive_summary)
        if set(declared['summaries']) != set(COMPARATORS):
            raise ValueError('All three comparator summaries are required')
        comparators[suite] = {}
        for name in COMPARATORS:
            summary = study.read_json(checked(declared['summaries'][name]))
            validate_matrix(summary, suite)
            if (summary['status'] != 'measured'
                    or summary['candidate_sha256'] != catalog['comparators'][name]['binary']['sha256']
                    or [e['sha256'] for e in summary['user_inputs']]
                    != [e['prepared_sha256'] for e in prepared]):
                raise ValueError('Comparator summary/build/input linkage differs: ' + name + '/' + suite)
            comparators[suite][name] = summary
    if catalog['dsp_lab'] != toolchain():
        raise ValueError('DSP Lab runtime differs from declared development catalog')
    return catalog, comparators, inputs, tracked


def load_candidate(path, identifier):
    """Select one declared grid model or explicitly separate, non-eligible control."""
    models = importlib.import_module('formant400_models')
    manifest = study.read_json(path)
    candidates = manifest['candidates']
    if (manifest['protocol'] != models.PROTOCOL or len(candidates) != 80
            or len({r['candidate_id'] for r in candidates}) != 80
            or [{k: v for k, v in r.items() if k != 'project_dir'} for r in candidates] != models.grid()
            or manifest['generator_sha256'] != sha256(models.__file__)):
        raise ValueError('Expected the exact frozen F400 declaration/generator')
    controls = manifest['separate_controls']
    if [{k: v for k, v in r.items() if k != 'project_dir'} for r in controls] != models.controls():
        raise ValueError('Separate control declarations differ')
    matches = [r for r in [*candidates, *controls] if r['candidate_id'] == identifier]
    if len(matches) != 1:
        raise ValueError('Select one predeclared grid candidate or separate control')
    return models, manifest, matches[0]


def run(args, *, model_loader=None):
    """Build once and measure three existing archives; refuse any reused output root."""
    if not args.plan and args.output is not None and Path(args.output).exists():
        raise FileExistsError('Output directory already exists')
    loader = load_candidate if model_loader is None else model_loader
    models, manifest, candidate = loader(args.manifest, args.candidate_id)
    defines = candidate['definitions']
    if not isinstance(defines, dict) or any(not isinstance(k, str) or type(v) is not int
                                            for k, v in defines.items()):
        raise ValueError('Definitions must be an integer macro mapping')
    definitions = [f'{k}={v}' for k, v in sorted(defines.items())]
    project = Path(candidate['project_dir']).resolve(strict=True)
    is_control = candidate['candidate_id'] in {r['candidate_id'] for r in manifest['separate_controls']}
    plan = {'candidate': candidate, 'definitions': definitions, 'split': 'development',
            'separate_control': is_control,
            'rate': 48000, 'block': 128, 'case_count': 154, 'natural_input_count': 16,
            'primary_case_count': 96, 'diagnostic_input_count': 6,
            'catalog': str(Path(args.catalog).resolve()), 'new_reference_capture': False,
            'source_project': str(project), 'policy': study.POLICY,
            'selection_score': '96 shifted natural cases, fixed-delay mixed change versus B088',
            'dsp_lab': toolchain()}
    if args.plan:
        print(json.dumps(plan, indent=2))
        return plan
    if candidate.get('reuse_only'):
        raise ValueError('Exact adaptive parent controls require the explicit reuse adapter; never rerender them')
    if args.output is None:
        raise ValueError('--output is required unless --plan is selected')
    root = Path(args.output).resolve()
    root.mkdir(parents=True, exist_ok=False)
    try:
        catalog, comparators, inputs, tracked = load_catalog(args.catalog)
        model = study.read_json(project / 'model-provenance.json')
        if (model['declaration'] != candidate
                or model['generator_sha256'] != sha256(models.__file__)
                or model['manifest_sha256'] != sha256(project / 'plugin.json')
                or model['source_sha256'] != {'src/' + k: v for k, v in bundle_hashes(project / 'src').items()}):
            raise ValueError('Generated source/declaration differs from its provenance')
        parent = (models.SOURCE / 'src/VoiceEngine.h').read_text()
        identifier = candidate['candidate_id']
        if not is_control:
            expected_engine = models.patch_model(parent, candidate)
        elif identifier == 'B088-control':
            expected_engine = models.original_b088(parent)
        elif identifier == 'P001-control':
            expected_engine = parent
        else:
            expected_engine = models.patch_availability(parent)
        if (project / 'src/VoiceEngine.h').read_text() != expected_engine:
            raise ValueError('Source is not the declared generator transformation')
        for original in (models.SOURCE / 'src').iterdir():
            if original.is_file() and original.name != 'VoiceEngine.h':
                if sha256(project / 'src' / original.name) != sha256(original):
                    raise ValueError('Non-engine parent source changed')
        if sha256(project / 'plugin.json') != sha256(models.SOURCE / 'plugin.json'):
            raise ValueError('Parent plugin manifest changed')
        tracked.update({Path(p).resolve(): sha256(p) for p in dependency_paths()})
        tracked.update({Path(args.manifest).resolve(): sha256(args.manifest),
                        Path(models.__file__).resolve(): sha256(models.__file__),
                        project / 'model-provenance.json': sha256(project / 'model-provenance.json'),
                        project / 'plugin.json': sha256(project / 'plugin.json')})
        tracked.update({(project / 'src' / rel): digest for rel, digest in bundle_hashes(project / 'src').items()})
        scratch = root / 'project'
        shutil.copytree(project / 'src', scratch / 'src')
        shutil.copy2(project / 'plugin.json', scratch / 'plugin.json')
        shutil.copy2(args.manifest, root / 'manifest.json')
        shutil.copy2(project / 'model-provenance.json', root / 'model-provenance.json')
        if (model['source_sha256'] != {'src/' + k: v for k, v in bundle_hashes(scratch / 'src').items()}
                or sha256(scratch / 'plugin.json') != model['manifest_sha256']
                or sha256(root / 'manifest.json') != sha256(args.manifest)):
            raise ValueError('Source/manifest changed during snapshot')
        sources = sorted(p for p in scratch.rglob('*') if p.is_file())
        frozen = {**plan, 'source_sha256': {str(p.relative_to(root)): sha256(p) for p in sources},
                  'tracked_sha256': {str(p): digest for p, digest in tracked.items()},
                  'generator_sha256': sha256(models.__file__), 'manifest_sha256': sha256(root / 'manifest.json'),
                  'catalog_sha256': sha256(args.catalog), 'framework_sha256': bundle_hashes(ROOT / 'framework'),
                  'model_provenance_sha256': sha256(root / 'model-provenance.json')}
        write_json(root / 'frozen.json', frozen)
        sys.path.insert(0, str(ROOT / 'scripts'))
        spec = importlib.util.spec_from_file_location('f400_sdk_build', ROOT / 'scripts/build.py')
        sdk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sdk)
        argv = [str(scratch), '--target', 'native', '--toolchain', 'gcc', '--native-toolchain', 'system',
                *[item for definition in definitions for item in ('--define', definition)]]
        binary = scratch / 'build/native' / ('voxshift' + SUFFIX)
        with (root / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            builder = sdk.Builder(sdk.parse_args(argv), str(scratch), sdk.load_manifest(str(scratch)))
            if not builder.build_native(str(binary)):
                raise RuntimeError('SDK native build failed')
        compiler = shlex.split(builder.system_cxx) if isinstance(builder.system_cxx, str) else list(builder.system_cxx)
        compiler_path = Path(shutil.which(compiler[0])).resolve(strict=True)
        build = {'binary': str(binary), 'binary_sha256': sha256(binary), 'definitions': definitions,
                 'build_argv': argv, 'compiler': compiler, 'compiler_path': str(compiler_path),
                 'compiler_sha256': sha256(compiler_path),
                 'compiler_version': subprocess.run([*compiler, '--version'], check=True,
                                                    capture_output=True, text=True).stdout,
                 'host_sim': 'not invoked; existing isolated candidate_host worker'}
        write_json(root / 'build.json', build)
        results = {}
        for suite, spec in SUITES.items():
            results[suite] = study.run(SimpleNamespace(
                rate=48000, block=128, formants=study.FORMANTS, split='all',
                probes=','.join(f'user-{i:02}' for i in range(spec['inputs'])), input=inputs[suite],
                plan=False, candidate=binary, reference=REFERENCE,
                reuse_reference=Path(catalog['suites'][suite]['archive']), output=root / 'studies' / suite,
                candidate_source=sources, candidate_define=definitions))
        if len({r['calibration']['candidate_offset_frames'] for r in results.values()}) != 1:
            raise ValueError('Cross-suite neutral calibration offsets differ')
        for path, digest in tracked.items():
            if sha256(path) != digest:
                raise ValueError('Frozen execution input changed: ' + str(path))
        for path in sources:
            if sha256(path) != frozen['source_sha256'][str(path.relative_to(root))]:
                raise ValueError('Compiled source snapshot changed')
        if sha256(binary) != build['binary_sha256'] or sha256(compiler_path) != build['compiler_sha256']:
            raise ValueError('Candidate/compiler binary changed')
        measured = aggregate(results, comparators)
        replay = None
        if is_control and candidate['exact_anchor'] is not None:
            anchor = candidate['exact_anchor']
            replay_rows = []
            for suite in SUITES:
                previous = {r['id']: r for r in comparators[suite][anchor]['rows']}
                previous_root = Path(catalog['suites'][suite]['summaries'][anchor]['path']).parent
                for row in results[suite]['rows']:
                    fresh_path = root / 'studies' / suite / row['path'] / 'candidate.wav'
                    prior_path = previous_root / previous[row['id']]['path'] / 'candidate.wav'
                    equal = (study.read_float32_stereo(fresh_path, 48000).tobytes()
                             == study.read_float32_stereo(prior_path, 48000).tobytes())
                    replay_rows.append({'id': suite + '/' + row['id'], 'samples_byte_equal': equal,
                                        'new_wav_sha256': sha256(fresh_path),
                                        'existing_wav_sha256': sha256(prior_path)})
            replay = {'anchor': anchor, 'cases': len(replay_rows),
                      'all_samples_byte_equal': all(r['samples_byte_equal'] for r in replay_rows),
                      'rows': replay_rows}
            write_json(root / 'control-replay.json', replay)
            if len(replay_rows) != 154 or not replay['all_samples_byte_equal']:
                raise ValueError('Source-exact control did not reproduce all 154 comparator arrays')
        for row in measured['rows']:
            suite, identifier = row['id'].split('/', 1)
            case = root / 'studies' / suite / identifier
            row['audio_sha256'] = {'input': study.read_json(case / 'candidate-manifest.json')['input_sha256'],
                                   'candidate': sha256(case / 'candidate.wav'),
                                   'reference': sha256(case / 'reference/output.wav')}
            row['capture_manifest_sha256'] = {'candidate': sha256(case / 'candidate-manifest.json'),
                                              'reference': sha256(case / 'reference/manifest.json')}
        worst = measured['aggregate']['shifted']['fixed_delay']['vs_B088']['all']['worst_metric_regressions']
        report = {**frozen, **measured, 'status': 'measured_development',
                  'development_eligible': not is_control and measured['score_db'] < 0,
                  'control_replay': replay,
                  'candidate_sha256': sha256(binary), 'build_provenance_sha256': sha256(root / 'build.json'),
                  'worst_shifted_metric_regression_vs_B088_db': max(v['change_db'] for v in worst.values()),
                  'calibration': {s: r['calibration'] for s, r in results.items()},
                  'study_summary_sha256': {s: sha256(root / 'studies' / s / 'summary.json') for s in SUITES},
                  'historical_split_note': 'All F100/F200/F300 recordings and formerly reserved material are now development.',
                  'conclusion': 'Development reference-fidelity evidence only; no sonic identity/listening/hardware verdict.'}
        write_json(root / 'summary.json', report)
        print(json.dumps({'candidate_id': candidate['candidate_id'], 'score_db': report['score_db'],
                          'summary': str(root / 'summary.json')}), flush=True)
        return report
    except Exception as error:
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
