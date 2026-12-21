"""Read-only F500 control attestation; never render or read F500 reserved inputs.

Run with the pinned environment from the F500 checkout. DSP Lab supplies hashes
and report I/O; the existing plugin adapter supplies catalog/scoring semantics.
Disposed candidate audio cannot be independently reread by this attestation.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500 as runner
import formant500_models as models
from candidate_host import PARAMETERS
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from formant300_validation import dependency_paths


def read(path):
    return json.loads(Path(path).read_text())


def main():
    evidence = ROOT / 'evidence/formant-500'
    inventory = {}

    def checked(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = sha256(path)
        if expected is not None:
            assert actual == expected, str(path)
        if str(path) in inventory:
            assert inventory[str(path)] == actual, str(path)
        inventory[str(path)] = actual
        return {'path': str(path), 'sha256': actual}

    manifest_path = Path('/private/tmp/voxshift-f500-models-v3/candidates.json')
    manifest = read(manifest_path)
    checked(manifest_path)
    checked(models.__file__, manifest['generator_sha256'])
    catalog_path = evidence / 'development-catalog.json'
    catalog, comparators, _, catalog_tracked = runner.load_catalog(catalog_path)
    for path, digest in catalog_tracked.items():
        checked(path, digest)
    seal_path = evidence / 'precontrol-seal.json'
    seal = read(seal_path)
    checked(seal_path)
    for item in seal['records'] + seal['dependency_files']:
        checked(item['path'], item['sha256'])
    assert {r['path'] for r in seal['dependency_files']} == {str(p) for p in dependency_paths()}
    assert toolchain() == catalog['dsp_lab'] == seal['dsp_lab']
    compiler = seal['compiler']
    for item in [
        {'path': compiler['compiler_path'], 'sha256': compiler['compiler_sha256']},
        {'path': compiler['backend_path'], 'sha256': compiler['backend_sha256']},
        compiler['sdk_settings'],
    ]:
        checked(item['path'], item['sha256'])

    control_results = []
    for anchor in ('S003', 'B088'):
        root = Path('/private/tmp/voxshift-f500-control-' + anchor + '-001')
        summary = read(root / 'summary.json')
        frozen = read(root / 'frozen.json')
        replay = read(root / 'control-replay.json')
        readback = read(root / 'readback.json')
        retention = read(root / 'audio-retention.json')
        build = read(root / 'build.json')
        _, returned_manifest, candidate = models.load_candidate(manifest_path, anchor + '-control')
        assert returned_manifest == manifest and candidate == summary['candidate'] == frozen['candidate']
        assert candidate['exact_anchor'] == anchor and candidate['eligible'] is False and candidate['control'] is True
        assert summary['separate_control'] is True and summary['development_eligible'] is False
        assert models.validate_project(candidate, manifest) == summary['model_identity'] == frozen['model_identity']
        assert summary['status'] == 'measured_development'
        assert summary['dsp_lab'] == frozen['dsp_lab'] == toolchain()
        assert sha256(root / 'manifest.json') == sha256(manifest_path) == summary['manifest_sha256']
        assert sha256(catalog_path) == summary['catalog_sha256']
        assert sha256(models.__file__) == summary['generator_sha256']
        assert sha256(root / 'model-provenance.json') == summary['model_provenance_sha256']
        source_project = Path(candidate['project_dir'])
        assert bundle_hashes(root / 'project/src') == bundle_hashes(source_project / 'src')
        assert sha256(root / 'project/plugin.json') == sha256(source_project / 'plugin.json')
        anchor_seal_path = ROOT / ('evidence/formant-400/finalists-frozen.json' if anchor == 'S003'
                                   else 'evidence/formant-100/finalists-frozen.json')
        checked(anchor_seal_path)
        anchor_seal = read(anchor_seal_path)
        anchor_entry, = [item for item in anchor_seal['candidates'] if item['candidate_id'] == anchor]
        expected_anchor_sources = {Path(path).name: digest for path, digest in anchor_entry['source_sha256'].items()
                                   if Path(path).parent.name == 'src'}
        assert bundle_hashes(root / 'project/src') == expected_anchor_sources
        for relative, digest in summary['source_sha256'].items():
            checked(root / relative, digest)
        for path, digest in summary['tracked_sha256'].items():
            checked(path, digest)
        assert summary['framework_sha256'] == bundle_hashes(ROOT / 'framework')
        assert build['compiler'] == compiler['compiler_command']
        assert build['compiler_path'] == compiler['compiler_path']
        assert build['compiler_sha256'] == compiler['compiler_sha256']
        assert build['definitions'] == summary['definitions']
        assert build['build_argv'][0] == str(root / 'project')
        assert sha256(build['binary']) == build['binary_sha256'] == summary['candidate_sha256']
        checked(build['binary'], build['binary_sha256'])
        checked(root / 'build.json', summary['build_provenance_sha256'])
        checked(root / 'readback.json', summary['independent_readback_sha256'])
        assert readback['case_count'] == replay['cases'] == 210
        assert readback['calibration_case_count'] == 4 and len(readback['calibration']) == 4
        assert readback['all_metrics_equal'] is True
        assert replay['anchor'] == anchor and replay['all_samples_byte_equal'] is True
        assert replay == readback['control_replay'] == summary['control_replay']
        replay_by_id = {r['id']: r for r in replay['rows']}
        assert len(replay_by_id) == len(replay['rows']) == len(readback['rows']) == 210
        assert all(r['samples_byte_equal'] is True for r in replay['rows'])
        assert retention['status'] == 'verified_then_disposed'
        assert retention['available_for_later_rehash'] is False and retention['retained_audio_subset'] == []
        assert retention['case_count'] == 210 and retention['calibration_case_count'] == 4
        assert not Path(retention['original_workspace']).exists()
        assert not list(root.rglob('*.wav'))

        studies = {suite: read(root / 'studies' / suite / 'summary.json') for suite in runner.SUITES}
        recomputed = runner.aggregate(studies, comparators)
        for row in recomputed['rows']:
            row.update(readback['rows'][row['id']])
        for key, value in recomputed.items():
            assert summary[key] == value, (anchor, key)
        # All raw/fixed absolute scalar dictionaries also equal the historical
        # exact anchor, without fitting or recomputing from disposed new audio.
        capture_rows = []
        for suite in runner.SUITES:
            study = studies[suite]
            checked(root / 'studies' / suite / 'summary.json', summary['study_summary_sha256'][suite])
            prior = {row['id']: row for row in comparators[suite][anchor]['rows']}
            offsets = study['calibration']['candidate_offset_frames']
            assert study['calibration'] == summary['calibration'][suite]
            for row in study['rows']:
                for view in runner.VIEWS:
                    assert row[view] == prior[row['id']][view]
                case = root / 'studies' / suite / row['path']
                assert read(case / 'comparison.json') == row
                capture_rows.append((suite + '/' + row['id'], case, row['settings'], False))
            capture_rows.append((suite + '/calibration', root / 'studies' / suite / 'calibration', runner.study.controls(0), True))
        for identifier, case, settings, calibration in capture_rows:
            data = readback['calibration'][identifier.split('/')[0]] if calibration else readback['rows'][identifier]
            candidate_manifest = read(case / 'candidate-manifest.json')
            reference_manifest = read(case / 'reference/manifest.json')
            reuse = read(case / 'reference-reuse.json')
            checked(case / 'candidate-manifest.json', data['capture_manifest_sha256']['candidate'])
            checked(case / 'reference/manifest.json', data['capture_manifest_sha256']['reference'])
            checked(Path(reuse['source_case']) / 'reference/manifest.json', reuse['source_manifest_sha256'])
            assert reuse['source_manifest_sha256'] == data['capture_manifest_sha256']['reference']
            assert candidate_manifest['plugin_sha256'] == build['binary_sha256']
            assert candidate_manifest['dsp_lab'] == reference_manifest['dsp_lab'] == toolchain()
            assert candidate_manifest['settings'] == settings
            assert reference_manifest['settings'] == runner.reference_controls(settings)
            assert reference_manifest['readback'] == data['reference_readback'] == runner.reference_controls(settings)
            assert candidate_manifest['readback'] == data['candidate_readback']
            assert candidate_manifest['input_sha256'] == reference_manifest['input_sha256'] == data['audio_sha256']['input']
            assert candidate_manifest['output_sha256'] == data['audio_sha256']['candidate']
            assert reference_manifest['output_sha256'] == data['audio_sha256']['reference']
            assert candidate_manifest['frames'] == data['frames']
            assert data['all_audio_finite'] is True
            assert candidate_manifest['sample_rate'] == reference_manifest['sample_rate'] == 48000
            assert candidate_manifest['block_size'] == reference_manifest['block_size'] == 128
            assert candidate_manifest['normalization'] == reference_manifest['normalization'] == 'none'
            assert candidate_manifest['host_latency_compensation'] is reference_manifest['host_latency_compensation'] is False
            assert candidate_manifest['reset'] == 'fresh instance; controls before mains-on'
            assert reference_manifest['reset'] == 'fresh instance, reset=False'
            assert candidate_manifest['reported_latency_samples'] == data['reported_latency_samples']['candidate']
            assert reference_manifest['reported_latency_samples'] == data['reported_latency_samples']['reference']
            for name, lower, upper in PARAMETERS:
                value = candidate_manifest['readback'][name]
                assert abs(value['units'] - settings[name]) <= 1e-4
                assert abs(value['normalized'] - (settings[name] - lower) / (upper - lower)) <= 1e-6
            if not calibration:
                replay_row = replay_by_id[identifier]
                assert data['all_metrics_finite'] is True
                assert replay_row['new_wav_sha256'] == data['audio_sha256']['candidate']
                suite, rest = identifier.split('/', 1)
                historical_root = Path(catalog['suites'][suite]['summaries'][anchor]['path']).parent
                checked(historical_root / rest / 'candidate.wav', replay_row['existing_wav_sha256'])
                # The whole old/new WAV digests agree as well as the retained
                # sample-array equality verdict. Only the historical WAV exists.
                assert replay_row['new_wav_sha256'] == replay_row['existing_wav_sha256']
        records = [checked(p) for p in sorted(root.rglob('*.json'))]
        control_results.append({
            'anchor': anchor, 'root': str(root), 'passed': True,
            'cases': 210, 'calibrations': 4, 'retained_capture_manifest_pairs_checked': 214,
            'exact_replay_rows': 210, 'matching_old_new_wav_digests': 210,
            'historical_wav_files_rehashed': 210, 'new_disposed_wav_files_rehashed': 0,
            'all_raw_fixed_scalar_dicts_equal_exact_anchor': True,
            'all_aggregate_and_row_fields_recomputed_exactly': True,
            'score_db': summary['score_db'], 'dR_db': summary['dR_db'], 'dS_db': summary['dS_db'],
            'control_ineligible': True, 'binary': checked(build['binary']),
            'source_identity': summary['model_identity'],
            'direct_complete_source_equal_old_frozen_anchor': True,
            'old_anchor_seal': checked(anchor_seal_path),
            'json_records': records,
        })

    log = Path('/private/tmp/voxshift-f500-root-tests-001.log')
    log_text = log.read_text()
    assert re.search(r'Ran 95 tests in 17\.451s', log_text)
    assert 'OK (skipped=8)' in log_text
    skipped = [line for line in log_text.splitlines() if "... skipped '" in line]
    assert len(skipped) == 8
    test_record = {'log': checked(log), 'tests_discovered': 95, 'passed': 87, 'skipped': 8,
                   'native_or_host_dependent_skips': skipped, 'rerun_by_this_agent': False}
    result = {
        'schema': 'voxshift-f500-agent089-control-attestation-v1', 'passed': True,
        'scope': 'Retained control sources/build/capture manifests/scalars and historical WAV digests; no rerender or F500 private access.',
        'controls': control_results, 'runtime': toolchain(),
        'dependency_inventory_count': len(seal['dependency_files']),
        'catalog_tracked_count': len(catalog_tracked), 'tests': test_record,
        'audit_attempts': [
            {'log': checked(evidence / 'reproduction/agent089/audit-attempt001.log'),
             'status': 'read_only_audit_driver_path_assumption_failed',
             'reason': 'Expected source archive manifest at case/manifest.json; actual stable archive layout is case/reference/manifest.json. Corrected reproducer; no data or captures changed.'},
            {'log': checked(evidence / 'reproduction/agent089/audit-attempt002.log'),
             'status': 'all_initial_checks_passed',
             'note': 'Final run additionally compares complete source trees directly against historical frozen-anchor source hashes.'},
        ],
        'compiler_attestation': compiler,
        'checked_file_count': len(inventory),
        'checked_files': [{'path': p, 'sha256': h} for p, h in sorted(inventory.items())],
        'limitations': [
            'New candidate/reference/input audio was explicitly disposed after the original independent full readback. This attestation cannot repeat that readback or directly rehash new audio.',
            'Retained manifests and complete prior readback/replay records are internally consistent; old/new WAV digests also agree, and the still-retained historical exact-anchor WAVs were rehashed.',
            'No Little AlterBoy hosting, protected implementation inspection, native render, new test run, F500 private data access or sonic/listening/hardware qualification occurred.',
            'The test log reports 95 discovered tests: 87 passed and eight explicitly skipped. Skipped host/native integration checks are not treated as passed.',
        ],
    }
    write_json(evidence / 'agent089-controls-report.json', result)
    print(json.dumps({'passed': True, 'controls': 2, 'cases': 420, 'calibrations': 8,
                      'files_checked': len(inventory), 'report': str(evidence / 'agent089-controls-report.json')}))


if __name__ == '__main__':
    main()
