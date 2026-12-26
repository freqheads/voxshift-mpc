"""VoxShift Hybrid37 local complete-engine smoke and frozen quality adapter.

DSP Lab owns transport, workspaces, metrics and provenance. This recipe owns
the VoxShift fixture/control composition and acceptance; it does not time,
install, restart, fetch media or change the default renderer.
"""
from pathlib import Path
import argparse
import hashlib
import gzip
import importlib.util
import json
import subprocess
import shutil
import tarfile
import time

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo, normal_noise, log_sweep
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
PLAN = Path(__file__).with_name('plan.json')
BASELINE = 'bdb7539be2e2533b2cc57caa3fabbea9b0f0ee73'
PIN = '8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec'


def digest(audio):
    return hashlib.sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def load(path):
    spec = importlib.util.spec_from_file_location('hybrid37_frozen_policy', path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', default='/private/tmp/dsp-lab-magnitude25-tools/c++')
    parser.add_argument('--quality', action='store_true', help='Run unchanged original20; stop at first required failure')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    plan = json.loads(PLAN.read_text())
    tools = toolchain()
    assert tools.get('source_commit') == PIN, tools
    inherited = REPO / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json'
    flags = json.loads(inherited.read_text())['roles']['zero-final']['flags']
    assert len(flags) == 28
    inherited_quality = plan['unchanged_quality']
    for item in (inherited_quality['full_original20']['generators'], inherited_quality['full_original20']['observers'],
                 inherited_quality['safe_unfitted_arithmetic_policy']['identity']):
        assert sha256(REPO / item['path']) == item['sha256'], item
    quality_module = load(REPO / inherited_quality['full_original20']['observers']['path'])
    original_plan = json.loads((REPO / inherited_quality['full_original20']['plan']['path']).read_text())
    assert quality_module.source_binding() == original_plan['quality_source_binding']
    assert json.loads(quality_module.POLICY.read_text()) == inherited_quality['safe_unfitted_arithmetic_policy']['policy']
    probe = REPO / 'tests/hybrid_engine_probe.cpp'
    record = dict(schema='voxshift-hybrid37-local-complete-engine-v1', status='preflight',
                  plan_sha256=sha256(PLAN), driver_sha256=sha256(__file__), tools=tools,
                  started_unix=time.time(), builds={}, cases=[],
                  scope='Mac native complete engine, all startup samples; no callback CPU/device/listening/default admission',
                  policy=dict(offset=0, fit='none', paced_async=True, exact_sync_default=True,
                              exact_own_async_replay=True, quality='inherited original20 unchanged; stop at first required failure'))
    write_json(out / 'result.json', record)
    scratch = None
    try:
        with audio_workspace() as scratch:
            record['workspace'] = str(scratch)
            # Git supplies the immutable source export. No checkout/index change.
            archive = scratch / 'baseline.tar'
            with archive.open('wb') as stream:
                subprocess.run(['git', '-C', str(REPO), 'archive', BASELINE, '--', 'plugins/VoxShift/src'], stdout=stream, check=True)
            reference_root = scratch / 'reference'
            reference_root.mkdir()
            with tarfile.open(archive) as source:
                source.extractall(reference_root, filter='data')
            includes = dict(old=reference_root / 'plugins/VoxShift/src', sync=REPO / 'plugins/VoxShift/src', hybrid=REPO / 'plugins/VoxShift/src')
            bins = {}
            record['source'] = {role: {p.name: sha256(p) for p in sorted(root.glob('*.h'))} for role, root in includes.items()}
            record['probe_sha256'] = sha256(probe)
            record['shared_headers'] = {str(p.relative_to(get_include())): sha256(p) for p in sorted(get_include().rglob('*.hpp'))}
            # Freeze actual source/compiler/include policy before any output.
            record['compiler_version'] = subprocess.check_output([args.compiler, '--version'], text=True)
            write_json(out / 'result.json', record)
            for role, include in includes.items():
                binary = scratch / ('engine-' + role)
                extra = ['-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=1', '-DVOXSHIFT_HYBRID_TEST_ACCESS=1'] if role == 'hybrid' else ['-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0']
                argv = [args.compiler, '-std=c++17', '-O2', '-fno-fast-math', *flags, *extra,
                        '-I' + str(include), '-I' + str(REPO / 'framework'), '-I' + str(get_include()), str(probe), '-o', str(binary)]
                built = subprocess.run(argv, capture_output=True, text=True, timeout=120)
                record['builds'][role] = dict(argv=argv, returncode=built.returncode, stdout=built.stdout, stderr=built.stderr)
                write_json(out / 'result.json', record)
                built.check_returncode()
                record['builds'][role]['binary_sha256'] = sha256(binary)
                bins[role] = binary

            def capture(role, audio, name, scenario='fixed', rate=44100, block=128, controls=(12, -12, 0, 0, 1, 1, 0, 0)):
                metadata = scratch / (name + '-' + role + '.json')
                selected = scenario + '-paced' if role == 'hybrid' else scenario
                argv = [str(bins[role]), str(rate), str(block), selected, str(metadata), '-', *map(str, controls)]
                rendered = render_float32(argv, audio, timeout=120)
                meta = json.loads(metadata.read_text())
                assert len(rendered) == len(audio) and np.isfinite(rendered).all()
                assert meta['latency_samples'] == 0
                if role == 'hybrid':
                    assert meta['replay_performed'] and meta['replay_passed'], meta
                receipt = dict(role=role, argv=argv, metadata=meta, input_sha256=digest(audio), output_sha256=digest(rendered))
                if role == 'hybrid':
                    trace = Path(str(metadata) + '.deliveries.jsonl')
                    assert meta['delivery_transcript_exported'] and trace.is_file()
                    with trace.open() as stream:
                        rows = [json.loads(line) for line in stream]
                    assert len(rows) == meta['transcript_events'] + 1
                    target = out / (name + '-deliveries.jsonl.gz')
                    with trace.open('rb') as original, target.open('wb') as compressed:
                        with gzip.GzipFile(fileobj=compressed, mode='wb', filename='', mtime=0) as zipped:
                            shutil.copyfileobj(original, zipped)
                    assert hashlib.sha256(gzip.decompress(target.read_bytes())).hexdigest() == sha256(trace)
                    receipt['delivery_transcript'] = dict(path=str(target), gzip_sha256=sha256(target),
                        exact_uncompressed_sha256=sha256(trace), uncompressed_bytes=trace.stat().st_size,
                        response_rows=len(rows) - 1, schema=rows[0].get('schema'),
                        bindings='Same capture input/output hashes and actual binary/source/header/compiler recipes in this execution manifest')
                return rendered, receipt

            rate = 44100
            frames = int(.7 * rate)
            t = time_axis(rate, frames)
            source = stereo(tone(t, 220., .13) + tone(t, 440., .045), .091 * np.sin(2. * np.pi * 220. * t + .7)).astype('<f4')
            # Prospective primary smoke is a subset of the frozen lifecycle
            # cases, not a substitute for every remaining functional case.
            smoke = ['fixed', 'neutral', 'dry', 'bypass', 'automation', 'reset', 'nonfinite', 'reprepare', 'suspend-restart']
            record['declared_smoke'] = smoke
            record['smoke_source_sha256'] = digest(source)
            record['quality_source_binding'] = quality_module.source_binding()
            write_json(out / 'execution-binding.json', record)
            write_json(out / 'result.json', record)
            for scenario in smoke:
                row = dict(case='smoke-' + scenario, captures=[])
                old, old_receipt = capture('old', source, scenario, scenario)
                sync, sync_receipt = capture('sync', source, scenario, scenario)
                row['captures'] += [old_receipt, sync_receipt]
                row['default_complete_pcm_exact'] = old.tobytes() == sync.tobytes()
                row['default_stems_and_observer_checksum_agreement'] = all(old_receipt['metadata'][key] == sync_receipt['metadata'][key] for key in
                    ('stems_checksum_fnv64', 'observation_checksum_fnv64'))
                record['cases'].append(row)
                assert row['default_complete_pcm_exact'] and row['default_stems_and_observer_checksum_agreement']
                hybrid, receipt = capture('hybrid', source, scenario, scenario)
                row['captures'].append(receipt)
                row['status'] = 'complete_own_replay_passed_baseline_quality_separate'
                write_json(out / 'result.json', record)
                print(row['case'] + ' exact-default+own-replay pass', flush=True)
                del old, sync, hybrid

            if args.quality:
                q = quality_module
                generators = q.functions(REPO / 'research/blocked-pitch/qualification34/capture/compare_blocked34.py',
                    ('source', 'cases'), dict(np=np, RATE=rate, FRAMES=293120,
                    time_axis=time_axis, tone=tone, stereo=stereo, normal_noise=normal_noise, log_sweep=log_sweep))
                observer = q.Quality(scratch / 'quality', rate, q.source_binding())
                record['calibration_pass'] = observer.calibration['pass']
                record['original20_statuses'] = [dict(case=c['id'], status='not_run') for c in generators['cases']()]
                assert observer.calibration['pass']
                for i, case in enumerate(generators['cases']()):
                    audio = generators['source'](case)
                    assert digest(audio) == plan['unchanged_quality']['full_original20']['cases'][i]['generated_synthetic_sha256']
                    control = (case['pitch'], case['formant'], case['mode'], case['drive'] * .01,
                               case['mix'] * .01, 10. ** (case['output'] / 20.), case['link'], case['bypass'])
                    baseline, br = capture('sync', audio, case['id'], controls=control)
                    observer.accept(case, 'reference', audio, baseline, dict(actual_role='sync', normalized_controls=control))
                    context = scratch / 'quality' / (case['id'] + '-reference-context.json')
                    context_hash = sha256(context)
                    candidate, cr = capture('hybrid', audio, case['id'], controls=control)
                    observer.accept(case, 'candidate', audio, candidate, dict(actual_role='hybrid', normalized_controls=control))
                    report = json.loads((scratch / 'quality' / (case['id'] + '-quality.json')).read_text())
                    status = record['original20_statuses'][i]
                    status.update(status='passed' if report['pass'] else 'required_quality_failure', captures=[br, cr],
                        numeric_pass=report['numeric']['pass'], spectral_pass=report['spectral']['pass'],
                        reference_context_sha256=context_hash, reference_context_before_candidate=True,
                        failures=report['numeric']['failures'] + report['spectral']['failures'])
                    # Small scalar witness; dense arrays and full PCM are disposable.
                    write_json(out / (case['id'] + '-quality.json'), report)
                    write_json(out / 'result.json', record)
                    print(case['id'] + ' ' + status['status'], flush=True)
                    del audio, baseline, candidate
                    if not report['pass']:
                        break
            statuses = record.get('original20_statuses', [])
            record['all20_numeric_spectral_pass'] = bool(len(statuses) == 20 and all(row['status'] == 'passed' for row in statuses))
            record['status'] = ('required_quality_failure' if any(row['status'] == 'required_quality_failure' for row in statuses)
                                else 'local_smoke_completed_full_quality_separate')
            record['full_plugin_performance_qualified'] = False
            record['production_promotion_qualified'] = False
    except BaseException as error:
        record.update(status='failed_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=scratch is not None and not scratch.exists())
        write_json(out / 'result.json', record)
    return 23 if record['status'] == 'required_quality_failure' else 0


if __name__ == '__main__':
    raise SystemExit(main())
