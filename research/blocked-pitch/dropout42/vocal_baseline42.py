"""Deep House wet-path diagnostic on two existing Mac-local vocal recordings.

Actual SDK output, original48k recordings, fixed128 callbacks. This classifies
levels only; it establishes neither true pitch nor the cause of a live MPC gap.
Generic WAV, native transport, metrics, provenance and cleanup use DSP Lab.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import sys
import time

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
OWN = REPO/'evidence/blocked-pitch/dropout42'
BUILD = OWN/'baseline-native01/result.json'
OBSERVER = OWN/'observer48-native01/result.json'
VARIANTS = [dict(id='deep-house55', mix=55, drive=15, bypass=0),
            dict(id='deep-house100', mix=100, drive=15, bypass=0),
            dict(id='own-bypass', mix=55, drive=15, bypass=1),
            dict(id='wet100-drive0', mix=100, drive=0, bypass=0)]


def digest(array):
    return hashlib.sha256(np.ascontiguousarray(array, dtype='<f4').tobytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise ValueError('Use isolated -I -B tools')
    out = args.output.resolve()
    if not out.is_relative_to(OWN):
        raise ValueError('Use Dropout42 evidence child')
    out.mkdir(parents=True, exist_ok=False)
    built, observer = json.loads(BUILD.read_text()), json.loads(OBSERVER.read_text())
    library, probe = Path(built['artifacts']['library']['path']), Path(observer['probe']['path'])
    if sha256(library) != built['artifacts']['library']['sha256'] or sha256(probe) != observer['probe']['sha256']:
        raise ValueError('Actual bound SDK/probe artifact changed')
    files = sorted((REPO/'measurements/vocal-inputs').glob('vocal-?.wav'))
    if [p.name for p in files] != ['vocal-0.wav', 'vocal-1.wav']:
        raise ValueError('Exact two original recordings required')
    report = dict(schema='voxshift-dropout42-vocal-sdk-baseline-v2', status='started',
        started_unix=time.time(), recipe_sha256=sha256(__file__),
        build_receipt_sha256=sha256(BUILD), observer_receipt_sha256=sha256(OBSERVER),
        rate=48000, block=128, source_policy='Original48kHzfloat32stereo; no resampling, normalization or fitting',
        input_identities={p.name:dict(sha256=sha256(p),bytes=p.stat().st_size) for p in files},
        level_policy=dict(window_frames=480, active_input_dbfs=-45,
            severe_attenuation_output_over_input_db=-18, classification_only=True),
        variants=VARIANTS, cases=[], private_audio_stays_on_Mac=True,
        timing_scored=False, actual_MPC_44100_acceptance=False, generated_audio_retained=False)
    write_json(out/'plan.json', report)
    try:
        for file in files:
            source = read_float32_stereo(file, sample_rate=48000)
            input_levels = np.array([rms(source[i:i+480], dtype=np.float64) for i in range(0,len(source),480)])
            for variant in VARIANTS:
                row = dict(input=file.name, input_pcm_sha256=digest(source), variant=variant['id'], status='started')
                report['cases'].append(row)
                write_json(out/'result.json', report)
                with audio_workspace() as scratch:
                    metadata = scratch/'metadata.json'
                    command = [probe, library, '48000', '128', metadata, '-12', '-3', '0',
                        str(variant['drive']), '0', str(variant['mix']), str(variant['bypass']), '0', '-3']
                    row['argv'] = [str(arg) for arg in command]
                    rendered = render_float32(command, source, timeout=90)
                    meta = json.loads(metadata.read_text())
                    if rendered.shape != source.shape or not np.isfinite(rendered).all() or meta['latency_samples'] != 0:
                        raise ValueError('SDK output shape/finite/zero-queue contract failed')
                    levels = np.array([rms(rendered[i:i+480], dtype=np.float64) for i in range(0,len(source),480)])
                    active = input_levels > 10**(-45/20)
                    relative = 20*np.log10(np.maximum(levels,1e-30)/np.maximum(input_levels,1e-30))
                    severe = active & (relative < -18)
                    current = longest = 0
                    for value in severe:
                        current = current+1 if value else 0
                        longest = max(longest, current)
                    target = out/(file.stem+'-'+variant['id']+'.metadata.json.gz')
                    target.write_bytes(gzip.compress(json.dumps(meta, separators=(',',':')).encode(), mtime=0))
                    row.update(status='complete', frames=len(source), output_pcm_sha256=digest(rendered),
                        peak=float(np.max(np.abs(rendered))), rms=float(rms(rendered,dtype=np.float64)),
                        all_level_windows=len(levels), active_input_windows=int(active.sum()),
                        severe_attenuation_windows=int(severe.sum()), max_consecutive_severe_windows=longest,
                        relative_level_db_min_active=float(relative[active].min()) if active.any() else None,
                        relative_level_db_p01_active=float(np.percentile(relative[active],1)) if active.any() else None,
                        all_positive_zero_frames=int(np.all(rendered.view(np.uint32)==0,axis=1).sum()),
                        accepted_controls=meta['normalized_controls'],
                        metadata=dict(path=str(target),sha256=sha256(target)))
                row['owned_audio_workspace_removed'] = not scratch.exists()
                write_json(out/'result.json', report)
        if len(report['cases']) != 8:
            raise ValueError('Incomplete declared vocal grid')
        report['status'] = 'eight_actual_sdk_vocal_baselines_complete'
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        report['ended_unix'] = time.time()
        write_json(out/'result.json', report)
    print(json.dumps(dict(status=report['status'],cases=[{k:r.get(k) for k in
        ('input','variant','severe_attenuation_windows','relative_level_db_min_active')} for r in report['cases']]),indent=2))


if __name__ == '__main__':
    main()
