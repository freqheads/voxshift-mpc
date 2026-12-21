#!/usr/bin/env python3
"""Measure this study's three-second burst activity, not just buffer length.

Reads the completed own-plugin campaigns and their retained synthetic WAVs.
No hosting, waveform alignment, audio normalization, trimming or rendering.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import json
from pathlib import Path

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from formant200_validation import checked_file


def activity(audio):
    if audio.shape != (204000, 2):
        raise ValueError('Expected the complete declared 4.25-second synthetic recording')
    result = []
    for channel in range(2):
        steady = rms(audio[48000:144000, channel], dtype=np.float64)
        threshold = max(1e-5, .01 * steady)
        windows = audio[:, channel].astype(float).reshape(-1, 480)
        levels = np.sqrt(np.mean(windows * windows, axis=1))
        active = np.flatnonzero(levels > threshold)
        first, stop = (int(active[0]) * 480, (int(active[-1]) + 1) * 480) if len(active) else (None, None)
        result.append({'steady_rms': steady, 'activity_rms_threshold': threshold,
                       'first_active_frame': first, 'last_active_stop_frame': stop,
                       'active_span_seconds': (stop - first) / 48000 if first is not None else None,
                       'inactive_internal_windows': int(np.sum(levels[active[0]:active[-1] + 1] <= threshold)) if len(active) else None})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--research-root', type=Path, required=True)
    parser.add_argument('--installed-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError('Activity report must be new')
    research_file, installed_file = args.research_root / 'report.json', args.installed_root / 'report.json'
    research, installed = json.loads(research_file.read_text()), json.loads(installed_file.read_text())
    if (research['status'] != 'complete_selected_estimate_audio_properties_only'
            or installed['status'] != 'complete_descriptive_installed_signal_campaign'):
        raise ValueError('Require both complete terminal campaigns')
    records, inputs, results = [], {}, {}
    for f0 in (125, 250, 500):
        left = args.research_root / 'inputs' / f'{f0}.wav'
        right = args.installed_root / 'inputs' / f'f0-{f0}.wav'
        first, second = read_float32_stereo(left, 48000), read_float32_stereo(right, 48000)
        if not np.array_equal(first, second):
            raise ValueError('Installed and experimental input samples differ')
        inputs[str(f0)] = activity(first)
        records.extend({'path': str(path), 'sha256': sha256(path)} for path in (left, right))
    groups = [('installed', installed['rows'], args.installed_root, True)]
    groups += [(name, processor['rows'], args.research_root, False)
               for name, processor in research['processors'].items()]
    for name, rows, folder, is_installed in groups:
        measured = []
        if len(rows) != 75:
            raise ValueError('Complete 75-row roster required')
        for row in rows:
            path = Path(row['output']) if is_installed else folder / row['id'] / 'output.wav'
            record = {'path': str(path), 'sha256': row['output_sha256']}
            audio = read_float32_stereo(checked_file(record), 48000)
            records.append(record)
            latency = row['reported_latency_samples'] if is_installed else research['processors'][name]['calibration']['reported_latency_samples']
            channels = activity(audio)
            for channel in channels:
                channel['start_relative_to_source_plus_reported_latency_seconds'] = (channel['first_active_frame'] - 12000 - latency) / 48000 if channel['first_active_frame'] is not None else None
                channel['stop_relative_to_source_plus_reported_latency_seconds'] = (channel['last_active_stop_frame'] - 156000 - latency) / 48000 if channel['last_active_stop_frame'] is not None else None
            measured.append({'f0': row['f0'], 'pitch': row['pitch'], 'formant': row['formant'], 'channels': channels})
        spans = [c['active_span_seconds'] for row in measured for c in row['channels'] if c['active_span_seconds'] is not None]
        starts = [c['start_relative_to_source_plus_reported_latency_seconds'] for row in measured for c in row['channels'] if c['first_active_frame'] is not None]
        stops = [c['stop_relative_to_source_plus_reported_latency_seconds'] for row in measured for c in row['channels'] if c['last_active_stop_frame'] is not None]
        results[name] = {'rows': measured, 'active_span_seconds_range': [min(spans), max(spans)],
                         'start_relative_seconds_range': [min(starts), max(starts)],
                         'stop_relative_seconds_range': [min(stops), max(stops)],
                         'silent_channel_rows': sum(c['first_active_frame'] is None for row in measured for c in row['channels'])}
    for record in records:
        checked_file(record)
    write_json(args.output, {'schema': 'voxshift-retained-signal-active-spans-v1',
                             'scope': 'Descriptive burst duration/timing at 10 ms resolution. Does not resolve within-cycle holes or prove arbitrary transient tracking.',
                             'plan_sha256': sha256(Path(__file__).with_name('timing-plan.md')),
                             'script_sha256': sha256(__file__), 'input_activity': inputs,
                             'source_reports_sha256': {'installed': sha256(installed_file), 'research': sha256(research_file)},
                             'source_wavs_rehashed_after_analysis': len(records), 'results': results,
                             'host_loads': 0, 'audio_renders': 0, 'new_pass_tolerance': None})
    print(json.dumps({'output': str(args.output), 'groups': {name: {k: group[k] for k in ('active_span_seconds_range', 'start_relative_seconds_range', 'stop_relative_seconds_range', 'silent_channel_rows')} for name, group in results.items()}}))


if __name__ == '__main__':
    main()
