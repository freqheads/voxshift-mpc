"""Retain this study's public scalar evidence and exact raw timing records.

This is a named, historical retention recipe, not an audio capture or admission
command. Private vocal reports and generated audio are never copied.
"""
from pathlib import Path
import json
import shutil
import numpy as np
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
Q = Path('/private/tmp/voxshift-interleave30-qualification')
VST = Path('/private/tmp/voxshift-interleave30-vst3-qualification')
OUT = ROOT / 'evidence/interleaved-pitch/qualification30'
RECIPES = ROOT / 'research/interleaved-pitch/qualification30'


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    RECIPES.mkdir(parents=True, exist_ok=False)
    index = []

    def copy(source, destination):
        source, destination = Path(source), Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        digest = sha256(source)
        assert sha256(destination) == digest
        index.append({'original_path': str(source), 'sha256': digest,
                      'bytes': source.stat().st_size,
                      'retained_path': str(destination.relative_to(ROOT)),
                      'retention': 'exact bytes'})

    for name in ('build_sdk30.py', 'build_probe_witness30.py',
                 'interleave30_policy.py', 'admit_interleave30.py',
                 'compare_interleave30.py', 'alternative_quality30.py',
                 'run_witness30.py', 'source_functional30.py',
                 'alternative_telemetry_probe.cpp', 'EXECUTION.md', 'QUALITY.md'):
        copy(Q / name, RECIPES / name)
    for source in sorted((Q / 'fixtures').iterdir()):
        if source.is_file():
            copy(source, RECIPES / 'fixtures' / source.name)
    selected = [p for p in Q.iterdir() if p.is_file() and p.suffix == '.json'
                and p.name != 'source-functional30.json']
    for source in sorted(selected):
        copy(source, OUT / 'bindings' / source.name)
    copy(Q / 'source-functional30.json', OUT / 'functional/source-functional30.json')
    for source in sorted(Q.glob('process-*.log')):
        copy(source, OUT / 'processes' / source.name)
    reviews = Path('/private/tmp/voxshift-cold-stage29-independent-source-review')
    for source in sorted(reviews.glob('qualification30*.json')):
        copy(source, OUT / 'independent-review' / source.name)

    quality_index = []
    for target, folder in [('native', Q / 'native-quality30'),
                           ('device', Q / 'device-quality-timing30')]:
        report = json.loads((folder / 'summary.json').read_text())
        assert report['cleanup_passed'] and report['finalized_after_cleanup']
        assert report['all_untimed_output_pitch_gates_pass']
        assert report['numerical_quality']['pass']
        assert report['preflight_counts']['total'] == 80
        copy(folder / 'summary.json', OUT / target / 'summary.json')
        copy(folder / 'numerical-quality/summary.json',
             OUT / target / 'quality-summary.json')
        preflights = []
        for source in sorted(folder.glob('*-preflight.json')):
            value = json.loads(source.read_text())
            callbacks = np.asarray(value['metadata'].pop('callbacks'), dtype=float)
            assert callbacks.shape == (2290, 4) and np.isfinite(callbacks).all()
            assert not callbacks[:, :2].any()
            assert value['child_process']['returncode'] == 0
            preflights.append({'original_path': str(source),
                'original_sha256': sha256(source), 'record_without_untimed_rows': value,
                'callback_rows': 2290, 'all_callback_clocks_zero': True,
                'all_callback_columns_finite': True})
        assert len(preflights) == 80
        write_json(OUT / target / 'untimed-child-metadata.json', preflights)
        for source in sorted((folder / 'numerical-quality').glob('*-quality.json')):
            value = json.loads(source.read_text())
            assert value['pass'] and value['numeric']['pass'] and value['spectral']['pass']
            numeric = dict(value['numeric'])
            local = dict(numeric['local10ms'])
            local['support_count'] = len(local.pop('supports'))
            numeric['local10ms'] = local
            spectral = {k: value['spectral'][k] for k in (
                'channels', 'worst_active_cells', 'worst_inactive_cells', 'harmonics',
                'broadband_pass', 'designated_grid_harmonic_pass', 'failures', 'pass')}
            compact = {'original_path': str(source), 'original_sha256': sha256(source),
                'schema': value['schema'], 'case': value['case'],
                'reference_context': value['reference_context'],
                'numeric': numeric, 'spectral': spectral,
                'exact_complete_output': value['exact_complete_output'],
                'pass': value['pass'], 'limits': value['limits'],
                'retention': 'Named scalar/whole/worst-cell/harmonic results retained; '
                    'dense local supports and spectral window grids remain local with their original hash.'}
            write_json(OUT / target / 'quality' / source.name, compact)
            quality_index.append({'target': target, 'original_path': str(source),
                                  'original_sha256': sha256(source)})
        for case, result in report['comparisons'].items():
            streams = {'reference': [], 'candidate': []}
            for pair in range(6):
                for role in streams:
                    source = folder / f'{case}-pair{pair}-{role}.json'
                    value = json.loads(source.read_text())
                    assert value['child_process']['returncode'] == 0
                    assert value['own'] == report['preflights'][case][role]['own']
                    rows = np.asarray(value['metadata']['callbacks'], dtype=float)
                    assert rows.shape == (2290, 4) and np.isfinite(rows).all()
                    streams[role].append(rows)
                    copy(source, OUT / target / 'raw-timing' / source.name)
            for role, blocks in streams.items():
                cohorts = {'all_callbacks_including_cold': np.concatenate(blocks),
                    'warmup': np.concatenate([x[:242] for x in blocks]),
                    'measured': np.concatenate([x[242:] for x in blocks])}
                for cohort, rows in cohorts.items():
                    for col, clock in enumerate(('wall', 'cpu')):
                        values = rows[:, col]
                        actual = {'mean': float(values.mean()),
                            'p99': float(np.percentile(values, 99, method='linear')),
                            'max': float(values.max()),
                            'misses_ge_deadline': int(np.count_nonzero(values >= 128 / 44100))}
                        assert actual == result['cohorts'][role][cohort][clock]

    for name in ('receipt.json', 'records/actual-host-result.json', 'host/summary.json',
                 'records/ctest.json', 'records/build-mapping.json',
                 'records/actual-compiled-composition.json', 'records/cleanup-results.json',
                 'records/source-binding-before.json', 'records/source-binding-after.json'):
        copy(VST / name, OUT / 'compatibility/rolling-vst3' / name)
    for source in sorted((VST / 'history/host-attempt1-sandbox-abort').rglob('*')):
        if source.is_file() and not source.is_symlink():
            copy(source, OUT / 'compatibility/aborted-sandbox-attempt' /
                 source.relative_to(VST / 'history/host-attempt1-sandbox-abort'))
    copy(Path('/private/tmp/voxshift-interleave30-natural-qualification') /
         'public-vocal-preservation-summary30.json', OUT / 'vocal-preservation-summary.json')
    write_json(OUT / 'retention-index.json', {'schema': 'voxshift-interleave30-retention-v1',
        'exact_files': index, 'quality_derivatives': quality_index,
        'raw_timing_statistics_recomputed_exactly': True,
        'private_audio_or_private_vocal_provenance_copied': False,
        'dense_untimed_and_quality_windows': 'Originals remain local while active source/acceptance bindings require them. No generated audio is retained.',
        'scope': 'Retention verification only. Failed/stopped CPU cohort remains unadmitted; no tests or captures repeated.'})
    print(json.dumps({'retained_files': len(index), 'output': str(OUT)}))


if __name__ == '__main__':
    main()
