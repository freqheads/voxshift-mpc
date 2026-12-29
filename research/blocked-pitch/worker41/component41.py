"""Default-off Worker41 native functional component recipe; no timing/device API.

Build the frozen Opt40 complete SDK with its exact qualified production closure,
then exercise the new whole-SDK worker probe against its own fresh serial SDK.
Outside-callback oracle synchronization makes this a correctness experiment.
"""
from pathlib import Path
import argparse
import contextlib
import importlib.util
import json
import os
import resource
import shlex
import shutil
import subprocess
import sys
import time

import numpy as np
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

REPO = Path(__file__).resolve().parents[3]
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
OWN = REPO / 'evidence/blocked-pitch/worker41'
PROBE = Path(__file__).with_name('whole_worker41_probe.cpp')
HOST = REPO / 'scripts/host-sim/host_sim.cpp'
FROZEN = REPO / 'evidence/blocked-pitch/opt40/preservation01/runs/combined01/plan.json'
COMPOSITION = REPO / 'evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(value):
    import hashlib
    return hashlib.sha256(np.ascontiguousarray(value, dtype='<f4').tobytes()).hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def support_dependencies(dep, sdk, project, include, record, *, probe):
    """Bind the VoxShift host/framework support selected by this exact build."""
    found = {}
    shared = {}
    for token in shlex.split(dep.read_text().replace('\\\n', ' ').partition(':')[2]):
        path = Path(token).resolve(strict=True)
        require(not path.is_relative_to(REPO), 'Live-root dependency escaped frozen export: '+str(path))
        if path.is_relative_to(include):
            relative = str(path.relative_to(include))
            require(relative in record['header_inventory'] and sha256(path) == record['header_inventory'][relative]['sha256'],
                    'Shared dependency differs: '+str(path))
            shared[relative] = dict(path=str(path), sha256=sha256(path))
        elif 'dsp_lab' in path.parts:
            raise ValueError('Shared dependency escaped selected include: '+str(path))
        elif path.is_relative_to(sdk):
            relative = path.relative_to(sdk)
            if relative == Path('research/blocked-pitch/worker41/whole_worker41_probe.cpp'):
                require(probe and sha256(path) == record['probe_sha256'], 'Exported probe changed')
            else:
                root, name = relative.parts[0], str(Path(*relative.parts[1:]))
                require(root in record['sdk_snapshot'] and name in record['sdk_snapshot'][root] and
                    sha256(path) == record['sdk_snapshot'][root][name]['sha256'], 'Exported support differs: '+str(path))
            found[str(relative)] = dict(path=str(path), sha256=sha256(path))
        elif path.is_relative_to(project/'src'):
            relative = str(path.relative_to(project/'src'))
            require(relative in record['source_inventory'] and sha256(path) == record['source_inventory'][relative]['sha256'],
                    'Actual compiled production source differs')
        elif path.name.startswith('mpc_') or path.name == 'host_sim.cpp':
            raise ValueError('SDK support header escaped frozen export: '+str(path))
    required = {'scripts/host-sim/host_sim.cpp', 'framework/mpc_vst2_abi.h', 'framework/mpc_mpe.h'} if probe else {'framework/mpc_plugin.h'}
    require(required <= set(found), 'Required actual support dependency missing: '+repr(required-set(found)))
    require(shared, 'Actual selected DSP Lab dependency proof missing')
    return dict(depfile_sha256=sha256(dep), all_support_in_frozen_sdk=True, all_shared_in_selected_pin=True,
        actual_support_dependencies=found, actual_shared_dependencies=shared)


def validate(meta, case, alias, replay):
    jobs = case['callbacks']
    require(meta['status'] == 'complete_exact_functional_oracle', 'Component failed')
    require(meta['functional_oracle_only'] and not meta['paced'] and not meta['timing_scored'], 'Scope changed')
    require(meta['in_place'] == alias and meta['ordered_component_replay'] == replay, 'Replay/alias changed')
    require(meta['rate'] == 44100 and meta['block'] == 128 and meta['queued_frames'] == 128 and
            meta['initial_zero_frames'] == 128 and meta['explicit_drain_frames'] == 128, 'Latency/frame contract changed')
    require(meta['expected_jobs'] == meta['delivered_jobs'] == jobs and
            meta['missing_jobs'] == meta['wrong_response_jobs'] == meta['input_failures'] == 0, 'Missing/invalid audio')
    require(meta['empty_output_rejected'] and meta['wrong_identity_rejected'] and
            meta['forced_unpublished_negative'] == dict(separate_episode=True, expected_failed_due_jobs=1,
                callback_waited=False, empty_rejected=True), 'Negative controls did not reject')
    require(meta['publication_time'] is None and meta['publication_to_receive_slack'] is None, 'Invented publication time')
    require(not meta['ownership_unresolved'] and meta['teardown_errors'] == [], 'SDK ownership unresolved')
    require(len(meta['callbacks']) == jobs+1 and len(meta['rows']) == jobs, 'Missing cold/quiet/drain rows')
    for i, callback in enumerate(meta['callbacks']):
        require(callback == dict(index=i, expected_job=i-1, submitted_job=i if i < jobs else -1,
            prefill=i == 0, drain=i == jobs, delivered=True, callback_cost=None,
            deadline_acceptance=None), 'Callback source accounting changed')
    for i, row in enumerate(meta['rows']):
        require(row['command'] == 1 and not row['sdk_closed'] and row['job'] == i and row['source_frame'] == i*128 and row['episode'] == row['configuration'] == 1 and
                row['reset_action_generation'] == int(replay and i >= 96) and row['actual_engine_reset_epoch'] is None and
                row['frames'] == 128 and row['status'] == 0 and row['controls_exact'] and row['pcm_exact'], 'Invalid source row')
        require(len(row['accepted_before']) == 8 and len(row['accepted_after']) == 13, 'Control readbacks missing')
        require(row['fp_before'] == row['fp_after'] == meta['caller_fp_before'], 'Worker FP controls changed')
        require(row['publication_time'] is None and row['publication_to_receive_slack'] is None, 'Publication gap concealed')
    require(meta['caller_fp_before'] == meta['caller_fp_after'] == meta['worker_init_fp_before'] ==
            meta['worker_init_fp_after'] == meta['worker_shutdown_fp_before'] == meta['worker_shutdown_fp_after'], 'Setup/shutdown FP changed')
    counters = meta['worker_counters']
    require(counters['submitted'] == counters['received'] == counters['processed'] == counters['published'] == jobs+2,
            'Transport lost audio/control commands')
    require(counters['input_full'] == counters['stopped_submissions'] == counters['output_full_drops'] ==
            counters['processor_errors'] == 0, 'Transport failed')
    negative = meta['negative_raw_counters']
    require(negative['submitted'] == negative['received'] == negative['processed'] == negative['published'] == 3 and
            negative['empty_receives'] >= 1 and negative['input_full'] == negative['output_full_drops'] ==
            negative['processor_errors'] == 0, 'Gated negative episode accounting changed')
    require([x['command'] for x in meta['negative_episode_rows']] == [0, 1, 2] and
            [x['sdk_closed'] for x in meta['negative_episode_rows']] == [False, False, True], 'Negative lifecycle rows missing')
    # empty_receives includes retained CONTROL-ONLY polling, not callback misses.
    return dict(jobs=jobs, frames=jobs*128, exact_pcm=True, exact_all13_source_readbacks=True,
                callback_rows=len(meta['callbacks']), worker_rows=len(meta['rows']), negative_controls_rejected=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--zig-python', type=Path, required=True)
    args = parser.parse_args()
    require(not sys.flags.optimize, 'Python assertions must not be disabled')
    out = args.output.resolve()
    require(out.is_relative_to(OWN) and out != OWN, 'Use a fresh evidence/blocked-pitch/worker41 child')
    out.mkdir(parents=True, exist_ok=False)
    original_env = dict(os.environ)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
    workspace = None
    record = dict(schema='voxshift-worker41-native-component-v1', status='preflight',
        default_off=True, arguments=sys.argv, started_unix=time.time(), source_checkpoint=BASE,
        shared_pin=PIN, recipe_sha256=sha256(__file__), probe_sha256=sha256(PROBE),
        host_sha256=sha256(HOST), frozen_plan_sha256=sha256(FROZEN), builds={}, captures=[],
        timing_scored=False, device_action=False, publication_time='UNKNOWN',
        scope='Fresh whole-SDK worker native functional oracle only; no production adapter, CPU/deadline, MPC project or listening claim')
    try:
        require(sys.platform == 'darwin', 'First approved component is native macOS')
        tools = toolchain()
        require(tools['source_commit'] == PIN and not tools.get('editable_install'), 'Use fresh immutable a788 environment')
        require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
                'Source checkpoint changed')
        include = get_include().resolve(strict=True)
        preserve = load(REPO/'research/blocked-pitch/opt40/preserve40.py', 'worker41_preserve40')
        bench = load(REPO/'research/blocked-pitch/opt40/bench40.py', 'worker41_bench40')
        original = bench.fixture()
        frozen = json.loads(FROZEN.read_text())
        source_inventory = preserve.inventory(REPO/'plugins/VoxShift/src')
        header_inventory = preserve.inventory(include)
        require(len(source_inventory) == 16 and source_inventory == frozen['source_snapshot'], 'Qualified16 production files changed')
        require(len(header_inventory) == 64 and header_inventory == frozen['shared_header_inventories']['candidate'],
                'Qualified64 shared headers changed')
        definitions = json.loads(COMPOSITION.read_text())['roles']['zero-final']['flags']
        require(len(definitions) == 28, 'Qualified28 composition changed')
        flags = [*definitions, '-DVOXSHIFT_HOST_PROFILE=0', '-DVOXSHIFT_HYBRID_ANALYSIS_WORKER=0',
                 '-DVOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=1']
        require(flags == frozen['role_definitions']['candidate'], 'Qualified complete closure changed')
        record.update(toolchain=tools, source_inventory=source_inventory, header_inventory=header_inventory,
            flags=flags, compiler=dict(path=str(args.compiler.resolve()), sha256=sha256(args.compiler),
                version=subprocess.check_output([str(args.compiler), '--version'], text=True)),
            helper_sha256=sha256(preserve.__file__), cases=bench.cases(),
            comparison=dict(complete_unfitted_pcm_bits=True, declared_offset=128, prefix_zero_frames=128,
                final_drain_frames=128, all_source_aligned_parameters=True, no_excluded_rows=True,
                oracle_sync='control thread consumes into staging before callback; never timing proof'))
        write_json(out/'plan.json', record)
        shutil.copyfile(PROBE, out/PROBE.name)
        shutil.copyfile(__file__, out/Path(__file__).name)
        shutil.copyfile(PROBE.with_name('PROSPECTIVE_PLAN.md'), out/'PROSPECTIVE_PLAN.md')
        with audio_workspace() as workspace:
            os.environ.update(PIP_NO_INDEX='1', PYTHONDONTWRITEBYTECODE='1',
                ZIG_GLOBAL_CACHE_DIR=str(workspace/'zig-global'), ZIG_LOCAL_CACHE_DIR=str(workspace/'zig-local'),
                PATH=str(args.compiler.absolute().parent)+os.pathsep+original_env.get('PATH', ''))
            # Reuse the existing safe source exporter with an explicit immutable
            # base override; export exact current checkpoint, not working files.
            preserve.BASE = BASE
            sdk = preserve.export_source(workspace, False)
            require(preserve.inventory(sdk/'plugins/VoxShift/src') == source_inventory, 'Exported source differs')
            record['sdk_snapshot'] = {name: preserve.inventory(sdk/name) for name in ['framework', 'scripts']}
            require(record['sdk_snapshot'] == frozen['sdk_snapshot'], 'Qualified SDK support closure changed')
            require(sha256(sdk/'scripts/host-sim/host_sim.cpp') == record['host_sha256'], 'Frozen host copy differs')
            exported_probe = sdk/'research/blocked-pitch/worker41'/PROBE.name
            exported_probe.parent.mkdir(parents=True)
            shutil.copyfile(PROBE, exported_probe)
            require(sha256(exported_probe) == record['probe_sha256'], 'Probe export differs')
            record['exported_probe'] = dict(path=str(exported_probe), sha256=sha256(exported_probe), unchanged=True)
            project = workspace/'project'
            shutil.copytree(sdk/'plugins/VoxShift/src', project/'src')
            shutil.copyfile(sdk/'plugins/VoxShift/plugin.json', project/'plugin.json')
            dep = out/'library-native.d'
            arguments = [str(project), '--target', 'native', '--toolchain', 'zig', '--native-toolchain', 'system',
                '--zig', str(args.zig_python.absolute()), '--no-presets', '--no-ui', '--no-validate', '--verbose']
            extra = [*flags, '-I'+str(include)]
            record['builds']['sdk'] = dict(arguments=arguments, extra_flags=extra)
            write_json(out/'result.json', record)
            with (out/'sdk-build.log').open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=extra,
                    target_flags={'native': ['-MD', '-MF', str(dep)]})
            require(code == 0, 'Actual SDK native build failed')
            library = project/'build/native/voxshift.dylib'
            parameters = json.loads((project/'build/params.json').read_text())
            require(len(parameters['params']) == 13 and parameters['numPrograms'] == 7, 'Actual13/7 metadata changed')
            write_json(out/'parameters.json', parameters)
            record['builds']['sdk'].update(returncode=code, library_sha256=sha256(library),
                dependencies=preserve.dependencies(dep, include, header_inventory), parameters13_programs7=True,
                support_dependencies=support_dependencies(dep, sdk, project, include, record, probe=False))
            executable = workspace/'whole-worker41-probe'
            probe_dep = out/'probe.d'
            command = [str(args.compiler), '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                '-I'+str(include), '-MD', '-MF', str(probe_dep), str(exported_probe), '-o', str(executable)]
            compiled = subprocess.run(command, capture_output=True, text=True, timeout=120)
            record['builds']['probe'] = dict(argv=command, returncode=compiled.returncode,
                stdout=compiled.stdout, stderr=compiled.stderr)
            write_json(out/'result.json', record)
            compiled.check_returncode()
            record['builds']['probe'].update(binary_sha256=sha256(executable), dependency_sha256=sha256(probe_dep),
                support_dependencies=support_dependencies(probe_dep, sdk, project, include, record, probe=True))
            # Every positive run owns a fresh serial and worker SDK. All WAV/PCM
            # arrays and binaries remain disposable in this shared workspace.
            cases = bench.cases()
            for case in cases:
                source = original.source(case)
                require(source.shape == (case['frames'], 2) and source.dtype == np.dtype('<f4'), 'Frozen source shape/type differs')
                transport = np.concatenate([source, np.zeros((128, 2), dtype='<f4')])
                for replay in ([False, True] if case['id'] == cases[0]['id'] else [False]):
                    expected_alias = None
                    for alias in [False, True]:
                        label = case['id']+('-replay' if replay else '-fixed')+('-alias' if alias else '-separate')
                        meta_path = out/(label+'.json')
                        observation = dict(id=label, source_sha256=digest(source), transport_sha256=digest(transport),
                            input_frames=len(source), ignored_explicit_drain_sentinel_frames=128,
                            alias=alias, replay=replay, status='started')
                        record['captures'].append(observation)
                        write_json(out/'result.json', record)
                        audio = render_float32([executable, library, meta_path, str(case['pitch']), str(case['formant']),
                            str(int(alias)), str(int(replay)), 'ORACLE_ONLY'], transport, timeout=120)
                        meta = json.loads(meta_path.read_text())
                        observation.update(validate(meta, case, alias, replay))
                        require(not np.any(audio[:128].view('<u4')), 'Declared prefill must be positive zero bits')
                        output_hash = digest(audio)
                        if expected_alias is None:
                            expected_alias = output_hash
                        else:
                            require(output_hash == expected_alias, 'Complete separate/alias audio differs')
                        observation.update(status='complete', complete_output_sha256=output_hash,
                            complete_output_frames=len(audio), final_drain_retained=True, metadata_sha256=sha256(meta_path))
                        write_json(out/'result.json', record)
            require(len(record['captures']) == 10, 'Prospective ten-capture component grid changed')
            require(preserve.inventory(REPO/'plugins/VoxShift/src') == source_inventory and preserve.inventory(include) == header_inventory,
                    'A bound source origin changed')
            record.update(status='ten_native_component_oracles_complete_exact', source_origins_unchanged=True,
                native_sdk_build_actual=True, performance_qualified=False, integration_qualified=False)
        record['owned_workspace_removed'] = not workspace.exists()
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        raise
    finally:
        record.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            generated_audio_retained=False, binaries_retained=False)
        write_json(out/'result.json', record)
        os.environ.clear(); os.environ.update(original_env)
        resource.setrlimit(resource.RLIMIT_CORE, old_core)


if __name__ == '__main__':
    main()
