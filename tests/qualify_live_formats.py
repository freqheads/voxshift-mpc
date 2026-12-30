"""Explicit native/ARM/VST3 qualification of VoxShift's Live engine switch.

DSP Lab owns process transport and disposable workspaces. This adapter declares
VoxShift build targets, artifact identities and existing format-test selections.
No plugin installation, device access, recording or CPU benchmark is performed.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import sys
import time

from dsp_lab.cpp import cmake_dir, run_mpc_build
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[1]
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build_sdk(sdk, project, native_only=False):
    return run_mpc_build(sdk, [str(project), '--target', 'native' if native_only else 'all', '--toolchain', 'zig',
        '--native-toolchain', 'system', '--zig', sys.executable, '--no-ui',
        '--no-validate', '--verbose'])


def execute(output, juce, native_only=False, sdk_skin_only=False):
    require(not output.exists(), 'Use a fresh result path; failed attempts are retained')
    require(toolchain()['source_commit'] == PIN, 'Use the published Live setup dependency')
    require((juce/'CMakeLists.txt').is_file(), 'JUCE source checkout required')
    output.mkdir(parents=True)
    cmake = Path(sys.executable).parent/'cmake'
    ctest = Path(sys.executable).parent/'ctest'
    require(cmake.is_file() and ctest.is_file(), 'Install CMake in the selected interpreter environment')
    report = dict(schema='voxshift-live-engine-format-qualification-v1', status='started',
        tools=toolchain(), recipe_sha256=sha256(__file__), commands=[],
        source=bundle_hashes(ROOT/'plugins/VoxShift/src'),
        desktop_source={name:sha256(ROOT/'desktop'/name) for name in
            ('CMakeLists.txt','PluginProcessor.cpp','AdapterTests.cpp')},
        private_audio=False, device=False, installed=False, CPU_timing=False,
        sdk_targets='native_only' if native_only else 'native_arm32_arm64',
        sdk_skin_only=sdk_skin_only,
        scope='Compile native/ARM and exercise actual VST3 adapter/host; no MPC execution, listening or deadline acceptance')
    save = lambda: write_json(output/'result.json', report)
    started = time.monotonic()
    work = None

    def command(name, argv, timeout, env=None):
        row = dict(name=name, argv=list(map(str, argv)))
        report['commands'].append(row); save()
        child = run_case(argv, capture_output=True, text=True, timeout=timeout, **({'env':env} if env is not None else {}))
        (output/(name+'.log')).write_text(child.stdout+'\n'+child.stderr)
        row.update(returncode=child.returncode, log_sha256=sha256(output/(name+'.log')))
        save(); child.check_returncode()
        return child

    try:
        with audio_workspace() as work:
            report['owned_workspace'] = str(work); save()
            sdk = work/'sdk'; sdk.mkdir()
            for name in ('framework','scripts'):
                shutil.copytree(ROOT/name, sdk/name, ignore=shutil.ignore_patterns('__pycache__','.DS_Store'))
            shutil.copyfile(ROOT/'VERSION', sdk/'VERSION')
            project = sdk/'plugins/VoxShift'; project.mkdir(parents=True)
            shutil.copytree(ROOT/'plugins/VoxShift/src', project/'src')
            shutil.copyfile(ROOT/'plugins/VoxShift/plugin.json', project/'plugin.json')
            env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(work/'zig-global'), ZIG_LOCAL_CACHE_DIR=str(work/'zig-local'))
            command('sdk-native-arm', [sys.executable,'-I','-B',str(Path(__file__).resolve()),
                'build-sdk','--sdk',str(sdk),'--project',str(project)]+(['--native-only'] if native_only else []), 300, env)
            native = project/'build/native/voxshift.dylib'
            require(native.is_file(), 'Expected actual native library')
            report['native_binary_sha256'] = sha256(native)
            report['sdk_parameters'] = json.loads((project/'build/params.json').read_text())
            report['arm_binaries'] = {p.name:dict(sha256=sha256(p),bytes=p.stat().st_size)
                for p in project.rglob('voxshift-arm*.so')}
            require(len(report['arm_binaries']) == (0 if native_only else 2), 'Declared ARM build count differs')
            if sdk_skin_only:
                host_env = dict(os.environ, VOXSHIFT_TEST_NATIVE_LIBRARY=str(native))
                command('mpc-skin-tests',[sys.executable,'-I','-B','-m','unittest','discover',
                    '-s',str(ROOT/'mpc-skin/tests'),'-v'],180,host_env)
                require(report['source'] == bundle_hashes(ROOT/'plugins/VoxShift/src'), 'Audio sources changed during qualification')
                report.update(status='passed',passed=True)
                return
            selected = command('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],10).stdout.strip()
            # JUCE bootstraps juceaide in a separate CMake project, so it also
            # needs the selected SDK's libc++ headers in its inherited setup.
            header_path = str(Path(selected)/'usr/include/c++/v1')
            cmake_env = dict(os.environ, CPLUS_INCLUDE_PATH=header_path)
            build = work/'desktop'
            command('cmake-configure',[str(cmake),'-S',str(ROOT/'desktop'),'-B',str(build),
                '-DJUCE_DIR='+str(juce),'-DPython3_EXECUTABLE='+sys.executable,
                '-DDSPLab_DIR='+str(cmake_dir()),'-DCMAKE_BUILD_TYPE=Release','-DBUILD_TESTING=ON',
                '-DCMAKE_OSX_SYSROOT='+selected,
                '-DCMAKE_CXX_FLAGS=-isystem '+header_path],90,cmake_env)
            command('cmake-build',[str(cmake),'--build',str(build),'--target','VoxShift_VST3','VoxShiftAdapterTests','--parallel','2'],480,cmake_env)
            bundle = build/'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
            require(bundle.is_dir(), 'Exported VST3 bundle missing')
            report['vst3_bundle_sha256'] = bundle_hashes(bundle); save()
            command('vst3-adapter',[str(ctest),'--test-dir',str(build),'--output-on-failure'],180)
            host_env = dict(os.environ, VOXSHIFT_TEST_VST3_BUNDLE=str(bundle),
                VOXSHIFT_TEST_NATIVE_LIBRARY=str(native))
            command('vst3-host',[sys.executable,'-I','-B',str(ROOT/'tests/test_vst3_host.py'),
                'VST3Host.test_01_static_actual_exported_vst3_matches_native',
                'VST3Host.test_02_actual_host_reports_and_preserves_latency',
                'VST3Host.test_03_actual_host_live_state_roundtrip',
                'VST3Host.test_04_actual_host_link_snap_static_states_and_zero_pitch',
                'VST3Host.test_05_actual_host_link_coordinates_and_edited_state_roundtrip',
                'VST3Host.test_06_actual_host_mono_negotiation_matches_duplicated_native_left','-v'],180,host_env)
            require(report['source'] == bundle_hashes(ROOT/'plugins/VoxShift/src'), 'Audio sources changed during qualification')
            report.update(status='passed', passed=True)
    except BaseException as error:
        report.update(status='failed_or_incomplete_retained',passed=False,error_type=type(error).__name__,error=str(error))
        raise
    finally:
        report.update(elapsed_seconds=time.monotonic()-started,
            owned_workspace_removed=work is not None and not work.exists())
        save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    run = sub.add_parser('execute');run.add_argument('--output',type=Path,required=True);run.add_argument('--juce',type=Path,required=True)
    run.add_argument('--native-only',action='store_true',help='ARM builds are qualified separately; do not repeat them')
    run.add_argument('--sdk-skin-only',action='store_true',help='Build native and run the complete MPC skin/native suite; do not repeat ARM or VST3 qualification')
    build = sub.add_parser('build-sdk');build.add_argument('--sdk',type=Path,required=True);build.add_argument('--project',type=Path,required=True)
    build.add_argument('--native-only',action='store_true')
    args = parser.parse_args()
    if args.action == 'build-sdk':
        raise SystemExit(build_sdk(args.sdk,args.project,args.native_only))
    execute(args.output.resolve(),args.juce.resolve(),args.native_only or args.sdk_skin_only,args.sdk_skin_only)


if __name__ == '__main__':
    main()
