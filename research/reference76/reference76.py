"""Frozen 24-capture Studio Live on/off vocal comparison, using DSP Lab hosts.

``prepare`` reads source/metadata and hashes opaque files but never decodes
audio, compiles, or loads a plugin. ``execute`` is a separate explicitly
authorized stage. Its fresh-process native ABI adapter is maintained under
comparison/; normal licensed VST3 loading belongs entirely to DSP Lab.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata as metadata
import importlib.util
import json
import math
import os
import platform
import plistlib
import resource
import shlex
import shutil
import subprocess
import sys
import time
import warnings

import numpy as np
from scipy.io import wavfile

from dsp_lab.audio import read_stereo, read_float32_stereo
from dsp_lab.cpp import get_include, run_mpc_build
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PIN = 'a78841f89c93baeea496ae19b5ce8a5354c995ee'
BASE = '55e87d2'
RATE, BLOCK, TAIL = 44100, 128, 44100
REFERENCE = Path('/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3')
SOURCE = ROOT / 'plugins/VoxShift'
ADAPTER = ROOT / 'comparison/candidate_host.py'
INPUT_MANIFEST = ROOT / 'measurements/pitch-guard-inputs/clip-manifest.json'
INPUTS = {
    'splice-04': dict(sha256='9c4126a78bfe4a6bd70b677bbd215756813b486c365dbf241192addfb1f46b4a',
        bytes=4044288, frames=672000,
        decoded_f32_sha256='c12e451b56e6863c45a9034db5e686939027f76af354d2c580b47a56e39e77b5'),
    'splice-06': dict(sha256='d8cd7ffa38786950bb549381258b26897504de1651cf4a64d938f562037c133d',
        bytes=7709742, frames=1282909,
        decoded_f32_sha256='046bfb983151ae2a7352b32ab4a20a9dd3fe3eba216301148dd9ff766fc9c552'),
}
ORDER = ('formantlink', 'bypass', 'shiftmode', 'pitch_semitones', 'formant_semitones', 'drive', 'mix')
CONTROL_ORDER = ['Link=0', 'Output', 'Pitch', 'Formant', 'Mode', 'Drive', 'Mix', 'Bypass', 'Link=requested', 'read_all']
CONTROLS = dict(Output=0., Pitch=0., Formant=0., Link=0., Mode=0., Drive=0., Mix=100., Bypass=0.)
STATES = (
    ('neutral', {}), ('pitch_down12', dict(Pitch=-12.)),
    ('formant_down12', dict(Formant=-12.)),
    ('deep_house_output0', dict(Pitch=-12., Formant=-3., Drive=15., Mix=55.)),
)
ROLES = ('reference', 'studio_live_off', 'studio_live_on')


def require(condition, text):
    if not condition:
        raise ValueError(text)


def identity(path):
    path = Path(path).absolute()
    require(path.is_file() and not path.is_symlink(), 'Expected regular bound file: ' + str(path))
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def pcm_hash(audio):
    return hashlib.sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def inventory(root):
    root = Path(root)
    # Shared traversal/hashing; this study only chooses ignored entries and
    # adds byte sizes to its source-binding schema.
    return {name: dict(sha256=digest, bytes=(root / name).stat().st_size)
        for name, digest in bundle_hashes(root).items()
        if '__pycache__' not in Path(name).parts and Path(name).name != '.DS_Store'
        and not (root / name).is_symlink()}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def metrics_module():
    return load_module(HERE / 'metrics76.py', 'voxshift_reference76_metrics')


def case_rows():
    rows = []
    for fixture in INPUTS:
        for state, edits in STATES:
            native = dict(CONTROLS, **edits)
            reference = dict(formantlink=False, bypass=False, shiftmode='Transpose',
                pitch_semitones=native['Pitch'], formant_semitones=native['Formant'],
                drive=native['Drive'] / 10., mix=native['Mix'])
            for role in ROLES:
                rows.append(dict(id=fixture + '/' + state + '/' + role, fixture=fixture, state=state,
                    role=role, controls=reference if role == 'reference' else native,
                    latency_policy=None if role == 'reference' else ('fixed' if role.endswith('off') else 'adaptive')))
    return rows


def reference_readback_matches(actual, requested, atol=1.e-6):
    """Apply this study's declared typed physical-control acceptance policy."""
    if set(actual) != set(requested):
        return False
    for name, wanted in requested.items():
        got = actual[name]
        if isinstance(wanted, bool):
            accepted = type(got) is bool and got == wanted
        elif isinstance(wanted, str):
            accepted = type(got) is str and got == wanted
        else:
            accepted = (isinstance(got, (int, float)) and not isinstance(got, bool)
                and math.isclose(got, wanted, rel_tol=0., abs_tol=atol))
        if not accepted:
            return False
    return True


def environment():
    import dsp_lab
    actual = toolchain()
    require(actual['source_commit'] == PIN, 'Use the declared full production tools pin')
    dist = metadata.distribution('freqheads-dsp-lab')
    direct = json.loads(dist.read_text('direct_url.json'))
    require(direct.get('vcs_info', {}).get('commit_id') == PIN and
        not direct.get('dir_info', {}).get('editable'), 'A noneditable published Git installation is required')
    site = Path(dsp_lab.__file__).parent.parent
    native = list(site.glob('pedalboard_native*.so'))
    require(len(native) == 1 and metadata.version('pedalboard') == '0.9.26', 'Declared host binary unavailable')
    return dict(toolchain=actual, direct_url=direct, python_invocation=str(Path(sys.executable).absolute()),
        python_executable=dict(path=str(Path(sys.executable).resolve()), sha256=sha256(Path(sys.executable).resolve())),
        python_version=sys.version, platform=platform.platform(),
        versions={name: metadata.version(name) for name in ('numpy', 'scipy', 'pedalboard', 'Pillow')},
        shared_modules=inventory(Path(dsp_lab.__file__).parent),
        include_path=str(get_include()), include_inventory=inventory(get_include()),
        host_native=identity(native[0]))


def compiler_binding():
    """Freeze the existing SDK's selected macOS compiler/SDK metadata only."""
    compiler = next((shutil.which(name) for name in ('c++', 'g++', 'clang++') if shutil.which(name)), None)
    require(compiler is not None, 'SDK system compiler unavailable')
    def text(command):
        child = run_case(command, timeout=10, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        child.check_returncode()
        return child.stdout.strip()
    sdk = Path(text(['xcrun', '--show-sdk-path']))
    selected = Path(text(['xcrun', '--find', 'clang++']))
    headers = sdk / 'usr/include/c++/v1'
    require(headers.is_dir(), 'SDK-selected libc++ headers unavailable')
    markers = [p for p in (sdk / 'SDKSettings.json', sdk / 'SDKSettings.plist',
        headers / '__config', headers / '__config_site') if p.is_file()]
    require(bool(markers), 'Selected SDK identity markers unavailable')
    return dict(invocation=compiler, resolved_binary=identity(Path(compiler).resolve()),
        version_stdout=text([compiler, '--version']), xcrun_clang=identity(selected.resolve()),
        selected_sdk=str(sdk), libcxx_header_policy=['-isystem', str(headers)],
        sdk_markers=[identity(p.resolve()) for p in markers],
        arithmetic='SDK-O2/default contraction; no unsafe math or alternate FP policy')


def verify_native_compile_log(text, binary, binding):
    """Check the actual maintained-builder command against the frozen recipe."""
    commands = [shlex.split(line.strip()[2:]) for line in text.splitlines() if line.strip().startswith('$ ')]
    matches = [argv for argv in commands if '-o' in argv and argv[argv.index('-o') + 1] == str(binary)]
    require(len(matches) == 1, 'One actual native-library compiler argv required')
    argv = matches[0]
    require(argv[0] == binding['invocation'] and '-O2' in argv and
        '-ffast-math' not in argv and '-Ofast' not in argv and
        not any(arg.startswith('-ffp-contract=') for arg in argv), 'Actual native compiler/arithmetic differs')
    header = binding['libcxx_header_policy']
    require(any(argv[i:i + 2] == header for i in range(len(argv) - 1)), 'Selected SDK libc++ policy differs')
    return argv


def prepare(output):
    """Freeze the source-first plan without audio decoding, build or host load."""
    require(not output.exists(), 'Fresh plan directory required')
    env = environment()
    compiler = compiler_binding()
    info = plistlib.loads((REFERENCE / 'Contents/Info.plist').read_bytes())
    require(info['CFBundleVersion'] == '5.5.4.18982', 'Installed reference build version differs')
    records = {r['id']: r for r in json.loads(INPUT_MANIFEST.read_text())['records']}
    fixtures = []
    for name, expected in INPUTS.items():
        record = records[name]
        path = Path(record['local_path'])
        require(path.is_relative_to(ROOT / 'measurements/pitch-guard-inputs') and
            record['copy_complete_before_local_header_or_audio_read'] is True and record['exact_copy_verified'] is True,
            'Only the already copied and verified local original may be used')
        bound = identity(path)
        require(bound['sha256'] == expected['sha256'] and bound['bytes'] == expected['bytes'] and
            record['local_probe']['sample_rate'] == RATE and record['local_probe']['channels'] == 2 and
            record['local_probe']['frames'] == expected['frames'], 'Original source metadata/identity differs')
        fixtures.append(dict(id=name, original=bound, **expected,
            tail_frames=TAIL, prepared_frames=expected['frames'] + TAIL,
            last_callback_frames=(expected['frames'] + TAIL) % BLOCK or BLOCK,
            expected_decode_warning_count=1))
    output.mkdir(parents=True)
    freeze = output / 'freeze'
    project, sdk = freeze / 'project', freeze / 'sdk'
    project.mkdir(parents=True); sdk.mkdir()
    shutil.copytree(SOURCE / 'src', project / 'src', ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
    shutil.copyfile(SOURCE / 'plugin.json', project / 'plugin.json')
    for name in ('framework', 'scripts'):
        shutil.copytree(ROOT / name, sdk / name, ignore=shutil.ignore_patterns('__pycache__', '.DS_Store'))
    shutil.copyfile(ROOT / 'VERSION', sdk / 'VERSION')
    plan = dict(schema='voxshift-reference76-plan-v1', status='prepared_source_only_awaiting_independent_review',
        objective='Characterize current Studio Live off/on vocal continuity and differences from the installed licensed reference; no sound-equivalence claim',
        production_base=BASE, production_source_inventory=inventory(project), sdk_inventory=inventory(sdk),
        frozen_project=str(project), frozen_sdk=str(sdk), environment=env, compiler=compiler,
        adapter=identity(ADAPTER), recipes={p.name: identity(p) for p in sorted(HERE.iterdir()) if p.is_file()},
        acquisition_manifest=identity(INPUT_MANIFEST), fixtures=fixtures,
        reference=dict(bundle=str(REFERENCE), format='VST3', version='5.5.4.18982',
            actual_bundle_version=info['CFBundleVersion'], identifier=info['CFBundleIdentifier'],
            bundle_sha256=bundle_hashes(REFERENCE)),
        sample_rate=RATE, block_frames=BLOCK, tail_frames=TAIL, expected_captures=24,
        cases=case_rows(), reference_control_order=list(ORDER), native_control_order=CONTROL_ORDER,
        input_policy='Read already-copied original with DSP Lab read_stereo: PCM24 left-aligned int32 / 2**31, Float32 pack once; preserve full stereo/level; append exactly44100zeros; no resampling/crop/preroll/framing/warmup exclusion',
        final_callback='At most128frames; exact final partial size recorded per fixture; no extra block-framing zeros',
        reset='Fresh process and instance per capture; controls before native mains-on; reference reset=False',
        native_build=dict(api='dsp_lab.cpp.run_mpc_build', definitions=[
            'VOXSHIFT_STUDIO_RENDERER=1', 'VOXSHIFT_GUIDED_STEREO_RENDERER=0'],
            arguments=['--target', 'native', '--toolchain', 'gcc', '--no-ui', '--verbose'],
            optimization='SDK production-O2, default compiler contraction; no unsafe-math override',
            expected_parameters=14, expected_outputs=2),
        live_policy='Studio actualFixedStudio/AdaptiveNeutral; shifted states retain2048samples; this is not the separate rolling renderer',
        deep_house_label='Factory DeepHouse sound controls with Output reset from-3dB to0dB for the common physical-control comparison; not the exact factory preset',
        metrics=metrics_module().POLICY,
        chronology_views=['raw offset0 complete output', 'separate reported-latency-origin slices with explicit support/tail truncation, no fitted alignment'],
        reference_physical_controls_atol=1.e-6,
        native_physical_controls_atol=4.e-6,
        native_normalized_controls_atol=1.e-6,
        execution=dict(serial=True, retries=0, build_timeout_seconds=120, capture_timeout_seconds=45,
            outer_budget_seconds=600, stop_on_protocol_failure=True,
            quality_failures='Retain and continue complete declared cases; not a sonic acceptance gate'),
        retention=dict(audio='Case triplet only in DSP Lab audio_workspace; removed after paired scalar metrics; all owned workspace removed on success/failure',
            durable='Source/plan/environment/input/binary identities, manifests, command/exit receipts, scalar envelope/band/waveform measurements, failed cases and cleanup status',
            environment='Fresh dedicated environment retained; no archived environment upgraded',
            listening_media='No generated listening media retained in this24capture baseline'),
        excluded_claims=['No rolling renderer/candidate promotion', 'No hardware or CPU/callback-deadline result',
            'No F0/formant ground truth from natural voices', 'No automatic pulse-free verdict or normalization'],
        no_audio_decoded=True, no_build=True, no_plugin_loaded=True, no_device_action=True)
    write_json(output / 'plan.json', plan)
    print(json.dumps(identity(output / 'plan.json')))


def verify_plan(plan_path, expected_sha):
    require(sha256(plan_path) == expected_sha, 'Reviewed plan hash differs')
    plan = json.loads(plan_path.read_text())
    require(plan['schema'] == 'voxshift-reference76-plan-v1' and plan['expected_captures'] == 24 and
        plan['cases'] == case_rows() and plan['metrics'] == metrics_module().POLICY, 'Declared cases/metrics changed')
    require(plan['environment'] == environment(), 'Frozen environment differs')
    require(plan['compiler'] == compiler_binding(), 'Frozen selected compiler/SDK differs')
    require(inventory(Path(plan['frozen_project'])) == plan['production_source_inventory'] and
        inventory(Path(plan['frozen_sdk'])) == plan['sdk_inventory'], 'Frozen source/SDK differs')
    require(identity(ADAPTER) == plan['adapter'], 'Native ABI adapter differs')
    for item in plan['recipes'].values():
        require(identity(item['path']) == item, 'Recipe changed after source freeze')
    require(bundle_hashes(REFERENCE) == plan['reference']['bundle_sha256'], 'Installed reference bundle differs')
    for fixture in plan['fixtures']:
        require(identity(fixture['original']['path']) == fixture['original'], 'Local original differs')
    return plan


def build(plan_path, expected_sha, project, sdk):
    """Separate build subprocess; never called by prepare or unit tests."""
    plan = verify_plan(plan_path, expected_sha)
    require(inventory(project) == plan['production_source_inventory'] and
        inventory(sdk) == plan['sdk_inventory'], 'Disposable build copy differs')
    args = [str(project)] + plan['native_build']['arguments']
    for definition in plan['native_build']['definitions']:
        args += ['--define', definition]
    code = run_mpc_build(sdk, args)
    require(code == 0, 'Shared SDK builder returned a failure')


def verify_candidate_manifest(manifest, case, frames):
    require(manifest['settings'] == case['controls'] and manifest['frames'] == frames and
        manifest['sample_rate'] == RATE and manifest['block_size'] == BLOCK and
        manifest['host_latency_compensation'] is False and manifest['normalization'] == 'none', 'Native capture metadata differs')
    policy = manifest['latency_policy']
    want = 0 if case['latency_policy'] == 'fixed' else 1
    expected_applied = 0 if want == 1 and case['state'] == 'neutral' else 2048
    require(policy['api_version'] == 1 and policy['adaptive_capable'] is True and
        policy['selection'] == 'selected' and policy['effective'] == case['latency_policy'], 'Requested Live policy was not accepted')
    for key in ('before_audio', 'after_audio'):
        row = policy[key]
        require(row['accepted_policy'] == want and row['adaptive_capable'] is True and
            row['applied_latency_samples'] == expected_applied and row['live_parameter_index'] == 13 and
            row['live_normalized'] == float(want), 'Accepted Live/policy observation differs: ' + key)
    snapshot = manifest['ui_snapshot']
    require(len(snapshot) == 14 and snapshot[13]['name'] == 'Live' and snapshot[13]['normalized'] == float(want),
        'Current appended Live control unavailable')
    for name, wanted in case['controls'].items():
        require(math.isclose(manifest['readback'][name]['units'], wanted, rel_tol=0., abs_tol=4.e-6), 'Physical native control differs')


def execute(plan_path, expected_sha, output):
    """Run exactly the reviewed build and24captures; preserve failed attempts."""
    require(not output.exists(), 'Fresh execution directory required; never overwrite or retry')
    plan = verify_plan(plan_path, expected_sha)
    output.mkdir(parents=True)
    report = dict(schema='voxshift-reference76-run-v1', status='started', plan=identity(plan_path),
        cases=[], pairs=[], policy_equalities=[], build=None, no_device_action=True,
        started_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), no_audio_network_transfer=True)
    result_path = output / 'result.json'
    save = lambda: write_json(result_path, report)
    started = time.monotonic(); work = None
    core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, core[1]))
        with audio_workspace() as work:
            report['owned_workspace'] = str(work); save()
            project, sdk = work / 'project', work / 'sdk'
            shutil.copytree(plan['frozen_project'], project); shutil.copytree(plan['frozen_sdk'], sdk)
            command = [sys.executable, '-I', '-B', str(Path(__file__).resolve()), 'build',
                '--plan', str(plan_path), '--plan-sha256', expected_sha, '--project', str(project), '--sdk', str(sdk)]
            child = run_case(command, timeout=plan['execution']['build_timeout_seconds'],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            (output / 'build.log').write_text(child.stdout)
            report['build'] = dict(command=command, returncode=child.returncode, log=identity(output / 'build.log'))
            save(); child.check_returncode()
            binary = project / 'build/native/voxshift.dylib'
            require(binary.is_file(), 'Actual macOS native build artifact missing')
            report['build']['binary'] = identity(binary)
            report['build']['actual_native_compiler_argv'] = verify_native_compile_log(child.stdout, binary, plan['compiler'])
            params = json.loads((project / 'build/params.json').read_text())
            report['build']['parameter_dump'] = params
            prepared = {}
            # Decode and verify all shared prepared inputs before first audio capture.
            for fixture in plan['fixtures']:
                with warnings.catch_warnings(record=True) as seen:
                    warnings.simplefilter('always')
                    original = np.ascontiguousarray(read_stereo(fixture['original']['path'], RATE), dtype=np.float32)
                require(len(seen) == fixture['expected_decode_warning_count'] and
                    original.shape == (fixture['frames'], 2) and pcm_hash(original) == fixture['decoded_f32_sha256'],
                    'Original full native-rate decode differs')
                values = np.concatenate((original, np.zeros((TAIL, 2), dtype=np.float32)))
                path = work / (fixture['id'] + '.wav'); wavfile.write(path, RATE, values)
                require(np.array_equal(read_float32_stereo(path, RATE), values), 'Prepared Float32 roundtrip differs')
                prepared[fixture['id']] = dict(path=path, values=values,
                    binding=dict(file=identity(path), frames=len(values), body_frames=len(original),
                        decoded_f32_sha256=pcm_hash(values), body_decoded_f32_sha256=pcm_hash(original),
                        zero_tail_frames=TAIL, zero_tail_exact=bool(np.all(values[len(original):] == 0.)),
                        decode_warnings=[dict(type=type(w.message).__name__, text=str(w.message)) for w in seen]))
            report['prepared_inputs'] = {name: row['binding'] for name, row in prepared.items()}; save()
            triplet = {}; triplet_dir = None
            for case in plan['cases']:
                require(time.monotonic() - started < plan['execution']['outer_budget_seconds'] - plan['execution']['capture_timeout_seconds'],
                    'Original intact-case execution budget exhausted; remaining cases incomplete')
                name = case['id'].replace('/', '__')
                if case['role'] == 'reference':
                    triplet_dir = work / (case['fixture'] + '__' + case['state']); triplet_dir.mkdir()
                    triplet = {}
                source = prepared[case['fixture']]
                row = dict(id=case['id'], status='started'); report['cases'].append(row); save()
                manifest_path = output / (name + '-manifest.json')
                if case['role'] == 'reference':
                    settings = triplet_dir / 'settings.json'; write_json(settings, case['controls'])
                    capture = triplet_dir / 'reference'
                    command = [sys.executable, '-I', '-B', '-m', 'dsp_lab', 'capture-effect', str(REFERENCE),
                        str(source['path']), '--output', str(capture), '--settings', str(settings),
                        '--sample-rate', str(RATE), '--block', str(BLOCK), '--no-reset', '--parameter-atol', '1e-6']
                    child = run_case(command, timeout=plan['execution']['capture_timeout_seconds'],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    row.update(command=command, returncode=child.returncode, stderr=child.stderr)
                    if (capture / 'failure.json').is_file():
                        shutil.copyfile(capture / 'failure.json', output / (name + '-failure.json'))
                    save(); child.check_returncode()
                    manifest = json.loads((capture / 'manifest.json').read_text())
                    # Preserve rejected readbacks/latency/hash metadata before
                    # a protocol check can raise and dispose of case audio.
                    write_json(manifest_path, manifest)
                    row['actual_manifest_before_acceptance'] = identity(manifest_path); save()
                    require(manifest['status'] == 'captured' and manifest['settings'] == case['controls'] and
                        reference_readback_matches(manifest['readback'], case['controls'],
                            plan['reference_physical_controls_atol']) and manifest['reset'] is False and
                        manifest['host_latency_compensation'] is False and manifest['normalization'] == 'none' and
                        manifest['sample_rate'] == RATE and manifest['block_size'] == BLOCK and
                        manifest['input']['sha256'] == source['binding']['file']['sha256'] and
                        manifest['plugin_sha256'] == plan['reference']['bundle_sha256'] and
                        manifest['dsp_lab']['source_commit'] == PIN, 'Reference capture metadata differs')
                    audio = read_float32_stereo(capture / 'output.wav', RATE)
                else:
                    config = dict(plugin=str(binary), rate=RATE, block=BLOCK, controls=case['controls'],
                        program=0, telemetry=False, control_order=CONTROL_ORDER, latency_policy=case['latency_policy'])
                    config_path = triplet_dir / (case['role'] + '.json'); write_json(config_path, config)
                    command = [sys.executable, '-I', '-B', str(ADAPTER), str(config_path), str(manifest_path)]
                    row['command'] = command; save()
                    audio = render_float32(command, source['values'], timeout=plan['execution']['capture_timeout_seconds'])
                    manifest = json.loads(manifest_path.read_text())
                    verify_candidate_manifest(manifest, case, len(source['values']))
                    require(manifest['plugin_sha256'] == report['build']['binary']['sha256'] and
                        manifest['dsp_lab']['source_commit'] == PIN, 'Native source/tools identity differs')
                    row['returncode'] = 0
                require(audio.shape == source['values'].shape and np.isfinite(audio).all(), 'Complete capture shape/finite check failed')
                write_json(manifest_path, manifest)
                row.update(status='captured', frames=len(audio), decoded_f32_sha256=pcm_hash(audio),
                    manifest=identity(manifest_path), reported_latency_samples=int(manifest['reported_latency_samples']))
                triplet[case['role']] = dict(audio=audio, manifest=manifest, row=row); save()
                if case['role'] == 'studio_live_on':
                    reference = triplet['reference']
                    for role in ('studio_live_off', 'studio_live_on'):
                        candidate = triplet[role]
                        measured = metrics_module().compare_capture_pair(reference['audio'], candidate['audio'],
                            source['binding']['body_frames'], int(reference['manifest']['reported_latency_samples']),
                            int(candidate['manifest']['reported_latency_samples']))
                        metric_path = output / (case['fixture'] + '__' + case['state'] + '__' + role + '-metrics.json')
                        write_json(metric_path, measured)
                        report['pairs'].append(dict(fixture=case['fixture'], state=case['state'], role=role, metrics=identity(metric_path)))
                    off, on = (triplet[role]['audio'] for role in ('studio_live_off', 'studio_live_on'))
                    report['policy_equalities'].append(dict(fixture=case['fixture'], state=case['state'],
                        expected_complete_pcm_equal=case['state'] != 'neutral', complete_pcm_equal=bool(np.array_equal(off, on)),
                        max_abs_difference=float(np.max(np.abs(off.astype(np.float64) - on.astype(np.float64)))),
                        interpretation='Shifted policy-equality control; neutral has intentionally different timelines'))
                    triplet.clear(); shutil.rmtree(triplet_dir); save()
            require(len(report['cases']) == 24 and all(r['status'] == 'captured' for r in report['cases']) and
                len(report['pairs']) == 16 and len(report['policy_equalities']) == 8, 'Declared cohort incomplete')
            report['status'] = 'complete24captures_characterization_only'; save()
    except BaseException as error:
        report.update(status='failed_or_incomplete_no_retry', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, core)
        report.update(elapsed_seconds=time.monotonic() - started,
            owned_workspace_removed=work is not None and not work.exists(),
            completed_captures=sum(r['status'] == 'captured' for r in report['cases']),
            incomplete_case_ids=[c['id'] for c in plan['cases'] if c['id'] not in
                {r['id'] for r in report['cases'] if r['status'] == 'captured'}])
        save()
    print(json.dumps(dict(result=str(result_path), status=report['status'], captures=report['completed_captures'])))


def main():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, 'Use -I -B without-O')
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--output', type=Path, required=True)
    for action in ('execute', 'build'):
        p = sub.add_parser(action); p.add_argument('--plan', type=Path, required=True)
        p.add_argument('--plan-sha256', required=True)
        if action == 'execute': p.add_argument('--output', type=Path, required=True)
        else:
            p.add_argument('--project', type=Path, required=True); p.add_argument('--sdk', type=Path, required=True)
    args = parser.parse_args()
    if args.action == 'prepare': prepare(args.output.absolute())
    elif args.action == 'execute': execute(args.plan.absolute(), args.plan_sha256, args.output.absolute())
    else: build(args.plan.absolute(), args.plan_sha256, args.project.absolute(), args.sdk.absolute())


if __name__ == '__main__': main()
