"""One root-authorized bounded scalar14 phase using existing DSP Lab tools."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import resource
import shutil
import signal
import sys
import time


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--reviewed-plan-sha256', required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode, 'Use isolated -I -B interpreter')
    output = None
    workspace = None
    record = dict(schema='voxshift-parabolic47-scalar-policy-result-v1', status='preflight', modes={},
                  audio_generated=False, backend_samples_processed=0, device_action=False, timing_scored=False)
    old_handler = signal.getsignal(signal.SIGALRM)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)

    def expired(signum, frame):
        raise TimeoutError('Root-authorized complete60second scalar14 bound exceeded')

    signal.signal(signal.SIGALRM, expired)
    signal.alarm(60)
    resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
    try:
        plan = json.loads(args.plan.read_text())
        require(hashlib.sha256(args.plan.read_bytes()).hexdigest() == args.reviewed_plan_sha256, 'Exact reviewed execution plan required')
        require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == plan['recipe']['sha256'], 'Frozen scalar runner changed')
        output = Path(plan['output'])
        output.mkdir(exist_ok=False)
        from dsp_lab import cpp
        from dsp_lab.provenance import sha256, toolchain, write_json
        from dsp_lab.workspace import audio_workspace
        require(sha256(args.plan) == args.reviewed_plan_sha256, 'Exact reviewed execution plan required')
        require(sha256(__file__) == plan['recipe']['sha256'], 'Frozen scalar runner changed')
        require(sha256(sys.executable) == plan['python']['sha256'], 'Qualified Python changed')
        require(toolchain() == plan['tools'] and sha256(cpp.__file__) == plan['cpp_module_sha256'], 'Qualified tools changed')
        for item in plan['bound_files']:
            require(sha256(item['path']) == item['sha256'], 'Bound source/receipt changed: ' + item['path'])
        receipt = json.loads(Path(plan['provider_receipt']['path']).read_text())
        require(receipt['schema'] == 'dsp-lab-parabolic47-affected-revision-qualification-v1' and
                receipt['status'] == 'affected_tests_passed' and receipt['returncode'] == 0 and
                receipt['identities']['src/dsp_lab/include/dsp_lab/runtime_parabolic_minimum.hpp']['sha256'] == plan['provider_header']['sha256'],
                'Final affected provider qualification missing')
        consumer = json.loads(Path(plan['consumer_plan']['path']).read_text())
        require(consumer['shared_helper_binding']['final_execution_binding_ready'] and
                consumer['shared_helper_binding']['sha256'] == plan['provider_header']['sha256'], 'Consumer final numerical binding not ready')
        require(plan['root_authorized_scalar_phase'] and plan['case_count'] == 14, 'Root scalar-only grant missing')
        spec = importlib.util.spec_from_file_location('scalar47_existing_dependency_bridge', plan['bridge']['path'])
        bridge = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = bridge
        spec.loader.exec_module(bridge)
        preserve = bridge.historical()
        require(preserve.inventory(plan['original_source']) == plan['original_source_inventory'], 'Original source closure changed')
        require(preserve.inventory(plan['original_headers']) == plan['original_header_inventory'], 'Published58 original64 changed')
        record.update(plan_sha256=args.reviewed_plan_sha256, recipe_sha256=plan['recipe']['sha256'],
                      provider_header=plan['provider_header'], provider_receipt=plan['provider_receipt'])
        with audio_workspace() as workspace:
            project = workspace / 'scalar47'
            source = project / 'plugins/VoxShift/src'
            shutil.copytree(plan['original_source'], source)
            for item in plan['consumer_headers']:
                shutil.copyfile(item['path'], source / Path(item['path']).name)
            include = project / 'include'
            shutil.copytree(plan['original_headers'], include)
            shutil.copyfile(plan['provider_header']['path'], include / 'dsp_lab/runtime_parabolic_minimum.hpp')
            require(preserve.inventory(source) == plan['candidate_source_inventory'], 'Copied candidate source closure changed')
            require(preserve.inventory(include) == plan['candidate_header_inventory'], 'Copied65 header closure changed')
            role = bridge.Role('scalar47', project, include, plan['base_shared_pin'], tuple(plan['role_flags']),
                               plan['candidate_source_inventory'], plan['candidate_header_inventory'], {})
            probe = workspace / 'policy_units47.cpp'
            shutil.copyfile(plan['source']['path'], probe)
            for mode in plan['FP_modes']:
                remaining = 60. - (time.monotonic() - started)
                require(remaining > 0., 'Complete scalar phase bound exhausted')
                flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', *plan['role_flags'],
                         '-DVOXSHIFT_PARABOLIC47_POLICY_UNITS=1', *([] if mode == 'production' else ['-ffp-contract=off'])]
                result = cpp.compare_programs(probe, [source, include], [source, include], compiler=plan['compiler']['path'],
                    flags=[*flags, '-MD', '-MF', str(output / (mode + '-replay1.d'))],
                    candidate_flags=[*flags, '-MD', '-MF', str(output / (mode + '-replay2.d'))], timeout=min(15., remaining))
                payloads = []
                for variant in result['variants']:
                    payload = json.loads(variant.pop('stderr'))
                    payloads.append(payload)
                    require(payload['schema'] == 'voxshift-parabolic47-scalar-policy-v1' and payload['case_count'] == 14 and
                            [row['id'] for row in payload['cases']] == plan['case_ids'] and
                            all(row['passed'] and row['assertions'] > 0 for row in payload['cases']), 'Scalar14 contracts incomplete')
                    require(payload['raw_backend_samples_processed'] == 0 and not payload['outer_finite_scan_executed'] and
                            not payload['guidance_or_render_executed'], 'Scalar category scope changed')
                    label = variant['variant']
                    name = mode + '-' + label + '-summary.json'
                    write_json(output / name, payload)
                    variant['scalar_summary_file'] = name
                    dep = output / (mode + ('-replay1.d' if label == 'reference' else '-replay2.d'))
                    variant['dependency_proof'] = bridge.prove_dependencies(dep, role, extra_sources={probe: plan['source']['sha256']})
                    actual = variant['dependency_proof']['actual_dependencies']
                    require('AdaptiveVoiceTracker.h' in actual['source'] and 'dsp_lab/runtime_parabolic_minimum.hpp' in actual['shared'],
                            'Actual isolated consumer/final helper dependency missing')
                    variant['owned_binary_absent'] = not Path(variant['build_argv'][-1]).exists()
                require(result['equal'] and payloads[0] == payloads[1], 'Independent own replay differs')
                record['modes'][mode] = result
                write_json(output / 'result.json', record)
        require(workspace is not None and not workspace.exists(), 'Owned workspace cleanup incomplete')
        require(sha256(args.plan) == args.reviewed_plan_sha256, 'Execution plan changed during phase')
        for item in plan['bound_files']:
            require(sha256(item['path']) == item['sha256'], 'Bound origin changed during phase: ' + item['path'])
        require(preserve.inventory(plan['original_source']) == plan['original_source_inventory'] and
                preserve.inventory(plan['original_headers']) == plan['original_header_inventory'], 'Bound original closure changed during phase')
        record.update(status='all14_scalar_contracts_both_FP_two_own_replays_passed', consumer_or_provider_defaults_changed=False)
    except BaseException as error:
        record.update(status='failure_retained', error=repr(error))
        if hasattr(error, 'stderr'):
            record['failure_stderr'] = str(error.stderr)
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)
        resource.setrlimit(resource.RLIMIT_CORE, old_core)
        record.update(owned_workspace_removed=workspace is not None and not workspace.exists(),
                      elapsed_wall_seconds_not_CPU_measurement=time.monotonic() - started)
        if output is not None:
            if 'write_json' in locals():
                write_json(output / 'result.json', record)
            else:
                (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(dict(status=record['status'], workspace_removed=record['owned_workspace_removed'])))


if __name__ == '__main__':
    main()
