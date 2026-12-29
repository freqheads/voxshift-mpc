"""Single-factor installed-role wet-gain diagnosis; not a release gate.

DSP Lab owns process transport, temporary audio, metrics and provenance. This
adapter freezes VoxShift's existing installed-role source and changes only its
audible model gain to unity. Correlation/reference states still update. The two
previously examined development clips are selected to investigate continuity,
not to establish general quality. No device access or retained audio.
"""
from pathlib import Path
import argparse
import copy
import json
import resource
import shutil
import sys
import time

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms, harmonic_components
from dsp_lab.provenance import write_json
from dsp_lab.workspace import audio_workspace, run_case
from dsp_lab.signals import time_axis, tone, stereo


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import diagnostic42 as old
import diagnostic42_splice as splice
vocals = old.load(REPO / 'comparison/pitch_guard_vocals.py', 'voxshift_gain42_existing_vocal_witness')

BOUND = old.OWN / 'first-selector-trace-plan01/plan.json'
BOUND_SHA = 'dda401beb794c156b4609d7e400f9111c81e95b751207ba3c7868212519b9842'
CLIPS = ('splice-02', 'splice-04')
PATCH = (
    ('const double predicted=voicedWeight_*state.modelGain*inModel;',
     'const double audibleModelGain=1.; // Dropout42: original calculated gain remains an observed shadow.\n'
     '            const double predicted=voicedWeight_*audibleModelGain*inModel;'),
    ('double periodic=voicedWeight_*state.modelGain*outModel,innovation=input[channel]-predicted;',
     'double periodic=voicedWeight_*audibleModelGain*outModel,innovation=input[channel]-predicted;'),
)
RATE, BLOCK = 44100, 128
EXCLUDED = {'periodic_l', 'periodic_r',
            'innovation_l', 'innovation_r', 'wet_l', 'wet_r', 'output_l', 'output_r'}


def binding():
    plan_id, plan = old.read_bound(BOUND)
    old.require(plan_id['sha256'] == BOUND_SHA, 'Installed-role source plan changed')
    role = plan['roles'][0]
    old.require(role['id'] == 'near-global', 'Installed selector role required')
    root = Path(role['freeze'])
    old.require(old.inventory(root / old.SOURCE_RELATIVE) == role['source_inventory'] and
                old.inventory(root / 'framework') == role['framework_inventory'] and
                old.inventory(role['candidate']['identity']['include']) == role['candidate']['headers'],
                'Installed-role complete source/support/header closure changed')
    for artifact in (role['frozen_probe'], role['sdk_library'], role['compiler'], plan['sdk_observer']):
        old.require(old.identity(artifact['path']) == artifact, 'Bound artifact changed')
    return plan_id, plan, role


def step_context(data, index):
    """VoxShift event associations, not an audible-click classifier."""
    frames = len(data)
    wet = np.asarray(data[:, [index['wet_l'], index['wet_r']]])
    steps = np.max(np.abs(np.diff(wet, axis=0)), axis=1)
    masks = {}
    for name in ('render_eligible', 'model_valid', 'render_confirmed', 'table_generation', 'phase_table_size'):
        v = data[:, index[name]]
        masks[name + '_change'] = v[1:] != v[:-1]
    gains = np.asarray(data[:, [index['model_gain_l'], index['model_gain_r']]])
    masks['calculated_gain_step_above_quarter'] = np.max(np.abs(np.diff(gains, axis=0)), axis=1) > .25
    hz = data[:, index['source_hz']]
    masks['smoothed_pitch_step_above_100c'] = np.abs(1200. * np.log2(hz[1:] / hz[:-1])) > 100.
    dry = np.asarray(data[:, [index['dry_l'], index['dry_r']]])
    correction = wet - dry
    result = dict(frames=frames, wet_adjacent_step=old.distribution(steps),
                  wet_rms=rms(wet, dtype=np.float64), correction_rms=rms(correction, dtype=np.float64),
                  wet_peak=float(np.max(np.abs(wet))), wet_above_unity_samples=int((np.abs(wet) > 1.).sum()),
                  wet_adjacent_difference_rms=rms(np.diff(wet, axis=0), dtype=np.float64),
                  associations={}, calculated_shadow_gain_by_channel={})
    for name, mask in masks.items():
        # Current-boundary association, plus explicitly +/-1ms proximity.
        near = np.convolve(mask.astype(np.int32), np.ones(89, dtype=np.int32), mode='same') > 0
        result['associations'][name] = dict(event_boundaries=int(mask.sum()),
            wet_step_at_boundary=old.distribution(steps[mask]),
            wet_step_within_plusminus44samples=old.distribution(steps[near]),
            covered_boundaries=int(near.sum()), noncovered_boundaries=int((~near).sum()),
            wet_step_outside_proximity=old.distribution(steps[~near]))
    for ch in (0, 1):
        gain = gains[:, ch]
        result['calculated_shadow_gain_by_channel'][str(ch)] = dict(values=old.distribution(gain),
            exact_zero_frames=int((gain == 0).sum()), exact_four_frames=int((gain == 4).sum()),
            step=old.distribution(np.abs(np.diff(gain))))
    order = np.argsort(steps)[-10:][::-1]
    result['ten_largest_wet_step_contexts'] = [dict(frame=int(i + 1), absolute_step=float(steps[i]),
        current_boundary_events=[name for name, mask in masks.items() if mask[i]],
        render_eligible_before=bool(data[i, index['render_eligible']]),
        render_eligible_after=bool(data[i + 1, index['render_eligible']]),
        calculated_shadow_gain_before=gains[i].tolist(), calculated_shadow_gain_after=gains[i + 1].tolist()) for i in order]
    return result


def fixtures(bound):
    records = splice.records()
    for clip_id in CLIPS:
        clip = next(c for c in bound['clips'] if c['id'] == clip_id)
        source, warnings = splice.decode(records[clip_id])
        old.require(old.decoded_hash(source) == clip['decoded_f32_sha256'], 'Original source PCM changed')
        yield clip_id, source, bound['controls'], dict(input_sha256=clip['sha256'],
            decoded_sha256=old.decoded_hash(source), native_rate=RATE, source_kind='development-original')
    t = time_axis(RATE, 2 * RATE)
    carrier = tone(t, 220., .125)
    for name, left, null in (('steady220', carrier, False),
                             ('am220', carrier * (.65 + .35 * tone(t, 5.)), False),
                             ('identity-am220', carrier * (.65 + .35 * tone(t, 5.)), True)):
        source = stereo(left, .7 * left)
        controls = dict(bound['controls'])
        if null:
            controls.update(Pitch=0., Formant=0., Drive=0., Output=0.)
        yield name, source, controls, dict(decoded_sha256=old.decoded_hash(source), native_rate=RATE,
            source_kind='known-synthetic220Hz', identity_null=null, peak_carrier=.125,
            right_gain=.7, seconds=2., amplitude_modulation='0.65+0.35*sin(2*pi*5*t)' if name != 'steady220' else 'unity')


def audio_metrics(source, rendered):
    """Unfitted multi-scale level witnesses, not a listening verdict."""
    result = splice.audio_scalars(rendered)
    difference = np.max(np.abs(np.diff(rendered.astype(np.float64), axis=0)), axis=1)
    result['adjacent_step_distribution'] = old.distribution(difference)
    result['level_windows'] = {}
    for width in (44, 220, 441):
        count = len(source) // width
        a = source[:count * width].reshape(count, width, 2)
        b = rendered[:count * width].reshape(count, width, 2)
        ar = np.asarray([[rms(v[:, ch], dtype=np.float64) for ch in (0, 1)] for v in a])
        br = np.asarray([[rms(v[:, ch], dtype=np.float64) for ch in (0, 1)] for v in b])
        active = ar >= 10. ** (-45. / 20.)
        relative = 20. * np.log10(np.maximum(br, 1.e-30) / np.maximum(ar, 1.e-30))
        neighbors = active[1:] & active[:-1]
        result['level_windows'][str(width)] = dict(full_windows=count, final_unassessed_frames=len(source) % width,
            active_channel_windows=int(active.sum()), relative_level_db=old.distribution(relative[active]),
            relative_level_db_change=old.distribution(np.abs(np.diff(relative, axis=0))[neighbors]),
            relative_below_minus18db_channel_windows=int((active & (relative < -18.)).sum()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    tools = old.tools()
    plan_id, bound, baseline = binding()
    out = old.output(args.output)
    report = dict(schema='voxshift-dropout42-gain-ablation-v1', status='prepared', recipe=old.identity(__file__),
        tools=tools, source_plan=plan_id, clips=list(CLIPS), synthetic_controls=['steady220', 'am220', 'identity-am220'],
        patch=[dict(before=a, after=b) for a, b in PATCH],
        role_policy='Installed near-global/gate110/gain.00035, all32flags unchanged; unity affects only applied model gain',
        interpretation='Single-factor causal diagnosis; no general quality, listening, SDK-candidate, ARM or CPU acceptance',
        changed_trace_columns_allowed=sorted(EXCLUDED),
        controls=bound['controls'], rate=RATE, block=BLOCK,
        additional_preroll_frames=0, additional_tail_frames=0, reported_output_queue_frames=0,
        source_framing='Native full source; original per-clip padding to128 separately accounted, excluded from scalar metrics',
        window_policy='Nonoverlapping44/220/441frames; each channel active at>=-45dBFS; no fitted gain/phase/delay',
        event_policy='All original-prefix adjacent boundaries; current event and plus/minus44samples, descriptive only',
        legacy_audio_witness_tail_label='tail_last20ms_peak observes the original clip end here; no appended decay tail',
        reserved07_08_opened=False, audio_retained=False, dense_trace_retained=False,
        builds=[], cases=[], device_action=False, timing_scored=False)
    write_json(out / 'plan.json', report)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        with audio_workspace() as work:
            binaries = {}
            roles = []
            for name in ('installed', 'unity'):
                role = copy.deepcopy(baseline)
                root = work / name
                shutil.copytree(Path(baseline['freeze']) / old.SOURCE_RELATIVE, root / old.SOURCE_RELATIVE)
                shutil.copytree(Path(baseline['freeze']) / 'framework', root / 'framework')
                role['freeze'] = str(root)
                if name == 'unity':
                    header = root / old.SOURCE_RELATIVE / 'LowLatencyVoiceEngine.h'
                    text = header.read_text()
                    for before, after in PATCH:
                        old.require(text.count(before) == 1, 'Unique exact audible gain multiplier required')
                        text = text.replace(before, after)
                    header.write_text(text)
                role['source_inventory'] = old.inventory(root / old.SOURCE_RELATIVE)
                roles.append(dict(name=name, source_inventory=role['source_inventory']))
                for traced in (0, 1):
                    binary = root / f'gain42-trace{traced}'
                    dep = out / f'{name}-trace{traced}.d'
                    argv = [role['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *role['flags'], f'-D{old.TRACE_MACRO}={traced}',
                        '-I' + str(root / old.SOURCE_RELATIVE), '-I' + str(root / 'framework'),
                        '-I' + role['candidate']['identity']['include'], '-MD', '-MF', str(dep),
                        role['frozen_probe']['path'], '-o', str(binary)]
                    completed = run_case(argv, capture_output=True, text=True, timeout=90)
                    row = dict(role=name, trace=bool(traced), argv=argv, returncode=completed.returncode,
                        stdout=completed.stdout, stderr=completed.stderr)
                    report['builds'].append(row)
                    completed.check_returncode()
                    row.update(dependencies=old.prove_dependencies(dep, role), executable=old.identity(binary))
                    binaries[(name, traced)] = binary
            report['roles'] = roles
            write_json(out / 'result.json', report)
            for clip_id, source, controls, source_binding in fixtures(bound):
                binding()
                old.require(old.identity(__file__) == report['recipe'], 'Used recipe changed during execution')
                padding = -len(source) % BLOCK
                transport = np.pad(source, ((0, padding), (0, 0)))
                case = dict(id=clip_id, source=source_binding, controls=controls,
                    original_frames=len(source), framing_padding_frames=padding, roles=[])
                report['cases'].append(case)
                with audio_workspace() as scratch:
                    c = controls; sdkmeta = scratch / 'sdk.json'
                    argv = [bound['sdk_observer']['path'], baseline['sdk_library']['path'], str(RATE), str(BLOCK), str(sdkmeta),
                        str(c['Pitch']), str(c['Formant']), '0', str(c['Drive']), str(c['Mode']),
                        str(c['Mix']), str(c['Bypass']), str(c['Link']), str(c['Output'])]
                    sdk = render_float32(argv, transport, timeout=90)
                    sdkmeta = json.loads(sdkmeta.read_text())
                    old.require(sdk.shape == transport.shape and sdkmeta['rate'] == RATE and sdkmeta['block'] == BLOCK and
                        sdkmeta['frames'] == len(transport) and sdkmeta['latency_samples'] == 0 and sdkmeta['timed'] is False,
                        'Actual SDK framing/rate/control/zero-queue contract changed')
                    normalized = sdkmeta['normalized_controls']
                    accepted = [format(float(np.float32(v)), '.9g') for v in normalized]
                    traces = {}; metas = {}
                    for name in ('installed', 'unity'):
                        captures = {}
                        for traced in (0, 1):
                            trace = scratch / f'{name}.f64'; meta = scratch / f'{name}-{traced}.json'
                            argv = [str(binaries[(name, traced)]), str(RATE), str(BLOCK), str(trace) if traced else '-',
                                    str(meta), *accepted, '110', '.00035']
                            captures[traced] = render_float32(argv, transport, timeout=90)
                            metadata = json.loads(meta.read_text())
                            splice.validate_engine(metadata, traced, dict(id='installed110', minimum_render_pitch_hz=110.,
                                                   model_gain_seconds=.00035), normalized, len(transport))
                            old.require(captures[traced].shape == transport.shape and np.isfinite(captures[traced]).all(),
                                        'Complete finite output required')
                        old.require(captures[0].tobytes() == captures[1].tobytes(), 'Trace observers changed complete output')
                        if name == 'installed':
                            old.require(captures[0].tobytes() == sdk.tobytes(), 'Installed engine differs from actual SDK')
                        columns = metadata['trace_columns']; index = {key: i for i, key in enumerate(columns)}
                        data = np.memmap(trace, mode='r', dtype=np.float64, shape=(len(transport), len(columns)))
                        old.require(np.array_equal(data[:, index['frame']], np.arange(len(transport))) and
                            np.array_equal(data[:, index['observation_samples']], np.arange(1, len(transport) + 1)),
                            'Exact source-clock accounting required')
                        row = dict(role=name, trace0_trace1_exact=True, sdk_exact=True if name == 'installed' else None,
                            actual_sdk_compared=name == 'installed', output_sha256=old.decoded_hash(captures[1]),
                            used_gain='exact unity constant' if name == 'unity' else 'original calculated ratio/clamp',
                            observed_model_gain_columns='Original calculated ratio/clamp shadow, protected bit-exact across arms',
                            metadata=metadata, original_prefix=audio_metrics(source, captures[1][:len(source)]),
                            existing_audio_witness=vocals.audio_summary(source, captures[1][:len(source)], RATE, latency_samples=0),
                            output_above_unity_samples=int((np.abs(captures[1][:len(source)]) > 1.).sum()),
                            framing_suffix=splice.audio_scalars(captures[1][len(source):]) if padding else dict(frames=0),
                            wet_step_context=step_context(data[:len(source)], index))
                        if source_binding.get('identity_null'):
                            wet = np.asarray(data[:, [index['wet_l'], index['wet_r']]], dtype=np.float32)
                            row['identity_wet_input_exact'] = wet.tobytes() == transport.tobytes()
                            accepted_gain = float(metadata['engine_controls']['gain'])
                            expected = (transport.astype(np.float64) * accepted_gain).astype(np.float32)
                            row['identity_accepted_gain'] = accepted_gain
                            row['identity_final_accepted_gain_exact'] = captures[1].tobytes() == expected.tobytes()
                            old.require(row['identity_wet_input_exact'] and row['identity_final_accepted_gain_exact'],
                                        'Identity wet/final accepted-gain unfitted oracle failed')
                            del wet, expected
                        if source_binding['source_kind'] == 'known-synthetic220Hz':
                            wet = np.asarray(data[:, [index['wet_l'], index['wet_r']]])
                            expected_hz = 220. if source_binding.get('identity_null') else 110.
                            row['last_one_second_known_output_fundamental_hz'] = expected_hz
                            row['last_one_second_known_harmonic_amplitudes'] = [
                                np.abs(harmonic_components(wet, expected_hz, RATE, start_frame=RATE, stop_frame=2 * RATE,
                                                          max_harmonics=4, channel=ch)).tolist() for ch in (0, 1)]
                            del wet
                        case['roles'].append(row)
                        del data, captures
                        traces[name] = trace; metas[name] = metadata
                    old.require(metas['installed']['trace_columns'] == metas['unity']['trace_columns'], 'Trace schema differs')
                    keep = [i for i, name in enumerate(metas['installed']['trace_columns']) if name not in EXCLUDED]
                    a = np.memmap(traces['installed'], mode='r', dtype=np.float64, shape=(len(transport), len(columns)))
                    b = np.memmap(traces['unity'], mode='r', dtype=np.float64, shape=a.shape)
                    mismatch = 0
                    for begin in range(0, len(transport), 16384):
                        mismatch += int(np.count_nonzero(a[begin:begin+16384, keep].view(np.uint64) !=
                                                        b[begin:begin+16384, keep].view(np.uint64)))
                    case['unchanged_complete_trace_columns'] = [v for v in columns if v not in EXCLUDED]
                    case['unchanged_trace_bit_mismatches'] = mismatch
                    old.require(mismatch == 0, 'Gain ablation changed tracking/model/capture/phase or another protected column')
                    if source_binding.get('identity_null'):
                        case['identity_two_role_output_exact'] = case['roles'][0]['output_sha256'] == case['roles'][1]['output_sha256']
                        old.require(case['identity_two_role_output_exact'], 'Unity changed the identity null complete output')
                    del a, b, source, transport, sdk
                case['owned_audio_workspace_removed'] = not scratch.exists()
                write_json(out / 'result.json', report)
        report.update(status='two_development_clips_three_synthetic_controls_gain_diagnosis_complete',
            owned_build_workspace_removed=not work.exists())
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        write_json(out / 'result.json', report)


if __name__ == '__main__':
    main()
