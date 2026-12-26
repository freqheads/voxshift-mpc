"""Named response34 source/scalar retention; never invokes a DSP experiment."""
from pathlib import Path
import collections
import copy
import hashlib
import importlib.util
import json
import math
import shutil

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path('/private/tmp/voxshift-blocked34-response-qualification')
PRODUCTION = SOURCE / 'response-production34'
OUT = ROOT / 'evidence/blocked-pitch/response34'
RECIPES = ROOT / 'research/blocked-pitch/response34'
PRIVACY_SOURCE = RECIPES.parent / 'qualification34/retain_completed34.py'
spec = importlib.util.spec_from_file_location('voxshift34_named_retention_privacy', PRIVACY_SOURCE)
privacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(privacy)
EXPECTED_SUMMARY = '391c6e792007efc205e2ed4aa301396a0850e297ecc98e8c7b92cc430a8c2a1c'


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def compact_scan(scan):
    scan = copy.deepcopy(scan)
    rows = scan.pop('rows')
    fields = sorted({key for row in rows for key in row})
    ranges = {}
    for key in fields:
        values = [row.get(key) for row in rows]
        numeric = [value for value in values if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)]
        booleans = [value for value in values if isinstance(value, bool)]
        record = {'present_count': sum(key in row for row in rows), 'null_count': sum(value is None for value in values)}
        if numeric:
            record.update(minimum=min(numeric), maximum=max(numeric), finite_count=len(numeric))
        if booleans:
            record.update(true_count=sum(booleans), false_count=len(booleans) - sum(booleans))
        if key == 'support' and values:
            assert all(isinstance(value, list) and len(value) == 2 for value in values)
            record['minimum_start_frame'] = min(value[0] for value in values)
            record['maximum_stop_frame'] = max(value[1] for value in values)
        ranges[key] = record
    scan['raw_rows_omitted'] = {'count': len(rows),
        'canonical_json_sha256': hashlib.sha256(canonical(rows).encode()).hexdigest(),
        'recorded_field_ranges_and_counts': ranges,
        'units': 'source_amplitude/target_amplitude are the recorded unfitted projection amplitudes; support/after_event are frames; rank, leakage and condition retain their original meanings.',
        'retention': 'Raw curve rows remain local unchanged; scalar scan verdicts, first/sustained endpoints and recorded level/range counts remain here.'}
    return scan


def compact_summary(value):
    value = copy.deepcopy(value)
    for family in value['calibration']:
        for window in family['windows']:
            window['scans'] = {kind: compact_scan(scan) for kind, scan in window['scans'].items()}
    value['retention'] = 'All90 case declarations/captures/prefixes/raw levels/tracking/projection-window verdicts/replays are unchanged. Only dense calibration scan rows are replaced by explicit hashes/counts/recorded scalar ranges; original summary remains local unchanged.'
    return value


def compact_curves(value):
    return {name: [compact_scan(scan) for scan in scans] for name, scans in value.items()}


def main():
    if OUT.exists() or (RECIPES / 'README.md').exists():
        raise FileExistsError('Fresh response34 retention destinations required')
    if sha256(PRODUCTION / 'summary.json') != EXPECTED_SUMMARY:
        raise ValueError('Exact completed production response summary required')
    summary = json.loads((PRODUCTION / 'summary.json').read_text())
    parent = json.loads((SOURCE / 'root-native-response-process34.json').read_text())
    assert len(summary['cases']) == 90 and len(summary['actual_definitions']) == 28
    assert summary['contraction'] == 'production' and summary['source_unchanged'] is True
    assert summary['scratch_removed'] is True and summary['audio_retained'] is False
    assert summary['production_qualified'] is False and summary['no_fitting'] is True
    assert [row['stage'] for row in parent['steps']] == ['prepare', 'production']
    assert all(row['returncode'] == 0 and row['argv'] == row['actual_completed_process_args']
               and row['finalized_after_run_case_cleanup'] is True for row in parent['steps'])
    expected_metadata = [meta for case in summary['cases']
                         for meta in [*case['captures'].values(), *[r['metadata'] for r in case['exact_replays']]]]
    replays = [replay for case in summary['cases'] for replay in case['exact_replays']]
    assert len(expected_metadata) == 540 and len(replays) == 360 and all(row['exact'] is True for row in replays)
    assert all(case['prefix_output_exact'] is True for case in summary['cases'])
    counter_names = ('modelFailures', 'futureReadAttempts', 'staleReadAttempts', 'filterFailures')
    assert all(meta['round_to_nearest_preserved'] is True and all(meta['maximum_observations'][key] == 0 for key in counter_names) for meta in expected_metadata)
    files, mapping, curve_records = [], [], []
    E, R = 'evidence/blocked-pitch/response34', 'research/blocked-pitch/response34'
    with audio_workspace() as scratch:
        stage = Path(scratch)
        def retain(source, relative, transform=None):
            source = Path(source)
            assert source.is_file() and not source.is_symlink() and source.suffix in privacy.ALLOWED
            raw = source.read_bytes()
            text = raw.decode('utf-8')
            removed = []
            policy = 'exact bytes'
            if source.suffix == '.json':
                value = json.loads(text)
                if transform:
                    value = transform(value)
                    policy = 'derived scalar curve retention; original remains local unchanged'
                value = privacy.public_json(value, removed)
                if transform or removed:
                    text = json.dumps(value, indent=2, allow_nan=False) + '\n'
            elif privacy.CHAT_ID.search(text):
                text = privacy.CHAT_ID.sub('[cross-chat identifier omitted]', text)
                removed.append('cross-chat identifiers')
            if removed and not transform:
                policy = 'derived public text; approval/coordination identifiers omitted'
            assert not privacy.CHAT_ID.search(text) and not any(pattern.search(text) for pattern in privacy.SECRET_PATTERNS)
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
            if policy == 'exact bytes':
                assert sha256(source) == sha256(target)
            row = {'original_path': str(source), 'original_sha256': sha256(source),
                   'original_bytes': len(raw), 'retained_path': relative,
                   'exported_sha256': sha256(target), 'exported_bytes': target.stat().st_size,
                   'retention': policy}
            if removed:
                row['omitted_fields'] = sorted(set(removed))
            files.append(row)
            mapping.append({'source': str(source), 'destination': relative,
                            'transform': transform.__name__ if transform else 'public text filter only'})

        for source in sorted(SOURCE.iterdir()):
            if source.is_file() and source.suffix in privacy.ALLOWED:
                target = R + '/source' if source.suffix in {'.py', '.cpp', '.md', '.patch'} else E + '/bindings-and-processes'
                retain(source, target + '/' + source.name)
        for source in sorted((SOURCE / 'pre-execution-source-only').iterdir()):
            if source.is_file():
                retain(source, E + '/history/pre-execution-source-only/' + source.name)
        for source in sorted((SOURCE / 'freeze34').rglob('*')):
            if not source.is_file() or source.is_symlink() or 'source' in source.relative_to(SOURCE / 'freeze34').parts:
                continue
            if source.suffix not in privacy.ALLOWED:
                continue
            relative = str(source.relative_to(SOURCE / 'freeze34'))
            target = R + '/freeze' if source.suffix in {'.py', '.cpp'} else E + '/freeze'
            retain(source, target + '/' + relative)
        retain(PRODUCTION / 'summary.json', E + '/production/summary.json', compact_summary)
        for case in summary['cases']:
            path = case['raw_curves_local']
            if path is None:
                continue
            source = Path(path)
            assert source.parent == PRODUCTION and source.suffix == '.json'
            retain(source, E + '/production/window-scalars/' + source.name, compact_curves)
            curve_records.append({'case_id': case['case']['id'], 'original_path': str(source),
                                  'original_sha256': sha256(source), 'original_bytes': source.stat().st_size})
        captures = []
        for source in sorted((PRODUCTION / 'captures').glob('*.json')):
            value = json.loads(source.read_text())
            captures.append({'original_path': str(source), 'original_sha256': sha256(source),
                             'original_bytes': source.stat().st_size, 'metadata': value})
        assert len(captures) == 540
        assert collections.Counter(canonical(row['metadata']) for row in captures) == collections.Counter(canonical(meta) for meta in expected_metadata)
        write_json(stage / E / 'production/capture-metadata.json', {
            'schema': 'voxshift-blocked34-response540-capture-metadata-retention-v1',
            'capture_count': 540, 'records': captures,
            'all_metadata_equal_completed_summary_multiset': True,
            'raw_audio_stems_or_observation_payloads_copied': False})
        rates = {}
        for rate in sorted({case['case']['rate'] for case in summary['cases']}):
            cases = [case for case in summary['cases'] if case['case']['rate'] == rate]
            verdicts = collections.Counter(str(window['qualified_sustained_tag_recognized']) for case in cases for window in case['projections'].get('output', []))
            rates[str(rate)] = {'case_count': len(cases), 'capture_count': len(cases) * 6,
                               'own_replay_count': len(cases) * 4,
                               'final_output_window_verdict_counts': dict(verdicts),
                               'case_ids': [case['case']['id'] for case in cases]}
        windows = [window for family in summary['calibration'] for window in family['windows']]
        assert len(windows) == 210 and sum(not window['passed'] for window in windows) == 16
        write_json(stage / E / 'overview.json', {
            'schema': 'voxshift-blocked34-response-production-retained-overview-v1',
            'status': summary['status'], 'diagnostic_completed': True,
            'cases': 90, 'captures': 540, 'exact_own_replays': 360,
            'exact_paired_output_prefixes': 90, 'calibration_families': len(summary['calibration']),
            'calibration_windows': len(windows), 'unqualified_calibration_windows': 16,
            'rates_separate': rates, 'raw_curve_files_retained_local': len(curve_records),
            'all_four_failure_counters_zero': True, 'all_capture_RNE_contracts_preserved': True,
            'source_unchanged': True, 'audio_scratch_removed': True,
            'production_qualified': False, 'off_contraction_or_routing_executed': False,
            'no_fitting': True,
            'limits': ['The production compiler mode is a diagnostic label, not production admission.',
                       'First raw difference, first projected recognition, sustained-run start and later confirmation remain separate.',
                       'No universal sub5ms, amplitude/phase/formant settling, natural F0, listening, CPU, physical monitoring or default claim.']})
        write_json(stage / R / 'publication-map.json', {'schema': 'voxshift-blocked34-response-publication-map-v1',
                    'sources': mapping, 'copied_source14_or_shared_header_bodies': False,
                    'privacy_policy_source': {'path': str(PRIVACY_SOURCE.relative_to(ROOT)), 'sha256': sha256(PRIVACY_SOURCE)}})
        write_json(stage / E / 'retention-index.json', {
            'schema': 'voxshift-blocked34-response-scalar-retention-v1', 'toolchain': toolchain(),
            'publication_recipe': {'path': str(Path(__file__).relative_to(ROOT)), 'sha256': sha256(__file__)},
            'files': files, 'raw_curves_local': curve_records,
            'generated_files': [E + '/production/capture-metadata.json', E + '/overview.json'],
            'originals_modified_or_deleted': False,
            'raw_curve_rows_or_audio_payloads_exported': False,
            'scope': 'Only completed root-released native prepare and production response diagnostic. Off/routing were not run; CPU/device/default evidence is separate.',
            'compaction': 'All90 case records and all210 calibration window verdicts remain, including16 unqualified windows and null/inconclusive results. Dense calibration/candidate scan rows are replaced by exact content hashes/counts and recorded scalar ranges. Original raw curves and diagnostic traces remain local unchanged; all540 capture metadata records are retained without payloads.'})
        for source in stage.rglob('*'):
            if source.is_file():
                assert source.suffix in privacy.ALLOWED and not source.is_symlink()
                text = source.read_text()
                assert not privacy.CHAT_ID.search(text) and not any(pattern.search(text) for pattern in privacy.SECRET_PATTERNS)
        for source in sorted(stage.rglob('*')):
            if source.is_file():
                target = ROOT / source.relative_to(stage)
                assert not target.exists()
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                assert sha256(source) == sha256(target)
    print(json.dumps({'retained_source_records': len(files), 'cases': 90, 'captures': 540,
                      'replays_exact': 360, 'calibration_windows': 210,
                      'unqualified_calibration_windows': 16,
                      'originals_unchanged': True, 'capture_build_device_or_git_commands': 0}))


if __name__ == '__main__':
    main()
