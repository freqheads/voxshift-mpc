"""One native SDK first-threshold-consumer candidate, with render gate110.

The existing explicit consumer patch is the only change from the qualified
heap SDK. No public tracker default, live source, prior recipe or pin changes.
"""
from pathlib import Path
import argparse
import difflib
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import time

from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
PATCH = HERE / 'first-threshold42.patch'
PATCH_SHA = '016b0a2a0756acb19c2a227ce440f46ef855c7ee7a2272778fffdfc99e13f8bc'
AFTER = '7ebe931af0900527343e12ff1fd24ed3b631a51f3ead0737341c13e1e7e0b92e'
QUALIFIED = REPO / 'evidence/blocked-pitch/worker41/loading-bridge-native03/result.json'
ACTIVE = Path('/private/tmp/voxshift-dropout42-first-threshold-active01')


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def require(value, reason):
    if not value:
        raise ValueError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--candidate-python', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and sys.flags.isolated and sys.dont_write_bytecode
            and not sys.flags.optimize, 'Use native isolated -I -B tools')
    require(not ACTIVE.exists(), 'Use the fresh explicit first-threshold active dependency root')
    bridge = load('dropout42_first_threshold_bridge', REPO / 'research/blocked-pitch/worker41/heap_bridge41.py')
    identity = load('dropout42_frozen_gate65_identity', HERE / 'gate65_build42.py')
    preserve = bridge.historical()
    qualified = json.loads(QUALIFIED.read_text())
    require(qualified['status'] == 'all_original17_and20_two_edges_two_fp_complete_exact', 'Qualified heap baseline required')
    built = next(b for b in qualified['builds'] if b['role']['name'] == 'heap1' and b['contraction'] == 'default')
    require(len(built['role']['source_inventory']) == 16 and len(built['role']['flags']) == 32 and
            sum(map(len, built['role']['support_inventory'].values())) == 34 and
            len(built['role']['header_inventory']) == 64, 'Frozen16/34/64/32 closure changed')
    require(toolchain()['source_commit'] == bridge.FROZEN_PIN and sha256(PATCH) == PATCH_SHA,
            'Tools source or declared consumer patch changed')
    require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
            'Immutable source checkpoint changed')
    live_source = REPO / 'plugins/VoxShift/src'
    require(preserve.inventory(live_source) == built['role']['source_inventory'],
            'Actual current heap source closure differs; no live source overlay beyond the reviewed heap header')
    statement = ('import json; from dsp_lab.cpp import get_include; from dsp_lab.provenance import toolchain; '
                 'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include().resolve()))))')
    query = subprocess.run([str(args.candidate_python.absolute()), '-I', '-B', '-c', statement],
                           check=True, capture_output=True, text=True, timeout=30)
    candidate = json.loads(query.stdout)
    require(candidate['toolchain']['source_commit'] == PIN and not candidate['toolchain'].get('editable_install'),
            'Exact published58 setup installation required')
    candidate_include = Path(candidate['include']).resolve(strict=True)
    require(preserve.inventory(candidate_include) == built['role']['header_inventory'], 'Published shared64 snapshot changed')
    output = args.output.resolve()
    require(output == REPO / 'evidence/blocked-pitch/dropout42/first-threshold-build01' and not output.exists(),
            'Use the exact fresh first-threshold-build01 evidence directory')
    output.mkdir(parents=True)
    report = dict(schema='voxshift-dropout42-first-threshold-native-sdk-build-v1', status='preflight',
        started_unix=time.time(), argv=sys.argv, source_checkpoint=BASE, shared_pin=PIN,
        recipe_sha256=sha256(__file__), bridge_helper_sha256=sha256(bridge.__file__),
        identity_helper_sha256=sha256(identity.__file__), preserve_helper_sha256=sha256(preserve.__file__),
        tools=toolchain(), candidate_install=candidate, qualified_heap_result_sha256=sha256(QUALIFIED),
        candidate_name='first-threshold-consumer', patch_sha256=PATCH_SHA,
        planning_amendment='Explicit consumer assignment superseded the initially requested public default-literal change before any candidate build. No public-default patch was written or run.',
        acceptance_scope='Intentional selection candidate with a newly declared signal cohort, not historical near-global exact-output admission.',
        render_gate_hz=110, public_tracker_default_changed=False, timing_scored=False,
        device_action=False, release_qualified=False, artifact=None)
    previous_environment = dict(os.environ)
    previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, previous_core[1]))
    workspace = None
    try:
        shutil.copyfile(__file__, output / Path(__file__).name)
        shutil.copyfile(PATCH, output / PATCH.name)
        with audio_workspace() as workspace:
            report['owned_workspace'] = str(workspace)
            os.environ.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1',
                ZIG_GLOBAL_CACHE_DIR=str(workspace / 'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace / 'zig-local'),
                PATH=str(args.compiler.absolute().parent) + os.pathsep + previous_environment.get('PATH', ''))
            preserve.BASE = BASE
            sdk = preserve.export_source(workspace, False)
            shutil.copyfile(live_source / bridge.TARGET, sdk / 'plugins/VoxShift/src' / bridge.TARGET)
            include = workspace / 'include58'
            shutil.copytree(candidate_include, include)
            baseline = bridge.bind_role('heap1', sdk, include, shared_pin=PIN,
                candidate_pin=PIN, candidate_headers=built['role']['header_inventory'])
            require(baseline.source_inventory == built['role']['source_inventory'] and
                    baseline.support_inventory == built['role']['support_inventory'] and
                    list(baseline.flags) == built['role']['flags'], 'Qualified heap-only binding differs')
            target = sdk / 'plugins/VoxShift/src' / bridge.TARGET
            before = target.read_text()
            needle = '            AdaptiveVoiceSettings adaptive;\n            adaptive.sampleRate=rate_;\n'
            require(before.count(needle) == 1, 'Expected exactly one consumer adaptive setup point')
            after = before.replace(needle, needle + '            adaptive.yinSelection=VoiceYinSelection::firstThreshold;\n')
            relative = 'plugins/VoxShift/src/' + bridge.TARGET
            expected_patch = 'diff --git a/' + relative + ' b/' + relative + '\n' + ''.join(difflib.unified_diff(
                before.splitlines(keepends=True), after.splitlines(keepends=True), fromfile='a/' + relative, tofile='b/' + relative))
            require(PATCH.read_text() == expected_patch, 'Declared patch does not exactly reconstruct consumer insertion')
            target.write_text(after)
            require(sha256(target) == AFTER, 'Candidate consumer after-hash changed')
            expected_source = json.loads(json.dumps(baseline.source_inventory))
            expected_source[bridge.TARGET] = dict(sha256=AFTER, bytes=target.stat().st_size)
            require(preserve.inventory(sdk / 'plugins/VoxShift/src') == expected_source,
                    'Candidate differs beyond the declared one-line consumer assignment')
            role = bridge.Role('first-threshold-consumer', sdk, include, PIN, baseline.flags,
                               expected_source, baseline.header_inventory, baseline.support_inventory)
            expected_project = workspace / 'project-first-threshold-consumer-default'
            report.update(role=bridge.role_record(role), source_inventory=expected_source,
                sdk_support_inventory=baseline.support_inventory, header_inventory=baseline.header_inventory,
                consumer_before_sha256=baseline.source_inventory[bridge.TARGET]['sha256'], consumer_after_sha256=AFTER,
                public_tracker_sha256=expected_source['AdaptiveVoiceTracker.h']['sha256'],
                renderer_sha256=expected_source['VoxShiftRenderer.h']['sha256'],
                sdk_manifest_sha256=sha256(sdk / 'plugins/VoxShift/plugin.json'), sdk_version_sha256=sha256(sdk / 'VERSION'),
                expected_build_arguments=[str(expected_project), '--target', 'native', '--toolchain', 'zig',
                    '--native-toolchain', 'system', '--zig', str(args.zig_python.absolute()),
                    '--no-presets', '--no-ui', '--no-validate', '--verbose'],
                compiler=dict(path=str(args.compiler.absolute()), sha256=sha256(args.compiler),
                    version=subprocess.check_output([str(args.compiler.absolute()), '--version'], text=True)),
                zig_python=dict(path=str(args.zig_python.absolute()), sha256=sha256(args.zig_python)),
                status='frozen_before_native_sdk_build')
            write_json(output / 'plan.json', report)
            write_json(output / 'result.json', report)
            library, build = bridge.build_sdk_role(role, workspace, output,
                zig_python=args.zig_python, contraction='default')
            require(build['arguments'] == report['expected_build_arguments'], 'Actual SDK arguments differ from frozen plan')
            require(build['metadata'] == built['metadata'] and len(build['metadata']['params']) == 13 and
                    build['metadata']['numPrograms'] == 7, 'Actual SDK13/7/UID metadata changed')
            report.update(build=build, native_metadata_exact_to_qualified_heap_sdk=True,
                          binary_identity=identity.binary_identity(library, 'native'))
            require(preserve.inventory(sdk / 'plugins/VoxShift/src') == expected_source and
                    preserve.inventory(include) == baseline.header_inventory, 'Candidate source/shared bytes mutated')
            ACTIVE.mkdir(parents=True)
            destination = ACTIVE / 'voxshift-native.dylib'
            shutil.copyfile(library, destination)
            require(sha256(destination) == build['library_sha256'], 'Retained native candidate differs')
            report['artifact'] = dict(path=str(destination), sha256=sha256(destination), bytes=destination.stat().st_size,
                reason='Active dependency for actual SDK first-threshold signal/stack/lifecycle tests')
            report['status'] = 'actual_native_first_threshold_consumer_sdk_built_and_bound'
        report['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        report.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            live_source_inventory_unchanged=preserve.inventory(live_source) == built['role']['source_inventory'],
            generated_audio_retained=False, package_or_install_payload_created=False,
            gate65_artifacts_touched=False)
        if report['status'] != 'actual_native_first_threshold_consumer_sdk_built_and_bound' and ACTIVE.exists():
            require(set(p.name for p in ACTIVE.iterdir()) <= {'voxshift-native.dylib'}, 'Unexpected active cleanup content')
            for item in ACTIVE.iterdir():
                require(item.is_file() and not item.is_symlink(), 'Unexpected active cleanup entry')
                item.unlink()
            ACTIVE.rmdir()
            report['failed_partial_active_library_copy_removed'] = True
        write_json(output / 'result.json', report)
        os.environ.clear()
        os.environ.update(previous_environment)
        resource.setrlimit(resource.RLIMIT_CORE, previous_core)


if __name__ == '__main__':
    main()
