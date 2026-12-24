"""Opt-in exact settled-bypass regression on frozen actual engine sources.

Run with the pinned DSP Lab interpreter and explicit before/fixed source roots::

  python tests/rolling100_036_exact_bypass.py --before BEFORE --fixed FIXED --output NEW

The existing Agent033 adapter and lifecycle allocation interceptor are reused.
Fixtures, static controls, exact assertions and failure retention are VoxShift
policy; DSP Lab owns transport, input primitives, scratch and provenance.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

import numpy as np
from dsp_lab.cpp import get_include
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[1]
PIN = 'efad9cf9ab572b5a75f5a61f5e653a7e1c720c61'
RATES = [8000, 44100, 48000, 96000, 192000]
CONTROL_SETS = [
    dict(pitch=7., formant=-5., drive=0., mix=.17, gain=.25, bypass=True, mode=0, link=False),
    dict(pitch=7., formant=-5., drive=.65, mix=.83, gain=1.6, bypass=True, mode=1, link=False),
    dict(pitch=7., formant=-5., drive=1., mix=1., gain=4., bypass=True, mode=2, link=True),
]
POLICY = dict(
    schema='voxshift-agent036-exact-bypass-policy-v1',
    objective='Exact sanitized dry at reset-settled bypass=1, including small samples following loud/filter/model state; retain continuous transition and shadow-state advancement.',
    pin=PIN, rates_hz=RATES, controls=CONTROL_SETS,
    strict_fixtures='Unchanged Agent033 asymmetric/stress recipes and Float32 bytes; all frames retained including startup/tails.',
    exact='Numeric Float equality (either signed zero accepted) to finite input clamped independently to +/-8; no gain, delay, polarity fit, normalization or output clamp.',
    negative_control='Before header must fail each two-frame subnormal and quiet witness; one-frame versions must pass before and fixed.',
    allocation='Existing scalar/array/aligned C++ new/delete interceptor around every tick and cold/hot reset, with one forced positive control; no direct-C/lock/deadline claim.',
    preservation='Frozen before/fixed default lifecycle neutral/dry/static/automation: bit-identical full output and observation trace at 48k. Static control metadata (excluding output) must remain identical for every strict capture.',
    qualification='Actual engine sample-tick functional regression only; no host/device/listening/CPU claim.',
)


def digest(audio):
    import hashlib
    return hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', type=Path, required=True)
    parser.add_argument('--fixed', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    package = toolchain()
    if package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Use the immutable published efad DSP Lab environment')
    folder = options.output.resolve()
    folder.mkdir(parents=True, exist_ok=False)
    versions = dict(before=options.before.resolve(), fixed=options.fixed.resolve())
    spec = importlib.util.spec_from_file_location('agent033_frozen', versions['before'] / 'tests/rolling100_033_control_properties.py')
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    fixtures = {rate: original.fixtures(rate) for rate in RATES}
    minsub = np.nextafter(np.float32(0), np.float32(1))
    tiny = dict(subnormal=np.array([[minsub, -minsub]], dtype=np.float32),
                quiet=np.array([[1.e-20, -3.e-25]], dtype=np.float32))
    witnesses = {f'one-{name}': audio for name, audio in tiny.items()}
    witnesses.update({f'two-{name}': np.concatenate((np.array([[.25, -.125]], np.float32), audio)) for name, audio in tiny.items()})
    sanitation = np.array([[.25, -.125], [np.finfo(np.float32).max, -np.finfo(np.float32).max],
                           [8.5, -9.], [1.e20, -1.e20], [-8., 8.], [minsub, -minsub],
                           [1.e-20, -3.e-25], [0., -0.]], dtype=np.float32)
    flags = ['-std=c++17', '-O2', '-fvisibility=hidden', '-fvisibility-inlines-hidden', '-ffunction-sections', '-fdata-sections']
    if platform.system() == 'Darwin':
        sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
        flags += ['-isystem', str(sdk / 'usr/include/c++/v1')]
    compiler = os.environ.get('CXX', 'c++')
    include = get_include()
    source_hashes = {}
    for version, source in versions.items():
        paths = [*sorted((source / 'plugins/VoxShift/src').glob('*.h')),
                 *(source / 'tests' / name for name in ('realtime_lifecycle_probe.cpp', 'rolling100_033_control_probe.cpp', 'rolling100_033_control_properties.py'))]
        source_hashes[version] = {str(p.relative_to(source)): sha256(p) for p in paths}
    shared_hashes = {str(p.relative_to(include)): sha256(p) for p in sorted(include.rglob('*.hpp'))}
    write_json(folder / 'policy.json', POLICY)
    shutil.copyfile(__file__, folder / Path(__file__).name)
    freeze = dict(schema='voxshift-agent036-freeze-v1', policy=POLICY, dsp_lab=package,
                  sources=source_hashes, versions={k: str(v) for k, v in versions.items()},
                  shared_headers=shared_hashes, include=str(include), compiler=compiler, flags=flags,
                  compiler_version=subprocess.check_output([compiler, '--version'], text=True),
                  driver_sha256=sha256(Path(__file__)),
                  fixture_hashes={str(rate): {name: digest(value[0]) for name, value in rows.items()} for rate, rows in fixtures.items()},
                  witness_hashes={name: digest(audio) for name, audio in witnesses.items()}, sanitation_sha256=digest(sanitation),
                  note='Written before compilation or captures; frozen before/fixed sources are used even if the live integration header later changes.')
    write_json(folder / 'freeze.json', freeze)
    report = dict(schema='voxshift-agent036-report-v1', status='running', freeze_sha256=sha256(folder / 'freeze.json'),
                  builds=[], captures=[], checks=[], failures=[])

    def save():
        write_json(folder / 'summary.json', report)

    def check(name, passed, **details):
        row = dict(name=name, passed=bool(passed), **details)
        report['checks'].append(row)
        if not passed:
            report['failures'].append(row)
        save()

    def compile_probe(version, adapter, forced=False):
        source = versions[version]
        binary = folder / f'{version}-{adapter}'
        if forced:
            binary = binary.with_name(binary.name + '-forced')
        filename = 'rolling100_033_control_probe.cpp' if adapter == 'controls' else 'realtime_lifecycle_probe.cpp'
        command = [compiler, *flags, '-DVOXSHIFT_LIFECYCLE_FORCE_ALLOCATION=' + str(int(forced)),
                   '-I' + str(source / 'plugins/VoxShift/src'), '-I' + str(include), str(source / 'tests' / filename), '-o', str(binary)]
        build = subprocess.run(command, capture_output=True, text=True, timeout=120)
        report['builds'].append(dict(command=command, returncode=build.returncode, stdout=build.stdout,
                                     stderr=build.stderr, sha256=sha256(binary) if binary.exists() else None))
        save()
        build.check_returncode()
        return binary

    with audio_workspace() as workspace:
        scratch = Path(workspace)
        binaries = {version: compile_probe(version, 'controls') for version in versions}
        forced_binary = compile_probe('fixed', 'controls', True)
        lifecycle = {version: compile_probe(version, 'lifecycle') for version in versions}

        def capture(version, rate, name, source, controls, forced=False):
            case = f'case-{len(report["captures"]):03d}'
            meta_path = scratch / (case + '.json')
            accepted = {k: float(np.float32(v)) if k in ('pitch', 'formant', 'drive', 'mix', 'gain') else v for k, v in controls.items()}
            block = [1, 37, 128, 511][len(report['captures']) % 4]
            binary = forced_binary if forced else binaries[version]
            command = [binary, rate, *(accepted[k] for k in ('pitch', 'formant', 'drive', 'mix', 'gain')),
                       int(accepted['bypass']), accepted['mode'], int(accepted['link']), block, meta_path, 1]
            output = render_float32(command, source)
            metadata = json.loads(meta_path.read_text())
            row = dict(id=case, version=version, fixture=name, rate=rate, input_sha256=digest(source), output_sha256=digest(output), metadata=metadata)
            report['captures'].append(row)
            fields = ('tick_cpp_allocations', 'tick_cpp_deallocations', 'reset_cpp_allocations', 'reset_cpp_deallocations')
            check(case + '-allocation-control' if forced else case + '-clean',
                  (all(metadata[key] > 0 for key in fields) if forced else all(metadata[key] == 0 for key in fields))
                  and metadata['latency_samples'] == 0 and metadata['nonfinite_output_frames'] == 0, case=case)
            return output, row

        def exact(name, output, row, expected, expected_result=True):
            passed = np.array_equal(output, expected)
            details = dict(case=row['id'], exact_numeric_float=passed,
                           max_absolute_error=float(np.max(np.abs(output.astype(np.float64) - expected.astype(np.float64)))))
            if len(output) <= 8:
                details.update(source_float_hex=[[float(v).hex() for v in frame] for frame in expected],
                               output_float_hex=[[float(v).hex() for v in frame] for frame in output])
            if not passed:
                frame, channel = (int(v) for v in np.argwhere(output != expected)[0])
                details.update(first_frame=frame, first_channel=channel,
                               actual_hex=float(output[frame, channel]).hex(), expected_hex=float(expected[frame, channel]).hex())
                witness = folder / (name + '.json')
                write_json(witness, dict(**details, capture=row, source_prefix_float_hex=[[float(v).hex() for v in x] for x in expected[max(0, frame - 3):frame + 1]],
                                         note='For the long stress fixture this bounded excerpt is not its full causal prefix; the frozen original Agent033 witness retains the original causal prefix.'))
            check(name, passed == expected_result, expected_exact=expected_result, **details)

        # Positive and negative controls include the original frame-zero witness.
        for rate in RATES:
            for name, source in witnesses.items():
                for version in versions:
                    output, row = capture(version, rate, name, source, CONTROL_SETS[1])
                    exact(f'{version}-{rate}-{name}', output, row, source,
                          expected_result=version == 'fixed' or name.startswith('one-'))

        # Revisit precisely the three old stress failures per rate and their
        # ordinary passing controls; preserve every scalar old failure.
        for rate in RATES:
            for name in ('asymmetric', 'stress'):
                source = fixtures[rate][name][0]
                expected = np.clip(source.astype(np.float64), -8., 8.).astype(np.float32)
                for index, controls in enumerate(CONTROL_SETS):
                    rows = {}
                    for version in versions:
                        output, row = capture(version, rate, name, source, controls)
                        rows[version] = row
                        exact(f'{version}-{rate}-{name}-controls{index}', output, row, expected,
                              expected_result=version == 'fixed' or name == 'asymmetric')
                    a, b = [dict(rows[version]['metadata']) for version in versions]
                    # Callback partition is intentionally varied independently.
                    a.pop('block'); b.pop('block')
                    check(f'{rate}-{name}-controls{index}-shadow-diagnostics', a == b)

            output, row = capture('fixed', rate, 'sanitation', sanitation, CONTROL_SETS[1])
            exact(f'fixed-{rate}-sanitation', output, row, np.clip(sanitation.astype(np.float64), -8., 8.).astype(np.float32))

        capture('fixed', 48000, 'allocation-positive-control', witnesses['two-subnormal'], CONTROL_SETS[1], forced=True)

        # Existing lifecycle scenarios cover default signal flow and a smooth
        # bypass transition. The branch is never reached in the transition.
        source = fixtures[48000]['asymmetric'][0]
        for scenario in ('neutral', 'dry', 'static', 'automation'):
            outputs, traces, rows = {}, {}, {}
            for version in versions:
                case = f'case-{len(report["captures"]):03d}'
                meta_path = scratch / (case + '.json')
                outputs[version] = render_float32([lifecycle[version], scenario, 48000, 37, 0, meta_path, '-'], source)
                traces[version] = Path(str(meta_path) + '.trace.f64').read_bytes()
                rows[version] = json.loads(meta_path.read_text())
                report['captures'].append(dict(id=case, version=version, fixture='default-' + scenario, rate=48000,
                                               input_sha256=digest(source), output_sha256=digest(outputs[version]), metadata=rows[version],
                                               observation_trace_sha256=sha256(Path(str(meta_path) + '.trace.f64'))))
                check(case + '-clean', rows[version]['latency_samples'] == 0 and all(rows[version][key] == 0 for key in (
                    'tick_cpp_allocations', 'tick_cpp_deallocations', 'reset_cpp_allocations', 'reset_cpp_deallocations',
                    'nonfinite_output_frames', 'nonfinite_observation_values', 'maximum_future_read_attempts',
                    'maximum_stale_read_attempts', 'maximum_filter_failures', 'maximum_model_failures')))
            check('default-' + scenario + '-preserved', outputs['before'].tobytes() == outputs['fixed'].tobytes()
                  and traces['before'] == traces['fixed'] and rows['before'] == rows['fixed'])

    unchanged = all(sha256(versions[version] / path) == value for version, rows in source_hashes.items() for path, value in rows.items())
    unchanged = unchanged and shared_hashes == {str(p.relative_to(include)): sha256(p) for p in sorted(include.rglob('*.hpp'))}
    check('frozen-sources-and-shared-headers-unchanged', unchanged)
    report['status'] = 'passed' if not report['failures'] else 'failed'
    save()
    print(json.dumps(dict(status=report['status'], captures=len(report['captures']), checks=len(report['checks']),
                          failures=len(report['failures']), report=str(folder / 'summary.json'))), flush=True)
    return int(bool(report['failures']))


if __name__ == '__main__':
    raise SystemExit(main())
