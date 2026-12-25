#!/usr/bin/env python3
"""Bounded VoxShift-specific repro recipe; REVIEW BEFORE EXECUTION.

Run via dsp_lab.workspace.run_case(..., timeout=30) in a fresh pinned host env.
Main never services its message loop during either worker segment. The explicit
main-thread raw_state read is Pedalboard's documented-in-source dispatcher flush.
No GUI, device, audio file, generic state decoder, or maintained-source edit.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import sys
from threading import Thread, current_thread, main_thread

import numpy as np

from dsp_lab.hosts import load_plugin
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


KEYS = ('output_db', 'pitch_st', 'formant_st', 'link', 'mode', 'drive', 'mix', 'bypass')
RATE = 48000  # Match the failed interactive CI case; this is not a CPU/latency test.
BLOCK = 128


def snapshot(plugin):
    return {key: float(plugin.parameters[key].raw_value) for key in KEYS}


def pair(values):
    return {key: values[key] for key in ('pitch_st', 'formant_st', 'link')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--expected-binary-sha256', required=True)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--reference-report', type=Path, required=True)
    parser.add_argument('--expected-dsp-pin', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if current_thread() is not main_thread():
        raise RuntimeError('Run the recipe on the process main thread')
    args.output.mkdir(parents=True, exist_ok=False)
    binary = args.bundle / 'Contents/MacOS/VoxShift'
    identity = toolchain()
    if identity.get('source_commit') != args.expected_dsp_pin:
        raise RuntimeError('Installed DSP Lab pin differs from the explicit recipe')
    if importlib.metadata.version('pedalboard') != '0.9.26':
        raise RuntimeError('This ordering recipe is bound to Pedalboard 0.9.26')
    if sha256(binary) != args.expected_binary_sha256:
        raise RuntimeError('VST3 binary differs from the reviewed binary')
    reference = json.loads(args.reference_report.read_text())
    source_hashes = {name: sha256(args.source_root / name)
                     for name in reference['source_sha256']}
    if source_hashes != reference['source_sha256']:
        raise RuntimeError('Consumer source bytes differ from failed CI reference')
    head = subprocess.run(['git', '-C', str(args.source_root), 'rev-parse', 'HEAD'],
                          check=True, capture_output=True, text=True).stdout.strip()
    report = {
        'schema': 'voxshift-vst3-link-dual-queue-audit-v1',
        'status': 'running', 'script_sha256': sha256(Path(__file__)),
        'python': sys.version, 'platform': platform.platform(),
        'dsp_lab': identity, 'pedalboard': importlib.metadata.version('pedalboard'),
        'consumer_head': head, 'source_sha256': source_hashes,
        'failed_ci_reference': str(args.reference_report.resolve()),
        'failed_ci_reference_sha256': sha256(args.reference_report),
        'bundle': str(args.bundle.resolve()), 'bundle_sha256': bundle_hashes(args.bundle),
        'rate': RATE, 'frames_per_callback': BLOCK, 'reset': False,
        'input': 'Two channels, 128 in-memory float32 zero frames per callback',
        'policy': 'All instance creation/state capture/state restore on main; worker raw setters '
                  'and callbacks serialized; main join does not service GUI messages; no sleeps '
                  'or retries. raw_state is an explicit controller-dispatch flush action.',
        'scope': 'Control ordering, raw-state bytes and restored controller readbacks; '
                 'the raw state is not decoded, so restored controller values are public '
                 'state-replay evidence rather than direct canonical-component inspection. '
                 'No waveform fidelity, '
                 'GUI gesture, arbitrary concurrent writer, CPU, device or latency claim.',
        'cases': [],
    }
    write_json(args.output / 'report.json', report)
    silence = np.zeros((2, BLOCK), dtype=np.float32)

    def run_case(name, intermediate_flush, scratch):
        plugin = load_plugin(args.bundle)
        restored = load_plugin(args.bundle)
        rows = []

        def note(event):
            rows.append({'sequence': len(rows), 'event': event,
                         'thread': 'main' if current_thread() is main_thread() else 'worker',
                         'host_cache': snapshot(plugin)})

        def render(event):
            output = np.asarray(plugin(silence, sample_rate=RATE, buffer_size=BLOCK, reset=False))
            if output.shape != silence.shape or not np.isfinite(output).all():
                raise RuntimeError('Invalid actual-host transport output at ' + event)
            note(event)

        def worker(actions):
            errors = []
            def work():
                try:
                    actions()
                except BaseException as error:
                    errors.append(error)
            job = Thread(target=work, name='VoxShift-dual-queue-audit-writer')
            job.start()
            job.join()  # Outer DSP Lab run_case owns the 30-second process timeout.
            if errors:
                raise errors[0]

        def flush_probe(label):
            note(label + ':before-raw-state-flush')
            state = bytes(plugin.raw_state)
            note(label + ':after-raw-state-flush')
            temporary = scratch / (name + '-' + label + '.vst3-state')
            temporary.write_bytes(state)
            retained = args.output / temporary.name
            retained.write_bytes(state)  # Small unique diagnostic evidence; no audio retained.
            restored.raw_state = state  # Main-thread public state roundtrip, not a decoder.
            controls = snapshot(restored)
            return {'label': label, 'state_bytes': len(state), 'state_sha256': sha256(temporary),
                    'retained_state': str(retained.resolve()),
                    'restored_controller_controls': controls,
                    'probe_scope': 'Public complete-state restore followed by controller readback; '
                                   'IComponent and any IEditController streams follow host ordering.'}

        # Complete baseline setup synchronously on main before testing a queued channel.
        plugin.parameters['program'].raw_value = 0.0
        render('baseline-program-callback')
        plugin.parameters['link'].raw_value = 0.0
        plugin.parameters['pitch_st'].raw_value = .625
        plugin.parameters['formant_st'].raw_value = .625
        render('baseline-independent-callback')
        baseline = flush_probe('baseline')
        if pair(baseline['restored_controller_controls']) != {'pitch_st': .625, 'formant_st': .625, 'link': 0.0}:
            raise RuntimeError('State-replayed baseline controller values were not delivered exactly')

        def independent():
            plugin.parameters['pitch_st'].raw_value = .75
            note('worker-raw-pitch-.75')
            plugin.parameters['formant_st'].raw_value = .875
            note('worker-raw-formant-.875')
            render('worker-independent-callback')

        def relink():
            plugin.parameters['link'].raw_value = 1.0
            note('worker-raw-link-1')
            render('worker-relink-callback')

        boundary = None
        if intermediate_flush:
            worker(independent)
            boundary = flush_probe('independent-boundary')
            if pair(boundary['restored_controller_controls']) != {'pitch_st': .75, 'formant_st': .875, 'link': 0.0}:
                raise RuntimeError('Independent main-thread flush did not preserve exact coordinates')
            worker(relink)
        else:
            def combined():
                independent()
                relink()
            worker(combined)
        final = flush_probe('after-relink')
        return {'case': name, 'intermediate_main_flush': intermediate_flush,
                'baseline': baseline, 'boundary': boundary, 'final': final, 'events': rows,
                'required_link_result': {'pitch_st': .75, 'formant_st': .75, 'link': 1.0},
                'state_replay_result': pair(final['restored_controller_controls'])}

    try:
        with audio_workspace() as scratch:
            for name, boundary in (('delayed-controller-copy', False), ('flushed-before-relink', True)):
                report['cases'].append(run_case(name, boundary, scratch))
                write_json(args.output / 'report.json', report)
        observed = [case['state_replay_result'] for case in report['cases']]
        predicted = [{'pitch_st': .875, 'formant_st': .875, 'link': 1.0},
                     {'pitch_st': .75, 'formant_st': .75, 'link': 1.0}]
        report['source_prediction_reproduced'] = observed == predicted
        report['status'] = 'reproduced-in-state-replay' if observed == predicted else 'not-reproduced'
        report['final_raw_state_hashes_equal'] = (report['cases'][0]['final']['state_sha256']
                                               == report['cases'][1]['final']['state_sha256'])
        report['audio_retained'] = False
        report['temporary_workspace_removed'] = True
    except BaseException as error:
        report['status'] = 'error'
        report['error'] = repr(error)
        write_json(args.output / 'report.json', report)
        raise
    write_json(args.output / 'report.json', report)


if __name__ == '__main__':
    main()
