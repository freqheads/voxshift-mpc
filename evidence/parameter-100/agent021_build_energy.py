#!/usr/bin/env python3
"""Build one frozen-r2 gain alternative with existing SDK/DSP Lab helpers.

Source and layout only. Never load a plugin, tick an Engine, or open audio.
Existing files/directories are refused. The generated engine differs from r2
by one expression only, including unchanged inherited comments.
"""
from __future__ import annotations

import copy
import difflib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / 'evidence/parameter-100'
BASE = Path('/private/tmp/voxshift-p100-models/C010-r3-energy')
TEMPLATE = EVIDENCE / 'agent021-energy-template.h'
PARENT_REPORT = EVIDENCE / 'agent023-build.json'
PARENT_REPORT_SHA = '2b91acd09acf0dcb1e4e7d8cba6444e6fc785100d24a1302e13d242362cd5cbf'
PARENT_BINARY_SHA = 'f309d82386269e3646ae71d69de2ac67b43270378b6eba7077c1e27f27c6c3f0'
OLD = 'const double support=anchor->period/F,pulseGain=F/P;'
NEW = 'const double support=anchor->period/F,pulseGain=std::sqrt(F/P);'
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_grain_domain as domain
import parameter100_native as native
import parameter100_pulse_observer as observer
from dsp_lab.provenance import sha256, write_json


def output_path(name):
    path = EVIDENCE / ('agent021-' + name)
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    return path


def generate_project(project, parent, parent_provenance, definition, inputs, export):
    """Thin recipe only; the existing native helper owns compilation."""
    if project.exists() or project.is_symlink():
        raise FileExistsError(project)
    (project / 'src').mkdir(parents=True)
    source = Path(parent['project'])
    for record in parent['source_files']:
        relative = Path(record['path']).relative_to(source / 'src')
        destination = project / 'src' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record['path'], destination)
    shutil.copy2(parent['manifest']['path'], project / 'plugin.json')
    (project / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    definitions = copy.deepcopy(parent_provenance['build_definitions'])
    definitions['P100_OBSERVER_EXPORT'] = int(export)
    provenance = {
        'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
        'definition': definition, 'build_definitions': definitions,
        'generator': native.record(__file__), 'template': native.record(TEMPLATE),
        'geometry_contract': parent_provenance['geometry_contract'],
        'parent_build_report': native.record(PARENT_REPORT),
        'parent_model_provenance': parent['model_provenance'],
        'builder_helper': native.record(native.__file__),
        'derivation_inputs': inputs,
        'source_files': [native.record(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()],
        'manifest': native.record(project / 'plugin.json'), 'project': str(project),
        'source_law': definition['source_law'],
        'inherited_comment_notice': 'Frozen r2 comments describe the prior area gain. Only the executable gain expression changes; this provenance supersedes that comment.',
        'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0,
        'audio_or_PCM_accesses': 0, 'reference_accesses': 0, 'heldout_accesses': 0,
    }
    write_json(project / 'model-provenance.json', provenance)
    return provenance


def main():
    if BASE.exists() or BASE.is_symlink() or TEMPLATE.exists():
        raise FileExistsError('C010-r3-energy and its numbered template must be new')
    for name in ('build.json', 'exportoff-build.json', 'source-checks.json',
                 'source-diff.patch', 'abi-layout.json', 'abi-probe.cpp',
                 'abi-compile.log', 'analytic-calibration.json', 'prospective-plan.json',
                 'report.md', 'report.json'):
        output_path(name)
    native.runtime()
    if sha256(PARENT_REPORT) != PARENT_REPORT_SHA:
        raise ValueError('Frozen C010-r2 report changed')
    parent, inputs = domain._build_inputs(PARENT_REPORT, 'C010', PARENT_BINARY_SHA)
    parent_provenance = json.loads(Path(parent['model_provenance']['path']).read_text())
    inputs += [parent_provenance[key] for key in
               ('generator', 'template', 'geometry_contract', 'parent_build_report', 'builder_helper')]
    inputs += parent_provenance['parent_files']
    # Source-only preservation. No runtime/PCM/reference inventory is read.
    for name in ('agent023-source-checks.json', 'agent023-abi-layout.json',
                 'agent023-geometry.json', 'agent023-exportoff-build.json',
                 'agent023-prospective-plan.json'):
        inputs.append(native.record(EVIDENCE / name))
    inputs += [native.record(ROOT / 'comparison' / name) for name in
               ('parameter100.py', 'parameter100_features.py', 'candidate_host.py',
                'run.py', 'parameter100_pulse.py', 'parameter100_pulse_observer.py')]
    inputs += [native.record(ROOT / 'plugins/VoxShift/src' / name)
               for name in ('VoiceEngine.h', 'VoxShift.cpp')]
    domain._verify(inputs)
    source = Path(parent['project'])
    old_header = (source / 'src/Parameter100Engine.h').read_text()
    new_header = native.replace_once(old_header, OLD, NEW)
    TEMPLATE.write_text(new_header)
    assert TEMPLATE.read_bytes() == (source / 'src/Parameter100Engine.h').read_bytes().replace(OLD.encode(), NEW.encode(), 1)
    definition = copy.deepcopy(parent['definition'])
    definition.update({
        'revision': 'C010-r3-energy',
        'source_law': 'Frozen C010-r2 complete source/manifest with exactly one executable expression replacement: pulseGain=F/P -> pulseGain=std::sqrt(F/P).',
        'gain_policy': 'birth-snapshot pulseGain_k=sqrt(F_k/P_k); prospective per-time incoherent grain-energy law; no data-dependent compensation or normalization',
        'pulse_equation': 'y(t)=sum_k sqrt(F_k/P_k)*Hann((t-s_k)/(T_k/F_k))*x(a_k+F_k*(t-s_k)); t=n-D',
        'pulse_area_identity': 'sqrt(F/P)*(T/F)/(T/P)=sqrt(P/F); DC/coherent area intentionally varies',
        'pulse_energy_identity': '(P/T)*(F/P)*(1/F)*E_base=E_base/T when cross-grain energy terms vanish',
        'headroom_risk': 'sqrt(F/P) nominal range [.5,2]; coherent peaks and overlap remain unconstrained; no clipping, limiter or automatic level compensation',
    })
    on = BASE / 'project'
    off = BASE / 'project-exportoff'
    generated = []
    built = []
    for project, export, name in ((on, True, 'build.json'), (off, False, 'exportoff-build.json')):
        generated.append(generate_project(project, parent, parent_provenance, definition, inputs, export))
        domain._verify(inputs)
        report = native.build_project(project, output_path(name))
        domain._verify(inputs)
        built.append(report)
    # Entire new source tree and entry/manifest proof, not token sampling.
    expected_names = sorted(Path(x['path']).relative_to(source / 'src').as_posix() for x in parent['source_files'])
    for project in (on, off):
        assert sorted(p.relative_to(project / 'src').as_posix() for p in (project / 'src').rglob('*') if p.is_file()) == expected_names
        for relative in expected_names:
            previous = (source / 'src' / relative).read_bytes()
            expected = previous.replace(OLD.encode(), NEW.encode(), 1) if relative == 'Parameter100Engine.h' else previous
            assert (project / 'src' / relative).read_bytes() == expected
        assert (project / 'plugin.json').read_bytes() == (source / 'plugin.json').read_bytes()
    assert {k: v for k, v in generated[0]['build_definitions'].items() if k != 'P100_OBSERVER_EXPORT'} == {k: v for k, v in generated[1]['build_definitions'].items() if k != 'P100_OBSERVER_EXPORT'}
    observation = lambda text: text[text.index('struct P100Observation {'):text.index('\nclass Engine {')]
    assert observation(old_header) == observation(new_header)
    diff = output_path('source-diff.patch')
    diff.write_text(''.join(difflib.unified_diff(old_header.splitlines(True), new_header.splitlines(True), fromfile='C010-r2/Parameter100Engine.h', tofile='C010-r3-energy/Parameter100Engine.h')))
    # Reuse the existing layout-only C++ probe and compile recipe. No Engine
    # is instantiated and neither plugin library is opened by the executable.
    old_layout = json.loads((EVIDENCE / 'agent023-abi-layout.json').read_text())
    probe = output_path('abi-probe.cpp')
    probe.write_bytes((EVIDENCE / 'agent023-abi-probe.cpp').read_bytes())
    probe_binary = BASE / 'agent021-abi-probe'
    argv = [arg.replace(str(source), str(on)).replace(str(EVIDENCE / 'agent023-abi-probe.cpp'), str(probe)) for arg in old_layout['compile_argv']]
    argv[argv.index('-o') + 1] = str(probe_binary)
    compile_result = subprocess.run(argv, capture_output=True, text=True, check=False)
    output_path('abi-compile.log').write_text(compile_result.stdout + compile_result.stderr)
    compile_result.check_returncode()
    layout = json.loads(subprocess.run([str(probe_binary)], capture_output=True, text=True, check=True).stdout)
    observer.validate_layout(layout)
    for key in ('version', 'pointer_bytes', 'observation_bytes', 'observation_alignment', 'effect_bytes', 'effect_object_offset', 'effect_object_semantics', 'fields'):
        assert layout[key] == old_layout[key]
    assert [layout['version'], layout['observation_bytes']] == [3, 800]
    layout.update({'observation_header': native.record(on / 'src/Parameter100Engine.h'),
                   'source_records': [native.record(probe), *built[0]['source_files'], *built[0]['framework_files'], native.record(observer.__file__)],
                   'compile_argv': argv, 'probe_binary': native.record(probe_binary),
                   'probe_scope': 'sizeof/alignof/offsetof only; no Engine construction, plugin load or tick'})
    write_json(output_path('abi-layout.json'), layout)
    symbols = []
    for index, report in enumerate(built):
        result = subprocess.run(['/usr/bin/nm', '-gU', report['binary']['path']], capture_output=True, text=True, check=True)
        names = [line.split()[-1] for line in result.stdout.splitlines() if line.split()]
        assert ('_voxshift_p100_observer' in names) == (index == 0)
        symbols.append({'observer_export': index == 0, 'observer_symbol_present': '_voxshift_p100_observer' in names,
                        'exported_symbol_count': len(names)})
    analytic = {'schema': 'voxshift-agent021-prospective-gain-analytic-v1',
                'kind': 'closed-form scalar calibration; no audio generation or data fit',
                'area_law_motivation': 'Coherent mean/DC pulse area: grain rate P/T times Hann area T/F; g=F/P makes g*P/F=1.',
                'energy_law_motivation': 'Time-dilation energy and pulse density: base grain energy E changes to E/F; rate P/T yields g^2*P*E/(F*T), constant for g=sqrt(F/P) if cross terms vanish.',
                'hann_integrals': {'integral_w': 'T/F', 'integral_w_squared': '3*T/(4*F)'},
                'coherent_Fourier': 'At frozen steady P,F and repeating same-phase anchor grains, every coefficient equals (g*P/F) times the same kernel Fourier sample. Energy/area coefficient ratio=sqrt(P/F); a common level shift only.',
                'general_kernel': 'K_F(omega)=K_base(omega/F)/F; coefficient at harmonic m is (P/T)*g*K_F(2*pi*m*P/T). Gain changes no argument or support.',
                'level_shift_energy_minus_area_dB': '10*log10(P/F)',
                'normalized_envelope_shape': 'Same for a stationary repeat because coefficients share one gain; common-offset envelope fits cannot identify which absolute gain is preferable.',
                'neutral': 'At P=F=1 exact gain remains 1. No bypass, phase reset, neutral pad, reconstruction patch or changed fallback.',
                'limitations': ['Cross-grain coherent terms can dominate real voiced signals; energy conservation is not general RMS normalization.', 'Birth snapshots, acquisition/fallback, time-varying controls and downstream DC filtering prevent a guaranteed single scalar relation for a whole render.', 'No alias reduction, pitch-family correction, sound-match claim, clipping prevention or level acceptance follows.'],
                'rows': []}
    for ratio in (.25, .5, 1., 2., 4.):
        analytic['rows'].append({'F_over_P': ratio, 'area_gain': ratio, 'energy_gain': math.sqrt(ratio),
                                 'energy_over_area': 1/math.sqrt(ratio),
                                 'energy_minus_area_dB': -10*math.log10(ratio),
                                 'coherent_mean_energy_law': 1/math.sqrt(ratio),
                                 'incoherent_power_area_relative_to_energy': ratio})
    write_json(output_path('analytic-calibration.json'), analytic)
    checks = {'schema': 'voxshift-agent021-c010-r3-energy-source-verification-v1',
              'status': 'built_and_source_ABI_verified_no_host_or_audio_access',
              'candidate_id': 'C010', 'revision': 'C010-r3-energy',
              'parent_build': native.record(PARENT_REPORT), 'query_build': native.record(EVIDENCE / 'agent021-build.json'),
              'exportoff_build': native.record(EVIDENCE / 'agent021-exportoff-build.json'),
              'source_diff': native.record(diff), 'abi': native.record(EVIDENCE / 'agent021-abi-layout.json'),
              'analytic_calibration': native.record(EVIDENCE / 'agent021-analytic-calibration.json'),
              'generator': native.record(__file__), 'template': native.record(TEMPLATE),
              'proof': {'entire_parent_source_tree_preserved_except_one_gain_expression': True,
                        'replacement_old': OLD, 'replacement_new': NEW,
                        'manifest_entry_and_legacy_bytes_equal_r2': True,
                        'observer_struct_bytes_and_all_ABI_fields_equal_r2': True,
                        'observer_ABI_version_and_bytes': [3, 800],
                        'accepted_estimate_domain_Hz': [60, 1100],
                        'query_on_off_source_and_manifest_bytes_equal': True,
                        'query_on_off_only_definition_difference': 'P100_OBSERVER_EXPORT=1 versus 0',
                        'query_on_off_audio_equivalence': 'Unmeasured; root authorization and native output required.',
                        'export_symbol_static_checks': symbols,
                        'geometry_reused_by_source_identity': native.record(EVIDENCE / 'agent023-geometry.json'),
                        'gain_nominal_bounds': [.5, 2.],
                        'inherited_comment_notice': generated[0]['inherited_comment_notice']},
              'derivation_records_verified_before_after': len(inputs),
              'preserved_input_inventory': inputs,
              'audio_or_PCM_accesses': 0, 'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0,
              'reference_accesses': 0, 'natural_or_heldout_accesses': 0,
              'qualification': 'Source/layout/scalar engineering only; no native audio or match proof.'}
    domain._verify(inputs)
    write_json(output_path('source-checks.json'), checks)
    plan = json.loads((EVIDENCE / 'agent023-prospective-plan.json').read_text())
    plan.update({'schema': 'voxshift-agent021-c010-r3-energy-nine-pair-prospective-v1',
                 'status': 'PROPOSED_ONLY_ROOT_AUTHORIZATION_REQUIRED_NO_EXECUTION',
                 'revision': 'C010-r3-energy',
                 'objective': 'Measure prospective square-root energy law raw level/headroom tradeoff without changing pulse geometry; verify observer noninterference, unchanged families/envelope shape and neutral.',
                 'query_build': native.record(EVIDENCE / 'agent021-build.json'),
                 'exportoff_build': native.record(EVIDENCE / 'agent021-exportoff-build.json'),
                 'abi': native.record(EVIDENCE / 'agent021-abi-layout.json'),
                 'source_verification': native.record(EVIDENCE / 'agent021-source-checks.json'),
                 'analytic_calibration': native.record(EVIDENCE / 'agent021-analytic-calibration.json'),
                 'geometry': native.record(EVIDENCE / 'agent023-geometry.json'),
                 'planned_query_outputs': 9, 'planned_exportoff_outputs': 9,
                 'planned_audio_bytes_upper_including_three_inputs': 26208000,
                 'proposed_run_directory': '/private/tmp/voxshift-p100-runs/agent021-c010-r3-energy-run001',
                 'execution_order': 'Indices 0..8 in listed order, exportoff then query, each pair at most once. No retry or overwrite. Stop on engineering failure; peak/RMS/shape observations are retained without choosing a different law.',
                 'execution_driver_status': 'No execution driver created or run. Root must approve this exact plan hash before a thin adapter composes existing native host/observer/analysis helpers.'})
    for pitch, formant in ((12, 0), (0, -12), (12, -12)):
        case = copy.deepcopy(plan['cases'][0])
        case.update({'id': f'H250-P{pitch:+d}-F{formant:+d}', 'index': len(plan['cases']),
                     'expected_P': 2**(pitch/12), 'expected_F': 2**(formant/12)})
        case['controls'].update({'Pitch': pitch, 'Formant': formant})
        plan['cases'].append(case)
    plan['required_engineering_checks'] = [x.replace('pulse gain .25-1e-7<=minimum<=maximum<=4+1e-7', 'pulse gain .5-1e-7<=minimum<=maximum<=2+1e-7') for x in plan['required_engineering_checks']]
    plan['required_engineering_checks'].append('No automatic unity-peak requirement: retain raw peak, samples above +/-1, RMS, DC and all Fourier amplitudes. A reduced peak cannot erase an absolute-level or envelope regression.')
    plan['raw_diagnostics'] = 'Use unchanged pitch-family and known-grid envelope descriptors. Retain every primitive alternative, raw Fourier coefficients, raw peak/RMS/DC and +/-1 counts. Compare the six shared cases with retained r2 evidence only after source/data hashes are verified and authorization permits access. Prospective settled pulse law predicts energy-minus-area level 10*log10(P/F) dB, unchanged clock/window/cursor bounds and stationary normalized envelope; label deviations and startup/fallback effects, with no output scaling or data-dependent fit. Neutral P=F=1 shared outputs require exact r2 equality because the executed gain is exactly 1. Other cases do not require full-render scalar equality.'
    plan['source_records'] = [native.record(__file__), native.record(TEMPLATE),
                              native.record(ROOT / 'comparison/parameter100_native.py'),
                              native.record(ROOT / 'comparison/parameter100_pulse_observer.py'),
                              native.record(ROOT / 'comparison/candidate_host.py'),
                              native.record(ROOT / 'comparison/parameter100_features.py'),
                              native.record(ROOT / 'comparison/parameter100_pitch_family.py')]
    plan['limits'] += ['Prospective square-root law trades coherent DC/Fourier level against an incoherent energy model. It does not promise no clipping or closer reference level.', 'P=F cases preserve gain exactly; off-neutral comparisons require native evidence.']
    write_json(output_path('prospective-plan.json'), plan)
    markdown = '''C010-r3-energy is a compiled, unpromoted C010-family alternative. The only
engine-source change from frozen r2 is `pulseGain=F/P` to
`pulseGain=std::sqrt(F/P)`. The entire source tree and manifest were compared;
query-on/off siblings use identical source and differ only in the observer
export definition. The private ABI remains version 3, 800 bytes, with every
field unchanged. Existing SDK Builder and pinned DSP Lab supplied compilation
and provenance; no host, engine tick, audio/PCM, reference or held-out access
occurred. The inherited r2 comment describing area gain is superseded by the
single expression and this report; it remains unchanged to preserve the exact
one-expression source proof.

The two common analytic motivations expose a real level tradeoff. With Hann
half-support S=T/F and pulse rate P/T, its area is T/F, so the r2 coherent
DC/area law g=F/P makes mean gain g*P/F=1. A source-centered grain has energy
E_base/F under time dilation; neglecting cross-grain energy terms, energy per
time is (P/T)*g^2*E_base/F. The prospective g=sqrt(F/P) holds this quantity
constant. It is an incoherent-energy model, not an RMS normalization guarantee:
voiced coherent overlap can retain cross terms.

For stationary repeating grains, the Fourier arguments, pulse/window shape
and synthesis harmonics remain identical. Every coefficient changes by the
same sqrt(P/F) factor relative to r2, a 10*log10(P/F) dB level shift. A common
offset envelope descriptor therefore cannot prefer either absolute level law.
Nominal gain range narrows from [.25,4] to [.5,2]; high-ratio cases lose level,
reciprocal low-ratio cases gain level. No peak, clipping, aliasing, reference
match or listening claim follows. Time-varying birth gains and fallback edges
prevent treating a whole output as one scalar multiple. At exact P=F=1 the
gain stays exactly 1, preserving the neutral path without a bypass or patch.

The numbered prospective plan proposes nine query/off native pairs: the six
prior r2 cases, plus H250 reciprocal isolated and crossed controls. It preserves
the three public input preparations and levels, timing, masks, 48 kHz/128-frame
host setup and retention rules. It adds no data-driven compensation. Root must
approve the exact plan hash before execution. Source/scalar calibration is
not native output qualification or match proof.
'''
    output_path('report.md').write_text(markdown)
    summary = {'schema': 'voxshift-agent021-c010-r3-energy-report-v1',
               'status': checks['status'], 'candidate_id': 'C010', 'revision': 'C010-r3-energy',
               'query_binary': built[0]['binary'], 'exportoff_binary': built[1]['binary'],
               'query_build': native.record(EVIDENCE / 'agent021-build.json'),
               'exportoff_build': native.record(EVIDENCE / 'agent021-exportoff-build.json'),
               'source_checks': native.record(EVIDENCE / 'agent021-source-checks.json'),
               'abi': native.record(EVIDENCE / 'agent021-abi-layout.json'),
               'analytic_calibration': native.record(EVIDENCE / 'agent021-analytic-calibration.json'),
               'prospective_plan': native.record(EVIDENCE / 'agent021-prospective-plan.json'),
               'report': native.record(EVIDENCE / 'agent021-report.md'),
               'prospective_plan_authorized': False,
               'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0, 'audio_or_PCM_accesses': 0,
               'reference_accesses': 0, 'natural_or_heldout_accesses': 0}
    domain._verify(inputs)
    write_json(output_path('report.json'), summary)
    evidence_files = sorted(EVIDENCE.glob('agent021*'))
    total = sum(p.stat().st_size for p in evidence_files if p.is_file())
    if total >= 100000:
        raise RuntimeError(f'Numbered evidence exceeds compact budget: {total}')
    print(json.dumps({'summary': summary, 'numbered_artifact_bytes': total}))


if __name__ == '__main__':
    main()
