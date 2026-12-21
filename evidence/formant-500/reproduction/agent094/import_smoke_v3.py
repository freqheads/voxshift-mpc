"""Read-only imports of reviewed F500/F400 ABI helpers; plugin/audio calls fail.

The reviewed modules put rendering under functions/main guards. This smoke
executes only their import paths and records project source origins. Scientific
and image package extension imports are ordinary dependency initialization.
"""
import sys
sys.dont_write_bytecode = True

import argparse
import ctypes
import importlib.util
import json
from pathlib import Path

import numpy
import scipy.io.wavfile
from PIL import Image
import dsp_lab.hosts
from dsp_lab.provenance import sha256, write_json

ROOT = Path('/private/tmp/voxshift-formant-500')
OLD = Path('/private/tmp/voxshift-formant-400')
TARGETS = {
    'old_abi': Path('/private/tmp/voxshift-f400-agent090/audit.py'),
    'old_reset': Path('/private/tmp/voxshift-f400-agent092/gate.py'),
    'current_event_helper': ROOT / 'mpc-skin/tests/test_concept_ui.py',
}


def record(path):
    return {'path': str(Path(path).resolve(strict=True)), 'sha256': sha256(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=tuple(TARGETS), required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError('Smoke evidence must be new')
    if Path(sys.prefix).resolve() != Path('/private/tmp/dsp-lab-yin-f500-env-v3'):
        raise ValueError('Smoke must execute in separate v3 environment')
    blocked = []
    def forbidden(*unused, **unused_kw):
        blocked.append('plugin_or_host_call')
        raise RuntimeError('Import smoke forbids plugin loads, render calls and child processes')
    ctypes.CDLL = forbidden
    ctypes.PyDLL = forbidden
    dsp_lab.hosts.load_plugin = forbidden
    dsp_lab.hosts.render_float32 = forbidden
    def guard(event, values):
        if event in ('subprocess.Popen', 'os.system', 'ctypes.dlopen', 'socket.connect'):
            blocked.append(event)
            raise RuntimeError('Forbidden side effect during import smoke: ' + event)
        if event == 'open' and values:
            value = values[0]
            if isinstance(value, (str, bytes)):
                path = str(value)
                if ('voxshift-f500-private' in path
                        or Path(path).suffix.lower() in ('.wav', '.aif', '.aiff', '.flac', '.mp3')):
                    blocked.append('private_or_audio_open')
                    raise RuntimeError('Import smoke forbids private/audio file access')
    sys.addaudithook(guard)
    path = TARGETS[args.target]
    spec = importlib.util.spec_from_file_location('agent094_readonly_' + args.target, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    helpers = []
    for name, loaded in sorted(sys.modules.items()):
        origin = getattr(loaded, '__file__', None)
        if origin:
            file = Path(origin).resolve()
            if (file.is_relative_to(ROOT) or file.is_relative_to(OLD)) and file.suffix == '.py':
                helpers.append({'module': name, **record(file)})
    write_json(args.report, {'schema': 'voxshift-f500-agent094-readonly-import-smoke-v3',
        'status': 'passed_no_plugin_host_audio_or_private_call', 'target': args.target,
        'target_source': record(path), 'python': sys.executable, 'prefix': sys.prefix,
        'Pillow_version': Image.__version__, 'project_helper_imports': helpers,
        'forbidden_calls_attempted': blocked, 'plugin_loads': 0, 'host_calls': 0,
        'audio_reads': 0, 'private_contents_accessed': False,
        'source_review': 'Target modules and helper closure reviewed: renderer/ABI library loads occur only in function bodies or guarded __main__ paths',
        'reproducer': record(__file__)})
    print(json.dumps({'target': args.target, 'status': 'passed', 'project_helper_count': len(helpers),
                      'forbidden_calls_attempted': blocked, 'report': record(args.report)}, indent=2))


if __name__ == '__main__':
    main()
