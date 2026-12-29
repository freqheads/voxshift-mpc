"""Build the three VoxShift VST3 selections with declared frozen runtimes.

DSP Lab owns process/workspace/provenance. This is a plugin-specific CMake
recipe, not an installer: only uninstalled bundles, logs and scalar evidence
survive. No network, device, private audio or global environment changes.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import sys
import time

from dsp_lab.cpp import cmake_dir
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

ROOT = Path(__file__).resolve().parents[2]
STUDIO_PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
ROLLING_PIN = '58b0d3df78611089b80d910fad3a3295360c69d2'
TOOLS_PIN = '3160e600016fb92effabd4c3dd222598dac817c8'
JUCE_PIN = '29396c22c93392d6738e021b83196283d6e4d850'
STUDIO = ROOT / 'evidence/blocked-pitch/dropout42/production-entry56-native-plan05/freeze/runtime-studio'
ROLLING_PLAN = ROOT / 'evidence/blocked-pitch/dropout42/prediction60-completion-plan06/plan.json'
JUCE = Path('/Users/cnolet/Documents/New project 2/FATSTACK-build/JUCE')
CMAKE = Path('/Users/cnolet/Documents/New project 2/shared-runtime-dsp/.venv/lib/python3.13/site-packages/cmake/data/bin/cmake')


def need(value, why):
    if not value:
        raise ValueError(why)


def identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def inventory(path):
    path = Path(path)
    return {str(f.relative_to(path)): {k: identity(f)[k] for k in ('sha256', 'bytes')}
            for f in sorted(path.rglob('*')) if f.is_file()}


def source_files():
    names = ['LICENSE', 'desktop/CMakeLists.txt', 'desktop/PluginProcessor.cpp',
             'desktop/AdapterTests.cpp', 'desktop/THIRD_PARTY_NOTICES.md',
             'desktop/licenses/DSP-Lab-LICENSE.txt',
             'plugins/VoxShift/LICENSE', 'plugins/VoxShift/runtime-policies.json']
    files = [ROOT / name for name in names]
    for folder in ('framework', 'desktop/cmake', 'plugins/VoxShift/src'):
        files += [f for f in sorted((ROOT / folder).rglob('*')) if f.is_file()]
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--bundles', type=Path, required=True)
    parser.add_argument('--renderer', action='append', choices=('studio', 'rolling', 'guided'),
                        help='Build only named selections; default is all three')
    args = parser.parse_args()
    selections = args.renderer or ['studio', 'rolling', 'guided']
    need(len(selections) == len(set(selections)), 'Duplicate renderer selection')
    need(sys.flags.isolated and sys.dont_write_bytecode, 'Use -I -B')
    need(toolchain()['source_commit'] == TOOLS_PIN, 'Exact tools316 required')
    output = args.output.resolve()
    bundles = args.bundles.resolve()
    need(output.is_relative_to(ROOT / 'evidence') and not output.exists(), 'Fresh evidence root required')
    need(bundles.is_relative_to(ROOT / 'measurements/builds') and not bundles.exists(), 'Fresh uninstalled bundle root required')
    output.mkdir(parents=True)
    files = source_files()
    bound = [identity(f) for f in files]
    rolling = json.loads(ROLLING_PLAN.read_text())
    acquisition = json.loads((ROOT / 'evidence/analysis-band70-15k-source01/a788-runtime-acquisition.json').read_text())
    need(inventory(STUDIO) == acquisition['headers'], 'Exact archived published a788 headers required')
    need(inventory(Path(rolling['include'])) == rolling['header_inventory'], 'Exact frozen runtime58 headers required')
    report = dict(schema='voxshift-mono-vst3-build-v1', status='started', recipe=identity(__file__),
        source=bound, tools=toolchain(), cmake=identity(CMAKE), juce=str(JUCE),
        runtime_policy='CMake resources from immutable tools316; header-only runtime mount uses separately inventoried published a788/58 headers. No installed package or pin is changed.',
        selected_renderers=selections, builds=[], commands=[], bundles=[],
        device_action=False, installed=False, CPU_timing=False)
    save = lambda: write_json(output / 'result.json', report)
    started = time.monotonic()
    work = None

    def command(name, argv, timeout, env=None):
        entry = dict(id=name, argv=[str(x) for x in argv])
        report['commands'].append(entry)
        save()
        environment_kwargs = {} if env is None else dict(env=env)
        child = run_case(entry['argv'], capture_output=True, text=True, timeout=timeout, **environment_kwargs)
        stdout = output / (name + '.stdout.txt')
        stderr = output / (name + '.stderr.txt')
        stdout.write_text(child.stdout)
        stderr.write_text(child.stderr)
        entry.update(returncode=child.returncode, stdout=identity(stdout), stderr=identity(stderr))
        save()
        print(json.dumps(dict(command=name, returncode=child.returncode)), flush=True)
        child.check_returncode()
        return child

    try:
        revision = command('juce-revision', ['git', '-C', JUCE, 'rev-parse', 'HEAD'], 10)
        need(revision.stdout.strip() == JUCE_PIN, 'Pinned JUCE revision required')
        sdk = command('apple-sdk', ['xcrun', '--show-sdk-path'], 10).stdout.strip()
        environment = os.environ.copy()
        environment['CPLUS_INCLUDE_PATH'] = str(Path(sdk) / 'usr/include/c++/v1')
        with audio_workspace() as work:
            report['owned_workspace'] = str(work)
            project = work / 'project'
            for item in bound:
                path = Path(item['path'])
                target = project / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                need(sha256(target) == item['sha256'], 'Frozen project copy differs')
            runtimes = {}
            for name, include, pin in (('studio', STUDIO, STUDIO_PIN),
                                       ('rolling', Path(rolling['include']), ROLLING_PIN)):
                package = work / ('runtime-' + name)
                shutil.copytree(include, package / 'include')
                shutil.copytree(cmake_dir(), package / 'cmake')
                runtimes[name] = package
                report.setdefault('runtimes', {})[name] = dict(source_commit=pin, headers=inventory(package / 'include'),
                    cmake_bootstrap=inventory(package / 'cmake'))
            for name, runtime, options, flags in (
                    ('studio', 'studio', [], []),
                    ('rolling', 'rolling', ['-DVOXSHIFT_STUDIO_RENDERER=OFF', '-DVOXSHIFT_RUNTIME_POLICY=paired-session'], rolling['flags']),
                    ('guided', 'studio', ['-DVOXSHIFT_STUDIO_RENDERER=OFF', '-DVOXSHIFT_GUIDED_STEREO_RENDERER=ON'], [])):
                if name not in selections:
                    continue
                build = work / ('build-' + name)
                record = dict(id=name, runtime=runtime, build=str(build), status='configuring')
                report['builds'].append(record)
                save()
                command(name + '-configure', [CMAKE, '-S', project / 'desktop', '-B', build,
                    '-DJUCE_DIR=' + str(JUCE), '-DDSPLab_DIR=' + str(runtimes[runtime] / 'cmake'),
                    '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON',
                    '-DCMAKE_CXX_FLAGS=' + ' '.join(flags), *options], 120, environment)
                record['status'] = 'building'
                save()
                command(name + '-build', [CMAKE, '--build', build, '--config', 'Release', '--target',
                    'VoxShift_VST3', 'VoxShiftAdapterTests', '--parallel', '3'], 600, environment)
                commands = build / 'compile_commands.json'
                shutil.copyfile(commands, output / (name + '-compile_commands.json'))
                record['compile_commands'] = identity(output / (name + '-compile_commands.json'))
                record['status'] = 'testing'
                save()
                # CTest uses the CMake sibling executable and the frozen source.
                command(name + '-ctest', [CMAKE.parent / 'ctest', '--test-dir', build,
                    '-C', 'Release', '--output-on-failure'], 180, environment)
                bundle = build / 'VoxShift_artefacts/Release/VST3/VoxShift.vst3'
                need(bundle.is_dir(), 'Actual VST3 bundle missing')
                command(name + '-codesign', ['codesign', '--verify', '--deep', '--strict', bundle], 30)
                target = bundles / name / 'VoxShift.vst3'
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(bundle, target)
                hashes = bundle_hashes(target)
                report['bundles'].append(dict(renderer=name, path=str(target), files=hashes))
                record['status'] = 'built_tested_uninstalled'
                save()
            need([identity(f) for f in files] == bound, 'Live source changed during format builds')
        report['status'] = 'all_selected_bundles_and_compiled_adapter_suites_passed'
    except BaseException as error:
        report.update(status='failed_or_incomplete', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report.update(elapsed_seconds=time.monotonic() - started,
            owned_workspace_removed=work is not None and not work.exists())
        save()


if __name__ == '__main__':
    main()
