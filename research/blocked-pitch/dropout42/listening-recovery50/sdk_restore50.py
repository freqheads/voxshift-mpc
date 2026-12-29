"""Restore two previously auditioned Drive0 outputs, with exact PCM/WAV gates.

The direct probe is accepted only if it reproduces the retained actual SDK
captures byte-for-byte. DSP Lab owns decoding, rendering and scratch lifetime.
No SDK, source defaults, MPC files or reference plugin are changed here.
"""
from pathlib import Path
import argparse
import hashlib
import json
import resource
import shutil
import sys
import warnings

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_stereo, read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

REPO = Path(__file__).resolve().parents[4]
EVIDENCE = REPO/'evidence/blocked-pitch/dropout42'
PLAN = EVIDENCE/'parabolic47-native-plan04/plan.json'
FREEZE = EVIDENCE/'reference48-capture-run02/input-freeze.json'
SDK = EVIDENCE/'sdk48-counterpart-run01/result.json'
MANIFEST = REPO/'measurements/pitch-guard-inputs/clip-manifest.json'
PIN = '3160e600016fb92effabd4c3dd222598dac817c8'
IDS = ('splice-04', 'splice-06')
RATE, BLOCK = 44100, 128


def require(value, message):
    if not value:
        raise ValueError(message)


def pcm_hash(audio):
    # The established VoxShift capture identity is interleaved LE Float32.
    return hashlib.sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def bindings():
    require(sha256(PLAN) == 'da6989da3d8838d52ae34bcfe52a9d0b0a296abfdbb6590658ffb16e3c1cdd86', 'Frozen native47 plan differs')
    require(sha256(FREEZE) == 'e33eda1146d812a76b72816e6576318622dc80b88a6d7df79d3b58011a6f722c', 'Successful reference input freeze differs')
    require(sha256(SDK) == 'e03c1a28121e671f74101ea33a5e1c42699743c9385313c4a17d4931c740e6ce', 'Successful actual SDK receipt differs')
    plan, sdk = json.loads(PLAN.read_text()), json.loads(SDK.read_text())
    role = next(row for row in plan['roles'] if row['id'] == 'api-old-global')
    for root, inventory in [(Path(role['sdk'])/'plugins/VoxShift/src', role['source_inventory']),
                            (Path(plan['selected_include']), plan['header_inventory'])] + [
                            (Path(role['sdk'])/part, values) for part, values in role['support_inventory'].items()]:
        require({str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()} == set(inventory), 'Frozen source membership differs')
        for name, value in inventory.items():
            path = root/name
            require(not path.is_symlink() and path.stat().st_size == value['bytes'] and sha256(path) == value['sha256'], 'Frozen source identity differs: '+name)
    probe = plan['probes']['direct']
    require(sha256(probe['path']) == probe['sha256'], 'Frozen direct probe differs')
    require(toolchain()['source_commit'] == PIN and len(plan['flags']) == 32, 'Published tools/production flags differ')
    inputs = {Path(row['path']).stem: row for row in json.loads(FREEZE.read_text())['inputs']}
    originals = {row['id']: row for row in json.loads(MANIFEST.read_text())['records'] if row['id'] in IDS}
    actual = {row['id'].split('/')[0]: row for row in sdk['cases'] if row['id'].endswith('/drive0')}
    require(set(originals) == set(actual) == set(IDS), 'Exactly two prior sources/captures required')
    return plan, role, inputs, originals, actual


def execute(args):
    plan, role, inputs, originals, actual = bindings()
    target = args.root.resolve()
    require(target.is_relative_to(REPO/'measurements/listening'), 'Persistent private listening root required')
    require(not args.report.exists() and not (target/'inputs').exists() and not (target/'sdk').exists(), 'Fresh recovery outputs required')
    target.mkdir(parents=True, exist_ok=True, mode=0o700)
    target.chmod(0o700)
    (target/'inputs').mkdir(mode=0o700)
    (target/'sdk').mkdir(mode=0o700)
    report = dict(schema='voxshift-listening-recovery50-sdk-v1', status='started', tools=toolchain(),
                  source_plan_sha256=sha256(PLAN), actual_SDK_receipt_sha256=sha256(SDK),
                  cases=[], no_device_action=True, no_new_algorithm=True)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    work = None
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
        # These two files are the sole prepared-input handoff to reference recovery.
        prepared = {}
        for name in IDS:
            original, expected = originals[name], inputs[name]
            path = Path(original['local_path'])
            require(sha256(path) == original['local_sha256'] and path.stat().st_size == original['local_size'], 'Original local recording differs')
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always')
                source = np.ascontiguousarray(read_stereo(path, RATE), dtype='<f4')
            require(len(caught) == 1 and len(source) == expected['body_frames'] and pcm_hash(source) == expected['body_decoded_f32_sha256'], 'Original decoded recording differs')
            extended = np.pad(source, ((0, RATE+(-(len(source)+RATE)) % BLOCK), (0, 0)))
            require(len(extended) == expected['frames'] and pcm_hash(extended) == expected['decoded_f32_sha256'] and not np.any(extended[len(source):]), 'Complete extended source differs')
            output = target/'inputs'/(name+'.wav')
            wavfile.write(output, RATE, extended)
            output.chmod(0o600)
            require(sha256(output) == expected['wav']['sha256'] and output.stat().st_size == expected['wav']['bytes'], 'Prepared WAV bytes differ')
            prepared[name] = dict(path=str(output), sha256=sha256(output), frames=len(extended), decoded_f32_sha256=pcm_hash(extended))
        report['inputs'] = prepared
        write_json(target/'inputs/input-freeze.json', dict(inputs=prepared, exact_to_reference48=True))
        with audio_workspace() as work:
            report['scratch_workspace'] = str(work)
            sdk_root, include = work/'sdk', work/'include'
            shutil.copytree(role['sdk'], sdk_root)
            shutil.copytree(plan['selected_include'], include)
            probe, binary = work/'native47_probe.cpp', work/'restore-probe'
            shutil.copyfile(plan['probes']['direct']['path'], probe)
            argv = ['/usr/bin/clang++', '-std=c++17', '-O2', '-fno-fast-math', '-pthread', *plan['flags'],
                    '-DVOXSHIFT_DROPOUT42_TRACE=0', '-isystem', '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                    '-I'+str(sdk_root/'plugins/VoxShift/src'), '-I'+str(sdk_root/'framework'), '-I'+str(include), str(probe), '-o', str(binary)]
            child = run_case(argv, capture_output=True, text=True, timeout=60)
            report['compile'] = dict(argv=argv, returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
            child.check_returncode()
            for name in IDS:
                expected = actual[name]
                source = read_float32_stereo(prepared[name]['path'], RATE)
                controls = expected['metadata']['normalized_controls']
                metadata = work/(name+'.json')
                argv = [str(binary), '44100', '128', '-', str(metadata), *[format(float(np.float32(v)), '.9g') for v in controls], '110', '.00035']
                output = render_float32(argv, source, timeout=30)
                meta = json.loads(metadata.read_text())
                require(output.shape == source.shape and meta['rate'] == RATE and meta['block'] == BLOCK and meta['frames'] == len(source) and not meta['timed'], 'Direct transport metadata differs')
                require(np.asarray(meta['normalized_controls'], dtype='<f4').tobytes() == np.asarray(controls, dtype='<f4').tobytes(), 'Accepted controls differ')
                require(pcm_hash(output) == expected['complete_output_decoded_f32_sha256'], 'Regenerated audio differs from the auditioned actual SDK capture')
                destination = target/'sdk'/(name+'-drive0.wav')
                wavfile.write(destination, RATE, output)
                destination.chmod(0o600)
                require(sha256(destination) == expected['retained_raw_voice']['file']['sha256'], 'Restored SDK WAV bytes differ')
                report['cases'].append(dict(id=name+'/drive0', file=str(destination), sha256=sha256(destination), frames=len(output), decoded_f32_sha256=pcm_hash(output), prior_SDK_PCM_exact=True, prior_SDK_WAV_exact=True, metadata=meta))
        report['status'] = 'both_prior_SDK_outputs_restored_exactly'
    except BaseException as error:
        report.update(status='failed_stop_no_retry', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, core)
        report['scratch_removed'] = work is not None and not work.exists()
        # Keep prepared handoff inputs; incomplete SDK outputs cannot be auditioned.
        if report['status'] != 'both_prior_SDK_outputs_restored_exactly':
            shutil.rmtree(target/'sdk')
            report['incomplete_sdk_outputs_removed'] = not (target/'sdk').exists()
        write_json(args.report, report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'Use -I -B without -O')
    execute(args)
