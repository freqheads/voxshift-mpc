"""Native02: existing whole-SDK ownership oracle, with qualified heap setup.

Consumes the exact library retained by the successful three-role preservation
bridge. It does not rebuild the SDK, change the original probe, pace callbacks,
install a plugin or establish the MPC loading-crash cause.
"""
from pathlib import Path
import argparse
import importlib.util
import json
import os
import resource
import shutil
import subprocess
import sys
import time

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge-result', type=Path, required=True)
    parser.add_argument('--candidate-python', type=Path, required=True)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(sys.platform == 'darwin' and sys.flags.isolated and sys.dont_write_bytecode
            and not sys.flags.optimize, 'Use native isolated -I -B tools')
    bridge = load('worker41_native02_bridge', HERE/'heap_bridge41.py')
    original = load('worker41_native02_original', HERE/'component41.py')
    require(toolchain()['source_commit'] == bridge.FROZEN_PIN, 'Bound a788 tools required')
    require(subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == BASE,
            'Frozen Git checkpoint changed')
    before = json.loads(args.bridge_result.read_text())
    require(before['status'] == 'all_original17_and20_two_edges_two_fp_complete_exact',
            'Both complete preservation edges/FP recipes must pass first')
    require(before['owned_workspace_removed'] is True and before['binding']['candidate_pin'] == PIN,
            'Published setup pin or successful bridge cleanup missing')
    active = before['active_component_library']
    library = Path(active['path']).absolute()
    require(library.is_relative_to(Path('/private/tmp/voxshift-worker41-loading-active01'))
            and not library.is_symlink() and sha256(library) == active['sha256']
            and library.stat().st_size == active['bytes'], 'Qualified active SDK library differs')
    builds = [b for b in before['builds'] if b['role']['name'] == 'heap1' and b['contraction'] == 'default']
    require(len(builds) == 1 and builds[0]['library_sha256'] == active['sha256'], 'Exact heap SDK build absent')
    built = builds[0]
    require(json.loads((args.bridge_result.parent/active['build_record']).read_text()) == built,
            'Retained SDK build record changed')
    statement = ('import json; from dsp_lab.cpp import get_include; from dsp_lab.provenance import toolchain; '
                 'print(json.dumps(dict(toolchain=toolchain(),include=str(get_include().resolve()))))')
    query = subprocess.run([str(args.candidate_python.absolute()), '-I', '-B', '-c', statement],
                           capture_output=True, text=True, timeout=30)
    query.check_returncode()
    candidate = json.loads(query.stdout)
    require(candidate['toolchain']['source_commit'] == PIN and not candidate['toolchain'].get('editable_install'),
            'Fresh published setup package required')
    include = Path(candidate['include']).resolve(strict=True)
    preserve = bridge.historical()
    require(preserve.inventory(include) == built['role']['header_inventory'], 'Actual candidate headers changed')
    probe = original.PROBE
    failed = json.loads((REPO/'evidence/blocked-pitch/worker41/native01/result.json').read_text())
    require(sha256(probe) == failed['probe_sha256'], 'Original worker probe must remain unchanged')
    output = args.output.resolve()
    require(output.is_relative_to(REPO/'evidence/blocked-pitch/worker41') and not output.exists(),
            'Fresh Worker41 evidence child required')
    output.mkdir(parents=True)
    report = dict(schema='voxshift-worker41-native02-heap-oracle-v1', status='preflight',
        started_unix=time.time(), argv=sys.argv, wrapper_sha256=sha256(__file__),
        bridge_helper_sha256=sha256(bridge.__file__), original_recipe_sha256=sha256(original.__file__),
        probe_sha256=sha256(probe), prior_failure_preserved=True, source_checkpoint=BASE,
        shared_pin=PIN, sdk_library=active, sdk_build=built, candidate_install=candidate,
        bridge_result=dict(path=str(args.bridge_result), sha256=sha256(args.bridge_result)), captures=[],
        fixed_queued_frames=128, functional_oracle_only=True, timing_scored=False,
        publication_time=None, publication_slack=None, device_action=False, release_qualified=False)
    original_environment = dict(os.environ)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
    workspace = None
    try:
        for path in (Path(__file__), probe):
            shutil.copyfile(path, output/path.name)
        with audio_workspace() as workspace:
            preserve.BASE = BASE
            sdk = preserve.export_source(workspace, False)
            shutil.copyfile(REPO/'plugins/VoxShift/src'/bridge.TARGET,
                            sdk/'plugins/VoxShift/src'/bridge.TARGET)
            role = bridge.bind_role('heap1', sdk, include, shared_pin=PIN,
                candidate_pin=PIN, candidate_headers=built['role']['header_inventory'])
            rebound = bridge.role_record(role)
            for key in ('source_inventory', 'header_inventory', 'support_inventory', 'flags', 'shared_pin'):
                require(rebound[key] == built['role'][key], 'Re-exported SDK closure differs: '+key)
            exported = sdk/'research/blocked-pitch/worker41'/probe.name
            exported.parent.mkdir(parents=True, exist_ok=True)
            require(not exported.exists(), 'Unexpected historical Worker41 probe in frozen export')
            shutil.copyfile(probe, exported)
            binary = workspace/'whole-worker41-native02'
            depfile = output/'probe.d'
            command = [str(args.compiler.absolute()), '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                '-I'+str(include), '-MD', '-MF', str(depfile), str(exported), '-o', str(binary)]
            run = subprocess.run(command, capture_output=True, text=True, timeout=120)
            report['probe_build'] = dict(argv=command, returncode=run.returncode,
                stdout=run.stdout, stderr=run.stderr)
            write_json(output/'result.json', report)
            run.check_returncode()
            report['probe_build'].update(binary_sha256=sha256(binary), dependencies=
                bridge.prove_dependencies(depfile, role, extra_sources={exported: sha256(probe)}))
            bench = original.load(REPO/'research/blocked-pitch/opt40/bench40.py', 'native02_original_bench')
            factory = bench.fixture()
            cases = bench.cases()
            report['cases'] = cases
            write_json(output/'plan.json', report)
            for case in cases:
                source = factory.source(case)
                require(source.shape == (case['frames'], 2) and source.dtype == np.dtype('<f4'),
                        'Frozen source shape/type changed')
                transport = np.concatenate([source, np.zeros((128, 2), dtype='<f4')])
                for replay in ([False, True] if case['id'] == cases[0]['id'] else [False]):
                    expected_alias = None
                    for alias in (False, True):
                        label = case['id']+('-replay' if replay else '-fixed')+('-alias' if alias else '-separate')
                        metadata = workspace/(label+'.json')
                        row = dict(id=label, source_sha256=original.digest(source),
                            transport_sha256=original.digest(transport), alias=alias, replay=replay, status='started')
                        report['captures'].append(row)
                        write_json(output/'result.json', report)
                        pcm = render_float32([binary, library, metadata, str(case['pitch']), str(case['formant']),
                            str(int(alias)), str(int(replay)), 'ORACLE_ONLY'], transport, timeout=120)
                        meta = json.loads(metadata.read_text())
                        row['metadata'] = preserve.compressed_json(output/(label+'.metadata.json.gz'), meta)
                        row.update(original.validate(meta, case, alias, replay))
                        require(not np.any(pcm[:128].view('<u4')), 'Prefill must be exactly128 positive zeros')
                        digest = original.digest(pcm)
                        require(expected_alias is None or digest == expected_alias, 'Complete alias output differs')
                        expected_alias = digest
                        row.update(status='complete', complete_output_sha256=digest,
                            complete_output_frames=len(pcm), final_drain_retained=True)
                        write_json(output/'result.json', report)
                        del pcm, meta
            require(len(report['captures']) == 10, 'Original ten-capture grid changed')
            require(sha256(library) == active['sha256'], 'Active SDK library changed')
            report['status'] = 'ten_native02_component_oracles_complete_exact'
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        raise
    finally:
        report.update(ended_unix=time.time(), owned_workspace_removed=workspace is not None and not workspace.exists(),
            generated_audio_retained=False, probe_binary_retained=False, active_library_retained_for_loading_test=True)
        write_json(output/'result.json', report)
        os.environ.clear()
        os.environ.update(original_environment)
        resource.setrlimit(resource.RLIMIT_CORE, old_core)


if __name__ == '__main__':
    main()
