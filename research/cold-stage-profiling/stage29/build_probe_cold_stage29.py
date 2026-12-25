"""Rebuild the exact stage02 and plain probes together; root execution only."""
from pathlib import Path
import json
import os
import subprocess
import sys
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, write_json
from build_cold_stage29 import ident, prepared

OUT = Path(__file__).resolve().parent


def main():
    binding, package, headers, manifest_path = prepared()
    receipt = OUT / 'probe-build-cold-stage29.json'
    if receipt.exists():
        raise FileExistsError(receipt)
    record = {
        'schema': 'voxshift-cold-stage29-probe-build-v1', 'dsp_lab': package,
        'source_binding': ident(OUT / 'source-binding-cold-stage29.json'),
        'preparation_manifest': ident(manifest_path), 'compiler_files': binding['compiler_files'],
        'shared_headers': headers, 'builds': {}, 'fresh_both_roles': True,
        'effective_PATH': os.environ['PATH'],
        'abi': ident(OUT / 'cold_stage02_abi.hpp'),
        'diagnostic_only': True, 'production_cpu_admission': False,
    }
    for role, name in (('uninstrumented', 'alternative_telemetry_probe.cpp'),
                       ('instrumented', 'alternative_telemetry_probe_cold_stage02.cpp')):
        source = OUT / name
        for target in ('native', 'arm64'):
            prepared()
            key = role + '-' + target
            os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(OUT / 'caches' / (key + '-probe-global'))
            os.environ['ZIG_LOCAL_CACHE_DIR'] = str(OUT / 'caches' / (key + '-probe-local'))
            command = ([binding['native_cxx_launch'], '-isystem', binding['mac_sdk'] + '/usr/include/c++/v1']
                       if target == 'native' else
                       [sys.executable, '-m', 'ziglang', 'c++', '-target', 'aarch64-linux-gnu.2.31', '-mcpu=cortex_a55'])
            binary = OUT / ('probe-cold-stage29-' + key)
            command += ['-std=c++17', '-O2', '-I' + str(get_include())]
            if role == 'instrumented':
                command += ['-I' + str(OUT)]
            command += ['-MD', '-MF', str(OUT / ('probe-cold-stage29-' + key + '.d')),
                        str(source), '-o', str(binary)]
            ran = subprocess.run(command, text=True, capture_output=True, timeout=180)
            row = record['builds'][key] = {
                'role': role, 'target': target, 'source': ident(source),
                'effective_PATH': os.environ['PATH'],
                'argv': command, 'returncode': ran.returncode, 'stdout': ran.stdout, 'stderr': ran.stderr,
            }
            if binary.is_file():
                row.update(ident(binary), bytes=binary.stat().st_size)
            write_json(receipt, record)
            if ran.returncode:
                raise RuntimeError('Fresh probe build failed')
            prepared()


if __name__ == '__main__':
    main()
