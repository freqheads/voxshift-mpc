#!/usr/bin/env python3
"""Verify captured C043 mode audio and unchanged non-Robot sentinels; no render."""
import collections
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json
import parameter100_modes as modes
import parameter100_pitch_family as families

from agent043_analyze import REPORT, REPORT_SHA, checked

CANDIDATE = Path('/private/tmp/voxshift-p100-runs/C043-mode-001/report.json')
CANDIDATE_SHA = 'a57e92facf156c7411b0b1d8933c5d7de222130eb507f7d6f72cd8638a0cbfce'


def main():
    if sha256(REPORT) != REPORT_SHA or sha256(CANDIDATE) != CANDIDATE_SHA:
        raise ValueError('Exact root-verified baseline/candidate reports required')
    original = json.loads(REPORT.read_text())
    candidate = json.loads(CANDIDATE.read_text())
    baseline_modes = json.loads((ROOT / 'evidence/parameter-100/agent043-baseline-modes.json').read_text())
    public_modes = {r['id']:r for r in baseline_modes['rows']}
    mode_by_id = {r['native_id']:r for r in original['rows']
                  if r['family']=='Mode' and r['profile'] in ('CSTEP','H125')}
    policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())
    rows, diagnostics, sentinel = [], [], []
    native_capture_by_id = original['captures']['native']
    for item in candidate['rows']:
        result = json.loads(checked(item['result']).read_text())
        cap = result['capture']
        oldcap = native_capture_by_id[item['id']]
        if cap['controls'] != oldcap['controls']:
            raise ValueError('Candidate and baseline controls differ')
        # Read both actual WAVs; stored hashes alone do not establish this check.
        newaudio = read_float32_stereo(checked(cap['output']))
        oldaudio = read_float32_stereo(checked(oldcap['output']))
        newmeasurement = json.loads(checked(cap['measurement']).read_text())
        oldmeasurement = json.loads(checked(oldcap['measurement']).read_text())
        equal = np.array_equal(newaudio,oldaudio)
        fixed_equal = (newmeasurement['fixed_neutral_time']['measured_neutral_delay_added_frames'] ==
                       oldmeasurement['fixed_neutral_time']['measured_neutral_delay_added_frames'])
        if not fixed_equal:
            raise ValueError('Neutral fixed analysis offsets differ')
        if cap['controls']['Mode'] != 2:
            sentinel.append({'same_float32_samples':bool(equal),
                             'same_fixed_neutral_offset':fixed_equal,
                             'max_absolute_sample_delta':float(np.max(np.abs(newaudio-oldaudio))),
                             'frames':len(newaudio)})
        if item['id'] not in mode_by_id:
            continue
        case = mode_by_id[item['id']]
        print('Verify corrected',case['id'],flush=True)
        profile,controls = case['profile'],case['controls']
        source_notes = (policy['profiles']['CSTEP']['midi_A440'] if profile=='CSTEP'
                        else [69+12*math.log2(125/440)])
        interpreted,full = [],[]
        for note,window in zip(source_notes,newmeasurement['fixed_neutral_time']['windows']):
            detail=families.measure_pitch_family(
                newaudio,policy['sample_rate'],pitch_observation=window['pitch'],
                start_frame=window['observed_frames'][0],stop_frame=window['observed_frames'][1])
            compact=modes.interpret_mode_window(detail,note,controls['Mode'],controls['Pitch'])
            compact['window_index']=window['index']
            compact['source_time_frames']=window['source_time_frames']
            interpreted.append(compact);full.append(detail)
        if len(interpreted)!=len(source_notes):
            raise ValueError('Complete corrected mode windows required')
        reference=public_modes[case['id']]['windows']['reference']
        comparisons=[]
        for new,ref in zip(interpreted,reference):
            a,b=ref['adjudicated_fundamental_hz'],new['adjudicated_fundamental_hz']
            comparisons.append({'window_index':new['window_index'],
                                'candidate_minus_reference_cents':1200*math.log2(b/a) if a and b else None,
                                'candidate_minus_intended_cents':new['adjudicated_minus_intended_cents'],
                                'candidate_family_status':new['family_status'],
                                'reference_family_status':ref['family_status']})
        rows.append({'id':case['id'],'profile':profile,'controls':controls,
                     'same_float32_samples_as_baseline':bool(equal),
                     'same_fixed_neutral_offset':fixed_equal,'windows':interpreted,
                     'comparisons':comparisons})
        diagnostics.append({'id':case['id'],'windows':full})
    status_counts=collections.Counter(w['family_status'] for r in rows for w in r['windows'])
    output={
        'schema':'voxshift-p100-c043-actual-mode-verification-v1',
        'status':'verified_actual_captured_audio_no_new_render',
        'baseline_report_sha256':REPORT_SHA,'candidate_report_sha256':CANDIDATE_SHA,
        'candidate_binary':candidate['native_binary'],
        'scope':'All captured non-Robot sentinel native WAVs plus public CSTEP/H125 Mode families; reference families reuse verified baseline analysis.',
        'host_loads':0,'audio_renders':0,'mode_rows':len(rows),
        'unchanged_nonRobot_sentinels':{
            'actual_pairs_read':len(sentinel),
            'all_float32_samples_identical':all(s['same_float32_samples'] for s in sentinel),
            'all_fixed_neutral_offsets_identical':all(s['same_fixed_neutral_offset'] for s in sentinel),
            'maximum_absolute_sample_delta':max(s['max_absolute_sample_delta'] for s in sentinel),
            'total_stereo_frames_compared':sum(s['frames'] for s in sentinel),
            'alignment_and_gain_policy':'Complete raw arrays at identical indices; no time/gain/polarity fitting or normalization.',
        },
        'family_status_counts':dict(status_counts),'family_policy':families.POLICY,
        'family_policy_source_sha256':sha256(families.__file__),
        'rows':rows,
        'qualification':'Actual stationary native mode verification; unresolved evidence retained. No listening acceptance or sonic-equivalence verdict.',
    }
    private=Path('/private/tmp/voxshift-p100-agent043')
    private.mkdir(exist_ok=True)
    write_json(private/'corrected-full-family-diagnostics.json',{'rows':diagnostics})
    write_json(ROOT/'evidence/parameter-100/agent043-corrected-mode-verification.json',output)
    print(json.dumps({'status_counts':dict(status_counts),
                      'sentinels':output['unchanged_nonRobot_sentinels']},indent=2),flush=True)
    if not all(s['same_float32_samples'] for s in sentinel):
        raise ValueError('Non-Robot samples changed')


if __name__=='__main__':
    main()
