"""Compile the retained telemetry probe and actual-member witness; never execute.

SDK source/build evidence must exist first. Root owns subsequent native and ARM
process windows, quality admission and exact-owned transport/cleanup.
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import write_json
from build_sdk30 import OUT, prepared, ident, source_map


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kind', choices=('probe', 'witness'), required=True)
    parser.add_argument('--contraction', choices=('production', 'off'), default='production')
    args = parser.parse_args()
    if args.kind == 'probe' and args.contraction != 'production':
        parser.error('The ordinary telemetry probe uses production settings only')
    binding, package, headers, versions = prepared()
    sdk_build = json.loads((OUT / 'build30.json').read_text())
    if sdk_build['status'] != 'built-standard-sdk-no-audio-no-timing' or sdk_build['dsp_lab'] != package or sdk_build['source_binding'] != ident(OUT / 'source-binding30.json'):
        raise ValueError('Fresh matching source-bound SDK builds required first')
    receipt = OUT / (args.kind + '-build30-' + args.contraction + '.json')
    if receipt.exists():
        raise FileExistsError(receipt)
    (OUT / 'binaries').mkdir(exist_ok=True)
    record = {'schema': 'voxshift-interleave30-probe-witness-build-v1',
              'status': 'building', 'kind': args.kind, 'contraction': args.contraction,
              'dsp_lab': package, 'source_binding': ident(OUT / 'source-binding30.json'),
              'sdk_build': ident(OUT / 'build30.json'), 'shared_headers': headers,
              'compiler_files': binding['compiler_files'], 'tool_versions': versions,
              'effective_PATH': os.environ['PATH'], 'builder': ident(Path(__file__)), 'builds': {}}
    source = OUT / ('alternative_telemetry_probe.cpp' if args.kind == 'probe' else 'fixtures/engine30.cpp')
    record['source'] = ident(source)
    try:
        variants = ('probe',) if args.kind == 'probe' else ('timing_reference', 'candidate')
        for role in variants:
            for target in ('native', 'arm64'):
                prepared()
                prefix = [binding['native_cxx_launch']] if target == 'native' else [
                    sys.executable, '-m', 'ziglang', 'c++', '-target', 'aarch64-linux-gnu.2.31', '-mcpu=cortex_a55']
                binary = OUT / 'binaries' / (args.kind + '-' + role + '-' + args.contraction + '-' + target)
                flags = ['-std=c++17', '-O2', '-I' + str(get_include())]
                if args.contraction == 'off':
                    flags += ['-ffp-contract=off']
                if args.kind == 'witness':
                    built_source = Path(sdk_build['projects'][role]['path']) / 'src'
                    if source_map(built_source) != binding['source_files']['current']:
                        raise ValueError('Actual built current14 changed')
                    flags += ['-DVOXSHIFT_REALTIME_TEST_ACCESS=1', '-I' + str(built_source)]
                    flags += ['-D' + key + '=' + str(value) for key, value in binding['definitions'][role].items()]
                command = prefix + flags + ['-MD', '-MF', str(binary) + '.d', str(source), '-o', str(binary)]
                os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(OUT / 'caches' / (args.kind + '-global'))
                os.environ['ZIG_LOCAL_CACHE_DIR'] = str(OUT / 'caches' / (args.kind + '-local'))
                ran = subprocess.run(command, capture_output=True, text=True, timeout=240)
                row = {'argv': command, 'returncode': ran.returncode, 'stdout': ran.stdout,
                       'stderr': ran.stderr, 'effective_PATH': os.environ['PATH']}
                if binary.is_file():
                    row['binary'] = ident(binary)
                record['builds'][role + '-' + target] = row
                write_json(receipt, record)
                if ran.returncode:
                    raise RuntimeError('Probe/witness build failed')
        record['status'] = 'built-not-executed'
    except Exception as error:
        record.update(status='failed-retained', error=repr(error))
        raise
    finally:
        write_json(receipt, record)


if __name__ == '__main__':
    main()
