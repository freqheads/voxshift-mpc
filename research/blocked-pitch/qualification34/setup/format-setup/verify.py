"""Verify the fresh format environment against the exact SDK runtime pin."""
from pathlib import Path
import importlib.metadata as metadata
import json
import sys
import dsp_lab
from dsp_lab.cpp import get_include
from dsp_lab.provenance import sha256, toolchain, write_json

OUT = Path(__file__).resolve().parent
SDK = Path('/private/tmp/voxshift-blocked34-sdk-successor')
ENV = Path('/private/tmp/voxshift-blocked34-format-env')
PIN = 'f3918c06f135b2a4a621f492a584627b6115c55f'


def main():
    setup = json.loads((OUT / 'receipt.json').read_text())
    runtime = json.loads((SDK / 'runtime32-binding.json').read_text())
    assert setup['status'] == 'installed_pending_independent_verification'
    assert all(row['actual_exit'] == 0 and row['argv'] == row['actual_args']
               and row['workspace_closed'] for row in setup['steps'])
    assert Path(sys.prefix).resolve() == ENV.resolve()
    package = toolchain()
    assert package == runtime['package'] and package['source_commit'] == PIN
    module = Path(dsp_lab.__file__).resolve().parent
    direct = Path(metadata.distribution('freqheads-dsp-lab')._path) / 'direct_url.json'
    origin = json.loads(direct.read_text())
    assert origin['url'] == 'https://github.com/freqheads/dsp-lab.git'
    assert origin['vcs_info'] == {'commit_id': PIN, 'requested_revision': PIN, 'vcs': 'git'}
    headers = {p.name: sha256(p) for p in sorted((get_include() / 'dsp_lab').glob('*.hpp'))}
    assert len(headers) == 60 and headers == runtime['headers60']
    sdk_module = Path(runtime['include']).parent
    python_sources = {str(p.relative_to(module)): sha256(p) for p in sorted(module.rglob('*.py'))}
    sdk_sources = {str(p.relative_to(sdk_module)): sha256(p) for p in sorted(sdk_module.rglob('*.py'))}
    assert python_sources == sdk_sources
    expected = {'pedalboard': '0.9.26', 'ninja': '1.13.2', 'numpy': '2.5.5',
                'scipy': '1.18.1', 'Pillow': '13.0.0', 'mido': '1.3.3'}
    actual = {name: metadata.version(name) for name in expected}
    assert actual == expected
    ninja = ENV / 'bin/ninja'
    assert ninja.is_file()
    result = {'schema': 'voxshift-blocked34-format-environment-verification-v1',
              'status': 'verified_published_noneditable_environment',
              'package': package, 'environment': str(ENV), 'module': str(module),
              'python': {'path': str(ENV / 'bin/python'), 'sha256': sha256(sys.executable)},
              'direct_url': {'path': str(direct), 'sha256': sha256(direct)},
              'direct_url_value': origin, 'include': str(get_include()),
              'headers60': headers, 'python_sources': python_sources,
              'all_python_sources_equal_to_sdk_runtime': True,
              'dependencies': actual,
              'ninja': {'path': str(ninja), 'sha256': sha256(ninja)},
              'setup_receipt': {'path': str(OUT / 'receipt.json'), 'sha256': sha256(OUT / 'receipt.json')},
              'sdk_runtime_binding': {'path': str(SDK / 'runtime32-binding.json'), 'sha256': sha256(SDK / 'runtime32-binding.json')},
              'verifier_sha256': sha256(__file__),
              'scope': 'Environment and immutable source identities only; no format build, plugin hosting or audio validation.'}
    write_json(OUT / 'verified.json', result)
    print(json.dumps({'status': result['status'], 'headers': len(headers),
                      'python_sources': len(python_sources), 'receipt': str(OUT / 'verified.json'),
                      'sha256': sha256(OUT / 'verified.json')}))


if __name__ == '__main__':
    main()
