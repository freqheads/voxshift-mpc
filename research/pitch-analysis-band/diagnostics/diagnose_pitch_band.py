#!/usr/bin/env python3
"""Untimed routing/work diagnostic; run only after root closes timing quiet."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess

from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, default=HERE.parent/'device-plan.json')
    parser.add_argument('--case', action='append', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--quiet-window-closed', action='store_true', required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    if (plan['rate'], plan['block'], plan['warmup'], plan['iterations']) != (44100,128,242,2048):
        raise ValueError('Expected the unchanged44100/128 frozen callback cohort')
    adapter_path = Path(plan['adapter']['path'])
    if sha256(adapter_path) != plan['adapter']['sha256']:
        raise ValueError('Frozen diagnostic recipe adapter changed')
    spec = importlib.util.spec_from_file_location('frozen_pitch_band_diagnostic_recipe', adapter_path)
    adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(adapter)
    build_path = Path(plan['build_receipt']['path'])
    if sha256(build_path) != plan['build_receipt']['sha256']:
        raise ValueError('Frozen build receipt changed')
    build = json.loads(build_path.read_text())
    package = toolchain()
    if package.get('source_commit') != adapter.PIN or package.get('editable_install'):
        raise ValueError('Use the same immutable dev17 interpreter')
    for name, digest in build['shared_headers'].items():
        if sha256(get_include()/'dsp_lab'/name) != digest:
            raise ValueError('Frozen shared header changed: '+name)
    includes = {}
    for label in ('reference', 'candidate'):
        row = build['projects'][label]
        headers = Path(row['path'])/'src'
        actual = {p.name: sha256(p) for p in headers.iterdir() if p.is_file()}
        if actual != row['source_headers']:
            raise ValueError('Frozen source headers changed: '+label)
        includes[label] = [headers, get_include()]
    flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic']
    flags += ['-D'+value for value in build['definitions']]
    if platform.system() == 'Darwin':
        sdk = Path(subprocess.check_output(['xcrun', '--show-sdk-path'], text=True).strip())
        flags += ['-isystem', str(sdk/'usr/include/c++/v1')]
    cases = {row['id']: row for row in plan['cases']}
    if len(set(args.case)) != len(args.case) or any(name not in cases for name in args.case):
        raise ValueError('Select unique exact frozen case IDs')
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='voxshift-pitch-band-routing-diagnostic-v1', timed=False,
                  diagnostic_source_sha256=sha256(HERE/'pitch_band_diagnostic.cpp'),
                  diagnostic_runner_sha256=sha256(Path(__file__)),
                  frozen_plan_sha256=sha256(args.plan), frozen_build_sha256=sha256(build_path),
                  package=package, machine=platform.machine(), flags=flags, cases=[],
                  limits=['Untimed bare RealtimeEngine, no SDK/meter/normalized-Float-control mapping.',
                          'Physical controls are the frozen case values. Bare Output0dB gives exact unity gain.',
                          'Route/estimator/model counts may explain changed work, but cannot attribute an ARM wall outlier by themselves.',
                          'Native counts are platform-specific; no MPC or installed-app underrun claim.',
                          'The true fixture F0 remains the frozen case hz; estimated evidence is reported separately.',
                          'Full output digest covers all warmup and measured stereo float32 samples; no normalization or fitting.'])
    write_json(out/'summary.json', report)
    for name in args.case:
        case = cases[name]
        source = adapter.source(case)
        raw = source.astype('<f4').tobytes()
        if hashlib.sha256(raw).hexdigest() != case['generated_synthetic_sha256']:
            raise ValueError('Frozen generated fixture bytes changed')
        with audio_workspace() as scratch:
            fixture = Path(scratch)/'generated.f32'; fixture.write_bytes(raw)
            arguments = [str(fixture), str(adapter.WARMUP*adapter.BLOCK)]
            arguments += [str(case[key]) for key in ('pitch','formant','drive','mode','mix','bypass','link','output')]
            comparison = compare_programs(HERE/'pitch_band_diagnostic.cpp', includes['reference'], includes['candidate'],
                                          compiler=os.environ.get('CXX','c++'), flags=flags,
                                          arguments=arguments, timeout=180)
        rows = []
        for variant in comparison['variants']:
            observation = json.loads(variant['stderr'])
            rows.append(dict(label=variant['variant'], output_sha256=variant['sha256'],
                             output_bytes=variant['bytes'], observation=observation,
                             build_argv=variant['build_argv'], binary_sha256=variant['binary_sha256'],
                             build_diagnostics=variant['build_diagnostics']))
        result = dict(case=case, rows=rows, cross_output_exact=comparison['equal'],
                      first_differing_byte=comparison['first_differing_byte'],
                      compiler=comparison['compiler'], runtime_headers_sha256=comparison['runtime_headers_sha256'])
        write_json(out/(name+'.json'), result)
        report['cases'].append(dict(id=name, source_hz=case['hz'], fixture=case['fixture'],
                                   output_sha256={row['label']:row['output_sha256'] for row in rows},
                                   measured={row['label']:row['observation']['cohorts']['measured'] for row in rows},
                                   work={row['label']:row['observation']['work'] for row in rows}))
        write_json(out/'summary.json', report)
    print(out/'summary.json')


if __name__ == '__main__':
    main()
