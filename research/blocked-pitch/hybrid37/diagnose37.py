"""Causal source-time diagnostic after Hybrid37's retained quality failure.

Same inherited case7 and controls; compare synchronous output to the same-sample
YIN oracle, then score actual asynchronous output separately with unchanged
calibrated observers. No timing, fitting, private audio or hardware actions.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import subprocess
import time

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo, normal_noise, log_sweep
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
PLAN = Path(__file__).with_name('plan.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    tools = toolchain()
    assert tools['source_commit'] == '8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec'
    plan = json.loads(PLAN.read_text())
    first = plan['unchanged_quality']['full_original20']
    source = REPO / first['generators']['path']
    adapter = REPO / first['observers']['path']
    assert sha256(source) == first['generators']['sha256'] and sha256(adapter) == first['observers']['sha256']
    spec = importlib.util.spec_from_file_location('hybrid37_diagnostic_policy', adapter)
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    generator = q.functions(source, ('source', 'cases'), dict(np=np, RATE=44100, FRAMES=293120,
        time_axis=time_axis, tone=tone, stereo=stereo, normal_noise=normal_noise, log_sweep=log_sweep))
    case = generator['cases']()[6]
    audio = generator['source'](case)
    audio_hash = hashlib.sha256(audio.tobytes()).hexdigest()
    assert case['id'] == 'rich-110.5-p-12' and audio_hash == first['cases'][6]['generated_synthetic_sha256']
    flags = json.loads((REPO / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json').read_text())['roles']['zero-final']['flags']
    probe = REPO / 'tests/hybrid_engine_probe.cpp'
    record = dict(schema='voxshift-hybrid37-source-time-diagnostic-v1', status='prepared_before_outputs',
        scope='Causal Mac complete-engine experiment, not a full cohort or CPU admission', started_unix=time.time(),
        driver_sha256=sha256(__file__), plan_sha256=sha256(PLAN), case=case, tools=tools,
        input_sha256=audio_hash, frames=len(audio), rate=44100, block=128, startup_excluded=0,
        policy=dict(oracle_must_match_complete_sync_pcm=True, async_score='unchanged inherited numeric/spectral gate',
                    offset=0, fit='none', scheduling='only async is paced; oracle is same-source-sample test only'),
        probe_sha256=sha256(probe), source_headers={p.name: sha256(p) for p in sorted((REPO / 'plugins/VoxShift/src').glob('*.h'))},
        shared_headers={p.name: sha256(p) for p in sorted((get_include() / 'dsp_lab').glob('*.hpp'))}, builds={}, captures=[])
    write_json(out / 'plan.json', record)
    scratch = None
    try:
        with audio_workspace() as scratch:
            record['workspace'] = str(scratch)
            observer = q.Quality(scratch / 'quality', 44100, q.source_binding())
            record['calibration_pass'] = observer.calibration['pass']
            assert record['calibration_pass']
            bins = {}
            for mode in ('sync', 'hybrid'):
                binary = scratch / ('engine-' + mode)
                mode_flags = ['-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=' + str(int(mode == 'hybrid'))]
                if mode == 'hybrid':
                    mode_flags.append('-DVOXSHIFT_HYBRID_TEST_ACCESS=1')
                command = ['/private/tmp/dsp-lab-magnitude25-tools/c++', '-std=c++17', '-O2', '-fno-fast-math', *flags, *mode_flags,
                           '-I' + str(REPO / 'plugins/VoxShift/src'), '-I' + str(REPO / 'framework'), '-I' + str(get_include()), str(probe), '-o', str(binary)]
                built = subprocess.run(command, capture_output=True, text=True, timeout=120)
                record['builds'][mode] = dict(argv=command, returncode=built.returncode, stdout=built.stdout, stderr=built.stderr)
                write_json(out / 'result.json', record)
                built.check_returncode()
                record['builds'][mode]['sha256'] = sha256(binary)
                bins[mode] = binary
            write_json(out / 'execution-binding.json', record)
            baseline = None
            for role, mode, scenario in (('sync', 'sync', 'fixed'), ('same-sample-oracle', 'hybrid', 'fixed-oracle'), ('async-partial-flush', 'hybrid', 'fixed-paced')):
                metadata = scratch / (role + '.json')
                argv = [str(bins[mode]), '44100', '128', scenario, str(metadata), '-', '-12', '12', '0', '0', '1', '1', '0', '0']
                rendered = render_float32(argv, audio, timeout=120)
                meta = json.loads(metadata.read_text())
                row = dict(role=role, argv=argv, metadata=meta, output_sha256=hashlib.sha256(rendered.tobytes()).hexdigest())
                record['captures'].append(row)
                if baseline is None:
                    baseline = rendered
                    observer.accept(case, 'reference', audio, baseline, dict(normalized_controls=argv[-8:]))
                    record['reference_context_frozen_before_other_output_sha256'] = sha256(scratch / 'quality' / (case['id'] + '-reference-context.json'))
                elif role == 'same-sample-oracle':
                    row['complete_pcm_bytes_exact'] = baseline.tobytes() == rendered.tobytes()
                    row['stems_checksum_agreement'] = meta['stems_checksum_fnv64'] == record['captures'][0]['metadata']['stems_checksum_fnv64']
                    row['observer_checksum_agreement'] = meta['observation_checksum_fnv64'] == record['captures'][0]['metadata']['observation_checksum_fnv64']
                    assert row['complete_pcm_bytes_exact'], 'Same-source-sample resolver/engine mismatch; stop before async'
                else:
                    assert meta['replay_passed'], 'Own async replay failed'
                    observer.accept(case, 'candidate', audio, rendered, dict(normalized_controls=argv[-8:]))
                    report = json.loads((scratch / 'quality' / (case['id'] + '-quality.json')).read_text())
                    write_json(out / 'async-quality.json', report)
                    row.update(numeric_pass=report['numeric']['pass'], spectral_pass=report['spectral']['pass'])
                write_json(out / 'result.json', record)
                print(role + ' captured', flush=True)
            record['status'] = 'diagnostic_complete_no_promotion'
            record['async_required_quality_pass'] = bool(record['captures'][-1].get('numeric_pass') and record['captures'][-1].get('spectral_pass'))
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=scratch is not None and not scratch.exists())
        write_json(out / 'result.json', record)


if __name__ == '__main__':
    main()
