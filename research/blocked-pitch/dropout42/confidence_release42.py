"""Prospective current-evidence confidence-release diagnosis, source first.

prepare freezes two complete source/support/header roles without compiling or
rendering. build and run require separate expiring root grants. The baseline
uses the new tracker API with release unset and must reproduce the installed
actual SDK bit for bit. The candidate sets only release=.85. Both retain the
near-global selector, gate110, gain350us, 58b0 shared headers and all32flags.

This is a finite native signal diagnosis of volume pulsing, not a perceptual,
deadline, device, or production qualification. DSP Lab owns child transport,
workspaces, metrics and provenance. Private media stay on this Mac. The recipe
counts every10/50ms window in aggregate distributions; per-window envelopes,
dense traces and generated audio remain disposable.
"""
from pathlib import Path
import argparse
import copy
import importlib.util
import json
import math
import resource
import shutil
import sys

import numpy as np
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import harmonic_components, rms
from dsp_lab.provenance import ArtifactSnapshot, write_json
from dsp_lab.signals import stereo
from dsp_lab.workspace import audio_workspace, run_case


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
HELPERS = {
    HERE / 'diagnostic42.py': '6a5432ea100e624cc30006b0bad6a65a01d1090204533d96129f33e405058c6b',
    HERE / 'diagnostic42_splice.py': '29544b69c972cd74e85a6956dba86f18560abdc9e5aca234542c128832253e4e',
    HERE.parent / 'worker41/loading41.py': 'a9c241b853b591db4a02d3a2f93ad432f93437ed911a79beb6750e3827c6f08c',
}
# Check the complete import chain before executing either explicitly bound
# helper module. No sys.path/PYTHONPATH or sibling-package fallback is used.
with ArtifactSnapshot() as _snapshot:
    for _path, _expected in HELPERS.items():
        if _snapshot.sha256(_path) != _expected:
            raise ValueError('Frozen diagnostic helper changed: ' + str(_path))
_spec = importlib.util.spec_from_file_location('voxshift_confidence_release42_splice', HERE / 'diagnostic42_splice.py')
splice = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = splice
_spec.loader.exec_module(splice)
old = splice.old
require, identity, inventory, read_bound = old.require, old.identity, old.inventory, old.read_bound

RATE, BLOCK = 44100, 128
LEVEL_WINDOWS = (441, 2205)  # Source-aligned10ms and50ms, declared before use.
SETTINGS = dict(id='installed110', minimum_render_pitch_hz=110., model_gain_seconds=.00035)
ROLE_IDS = ('api-unset', 'release85')
CLIP_IDS = ('splice-02', 'splice-04')
BOUND = old.OWN / 'first-selector-trace-plan01/plan.json'
BOUND_SHA = 'dda401beb794c156b4609d7e400f9111c81e95b751207ba3c7868212519b9842'
PROFILE = HERE / 'confidence-hysteresis04'
PROFILE_PLAN_SHA = '3126c86c2df950f6d0adad290ffd973fa228b9dd00bf67cd65b9841e6f92191b'
PROFILE_PROBE_SHA = '3a018103c9226ec3074070e7cb8ed68ab2a5865de0f794ecdab53ab96c828695'
PATCH_SHA = 'd68acf93a2c27f361e7f40f8fa1cbf6063afc1d390af2ee510f1ef7cb86f2e1b'
TRACKER_SHA = '2e54332f650da7b3f376d84b9a0929b14c88f80ced26d05a0d3f93bd4ec4b83d'
ENGINE_SHA = '79cc31804d8d087cc36639610649f136600b63193bab9f83f1608df1ec80a550'
OLD_TRACKER_SHA = 'a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf'
OLD_ENGINE_SHA = '46bc0ba5c7a9d46fdaaf63d6046179c9fbfaea471509806a8efbfe1f44b2546f'
RELEASE_LINE = '            adaptive.minimumYinReleaseConfidence=.85;\n'
ARTIFACTS = Path('/private/tmp/voxshift-dropout42-confidence-release-active01')
NOISE_LEVELS = (0., .04, .06, .07, .08, .09, .10, .12, .16)
PHASES = (0., .25)
HARMONIC_WINDOWS = {'clean_pre150ms': (.225, .375), 'burst_inner150ms': (.525, .675),
                    'clean_post150ms': (.9, 1.05)}
EXTRA_FIELDS = (
    ('local_samples_seen', 'double(local.samplesSeen)'),
    ('full_range_period_samples', 'local.fullRange.periodSamples'),
    ('full_range_samples_seen', 'double(local.fullRange.samplesSeen)'),
    ('release_hz', 'local.confidenceReleaseSelection.frequencyHz'),
    ('release_period_samples', 'local.confidenceReleaseSelection.periodSamples'),
    ('release_confidence', 'local.confidenceReleaseSelection.confidence'),
    ('release_rms', 'local.confidenceReleaseSelection.rms'),
    ('release_ready', 'double(local.confidenceReleaseSelection.ready)'),
    ('release_voiced', 'double(local.confidenceReleaseSelection.voiced)'),
    ('release_updated', 'double(local.confidenceReleaseSelection.updated)'),
    ('release_samples_seen', 'double(local.confidenceReleaseSelection.samplesSeen)'),
    ('release_estimate_sample', 'double(local.confidenceReleaseSelection.estimateSample)'),
    ('release_selected_lag', 'double(local.confidenceReleaseSelectedLag)'),
    ('release_near_minimum_troughs', 'double(local.confidenceReleaseNearMinimumTroughs)'),
    ('release_resolver_used', 'double(local.confidenceReleaseResolverUsed)'),
    ('release_from_entry_selection', 'double(local.confidenceReleaseFromEntrySelection)'),
    ('release_continuation_qualified', 'double(local.confidenceContinuationQualified)'),
    ('confirmed_by_confidence_hysteresis', 'double(local.confirmedByConfidenceHysteresis)'),
    ('release_crossing_agreement_assessed', 'double(local.confidenceReleaseCrossingAgreementAssessed)'),
    ('release_crossing_agreeing_candidates', 'double(local.confidenceReleaseAgreeingCandidates)'),
    ('release_crossing_yin_conflict', 'double(local.confidenceReleaseCrossingYinConflict)'),
    ('confirmed_period_samples', 'local.confirmed.periodSamples'),
    ('confirmed_yin_confidence', 'local.confirmed.yinConfidence'),
    ('confirmed_evidence_sample', 'double(local.confirmed.evidenceSample)'),
    ('confirmed_evidence_age_samples', 'double(local.confirmed.evidenceAgeSamples)'),
    ('confirmed_agreeing_candidates', 'double(local.confirmed.agreeingCandidates)'),
)
# Explicitly raw/input/control observations only. Confirmation, sourceHz,
# smoothing, captures, model gains, periodic/innovation/wet/output may change.
PROTECTED = (
    'frame', 'callback', 'callback_offset', 'observation_samples',
    'local_samples_seen', 'pitch_ratio', 'formant_ratio',
    'analysis_reference_channel', 'analysis_reference_switches', 'analysis_reference_invalid_frames',
    'full_range_hz', 'full_range_confidence', 'full_range_ready', 'full_range_voiced',
    'full_range_updated', 'full_range_rms', 'full_range_estimate_sample',
    'full_range_period_samples', 'full_range_samples_seen', 'dry_l', 'dry_r',
)


def bound_inputs():
    for path, digest in HELPERS.items():
        require(identity(path)['sha256'] == digest, 'Explicit imported helper changed')
    binding, plan = read_bound(BOUND)
    require(binding['sha256'] == BOUND_SHA and plan['rate'] == RATE and plan['block'] == BLOCK,
            'Exact installed-role source plan required')
    role = plan['roles'][0]
    require(role['id'] == 'near-global' and len(role['flags']) == 32 and
            role['candidate']['identity']['toolchain']['source_commit'] == old.PIN,
            'Installed near-global/32flags/58pin required')
    require(role['source_inventory']['AdaptiveVoiceTracker.h']['sha256'] == OLD_TRACKER_SHA and
            role['source_inventory']['LowLatencyVoiceEngine.h']['sha256'] == OLD_ENGINE_SHA,
            'Installed source policy changed')
    check_role(role)
    for key in ('sdk_observer',):
        require(identity(plan[key]['path']) == plan[key], 'Actual SDK observer changed')
    policy_id, policy = read_bound(PROFILE / 'PROSPECTIVE_PLAN.json')
    require(policy_id['sha256'] == PROFILE_PLAN_SHA and
            identity(PROFILE / 'current-curve-release85.patch')['sha256'] == PATCH_SHA and
            identity(PROFILE / 'confidence_release44.cpp')['sha256'] == PROFILE_PROBE_SHA and
            identity(PROFILE / 'candidate/src/AdaptiveVoiceTracker.h')['sha256'] == TRACKER_SHA and
            identity(PROFILE / 'candidate/src/LowLatencyVoiceEngine.h')['sha256'] == ENGINE_SHA,
            'Reviewed current-evidence04 source/prospective plan changed')
    require(tuple(policy['synthetic']['predeclared_noise_peak_levels']) == NOISE_LEVELS and
            tuple(policy['synthetic']['phase_cycles']) == PHASES,
            'Prescribed finite fixture levels/phases changed')
    return binding, plan, role, policy_id


def check_role(role):
    root = Path(role['freeze'])
    require(inventory(root / old.SOURCE_RELATIVE) == role['source_inventory'] and
            inventory(root / 'framework') == role['framework_inventory'] and
            inventory(role['candidate']['identity']['include']) == role['candidate']['headers'],
            'Complete role source/support/shared closure changed')
    for key in ('frozen_probe', 'compiler', 'sdk_library'):
        require(identity(role[key]['path']) == role[key], 'Role artifact changed: ' + key)


def observer_source(original):
    needle = ' X("output_r",double(st.outputR))'
    require(original.count(needle) == 1, 'Unique frozen observer append site required')
    suffix = ' \\\n'.join(' X("' + name + '",' + expression + ')' for name, expression in EXTRA_FIELDS)
    return original.replace(needle, needle + ' \\\n' + suffix, 1)


def synthetic_definitions():
    recipes = [('clean220', 'clean', 0.)]
    recipes += [('burst220-' + format(level, '.2f'), 'burst', level) for level in NOISE_LEVELS]
    recipes += [('cold220-noise010', 'coldNoise', .10), ('true-silence-reacquisition', 'silence', 0.),
                ('true-note330', 'note', 0.), ('true-note330-in-noise', 'noteNoise', .10),
                ('pure-noise', 'noiseOnly', .16)]
    return [dict(id=name + '-phase' + format(phase, '.2f'), kind=kind, noise_peak=noise,
                 phase_cycles=phase, frames=round(1.2 * RATE))
            for phase in PHASES for name, kind, noise in recipes]


def synthetic_source(case):
    """Frozen VoxShift fixture, matching04's scalar phase/RNG order at44.1k.

    Both channels receive the same Float-narrowed input so the engine's actual
    analysis stream has the mono fixture level. No externally filtered stream
    or generator F0 is supplied to the engine or to natural-audio references.
    """
    result = np.empty(case['frames'], dtype=np.float32)
    phase, rng = case['phase_cycles'], 0x12345678
    tau = 6.283185307179586476925286766559
    for n in range(len(result)):
        t = n / RATE
        burst = .45 <= t < .75
        changed = case['kind'] in ('note', 'noteNoise') and t >= .60
        hz = 330. if changed else 220.
        value = .2 * math.sin(tau * phase)
        if case['kind'] == 'noiseOnly' or (case['kind'] == 'silence' and .45 <= t < .95):
            value = 0.
        rng = (rng ^ ((rng << 13) & 0xffffffff)) & 0xffffffff
        rng = (rng ^ (rng >> 17)) & 0xffffffff
        rng = (rng ^ ((rng << 5) & 0xffffffff)) & 0xffffffff
        noise = rng / 2147483648. - 1.
        envelope = 0.
        if burst:
            edge = min(1., max(0., min((t - .45) / .01, (.75 - t) / .01)))
            envelope = .5 - .5 * math.cos(.5 * tau * edge)
        if case['kind'] in ('coldNoise', 'noiseOnly'):
            envelope = 1.
        result[n] = value + case['noise_peak'] * envelope * noise
        phase += hz / RATE
        phase -= math.floor(phase)
    return np.ascontiguousarray(stereo(result, result), dtype='<f4')


def prepare(args):
    tools = old.tools()
    base_id, base, installed, policy_id = bound_inputs()
    out = old.output(args.output)
    # Everything selected by a future compiler is durable and inventoried
    # before any build phase is possible, including the complete64 headers.
    shared_root = out / 'freeze/shared/include'
    shutil.copytree(installed['candidate']['identity']['include'], shared_root)
    original = Path(installed['frozen_probe']['path']).read_text()
    require(identity(installed['frozen_probe']['path'])['sha256'] == splice.PROBE_SHA,
            'Unchanged91-column observer base required')
    probe = out / 'freeze/confidence_release42_probe.cpp'
    probe.write_text(observer_source(original))
    roles = []
    for name in ROLE_IDS:
        role = copy.deepcopy(installed)
        root = out / 'freeze' / name
        shutil.copytree(Path(installed['freeze']) / old.SOURCE_RELATIVE, root / old.SOURCE_RELATIVE)
        shutil.copytree(Path(installed['freeze']) / 'framework', root / 'framework')
        shutil.copyfile(PROFILE / 'candidate/src/AdaptiveVoiceTracker.h', root / old.SOURCE_RELATIVE / 'AdaptiveVoiceTracker.h')
        engine = root / old.SOURCE_RELATIVE / 'LowLatencyVoiceEngine.h'
        if name == 'release85':
            shutil.copyfile(PROFILE / 'candidate/src/LowLatencyVoiceEngine.h', engine)
        role.update(id=name, freeze=str(root), frozen_probe=identity(probe),
                    source_inventory=inventory(root / old.SOURCE_RELATIVE))
        role['candidate']['identity']['include'] = str(shared_root)
        role['candidate']['headers'] = inventory(shared_root)
        check_role(role)
        roles.append(role)
    baseline_engine = Path(roles[0]['freeze']) / old.SOURCE_RELATIVE / 'LowLatencyVoiceEngine.h'
    candidate_engine = Path(roles[1]['freeze']) / old.SOURCE_RELATIVE / 'LowLatencyVoiceEngine.h'
    require(candidate_engine.read_text().count(RELEASE_LINE) == 1 and
            candidate_engine.read_text().replace(RELEASE_LINE, '', 1) == baseline_engine.read_text(),
            'The consumer roles must differ only by release=.85')
    expected = copy.deepcopy(installed['source_inventory'])
    expected['AdaptiveVoiceTracker.h'] = roles[0]['source_inventory']['AdaptiveVoiceTracker.h']
    require(roles[0]['source_inventory'] == expected, 'API-unset baseline changed another source file')
    expected['LowLatencyVoiceEngine.h'] = roles[1]['source_inventory']['LowLatencyVoiceEngine.h']
    require(roles[1]['source_inventory'] == expected, 'Release role changed another source file')
    clips = [copy.deepcopy(next(c for c in base['clips'] if c['id'] == name)) for name in CLIP_IDS]
    definitions = synthetic_definitions()
    # Sample digests are frozen before builds, using only finite known probes.
    for case in definitions:
        source = synthetic_source(case)
        case.update(decoded_f32_sha256=old.decoded_hash(source), padding_frames=(-len(source)) % BLOCK)
        del source
    plan = dict(schema='voxshift-dropout42-confidence-release-plan-v1', status='source_frozen_before_any_build_or_render',
        recipe=identity(__file__), probe=identity(probe), original_probe=installed['frozen_probe'],
        helpers=[identity(path) for path in HELPERS], tools=tools, base_plan=base_id, profile_plan=policy_id,
        profile_probe=identity(PROFILE / 'confidence_release44.cpp'), canonical_patch=identity(PROFILE / 'current-curve-release85.patch'),
        profile_tracker=identity(PROFILE / 'candidate/src/AdaptiveVoiceTracker.h'),
        profile_engine=identity(PROFILE / 'candidate/src/LowLatencyVoiceEngine.h'),
        roles=roles, sdk_observer=base['sdk_observer'], installed_sdk=installed['sdk_library'],
        clips=clips, synthetic=definitions, controls=base['controls'], settings=SETTINGS, rate=RATE, block=BLOCK,
        protected_trace_columns=list(PROTECTED), appended_observer_fields=[list(v) for v in EXTRA_FIELDS],
        input_pitch_reference=base['input_pitch_reference'],
        root_release_schema=old.RELEASE_SCHEMA, root_release_scope=old.SCOPE,
        equality='Complete padded API-unset TRACE0=TRACE1=installed actualSDK; release85 TRACE0=TRACE1. No cross-role audio-equality requirement.',
        source_policy='Near-global entry; optional release unset versus.85; gate110, gain.00035, existing cadence, unchanged32flags/58b0 headers.',
        metadata_label_scope='default_installed_settings labels only gate/gain overrides; API and release policy are separately bound here.',
        level_policy=dict(window_frames=list(LEVEL_WINDOWS), milliseconds=[10.,50.], alignment_frame=0, partial_tail='retained separately for each size, never treated as a complete window',
            active_source_channel_rms_minimum_dbfs=-45., relative_level_floor_amplitude=1.e-30,
            metric='wet/source and output/source20log10 RMS; adjacent relative-level changes only when both source windows active',
            event_association='Union of eligibility-loss window indices plus immediate predecessor/successor across BOTH roles; each change uses union membership of either neighboring window',
            correction='wet minus dry, full-band unaligned/unfitted', all_full_windows_counted=True,
            dense_per_window_envelopes_retained=False,
            fifty_ms_rationale='At known220/110,50ms contains integer energy cycles for both;10ms may show ordinary phase beating. Both remain descriptive, without a perceptual pass threshold.'),
        harmonic_policy=dict(windows_seconds=HARMONIC_WINDOWS, basis_hz=[110., 220.], window='rectangular harmonic_components, max_harmonics2 at110Hz',
            leakage='150ms is16.5 cycles at110 and33cycles at220. Report unfitted projection of clean110 and220 controls at the SAME support; no zero-unwanted-band expectation.',
            phase_gain_delay_fitting=False, natural_audio_generator_truth_used=False),
        synthetic_policy=dict(seconds=1.2, tone_peak=.2, input_stereo='identical Float-narrowed L/R', seed_hex='0x12345678',
            rng='xorshift32 per fixture; reset independently of role', burst_half_open_seconds=[.45,.75],
            raised_cosine_edge_seconds=.01, silence_half_open_seconds=[.45,.95], note330_from_seconds=.60,
            phases=list(PHASES), all_noise_levels_retained=list(NOISE_LEVELS),
            reset_and_invalid='Separate frozen tracker-only04 recipe covers explicit tracker reset/NaN/17; full-engine finite transport does not inject these events'),
        witness_policy='First listed nonzero noise level per phase with>=3 baseline prewindow(.225,.375) current strong entry publications near220 plus any correct prewindow confirmation, and>=3 burst current release publications in[.85,.90) within35c of220; input/current evidence only, no output selection; none=inconclusive',
        limits=['Descriptive finite native diagnosis, no listening acceptance', 'No output/pitch truth inferred for natural clips',
                'No CPU deadline/device/underrun claim', 'No production source/default changed',
                'Original-prefix metrics; declared0..127 framing zeros compared in exact PCM but reported separately'],
        artifact_directory=str(ARTIFACTS), reserved07_08_opened=False, audio_retained=False,
        dense_trace_retained=False, device_action=False, timing_scored=False)
    shutil.copyfile(__file__, out / Path(__file__).name)
    write_json(out / 'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=identity(out / 'plan.json'))))


def preflight(path):
    plan_id, plan = read_bound(path)
    require(plan['schema'] == 'voxshift-dropout42-confidence-release-plan-v1' and
            plan['rate'] == RATE and plan['block'] == BLOCK and plan['settings'] == SETTINGS and
            plan['controls'] == splice.physical() and [r['id'] for r in plan['roles']] == list(ROLE_IDS) and
            [c['id'] for c in plan['clips']] == list(CLIP_IDS), 'Exact confidence-release plan required')
    require(identity(__file__) == plan['recipe'] and old.tools() == plan['tools'], 'Recipe/tools changed')
    for key in ('probe', 'original_probe', 'base_plan', 'profile_plan', 'profile_probe', 'canonical_patch',
                'profile_tracker', 'profile_engine', 'sdk_observer', 'installed_sdk'):
        require(identity(plan[key]['path']) == plan[key], 'Bound policy/source/SDK changed: ' + key)
    for value in plan['helpers']:
        require(identity(value['path']) == value, 'Bound imported helper changed')
    base_id, base, installed, policy_id = bound_inputs()
    require(base_id == plan['base_plan'] and policy_id == plan['profile_plan'] and
            base['input_pitch_reference'] == plan['input_pitch_reference'] and
            tuple(plan['protected_trace_columns']) == PROTECTED and
            plan['appended_observer_fields'] == [list(v) for v in EXTRA_FIELDS], 'Source/observer/protection contract changed')
    for role in plan['roles']:
        check_role(role)
        require(role['flags'] == installed['flags'] and role['candidate']['headers'] == installed['candidate']['headers'],
                'Full32flags or64shared headers changed')
    require(Path(plan['probe']['path']).read_text() == observer_source(Path(installed['frozen_probe']['path']).read_text()),
            'Appended observer source differs')
    return plan_id, plan


def build(args):
    plan_id, plan = preflight(args.plan)
    grant_id, grant = old.release(args.release, 'build', plan_id, plan)
    require(not ARTIFACTS.exists(), 'Fresh owned confidence-release binary directory required')
    out = old.output(args.output)
    report = dict(schema='voxshift-dropout42-confidence-release-build-v1', status='started', plan=plan_id,
                  root_release=grant_id, builds=[], target_loaded=False, device_action=False,
                  owned_build_workspace_removed=False)
    copied, work = [], None
    try:
        with audio_workspace() as work:
            for role in plan['roles']:
                for traced in (0, 1):
                    require(preflight(args.plan) == (plan_id, plan), 'Build preflight changed')
                    old.release(args.release, 'build', plan_id, plan)
                    target = work / (role['id'] + '-trace' + str(traced))
                    dep = out / (target.name + '.d')
                    argv = [role['compiler']['path'], '-std=c++17', '-O2', '-fno-fast-math', '-pthread',
                        *role['flags'], '-D' + old.TRACE_MACRO + '=' + str(traced),
                        '-I' + str(Path(role['freeze']) / old.SOURCE_RELATIVE), '-I' + str(Path(role['freeze']) / 'framework'),
                        '-I' + role['candidate']['identity']['include'], '-MD', '-MF', str(dep),
                        role['frozen_probe']['path'], '-o', str(target)]
                    row = dict(role=role['id'], trace=bool(traced), argv=argv, status='child_started')
                    report['builds'].append(row)
                    write_json(out / 'result.json', report)
                    child = run_case(argv, capture_output=True, text=True, timeout=old.remaining(grant))
                    row.update(returncode=child.returncode, stdout=child.stdout, stderr=child.stderr)
                    child.check_returncode()
                    row['dependencies'] = old.prove_dependencies(dep, role)
                    ARTIFACTS.mkdir(exist_ok=True)
                    destination = ARTIFACTS / target.name
                    shutil.copy2(target, destination)
                    copied.append(destination)
                    row.update(status='built_not_run', executable=identity(destination))
        report['status'] = 'four_confidence_release_probes_built_not_run'
    except BaseException as error:
        report.update(status='failure_retained', error=repr(error))
        for path in copied:
            if path.exists():
                path.unlink()
        if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()):
            ARTIFACTS.rmdir()
        raise
    finally:
        report['owned_build_workspace_removed'] = work is not None and not work.exists()
        write_json(out / 'result.json', report)


def fixtures(plan):
    records = splice.records()
    for clip in plan['clips']:
        # Only the two declared development originals are opened here.
        require(splice.source_binding(records[clip['id']]) == {key: clip[key] for key in ('id', 'sha256', 'bytes', 'frames')},
                'Development source identity changed')
        source, warnings = splice.decode(records[clip['id']])
        require(old.decoded_hash(source) == clip['decoded_f32_sha256'] and warnings == clip['decode_warning_count'],
                'Development PCM/decode warning count changed')
        yield clip, source
    for definition in plan['synthetic']:
        source = synthetic_source(definition)
        require(old.decoded_hash(source) == definition['decoded_f32_sha256'], 'Frozen synthetic PCM changed')
        yield definition, source


def eligibility_losses(data, index):
    values = data[:, index['render_eligible']]
    require(np.isin(values, (0., 1.)).all(), 'Boolean eligibility required')
    return np.flatnonzero((values[:-1] == 1.) & (values[1:] == 0.)) + 1


def release_witness(data, index):
    """Verify current candidate identity; never substitute previous-note F0."""
    active = data[:, index['confirmed_by_confidence_hysteresis']] == 1.
    cadence = max(1, math.floor(RATE / 1500. + .5))
    identity_pairs = (('confirmed_hz', 'release_hz'), ('confirmed_period_samples', 'release_period_samples'),
                      ('confirmed_yin_confidence', 'release_confidence'), ('confirmed_evidence_sample', 'release_estimate_sample'))
    identity_bad = 0
    for a, b in identity_pairs:
        identity_bad += int(np.count_nonzero(data[active, index[a]].view(np.uint64) !=
                                             data[active, index[b]].view(np.uint64)))
    current = data[:, index['local_samples_seen']]
    raw_clock = data[:, index['full_range_estimate_sample']]
    age = current - raw_clock
    valid = ((data[:, index['full_range_samples_seen']] == current) &
             (data[:, index['release_samples_seen']] == current) &
             (data[:, index['release_estimate_sample']] == raw_clock) & (raw_clock > 0.) &
             (age >= 0.) & (age < cadence) &
             (data[:, index['full_range_ready']] == 1.) & (data[:, index['full_range_voiced']] == 1.) &
             (data[:, index['full_range_rms']] > 1.e-5) &
             (data[:, index['release_ready']] == 1.) & (data[:, index['release_voiced']] == 1.) &
             (data[:, index['release_rms']] > 1.e-5) & (data[:, index['release_confidence']] >= .85) &
             (data[:, index['confirmed_available']] == 1.) &
             (data[:, index['confirmed_evidence_age_samples']] == age))
    clock_bad = int(np.count_nonzero(active & ~valid))
    require(identity_bad == 0 and clock_bad == 0, 'Hysteresis did not confirm current bounded-age release evidence')
    published = active & (data[:, index['release_updated']] == 1.)
    rows = np.flatnonzero(published)
    previous = rows[rows > 0] - 1
    now = previous + 1
    previous_confirmed = data[previous, index['confirmed_available']] == 1.
    a, b = data[now, index['release_hz']], data[previous, index['confirmed_hz']]
    distance = np.full(len(now), np.inf)
    positive = (a > 0.) & (b > 0.)
    distance[positive] = np.abs(1200. * np.log2(a[positive] / b[positive]))
    neighbor_bad = int(np.count_nonzero(previous_confirmed & (distance > 35.)))
    require(neighbor_bad == 0, 'Non-neighbor current release continued the previous confirmation')
    return dict(hysteresis_frames=int(active.sum()), current_release_identity_mismatches=identity_bad,
        freshness_clock_violations=clock_bad, non_neighbor_publication_violations=neighbor_bad,
        cadence_samples_exclusive=cadence, publication_age_samples=old.distribution(age[active]),
        current_release_hz=old.distribution(data[active, index['release_hz']]),
        current_release_confidence=old.distribution(data[active, index['release_confidence']]),
        below_entry_hysteresis_frames=int(np.count_nonzero(active & (data[:, index['release_confidence']] < .90))),
        strong_reentry_hysteresis_frames=int(np.count_nonzero(active & (data[:, index['release_confidence']] >= .90))),
        statement='Frequency/period/confidence/evidenceSample exactly equal CURRENT release candidate; cached age strictly less than existing cadence. Nearby gradual drift remains allowed by35c per-publication hysteresis.')


def level_windows(source, data, index, width):
    require(width in LEVEL_WINDOWS, 'Prospectively declared RMS size required')
    count = len(source) // width
    metrics = []
    previous = None
    for window in range(count):
        start, stop = window * width, (window + 1) * width
        dry = np.asarray(data[start:stop, [index['dry_l'], index['dry_r']]])
        wet = np.asarray(data[start:stop, [index['wet_l'], index['wet_r']]])
        output = np.asarray(data[start:stop, [index['output_l'], index['output_r']]])
        sr = np.array([rms(source[start:stop, ch], dtype=np.float64) for ch in (0, 1)])
        wr = np.array([rms(wet[:, ch], dtype=np.float64) for ch in (0, 1)])
        yr = np.array([rms(output[:, ch], dtype=np.float64) for ch in (0, 1)])
        cr = np.array([rms(wet[:, ch] - dry[:, ch], dtype=np.float64) for ch in (0, 1)])
        active = sr >= 10. ** (-45. / 20.)
        relative = 20. * np.log10(np.maximum(wr, 1.e-30) / np.maximum(sr, 1.e-30))
        out_relative = 20. * np.log10(np.maximum(yr, 1.e-30) / np.maximum(sr, 1.e-30))
        row = dict(window=window, start_frame=start, stop_frame=stop, source_rms=sr.tolist(),
            wet_rms=wr.tolist(), output_rms=yr.tolist(), correction_rms=cr.tolist(), source_active=active.tolist(),
            wet_relative_to_source_db=relative.tolist(), output_relative_to_source_db=out_relative.tolist(),
            adjacent_change_valid=[False, False], wet_relative_level_change_db=[None, None],
            output_relative_level_change_db=[None, None])
        if previous is not None:
            valid = active & np.array(previous['source_active'])
            row['adjacent_change_valid'] = valid.tolist()
            row['wet_relative_level_change_db'] = [float(relative[ch] - previous['wet_relative_to_source_db'][ch]) if valid[ch] else None for ch in (0, 1)]
            row['output_relative_level_change_db'] = [float(out_relative[ch] - previous['output_relative_to_source_db'][ch]) if valid[ch] else None for ch in (0, 1)]
        metrics.append(row)
        previous = row
    return metrics


def associate_union_windows(rows_by_role, losses_by_role, frames, width):
    require(width in LEVEL_WINDOWS, 'Prospectively declared union-window size required')
    count = frames // width
    union = sorted(set(int(v) for values in losses_by_role.values() for v in values))
    near = set()
    for sample in union:
        near.update(i for i in (sample // width - 1, sample // width, sample // width + 1) if 0 <= i < count)
    reports = {}
    for role, rows in rows_by_role.items():
        groups = {'all': [], 'union_loss_neighbors': [], 'outside_union_loss_neighbors': []}
        output_groups = {key:[] for key in groups}
        correction = {'all': [], 'union_loss_neighbors': [], 'outside_union_loss_neighbors': []}
        metric_names = ('source_rms','wet_rms','output_rms','correction_rms',
                        'wet_relative_to_source_db','output_relative_to_source_db')
        levels = {metric:{key:[] for key in groups} for metric in metric_names}
        active_counts = {key:0 for key in groups}
        window_counts = {key:0 for key in groups}
        for row in rows:
            i = row['window']
            row['union_loss_neighbor_window'] = i in near
            row['union_loss_neighbor_adjacent_boundary'] = i > 0 and (i in near or i - 1 in near)
            group = 'union_loss_neighbors' if row['union_loss_neighbor_adjacent_boundary'] else 'outside_union_loss_neighbors'
            for ch, value in enumerate(row['wet_relative_level_change_db']):
                if value is not None:
                    groups['all'].append(abs(value))
                    groups[group].append(abs(value))
            for value in row['output_relative_level_change_db']:
                if value is not None:
                    output_groups['all'].append(abs(value))
                    output_groups[group].append(abs(value))
            window_group = 'union_loss_neighbors' if i in near else 'outside_union_loss_neighbors'
            correction['all'].extend(row['correction_rms'])
            correction[window_group].extend(row['correction_rms'])
            window_counts['all'] += 1; window_counts[window_group] += 1
            active_counts['all'] += sum(row['source_active'])
            active_counts[window_group] += sum(row['source_active'])
            for metric in metric_names:
                levels[metric]['all'].extend(row[metric])
                levels[metric][window_group].extend(row[metric])
        reports[role] = dict(own_eligibility_loss_frames=[int(v) for v in losses_by_role[role]],
            wet_relative_level_change_absolute_db={key: old.distribution(values) for key, values in groups.items()},
            output_relative_level_change_absolute_db={key:old.distribution(values) for key,values in output_groups.items()},
            correction_rms={key: old.distribution(values) for key, values in correction.items()},
            all_full_window_metric_distributions={metric:{key:old.distribution(values) for key,values in partitions.items()}
                                                   for metric,partitions in levels.items()},
            full_window_counts=window_counts, active_source_channel_window_counts=active_counts,
            relative_level_distribution_includes_inactive_source_windows=True,
            relative_level_change_requires_both_source_windows_active=True,
            dense_per_window_envelopes_retained=False)
    return dict(union_eligibility_loss_frames=union, union_neighbor_window_indices=sorted(near),
                neighbor_frames_each_window=width, window_milliseconds=width*1000./RATE,
                union_window_count=len(near), total_full_windows=count,
                unassessed_partial_tail_frames=frames % width, roles=reports)


def known_harmonics(data, index, source, fixture):
    result = {}
    # These are observations on every synthetic recipe, including nonstationary
    # and silent windows. They are never asserted to have a zero unwanted band.
    clean = {}
    t = np.arange(len(source), dtype=np.float64) / RATE
    for frequency in (110., 220.):
        reference = .2 * np.sin(2. * np.pi * (frequency * t + fixture['phase_cycles']))
        clean[frequency] = stereo(reference, reference)
    for name, bounds in HARMONIC_WINDOWS.items():
        start, stop = (round(v * RATE) for v in bounds)
        window = dict(start_frame=start, stop_frame=stop, frames=stop-start,
            actual_seconds=(stop-start)/RATE, basis110_cycles=(stop-start)*110./RATE,
            basis220_cycles=(stop-start)*220./RATE, channels=[], clean_projection_leakage={})
        for ch in (0, 1):
            stems = {}
            for label, pair in (('wet', ('wet_l','wet_r')), ('output', ('output_l','output_r')),
                                ('periodic', ('periodic_l','periodic_r')), ('innovation', ('innovation_l','innovation_r'))):
                audio = np.asarray(data[:, [index[pair[0]], index[pair[1]]]])
                values = harmonic_components(audio, 110., RATE, start_frame=start, stop_frame=stop, max_harmonics=2, channel=ch)
                stems[label] = dict(at110_peak_amplitude=float(abs(values[0])), at220_peak_amplitude=float(abs(values[1])))
            window['channels'].append(stems)
        for hz, audio in clean.items():
            values = harmonic_components(audio, 110., RATE, start_frame=start, stop_frame=stop, max_harmonics=2)
            window['clean_projection_leakage'][str(hz)] = dict(tone_peak=.2, phase_cycles=fixture['phase_cycles'],
                at110_peak_amplitude=float(abs(values[0])), at220_peak_amplitude=float(abs(values[1])),
                delay_gain_phase_fitted=False)
        result[name] = window
    return result


def tracker_counts(data, index, fixture):
    result = {}
    for name in ('render_eligible', 'render_confirmed', 'model_valid', 'confirmed_available', 'confirmed_by_confidence_hysteresis'):
        mask = data[:, index[name]] == 1.
        on, off = old.state_runs(mask)
        result[name] = dict(active_frames=int(mask.sum()), inactive_frames=int((~mask).sum()),
            on_to_off=int(np.count_nonzero(mask[:-1] & ~mask[1:])), off_to_on=int(np.count_nonzero(~mask[:-1] & mask[1:])),
            active_run_frames=old.distribution(on), inactive_run_frames=old.distribution(off))
    if 'kind' in fixture:
        frame = np.arange(len(data))
        t = frame / RATE
        truth = np.full(len(data), 220.)
        if fixture['kind'] in ('note','noteNoise'):
            truth[t >= .60] = 330.
        active = np.ones(len(data), dtype=bool)
        if fixture['kind'] == 'noiseOnly':
            active[:] = False
        if fixture['kind'] == 'silence':
            active[(t >= .45) & (t < .95)] = False
        confirmed = data[:, index['confirmed_available']] == 1.
        hz = data[:, index['confirmed_hz']]
        distance = np.full(len(data), np.inf)
        good = hz > 0.
        distance[good] = np.abs(1200. * np.log2(hz[good]/truth[good]))
        result['synthetic_known_note'] = dict(confirmed_tone_frames=int(np.count_nonzero(confirmed & active)),
            confirmed_wrong_over35c_tone_frames=int(np.count_nonzero(confirmed & active & (distance > 35.))),
            confirmed_during_true_silence_or_noise_frames=int(np.count_nonzero(confirmed & ~active)),
            unchanged_finite_history_flush_included=True)
        if fixture['kind'] in ('note', 'noteNoise'):
            after = t >= .60
            correct = after & confirmed & (distance <= 35.)
            result['synthetic_known_note'].update(post_change_wrong_confirmed_frames=int(np.count_nonzero(after & confirmed & (distance > 35.))),
                first_correct330_frame=int(np.flatnonzero(correct)[0]) if np.any(correct) else None,
                first_correct330_seconds_after_change=float((np.flatnonzero(correct)[0] - round(.60 * RATE))/RATE) if np.any(correct) else None)
        q = data[:, index['release_hz']]
        band = ((t >= .45) & (t < .75) & (data[:, index['release_updated']] == 1.) &
                (data[:, index['release_voiced']] == 1.) & (data[:, index['release_confidence']] >= .85) &
                (data[:, index['release_confidence']] < .90) & (q > 0.))
        near220 = np.zeros(len(data), dtype=bool)
        near220[q > 0.] = np.abs(1200. * np.log2(q[q > 0.]/220.)) <= 35.
        pre = (t >= .225) & (t < .375)
        entry_hz = data[:, index['selection_hz']]
        entry_near220 = np.zeros(len(data),dtype=bool)
        entry_near220[entry_hz > 0.] = np.abs(1200.*np.log2(entry_hz[entry_hz > 0.]/220.)) <= 35.
        strong_pre = pre & (data[:,index['full_range_updated']] == 1.) & (data[:,index['selection_voiced']] == 1.) & (data[:,index['selection_confidence']] >= .90) & entry_near220
        correct_pre = pre & confirmed & (distance <= 35.)
        result['prospective_witness'] = dict(current_release_band_near220_burst_publications=int(np.count_nonzero(band & near220)),
            clean_pre_current_strong_near220_publications=int(strong_pre.sum()),
            clean_pre_correct_confirmed_frames=int(correct_pre.sum()),
            clean_pre_acquisition_qualified=bool(strong_pre.sum() >= 3 and correct_pre.any()))
    return result


def run(args):
    plan_id, plan = preflight(args.plan)
    build_id, built = read_bound(args.build_result)
    require(built['schema'] == 'voxshift-dropout42-confidence-release-build-v1' and built['plan'] == plan_id and
            built['status'] == 'four_confidence_release_probes_built_not_run', 'Exact four-probe build required')
    grant_id, grant = old.release(args.release, 'run', plan_id, plan, build_id)
    binaries = {(row['role'], int(row['trace'])): row['executable'] for row in built['builds']}
    require(set(binaries) == {(role,traced) for role in ROLE_IDS for traced in (0,1)} and
            all(identity(value['path']) == value for value in binaries.values()), 'Actual probe identities differ')
    out = old.output(args.output)
    report = dict(schema='voxshift-dropout42-confidence-release-result-v1', status='started',
        plan=plan_id, build=build_id, root_release=grant_id, cases=[], audio_retained=False,
        dense_trace_retained=False, device_action=False, timing_scored=False, reserved07_08_opened=False,
        owned_active_binaries_removed=False)
    old_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, old_core[1]))
        for fixture, source in fixtures(plan):
            require(preflight(args.plan) == (plan_id, plan), 'Run preflight changed')
            padding = (-len(source)) % BLOCK
            transport = np.pad(source, ((0,padding),(0,0)))
            case = dict(id=fixture['id'], source=fixture, original_frames=len(source), framing_zero_frames=padding,
                        roles=[], child_calls=[], owned_case_workspace_removed=False)
            report['cases'].append(case)
            write_json(out / 'result.json', report)
            scratch = None
            try:
                with audio_workspace() as scratch:
                    old.release(args.release, 'run', plan_id, plan, build_id)
                    c = plan['controls']
                    sdkmeta_path = scratch / 'sdk.json'
                    argv = [plan['sdk_observer']['path'], plan['installed_sdk']['path'], str(RATE),str(BLOCK),str(sdkmeta_path),
                        str(c['Pitch']),str(c['Formant']),'0',str(c['Drive']),str(c['Mode']),str(c['Mix']),
                        str(c['Bypass']),str(c['Link']),str(c['Output'])]
                    call = dict(role='installed-actual-sdk', argv=argv, status='child_started')
                    case['child_calls'].append(call); write_json(out / 'result.json', report)
                    sdk = render_float32(argv, transport, timeout=old.remaining(grant))
                    call['status'] = 'returned'
                    sdkmeta = json.loads(sdkmeta_path.read_text())
                    require(sdk.shape == transport.shape and sdkmeta['rate'] == RATE and sdkmeta['block'] == BLOCK and
                            sdkmeta['frames'] == len(transport) and sdkmeta['latency_samples'] == 0 and sdkmeta['timed'] is False and
                            sdkmeta['fp_environment']['all_observed_round_to_nearest'] and
                            sdkmeta['fp_environment']['observed_caller_fpcr_preserved'], 'Actual SDK contract changed')
                    normalized = sdkmeta['normalized_controls']
                    accepted = [format(float(np.float32(value)),'.9g') for value in normalized]
                    traces, metas, losses = {}, {}, {}
                    window_rows = {width:{} for width in LEVEL_WINDOWS}
                    for role in plan['roles']:
                        name = role['id']; captures = {}; trace = scratch / (name + '.f64')
                        for traced in (0,1):
                            old.release(args.release, 'run', plan_id, plan, build_id)
                            meta_path = scratch / (name + '-trace' + str(traced) + '.json')
                            argv = [binaries[(name,traced)]['path'],str(RATE),str(BLOCK),str(trace) if traced else '-',
                                    str(meta_path),*accepted,'110','.00035']
                            call = dict(role=name, trace=bool(traced), argv=argv, status='child_started')
                            case['child_calls'].append(call); write_json(out / 'result.json', report)
                            captures[traced] = render_float32(argv,transport,timeout=old.remaining(grant))
                            call['status'] = 'returned'
                            meta = json.loads(meta_path.read_text())
                            splice.validate_engine(meta,traced,SETTINGS,normalized,len(transport))
                            require(captures[traced].shape == transport.shape and np.isfinite(captures[traced]).all(),
                                    'Complete finite role PCM required')
                        require(captures[0].tobytes() == captures[1].tobytes(), 'TRACE0/TRACE1 changed complete role output')
                        if name == ROLE_IDS[0]:
                            require(captures[0].tobytes() == sdk.tobytes(), 'API-unset baseline differs from installed actualSDK; interpretation blocked')
                        columns = meta['trace_columns']; index = {v:i for i,v in enumerate(columns)}
                        require(all(v in index for v in PROTECTED) and all(v[0] in index for v in EXTRA_FIELDS), 'Observer field closure incomplete')
                        require(trace.stat().st_size == len(transport)*len(columns)*8, 'Complete native trace byte count differs')
                        data = np.memmap(trace,mode='r',dtype=np.float64,shape=(len(transport),len(columns)))
                        prefix = None
                        try:
                            require(np.array_equal(data[:,index['frame']],np.arange(len(transport))) and
                                    np.array_equal(data[:,index['observation_samples']],np.arange(1,len(transport)+1)),
                                    'Exact source clock differs')
                            prefix = data[:len(source)]
                            row = dict(role=name, trace0_trace1_exact=True,
                                installed_actual_sdk_exact=True if name == ROLE_IDS[0] else None,
                                output_sha256=old.decoded_hash(captures[1]), metadata=meta,
                                original_prefix=splice.audio_scalars(captures[1][:len(source)]),
                                framing_suffix=splice.audio_scalars(captures[1][len(source):]) if padding else dict(frames=0),
                                current_release_evidence=release_witness(prefix,index), tracker_states=tracker_counts(prefix,index,fixture),
                                wet_adjacent_step_secondary=old.distribution(np.max(np.abs(np.diff(prefix[:,[index['wet_l'],index['wet_r']]],axis=0)),axis=1)))
                            if 'kind' in fixture:
                                row['known_synthetic_projection_context'] = known_harmonics(prefix,index,source,fixture)
                            else:
                                row['existing_native_reference_summary'] = splice.aggregate_trace(trace,meta,fixture,plan['input_pitch_reference'])
                            for width in LEVEL_WINDOWS:
                                window_rows[width][name] = level_windows(source,prefix,index,width)
                            losses[name] = eligibility_losses(prefix,index).tolist()
                            case['roles'].append(row)
                        finally:
                            del prefix,data
                        traces[name], metas[name] = trace, meta
                        del captures
                    require(metas[ROLE_IDS[0]]['trace_columns'] == metas[ROLE_IDS[1]]['trace_columns'], 'Role trace schemas differ')
                    columns = metas[ROLE_IDS[0]]['trace_columns']; keep = [columns.index(v) for v in PROTECTED]
                    a = np.memmap(traces[ROLE_IDS[0]],mode='r',dtype=np.float64,shape=(len(transport),len(columns)))
                    b = np.memmap(traces[ROLE_IDS[1]],mode='r',dtype=np.float64,shape=a.shape)
                    try:
                        mismatches = {v:0 for v in PROTECTED}
                        for start in range(0,len(transport),16384):
                            unequal = a[start:start+16384,keep].view(np.uint64) != b[start:start+16384,keep].view(np.uint64)
                            for field,total in zip(PROTECTED,np.count_nonzero(unequal,axis=0)):
                                mismatches[field] += int(total)
                        case['protected_raw_input_control_bit_mismatches'] = mismatches
                        require(not any(mismatches.values()), 'Release changed a protected raw/input/control observation')
                    finally:
                        del a,b
                    case['relative_level_eligibility_loss_associations'] = {
                        str(width):associate_union_windows(window_rows[width],losses,len(source),width) for width in LEVEL_WINDOWS}
                    case['status'] = 'paired_signal_diagnosis_complete'
                    del source,transport,sdk
            finally:
                case['owned_case_workspace_removed'] = scratch is not None and not scratch.exists()
                write_json(out / 'result.json',report)
        # Keep all levels; any descriptive witness is selected by the frozen
        # current-evidence rule, never by reduced pulsing or preferred output.
        witnesses = {}
        for phase in PHASES:
            chosen = None
            for case in report['cases']:
                fixture = case['source']
                if fixture.get('kind') != 'burst' or fixture['phase_cycles'] != phase or fixture['noise_peak'] == 0.:
                    continue
                candidate = case['roles'][1]['tracker_states']['prospective_witness']
                # Clean prewindow acquisition is measured directly in the
                # retained baseline reference state counts below, not inferred
                # from candidate sound or the noise-level ordering.
                baseline = case['roles'][0]['tracker_states']['prospective_witness']['clean_pre_acquisition_qualified']
                if baseline and candidate['current_release_band_near220_burst_publications'] >= 3:
                    chosen = case['id']; break
            witnesses[str(phase)] = dict(case_id=chosen,status='input_evidence_witness' if chosen else 'inconclusive_no_prescribed_witness')
        report.update(status='two_development_clips_thirty_synthetic_cases_confidence_release_diagnosis_complete',
                      prospective_witnesses=witnesses)
    except BaseException as error:
        report.update(status='failure_retained',error=repr(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,old_core)
        report['cleanup_errors'] = []
        for value in binaries.values():
            path = Path(value['path'])
            try:
                if path.exists():
                    require(path.parent == ARTIFACTS and identity(path) == value, 'Refuse deletion of unowned/changed active binary')
                    path.unlink()
            except BaseException as cleanup_error:
                report['cleanup_errors'].append(dict(path=str(path),error=repr(cleanup_error)))
        try:
            if ARTIFACTS.exists() and not any(ARTIFACTS.iterdir()):
                ARTIFACTS.rmdir()
        except BaseException as cleanup_error:
            report['cleanup_errors'].append(dict(path=str(ARTIFACTS),error=repr(cleanup_error)))
        report['owned_active_binaries_removed'] = all(not Path(v['path']).exists() for v in binaries.values())
        write_json(out / 'result.json',report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='phase',required=True)
    p = sub.add_parser('prepare'); p.add_argument('--output',type=Path,required=True); p.set_defaults(action=prepare)
    p = sub.add_parser('build'); p.add_argument('--plan',type=Path,required=True); p.add_argument('--release',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True); p.set_defaults(action=build)
    p = sub.add_parser('run'); p.add_argument('--plan',type=Path,required=True); p.add_argument('--build-result',type=Path,required=True)
    p.add_argument('--release',type=Path,required=True); p.add_argument('--output',type=Path,required=True); p.set_defaults(action=run)
    args = parser.parse_args(); args.action(args)


if __name__ == '__main__':
    main()
