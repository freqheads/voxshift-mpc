#!/usr/bin/env python3
"""Analyze verified existing Mode captures only; never host or render audio."""
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import parameter100_modes as modes
import parameter100_pitch_family as families

REPORT = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
REPORT_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'


def checked(item):
    if sha256(item['path']) != item['sha256']:
        raise ValueError('Verified input changed')
    return Path(item['path'])


def main():
    if sha256(REPORT) != REPORT_SHA:
        raise ValueError('Exact verified baseline report required')
    baseline = json.loads(REPORT.read_text())
    policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())
    rows, diagnostics = [], []
    for case in baseline['rows']:
        if case['family'] != 'Mode' or case['profile'] not in ('CSTEP','H125'):
            continue
        print('Analyze',case['id'],flush=True)
        profile = case['profile']
        mode, pitch = (case['controls'][key] for key in ('Mode','Pitch'))
        source_notes = (policy['profiles']['CSTEP']['midi_A440'] if profile == 'CSTEP'
                        else [69 + 12 * math.log2(125 / 440)])
        by_processor = {}
        full_by_processor = {}
        for processor in ('native','reference'):
            capture = baseline['captures'][processor][case[processor + '_id']]
            audio = read_float32_stereo(checked(capture['output']))
            measurement = json.loads(checked(capture['measurement']).read_text())
            windows = measurement['fixed_neutral_time']['windows']
            compact_windows, detailed_windows = [], []
            for note, window in zip(source_notes,windows):
                start, stop = window['observed_frames']
                detail = families.measure_pitch_family(
                    audio, policy['sample_rate'], pitch_observation=window['pitch'],
                    start_frame=start, stop_frame=stop)
                compact = modes.interpret_mode_window(
                    detail,note,mode,pitch,robot_note=72 if processor == 'native' else 60)
                compact['source_time_frames'] = window['source_time_frames']
                compact['window_index'] = window['index']
                compact_windows.append(compact)
                detailed_windows.append(detail)
            if len(compact_windows) != len(source_notes):
                raise ValueError('Complete declared Mode window roster required')
            by_processor[processor] = compact_windows
            full_by_processor[processor] = detailed_windows
        comparisons = []
        for native, reference in zip(by_processor['native'],by_processor['reference']):
            a,b=reference['adjudicated_fundamental_hz'],native['adjudicated_fundamental_hz']
            comparisons.append({'window_index':native['window_index'],
                                'native_minus_reference_cents':1200*math.log2(b/a) if a and b else None,
                                'native_family_status':native['family_status'],
                                'reference_family_status':reference['family_status']})
        summary = {}
        for processor,windows in by_processor.items():
            errors=[w['adjudicated_minus_intended_cents'] for w in windows
                    if w['adjudicated_minus_intended_cents'] is not None]
            summary[processor] = {
                'source_law_expected_midi_A440':[w['intended_midi_A440'] for w in windows],
                'adjudicated_hz':[w['adjudicated_fundamental_hz'] for w in windows],
                'supported_present_fundamentals':len(errors),
                'unresolved_window_indices':[w['window_index'] for w in windows
                                             if w['adjudicated_fundamental_hz'] is None],
                'max_absolute_cents_to_source_law':max(map(abs,errors)) if errors else None,
                'median_adjudicated_hz':statistics.median(w['adjudicated_fundamental_hz'] for w in windows
                                                         if w['adjudicated_fundamental_hz']) if errors else None,
            }
        rows.append({'id':case['id'],'profile':profile,'controls':case['controls'],
                     'summary':summary,'comparisons':comparisons,'windows':by_processor})
        diagnostics.append({'id':case['id'],'windows':full_by_processor})
    output={
        'schema':'voxshift-p100-mode-baseline-analysis-v1',
        'status':'actual_verified_baseline_analysis_no_new_capture',
        'baseline_report_sha256':REPORT_SHA,'sample_rate':policy['sample_rate'],
        'scope':'Existing Mode family only, public CSTEP and H125 diagnostic profiles; no natural or heldout input accessed.',
        'capture_count':len(rows)*2,'host_loads':0,'audio_renders':0,
        'window_policy':'Original fixed source-time plateau windows plus independently measured neutral delay; no fitting or normalization.',
        'family_policy':families.POLICY,
        'family_policy_source_sha256':sha256(families.__file__),
        'analysis_adapter_sha256':sha256(modes.__file__),
        'amendment':'C043 corrects only Robot MIDI72 to MIDI60, separately approved; this report measures unchanged baseline.',
        'rows':rows,
        'qualification':'Measured stationary note families only; unresolved outcomes retained. No listening or sonic-equivalence claim.',
    }
    private = Path('/private/tmp/voxshift-p100-agent043')
    private.mkdir(exist_ok=True)
    write_json(private / 'baseline-full-family-diagnostics.json',{'rows':diagnostics})
    write_json(ROOT / 'evidence/parameter-100/agent043-baseline-modes.json',output)
    print('Complete:',len(rows),'Mode rows;',sum(len(v) for r in rows for v in r['windows'].values()),'windows',flush=True)


if __name__ == '__main__':
    main()
