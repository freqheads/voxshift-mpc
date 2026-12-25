"""Retained routing probe: exact old29/current4 and current4/candidate5 streams.

DSP Lab compare_programs owns compilation, child check=True, full byte comparison
and scratch cleanup. Root executes this source-bound consumer adapter later.
"""
from pathlib import Path
import json
import subprocess
import time
from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import write_json
from interleave30_policy import OUT, STUDY, MANIFEST, READY, ready, bound, ident, build_artifacts


def main():
    ready()
    binding, package = bound()
    build_artifacts()
    output = OUT / 'source-functional30.json'
    if output.exists():
        raise FileExistsError(output)
    manifest = json.loads(MANIFEST.read_text())
    original = Path(manifest['previous29_include'])
    source = OUT / 'fixtures/rolling110_gate_probe.cpp'
    flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic',
             '-DVOXSHIFT_REALTIME_TEST_ACCESS=1']
    report = {'schema': 'voxshift-interleave30-routing-functional-v1', 'study': STUDY,
              'status': 'running', 'passed': False, 'dsp_lab': package,
              'source_binding': ident(OUT / 'source-binding30.json'),
              'execution_binding': ident(READY), 'sdk_build': ident(OUT / 'build30.json'),
              'routing_probe': ident(source), 'started_unix': time.time(), 'comparisons': {},
              'child_process_exit_evidence': 'compare_programs uses subprocess.run(check=True) for every compile and execution; successful return establishes actual exit0, while the helper returns actual build argv and binary hashes.',
              'scope': 'Complete retained routing-probe stdout bytes plus original routing assertions, production/off. This does not replace SDK80, actual-member, ARM, callback, quality or listening qualification.'}
    try:
        for contraction in ('production', 'off'):
            for bridge in ('previous29-to-current4', 'current4-to-candidate5'):
                ready()
                reference_source = Path(binding['source_roots']['previous29' if bridge.startswith('previous29') else 'current'])
                reference_include = original if bridge.startswith('previous29') else get_include()
                reference_definitions = binding['definitions']['timing_reference']
                candidate_definitions = binding['definitions']['timing_reference' if bridge.startswith('previous29') else 'candidate']
                common = flags + (['-ffp-contract=off'] if contraction == 'off' else [])
                result = compare_programs(source, [reference_source, reference_include],
                    [Path(binding['source_roots']['current']), get_include()],
                    compiler=binding['native_cxx_launch'],
                    flags=common + ['-D' + k + '=' + str(v) for k, v in reference_definitions.items()],
                    candidate_flags=common + ['-D' + k + '=' + str(v) for k, v in candidate_definitions.items()], timeout=240)
                entry = {'comparison': result, 'reference_include': str(reference_include),
                         'candidate_include': str(get_include()), 'contraction': contraction,
                         'all_compile_and_run_exits_zero': True, 'helper_workspace_closed': True,
                         'reference_source14': binding['source_files']['previous29' if bridge.startswith('previous29') else 'current'],
                         'candidate_source14': binding['source_files']['current'], 'passed': False}
                report['comparisons'][contraction + '-' + bridge] = entry
                write_json(output, report)
                if len(result['variants']) != 2:
                    raise ValueError('Both complete routing variants are mandatory')
                for row in result['variants']:
                    rows = [json.loads(line) for line in row['stderr'].splitlines()]
                    row['functional'] = rows[-1]
                    row['static_cases'] = rows[:-1]
                    row['actual_compile_exit_zero_via_check_true'] = True
                    row['actual_run_exit_zero_via_check_true'] = True
                    if row['functional'].get('passed') is not True or row['bytes'] <= 0:
                        raise ValueError('Original complete routing fixture assertions failed')
                if result.get('equal') is not True or result.get('first_differing_byte') is not None:
                    raise ValueError('Required full compiled-core/source stream bridge failed')
                entry['passed'] = True
                write_json(output, report)
        report.update(status='passed_complete_production_off_stream_bridges', passed=True,
                      temporary_cleanup='DSP Lab compare_programs audio_workspace scopes closed; no generated binaries or streams retained')
    except BaseException as error:
        report.update(status='failed_retained', passed=False, error=repr(error))
        if isinstance(error, subprocess.CalledProcessError):
            report['failed_child'] = {'argv': error.cmd, 'returncode': error.returncode,
                                      'stdout': repr(error.stdout), 'stderr': repr(error.stderr)}
        raise
    finally:
        report['ended_unix'] = time.time()
        write_json(output, report)
    print(output)


if __name__ == '__main__':
    main()
