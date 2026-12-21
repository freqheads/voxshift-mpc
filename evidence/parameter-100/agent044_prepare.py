#!/usr/bin/env python3
"""Prepare the prospective Quantize order probe through unchanged P100 core."""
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
import parameter100_modes as modes
import parameter100_pitch_family as families

PRIVATE = Path('/private/tmp/voxshift-p100-agent044')
STORAGE = Path('/private/tmp/voxshift-p100-runs')
PROTOCOL = ROOT / 'evidence/parameter-100/agent044-quantize-order-protocol.json'
PLAN = PRIVATE / 'execution-plan.json'


def main():
    for path in (PROTOCOL, PLAN):
        if path.exists():
            raise FileExistsError(path)
    original = ROOT / 'evidence/parameter-100/protocol-v2.json'
    policy = copy.deepcopy(core.read(original))
    policy.update({
        'schema': 'voxshift-p100-quantize-order-protocol-v1',
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': 'Prospectively distinguish round(input MIDI)+Pitch from round(input MIDI+Pitch) using six stationary Quantize states. Intended native control behavior and descriptive reference observations remain separate; no listening or equivalence claim.',
        'derived_from_protocol': {'path': str(original), 'sha256': sha256(original)},
        'execution_authorization': 'Preparation only under root delegation; exact plan SHA authorization is required before normal hosting.',
        'natural_primary_ids': [],
        'natural_anchor_case_ids': [],
        'cases': [],
        'profiles': {name: copy.deepcopy(policy['profiles'][name]) for name in ('IMPULSE', 'ZERO')},
        'auxiliary_parameters': [],
        'auxiliary_capture_budget': {'total_native': 0, 'retain_outputs': True},
        'counts': {
            'auxiliary_native': 0, 'baseline_retained_outputs': 22,
            'distinct_native_natural': 0, 'distinct_native_sonic': 6,
            'distinct_native_synthetic': 6, 'distinct_reference_sonic': 6,
            'impulse_plus_silence_per_processor': 5, 'tagged_natural_rows': 0,
            'tagged_states': 3, 'tagged_synthetic_rows': 6, 'unique_control_vectors': 3,
        },
        'heldout': 'No natural or held-out input access in this synthetic-only probe.',
        'heldout_scope': 'Not applicable; no natural inputs selected.',
        'performed': {'plugin_host_loads': 0, 'signal_captures': 0, 'heldout_target_access': False},
    })
    for inherited in ('input_only_amendment', 'proposal_markdown_sha256', 'source_proposal_sha256', 'adopted_utc'):
        policy.pop(inherited, None)
    for frequency in (223, 230):
        spec = copy.deepcopy(core.read(original)['profiles']['H125'])
        spec['f0_hz'] = frequency
        policy['profiles']['Q' + str(frequency)] = spec
    for pitch in (-.4, 0., .4):
        policy['cases'].append({
            'id': 'quantize-p' + format(pitch, '+.1f'), 'family': 'Mode',
            'varied_control': 'Pitch', 'value': pitch,
            'controls': {**policy['defaults'], 'Mode': 1, 'Pitch': pitch},
            'profiles': ['Q223', 'Q230'], 'natural_anchor': False,
        })
    hypotheses = []
    for frequency in (223, 230):
        source = 69 + 12 * math.log2(frequency / 440)
        for pitch in (-.4, 0., .4):
            before_pitch = modes.intended_note(source, 1, pitch)
            after_pitch = modes.intended_note(source + pitch, 1, 0)
            hypotheses.append({
                'profile': 'Q' + str(frequency), 'source_hz': frequency,
                'source_midi_A440': source, 'pitch_semitones': pitch,
                'source_intended_round_input_then_add_pitch_midi': before_pitch,
                'source_intended_round_input_then_add_pitch_hz': 440 * 2 ** ((before_pitch - 69) / 12),
                'alternative_add_pitch_then_round_midi': after_pitch,
                'alternative_add_pitch_then_round_hz': 440 * 2 ** ((after_pitch - 69) / 12),
                'hypothesis_separation_cents': 100 * (before_pitch - after_pitch),
            })
    policy['quantize_order_measurement_policy'] = {
        'native_source_law': 'With voiced tracker: shift=Pitch+round(tracked MIDI)-tracked MIDI. Robot MIDI60 and tracker ceil+1 changes are already in the supplied frozen C011-tracker build.',
        'hypotheses': hypotheses,
        'interpretation': 'Every YIN candidate is interpreted by unchanged measure_pitch_family before either target is considered. Both target grids are separate witnesses; no target-guided roster, frequency selection or fit.',
        'family_policy': families.POLICY,
        'source_time_frames': policy['analysis']['H_source_time_frames'],
        'views': ['raw', 'fixed_neutral_time'],
        'neutral_delay_policy': 'One freshly measured left-channel neutral impulse delay per processor, added once to the fixed source-time window; both impulse-channel peaks and all reported delays retained. No per-case alignment.',
        'stationary_source_intended_abs_cents_screen': 20,
        'screen_source': 'Unchanged original proposed_screening_budgets.stationary_target_pitch_abs_cents; unresolved family evidence stays unresolved and cannot pass.',
        'reference_hypotheses': 'Both quantization orders are descriptive prospective alternatives, evaluated independently against measured reference families; neither is assumed from native source.',
        'raw_observations': 'Retain all complete float32 stereo WAVs, full raw levels/DC/peaks/startup/tail/headroom/bands, both timing views, all YIN candidates/spectral partials, every family grid and both intended-grid witnesses. No output normalization, gain/time/polarity/frequency fitting, waveform score or listening verdict.',
        'capture_count': 'Exactly 6 native+6 reference sonic outputs plus the unchanged 4 impulse contexts and silence per processor =22. All 10 calibration/silence outputs are explicit fresh repeat observations, not retries. No auxiliary output.',
        'failure_policy': 'No hidden retry, overwrite or deletion; preserve accessible partial outputs and report failures/unavailable states as inconclusive.',
        'retention': 'All22 outputs and selected full diagnostics retained under the common storage root; minimum1GiB free and maximum3GiB cumulative new captures.',
    }
    PRIVATE.mkdir(exist_ok=True)
    development = PRIVATE / 'synthetic-only-development.json'
    if development.exists():
        raise FileExistsError(development)
    write_json(development, {'schema': 'voxshift-p100-synthetic-only-development-v1', 'inputs': []})
    write_json(PROTOCOL, policy)
    plan = core.make_plan(
        PROTOCOL, development,
        ROOT / 'evidence/parameter-100/agent011-tracker-build.json',
        ROOT / 'evidence/parameter-100/runtime-attestation.json',
        '/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3', STORAGE)
    plan['analysis_source_records'] = [core.record(Path(module.__file__)) for module in (modes, families)]
    plan['preparation_source'] = core.record(Path(__file__))
    plan['planned_output'] = str(STORAGE / 'agent044-quantize-order-001')
    plan['prospective_hypotheses'] = hypotheses
    write_json(PLAN, plan)
    used = sum(path.stat().st_size for path in STORAGE.rglob('*') if path.is_file())
    print(json.dumps({
        'protocol': core.record(PROTOCOL), 'private_plan': core.record(PLAN),
        'build': plan['build'], 'native_binary': plan['native_binary'],
        'runtime': plan['runtime'], 'core_source_records': plan['source_records'],
        'analysis_source_records': plan['analysis_source_records'],
        'planned_sonic_outputs': plan['planned_sonic_outputs'],
        'planned_calibration_silence_outputs': plan['planned_calibration_silence_outputs'],
        'planned_auxiliary_outputs': plan['planned_auxiliary_outputs_separate_driver'],
        'planned_audio_bytes': plan['planned_audio_bytes'],
        'storage_bytes_before_capture': used, 'free_bytes_before_capture': shutil.disk_usage(STORAGE).free,
        'hypotheses': hypotheses, 'plugin_host_loads': 0,
    }, indent=2), flush=True)


if __name__ == '__main__':
    main()
