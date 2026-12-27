"""Qualify VoxShift's diagnostic lifecycle changes offline; no device operations.

DSP Lab supplies SDK build integration, workspace cleanup and provenance.
VoxShift supplies its native ABI expectations, fixtures and exact-output gates.
Run with the pinned interpreter, an explicit compiler and lexical Zig venv path.
"""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time
import unittest

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path(__file__).resolve().parents[3]
PIN = '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'


def main():
    if sys.flags.optimize:
        raise RuntimeError('Run without -O/PYTHONOPTIMIZE; qualification assertions are required')
    original_core_limit = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, original_core_limit[1]))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.absolute()
    output.mkdir(parents=True, exist_ok=False)
    compiler = args.compiler.absolute()
    zig_python = args.zig_python.absolute()  # resolving a venv symlink loses Zig.
    record = dict(schema='voxshift-lifecycle39-offline-qualification-v1', status='running',
                  started_unix=time.time(), tools=toolchain(), recipe_sha256=sha256(__file__),
                  scope='Native behavior, controlled lifecycle and SDK native/ARM compilation; no device, CPU deadline or listening acceptance',
                  arguments=sys.argv, source_head=subprocess.check_output(
                      ['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  source={str(p.relative_to(ROOT)): dict(sha256=sha256(p), bytes=p.stat().st_size)
                          for p in sorted((ROOT / 'plugins/VoxShift/src').glob('*')) if p.is_file()},
                  inherited_core_dump_soft_limit=resource.getrlimit(resource.RLIMIT_CORE)[0],
                  tests={}, build={})
    shutil.copyfile(__file__, output / 'used-verify39.py')
    previous = dict(os.environ)
    try:
        assert sys.platform == 'darwin', 'This recipe qualifies the Mac native SDK path'
        assert record['tools']['source_commit'] == PIN and not record['tools'].get('editable_install')
        os.environ['CXX'] = str(compiler)
        sys.path.insert(0, str(ROOT / 'tests'))
        import test_host_profile_native as native
        import test_host_profile_loader as loader
        import test_renderer_selection as selection
        import test_host_profile_qualification as qualification
        import test_host_profile_lifecycle as lifecycle
        suite = unittest.TestSuite()
        for module in (native, selection, qualification, lifecycle):
            suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
        loader_case = loader.NativeHostProfileLoader('test_actual_libraries_open_suspend_close')
        suite.addTest(loader_case)
        text = io.StringIO()
        tested = unittest.TextTestRunner(stream=text, verbosity=2).run(suite)
        (output / 'tests.log').write_text(text.getvalue())
        record['tests'] = dict(count=tested.testsRun, failures=len(tested.failures),
                               errors=len(tested.errors), skipped=len(tested.skipped),
                               successful=tested.wasSuccessful(), log='tests.log')
        record['loader_cases'] = getattr(loader_case, 'run_records', [])
        write_json(output / 'result.json', record)
        assert tested.wasSuccessful() and tested.testsRun == 14 and not tested.skipped
        assert len(record['loader_cases']) == 4
        assert sum(x['probe_status']['cycles'] for x in record['loader_cases']) == 128
        with audio_workspace() as scratch:
            sdk = scratch / 'sdk'
            for name in ('framework', 'scripts'):
                shutil.copytree(ROOT / name, sdk / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            shutil.copyfile(ROOT / 'VERSION', sdk / 'VERSION')
            project = scratch / 'project'
            shutil.copytree(ROOT / 'plugins/VoxShift/src', project / 'src')
            shutil.copyfile(ROOT / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
            composition = ROOT / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json'
            definitions = json.loads(composition.read_text())['roles']['zero-final']['flags'] + [
                '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0', '-DVOXSHIFT_HOST_PROFILE=1',
                '-DVOXSHIFT_HOST_PROFILE_TAG="voxshift-lifecycle39-offline"',
                '-DVOXSHIFT_HOST_PROFILE_DIRECTORY=' + json.dumps(str(scratch / 'reports'))]
            arguments = [str(project), '--target', 'all', '--toolchain', 'zig',
                         '--native-toolchain', 'system', '--zig', str(zig_python),
                         '--no-presets', '--no-ui', '--no-validate', '--verbose']
            target_flags = {name: ['-MD', '-MF', str(scratch / (name + '.d'))]
                            for name in ('native', 'arm32', 'arm64')}
            record['build'] = dict(arguments=arguments, definitions=definitions,
                                    target_flags=target_flags, composition_sha256=sha256(composition))
            os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(scratch / 'global'),
                              ZIG_LOCAL_CACHE_DIR=str(scratch / 'local'), PIP_NO_INDEX='1',
                              PATH=str(compiler.parent) + os.pathsep + previous.get('PATH', ''))
            with (output / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=definitions, target_flags=target_flags)
            record['build']['returncode'] = code
            assert code == 0
            artifacts = {}
            for path in sorted((project / 'build').rglob('*')):
                if path.is_file() and path.suffix in ('.so', '.dylib'):
                    artifacts[str(path.relative_to(project))] = dict(sha256=sha256(path), bytes=path.stat().st_size)
            assert len(artifacts) == 3
            record['build']['artifacts'] = artifacts
            record['build']['dependencies'] = {}
            for target in target_flags:
                dependency = scratch / (target + '.d')
                content = dependency.read_text()
                for path in (project / 'src/VoxShiftHostProfile.h', get_include() / 'dsp_lab/runtime_thread_observation.hpp'):
                    assert str(path) in content
                record['build']['dependencies'][target] = dict(sha256=sha256(dependency),
                    actual_profile_and_pinned_shared_headers_present=True)
            metadata = json.loads((project / 'build/params.json').read_text())
            assert len(metadata['params']) == 13 and metadata['numPrograms'] == 7
            record['build']['native_schema13_7'] = True
        record.update(status='passed_offline_only', disposable_builds_and_audio_removed=True)
    except BaseException as error:
        record.update(status='failed', error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        record['completed_unix'] = time.time()
        write_json(output / 'result.json', record)
        os.environ.clear()
        os.environ.update(previous)
        resource.setrlimit(resource.RLIMIT_CORE, original_core_limit)


if __name__ == '__main__':
    main()
