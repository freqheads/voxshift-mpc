"""Exact Opt40 AEffect automation/lifecycle witness using the existing probe.

This recipe owns no host or DSP implementation. It composes the existing
host_profile_native_probe.cpp and the Opt40 preservation source/include binders
with DSP Lab's provenance and disposable-workspace APIs. No timing is scored.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import time

from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


REPO = Path(__file__).resolve().parents[3]
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
CACHE = 'VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO'
MIRROR = 'dsp_lab/runtime_paired_real_fft.hpp'
MIRROR_SHA256 = 'b05caa88442bffabd571405804fc2e4ecbec1a0a97fcc7c456a4ca75faa2e2a7'
EXPECTED_CALLBACKS = 178
EXPECTED_FRAMES = 29714
PROBE = REPO / 'tests/host_profile_native_probe.cpp'


def fail_capture(output, label, stdout, stderr):
    """Keep complete failure output; successful PCM stays disposable."""
    destination = output / 'failures'
    destination.mkdir(exist_ok=True)
    (destination / (label + '.stdout')).write_bytes(stdout)
    (destination / (label + '.stderr')).write_bytes(stderr)


def main():
    if sys.flags.optimize:
        raise RuntimeError('Python optimization would disable required assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--candidate-include', type=Path, required=True)
    parser.add_argument('--tracker-sha256', required=True)
    args = parser.parse_args()
    original_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, original_core[1]))
    # Import the existing source/routing binders only after the no-core policy
    # is active, before any helper can create a child process.
    import preserve40

    output = args.output.resolve()
    output.relative_to(REPO / 'evidence/blocked-pitch/opt40')
    assert output != REPO / 'evidence/blocked-pitch/opt40'
    output.mkdir(parents=True, exist_ok=False)
    record = dict(schema='voxshift-opt40-aeffect-automation-v1', status='preflight',
                  started_unix=time.time(), arguments=sys.argv,
                  recipe_sha256=sha256(__file__), helper_recipe_sha256=sha256(preserve40.__file__),
                  core_dump_soft_limit_before_children=resource.getrlimit(resource.RLIMIT_CORE)[0],
                  builds=[], runs=[], comparisons=[],
                  scope='Native correctness only; no timing, device, install, pin or publication action')
    workspace = None
    try:
        assert sys.platform == 'darwin'
        assert resource.getrlimit(resource.RLIMIT_CORE)[0] == 0
        tools = toolchain()
        assert tools['source_commit'] == PIN and not tools.get('editable_install')
        installed = get_include().resolve(strict=True)
        candidate = args.candidate_include.resolve(strict=True)
        inventories = dict(baseline=preserve40.inventory(installed),
                           candidate=preserve40.inventory(candidate))
        assert inventories['candidate'][MIRROR]['sha256'] == MIRROR_SHA256
        assert set(inventories['baseline']) == set(inventories['candidate'])
        changed = [name for name in inventories['baseline']
                   if inventories['baseline'][name] != inventories['candidate'][name]]
        assert changed == [MIRROR], changed
        tracker = REPO / 'plugins/VoxShift/src/AdaptiveVoiceTracker.h'
        assert sha256(tracker) == args.tracker_sha256
        assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'],
                                       text=True).strip() == preserve40.BASE
        definitions = json.loads(preserve40.COMPOSITION.read_text())['roles']['zero-final']['flags']
        assert len(definitions) == 28 and '-DVOXSHIFT_RESEARCH_PITCH_BACKEND=6' in definitions
        record.update(tools=tools, source_base=preserve40.BASE,
                      tracker_sha256=args.tracker_sha256,
                      original_probe=dict(path=str(PROBE), sha256=sha256(PROBE)),
                      source_header_patch_sha256=None,
                      compiler=dict(path=str(args.compiler.absolute()), sha256=sha256(args.compiler),
                                    version=subprocess.check_output([str(args.compiler), '--version'], text=True)),
                      shared_include_sources=dict(baseline=str(installed), candidate=str(candidate)),
                      shared_header_inventories=inventories, changed_shared_headers=changed,
                      settings=dict(composition28=definitions, host_profile=0, hybrid_analysis_worker=0,
                                    contractions=['default', 'off'], entries=['normal', 'legacy', 'lazy']),
                      comparison_policy=dict(complete_stdout_bytes_exact=True, complete_stderr_bytes_exact=True,
                                             expected_callbacks=EXPECTED_CALLBACKS,
                                             expected_stereo_frames=EXPECTED_FRAMES,
                                             expected_stdout_bytes=EXPECTED_FRAMES * 2 * 4,
                                             fitting='none', offset_samples=0, timing_scored=False),
                      coverage=[
                          'Actual AEffect dispatcher, setParameter and processReplacing entries; legacy path retains its synthetic original delegate.',
                          '13 parameter identities/order and seven program names/order; each program is selected.',
                          'Link on, formant normalized .625, asserted linked pitch/formant .625, then Link off before processing.',
                          'Twenty-four callbacks per program rotate frames 1/37/128/511, followed by edited internal state save/load and one callback applying pending reset.',
                          'Initial lazy callback before normal preparation, repeated open, explicit 44.1 kHz/511 preparation, suspend gap and resume reset.',
                          'Deterministic stereo input with recurring exact-zero spans; nonlegacy input NaN at source sample 1003.',
                          'Prepared callback C++ new/delete assertions and caller rounding/FP-control preservation; startup lazy allocation is intentionally unguarded.',
                      ], coverage_limits=[
                          'Distinct input/output arrays: no in-place buffer claim.',
                          'Preset/Link/formant sequence only: no arbitrary continuous automation ramp.',
                          'Legacy synthetic delegate bypasses VoxShift DSP; it verifies retained entry/delegate behavior.',
                          'State restore success/pending reset is asserted, but serialized state bytes and post-load control dumps are not emitted.',
                          'No observer/stem/internal sticky-FP-status, ARM execution, elapsed-idle, latency, listening or callback-budget qualification.',
                      ])
        patch = subprocess.check_output(['git', '-C', str(REPO), 'diff', '--binary', preserve40.BASE,
                                         '--', 'plugins/VoxShift/src'])
        (output / 'working-source.patch').write_bytes(patch)
        record['source_header_patch_sha256'] = sha256(output / 'working-source.patch')
        shutil.copyfile(__file__, output / 'used-automation40.py')
        shutil.copyfile(preserve40.__file__, output / 'used-preserve40.py')
        shutil.copyfile(PROBE, output / PROBE.name)
        write_json(output / 'plan.json', record)
        with audio_workspace() as workspace:
            sdk = preserve40.export_source(workspace, True)
            source = sdk / 'plugins/VoxShift/src'
            assert sha256(source / 'AdaptiveVoiceTracker.h') == args.tracker_sha256
            (sdk / 'tests').mkdir()
            probe = sdk / 'tests' / PROBE.name
            shutil.copyfile(PROBE, probe)
            assert sha256(probe) == record['original_probe']['sha256']
            record.update(source_snapshot=preserve40.inventory(source),
                          framework_snapshot=preserve40.inventory(sdk / 'framework'))
            include = {}
            for role, origin in [('baseline', installed), ('candidate', candidate)]:
                selected = workspace / ('include-' + role)
                shutil.copytree(origin, selected)
                assert preserve40.inventory(selected) == inventories[role]
                include[role] = selected
            roles = dict(baseline=dict(include='baseline', agreement=0),
                         cache_alone=dict(include='baseline', agreement=1),
                         combined=dict(include='candidate', agreement=1))
            record['roles'] = roles
            write_json(output / 'plan.json', record)
            for contraction in ['default', 'off']:
                baseline_captures = {}
                for role, settings in roles.items():
                    selected = include[settings['include']]
                    binary = workspace / (role + '-' + contraction)
                    dep = output / (role + '-' + contraction + '.d')
                    argv = [str(args.compiler.absolute()), '-std=c++17', '-O2', '-fno-fast-math',
                            *([] if contraction == 'default' else ['-ffp-contract=off']),
                            '-I' + str(sdk / 'framework'), '-I' + str(selected), *definitions,
                            '-DVOXSHIFT_HOST_PROFILE=0', '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0',
                            '-D' + CACHE + '=' + str(settings['agreement']),
                            '-MD', '-MF', str(dep), str(probe), '-pthread', '-o', str(binary)]
                    build = dict(role=role, contraction=contraction, argv=argv,
                                 selected_include=str(selected), agreement=settings['agreement'])
                    record['builds'].append(build)
                    write_json(output / 'result.json', record)
                    print(json.dumps(dict(stage='compile', role=role, contraction=contraction)), flush=True)
                    try:
                        compiled = subprocess.run(argv, capture_output=True, timeout=120)
                    except subprocess.TimeoutExpired as error:
                        build.update(returncode=None, timeout_retained=True)
                        fail_capture(output, role + '-' + contraction + '-compile-timeout',
                                     error.stdout or b'', error.stderr or b'')
                        raise
                    build.update(returncode=compiled.returncode,
                                 stdout=compiled.stdout.decode(errors='replace'),
                                 stderr=compiled.stderr.decode(errors='replace'))
                    write_json(output / 'result.json', record)
                    if compiled.returncode:
                        fail_capture(output, role + '-' + contraction + '-compile', compiled.stdout, compiled.stderr)
                    assert compiled.returncode == 0, build
                    build.update(binary_sha256=sha256(binary), binary_bytes=binary.stat().st_size,
                                 dependencies=preserve40.dependencies(dep, selected, inventories[settings['include']]))
                    for entry in ['normal', 'legacy', 'lazy']:
                        label = role + '-' + contraction + '-' + entry
                        try:
                            ran = subprocess.run([str(binary), entry], capture_output=True, timeout=60)
                        except subprocess.TimeoutExpired as error:
                            fail_capture(output, label + '-timeout', error.stdout or b'', error.stderr or b'')
                            record['runs'].append(dict(role=role, contraction=contraction,
                                                       entry=entry, returncode=None, timeout_retained=True))
                            raise
                        run = dict(role=role, contraction=contraction, entry=entry,
                                   argv=[str(binary), entry], returncode=ran.returncode,
                                   stdout_bytes=len(ran.stdout), stdout_sha256=hashlib.sha256(ran.stdout).hexdigest(),
                                   stderr=ran.stderr.decode(errors='replace'),
                                   stderr_sha256=hashlib.sha256(ran.stderr).hexdigest())
                        record['runs'].append(run)
                        write_json(output / 'result.json', record)
                        try:
                            assert ran.returncode == 0, run
                            status = json.loads(ran.stderr)
                            run['status'] = status
                            assert status['passed'] and status['profile_enabled'] is False
                            assert status['callbacks'] == EXPECTED_CALLBACKS
                            assert status['legacy_mode'] is (entry == 'legacy')
                            assert status['cpp_callback_allocations'] == 0 and status['caller_FP_preserved']
                            assert status['timing_claim'] is False
                            assert len(ran.stdout) == EXPECTED_FRAMES * 2 * 4
                            if role == 'baseline':
                                baseline_captures[entry] = (ran.stdout, ran.stderr)
                            else:
                                reference = baseline_captures[entry]
                                comparison = dict(role=role, contraction=contraction, entry=entry,
                                                  complete_stdout_exact=ran.stdout == reference[0],
                                                  complete_stderr_exact=ran.stderr == reference[1],
                                                  baseline_stdout_sha256=hashlib.sha256(reference[0]).hexdigest(),
                                                  baseline_stderr_sha256=hashlib.sha256(reference[1]).hexdigest())
                                record['comparisons'].append(comparison)
                                if not all(comparison[key] for key in ['complete_stdout_exact', 'complete_stderr_exact']):
                                    fail_capture(output, label + '-baseline', *reference)
                                assert comparison['complete_stdout_exact'] and comparison['complete_stderr_exact'], comparison
                        except BaseException:
                            fail_capture(output, label, ran.stdout, ran.stderr)
                            raise
                        write_json(output / 'result.json', record)
                        print(json.dumps(dict(stage='run_passed', role=role, contraction=contraction,
                                              entry=entry, stdout_sha256=run['stdout_sha256'])), flush=True)
                    binary.unlink()
                    build['binary_removed_verified'] = not binary.exists()
                baseline_captures.clear()
            assert len(record['builds']) == 6 and len(record['runs']) == 18 and len(record['comparisons']) == 12
            assert sha256(PROBE) == record['original_probe']['sha256']
            assert sha256(tracker) == args.tracker_sha256
            assert preserve40.inventory(source) == record['source_snapshot']
            assert preserve40.inventory(installed) == inventories['baseline']
            assert preserve40.inventory(candidate) == inventories['candidate']
            record.update(status='all18_actual_entry_runs_exact_across12_comparisons',
                          successful_stdout_retained=False, failure_output_retained=(output / 'failures').exists(),
                          performance_qualified=False, device_action=False)
        record['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
                      core_dump_soft_limit_during_children=0, timing_scored=False, device_action=False)
        write_json(output / 'result.json', record)
        resource.setrlimit(resource.RLIMIT_CORE, original_core)


if __name__ == '__main__':
    main()
