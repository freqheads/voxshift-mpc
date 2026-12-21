#!/usr/bin/env python3
"""Extract this study's six raw harmonic spectra with existing DSP Lab APIs.

Run in the unchanged functional V3 environment. Requires complete retained
ordinary and installed reports. This script measures existing WAVs only; it
never loads a plugin, renders audio, fits a parameter or selects a winner.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_levels
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
sys.path.insert(0, str(ROOT / 'evidence/formant-500/reproduction/agent093'))
from formant200_validation import checked_file
import native75


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--research-root', type=Path, required=True)
    parser.add_argument('--installed-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError('Scalar spectrum data destination must be new')
    research_path, installed_path = (args.research_root / 'report.json',
                                     args.installed_root / 'report.json')
    research = json.loads(research_path.read_text())
    installed = json.loads(installed_path.read_text())
    if (research['status'] != 'complete_selected_estimate_audio_properties_only'
            or installed['status'] != 'complete_descriptive_installed_signal_campaign'):
        raise ValueError('Both source campaigns must be terminal')
    source = read_float32_stereo(args.research_root / 'inputs/125.wav', 48000)
    installed_source = read_float32_stereo(args.installed_root / 'inputs/f0-125.wav', 48000)
    if not np.array_equal(source, native75.profile(125)) or not np.array_equal(source, installed_source):
        raise ValueError('Source differs from the declared common 125 Hz fixture')
    frequencies = (np.arange(1, 65) * 125).tolist()
    source_records = []
    groups = []
    for label, rows, folder, identity, is_installed in (
        ('Installed VoxShift 0.2.0', installed['rows'], args.installed_root,
         {'binary_sha256': installed['installed_binary_sha256']}, True),
        ('Experimental T045 (TD-PSOLA)', research['processors']['T045']['rows'],
         args.research_root, research['processors']['T045']['identity'], False),
    ):
        curves = []
        for formant in (-12, 0, 12):
            matches = [row for row in rows if (row['f0'], row['pitch'], row['formant']) == (125, 0, formant)]
            if len(matches) != 1:
                raise ValueError('Exact declared scalar row is missing or duplicated')
            row = matches[0]
            output = Path(row['output']) if is_installed else folder / row['id'] / 'output.wav'
            manifest_record = row['manifest'] if is_installed else {
                'path': str(folder / row['id'] / 'manifest.json'),
                'sha256': row['capture_manifest_sha256']}
            manifest = json.loads(checked_file(manifest_record).read_text())
            record = {'path': str(output), 'sha256': row['output_sha256']}
            audio = read_float32_stereo(checked_file(record), 48000)
            native75.validate_manifest(manifest, identity,
                                      {**native75.DEFAULTS, 'Formant': formant}, 204000)
            levels = harmonic_levels(audio, 125, 48000, start_frame=48000,
                                     stop_frame=144000, max_harmonics=64, channel=0)
            if len(levels) != 64:
                raise ValueError('Missing declared harmonic measurements')
            curves.append({'formant_st': formant, 'expected_ratio': 2 ** (formant / 12),
                           'frequencies_hz': frequencies, 'levels_dbfs': levels,
                           'selected_yin_f0_hz': row['measurements']['yin']['frequency_hz'],
                           'existing_envelope_descriptor': {
                               key: row['measurements']['envelope'][key]
                               for key in ('shift_st', 'shape_rms_db', 'near_optimal_width_st', 'confidence_pass')}})
            source_records.extend([record, manifest_record])
        groups.append({'label': label, 'binary_sha256': identity['binary_sha256'], 'curves': curves})
    for record in source_records:
        checked_file(record)
    write_json(args.output, {
        'schema': 'voxshift-signal-spectrum-figure-data-v1',
        'pitch_st': 0, 'input_f0_hz': 125, 'sample_rate': 48000,
        'region_frames': [48000, 144000], 'channel': 0,
        'method': 'Unmodified DSP Lab harmonic_levels; Hann peak-amplitude projection at 64 declared 125 Hz harmonics. No gain/delay fit or output normalization.',
        'scope': 'A fixed-grid spectrum illustration, not an independent pitch estimator or an envelope-confidence override.',
        'input': {'frequencies_hz': frequencies,
                  'levels_dbfs': harmonic_levels(source, 125, 48000, start_frame=48000,
                                                stop_frame=144000, max_harmonics=64, channel=0)},
        'targets': groups,
        'provenance': {'dsp_lab': toolchain(), 'script_sha256': sha256(__file__),
                       'research_report_sha256': sha256(research_path),
                       'installed_report_sha256': sha256(installed_path),
                       'source_file_identity_records': source_records},
    })
    print(json.dumps({'path': str(args.output), 'sha256': sha256(args.output),
                      'audio_renders': 0, 'output_spectra': 6}))


if __name__ == '__main__':
    main()
