#!/usr/bin/env python3
"""One-expression C010-r2 alternative; source/build/layout and retained JSON only.

Compose the existing SDK and DSP Lab helpers. Never load a plugin, instantiate
an Engine, tick audio, read PCM or open reference/held-out material. Refuse old
outputs. The complete parent source tree is compared, not sampled tokens.
"""
from __future__ import annotations
import copy
import difflib
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
E = ROOT / 'evidence/parameter-100'
BASE = Path('/private/tmp/voxshift-p100-models/C010-r4-uncompensated')
TEMPLATE = E / 'agent022-uncompensated-template.h'
PARENT = E / 'agent023-build.json'
PARENT_SHA = '2b91acd09acf0dcb1e4e7d8cba6444e6fc785100d24a1302e13d242362cd5cbf'
BINARY_SHA = 'f309d82386269e3646ae71d69de2ac67b43270378b6eba7077c1e27f27c6c3f0'
MATRIX = Path('/private/tmp/voxshift-p100-runs/C010-r2-matrix-001/report.json')
MATRIX_SHA = '0f542df87d4c7098a017a046c41cc8c062333bcbc690224b344b545058a52a4a'
R3 = E / 'agent021-report.json'
R3_SHA = 'd47d0fb6898129ae07e1ad846fa885b0715f9c3537ae65e7add69369b9624506'
OLD = 'const double support=anchor->period/F,pulseGain=F/P;'
NEW = 'const double support=anchor->period/F,pulseGain=1.0;'
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_grain_domain as domain
import parameter100_native as native
import parameter100_pulse_observer as observer
from dsp_lab.provenance import sha256


def save(path, value):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    path.write_text(json.dumps(value, separators=(',', ':'), ensure_ascii=False) + '\n')


def out(name):
    return E / ('agent022-' + name)


def checked_json(path, expected):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Frozen JSON hash mismatch: ' + str(path))
    return json.loads(data)


def measurements():
    report = checked_json(MATRIX, MATRIX_SHA)
    assert report['completed_audio_outputs'] == 71
    assert report['all_successful_sonic_outputs_independently_read_and_recomputed']
    assert report['broad_success_audio_disposed']
    inventory, selected = [], []
    expected = {(p, f) for p, f in ((0., 0.), (-12., 0.), (12., 0.), (0., -12.), (0., 12.))}
    for row in report['rows']:
        item = row['result']
        result = checked_json(item['path'], item['sha256'])
        inventory.append(item)
        c = result.get('controls', {})
        pf = (c.get('Pitch'), c.get('Formant'))
        if row['profile'] not in ('H125', 'H250') or pf not in expected:
            continue
        if any(c.get(k) != v for k, v in {'Output': 0., 'Link': 0, 'Mode': 0, 'Drive': 0., 'Mix': 100., 'Bypass': 0}.items()):
            continue
        refs = result['reference_comparisons']
        assert len(refs) == 1 and refs[0]['status'] == 'measured'
        error = refs[0]['features']['fixed_neutral_time']['windows'][0]['rms_level_delta_db_per_channel']
        raw_error = refs[0]['features']['raw']['windows'][0]['rms_level_delta_db_per_channel']
        assert len(error) == 2 and error[0] == error[1]
        ratio_db = 20. * math.log10(2. ** ((pf[1] - pf[0]) / 12.))
        selected.append({'id': row['id'], 'profile': row['profile'], 'Pitch': pf[0], 'Formant': pf[1],
                         'actual_r2_candidate_minus_reference_rms_dB': error[0],
                         'actual_r2_unshifted_window_error_dB': raw_error[0],
                         '20log10_F_over_P_dB': ratio_db,
                         'prospective_r3_error_dB': error[0] - .5 * ratio_db,
                         'prospective_r4_error_dB': error[0] - ratio_db})
    assert len(selected) == 10
    residuals = []
    for profile in ('H125', 'H250'):
        rows = [r for r in selected if r['profile'] == profile]
        neutral = next(r['actual_r2_candidate_minus_reference_rms_dB'] for r in rows if r['Pitch'] == r['Formant'] == 0.)
        for row in rows:
            row['r2_minus_neutral_minus_20log10_F_over_P_dB'] = row['prospective_r4_error_dB'] - neutral
        residuals.append({'profile': profile, 'actual_neutral_error_dB': neutral,
                          'max_abs_pattern_residual_dB': max(abs(r['r2_minus_neutral_minus_20log10_F_over_P_dB']) for r in rows)})
    return {'schema': 'voxshift-agent022-retained-matrix-gain-hypothesis-v1',
            'source': native.record(MATRIX), 'completed_native_outputs': 71,
            'report_status': report['status'], 'case_results_hashed_before_read': len(inventory),
            'case_result_inventory_sha256': hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
            'source_audio_status': 'Broad successful audio was disposed by the approved core after independent rereads; this analysis opens retained JSON only, never the disposed WAV paths.',
            'measurement_kind': 'Actual retained r2 fixed-neutral-time candidate-minus-reference RMS delta; channels equal. Original raw-window delta retained alongside it.',
            'prediction_kind': 'r3/r4 values are prospective scalar-law projections, not native measurements, new audio or target fitting.',
            'frozen_hypothesis': 'Use physical per-pulse amplitude A=1 for every eligible pulse, with no per-input gain, fitted slope, neutral pad, limiter or normalization.',
            'rows': selected, 'within_profile_pattern_residuals': residuals,
            'interpretation': 'On these two public periodic inputs, r2 error changes approximately as its explicit 20log10(F/P) birth amplitude. Removing that factor predicts errors near each existing neutral offset. This motivates one global source law; it does not validate output identity, natural inputs, transient gains or full-render scalar equality.',
            'unchanged_neutral': 'At P=F=1 all three gains are exactly 1; the measured neutral offsets remain and no pad is proposed.',
            'raw_levels_or_failures_discarded': False}


def generate(project, parent, definition, inputs, export):
    if project.exists() or project.is_symlink():
        raise FileExistsError(project)
    source = Path(parent['project'])
    (project / 'src').mkdir(parents=True)
    for record in parent['source_files']:
        relative = Path(record['path']).relative_to(source / 'src')
        target = project / 'src' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record['path'], target)
    shutil.copy2(parent['manifest']['path'], project / 'plugin.json')
    (project / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    previous = json.loads(Path(parent['model_provenance']['path']).read_text())
    definitions = copy.deepcopy(previous['build_definitions'])
    definitions['P100_OBSERVER_EXPORT'] = int(export)
    provenance = {'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
                  'definition': definition, 'build_definitions': definitions,
                  'generator': native.record(__file__), 'template': native.record(TEMPLATE),
                  'geometry_contract': previous['geometry_contract'],
                  'parent_build_report': native.record(PARENT), 'parent_model_provenance': parent['model_provenance'],
                  'builder_helper': native.record(native.__file__), 'derivation_inputs': inputs,
                  'source_files': [native.record(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()],
                  'manifest': native.record(project / 'plugin.json'), 'project': str(project),
                  'source_law': definition['source_law'],
                  'inherited_comment_notice': 'Inherited r2 comments describe area compensation. They remain unchanged for the exact one-expression proof; the executable A=1 and this provenance supersede them.',
                  'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0, 'audio_or_PCM_accesses': 0,
                  'reference_accesses': 0, 'heldout_accesses': 0}
    save(project / 'model-provenance.json', provenance)
    return provenance


def main():
    if BASE.exists() or BASE.is_symlink() or TEMPLATE.exists():
        raise FileExistsError('Distinct C010-r4-uncompensated project/template required')
    for p in E.glob('agent022-*'):
        raise FileExistsError(p)
    native.runtime()
    checked_json(PARENT, PARENT_SHA)
    parent, inputs = domain._build_inputs(PARENT, 'C010', BINARY_SHA)
    parent_prov = json.loads(Path(parent['model_provenance']['path']).read_text())
    inputs += [parent_prov[k] for k in ('generator', 'template', 'geometry_contract', 'parent_build_report', 'builder_helper')]
    inputs += parent_prov['parent_files']
    for name in ('agent023-source-checks.json', 'agent023-abi-layout.json', 'agent023-abi-probe.cpp',
                 'agent023-geometry.json', 'agent023-exportoff-build.json', 'agent023-prospective-plan.json'):
        inputs.append(native.record(E / name))
    inputs += [native.record(ROOT / 'comparison' / name) for name in
               ('parameter100.py', 'parameter100_features.py', 'candidate_host.py', 'run.py',
                'parameter100_pulse.py', 'parameter100_pulse_observer.py', 'parameter100_pitch_family.py')]
    inputs += [native.record(ROOT / 'plugins/VoxShift/src' / name) for name in ('VoiceEngine.h', 'VoxShift.cpp')]
    r3 = checked_json(R3, R3_SHA)
    for key in ('query_build', 'exportoff_build', 'source_checks', 'abi', 'prospective_plan'):
        item = r3[key]
        checked_json(item['path'], item['sha256'])
        inputs.append(item)
    inputs += [native.record(R3), native.record(MATRIX)]
    domain._verify(inputs)
    data = measurements()
    save(out('retained-levels.json'), data)
    source = Path(parent['project'])
    old_header = (source / 'src/Parameter100Engine.h').read_text()
    new_header = native.replace_once(old_header, OLD, NEW)
    TEMPLATE.write_text(new_header)
    assert TEMPLATE.read_bytes() == (source / 'src/Parameter100Engine.h').read_bytes().replace(OLD.encode(), NEW.encode(), 1)
    definition = copy.deepcopy(parent['definition'])
    definition.update({'revision': 'C010-r4-uncompensated',
                       'source_law': 'Frozen C010-r2 complete source/manifest; exactly pulseGain=F/P -> pulseGain=1.0.',
                       'gain_policy': 'A=1 physical per-pulse amplitude; no coherent-area or incoherent-energy compensation; no input-dependent calibration or neutral pad.',
                       'pulse_equation': 'y(t)=sum_k Hann((t-s_k)/(T_k/F_k))*x(a_k+F_k*(t-s_k)); t=n-D',
                       'pulse_area_identity': 'A*(T/F)/(T/P)=P/F; coherent mean/DC may vary.',
                       'pulse_energy_identity': '(P/T)*A^2*(E_base/F)=P*E_base/(F*T), neglecting cross terms.',
                       'headroom_risk': 'A=1 does not bound overlap peaks, prohibit clipping or guarantee constant output energy.'})
    on, off = BASE / 'project', BASE / 'project-exportoff'
    generated, built = [], []
    for project, export, name in ((on, True, 'build.json'), (off, False, 'exportoff-build.json')):
        generated.append(generate(project, parent, definition, inputs, export))
        domain._verify(inputs)
        build = native.build_project(project, project / 'build-provenance.json')
        save(out(name), build)
        domain._verify(inputs)
        built.append(build)
    names = sorted(Path(item['path']).relative_to(source / 'src').as_posix() for item in parent['source_files'])
    for project in (on, off):
        assert sorted(p.relative_to(project / 'src').as_posix() for p in (project / 'src').rglob('*') if p.is_file()) == names
        for relative in names:
            previous = (source / 'src' / relative).read_bytes()
            expected = previous.replace(OLD.encode(), NEW.encode(), 1) if relative == 'Parameter100Engine.h' else previous
            assert (project / 'src' / relative).read_bytes() == expected
        assert (project / 'plugin.json').read_bytes() == (source / 'plugin.json').read_bytes()
    defs = [g['build_definitions'] for g in generated]
    assert {k: v for k, v in defs[0].items() if k != 'P100_OBSERVER_EXPORT'} == {k: v for k, v in defs[1].items() if k != 'P100_OBSERVER_EXPORT'}
    struct = lambda s: s[s.index('struct P100Observation {'):s.index('\nclass Engine {')]
    assert struct(old_header) == struct(new_header)
    out('source-diff.patch').write_text(''.join(difflib.unified_diff(old_header.splitlines(True), new_header.splitlines(True), fromfile='C010-r2/Parameter100Engine.h', tofile='C010-r4-uncompensated/Parameter100Engine.h')))
    # Existing layout probe reused verbatim; it constructs no Engine or plugin.
    old_layout = json.loads((E / 'agent023-abi-layout.json').read_text())
    probe = out('abi-probe.cpp')
    probe.write_text('#include "' + str(E / 'agent023-abi-probe.cpp') + '"\n')
    probe_binary = BASE / 'agent022-abi-probe'
    argv = [arg.replace(str(source), str(on)).replace(str(E / 'agent023-abi-probe.cpp'), str(probe)) for arg in old_layout['compile_argv']]
    argv[argv.index('-o') + 1] = str(probe_binary)
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    out('abi-compile.log').write_text(result.stdout + result.stderr)
    result.check_returncode()
    layout = json.loads(subprocess.run([str(probe_binary)], capture_output=True, text=True, check=True).stdout)
    observer.validate_layout(layout)
    for key in ('version', 'pointer_bytes', 'observation_bytes', 'observation_alignment', 'effect_bytes', 'effect_object_offset', 'effect_object_semantics', 'fields'):
        assert layout[key] == old_layout[key]
    assert [layout['version'], layout['observation_bytes']] == [3, 800]
    layout.update({'observation_header': native.record(on / 'src/Parameter100Engine.h'),
                   'source_records': [native.record(probe), native.record(E / 'agent023-abi-probe.cpp'), *built[0]['source_files'], *built[0]['framework_files'], native.record(observer.__file__)],
                   'compile_argv': argv, 'probe_binary': native.record(probe_binary),
                   'probe_scope': 'sizeof/alignof/offsetof only; existing probe reused through include; no Engine construction, plugin load or tick'})
    save(out('abi-layout.json'), layout)
    symbols = []
    for index, build in enumerate(built):
        result = subprocess.run(['/usr/bin/nm', '-gU', build['binary']['path']], capture_output=True, text=True, check=True)
        exports = [line.split()[-1] for line in result.stdout.splitlines() if line.split()]
        assert ('_voxshift_p100_observer' in exports) == (index == 0)
        symbols.append({'observer_export': index == 0, 'observer_symbol_present': '_voxshift_p100_observer' in exports, 'exported_symbol_count': len(exports)})
    analytic = {'schema': 'voxshift-agent022-three-frozen-gain-laws-v1',
                'support_and_density': 'S=T/F; pulse density=P/T; source cursor dilation=F; all unchanged.',
                'laws': {'r2_area': 'A=F/P; coherent DC/area factor A*P/F=1.',
                         'r3_energy': 'A=sqrt(F/P); incoherent per-time grain energy fixed when cross terms vanish.',
                         'r4_uncompensated': 'A=1; source pulse physical amplitude fixed; coherent area and incoherent energy may vary.'},
                'stationary_general_kernel': 'K_F(omega)=K_base(omega/F)/F; harmonic coefficient=(P/T)*A*K_F(2*pi*m*P/T). A changes no support, argument, clock, period or cursor.',
                'stationary_level_shift_relative_r2_dB': {'r3': '-10log10(F/P)', 'r4': '-20log10(F/P)'},
                'nominal_gain_bounds': {'r2': [.25, 4.], 'r3': [.5, 2.], 'r4': [1., 1.]},
                'unity': 'All A=1 exactly at P=F=1; no neutral pad, bypass, reset or reconstruction patch.',
                'shape_descriptor': 'For stationary repetition the law changes all coefficients by one scalar, so common-offset shape descriptors cannot select an absolute gain law.',
                'limits': ['No general coherent/incoherent RMS guarantee.', 'Birth snapshots, fallback and transitions prevent full-render scalar-equality claims.', 'A=1 does not fix pitch-family, envelope-shape, aliasing or overlap failures.', 'Retained matrix patterns motivate a prospective source law; no listening or sonic-identity verdict.'],
                'rows': [{'F_over_P': r, 'r2_A': r, 'r3_A': math.sqrt(r), 'r4_A': 1., 'r3_minus_r2_dB': -10*math.log10(r), 'r4_minus_r2_dB': -20*math.log10(r)} for r in (.25, .5, 1., 2., 4.)]}
    save(out('analytic-laws.json'), analytic)
    # Keep the full preservation inventory in the new model provenance; publish
    # its exact aggregate digest rather than duplicating long private paths.
    checks = {'schema': 'voxshift-agent022-c010-r4-source-verification-v1',
              'status': 'built_source_ABI_verified_no_host_or_PCM_access', 'revision': definition['revision'],
              'parent_build': native.record(PARENT), 'query_build': native.record(out('build.json')),
              'exportoff_build': native.record(out('exportoff-build.json')), 'source_diff': native.record(out('source-diff.patch')),
              'abi': native.record(out('abi-layout.json')), 'retained_levels': native.record(out('retained-levels.json')),
              'analytic_laws': native.record(out('analytic-laws.json')), 'generator': native.record(__file__), 'template': native.record(TEMPLATE),
              'proof': {'entire_parent_source_tree_preserved_except_one_expression': True, 'replacement_old': OLD, 'replacement_new': NEW,
                        'manifest_entry_legacy_bytes_equal_r2': True, 'ABI_all_fields_equal_r2': True, 'ABI_version_and_bytes': [3, 800],
                        'query_off_source_manifest_bytes_equal': True, 'query_off_only_definition_difference': 'P100_OBSERVER_EXPORT=1 versus 0',
                        'query_off_native_audio_equivalence': 'Unmeasured; needs separately authorized native execution.',
                        'symbol_checks': symbols, 'unchanged_geometry': native.record(E / 'agent023-geometry.json'),
                        'accepted_estimate_domain_Hz': [60, 1100], 'gain_bounds': [1., 1.],
                        'unity_gain_preserved': True, 'inherited_comment_notice': generated[0]['inherited_comment_notice']},
              'preservation_inventory_records_verified_before_after': len(inputs),
              'preservation_inventory_sha256': hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
              'full_inventory_location': built[0]['model_provenance'],
              'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0, 'PCM_or_audio_accesses': 0,
              'reference_accesses': 0, 'heldout_accesses': 0, 'qualification': 'Source/build/layout and retained JSON only.'}
    domain._verify(inputs)
    save(out('source-checks.json'), checks)
    plan = copy.deepcopy(checked_json(r3['prospective_plan']['path'], r3['prospective_plan']['sha256']))
    plan.update({'schema': 'voxshift-agent022-c010-r4-nine-pair-prospective-v1',
                 'status': 'PROPOSED_ONLY_ROOT_AUTHORIZATION_REQUIRED_NO_EXECUTION', 'revision': definition['revision'],
                 'objective': 'Measure fixed A=1 against identical r2/r3 public pulse cases; preserve raw levels and neutral, verify observer noninterference and all geometry/counter checks.',
                 'query_build': native.record(out('build.json')), 'exportoff_build': native.record(out('exportoff-build.json')),
                 'abi': native.record(out('abi-layout.json')), 'source_verification': native.record(out('source-checks.json')),
                 'analytic_calibration': native.record(out('analytic-laws.json')), 'retained_matrix_interpretation': native.record(out('retained-levels.json')),
                 'proposed_run_directory': '/private/tmp/voxshift-p100-runs/agent022-c010-r4-uncompensated-run001',
                 'execution_driver_status': 'No driver created or executed. Root must approve exact plan hash before composing existing native host/observer/analysis helpers.',
                 'execution_order': 'Indices 0..8 in inherited order, exportoff then query, at most once each. No retry or overwrite. Retain failures and stop on engineering failure without choosing another amplitude law.',
                 'raw_diagnostics': 'Use unchanged pitch-family and known-grid descriptors, raw peak/RMS/DC, unit-full-scale counts and Fourier amplitudes. Retain primitive alternatives. Prospective stationary level shift relative to r2 is -20log10(F/P), relative r3 -10log10(F/P). Startup/fallback prevents full-render scalar equality. Neutral P=F=1 requires exact unchanged r2 output. No per-case level, delay, polarity fit, normalization or reference reading.',
                 'source_records': [native.record(__file__), native.record(TEMPLATE), *[native.record(ROOT / 'comparison' / n) for n in ('parameter100_native.py', 'parameter100_pulse_observer.py', 'candidate_host.py', 'parameter100_features.py', 'parameter100_pitch_family.py')]]})
    plan['required_engineering_checks'] = [s.replace('pulse gain .5-1e-7<=minimum<=maximum<=2+1e-7', 'pulse gain minimum=maximum=1 exactly (including birth snapshots)') for s in plan['required_engineering_checks']]
    plan['limits'] = [s for s in plan['limits'] if not s.startswith('Prospective square-root law')]
    plan['limits'] += ['A=1 preserves physical pulse amplitude without constant energy/DC or clipping guarantees.', 'The H125/H250 matrix level predictions are a separate retained-data hypothesis. These OBSH65/250/1000 native cases do not directly validate those fixture-specific predictions. Any H125/H250 matrix execution needs its own exact source/data/runtime plan and root authorization.']
    save(out('prospective-plan.json'), plan)
    report_text = '''C010-r4-uncompensated is compiled and unpromoted. Frozen C010-r2 changes
only `pulseGain=F/P` to `pulseGain=1.0`. Full source-tree/manifest comparison,
query/off sibling proof and the unchanged ABI3 (800 bytes, every field) pass.
SDK Builder and pinned DSP Lab supplied compilation/provenance. No plugin
hosting, Engine tick, audio/PCM, reference or held-out access occurred.

The exact r2 matrix report and all 67 retained case-result hashes were checked.
Its 71 actual outputs remain measurement evidence; broad successful audio was
disposed after approved independent rereads. Only JSON was opened here. For
H125 and H250 at isolated octave controls, r2 candidate-minus-reference RMS
error follows neutral + 20log10(F/P) within 0.220 and 0.044 dB respectively.
The actual neutral offsets are +2.7867 and +2.3715 dB. Removing that explicit
amplitude factor predicts off-neutral errors near those offsets; these are
prospective projections, not r4 audio measurements. No neutral pad is applied.

The three frozen laws serve different models: A=F/P preserves coherent pulse
area, A=sqrt(F/P) preserves incoherent per-time grain energy when cross terms
vanish, and A=1 preserves source pulse physical amplitude. Support S=T/F,
density P/T, periods, clocks, source cursor, fallback, window and all other DSP
stay identical. A=1 can still produce coherent overlap/energy/headroom changes.
Every law gives A=1 at unity. Common-offset spectral shape cannot choose among
stationary scalar laws; native levels, failures and transients remain required.

The prospective plan reuses r3's nine exact query/off public pulse pairs with
gain checks changed to exactly 1. It preserves input levels, timing, masks,
48 kHz/128-frame setup and retention. Root authorization of its exact hash is
required before execution. It does not directly test the distinct H125/H250
matrix projection. No promotion, pitch/envelope/alias fix or sonic identity
follows from this bounded compile and retained-measurement interpretation.
'''
    out('report.md').write_text(report_text)
    summary = {'schema': 'voxshift-agent022-c010-r4-report-v1', 'status': checks['status'],
               'candidate_id': 'C010', 'revision': definition['revision'],
               'query_binary': built[0]['binary'], 'exportoff_binary': built[1]['binary'],
               'query_build': native.record(out('build.json')), 'exportoff_build': native.record(out('exportoff-build.json')),
               'source_checks': native.record(out('source-checks.json')), 'abi': native.record(out('abi-layout.json')),
               'retained_levels': native.record(out('retained-levels.json')), 'analytic_laws': native.record(out('analytic-laws.json')),
               'prospective_plan': native.record(out('prospective-plan.json')), 'report': native.record(out('report.md')),
               'reproduction': native.record(__file__), 'prospective_plan_authorized': False,
               'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0, 'PCM_or_audio_accesses': 0,
               'reference_accesses': 0, 'natural_audio_or_heldout_accesses': 0, 'promotion': False, 'sonic_identity_verdict': None}
    domain._verify(inputs)
    save(out('report.json'), summary)
    total = sum(p.stat().st_size for p in E.glob('agent022*') if p.is_file())
    assert total < 100000, total
    print(json.dumps({'status': 'complete_no_host_or_PCM_access', 'numbered_artifact_bytes': total,
                      'report': native.record(out('report.json')), 'plan': native.record(out('prospective-plan.json'))}))


if __name__ == '__main__':
    main()
