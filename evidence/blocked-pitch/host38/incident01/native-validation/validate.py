"""Offline qualification of the isolated Host38 scheduling-storage change."""
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

ROOT = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
OUT = ROOT / 'evidence/blocked-pitch/host38/incident01/native-validation'
COMPILER = Path('/private/tmp/dsp-lab-magnitude25-tools/c++')
ZIG_PYTHON = Path('/private/tmp/voxshift-interleave30-published-env/bin/python')


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    receipt = dict(schema='voxshift-host38-storage-fix-offline-validation-v1',
                   status='running', started_unix=time.time(),
                   scope='Native behavior and actual native/ARM compilation only; no MPC load, device, deadline or listening claim',
                   tools=toolchain(), shared_include=str(get_include()),
                   entry_arguments=sys.argv, recipe_sha256=sha256(__file__),
                   source_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                   changed_source={}, tests={}, build={})
    assert receipt['tools']['source_commit'] == '3ef60db5648d3bdf6fcd728e77b0e7751f8469e3'
    for name in ('plugins/VoxShift/src/VoxShiftHostProfile.h', 'tests/test_host_profile_native.py',
                 'tests/host_profile_native_probe.cpp'):
        receipt['changed_source'][name] = dict(sha256=sha256(ROOT / name), bytes=(ROOT / name).stat().st_size)
    write_json(OUT / 'result.json', receipt)
    try:
        test_command = [sys.executable, '-B', '-m', 'unittest',
                        'test_host_profile_native', 'test_renderer_selection', '-v']
        test_env = dict(os.environ, CXX=str(COMPILER), PYTHONPATH=str(ROOT / 'tests'))
        tested = subprocess.run(test_command, cwd=ROOT, env=test_env, text=True, capture_output=True, timeout=180)
        (OUT / 'tests.log').write_text(tested.stdout + tested.stderr)
        receipt['tests'] = dict(argv=test_command, returncode=tested.returncode, log='tests.log')
        write_json(OUT / 'result.json', receipt)
        assert tested.returncode == 0, 'Focused native/selector checks failed'
        with audio_workspace() as scratch:
            sdk = scratch / 'sdk'
            for name in ('framework', 'scripts'):
                shutil.copytree(ROOT / name, sdk / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            shutil.copyfile(ROOT / 'VERSION', sdk / 'VERSION')
            project = scratch / 'project'
            shutil.copytree(ROOT / 'plugins/VoxShift/src', project / 'src')
            shutil.copyfile(ROOT / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
            composition = json.loads((ROOT / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json').read_text())
            definitions = composition['roles']['zero-final']['flags'] + [
                '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0', '-DVOXSHIFT_HOST_PROFILE=1',
                '-DVOXSHIFT_HOST_PROFILE_TAG="voxshift-host38-storage-fix-offline"',
                '-DVOXSHIFT_HOST_PROFILE_DIRECTORY="' + str(scratch / 'reports') + '"']
            arguments = [str(project), '--target', 'all', '--toolchain', 'zig',
                         '--native-toolchain', 'system', '--zig', str(ZIG_PYTHON),
                         '--no-presets', '--no-ui', '--no-validate', '--verbose']
            target_flags = {name: ['-MD', '-MF', str(scratch / (name + '.d'))]
                            for name in ('native', 'arm32', 'arm64')}
            prior = dict(os.environ)
            try:
                os.environ.update(ZIG_GLOBAL_CACHE_DIR=str(scratch / 'global'),
                                  ZIG_LOCAL_CACHE_DIR=str(scratch / 'local'), PIP_NO_INDEX='1',
                                  PATH=str(COMPILER.parent) + os.pathsep + os.environ.get('PATH', ''))
                with (OUT / 'build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    code = run_mpc_build(sdk, arguments, extra_flags=definitions, target_flags=target_flags)
            finally:
                os.environ.clear()
                os.environ.update(prior)
            receipt['build'] = dict(arguments=arguments, definitions=definitions, target_flags=target_flags,
                                    returncode=code, log='build.log', artifacts={}, dependencies={})
            assert code == 0, 'Actual SDK native/ARM build failed'
            for path in sorted((project / 'build').rglob('*')):
                if path.is_file() and path.suffix in ('.so', '.dylib'):
                    receipt['build']['artifacts'][str(path.relative_to(project))] = dict(sha256=sha256(path), bytes=path.stat().st_size)
            assert len(receipt['build']['artifacts']) == 3
            for target in target_flags:
                dependency = scratch / (target + '.d')
                content = dependency.read_text()
                assert str(project / 'src/VoxShiftHostProfile.h') in content
                assert str(get_include() / 'dsp_lab/runtime_thread_observation.hpp') in content
                shutil.copyfile(dependency, OUT / (target + '.d'))
                receipt['build']['dependencies'][target] = dict(sha256=sha256(dependency), profile_header_present=True)
            metadata = json.loads((project / 'build/params.json').read_text())
            assert len(metadata['params']) == 13 and metadata['numPrograms'] == 7
            receipt['build']['parameters13_programs7'] = True
        receipt.update(status='passed_offline_only', scratch_removed=True)
    except BaseException as error:
        receipt.update(status='failed', error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        receipt['completed_unix'] = time.time()
        write_json(OUT / 'result.json', receipt)
        shutil.copyfile(__file__, OUT / 'validate.py')


if __name__ == '__main__':
    main()
