"""VoxShift-only exact integration smoke for the isolated shared replay policy.

Uses DSP Lab's existing compiler/stream comparison and workspace cleanup.
Not an SDK/VST3, device, CPU, vocal or production admission.
Run only after the candidate shared header is frozen and its kernel gates pass.
"""
from pathlib import Path
import argparse
import json
import platform
import shutil
import subprocess
import sys

from dsp_lab.cpp import compare_programs, get_include
from dsp_lab.provenance import sha256, toolchain, write_json

HERE = Path(__file__).resolve().parent
REPO = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
STAGE = Path('/private/tmp/voxshift-cold-stage29')
SHARED = Path('/private/tmp/dsp-lab-lag-interleave30/src/dsp_lab/include')
PIN = 'a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
HEADER = 'runtime_pitch_neumaier.hpp'


def identity(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path)}


def native_tools(bound):
    actual = {name: identity(bound['compiler_files'][name]['path'])
              for name in ('python', 'native_wrapper', 'xcrun', 'clang')}
    if any(actual[name] != bound['compiler_files'][name] for name in actual):
        raise ValueError('Frozen native compiler/dispatcher file changed')
    if identity(sys.executable) != actual['python']:
        raise ValueError('Actual Python launch differs from frozen dispatcher')
    xcrun = shutil.which('xcrun')
    if xcrun is None or identity(xcrun) != actual['xcrun']:
        raise ValueError('Actual xcrun PATH selection changed')
    sdk = subprocess.check_output([xcrun, '--show-sdk-path'], text=True).strip()
    clang = subprocess.check_output([xcrun, '--find', 'clang++'], text=True).strip()
    if sdk != bound['mac_sdk'] or identity(clang) != actual['clang']:
        raise ValueError('Actual native SDK/compiler selection changed')
    return {'files': actual, 'SDK': sdk, 'CXX_launch': identity(bound['native_cxx_launch'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate-header-sha256', required=True)
    args = parser.parse_args()
    if platform.machine() != 'arm64':
        raise ValueError('This smoke requires the native Apple ARM64 path')
    package = toolchain()
    if package.get('source_commit') != PIN or package.get('editable_install'):
        raise ValueError('Keep the published29 Python environment unchanged')
    bound = json.loads((STAGE / 'source-binding-cold-stage29.json').read_text())
    definitions = json.loads((STAGE / 'composition-current29-cold-stage29.json').read_text())
    original = {p.name: sha256(p) for p in (REPO / 'plugins/VoxShift/src').iterdir() if p.is_file()}
    if original != bound['source_roles']['uninstrumented'] or len(original) != 14:
        raise ValueError('Use the unchanged complete current29 source14')
    if definitions != bound['definitions'] or len(definitions) != 27:
        raise ValueError('Use the unchanged complete current29 composition27')
    baseline_headers = {p.name: sha256(p) for p in (get_include() / 'dsp_lab').glob('*.hpp')}
    candidate_headers = {p.name: sha256(p) for p in (SHARED / 'dsp_lab').glob('*.hpp')}
    if baseline_headers != bound['installed_shared_headers'] or len(baseline_headers) != 59:
        raise ValueError('Published29 header closure changed')
    if set(candidate_headers) != set(baseline_headers):
        raise ValueError('Candidate shared header inventory changed')
    if candidate_headers[HEADER] != args.candidate_header_sha256:
        raise ValueError('Candidate source freeze changed')
    changed = [name for name in baseline_headers if baseline_headers[name] != candidate_headers[name]]
    if changed != [HEADER]:
        raise ValueError('Only the explicit shared replay implementation may differ')
    output = HERE / 'consumer-smoke'
    output.mkdir(exist_ok=False)
    source_root = REPO / 'plugins/VoxShift/src'
    record = {'schema': 'voxshift-lag-interleave30-complete-engine-smoke-v1', 'status': 'preparing', 'comparisons': {}}
    receipt = output / 'summary.json'
    try:
        for role in ('reference', 'candidate'):
            shutil.copytree(source_root, output / role / 'src')
        policy = output / 'candidate/src/VoxShiftRuntimePolicy.h'
        text = policy.read_text()
        old = ('using PitchTracker=dsp_lab::runtime::NeumaierRollingYin<dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,'
               'dsp_lab::runtime::RollingYinLagUpdate::deferred8,dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;')
        new = old.replace('RollingYinBackend::neon4SoATwoSum,',
                          'RollingYinBackend::neon4SoATwoSumInterleaved4,', 1)
        new += ('\nstatic_assert(PitchTracker::requestedReplayOrder==dsp_lab::runtime::RollingYinReplayOrder::interleaved4);'
                '\nstatic_assert(PitchTracker::compiledReplayOrder()==dsp_lab::runtime::RollingYinReplayOrder::interleaved4);')
        if text.count(old) != 1:
            raise ValueError('Exact selector4 alias not found once')
        old_witness = ('static_assert(PitchTracker::requestedBackend=='
                       'dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,')
        new_witness = old_witness.replace('RollingYinBackend::neon4SoATwoSum,',
                                          'RollingYinBackend::neon4SoATwoSumInterleaved4,')
        if text.count(old_witness) != 1:
            raise ValueError('Exact selector4 requested-backend witness not found once')
        policy.write_text(text.replace(old, new, 1).replace(old_witness, new_witness, 1))
        source_maps = {role: {p.name: sha256(p) for p in (output / role / 'src').iterdir() if p.is_file()}
                       for role in ('reference', 'candidate')}
        if source_maps['reference'] != original:
            raise ValueError('Reference source copy changed')
        if [name for name in original if source_maps['candidate'][name] != original[name]] != ['VoxShiftRuntimePolicy.h']:
            raise ValueError('Only the declared research policy overlay may differ')
        wrapper = Path(bound['native_cxx_launch'])
        if identity(wrapper) != bound['compiler_files']['native_wrapper']:
            raise ValueError('Frozen native compiler wrapper changed')
        dispatcher = native_tools(bound)
        sdk = bound['mac_sdk']
        flags = ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic', '-isystem', sdk + '/usr/include/c++/v1']
        flags += ['-D' + key + '=' + str(value) for key, value in definitions.items()]
        flags += ['-DVOXSHIFT_TEST_EXPECT_STUDIO=0', '-DVOXSHIFT_TEST_EXPECT_PROFILE=3',
                  '-DVOXSHIFT_TEST_EXPECT_PAIRED=1', '-DVOXSHIFT_TEST_EXPECT_SESSION=1',
                  '-DVOXSHIFT_TEST_EXPECT_PERIODIC=0', '-DVOXSHIFT_TEST_BLOCK=128']
        probe = REPO / 'tests/throughput_runtime_probe.cpp'
        record.update({'schema': 'voxshift-lag-interleave30-complete-engine-smoke-v1', 'status': 'running',
                  'python_tools': package, 'candidate_published': False, 'candidate_shared_headers': candidate_headers,
                  'reference_shared_headers': baseline_headers, 'source14': original, 'source_snapshots': source_maps,
                  'source14_anchor': '546ee62cdfa1d393043db653a6e83b2029e2c538',
                  'source_binding29': identity(STAGE / 'source-binding-cold-stage29.json'),
                  'composition29': identity(STAGE / 'composition-current29-cold-stage29.json'),
                  'local_overlay': 'Internal requested backend 4 becomes 5 in the alias and its compile witness; requested/compiled interleaved4 traits asserted. No maintained public selector or parameter change.',
                  'definitions27': definitions, 'probe': identity(probe), 'runner': identity(__file__),
                  'compiler': identity(wrapper), 'native_tools': dispatcher,
                  'comparisons': {}, 'production_admission': False,
                  'scope': 'Unchanged maintained 10-case 44.1/48kHz stereo/automation/reset/tail fixture, complete output and eight stems, own exact replays; no gain/delay fitting.',
                  'limits': 'Standalone native engine only; not whole quality/response/vocal/SDK/VST3/ARM-device/CPU/listening/physical-delay qualification.'})
        receipt = output / 'summary.json'
        write_json(receipt, record)
        for contraction in ('compiler-default', 'off'):
            selected = flags + ([] if contraction == 'compiler-default' else ['-ffp-contract=off'])
            result = compare_programs(probe, [output / 'reference/src', get_include()],
                                      [output / 'candidate/src', SHARED], compiler=wrapper,
                                      flags=selected, candidate_flags=selected, timeout=180)
            for variant in result['variants']:
                variant['functional'] = json.loads(variant['stderr'])
                if variant['functional'].get('passed') is not True:
                    raise ValueError('Existing complete-engine functional fixture failed')
            record['comparisons'][contraction] = result
            write_json(receipt, record)
            if not result['equal']:
                raise ValueError('Complete engine output/stem bytes differ')
        if candidate_headers != {p.name: sha256(p) for p in (SHARED / 'dsp_lab').glob('*.hpp')}:
            raise ValueError('Candidate header closure changed during execution')
        if baseline_headers != {p.name: sha256(p) for p in (get_include() / 'dsp_lab').glob('*.hpp')}:
            raise ValueError('Published reference header closure changed during execution')
        for role in ('reference', 'candidate'):
            if source_maps[role] != {p.name: sha256(p) for p in (output / role / 'src').iterdir() if p.is_file()}:
                raise ValueError('Owned source snapshot changed during execution: ' + role)
        if original != {p.name: sha256(p) for p in source_root.iterdir() if p.is_file()}:
            raise ValueError('Maintained consumer source changed during execution')
        if identity(probe) != record['probe'] or identity(__file__) != record['runner']:
            raise ValueError('Probe or runner source changed during execution')
        if native_tools(bound) != record['native_tools']:
            raise ValueError('Actual native compiler/dispatcher changed during execution')
        record['status'] = 'passed-declared-native-exact-smoke'
    except BaseException as error:
        record.update(status='failed-retained', error={'type': type(error).__name__, 'message': str(error)})
        if isinstance(error, subprocess.CalledProcessError):
            record['error']['returncode'] = error.returncode
            record['error']['stderr'] = error.stderr.decode(errors='replace') if isinstance(error.stderr, bytes) else error.stderr
        raise
    finally:
        cleanup_errors = []
        for role in ('reference', 'candidate'):
            try:
                if (output / role).exists():
                    shutil.rmtree(output / role)
            except Exception as error:
                cleanup_errors.append({'role': role, 'error': repr(error)})
        record['cleanup'] = 'Owned source copies removed; DSP Lab removed compiled binaries and full result streams' if not cleanup_errors else 'Failed; see cleanup_errors'
        if cleanup_errors:
            record.update(status='failed-cleanup-retained', cleanup_errors=cleanup_errors)
        write_json(receipt, record)
    if record.get('cleanup_errors'):
        raise RuntimeError('Owned smoke source cleanup failed; see retained receipt')
    print(receipt)


if __name__ == '__main__':
    main()
