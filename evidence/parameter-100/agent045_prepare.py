#!/usr/bin/env python3
"""Prepare one reusable prospective Quantize dataset through unchanged core."""
import copy
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))

from dsp_lab.provenance import sha256, write_json
import parameter100 as core
import parameter100_pitch_family as families

PRIVATE = Path('/private/tmp/voxshift-p100-agent045')
STORAGE = Path('/private/tmp/voxshift-p100-runs')
PROTOCOL = ROOT / 'evidence/parameter-100/agent045-quantize-boundary-protocol.json'
PLAN = PRIVATE / 'execution-plan.json'
DEVELOPMENT = Path('/private/tmp/voxshift-p100-private/development/manifest.json')


def main():
    for path in (PROTOCOL, PLAN):
        if path.exists():
            raise FileExistsError(path)
    original = ROOT / 'evidence/parameter-100/protocol-v2.json'
    base = core.read(original)
    if sha256(original) != '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956':
        raise ValueError('Original adopted v2 protocol differs')
    development = core.read(DEVELOPMENT)
    if sorted(row['id'] for row in development['inputs']) != ['D001', 'D002', 'D003', 'D004']:
        raise ValueError('Require exactly the four existing anonymous development inputs')
    policy = copy.deepcopy(base)
    policy.update({
        'schema': 'voxshift-p100-quantize-boundary-dynamic-protocol-v1',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': 'One retained Quantize dataset for bounded boundary observations now and later prospective hysteresis, vibrato, glide, gaps and independent-contour analysis. Numerical control evidence is separate from listening, sonic equivalence and hardware qualification.',
        'derived_from_protocol': {'path': str(original), 'sha256': sha256(original)},
        'execution_authorization': 'Preparation only; root must authorize this exact private plan SHA before normal hosting.',
        'natural_primary_ids': ['D001', 'D002', 'D003', 'D004'],
        'natural_anchor_case_ids': ['quantize-default'],
        'profiles': {name: copy.deepcopy(base['profiles'][name]) for name in ('IMPULSE', 'ZERO', 'DEV-N01', 'BURST')},
        'auxiliary_parameters': [],
        'auxiliary_capture_budget': {'total_native': 0, 'retain_outputs': True},
        'counts': {
            'auxiliary_native': 0, 'baseline_retained_outputs': 26,
            'distinct_native_natural': 4, 'distinct_native_sonic': 8,
            'distinct_native_synthetic': 4, 'distinct_reference_sonic': 8,
            'impulse_plus_silence_per_processor': 5, 'tagged_natural_rows': 4,
            'tagged_states': 1, 'tagged_synthetic_rows': 4, 'unique_control_vectors': 1,
        },
        'heldout': 'Only the existing four anonymous DEVELOPMENT inputs; no held-out manifest/audio access.',
        'heldout_scope': 'No selection, preparation or level changes; the existing full D001-D004 bodies are preserved.',
        'performed': {'plugin_host_loads': 0, 'signal_captures': 0, 'heldout_target_access': False},
    })
    for inherited in ('input_only_amendment', 'proposal_markdown_sha256', 'source_proposal_sha256', 'adopted_utc'):
        policy.pop(inherited, None)
    boundary = [57.4, 57.45, 57.49, 57.51, 57.55, 57.6, 57.6, 57.55, 57.51, 57.49, 57.45, 57.4]
    midi = {
        'QBOUND': boundary,
        'QVIB': [57.5 + .65 * math.sin(2 * math.pi * 5 * (j * .005)) for j in range(400)],
        'QGLIDE': [55 + 5 * j / 399 for j in range(400)],
    }
    for name, sequence in midi.items():
        spec = copy.deepcopy(base['profiles']['CSTEP'])
        seconds = 6. if name == 'QBOUND' else 2.
        spec.update(midi_A440=sequence, plateau_seconds=.5 if name == 'QBOUND' else .005,
                    body_seconds=seconds, frames=round((.25 + seconds + 1) * 48000))
        policy['profiles'][name] = spec
    policy['cases'] = [{
        'id': 'quantize-default', 'family': 'Mode', 'varied_control': 'Mode', 'value': 1,
        'controls': {**policy['defaults'], 'Mode': 1, 'Pitch': 0},
        'profiles': ['QBOUND', 'QVIB', 'QGLIDE', 'BURST'], 'natural_anchor': True,
    }]
    bound_windows = [[12000 + j * 24000 + 14400, 12000 + (j + 1) * 24000] for j in range(12)]
    dynamic_windows = [[start, start + 4096] for start in range(12000, 108000 - 4096 + 1, 960)]
    policy['quantize_boundary_measurement_policy'] = {
        'fixture_mechanism': 'Unchanged phase_continuous_harmonic_note_steps for QBOUND/QVIB/QGLIDE and unchanged original BURST. Harmonic E envelope, first-plateau analytic fixed input gain at -18 dBFS, 10 ms body edge fades, phase[0]=0 and previous-sample f0 integration; no output normalization.',
        'level_limit': 'As original CSTEP, -18 dBFS is the analytic first-plateau input reference, not renormalization of every later step; BURST retains its original -18 dBFS H125 recipe and 5 ms gate fades.',
        'QBOUND': {'midi_A440': boundary, 'plateau_seconds': .5, 'source_time_plateau_frames': bound_windows, 'purpose': 'Static nearest-note response, paired ascent/descent observations; all repeated plateaus are explicit observations.'},
        'QVIB': {'step_count': 400, 'step_seconds': .005, 'equation': '57.5+0.65*sin(2*pi*5*t), t=j*0.005 seconds, j=0..399', 'endpoint_policy': 'Samples t=0 through1.995; each note held240 frames; terminal t=2.000 is excluded.'},
        'QGLIDE': {'step_count': 400, 'step_seconds': .005, 'equation': '55+5*j/399, j=0..399', 'endpoint_policy': 'Inclusive MIDI55 and60 endpoints; jth note held240 frames. MIDI60 begins at1.995 seconds and persists through the final body sample.'},
        'dynamic_frame_schedule': {'profiles': ['QVIB', 'QGLIDE'], 'frame_length': 4096, 'hop_frames': 960, 'source_time_frames': dynamic_windows, 'center_policy': 'Window center=start+2047.5; retain the nominal source MIDI range and all nearest-note possibilities traversed by each frame. A center target is descriptive only for windows crossing transitions.'},
        'BURST_schedule': {'body_on_intervals_seconds': copy.deepcopy(base['profiles']['BURST']['body_on_intervals_seconds']), 'on_source_frames': [[12000,31200],[45600,64800],[79200,98400]], 'off_source_frames': [[31200,45600],[64800,79200],[98400,108000]], 'later_analysis': 'Retain unchanged full audio, raw levels and all gaps; no pitch pass in silence. Later gaps work reuses this dataset without new capture.'},
        'natural_schedule': 'Use unchanged original natural source-body4096-frame/hop960 schedule and preserve D002 floor/unresolved observations. Later independent contour analysis must remain target independent.',
        'core_features': 'Keep unchanged core H_source_time_frames=[36000,96000] valid for these new names as generic whole-window diagnostics only. QBOUND postanalysis uses the declared twelve late windows; dynamic postanalysis uses the declared96 time frames. Never label the generic H window a stationary verdict for a changing profile.',
        'views': ['raw', 'fixed_neutral_time'],
        'neutral_delay_policy': 'One fresh left-channel neutral impulse delay per processor, added once to each source-time window; retain both channel peak delays and host reported latency. No per-case delay/gain/polarity/frequency fits.',
        'family_policy': copy.deepcopy(families.POLICY),
        'input_and_output_adjudication': 'Unchanged measure_pitch_family independently adjudicates every source/output window before intended targets are consulted; preserve all YIN periods and primitive-family alternatives. Use intended_grid_witness only as a separate witness, never to choose an observed family.',
        'candidate_source_law': 'Mode1 Pitch0 intends the nearest A440 note to tracked MIDI. Nominal fixture nearest notes are prospective witnesses; exact half-note ties retain both adjacent notes. Near a half-note boundary retain measured input detector uncertainty and input family alternatives; a nominal witness cannot establish detector family or settle a boundary.',
        'static_pitch_screen_cents': 20,
        'static_pitch_screen_scope': 'Apply the unchanged20-cent stationary pitch budget only when an output primitive fundamental and a single source-intended note are independently identified. Preserve errors to nominal nearest notes even when detector uncertainty makes interpretation inconclusive; unresolved cannot pass. Reference behavior is descriptive.',
        'dynamic_interpretation': 'No stationary20-cent pass for transition-spanning windows. Later agents046-050 use this retained dataset once, retain raw/fixed views, input/output family uncertainty and failed frames, and prospectively declare any additional derived metric before target interpretation. No target-guided family choice or fitted timing.',
        'raw_retention': 'Retain all26 complete float32 stereo outputs, inputs, source/readback/configs/manifests, full raw levels/DC/peaks/startup/tail/headroom/bands and all family diagnostics. No auxiliary capture; all ten calibration/silence outputs are explicit fresh repeat observations, not retries.',
        'failure_policy': 'No hidden retry, overwrite or deletion. Preserve failures and partial outputs; unavailable states remain inconclusive. Existing shared storage cap3GiB and minimum1GiB free reserve apply.',
    }
    PRIVATE.mkdir(exist_ok=True)
    write_json(PROTOCOL, policy)
    plan = core.make_plan(PROTOCOL, DEVELOPMENT,
        ROOT / 'evidence/parameter-100/agent011-tracker-build.json',
        ROOT / 'evidence/parameter-100/runtime-attestation.json',
        '/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3', STORAGE)
    plan['analysis_source_records'] = [core.record(Path(families.__file__))]
    plan['preparation_source'] = core.record(Path(__file__))
    plan['planned_output'] = str(STORAGE / 'agent045-quantize-boundary-001')
    write_json(PLAN, plan)
    print(json.dumps({
        'protocol': core.record(PROTOCOL), 'private_plan': core.record(PLAN),
        'native_binary_sha256': plan['native_binary']['sha256'],
        'sonic_outputs': plan['planned_sonic_outputs'],
        'calibration_silence_outputs': plan['planned_calibration_silence_outputs'],
        'auxiliary_outputs': plan['planned_auxiliary_outputs_separate_driver'],
        'planned_audio_bytes': plan['planned_audio_bytes'],
        'storage_bytes': sum(p.stat().st_size for p in STORAGE.rglob('*') if p.is_file()),
        'free_bytes': shutil.disk_usage(STORAGE).free,
        'boundary_windows': bound_windows, 'dynamic_window_count': len(dynamic_windows),
        'dynamic_first_last': [dynamic_windows[0], dynamic_windows[-1]],
        'plugin_host_loads': 0,
    }, indent=2), flush=True)


if __name__ == '__main__':
    main()
