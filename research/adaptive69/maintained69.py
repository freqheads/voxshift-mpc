"""Verify the integrated VoxShift boundary correction and ordinary dependency.

The full observer translation unit must preprocess exactly as qualified69 ON.
Existing maintained tracker/engine/renderer tests then use a fresh installation
of the ordinary published dependency pin. DSP Lab owns subprocesses and scratch.
No timing, private audio, plugin installation, device operation or pin change.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shlex
import shutil
import sys

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[2]
PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
PLAN = ROOT/'evidence/adaptive69/boundary-plan02/plan.json'
HEADER = ROOT/'plugins/VoxShift/src/AdaptiveVoiceTracker.h'
QUALIFIED = ROOT/'research/adaptive69/src/AdaptiveVoiceTracker.h'


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--renderer-only', action='store_true',
                        help='Finish only the renderer smoke check after retained tracker/engine passes.')
    args = parser.parse_args()
    out = args.output.resolve()
    require(out.is_relative_to(ROOT/'evidence/adaptive69') and not out.exists(), 'Fresh evidence root required')
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out/'maintained69.used.py')
    plan = json.loads(PLAN.read_text())
    require(toolchain() == plan['tools'], 'Declared tools316 driver required')
    require(PIN in (ROOT/'requirements-dsp-lab.txt').read_text()
            and PIN in (ROOT/'requirements-build.txt').read_text(), 'Ordinary requirement pin changed')
    suffix = json.loads((ROOT/'evidence/adaptive69/completion-run02/result.json').read_text())
    require(suffix.get('passed') and suffix.get('complete_cohort')
            and suffix['combined_captures'] == 270, 'Complete69 qualification required before integration checks')
    report = dict(schema='voxshift-adaptive69-maintained-integration-v1', status='started',
                  driver=dict(path=str(Path(__file__).resolve()), sha256=sha256(__file__)),
                  tools=toolchain(), ordinary_pin=PIN,
                  integrated_header_sha256=sha256(HEADER), qualified_header_sha256=sha256(QUALIFIED),
                  parent_plan_sha256=sha256(PLAN), suffix_result_sha256=sha256(ROOT/'evidence/adaptive69/completion-run02/result.json'),
                  preprocessed=[], tests=[], private_audio=False, CPU_timing=False, device=False,
                  dependency_pin_changed=False, existing_environment_modified=False)
    report['renderer_only'] = args.renderer_only
    save = lambda: write_json(out/'result.json', report)
    work = None
    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            sdk = work/'sdk'
            shutil.copytree(plan['base_sdk'], sdk)
            staged = sdk/'plugins/VoxShift/src'
            shutil.rmtree(staged)
            shutil.copytree(plan['source_snapshot'], staged)
            include = work/'include'
            shutil.copytree(plan['include'], include)
            probe = work/'observer69.cpp'
            shutil.copyfile(plan['observer']['path'], probe)
            for fp in plan['FP']:
                argv = [plan['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *plan['flags'], *fp['flags'], '-DVOXSHIFT_REALTIME_TEST_ACCESS=1',
                        '-DVOXSHIFT_REENTRY56_TRACE=1', '-DVOXSHIFT_RESEARCH_YIN_RANGE_BOUNDARY=1',
                        '-isystem', plan['compiler_system_include'], '-I'+str(staged),
                        '-I'+str(sdk/'framework'), '-I'+str(include), '-E', '-P', str(probe)]
                row = dict(FP=fp['id'], argv=argv, roles=[])
                report['preprocessed'].append(row)
                for name, header in [('qualified_research_ON', QUALIFIED), ('integrated', HEADER)]:
                    shutil.copyfile(header, staged/'AdaptiveVoiceTracker.h')
                    child = run_case(argv, capture_output=True, text=True, timeout=30)
                    row['roles'].append(dict(role=name, returncode=child.returncode,
                        stdout_sha256=hashlib.sha256(child.stdout.encode()).hexdigest(),
                        stdout_bytes=len(child.stdout.encode()), stderr=child.stderr))
                    save()
                    child.check_returncode()
                row['exact'] = row['roles'][0]['stdout_sha256'] == row['roles'][1]['stdout_sha256']
                save()
                require(row['exact'], 'Integrated full observer differs from qualified ON preprocessing')
            env_dir = work/'ordinary-environment'
            child = run_case([sys.executable, '-m', 'venv', str(env_dir)], capture_output=True, text=True, timeout=60)
            child.check_returncode()
            python = env_dir/'bin/python'
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(work/'tmp'))
            (work/'tmp').mkdir()
            package = 'freqheads-dsp-lab[analysis] @ git+https://github.com/freqheads/dsp-lab.git@'+PIN
            command = [str(python), '-B', '-m', 'pip', '--disable-pip-version-check', 'install', '--no-cache-dir', package]
            child = run_case(command, capture_output=True, text=True, env=env, timeout=300)
            report['dependency_install'] = dict(argv=command, returncode=child.returncode,
                stdout=child.stdout, stderr=child.stderr)
            save()
            child.check_returncode()
            child = run_case([str(python), '-I', '-B', '-c',
                'from dsp_lab.provenance import toolchain; import json; print(json.dumps(toolchain()))'],
                capture_output=True, text=True, env=env, timeout=20)
            child.check_returncode()
            report['ordinary_toolchain'] = json.loads(child.stdout)
            require(report['ordinary_toolchain']['source_commit'] == PIN, 'Fresh published pin differs')
            recipes = [
                ('tracker', [str(python), '-B', str(ROOT/'tests/test_adaptive_voice_tracker.py'), '--output', str(work/'tracker')]),
                ('engine', [str(python), '-B', str(ROOT/'tests/rolling100_037_adaptive_integration.py'), '--output', str(work/'engine')]),
                ('renderer', [str(python), '-B', str(ROOT/'tests/test_renderer_selection.py'), 'CompiledRendererSelection']),
            ]
            if args.renderer_only:
                recipes = [row for row in recipes if row[0] == 'renderer']
            for name, argv in recipes:
                row = dict(id=name, argv=argv)
                test_env = dict(env)
                if name == 'renderer':
                    # This existing syntax-only driver accepts CXX via shlex;
                    # unlike the tracker/engine drivers it has no Darwin SDK
                    # include discovery. Supply the recorded compiler's path.
                    test_env['CXX'] = shlex.join([plan['compiler']['path'], '-isystem',
                                                 plan['compiler_system_include']])
                    row['CXX'] = test_env['CXX']
                report['tests'].append(row)
                save()
                child = run_case(argv, capture_output=True, text=True, env=test_env, timeout=240)
                row.update(returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
                if name == 'renderer':
                    row['executed_without_skip'] = 'skipped' not in child.stderr.lower()
                    save()
                    require(row['executed_without_skip'], 'Renderer smoke test must execute, not skip')
                summary = work/name/'summary.json'
                if summary.is_file():
                    shutil.copyfile(summary, out/(name+'-summary.json'))
                    row['summary_sha256'] = sha256(out/(name+'-summary.json'))
                save()
                child.check_returncode()
            require(sha256(HEADER) == report['integrated_header_sha256'], 'Maintained header changed during checks')
            report.update(status='complete', passed=True,
                scope='Research58 full-TU preprocessing identity plus the actual ordinary-pin tests listed in this invocation. A renderer-only completion does not rerun tracker or engine tests. No hardware, listening or deadline acceptance.')
    except BaseException as error:
        report.update(status='failed_or_incomplete', passed=False, error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report['owned_workspace_removed'] = work is not None and not work.exists()
        save()


if __name__ == '__main__':
    main()
