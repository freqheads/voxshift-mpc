#!/usr/bin/env python3
"""Retained stereo/level remeasurement and explicit scalar-only engineering review."""
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import bundle_hashes, sha256, write_json
from formant200_validation import checked_file


def load(path):
    return json.loads(Path(path).read_text())


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    base = Path('/private/tmp/voxshift-f500-final-functional-v2/engineering')
    local = Path('/private/tmp/voxshift-f500-agent097-complete-engineering-audit.json')
    public = ROOT / 'evidence/formant-500/reproduction/agent097/engineering-audit.json'
    if any(p.exists() or p.is_symlink() for p in (local, public)):
        raise FileExistsError('Engineering audit reports must be new')
    plan = load(base / 'engineering-plan-v3-bound.json')
    for record in plan['tracked_files']:
        checked_file(record)
    families = ('neutral', 'abi', 'stereo', 'reset', 'rates', 'levels')
    states = {f: load(base / (f + '-execution.json')) for f in families}
    if not all(s['status'] == 'completed_with_gate_result' and s['frozen_artifacts_unchanged'] for s in states.values()):
        raise ValueError('All six immutable engineering jobs must be terminal')
    paths = {f: next(p for p in (base / (f + '-results')).iterdir()
                     if p.name in ('summary.json', 'report.json')) for f in families}
    reports = {f: load(p) for f, p in paths.items()}
    inventories = {f: bundle_hashes(base / (f + '-results')) for f in families}
    stereo = module('f400_stereo_measurements', '/private/tmp/voxshift-f400-agent091/stereo_gates.py')
    levels = module('f400_levels_measurements', '/private/tmp/voxshift-f400-agent094/levels_tails.py')
    original_fixtures = stereo.fixtures()
    for probe, identity in reports['stereo']['inputs'].items():
        if not np.array_equal(read_float32_stereo(checked_file(identity), 48000), original_fixtures[probe]):
            raise ValueError('Stereo prepared fixture differs')
    stereo_rows = []
    for row in reports['stereo']['rows']:
        name, formant = row['processor'], row['formant']
        outputs = {probe: read_float32_stereo(base / 'stereo-results' / name /
                                            ('formant-%+d' % formant) / probe / 'output.wav', 48000)
                   for probe in original_fixtures}
        actual = {'processor': name, 'formant': formant, **stereo.analyze(outputs)}
        if actual != row:
            raise ValueError('Independent stereo measurements differ')
        stereo_rows.append(actual)
    for capture in reports['stereo']['captures']:
        manifest = load(checked_file({'path': capture['manifest'], 'sha256': capture['manifest_sha256']}))
        output = Path(capture['manifest']).with_name('output.wav')
        checked_file({'path': str(output), 'sha256': capture['output_sha256']})
        if manifest['output_sha256'] != capture['output_sha256']:
            raise ValueError('Stereo output manifest differs')
    sources, descriptions = levels.fixtures()
    for key, source in sources.items():
        audio = np.fromfile(base / 'levels-results/inputs' / (key + '.f32'), dtype='<f4').reshape(-1, 2)
        if not np.array_equal(audio, source):
            raise ValueError('Level fixture differs')
    level_count, level_peaks = 0, []
    for processor in reports['levels']['processors'].values():
        for identifier, case in processor['cases'].items():
            fixture = identifier.split('/', 1)[1]
            captures = []
            for cap in case['captures']:
                audio = np.fromfile(cap['audio'], dtype='<f4').reshape(-1, 2)
                if len(audio) != len(sources[fixture]) or not np.isfinite(audio).all():
                    raise ValueError('Level capture length/finite check failed')
                if levels.observations(audio, descriptions[fixture]) != cap['observations']:
                    raise ValueError('Independent full level/startup/tail measurements differ')
                captures.append(audio)
                level_count += 1
                level_peaks.append(float(np.max(np.abs(audio))))
            if len(captures) != 2 or not np.array_equal(*captures):
                raise ValueError('Independent fresh level repetitions differ')
    for record in plan['tracked_files']:
        checked_file(record)
    if inventories != {f: bundle_hashes(base / (f + '-results')) for f in families}:
        raise ValueError('Engineering retained files changed during read-only audit')
    neutral = reports['neutral']
    missing = [{k: row[k] for k in ('id', 'criterion', 'comparison_available', 'max_abs_error', 'failure')}
               for row in neutral['rows'] if not row['pass']]
    abi = reports['abi']
    abi_signatures = {name: [{k: row[k] for k in ('case_id', 'same_signature', 'candidate_signature')}
                             for row in abi['comparisons'][name]['B088']]
                      for name in ('T045', 'T040', 'T077')}
    summary = {'completed': True, 'rerenders': 0, 'host_loads': 0,
        'family_process_exit_codes': {f: s['returncode'] for f, s in states.items()},
        'all_frozen_engineering_artifacts_unchanged': True,
        'neutral': {'check_count': neutral['row_count'], 'failed_or_unavailable_count': neutral['failed_row_count'],
                    'unavailable_historical_waveform_bounds': missing, 'independent_audio_reread': False},
        'ABI': {'recorded_gate_result': abi['gate_result'], 'recorded_signatures_vs_B088': abi_signatures,
                'independent_audio_reread': False,
                'meaning': 'NaN parameter/state persistence and recorded nonfinite audio remain strict safety failures even when inherited; current raw audio is unavailable for independent reread.'},
        'stereo': {'retained_output_WAVs_remeasured': len(reports['stereo']['captures']),
                   'retained_input_WAVs_verified': len(original_fixtures),
                   'routing_pass': reports['stereo']['routing_pass'],
                   'strict_independence_pass': reports['stereo']['strict_independence_pass'], 'rows': stereo_rows},
        'reset': {'recorded_new_finalist_gate_pass': reports['reset']['gate_pass'],
                  'new_finalist_acquisitions': 96, 'independent_audio_reread': False,
                  'historical_original_complete': False, 'historical_original_acquisitions': 2,
                  'historical_original_expected_acquisitions': 32},
        'rates': {'recorded_complete_renders': reports['rates']['completed_renders'],
                  'recorded_functional_gate_pass': reports['rates']['functional_gate_pass'],
                  'resource_verdict': reports['rates']['resource_verdict'], 'independent_audio_reread': False},
        'levels': {'retained_F32_output_captures_remeasured': level_count,
                   'retained_F32_inputs_verified': len(sources), 'all_observations_recomputed_exactly': True,
                   'fresh_repetitions_sample_equal': True, 'maximum_raw_capture_peak': max(level_peaks),
                   'recorded_gate_pass': reports['levels']['gate_pass']},
        'retention_deviation': 'New neutral, ABI, reset and rates runners retained hashes/scalars but no output WAV/F32. Their audio cannot be independently rehashed or remeasured; no replay occurred. Stereo and levels raw audio were retained and independently reread.',
        'all_requested_functional_properties_pass': False}
    write_json(local, {'completed': True, 'states': states, 'reports': reports,
                       'inventories': inventories, 'summary': summary})
    write_json(public, {**summary, 'complete_local_engineering_audit_file_sha256': sha256(local),
                        'family_report_file_sha256': {f: sha256(p) for f, p in paths.items()}})
    print({'completed': True, 'local_complete': str(local), 'local_sha256': sha256(local),
           'stereo_outputs_remeasured': len(reports['stereo']['captures']),
           'level_outputs_remeasured': level_count, 'rerenders': 0})


if __name__ == '__main__':
    main()
