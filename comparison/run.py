#!/usr/bin/env python3
"""Capture installed Little AlterBoy vs actual VoxShift using DSP Lab.

Run `python comparison/run.py --help`. Audio stays in ignored measurements/.
"""
import argparse
from datetime import datetime, timezone
import html
from importlib import metadata
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
import probe_recipes
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import load_plugin, render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.waveform import compare
from candidate_host import DEFAULTS, control_actions

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3')
SUFFIX = '.dylib' if sys.platform == 'darwin' else ('.dll' if sys.platform == 'win32' else '.so')
CANDIDATE = ROOT / ('plugins/VoxShift/build/native/voxshift' + SUFFIX)
CASES = {
    'neutral': {}, 'octave-up': {'Pitch': 12}, 'octave-down': {'Pitch': -12},
    'dark': {'Formant': -3}, 'bright': {'Formant': 3},
    'linked-down': {'Pitch': -5, 'Link': 1},
    'quantize': {'Mode': 1}, 'robot': {'Mode': 2},
    'drive-25': {'Drive': 25}, 'drive-50': {'Drive': 50}, 'drive-100': {'Drive': 100},
    'double': {'Pitch': 12, 'Mix': 50}, 'dry': {'Pitch': 12, 'Mix': 0},
    'bypass': {'Pitch': 12, 'Bypass': 1},
}


def reference_controls(controls):
    if controls['Output'] != 0:
        raise ValueError('Little AlterBoy exposes no output trim; use VoxShift Output=0')
    return {'pitch_semitones': controls['Pitch'], 'formant_semitones': controls['Formant'],
            'drive': controls['Drive']/10, 'mix': controls['Mix'],
            'shiftmode': ['Transpose', 'Quantize', 'Robot'][controls['Mode']],
            'formantlink': bool(controls['Link']), 'bypass': bool(controls['Bypass'])}


def reference_worker(config):
    # Pedalboard exposes WeakTypeWrapper values for boolean/enum controls.
    # Normalize readback here; the pinned shared capture-effect cannot serialize
    # those wrappers. Loading, I/O, hashing and metrics still come from DSP Lab.
    directory = Path(config['output'])
    directory.mkdir(parents=True, exist_ok=False)
    try:
        source = read_float32_stereo(config['input'], config['rate'])
        path = Path(config['plugin'])
        plugin = load_plugin(path)
        if plugin.is_instrument:
            raise ValueError('Expected an effect')
        application_trace = []
        explicit_order = config.get('control_order')
        if explicit_order is None:
            actions = list(config['controls'].items())
        else:
            native = config['native_controls']
            if reference_controls(native) != config['controls']:
                raise ValueError('Native/reference control declaration differs')
            names = {'Pitch': 'pitch_semitones', 'Formant': 'formant_semitones',
                     'Link': 'formantlink', 'Mode': 'shiftmode', 'Drive': 'drive',
                     'Mix': 'mix', 'Bypass': 'bypass'}
            actions = []
            for name, value in control_actions(native, explicit_order):
                if name == 'Output':
                    continue  # No invented reference output-trim parameter.
                mapped = names[name]
                actions.append((mapped, reference_controls({**native, name: value})[mapped]))
        for key, value in actions:
            if key not in plugin.parameters:
                raise ValueError('Unknown reference parameter: '+key)
            setattr(plugin, key, value)
            application_trace.append({'name': key, 'value': value})
        applied = {}
        unavailable = []
        for key, value in config['controls'].items():
            actual = getattr(plugin, key)
            actual = bool(actual) if isinstance(value, bool) else (str(actual) if isinstance(value, str) else float(actual))
            if not isinstance(actual, (bool, str)) and not np.isfinite(actual):
                raise ValueError('Nonfinite reference readback: ' + key)
            if isinstance(value, (bool, str)):
                valid = actual == value
            else:
                valid = abs(actual-value) <= .05
            if not valid:
                if explicit_order is None:
                    raise ValueError(f'{key}: requested {value!r}, read back {actual!r}')
                unavailable.append(key)
            applied[key] = actual
        if explicit_order is not None and unavailable:
            write_json(directory/'manifest.json', {
                'status': 'control_state_unavailable', 'settings': config['controls'],
                'readback': applied, 'unavailable_controls': unavailable,
                'control_application_order': explicit_order,
                'control_application_trace': application_trace,
                'audio_processed': False, 'sample_rate': config['rate'],
                'block_size': config['block'], 'frames': len(source),
                'plugin_sha256': bundle_hashes(path),
                'input_sha256': sha256(config['input']), 'dsp_lab': toolchain(),
                'reported_latency_samples': int(plugin.reported_latency_samples)})
            return
        output = np.asarray(plugin(source.T.copy(), config['rate'], buffer_size=config['block'], reset=False)).T
        if output.shape != source.shape or not np.isfinite(output).all():
            raise ValueError('Invalid reference output')
        wavfile.write(directory/'output.wav', config['rate'], output.astype('float32'))
        files = sorted(p for p in path.rglob('*') if p.is_file()) if path.is_dir() else [path]
        manifest = {
            'status': 'captured', 'dsp_lab': toolchain(), 'pedalboard': metadata.version('pedalboard'),
            'plugin_sha256': {str(p.relative_to(path)) if path.is_dir() else p.name: sha256(p) for p in files},
            'settings': config['controls'], 'readback': applied, 'sample_rate': config['rate'],
            'block_size': config['block'], 'reset': 'fresh instance, reset=False',
            'host_latency_compensation': False, 'reported_latency_samples': int(plugin.reported_latency_samples),
            'input_sha256': sha256(config['input']), 'output_sha256': sha256(directory/'output.wav'),
            'normalization': 'none'}
        if explicit_order is not None:
            manifest.update(control_application_order=explicit_order,
                            control_application_trace=application_trace,
                            requested_state_available=True)
        write_json(directory/'manifest.json', manifest)
    except Exception as error:
        write_json(directory/'failure.json', {'status': 'failed', 'error': str(error)})
        raise


def inventory(path, output):
    plugin = load_plugin(path)
    write_json(output, {'name': plugin.name, 'dsp_lab': toolchain(),
                        'pedalboard': metadata.version('pedalboard'),
                        'reported_latency_samples': int(plugin.reported_latency_samples),
                        'parameters': {k: {'default_display': str(getattr(plugin, k)), 'description': str(v)}
                                       for k, v in plugin.parameters.items()}})


def capture_pair(root, name, source_path, source, rate, block, settings, reference, candidate):
    directory = root / name
    directory.mkdir(parents=True, exist_ok=False)
    controls = {**DEFAULTS, **settings}
    config = {'plugin': str(candidate), 'rate': rate, 'block': block, 'controls': controls}
    write_json(directory/'candidate-config.json', config)
    output = render_float32([sys.executable, Path(__file__).with_name('candidate_host.py'),
                            directory/'candidate-config.json', directory/'candidate-manifest.json'], source)
    wavfile.write(directory/'candidate.wav', rate, output)
    manifest = json.loads((directory/'candidate-manifest.json').read_text())
    manifest.update(input_sha256=sha256(source_path), output_sha256=sha256(directory/'candidate.wav'))
    write_json(directory/'candidate-manifest.json', manifest)
    config = {'plugin': str(reference), 'input': str(source_path), 'output': str(directory/'reference'),
              'rate': rate, 'block': block, 'controls': reference_controls(controls)}
    write_json(directory/'reference-config.json', config)
    with (directory/'reference-host.log').open('w') as log:
        subprocess.run([sys.executable, __file__, '_reference', str(directory/'reference-config.json')],
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=60)
    ref = read_float32_stereo(directory/'reference/output.wav', rate)
    ref_manifest = json.loads((directory/'reference/manifest.json').read_text())
    return directory, ref, output, ref_manifest, manifest


def fixtures(rate, inputs):
    # VoxShift owns these frozen recipes; a different rate is resampled explicitly.
    from scipy.signal import resample_poly
    from math import gcd
    result = {}
    for name in ('tone_250_-12', 'burst', 'stereo'):
        data = probe_recipes.probe(name)
        if rate != probe_recipes.SR:
            divisor = gcd(rate, probe_recipes.SR)
            data = resample_poly(data, rate//divisor, probe_recipes.SR//divisor).astype('float32')
        result['focus-v1-'+name] = data
    t = np.arange(3*rate)/rate
    phase = 2*np.pi*np.cumsum(145+50*np.sin(2*np.pi*.7*t)+4*np.sin(2*np.pi*5*t))/rate
    vowel = np.zeros(len(t))
    for k in range(1, 65):
        f = k*170
        gain = .02/k + np.exp(-.5*((f-800)/180)**2) + .65*np.exp(-.5*((f-2200)/300)**2)
        vowel += gain*np.sin(k*phase)/np.sqrt(k)
    vowel *= .25/max(np.max(np.abs(vowel)), 1e-12)
    vowel *= np.minimum(1, np.minimum(t/.03, (3-t)/.03))
    result['voxshift-v1-vowel-glide'] = np.column_stack([vowel, vowel]).astype('float32')
    result['voxshift-v1-silence'] = np.zeros((rate, 2), dtype='float32')
    for index, path in enumerate(inputs):
        # Explicit format requirement avoids silent downmix/resampling/normalization.
        result[f'user-{index:02d}'] = read_float32_stereo(path, rate)
    # Both plugins receive exactly these samples, including pre-roll and tail.
    return {k: np.pad(v, ((rate//4, rate), (0, 0))) for k, v in result.items()}


def source_identity():
    paths = ['comparison/run.py', 'comparison/candidate_host.py', 'comparison/probe_recipes.py',
             'plugins/VoxShift/src/VoiceEngine.h', 'plugins/VoxShift/src/VoxShift.cpp',
             'framework/mpc_plugin.h', 'framework/mpc_resources.h', 'framework/mpc_vst2_abi.h']
    return {'git_head': subprocess.check_output(['git', '-C', ROOT, 'rev-parse', 'HEAD'], text=True).strip(),
            'files_sha256': {p: sha256(ROOT/p) for p in paths}}


def listening_page(root, rows):
    cards = []
    for row in rows:
        rel = row['path']
        cards.append('<article><h2>'+html.escape(row['id'])+'</h2>'+''.join(
            '<p>'+label+' <audio controls preload="none" src="'+rel+'/'+path+'"></audio></p>'
            for label, path in [('Little AlterBoy', 'reference/output.wav'), ('VoxShift', 'candidate.wav')])+'</article>')
    (root/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>VoxShift comparisons</title>'
        '<style>body{font:16px system-ui;background:#19191d;color:#eee;max-width:950px;margin:40px auto}'
        'article{padding:16px;border-top:1px solid #555}audio{vertical-align:middle;width:65%}</style>'
        '<h1>Little AlterBoy / VoxShift</h1><p>Raw, unnormalized captures. Reported and measured delays '
        'are in summary.json. These recordings do not establish sound equivalence.</p>'+''.join(cards))


def run(args):
    if args.rate not in (44100, 48000, 96000) or args.block < 1:
        raise ValueError('Use 44100, 48000 or 96000 Hz and a positive block size')
    names = args.cases.split(',') if args.cases else list(CASES)
    if set(names)-set(CASES):
        raise ValueError('Unknown cases: '+str(set(names)-set(CASES)))
    root = args.output.resolve()
    root.mkdir(parents=True, exist_ok=False)
    provenance = {'dsp_lab': toolchain(), 'source': source_identity(),
                  'rate': args.rate, 'block': args.block, 'created_utc': datetime.now(timezone.utc).isoformat(),
                  'input_profile': 'focus-v1 + voxshift-v1; explicit polyphase resampling if rate != 48000',
                  'user_inputs': [{'name': p.name, 'sha256': sha256(p)} for p in args.input],
                  'policy': 'fresh process/instance per render; raw timing, no warmup or gain fit; 250ms preroll + 1s tail'}
    write_json(root/'run.json', provenance)
    rows = []
    try:
        subprocess.run([sys.executable, __file__, '_inventory', str(args.reference.resolve()),
                        str(root/'reference-parameters.json')], check=True, timeout=60)
        inputs = root/'inputs'
        inputs.mkdir()
        impulse = np.zeros((args.rate*2, 2), dtype='float32')
        at = args.rate//4
        impulse[at] = .25
        impulse_path = inputs/'impulse.wav'
        wavfile.write(impulse_path, args.rate, impulse)
        directory, ref, cand, rm, cm = capture_pair(root, 'calibration', impulse_path, impulse,
            args.rate, args.block, {}, args.reference.resolve(), args.candidate.resolve())
        delays = {}
        for label, data in [('reference', ref), ('candidate', cand)]:
            peaks = [int(np.argmax(np.abs(data[:, channel])))-at for channel in range(2)]
            if peaks[0] != peaks[1] or np.max(np.abs(data)) < 1e-6:
                raise ValueError('Impulse calibration failed: '+label)
            delays[label] = peaks[0]
        offset = delays['candidate']-delays['reference']
        calibration = {'measured_impulse_peak_delay_samples': delays,
                       'reported_latency_samples': {'reference': rm['reported_latency_samples'],
                                                    'candidate': cm['reported_latency_samples']},
                       'candidate_offset_frames': offset,
                       'policy': 'one neutral impulse calibration, fixed across every case; no per-case fitting'}
        write_json(root/'calibration.json', calibration)
        probes = fixtures(args.rate, args.input)
        if args.probes:
            wanted = args.probes.split(',')
            missing = set(wanted)-set(probes)
            if missing: raise ValueError('Unknown probes: '+str(missing))
            probes = {k: probes[k] for k in wanted}
        for probe_name, source in probes.items():
            input_path = inputs/(probe_name+'.wav')
            wavfile.write(input_path, args.rate, source)
            for case in names:
                name = probe_name+'/'+case
                print('Capturing '+name, flush=True)
                directory, ref, cand, rm, cm = capture_pair(root, name, input_path, source,
                    args.rate, args.block, CASES[case], args.reference.resolve(), args.candidate.resolve())
                row = {'id': name, 'path': name, 'settings': {**DEFAULTS, **CASES[case]},
                       'reference_settings': rm['readback'],
                       'raw': compare(ref, cand, args.rate),
                       'fixed_delay': compare(ref, cand, args.rate, offset)}
                write_json(directory/'comparison.json', row)
                rows.append(row)
        result = {'status': 'measured', **provenance, 'calibration': calibration, 'case_count': len(rows),
                  'rows': rows, 'conclusion': 'Measured differences; no sonic-equivalence threshold asserted.'}
        write_json(root/'summary.json', result)
        listening_page(root, rows)
        print('Completed '+str(len(rows))+' comparisons: '+str(root/'summary.json'))
    except Exception as error:
        write_json(root/'failure.json', {'status': 'failed', 'error': str(error), 'completed': len(rows)})
        raise


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '_reference':
        reference_worker(json.loads(Path(sys.argv[2]).read_text()))
        return
    if len(sys.argv) > 1 and sys.argv[1] == '_inventory':
        inventory(Path(sys.argv[2]), Path(sys.argv[3]))
        return
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True, help='new capture directory (never reused)')
    ap.add_argument('--reference', type=Path, default=REFERENCE)
    ap.add_argument('--candidate', type=Path, default=CANDIDATE)
    ap.add_argument('--rate', type=int, default=48000)
    ap.add_argument('--block', type=int, default=128)
    ap.add_argument('--cases', help='comma-separated subset: '+','.join(CASES))
    ap.add_argument('--probes', help='comma-separated probe subset; see docs/DSP_LAB.md')
    ap.add_argument('--input', type=Path, action='append', default=[], help='additional stereo float32 WAV, matching rate')
    run(ap.parse_args())


if __name__ == '__main__':
    main()
