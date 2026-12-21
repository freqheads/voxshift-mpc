#!/usr/bin/env python3
"""Prepare the bounded Robot study through unchanged P100 make_plan."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_pitch_family as families

PRIVATE = Path('/private/tmp/voxshift-p100-agent051')
STORAGE = Path('/private/tmp/voxshift-p100-runs')
PROTOCOL = ROOT / 'evidence/parameter-100/agent051-robot-protocol.json'
PLAN = PRIVATE / 'execution-plan.json'
DEVELOPMENT = Path('/private/tmp/voxshift-p100-private/development/manifest.json')
DEV_SHA = 'a05cfefe269a9cfbb3d361d4abbfcac715df28613f834833cdfc2470af243add'
ORIGINAL_SHA = '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956'


def main():
    for path in (PROTOCOL, PLAN):
        if path.exists():
            raise FileExistsError(path)
    original = ROOT / 'evidence/parameter-100/protocol-v2.json'
    if sha256(original) != ORIGINAL_SHA or sha256(DEVELOPMENT) != DEV_SHA:
        raise ValueError('Frozen original protocol/development manifest differs')
    base = core.read(original)
    policy = copy.deepcopy(base)
    state_ids = ['robot-p' + format(p, '+d') for p in (-12, 0, 12)]
    harmonic_ids = ['RH' + str(f) for f in (65, 110, 220, 440, 880)]
    policy.update({
        'schema': 'voxshift-p100-robot-fixed-note-protocol-v1',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': 'Measure Robot fixed-note intercept and source-frequency invariance at MIDI60+Pitch. Intended functional behavior, descriptive reference agreement, acquisition/gap behavior and listening acceptance are distinct. This role reports only steady harmonic families and control readbacks; later assigned roles analyze retained BURST and natural anchors.',
        'derived_from_protocol': {'path': str(original), 'sha256': ORIGINAL_SHA},
        'execution_authorization': 'Preparation only; root must authorize the exact plan SHA before normal licensed hosting.',
        'natural_primary_ids': ['D001', 'D002', 'D003', 'D004'],
        'natural_anchor_case_ids': state_ids,
        'cases': [],
        'profiles': {name: copy.deepcopy(base['profiles'][name]) for name in ('IMPULSE', 'ZERO', 'BURST', 'DEV-N01')},
        'auxiliary_parameters': [],
        'auxiliary_capture_budget': {'total_native': 0, 'retain_outputs': True},
        'counts': {'auxiliary_native': 0, 'baseline_retained_outputs': 70,
                   'distinct_native_natural': 12, 'distinct_native_sonic': 30,
                   'distinct_native_synthetic': 18, 'distinct_reference_sonic': 30,
                   'impulse_plus_silence_per_processor': 5, 'tagged_natural_rows': 12,
                   'tagged_states': 3, 'tagged_synthetic_rows': 18,
                   'unique_control_vectors': 3},
        'heldout': 'No held-out manifest/audio access authorized or performed. Only the four previously selected anonymous development anchors are used, with equal status and unchanged full bodies/levels.',
        'heldout_scope': 'Outside this study; no held-out identifiers in public artifacts.',
        'performed': {'plugin_host_loads': 0, 'signal_captures': 0, 'heldout_target_access': False},
    })
    for key in ('input_only_amendment', 'proposal_markdown_sha256', 'source_proposal_sha256', 'adopted_utc'):
        policy.pop(key, None)
    for frequency, name in zip((65, 110, 220, 440, 880), harmonic_ids):
        spec = copy.deepcopy(base['profiles']['H125'])
        spec['f0_hz'] = frequency
        policy['profiles'][name] = spec
    for pitch, case_id in zip((-12, 0, 12), state_ids):
        policy['cases'].append({'id': case_id, 'family': 'Mode',
            'varied_control': 'Pitch', 'value': pitch,
            'controls': {**base['defaults'], 'Mode': 2, 'Pitch': pitch},
            'profiles': [*harmonic_ids, 'BURST'], 'natural_anchor': True})
    policy['robot_measurement_policy'] = {
        'targets': [{'pitch_semitones': p, 'midi_A440': 60 + p,
                     'frequency_hz': 440 * 2 ** ((60 + p - 69) / 12)} for p in (-12, 0, 12)],
        'native_source_law': 'On tracker.voiced, shift=Pitch+60-tracked MIDI; shift is clamped to [-36,+36] semitones before conversion to ratio. When unvoiced, shift remains Pitch. Tracker searches approximately65..1000Hz, has energy and0.15periodicity gates, and can supply ambiguous/subharmonic estimates. The65Hz boundary is included by ceil+1. These are limitations, not exclusions; no source telemetry is captured here.',
        'functional_screen_abs_cents': 20,
        'screen_origin': 'Unchanged original stationary_target_pitch_abs_cents budget. Only a supported observed fundamental can yield a pass/fail; missing/ambiguous evidence stays unresolved.',
        'source_time_frames': base['analysis']['H_source_time_frames'],
        'views': ['raw', 'fixed_neutral_time'],
        'steady_scope': harmonic_ids,
        'later_role_scope': 'Retain all BURST and D001..D004 outputs, full core measurements and readbacks. Agent051 makes no acquisition/gap/natural completeness or listening claim.',
        'family_policy': copy.deepcopy(families.POLICY),
        'interpretation': 'Unchanged measure_pitch_family interprets every retained YIN alternative before the separate MIDI60+Pitch witness. No target-guided roster, family selection, threshold change or frequency fit. Every missing/ambiguous family remains explicit. At Pitch0, observed MIDI minus60 is an intercept observation. Across source frequencies, report supported-family ranges and endpoint differences only; no fitted line or substitution of a target.',
        'timing': 'One explicit fresh neutral left-channel impulse delay per processor is added once to the fixed source-time window. Retain raw view, all four impulse contexts, both channel peaks and reported latency; no per-case alignment.',
        'raw_policy': 'Retain complete stereo float32 WAVs, all levels/timing/masks/failures, both views, all original YIN and spectral alternatives, every family grid and independent intended-grid witness locally. No normalization, delay/gain/polarity/frequency fit, waveform equivalence score or listening verdict.',
        'capture_count': '30native+30reference sonic outputs plus10explicit fresh calibration/silence repeat observations=70retained outputs; auxiliary0. No retries, overwrite or deletion.',
        'retention': 'All70outputs retained in shared capture root. Maximum3GiB cumulative new persistent files, target<2.5GiB, stop before free<1GiB. Compact public numbered artifacts target<100KB; full diagnostics remain local.',
    }
    if policy['profiles']['BURST'] != base['profiles']['BURST']:
        raise ValueError('BURST must remain unchanged')
    PRIVATE.mkdir(exist_ok=True)
    write_json(PROTOCOL, policy)
    plan = core.make_plan(PROTOCOL, DEVELOPMENT,
        ROOT / 'evidence/parameter-100/agent011-tracker-build.json',
        ROOT / 'evidence/parameter-100/runtime-attestation.json',
        '/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3', STORAGE)
    plan['analysis_source_records'] = [core.record(Path(families.__file__)),
        core.record(ROOT / 'evidence/parameter-100/agent051_analyze.py')]
    plan['preparation_source'] = core.record(Path(__file__))
    plan['planned_output'] = str(STORAGE / 'agent051-robot-001')
    write_json(PLAN, plan)
    used = sum(p.stat().st_size for p in STORAGE.rglob('*') if p.is_file())
    summary = {'status': 'prospective_preparation_no_hosting',
        'protocol': core.record(PROTOCOL), 'private_plan': core.record(PLAN),
        'development_manifest_sha256': DEV_SHA, 'development_count': 4,
        'native_binary': plan['native_binary'], 'build': plan['build'],
        'build_source_inventory_sha256': core._key(plan['build_records']),
        'runtime': plan['runtime'], 'core_source_records': plan['source_records'],
        'analysis_source_records': plan['analysis_source_records'],
        'preparation_source': plan['preparation_source'],
        'synthetic_inputs': {k:v for k,v in plan['inputs'].items() if not v['private_natural']},
        'all_input_inventory_aggregate_sha256': core._key(plan['inputs']),
        'planned_output': plan['planned_output'],
        'planned_sonic_outputs': plan['planned_sonic_outputs'],
        'planned_calibration_silence_outputs': plan['planned_calibration_silence_outputs'],
        'planned_auxiliary_outputs': plan['planned_auxiliary_outputs_separate_driver'],
        'planned_audio_bytes': plan['planned_audio_bytes'], 'storage_bytes_before_capture': used,
        'free_bytes_before_capture': shutil.disk_usage(STORAGE).free,
        'targets': policy['robot_measurement_policy']['targets'],
        'guarded_interpretation': policy['robot_measurement_policy'],
        'plugin_host_loads': 0, 'original_protocol_unchanged': sha256(original) == ORIGINAL_SHA}
    out = ROOT / 'evidence/parameter-100/agent051-preparation.json'
    if out.exists():
        raise FileExistsError(out)
    write_json(out, summary)
    print(json.dumps({k:summary[k] for k in ('protocol','private_plan','native_binary','build','runtime',
        'planned_sonic_outputs','planned_calibration_silence_outputs','planned_auxiliary_outputs',
        'planned_audio_bytes','storage_bytes_before_capture','free_bytes_before_capture')},indent=2),flush=True)


if __name__ == '__main__':
    main()
