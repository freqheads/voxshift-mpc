"""Source-authored stage02 build recipe rebound to current29; root execution only.

Both partners are fresh: historical compiler-byte identity was not recorded for
the qualified29 plain artifacts. No package bootstrap or production edit.
"""
from pathlib import Path
import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.provenance import sha256, toolchain, write_json

OUT = Path(__file__).resolve().parent
PIN = 'a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
ROLES = ('uninstrumented', 'instrumented')


def ident(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def prepared():
    binding_path = OUT / 'source-binding-cold-stage29.json'
    binding = json.loads(binding_path.read_text())
    manifest_path = OUT / 'preparation-manifest-cold-stage29.json'
    manifest = json.loads(manifest_path.read_text())
    package = toolchain()
    if package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Use unchanged noneditable published29 environment')
    for name, entry in manifest['files'].items():
        if sha256(OUT / name) != entry['sha256']:
            raise ValueError('Prepared file changed: ' + name)
    for name, target in manifest['sdk_source_links'].items():
        if (OUT / name).resolve(strict=True) != Path(target).resolve(strict=True):
            raise ValueError('SDK source link changed: ' + name)
    headers = {p.name: sha256(p) for p in sorted((get_include() / 'dsp_lab').glob('*.hpp'))}
    if len(headers) != 59 or headers != binding['installed_shared_headers']:
        raise ValueError('Published29 exact59 header closure changed')
    for entry in binding['external_source_files'].values():
        if ident(entry['path']) != entry:
            raise ValueError('Bound external source changed: ' + entry['path'])
    for entry in binding['compiler_files'].values():
        if ident(entry['path']) != entry:
            raise ValueError('Bound compiler/tool file changed: ' + entry['path'])
    for role in ROLES:
        actual = {p.name: sha256(p) for p in (OUT / 'source' / role / 'src').iterdir() if p.is_file()}
        if actual != binding['source_roles'][role] or len(actual) != 14:
            raise ValueError('Exact source14 changed: ' + role)
    selected = json.loads((OUT / 'composition-current29-cold-stage29.json').read_text())
    if selected != binding['definitions'] or len(selected) != 27 or (
            selected['VOXSHIFT_RESEARCH_PITCH_BACKEND'], selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']) != (4, 1):
        raise ValueError('Exact current29 full27 selector4/startup1 required')
    if ident(sys.executable) != binding['compiler_files']['python']:
        raise ValueError('Actual Python launch resolution changed')
    zig_spec = importlib.util.find_spec('ziglang')
    if zig_spec is None or zig_spec.origin is None:
        raise ValueError('Existing Zig package required; no bootstrap')
    zig_root = Path(zig_spec.origin).parent
    if (ident(zig_spec.origin) != binding['compiler_files']['ziglang_init'] or
            ident(zig_root / '__main__.py') != binding['compiler_files']['ziglang_main'] or
            ident(zig_root / 'zig') != binding['compiler_files']['zig']):
        raise ValueError('Actual ziglang module/executable launch resolution changed')
    path_parts = [part for part in os.environ.get('PATH', '').split(os.pathsep)
                  if part != binding['environment_bin']]
    os.environ['PATH'] = os.pathsep.join([binding['environment_bin'], *path_parts])
    if str(Path(shutil.which('c++') or '').absolute()) != binding['native_cxx_launch']:
        raise ValueError('Native c++ PATH selection differs from frozen launch path')
    if ident(binding['native_cxx_launch']) != binding['compiler_files']['native_wrapper']:
        raise ValueError('Actual native c++ symlink/launch resolution changed')
    xcrun = shutil.which('xcrun')
    if xcrun is None or ident(xcrun) != binding['compiler_files']['xcrun']:
        raise ValueError('Actual xcrun PATH resolution used by the wrapper changed')
    sdk = subprocess.check_output([xcrun, '--show-sdk-path'], text=True).strip()
    clang = subprocess.check_output([xcrun, '--find', 'clang++'], text=True).strip()
    if sdk != binding['mac_sdk'] or ident(clang) != binding['compiler_files']['clang']:
        raise ValueError('Current SDK/Clang selection changed')
    return binding, package, headers, manifest_path


def main():
    binding, package, headers, manifest_path = prepared()
    receipt = OUT / 'build-cold-stage29.json'
    if receipt.exists():
        raise FileExistsError(receipt)
    record = {
        'schema': 'voxshift-cold-stage29-build-v1', 'status': 'building',
        'dsp_lab': package, 'source_binding': ident(OUT / 'source-binding-cold-stage29.json'),
        'preparation_manifest': ident(manifest_path), 'shared_headers': headers,
        'definitions': binding['definitions'], 'projects': {},
        'plain_policy': 'fresh-matched-current-toolchain',
        'historical_plain_policy': 'qualified29 artifacts retained as provenance only; historical compiler-byte identity absent',
        'compiler_files': binding['compiler_files'], 'effective_PATH': os.environ['PATH'],
        'diagnostic_only': True,
        'production_cpu_admission': False, 'builder_recipe': ident(Path(__file__)),
    }
    (OUT / 'dependencies').mkdir(exist_ok=False)
    try:
        for role in ROLES:
            prepared()
            source = OUT / 'source' / role / 'src'
            sdk = OUT / 'sdk' / role
            expected_map = Path(binding['external_source_files']['exports_map']['path']).read_text()
            if role == 'instrumented':
                expected_map = expected_map.replace('VSTPluginMain;', 'VSTPluginMain; voxshiftColdStage02Drain;', 1)
            if (sdk / 'scripts/exports.map').read_text() != expected_map:
                raise ValueError('Exact role export map changed')
            project = OUT / 'projects' / 'current29' / role
            project.mkdir(parents=True, exist_ok=False)
            shutil.copytree(source, project / 'src')
            shutil.copyfile(OUT / 'plugin.json', project / 'plugin.json')
            # Reuse only the bound SDK dump helper, not a prior diagnostic DSO.
            helper = binding['external_source_files']['sdk_host_helper']
            helper_out = sdk / '.sdk-tools' / 'host_sim'
            helper_out.parent.mkdir(parents=True, exist_ok=False)
            shutil.copy2(helper['path'], helper_out)
            os.utime(helper_out, None)
            if sha256(helper_out) != helper['sha256']:
                raise ValueError('SDK dump helper copy changed')
            if helper_out.stat().st_mtime < Path(binding['external_source_files']['sdk_host_source']['path']).stat().st_mtime:
                raise ValueError('Bound helper/source timestamps would trigger a helper rebuild')
            os.environ['ZIG_GLOBAL_CACHE_DIR'] = str(OUT / 'caches' / (role + '-global'))
            os.environ['ZIG_LOCAL_CACHE_DIR'] = str(OUT / 'caches' / (role + '-local'))
            log_path = OUT / (role + '-build-cold-stage29.log')
            entry = record['projects'][role] = {
                'path': str(project), 'provenance': 'fresh-current29-stage29-build',
                'source14': binding['source_roles'][role], 'definitions': binding['definitions'],
                'effective_PATH': os.environ['PATH'],
                'sdk_view': str(sdk), 'export_map': ident(sdk / 'scripts/exports.map'),
                'sdk_dump_helper': ident(helper_out),
            }
            write_json(receipt, record)
            with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                code = run_mpc_build(
                    sdk, [str(project), '--target', 'arm64', '--toolchain', 'zig',
                          '--native-toolchain', 'system', '--zig', sys.executable,
                          '--no-presets', '--no-ui', '--no-validate', '--verbose'],
                    extra_flags=['-D' + key + '=' + str(value) for key, value in binding['definitions'].items()],
                    target_flags={target: (['-I' + str(OUT)] if role == 'instrumented' else []) +
                                  ['-MD', '-MF', str(OUT / 'dependencies' / (role + '-' + target + '.d'))]
                                  for target in ('native', 'arm64')},
                )
            entry.update(returncode=code, build_log=ident(log_path))
            write_json(receipt, record)
            if code:
                raise RuntimeError('Fresh SDK partner build failed')
            binaries = [p for p in (project / 'build').rglob('*') if p.is_file() and p.suffix in ('.dylib', '.so')]
            if len(binaries) != 2:
                raise ValueError('Exact native/ARM pair required')
            entry['binaries'] = {str(p.relative_to(project)): sha256(p) for p in sorted(binaries)}
            actual = {p.name: sha256(p) for p in (project / 'src').iterdir() if p.is_file()}
            if actual != entry['source14']:
                raise ValueError('Compiled source14 changed')
            prepared()
            write_json(receipt, record)
        record['status'] = 'built-no-capture-no-timing'
        write_json(receipt, record)
    except Exception as error:
        record.update(status='failed-retained', error=repr(error))
        write_json(receipt, record)
        raise


if __name__ == '__main__':
    main()
