#!/usr/bin/env python3
"""C010-r2 source/ABI/bounds verification; no engine tick, plugin load or audio."""
from __future__ import annotations

import difflib
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'evidence/parameter-100'
BASE = Path('/private/tmp/voxshift-p100-models/C010-r2')
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_grain_domain as domain
import parameter100_native as native
import parameter100_pulse_observer as observer
from dsp_lab.provenance import sha256, write_json


def geometry():
    rows = []
    for rate in (8000, 44100, 48000, 96000, 192000):
        period = rate / 60
        delay = max(2048, math.ceil(2048 * rate / 48000))
        support = 2 * period
        age = period + 1
        excursion = 2 * period + 1
        history = math.ceil(delay + excursion + 4) + 1
        grains = math.ceil((delay + support + 1) / (rate / 2200)) + 4
        # Conservative count within the anchor-age horizon. Actual lookup
        # needs <=2 newest epochs, because only one can be later this tick.
        anchor_epochs = math.ceil((age + 2) * 1100 / rate) + 4
        assert delay >= support + 5
        assert history <= 32768 and grains <= 1024 and anchor_epochs <= 512
        rows.append({'rate_hz': rate, 'delay_samples': delay,
                     'minimum_period_samples': rate / 1100,
                     'maximum_period_samples': period,
                     'minimum_half_support_samples': rate / 2200,
                     'maximum_half_support_samples': support,
                     'maximum_anchor_age_samples': age,
                     'maximum_synthesis_gap_samples': 2 * period + 1,
                     'maximum_absolute_source_excursion_samples': excursion,
                     'causal_scheduling_margin_samples': delay - support - 5,
                     'required_history_samples': history,
                     'persistent_generation_grain_capacity_bound': grains,
                     'conservative_anchor_horizon_epoch_count': anchor_epochs,
                     'fallback_extra_delay_samples': delay - 2048})
    # Direct interval proof for every real prepared rate, including float
    # rates. Integer sweep below is an independent numeric cross-check.
    # r<=48000: D=2048, D-r/30-5 >=443. r>=48000:
    # D>=(2048/48000)r, so D-r/30-5 >=(7/750)r-5 >=443.
    # History rises monotonically; its maximum is 14598 at r=192000.
    # Queue r<=48000 decreases with r, max ceil(636.808333...)+4=641.
    # For r>=48000, D<=2048r/48000+1 gives <=ceil(167.291667)+4=172.
    min_causal = math.inf
    max_history = max_grains = 0
    for rate in range(8000, 192001):
        delay = max(2048, math.ceil(2048 * rate / 48000))
        min_causal = min(min_causal, delay - rate / 30 - 5)
        max_history = max(max_history, math.ceil(delay + rate / 30 + 5) + 1)
        max_grains = max(max_grains, math.ceil((delay + rate / 30 + 1) * 2200 / rate) + 4)
    assert min_causal == 443 and max_history == 14598 and max_grains == 641
    # Envelope/stencil corner checks are mathematical coordinates only.
    checks = 0
    minimum_newest = minimum_oldest = math.inf
    for row in rows:
        rate, delay = row['rate_hz'], row['delay_samples']
        for hz in (60, 65, 125, 250, 500, 1000, 1100):
            for F in (.5, 2**-.5, 1., 2**.5, 2.):
                support = rate / hz / F
                for age in (0., row['maximum_anchor_age_samples'] / 2,
                            row['maximum_anchor_age_samples']):
                    for u in (-support, -.99 * support, 0., .99 * support, support):
                        now = 3 * 32768 + 17
                        q = now - delay - age + (F - 1) * u
                        i = math.floor(q)
                        newest = now - (i + 2)
                        oldest = i - 1 - (now - 32768 + 1)
                        assert newest >= 0 and oldest >= 0
                        minimum_newest = min(minimum_newest, newest)
                        minimum_oldest = min(minimum_oldest, oldest)
                        checks += 1
    return {'accepted_estimate_hz': [60, 1100], 'target_fixture_hz': [65, 1000],
            'target_range_is_detection_claim': False, 'rates': rows,
            'continuous_rate_domain_hz': [8000, 192000],
            'all_real_rates_proof': {
                'delay': 'For r<=48000, D=2048 and D-r/30-5>=443; for r>=48000, D>=(2048/48000)r gives D-r/30-5>=(7/750)r-5>=443.',
                'history': 'ceil(D+r/30+5)+1 is nondecreasing; at 192000 it is 14598<=32768.',
                'grains': 'For r<=48000, ceil((2049+r/30)*2200/r)+4 is largest at 8000: 641. For r>=48000, D<=2048r/48000+1 gives <=172.',
                'epochs': 'Clocks advance <1 cycle/tick. A synthesis center is in the current tick; at most one newer analysis epoch can follow it. The immediately preceding epoch is retained (capacity 512>=2). Seed inserts its epoch before its grain.',
                'anchor_age': 'Minimum accepted analysis increment 60/r bounds the preceding-epoch age by r/60+1 despite changing estimates.',
                'source_read': 'q-t=-age+(F-1)u; abs((F-1)u)<=Tmax, so abs(q-t)<=2*Tmax+1. Four-sample guard bounds floor(q)-1..floor(q)+2.',
                'numerical_tolerance': 'Original +/-1e-8 P/F comparisons retained. Explicit support guard still caps S at 2*r/60+1e-9; sub-sample tolerance is covered by the four-sample guard and four-entry queue padding.',
            },
            'integer_rate_crosscheck_count': 184001,
            'minimum_causal_margin_samples': min_causal,
            'maximum_required_history_samples': max_history,
            'maximum_persistent_generation_grains': max_grains,
            'mathematical_stencil_corner_checks': checks,
            'minimum_newest_stencil_margin': minimum_newest,
            'minimum_oldest_stencil_margin': minimum_oldest,
            'generation_toggle_limit': 'Persistent-generation bound only. Arbitrarily rapid forced reacquisition seeds can exceed 1024 retained grains; capacity failures remain counted and no such workload is qualified.'}


def main():
    output = EVIDENCE / 'agent023-source-checks.json'
    if output.exists():
        raise FileExistsError(output)
    runtime = json.loads((EVIDENCE / 'runtime-attestation.json').read_text())
    protected_path = BASE / 'protected-inputs-private.json'
    protected = json.loads(protected_path.read_text())
    domain._verify(runtime['guard_records'])
    domain._verify(protected['files'])
    builds = [json.loads((EVIDENCE / name).read_text()) for name in
              ('agent010-build.json', 'agent023-build.json', 'agent023-exportoff-build.json')]
    for build in builds:
        domain._verify([build['binary'], build['manifest'], build['model_provenance'],
                        *build['source_files'], *build['framework_files']])
        provenance = json.loads(Path(build['model_provenance']['path']).read_text())
        domain._verify([provenance['generator'], provenance['template'], *provenance['parent_files']])
    old, new, off = (Path(build['project']) for build in builds)
    assert (old / 'src/VoxShift.cpp').read_bytes() == (new / 'src/VoxShift.cpp').read_bytes()
    assert (old / 'plugin.json').read_bytes() == (new / 'plugin.json').read_bytes()
    assert (new / 'src/Parameter100Engine.h').read_bytes() == domain.TEMPLATE.read_bytes()
    for file in ('LegacyEngine.h', 'Parameter100Engine.h', 'VoxShift.cpp'):
        assert (new / 'src' / file).read_bytes() == (off / 'src' / file).read_bytes()
    assert (new / 'plugin.json').read_bytes() == (off / 'plugin.json').read_bytes()
    old_header, new_header = ((p / 'src/Parameter100Engine.h').read_text() for p in (old, new))
    obs = lambda text: text[text.index('struct P100Observation {'):text.index('\nclass Engine {')]
    assert obs(old_header) == obs(new_header)
    legacy = (new / 'src/LegacyEngine.h').read_text()
    production = (ROOT / 'plugins/VoxShift/src/VoiceEngine.h').read_text()
    assert legacy == native.replace_once(production, 'class Engine {', 'class LegacyEngine {')
    # Removing whitespace/comments leaves only the two domain constant changes
    # and the initial geometry bound changes in the pulse source.
    import re
    tokens = lambda s: re.sub(r'\s+', '', re.sub(r'//[^\n]*', '', s))
    expected = old_header.replace('MinimumHz=65., MaximumHz=1000.', 'MinimumHz=60., MaximumHz=1100.')
    expected = expected.replace('S_=2*48000./65.,anchorAgeBound_=48000./65.+1;',
                                'S_=2*48000./60.,anchorAgeBound_=48000./60.+1;')
    assert tokens(expected) == tokens(new_header)
    diff_path = EVIDENCE / 'agent023-source-diff.patch'
    diffs = []
    for name in ('LegacyEngine.h', 'Parameter100Engine.h'):
        diffs += difflib.unified_diff((old / 'src' / name).read_text().splitlines(True),
                                     (new / 'src' / name).read_text().splitlines(True),
                                     fromfile='C010/' + name, tofile='C010-r2/' + name)
    diff_path.write_text(''.join(diffs))
    # This native executable asks only sizeof/alignof/offsetof, never creates
    # an Engine or AEffect, never loads the library, and has no tick call.
    probe = EVIDENCE / 'agent023-abi-probe.cpp'
    probe.write_bytes((EVIDENCE / 'agent010-abi-probe.cpp').read_bytes())
    old_layout = json.loads((EVIDENCE / 'agent010-abi-layout.json').read_text())
    argv = [str(arg).replace(str(old), str(new)).replace('agent010-abi-probe', 'agent023-abi-probe')
            for arg in old_layout['compile_argv']]
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    (EVIDENCE / 'agent023-abi-compile.log').write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError('C010-r2 ABI compile failed')
    binary = Path(argv[argv.index('-o') + 1])
    layout = json.loads(subprocess.run([str(binary)], capture_output=True, text=True, check=True).stdout)
    observer.validate_layout(layout)
    for key in ('version', 'pointer_bytes', 'observation_bytes', 'observation_alignment',
                'effect_bytes', 'effect_object_offset', 'effect_object_semantics', 'fields'):
        assert layout[key] == old_layout[key]
    assert layout['version'] == 3 and layout['observation_bytes'] == 800
    layout.update({'observation_header': native.record(new / 'src/Parameter100Engine.h'),
                   'source_records': [native.record(probe), *builds[1]['source_files'],
                                      *builds[1]['framework_files'], native.record(observer.__file__)],
                   'compile_argv': argv, 'probe_binary': native.record(binary),
                   'probe_scope': 'sizeof/alignof/offsetof only; no engine instantiation, plugin loading or tick'})
    write_json(EVIDENCE / 'agent023-abi-layout.json', layout)
    budgets = geometry()
    write_json(EVIDENCE / 'agent023-geometry.json', budgets)
    domain._verify(protected['files'])
    domain._verify(runtime['guard_records'])
    report = {'schema': 'voxshift-agent023-c010-r2-source-verification-v1',
              'status': 'compiled_source_abi_and_geometry_verified_no_audio_or_hosting',
              'candidate_id': 'C010', 'revision': 'C010-r2',
              'build': native.record(EVIDENCE / 'agent023-build.json'),
              'exportoff_build': native.record(EVIDENCE / 'agent023-exportoff-build.json'),
              'abi': native.record(EVIDENCE / 'agent023-abi-layout.json'),
              'geometry': native.record(EVIDENCE / 'agent023-geometry.json'),
              'source_diff': native.record(diff_path), 'verifier': native.record(__file__),
              'runtime_records_verified_before_after_source_checks': len(runtime['guard_records']),
              'protected_C006_C007_C010_and_production_files_verified_unchanged': len(protected['files']),
              'private_preservation_inventory': native.record(protected_path),
              'public_pcm_hashes_written': False,
              'source_equivalence': {
                  'entry_and_manifest_equal_original_C010': True,
                  'legacy_equal_verified_current_C011_except_class_rename': True,
                  'pulse_tokens_only_estimate_limits_and_default_geometry_changed': True,
                  'observer_struct_source_byte_identical': True,
                  'observer_ABI_equal_original_C010_and_python': True,
                  'observer_abi_version': 3, 'observer_bytes': 800,
                  'query_on_off_all_source_and_manifest_bytes_identical': True,
                  'query_on_off_only_definition_difference': 'P100_OBSERVER_EXPORT=1 versus 0',
                  'query_on_off_native_audio_equivalence': 'Unmeasured; requires separately authorized paired capture.'},
              'geometry_extrema': {k: budgets[k] for k in ('minimum_causal_margin_samples',
                  'maximum_required_history_samples', 'maximum_persistent_generation_grains')},
              'host_loads': 0, 'audio_renders': 0, 'audio_decodes': 0,
              'reference_accesses': 0, 'natural_or_heldout_accesses': 0,
              'preserved_artifact_bytes_hashed_without_decoding': True,
              'qualification_limit': 'Build/layout/geometric engineering only. No native output, pitch/formant, endpoint detection, listening, fidelity, resource, or hardware qualification.'}
    write_json(output, report)
    print(json.dumps({'report': str(output), 'ABI': [3, 800],
                      'geometry_extrema': report['geometry_extrema'],
                      'protected_files_unchanged': len(protected['files']), 'host_loads': 0, 'audio_renders': 0}))


if __name__ == '__main__':
    main()
