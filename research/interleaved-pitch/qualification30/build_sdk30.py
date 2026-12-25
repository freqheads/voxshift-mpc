"""Build three frozen SDK partners with published30; root execution only.

The original17 COMMON5 quality reference and current full-selector4 timing
reference are distinct. This recipe adds no audio host, transport or metric.
"""
from pathlib import Path
import contextlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys

from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json

OUT = Path(__file__).resolve().parent
PIN = '8a2b8359943843c3a99485769f4d340724faedc1'
ROLES = ('quality_reference', 'timing_reference', 'candidate')


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def source_map(path):
    return {p.name: sha256(p) for p in sorted(Path(path).iterdir()) if p.is_file()}


def prepared():
    binding = json.loads((OUT / 'source-binding30.json').read_text())
    manifest = json.loads((OUT / 'preparation-manifest30.json').read_text())
    package = toolchain()
    if package != binding['dsp_lab'] or package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Fresh noneditable immutable published30 environment required')
    if get_include().resolve() != Path(binding['installed_include']).resolve():
        raise ValueError('Actual installed include location changed')
    for name, digest in manifest['files'].items():
        if sha256(OUT / name) != digest:
            raise ValueError('Frozen preparation file changed: ' + name)
    for name, target in binding['sdk_source_links'].items():
        if (OUT / name).resolve(strict=True) != Path(target).resolve(strict=True):
            raise ValueError('Frozen SDK source link changed: ' + name)
    headers = source_map(get_include() / 'dsp_lab')
    if len(headers) != 59 or headers != binding['shared_headers']:
        raise ValueError('Exact installed59-header closure changed')
    for row in (*binding['external_source_files'].values(), *binding['compiler_files'].values()):
        if ident(row['path']) != row:
            raise ValueError('Bound source/tool changed: ' + row['path'])
    for name, path in binding['source_roots'].items():
        if source_map(path) != binding['source_files'][name] or len(binding['source_files'][name]) != 14:
            raise ValueError('Frozen consumer14 changed: ' + name)
    full4 = json.loads((OUT / binding['roles']['timing_reference']['definitions']).read_text())
    full5 = json.loads((OUT / binding['roles']['candidate']['definitions']).read_text())
    if len(full4) != 27 or full4['VOXSHIFT_RESEARCH_PITCH_BACKEND'] != 4 or full5 != dict(full4, VOXSHIFT_RESEARCH_PITCH_BACKEND=5):
        raise ValueError('Full27 may differ only by selector4-to5')
    if ident(sys.executable) != binding['compiler_files']['python'] or platform.python_version() != binding['tool_versions']['python']:
        raise ValueError('Actual Python launch/version changed')
    spec = importlib.util.find_spec('ziglang')
    if spec is None or spec.origin is None:
        raise ValueError('Bound existing Zig module required; no bootstrap')
    zig_root = Path(spec.origin).parent
    for key, path in (('ziglang_init', spec.origin), ('ziglang_main', zig_root / '__main__.py'), ('zig', zig_root / 'zig')):
        if ident(path) != binding['compiler_files'][key]:
            raise ValueError('Actual Zig module/executable resolution changed')
    prefix = binding['environment_bin']
    os.environ['PATH'] = os.pathsep.join([prefix, *[p for p in os.environ.get('PATH', '').split(os.pathsep) if p != prefix]])
    launch = shutil.which('c++')
    if launch != binding['native_cxx_launch'] or ident(launch) != binding['compiler_files']['native_wrapper']:
        raise ValueError('Actual native compiler PATH/launch changed')
    xcrun = shutil.which('xcrun')
    if xcrun is None or ident(xcrun) != binding['compiler_files']['xcrun']:
        raise ValueError('Actual xcrun PATH resolution changed')
    if subprocess.check_output([xcrun, '--show-sdk-path'], text=True).strip() != binding['mac_sdk']:
        raise ValueError('Actual macOS SDK selection changed')
    if ident(subprocess.check_output([xcrun, '--find', 'clang++'], text=True).strip()) != binding['compiler_files']['clang']:
        raise ValueError('Actual Clang resolution changed')
    versions = {
        'native_cxx': subprocess.check_output([launch, '--version'], text=True),
        'zig': subprocess.check_output([str(zig_root / 'zig'), 'version'], text=True).strip(),
        'python': platform.python_version(),
    }
    if versions['native_cxx'] != binding['tool_versions']['native_cxx_version_stdout'] or versions['zig'] != binding['tool_versions']['zig']:
        raise ValueError('Actual compiler versions changed')
    return binding, package, headers, versions


def main():
    binding, package, headers, versions = prepared()
    receipt = OUT / 'build30.json'
    if receipt.exists():
        raise FileExistsError(receipt)
    record = {
        'schema': 'voxshift-interleave30-sdk-build-v1', 'status': 'building',
        'dsp_lab': package, 'source_binding': ident(OUT / 'source-binding30.json'),
        'preparation_manifest': ident(OUT / 'preparation-manifest30.json'),
        'consumer_source_anchor': binding['consumer_source_anchor'],
        'shared_headers': headers, 'compiler_files': binding['compiler_files'],
        'tool_versions': versions, 'effective_PATH': os.environ['PATH'],
        'projects': {}, 'builder': ident(Path(__file__)),
        'scope': 'Fresh standard SDK native/ARM builds and ordinary metadata inspection only; no audio/timing admission',
    }
    (OUT / 'dependencies').mkdir(exist_ok=False)
    try:
        for role in ROLES:
            prepared()
            config = binding['roles'][role]
            definitions = json.loads((OUT / config['definitions']).read_text())
            if definitions != binding['definitions'][role]:
                raise ValueError('Frozen role definitions changed')
            project = OUT / 'projects30' / role
            project.mkdir(parents=True, exist_ok=False)
            shutil.copytree(binding['source_roots'][config['source']], project / 'src')
            shutil.copyfile(OUT / 'plugin.json', project / 'plugin.json')
            sdk = OUT / 'sdk' / role
            helper = binding['external_source_files']['sdk_host_helper']
            helper_out = sdk / '.sdk-tools' / 'host_sim'
            helper_out.parent.mkdir(parents=True, exist_ok=False)
            shutil.copy2(helper['path'], helper_out)
            os.utime(helper_out, None)
            if sha256(helper_out) != helper['sha256']:
                raise ValueError('Bound SDK metadata helper copy changed')
            if helper_out.stat().st_mtime < (sdk / 'scripts/host-sim/host_sim.cpp').stat().st_mtime:
                raise ValueError('Helper timestamps would trigger an unbound helper rebuild')
            os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(OUT / 'caches' / (role + '-global'))
            os.environ['ZIG_LOCAL_CACHE_DIR'] = str(OUT / 'caches' / (role + '-local'))
            arguments = [str(project), '--target', 'arm64', '--toolchain', 'zig',
                         '--native-toolchain', 'system', '--zig', sys.executable,
                         '--no-presets', '--no-ui', '--no-validate', '--verbose']
            extra = ['-D' + key + '=' + str(value) for key, value in definitions.items()]
            target_flags = {target: ['-MD', '-MF', str(OUT / 'dependencies' / (role + '-' + target + '.d'))]
                            for target in ('native', 'arm64')}
            entry = record['projects'][role] = {
                'path': str(project), 'source14': source_map(project / 'src'),
                'definitions': definitions, 'effective_PATH': os.environ['PATH'],
                'sdk_view': str(sdk), 'sdk_arguments': arguments,
                'extra_flags': extra, 'target_flags': target_flags,
                'sdk_metadata_helper': ident(helper_out),
            }
            if entry['source14'] != binding['source_files'][config['source']]:
                raise ValueError('Staged project source14 changed')
            write_json(receipt, record)
            log_path = OUT / (role + '-build30.log')
            with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(sdk, arguments, extra_flags=extra, target_flags=target_flags)
            entry.update(returncode=code, build_log=ident(log_path))
            write_json(receipt, record)
            if code:
                raise RuntimeError('SDK role build failed: ' + role)
            binaries = [p for p in (project / 'build').rglob('*') if p.is_file() and p.suffix in ('.dylib', '.so')]
            if len(binaries) != 2:
                raise ValueError('Exactly one native and one ARM DSO per role required')
            entry['binaries'] = {str(p.relative_to(project)): sha256(p) for p in sorted(binaries)}
            if source_map(project / 'src') != entry['source14']:
                raise ValueError('Compiled source14 changed')
            prepared()
            write_json(receipt, record)
        record['status'] = 'built-standard-sdk-no-audio-no-timing'
    except Exception as error:
        record.update(status='failed-retained', error=repr(error))
        raise
    finally:
        write_json(receipt, record)


if __name__ == '__main__':
    main()
