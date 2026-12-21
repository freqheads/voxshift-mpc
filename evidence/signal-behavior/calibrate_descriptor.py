#!/usr/bin/env python3
"""Calibrate the frozen VoxShift descriptor on its declared ideal envelopes.

Plugin-owned mathematical fixtures only. No waveform, host, plugin or reference
is opened. Shared DSP Lab supplies hashes, runtime identity and finite JSON.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import datetime
import importlib.util
import json
from pathlib import Path

import numpy as np
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT/'evidence/formant-500/reproduction/agent093/native75.py'
FROZEN_SHA = 'd9b7aeae553aff9ab9ddd7a11d2b84e70fd6f4f19fe744ce83e6a028e85b65e7'
RUNTIME = Path('/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json')
RUNTIME_SHA = 'b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331'
COMMON_SCALE = .1


def forbidden(*args, **kwargs):
    raise AssertionError('Waveform generation, native measurement and hosting are forbidden')


def summarize(rows):
    return {
        'rows': len(rows),
        'confidence_pass': sum(r['descriptor']['confidence_pass'] for r in rows),
        'known_shift_abs_error_within_1st': sum(abs(r['shift_error_st']) <= 1 for r in rows),
        'confidence_and_known_shift_gate_pass': sum(r['confidence_and_known_shift_gate_pass'] for r in rows),
        'confidence_failure_components': {
            key: sum(key in r['confidence_failure_components'] for r in rows)
            for key in ('harmonic_count_below_12', 'shape_rms_above_6db', 'near_optimal_width_above_1st')},
        'floor_active_rows': sum(r['floor_clamped_harmonics'] > 0 for r in rows),
        'maximum_abs_shift_error_st': max(abs(r['shift_error_st']) for r in rows),
    }


def execute(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError('Use a new pure calibration report')
    if sha256(FROZEN) != FROZEN_SHA or sha256(RUNTIME) != RUNTIME_SHA:
        raise ValueError('Frozen descriptor/runtime identity differs')
    runtime = json.loads(RUNTIME.read_text())
    if runtime['dsp_lab'] != toolchain() or runtime['source_kind'] != 'unpublished_patch':
        raise ValueError('Require the unchanged exact functional V3 runtime')
    records = [{'path': str(FROZEN), 'sha256': FROZEN_SHA},
               {'path': str(RUNTIME), 'sha256': RUNTIME_SHA},
               {'path': str(Path(__file__).resolve()), 'sha256': sha256(__file__)},
               {'path': str(Path(__file__).with_name('DESIGN.md')),
                'sha256': sha256(Path(__file__).with_name('DESIGN.md'))},
               *runtime['dependency_files']]

    def verify_records():
        for record in records:
            if sha256(record['path']) != record['sha256']:
                raise ValueError('Frozen calibration dependency changed: '+record['path'])

    verify_records()
    spec = importlib.util.spec_from_file_location('f500_frozen_native75_calibration', FROZEN)
    frozen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frozen)
    frozen.profile = forbidden
    frozen.measure_audio = forbidden
    frozen.render_float32 = forbidden
    frozen.execute = forbidden
    rows = []
    for f0 in frozen.FREQUENCIES:
        for pitch in frozen.STEPS:
            p = 2**(pitch/12)
            h = f0*p
            frequencies = np.arange(1, int(8000//h)+1, dtype=float)*h
            for formant in frozen.STEPS:
                f = 2**(formant/12)
                amplitudes = COMMON_SCALE*frozen.envelope(frequencies/f)
                levels = 20*np.log10(amplitudes)
                result = frozen.shape_measure(frequencies, levels)
                failures = []
                if result['harmonic_count'] < 12:
                    failures.append('harmonic_count_below_12')
                if result['shape_rms_db'] > 6:
                    failures.append('shape_rms_above_6db')
                if result['near_optimal_width_st'] > 1:
                    failures.append('near_optimal_width_above_1st')
                error = result['shift_st']-formant
                rows.append({
                    'id': f'ideal-f0{f0}-p{pitch}-f{formant}',
                    'input_f0_hz': f0, 'pitch_st': pitch, 'formant_st': formant,
                    'P': p, 'F': f, 'expected_output_harmonic_spacing_hz': h,
                    'common_linear_amplitude_scale': COMMON_SCALE,
                    'raw_ideal_harmonic_frequencies_hz': frequencies.tolist(),
                    'raw_ideal_line_amplitudes': amplitudes.tolist(),
                    'raw_ideal_line_levels_db': levels.tolist(),
                    'descriptor': result,
                    'shift_error_st': error,
                    'confidence_failure_components': failures,
                    'floor_clamped_harmonics': sum(x < -100 for x in result['raw_levels_dbfs']),
                    'confidence_and_known_shift_gate_pass': bool(result['confidence_pass'] and abs(error) <= 1),
                    'old_native_audio_envelope_gate_scope': f0 in (125, 250),
                })
    verify_records()
    report = {
        'schema': 'voxshift-signal-behavior-ideal-envelope-calibration-v1',
        'status': 'complete_pure_descriptor_calibration_no_audio',
        'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'objective': 'Evaluate confidence/resolution of the unchanged old descriptor on known ideal E(v/F)',
        'interpreter': sys.executable, 'runtime_record': records[1],
        'runtime_source_kind': runtime['source_kind'],
        'runtime_source_commit': runtime.get('source_commit'),
        'runtime_base_commit': runtime['base_commit'], 'dsp_lab': toolchain(),
        'descriptor_source': records[0], 'reproducer': records[2], 'predeclared_design': records[3],
        'runtime_dependency_files_checked_before_and_after': len(runtime['dependency_files']),
        'all_tracked_artifacts_unchanged_before_after': True,
        'policy': {
            'input_f0_hz': list(frozen.FREQUENCIES),
            'pitch_st': list(frozen.STEPS), 'formant_st': list(frozen.STEPS),
            'harmonic_grid': 'v_k=k*(f0*2^(Pitch/12)), k=1..floor(8000/(f0*P))',
            'ideal_amplitude': '0.1*E(v_k/2^(Formant/12))',
            'common_linear_scale': COMMON_SCALE,
            'scale_scope': 'one fixed amplitude scale for every row; no native input gain, candidate audio or fitted scaling',
            'raw_ideal_level_units': '20log10 of declared dimensionless ideal line amplitude; interpreted by frozen descriptor as dBFS',
            'descriptor_policy_unchanged': frozen.policy()['shape'],
            'all_75_retained': True,
            'floor_policy': 'retain raw levels; frozen descriptor clamps at-100 before its adjacent differences',
            'failure_components_can_overlap': True,
        },
        'all75_summary': summarize(rows),
        'old50_row_scope_summary': summarize([r for r in rows if r['old_native_audio_envelope_gate_scope']]),
        'by_input_f0': {str(f0): summarize([r for r in rows if r['input_f0_hz'] == f0]) for f0 in frozen.FREQUENCIES},
        'by_pitch': {str(p): summarize([r for r in rows if r['pitch_st'] == p]) for p in frozen.STEPS},
        'by_formant': {str(f): summarize([r for r in rows if r['formant_st'] == f]) for f in frozen.STEPS},
        'rows': rows,
        'scope': {'audio_files_read': 0, 'waveforms_generated': 0, 'host_loads': 0,
                  'captures': 0, 'native_audio_measurements': 0,
                  'historical_thresholds_or_reports_changed': False,
                  'source_or_environment_changes': False},
        'interpretation_limits': [
            'Self-consistency/resolution of the declared analytic envelope descriptor only; no native audio is assessed.',
            'A confidence failure on an ideal grid cannot change the old recorded native gate or prove native failure/success.',
            'All75 includes25additional500Hz rows outside the old50-row audio envelope-gate scope.',
            'Theoretical line amplitudes have an explicit common arbitrary scale, not measured candidate dBFS.',
        ],
    }
    write_json(output, report)
    print(json.dumps({'report': str(output), 'sha256': sha256(output),
                      'all75_summary': report['all75_summary'],
                      'old50_row_scope_summary': report['old50_row_scope_summary']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    execute(parser.parse_args().output)
