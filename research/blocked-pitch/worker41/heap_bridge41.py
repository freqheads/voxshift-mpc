"""Worker41's source-only, unrun SDK preservation adapter.

This module has no command-line entrypoint. Root must first freeze the published
setup pin, its complete header inventory and a reviewed experiment plan. Callers
own an existing DSP Lab ``audio_workspace``; all build products remain there.
No install, device, affinity, pacing or production-default operation exists here.

Only VoxShift's source/ABI/fixtures and acceptance checks live here. DSP Lab owns
the builder, subprocess audio transport, provenance and temporary workspaces.
The historical Opt40 modules and probes remain unchanged.
"""
from dataclasses import dataclass
from pathlib import Path
import contextlib
import difflib
import importlib.util
import json
import os
import shlex
import shutil
import subprocess

import numpy as np
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, write_json


REPO = Path(__file__).resolve().parents[3]
BASE = 'b27b59324434160e18bab48422ba5090aed27d95'
FROZEN_PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
PATCH = Path(__file__).with_name('heap_setup_consumer.patch')
PLAN = Path(__file__).with_name('HEAP_BRIDGE41_PLAN.json')
FROZEN = REPO / 'evidence/blocked-pitch/opt40/preservation01/runs/combined01/plan.json'
HEAP = '-DVOXSHIFT_RESEARCH_HEAP_STAGED_SETUP='
TARGET = 'LowLatencyVoiceEngine.h'
PROBES = {
    'lifecycle': 'research/blocked-pitch/practical35/native/lifecycle35_probe.cpp',
    'original20': 'research/blocked-pitch/device34/capture/alternative_telemetry_probe.cpp',
}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def historical():
    """Load unchanged plugin fixture helpers; never change their globals."""
    return _load(REPO / 'research/blocked-pitch/opt40/preserve40.py',
                 'worker41_unchanged_opt40_preservation')


@dataclass(frozen=True)
class Role:
    """Explicit previously exported SDK source and selected shared headers.

    ``sdk`` contains frozen framework/scripts and exactly this role's source;
    ``include`` is a complete verified copy of an immutable installed pin.
    They must be outside the live checkout. No export or patching occurs here.
    """
    name: str
    sdk: Path
    include: Path
    shared_pin: str
    flags: tuple
    source_inventory: dict
    header_inventory: dict
    support_inventory: dict


def bind_role(name, sdk, include, *, shared_pin, candidate_pin,
              candidate_headers):
    """Validate one role against the reviewed source and pin boundaries.

    Caller supplies the freshly installed published candidate's full identity;
    its inventory must have been frozen before builds, not inferred afterward.
    Candidate and placement pins are deliberately separate inputs/experiments.
    """
    plan = json.loads(PLAN.read_text())
    frozen = json.loads(FROZEN.read_text())
    preserve = historical()
    require(name in ('frozen', 'default0', 'heap1'), 'Unknown bridge role')
    require(len(candidate_pin) == 40 and all(c in '0123456789abcdef' for c in candidate_pin),
            'Published full candidate pin required')
    sdk, include = Path(sdk).resolve(strict=True), Path(include).resolve(strict=True)
    require(not sdk.is_relative_to(REPO) and not include.is_relative_to(REPO),
            'Role sources/headers must be isolated from live checkout')
    expected_source = json.loads(json.dumps(plan['frozen_source_inventory']))
    flags = list(plan['qualified_definitions31'])
    require(len(flags) == 31 and not any(flag.startswith(HEAP) for flag in flags),
            'Qualified control closure changed')
    if name == 'frozen':
        expected_headers, expected_pin = plan['frozen_header_inventory'], FROZEN_PIN
    else:
        review = plan['independent_source_review']
        require(sha256(PATCH) == review['patch_sha256'], 'Reviewed patch changed')
        expected_source[TARGET] = dict(sha256=review['target_after_sha256'],
            bytes=expected_source[TARGET]['bytes'] + _patch_added_bytes())
        expected_headers, expected_pin = candidate_headers, candidate_pin
        flags.append(HEAP + str(int(name == 'heap1')))
    require(shared_pin == expected_pin, 'Role pin does not match explicit bridge')
    source = preserve.inventory(sdk / 'plugins/VoxShift/src')
    headers = preserve.inventory(include)
    support = {part: preserve.inventory(sdk / part) for part in ('framework', 'scripts')}
    require(source == expected_source, 'Role production source differs from reviewed export')
    require(headers == expected_headers, 'Role complete header snapshot differs')
    require(support == frozen['sdk_snapshot'], 'Frozen framework/scripts support differs')
    return Role(name, sdk, include, shared_pin, tuple(flags), source, headers, support)


def _patch_added_bytes():
    """Reviewed insertion-only patch size; no patch application or source writes."""
    body = PATCH.read_bytes().splitlines(keepends=True)
    additions = [line[1:] for line in body if line.startswith(b'+') and not line.startswith(b'+++')]
    deletions = [line for line in body if line.startswith(b'-') and not line.startswith(b'---')]
    require(len(additions) == 31 and not deletions, 'Insertion-only patch contract changed')
    return sum(map(len, additions))


def role_record(role):
    return dict(name=role.name, source_checkpoint=BASE, sdk=str(role.sdk),
        source_inventory=role.source_inventory, shared_pin=role.shared_pin,
        selected_include=str(role.include), header_inventory=role.header_inventory,
        flags=list(role.flags), support_inventory=role.support_inventory,
        placement_called=False, timing_scored=False)


def prove_dependencies(depfile, role, *, project_source=None, extra_sources=None,
                       require_shared=True):
    """Prove this VoxShift build's actual source/include/support dependencies.

    Generic depfile tokens are read here only to enforce the plugin's immutable
    ABI/source closure. No live-root source, alternate DSP Lab root, or borrowed
    mpc header is permitted. ``extra_sources`` maps exact exported probe paths
    to their already-frozen hashes, including any include-only relocation.
    """
    preserve = historical()
    extra = {Path(path).resolve(strict=True): digest for path, digest in (extra_sources or {}).items()}
    project_source = Path(project_source).resolve(strict=True) if project_source else None
    actual = dict(shared={}, source={}, support={}, extra={})
    text = Path(depfile).read_text().replace('\\\n', ' ')
    for token in shlex.split(text.partition(':')[2]):
        path = Path(token).resolve(strict=True)
        require(not path.is_relative_to(REPO), 'Live-root build dependency: ' + str(path))
        if path in extra:
            require(sha256(path) == extra[path], 'Bound exported probe changed')
            actual['extra'][str(path)] = extra[path]
        elif path.is_relative_to(role.include):
            relative = str(path.relative_to(role.include))
            require(relative in role.header_inventory and sha256(path) == role.header_inventory[relative]['sha256'],
                    'Selected shared header changed')
            actual['shared'][relative] = role.header_inventory[relative]
        elif 'dsp_lab' in path.parts:
            raise ValueError('Shared header escaped role-selected include: ' + str(path))
        elif project_source and path.is_relative_to(project_source):
            relative = str(path.relative_to(project_source))
            require(relative in role.source_inventory and sha256(path) == role.source_inventory[relative]['sha256'],
                    'Actual compiled VoxShift source differs')
            actual['source'][relative] = role.source_inventory[relative]
        elif path.is_relative_to(role.sdk / 'plugins/VoxShift/src'):
            relative = str(path.relative_to(role.sdk / 'plugins/VoxShift/src'))
            require(relative in role.source_inventory and sha256(path) == role.source_inventory[relative]['sha256'],
                    'Actual SDK source differs')
            actual['source'][relative] = role.source_inventory[relative]
        elif path.is_relative_to(role.sdk):
            relative = path.relative_to(role.sdk)
            part, item = relative.parts[0], str(Path(*relative.parts[1:]))
            require(part in role.support_inventory and item in role.support_inventory[part] and
                    sha256(path) == role.support_inventory[part][item]['sha256'],
                    'Unknown or changed exported support: ' + str(path))
            actual['support'][str(relative)] = role.support_inventory[part][item]
        elif path.name.startswith('mpc_') or path.name == 'host_sim.cpp':
            raise ValueError('MPC support escaped role export: ' + str(path))
    if require_shared:
        require(bool(actual['shared']), 'No actual selected shared-header dependency')
    require(preserve.inventory(role.include) == role.header_inventory, 'Shared tree changed during build')
    return dict(depfile_sha256=sha256(depfile), selected_shared_pin=role.shared_pin,
        actual_dependencies=actual, all_shared_in_role_snapshot=True,
        no_live_root_or_borrowed_mpc_support=True)


def build_sdk_role(role, workspace, output, *, zig_python, contraction='default'):
    """Build one actual SDK library; return transient library and retained record.

    The selected tool environment/installation must be separately bound by the
    caller. ``-isystem installed`` demotes the builder's automatic installed
    ``-I`` so the explicit role snapshot wins. Both argv and actual dependency
    proof are mandatory; a compiler that does not honor routing fails here.
    """
    require(contraction in ('default', 'off'), 'Unknown FP recipe')
    workspace, output = Path(workspace), Path(output)
    project = workspace / ('project-' + role.name + '-' + contraction)
    require(not project.exists(), 'Role project directory already exists')
    shutil.copytree(role.sdk / 'plugins/VoxShift/src', project / 'src')
    shutil.copyfile(role.sdk / 'plugins/VoxShift/plugin.json', project / 'plugin.json')
    depfile = output / (role.name + '-' + contraction + '-native.d')
    installed = get_include().resolve(strict=True)
    flags = [*role.flags, '-I' + str(role.include), '-isystem', str(installed),
             *([] if contraction == 'default' else ['-ffp-contract=off'])]
    arguments = [str(project), '--target', 'native', '--toolchain', 'zig',
        '--native-toolchain', 'system', '--zig', str(Path(zig_python).absolute()),
        '--no-presets', '--no-ui', '--no-validate', '--verbose']
    log_path = output / (role.name + '-' + contraction + '-sdk-build.log')
    record = dict(role=role_record(role), contraction=contraction, arguments=arguments,
        extra_flags=flags, automatic_installed_include=str(installed),
        log=str(log_path), status='build_started')
    write_json(output / (role.name + '-' + contraction + '-build.json'), record)
    with log_path.open('w') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
        code = run_mpc_build(role.sdk, arguments, extra_flags=flags,
            target_flags={'native': ['-MD', '-MF', str(depfile)]})
    record.update(returncode=code, build_log_sha256=sha256(log_path))
    write_json(output / (role.name + '-' + contraction + '-build.json'), record)
    require(code == 0, 'SDK build failed; retained role build record')
    commands = [shlex.split(line.strip()[2:]) for line in log_path.read_text().splitlines()
                if line.strip().startswith('$ ')]
    compile_commands = [cmd for cmd in commands if str(depfile) in cmd]
    require(len(compile_commands) == 1, 'Expected one actual SDK compile argv with depfile')
    command = compile_commands[0]
    require('-I' + str(role.include) in command and '-isystem' in command and str(installed) in command,
            'Actual SDK compiler argv missing reviewed include routing')
    record['actual_compile_argv'] = command
    record['dependencies'] = prove_dependencies(depfile, role, project_source=project / 'src')
    require('VoxShift.cpp' in record['dependencies']['actual_dependencies']['source'],
            'Actual SDK production translation unit proof missing')
    require('framework/mpc_plugin.h' in record['dependencies']['actual_dependencies']['support'],
            'Actual SDK ABI header proof missing')
    library = project / 'build/native/voxshift.dylib'
    metadata = json.loads((project / 'build/params.json').read_text())
    require(len(metadata['params']) == 13 and metadata['numPrograms'] == 7, 'Native13/7 contract changed')
    record.update(status='built_bound_native_library', library_sha256=sha256(library), metadata=metadata,
                  actual_pcm_compared=False, functional_worker_qualified=False, timing_scored=False)
    write_json(output / (role.name + '-' + contraction + '-build.json'), record)
    return library, record


def relocate_probe(label, sdk, destination):
    """Copy one historical probe with only its absolute host include relocated.

    Returns source plus original/relocated hashes and an exact one-line diff.
    Original fixture/probe files and the exported byte-identical host stay intact.
    """
    require(label in PROBES, 'Unknown frozen observer probe')
    original = REPO / PROBES[label]
    expected = json.loads(PLAN.read_text())['fixture_identities'][PROBES[label]]['sha256']
    require(sha256(original) == expected, 'Original observer probe changed')
    frozen = json.loads(FROZEN.read_text())
    host = Path(sdk).resolve(strict=True) / 'scripts/host-sim/host_sim.cpp'
    require(sha256(host) == frozen['sdk_snapshot']['scripts']['host-sim/host_sim.cpp']['sha256'],
            'Exported host differs from original frozen support')
    before = original.read_text()
    old = '#include "' + str(REPO / 'scripts/host-sim/host_sim.cpp') + '"'
    new = '#include "' + str(host) + '"'
    require(before.count(old) == 1, 'Expected exactly one historical absolute host include')
    after = before.replace(old, new)
    require(after.replace(new, old) == before, 'Relocation changed code beyond include literal')
    destination = Path(destination)
    require(not destination.exists() and not destination.resolve().is_relative_to(REPO),
            'Relocated probe must be fresh isolated scratch')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(after)
    return destination, dict(original=str(original), original_sha256=expected,
        relocated_sha256=sha256(destination), exported_host_sha256=sha256(host),
        include_only_diff=''.join(difflib.unified_diff(before.splitlines(keepends=True),
            after.splitlines(keepends=True), fromfile='frozen-original-probe', tofile='isolated-relocated-probe')),
        historical_files_changed=False)


def compile_observer(role, label, source, output, *, compiler, contraction='default'):
    """Compile the isolated include-only probe; prove selected shared/support deps."""
    require(label in PROBES and contraction in ('default', 'off'), 'Unknown probe/FP recipe')
    source, output = Path(source), Path(output)
    binary = source.with_name(source.stem + '-' + role.name + '-' + contraction)
    depfile = output / (label + '-' + role.name + '-' + contraction + '.d')
    command = [str(Path(compiler).absolute()), '-std=c++17', '-O2', '-fno-fast-math',
        *([] if contraction == 'default' else ['-ffp-contract=off']),
        '-I' + str(role.include), '-MD', '-MF', str(depfile), str(source), '-o', str(binary)]
    run = subprocess.run(command, capture_output=True, text=True, timeout=120)
    record = dict(argv=command, returncode=run.returncode, stdout=run.stdout, stderr=run.stderr)
    write_json(output / (label + '-' + role.name + '-' + contraction + '-compile.json'), record)
    run.check_returncode()
    record.update(binary_sha256=sha256(binary), dependencies=prove_dependencies(depfile, role,
                  extra_sources={source: sha256(source)}))
    require('scripts/host-sim/host_sim.cpp' in record['dependencies']['actual_dependencies']['support'],
            'Actual relocated SDK host proof missing')
    write_json(output / (label + '-' + role.name + '-' + contraction + '-compile.json'), record)
    return binary, record


def capture_case(role, library, probe, cohort, case, audio, scratch, output, *,
                 expected_input_sha256, contraction='default'):
    """Run one original fixed-control recipe and validate complete native metadata.

    Caller supplies the unchanged, hash-verified original audio and owns its
    lifetime. Returns PCM and stable controls/FP for both explicit bridge edges.
    No fitted comparison, quality-threshold changes, timing score or retries.
    """
    require(cohort in (17, 20), 'Unknown preservation cohort')
    preserve = historical()
    output, scratch = Path(output), Path(scratch)
    require(audio.dtype == np.dtype('<f4') and audio.ndim == 2 and audio.shape[1] == 2,
            'Original fixture audio type/shape changed')
    require(preserve.digest(audio) == expected_input_sha256, 'Frozen original fixture hash changed')
    suffix = str(cohort) + '-' + case['id'] + '-' + role.name + '-' + contraction
    meta_path = scratch / (suffix + '.json')
    if cohort == 17:
        argv = [str(probe), str(library), '44100', '128', str(meta_path), str(case['pitch']),
            str(case['formant']), case['kind'], str(case['event_callback']), str(case['end_callback']),
            str(case['nominal_elapsed_idle_seconds']), '0', '0']
    else:
        argv = [str(probe), str(library), '44100', '128', str(meta_path), str(case['pitch']),
            str(case['formant']), '0', str(case['drive']), str(case['mode']), str(case['mix']),
            str(case['bypass']), str(case['link']), str(case['output'])]
    row = dict(role=role.name, cohort=cohort, case=case['id'], contraction=contraction,
        argv=argv, input_sha256=preserve.digest(audio), frames=len(audio), status='capture_started',
        timing_scored=False, latency_fit_samples=0)
    write_json(output / (suffix + '-capture.json'), row)
    try:
        rendered = render_float32(argv, audio, timeout=125)
        meta = json.loads(meta_path.read_text())
        row['metadata'] = preserve.compressed_json(output / (suffix + '.metadata.json.gz'), meta)
        require(len(rendered) == len(audio) and np.isfinite(rendered).all() and meta['latency_samples'] == 0,
                'Native PCM/frame/latency contract changed')
        require((meta['rate'], meta['block'], meta['frames']) == (44100, 128, len(audio)),
                'Native shape/clock changed')
        if cohort == 17:
            require(meta['status'] == 'completed' and meta['callbacks'] * 128 == len(audio), 'Lifecycle callback gap')
            require(not meta['paced'] and not meta['elapsed_idles_enabled'], 'Oracle became a timing run')
            require(len(meta['rows']) == meta['callbacks'] and
                    all(entry[4] == i * 128 for i, entry in enumerate(meta['rows'])), 'Source clocks changed')
            require((meta['kind'], meta['event_callback'], meta['end_callback']) ==
                    (case['kind'], case['event_callback'], case['end_callback']), 'Lifecycle recipe changed')
            require(meta['fp_environment']['all_callback_caller_FP_preserved'] is True, 'Caller FP changed')
            controls = meta['controls']
        else:
            require(not meta['timed'] and len(meta['callbacks']) * 128 == len(audio), 'Observer clock/frames changed')
            require(len(meta['cpu_boundaries']) == len(meta['callbacks']), 'Observer callback rows missing')
            require(meta['fp_environment']['all_observed_round_to_nearest'] and
                    meta['fp_environment']['observed_caller_fpcr_preserved'], 'Observer caller FP changed')
            controls = meta['normalized_controls']
        row.update(status='completed', output_sha256=preserve.digest(rendered))
        write_json(output / (suffix + '-capture.json'), row)
        return rendered, dict(controls=controls, fp=meta['fp_environment']), row
    except BaseException as error:
        row.update(status='failed_retained', error=repr(error))
        if meta_path.exists() and 'metadata' not in row:
            saved = output / (suffix + '-failure-metadata.json')
            shutil.copyfile(meta_path, saved)
            row['failure_metadata'] = dict(sha256=sha256(saved), path=str(saved))
        write_json(output / (suffix + '-capture.json'), row)
        raise


def exact_edge(reference_pcm, candidate_pcm, reference_stable, candidate_stable):
    """The unchanged complete-output rule; caller retains this result before failure."""
    return dict(complete_pcm_bytes_exact=reference_pcm.tobytes() == candidate_pcm.tobytes(),
                controls_and_fp_exact=reference_stable == candidate_stable,
                offset_samples=0, fitting='none')
