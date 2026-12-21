#!/usr/bin/env python3
"""Build one private C010-r5 mode/Link source candidate; never tick or host it."""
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
BASE = Path('/private/tmp/voxshift-p100-models/C010-r5-modes-link')
PARENT = E / 'agent022-build.json'
PARENT_SHA = '1d17a6eadb3eef87876afa9460ad1386447ae8b813adf68442da8e1e93bacff9'
PARENT_BINARY_SHA = '7c621500c54c31a7a492bfadc391fcd9829dac97e355ec10dc90b2cde8816b80'
TEMPLATE = E / 'agent060-modes-link-template.h'
REVISION = 'C010-r5-modes-link'
MARGIN = 2. ** (1. / 24.)
ROBOT_HZ = 440. * 2. ** ((60. - 69.) / 12.)
MAX_SYNTH_HZ = 1100. * 2. * MARGIN
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100_grain_domain as domain
import parameter100_native as native
import parameter100_pulse_observer as observer


def out(name):
    return E / ('agent060-' + name)


def save(path, value):
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    path.write_text(json.dumps(value, separators=(',', ':')) + '\n')


def checked(path, expected):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('Frozen input hash mismatch: ' + str(path))
    return json.loads(data)


def source(old):
    replacements = [
        ('// C010-r2: localized pulse law with an explicit tracker-estimate margin only.',
         '// C010-r5: independent mode clocks and bounded Link; physical pulse amplitude A=1.'),
        ('static constexpr double MinimumHz=60., MaximumHz=1100.;',
         '''static constexpr double MinimumHz=60., MaximumHz=1100.;
    static constexpr double QuantizeMargin=1.029302236643492;
    static constexpr double RobotHz=261.6255653005986347; // A440 MIDI 60
    static constexpr double MinimumQuantizeP=.5/QuantizeMargin,MaximumQuantizeP=2*QuantizeMargin;
    static constexpr double MinimumRobotP=RobotHz*.5/MaximumHz,MaximumRobotP=RobotHz*2/MinimumHz;'''),
        ('double analysisPhase=0,synthesisPhase=0;',
         '''double analysisPhase=0,synthesisPhase=0;
        double quantInputHz=0,quantTargetHz=0;'''),
        ('''        // T/F is an immutable localized source window, never extended to
        // cover a synthesis gap. The fixed F/P gain preserves DC pulse area:
        // (F/P)*(T/F)/(T/P)=1. It does not equalize instantaneous weights or RMS.''',
         '''        // T/F is an immutable localized source window, never extended to
        // cover a synthesis gap. A=1 preserves physical per-pulse amplitude;
        // coherent area, overlap peaks and output RMS may vary.'''),
        ('    void advanceClocks(int ch,bool active,double P,double F){',
         '''    double modePitchRatio(int ch,int mode,double hz,double nominalP){
        if(mode==0)return nominalP;
        auto& s=clocks_[ch];
        if(mode==1){
            // Tracker Hz is piecewise constant. Recompute only when its actual
            // value changes, retaining the cache across mode/Link/voicing edges.
            // ClockState{} clears both cache fields on the existing full reset.
            if(s.quantInputHz!=hz){
                const double midi=69.+12.*std::log2(hz/440.);
                s.quantTargetHz=440.*std::pow(2.,(std::round(midi)-69.)/12.);
                s.quantInputHz=hz;
            }
            return nominalP*s.quantTargetHz/hz;
        }
        return nominalP*RobotHz/hz;
    }
    void advanceClocks(int ch,bool active,double P,double F){'''),
        ('// Accepted estimate domain: synthesis increment <= .275 (8 kHz, 2.2 kHz).',
         '// All three modes: synthesis increment <= .283059 (8 kHz, 2264.465 Hz).'),
        ('// Persistent-generation queue bounds use synthesis Hz<=2*1100;',
         '// Persistent-generation queue bounds use synthesis Hz<=1100*2*2^(1/24);'),
        ('''        const double P=std::pow(2.,static_cast<double>(pitch_)/12.),F=std::pow(2.,static_cast<double>(formant_)/12.);
        observation_.latestP=P;observation_.latestF=F;
        // Link, Quantize, Robot and ratios outside [.5,2] remain original STFT.
        const bool supported=validRate_&&c.mode==0&&!c.link&&P>=.5-1.e-8&&P<=2+1.e-8&&F>=.5-1.e-8&&F<=2+1.e-8;''',
         '''        const double nominalP=std::pow(2.,static_cast<double>(pitch_)/12.),F=std::pow(2.,static_cast<double>(formant_)/12.);
        // ABI3 latestP retains the nominal Pitch ratio; each channel's birth P
        // includes its own accepted tracker Hz and selected mode law.
        observation_.latestP=nominalP;observation_.latestF=F;
        const bool modeSupported=c.mode>=0&&c.mode<=2;
        // Link uses the existing smoothed nominal Pitch contribution to F.
        // Combined effective F outside [.5,2] explicitly selects aligned STFT;
        // it is never clamped. Qualified mode/Link changes do not reset clocks.
        const bool supported=validRate_&&modeSupported&&nominalP>=.5&&nominalP<=2&&F>=.5&&F<=2;'''),
        ('''            const bool active=supported&&trackers_[ch].voiced&&frequencySupported;
            advanceClocks(ch,active,P,F);''',
         '''            const double P=frequencySupported&&modeSupported?modePitchRatio(ch,c.mode,hz,nominalP):nominalP;
            const double minimumP=c.mode==1?MinimumQuantizeP:(c.mode==2?MinimumRobotP:.5);
            const double maximumP=c.mode==1?MaximumQuantizeP:(c.mode==2?MaximumRobotP:2.);
            // Only ratio arithmetic gets a roundoff guard; effective F has
            // strict bounds. No nominal [.5,2] clamp is applied to mode P.
            const bool ratioSupported=std::isfinite(P)&&P>=minimumP-1.e-12&&P<=maximumP+1.e-12;
            const bool active=supported&&ratioSupported&&trackers_[ch].voiced&&frequencySupported;
            advanceClocks(ch,active,P,F);'''),
        ('if(!supported||(trackers_[ch].voiced&&!frequencySupported))++observation_.unsupportedSamples[ch];',
         'if(!supported||!ratioSupported||(trackers_[ch].voiced&&!frequencySupported))++observation_.unsupportedSamples[ch];'),
    ]
    new = old
    for before, after in replacements:
        new = native.replace_once(new, before, after)
    return new, replacements


def geometry():
    rows = []
    for rate in (8000, 44100, 48000, 96000, 192000):
        delay = max(2048, math.ceil(2048 * rate / 48000))
        support = rate / 30
        row = {'rate_hz': rate, 'delay_samples': delay,
               'maximum_half_support_samples': support,
               'minimum_half_support_samples': rate / 2200,
               'maximum_anchor_age_samples': rate / 60 + 1,
               'maximum_absolute_read_excursion_samples': support + 1,
               'minimum_analysis_increment': 60 / rate,
               'maximum_analysis_increment': 1100 / rate,
               'maximum_synthesis_increment': MAX_SYNTH_HZ / rate,
               'maximum_synthesis_gap_samples': rate / (60 * .5 / MARGIN) + 1,
               'required_history_samples': math.ceil(delay + support + 5) + 1,
               'persistent_generation_grain_capacity_bound': math.ceil((delay + support + 1) * MAX_SYNTH_HZ / rate) + 4,
               'causal_scheduling_margin_samples': delay - support - 5,
               'fallback_extra_delay_samples': delay - 2048}
        assert row['required_history_samples'] <= 32768
        assert row['persistent_generation_grain_capacity_bound'] <= 1024
        assert row['maximum_synthesis_increment'] < 1
        rows.append(row)
    causal = math.inf
    history = grains = 0
    for rate in range(8000, 192001):
        delay = max(2048, math.ceil(2048 * rate / 48000))
        causal = min(causal, delay - rate / 30 - 5)
        history = max(history, math.ceil(delay + rate / 30 + 5) + 1)
        grains = max(grains, math.ceil((delay + rate / 30 + 1) * MAX_SYNTH_HZ / rate) + 4)
    assert causal == 443 and history == 14598 and grains == 660
    ratio_bounds = {'Transpose': [.5, 2.], 'Quantize': [.5 / MARGIN, 2 * MARGIN],
                    'Robot': [ROBOT_HZ * .5 / 1100, ROBOT_HZ * 2 / 60]}
    law_checks = 0
    for hz in (60., 65., 110., 220., 250., 440., 880., 1000., 1100.):
        for pitch in (-12., -7.25, 0., 4.5, 12.):
            nominal = 2 ** (pitch / 12)
            for mode, target in (('Transpose', hz),
                                 ('Quantize', 440 * 2 ** ((math.floor(69 + 12 * math.log2(hz / 440) + .5) - 69) / 12)),
                                 ('Robot', ROBOT_HZ)):
                synthesis = target * nominal
                ratio = synthesis / hz
                lo, hi = ratio_bounds[mode]
                assert lo - 1e-12 <= ratio <= hi + 1e-12
                assert synthesis <= MAX_SYNTH_HZ + 1e-9
                law_checks += 1
    return {'schema': 'voxshift-agent060-r5-modes-link-geometry-v1',
            'scope': 'Analytic source-domain bounds and scalar arithmetic only; no Engine or audio execution.',
            'accepted_tracker_estimate_hz': [60, 1100], 'continuous_rate_domain_hz': [8000, 192000],
            'effective_F': [.5, 2], 'mode_ratio_bounds': ratio_bounds,
            'maximum_synthesis_hz': MAX_SYNTH_HZ, 'robot_base_hz': ROBOT_HZ,
            'rows': rows, 'integer_rate_crosschecks': 184001, 'scalar_law_checks': law_checks,
            'minimum_causal_margin_samples': causal, 'maximum_required_history_samples': history,
            'maximum_persistent_generation_grains': grains,
            'all_real_rate_proof': {
                'phase': 'Analysis increment<=1100/8000=.1375; synthesis<=2264.464921/8000=.283059<1. One crossing per tick suffices for every mode. Continuous positive increments persist across qualified mode/Link changes.',
                'anchor': 'Analysis increment>=60/r gives preceding-epoch age<=r/60+1. A current-tick synthesis center has at most one newer analysis epoch; retaining 512 epochs exceeds required two. Seed epoch precedes seed grain.',
                'support': 'S=T/F<=2r/60 with F in [.5,2]. P changes synthesis density, never source T, S, F or cursor q=a+F(t-s). A remains exactly1.',
                'delay': 'r<=48000: D=2048, D-r/30-5>=443. r>=48000: D>=2048r/48000, so D-r/30-5>=(7/750)r-5>=443.',
                'read': 'q-t=-age+(F-1)u; |(F-1)u|<=Tmax for |u|<T/F and F in [.5,2]. Thus |q-t|<=2Tmax+1. Four-sample guard covers floor(q)-1..floor(q)+2.',
                'history': 'ceil(D+r/30+5)+1 is nondecreasing; maximum14598 at192000, below32768.',
                'grains': 'For r<=48000, ceil((2049+r/30)*maxSynth/r)+4 decreases with r; max660 at8000. For r>=48000, D<=2048r/48000+1 gives bound<=177. Fixed capacity1024 suffices for a persistent generation.',
                'synthesis_gap': 'All modes synthesize>=60*.5/2^(1/24); conservative positive-clock gap<=r/(30/2^(1/24))+1. Gap never extends immutable support.',
                'F_exclusion': 'F=.25 would require maxsupport4T and future-center scheduling lookahead4T. Delay/history are unchanged; linked combined F outside[.5,2] uses original aligned STFT instead.',
                'roundoff': 'Strict nominalP and F bounds; only computed effective mode P has +/-1e-12 arithmetic tolerance. Existing support guard +1e-9 and four-entry queue padding remain.'},
            'generation_toggle_limit': 'Unchanged: persistent-generation bound only. Arbitrarily fast forced ineligible/voicing toggles add seeds while prior grains remain required and may exceed1024. Such workloads are unqualified; counted capacity failure is not hidden.',
            'qualification': 'No native mode/Link, family, reference, alias, CPU, listening or hardware qualification.'}


def generate(project, parent, definition, inputs, export):
    if project.exists() or project.is_symlink():
        raise FileExistsError(project)
    source_project = Path(parent['project'])
    (project / 'src').mkdir(parents=True)
    for item in parent['source_files']:
        shutil.copy2(item['path'], project / 'src' / Path(item['path']).relative_to(source_project / 'src'))
    shutil.copy2(parent['manifest']['path'], project / 'plugin.json')
    (project / 'src/Parameter100Engine.h').write_bytes(TEMPLATE.read_bytes())
    previous = json.loads(Path(parent['model_provenance']['path']).read_text())
    definitions = copy.deepcopy(previous['build_definitions'])
    definitions['P100_OBSERVER_EXPORT'] = int(export)
    result = {'schema': 'voxshift-p100-native-source-v1', 'status': 'generated_no_hosting',
              'definition': definition, 'build_definitions': definitions,
              'generator': native.record(__file__), 'template': native.record(TEMPLATE),
              'geometry_contract': native.record(out('geometry.json')),
              'parent_build_report': native.record(PARENT), 'parent_model_provenance': parent['model_provenance'],
              'builder_helper': native.record(native.__file__), 'derivation_inputs': inputs,
              'source_files': [native.record(p) for p in sorted((project / 'src').rglob('*')) if p.is_file()],
              'manifest': native.record(project / 'plugin.json'), 'project': str(project),
              'source_law': definition['source_law'], 'host_loads': 0, 'engine_ticks': 0,
              'audio_renders': 0, 'PCM_or_audio_accesses': 0, 'reference_accesses': 0, 'heldout_accesses': 0}
    save(project / 'model-provenance.json', result)
    return result


def pilot_plan(builds):
    defaults = {'Output': 0, 'Pitch': 0, 'Formant': 0, 'Link': 0, 'Mode': 0, 'Drive': 0, 'Mix': 100, 'Bypass': 0}
    cases = []
    def case(identifier, archive, profile, controls, frames=156000, expect='pulse'):
        cases.append({'index': len(cases), 'id': identifier, 'archive': archive, 'profile': profile,
                      'controls': {**defaults, **controls}, 'frames': frames, 'expected_path': expect})
    case('neutral-impulse', 'baseline-001', 'IMPULSE', {}, 48000, 'fallback_calibration')
    case('zero', 'baseline-001', 'ZERO', {}, expect='fallback_exact_zero')
    case('transpose-H250-neutral', 'baseline-001', 'H250', {})
    case('quantize-QBOUND', 'agent045-attempt002', 'QBOUND', {'Mode': 1}, 348000)
    for profile in ('RH65', 'RH880'):
        for pitch in (-12, 0, 12):
            case(f'robot-{profile}-P{pitch:+}', 'agent051-robot-001', profile, {'Mode': 2, 'Pitch': pitch})
    for pitch in (-12, 12):
        case(f'link-H250-P{pitch:+}', 'baseline-001', 'H250', {'Link': 1, 'Pitch': pitch})
    for pitch in (-12, 12):
        case(f'link-extreme-H250-P{pitch:+}-F{pitch:+}', 'baseline-001', 'H250',
             {'Link': 1, 'Pitch': pitch, 'Formant': pitch}, expect='aligned_STFT_after_smoothing')
    assert len(cases) == 14
    return {'schema': 'voxshift-agent060-r5-native-mode-link-pilot-v1',
            'status': 'PROPOSED_ONLY_NO_EXECUTION_ROOT_MUST_BIND_ARCHIVE_RECORDS_AND_AUTHORIZE',
            'candidate_id': 'C010', 'revision': REVISION, 'sample_rate': 48000, 'block_size': 128,
            'query_build': native.record(out('build.json')), 'exportoff_build': native.record(out('exportoff-build.json')),
            'abi': native.record(out('abi-layout.json')), 'geometry': native.record(out('geometry.json')),
            'cases': cases, 'planned_outputs': 28,
            'planned_audio_bytes_upper_excluding_existing_inputs': 39072000,
            'proposed_run_directory': '/private/tmp/voxshift-p100-runs/agent060-c010-r5-modes-link-001',
            'input_policy': 'Reuse complete original public input bodies, rates, levels and stereo from independently verified baseline/Q045 attempt002/Robot051 archives. Before PCM access root resolves each report/result/input archive identity and verifies every referenced hash. No synthetic recipe change, private/natural/held-out access, normalization or resampling.',
            'reference_policy': 'No new licensed reference capture. Root may compare verified retained exact-control baseline/Q045/Robot051 reference outputs; Link extremes have no reference fidelity claim without exact archived controls. No private source identities or PCM hashes in public evidence.',
            'execution': 'Use unchanged candidate_host.render and parameter100_pulse_observer ABI3 callback. Indices0..13 once each, exportoff then query; fresh instance per output, existing double-open/reset/program/control/readback sequence. No retry/overwrite. Full output and failure retention.',
            'timing': 'One fresh neutral impulse delay per processor: record both channel peaks and reported latency; require native2048, use same offset for all cases. Existing preroll12000/tail48000; stationary H/RH body96000. QBOUND frames348000 retains its original12 half-second steps and declared late/source windows. No fitted delay/gain/polarity/frequency.',
            'engineering_checks': [
                'Both siblings independently reread finite float32 stereo with exact declared frames/rate/controls; PCM exactly equal before counters are trusted.',
                'ABI3 bytes800 unchanged; samples=sourceTicks=inputClock=frames; sourceClock=frames-2048; no time discontinuity, overflow or invalid rate.',
                'Pulse-expected cases must have qualifiedSamples, grainContributions and finalizedGrains>0 on both channels; all-fallback is failure. Silence and impulse do not require grains.',
                'Per channel staleReads=futureReads=capacityFailures=anchorAgeFailures=supportBoundFailures=missingEpochBirths=safetyZeroSamples=divisionGuards=lowWeightSamples=lateFinalizations=0; qualified+fallback+safetyZero=frames.',
                'At48k support<=1600+1e-7, anchor age<=801+1e-7, read excursion<=1601+1e-7; used pulseGain min=max=1 exactly; record raw peaks/RMS/DC/above-unit counts without automatic clipping gate.',
                'Link P+/-12 Formant0 must remain eligible once tracked. Link combined+/-24 steady body must explicitly have unsupported/fallback counts and latestF4 or.25; do not clamp. Inspect startup separately because wrapper smooths controls.',
                'Exact zero case and all preroll silence remain literal zero where source permits; no created startup. Transpose neutral compare against frozen r4 retained native output only after full source/input/timing identity proof.',
                'Verify source/runtime/archive inventories before/after; stop before free<1GiB or shared persistent>3GiB. Retain every output and failed case.'],
            'interpretation': 'Unchanged measure_pitch_family adjudicates every source/output alternative before target witness. Quantize witness=round(observed input MIDI)+Pitch; Robot=MIDI60+Pitch; Transpose=input*2^(Pitch/12). Preserve unresolved families, raw and fixed-neutral views, failed windows. Apply existing20cent stationary budget only where independently supported; reference similarity remains descriptive. Use original QBOUND late12 windows, not a transition-spanning stationary verdict. No target-guided family selection.',
            'followup_not_in_this_static_pilot': 'Actual qualified Mode/Link automation continuity, all-rate rendering, antialias/CPU and listening remain separate authorizations. Source phase-preservation proof is not native transition qualification.',
            'host_loads': 0, 'engine_ticks': 0, 'audio_renders': 0, 'PCM_or_audio_accesses': 0,
            'reference_accesses': 0, 'heldout_accesses': 0, 'promotion': False}


def main():
    if BASE.exists() or TEMPLATE.exists() or any(E.glob('agent060-*')):
        raise FileExistsError('Fresh agent060 outputs/private project required')
    native.runtime()
    checked(PARENT, PARENT_SHA)
    parent, inputs = domain._build_inputs(PARENT, 'C010', PARENT_BINARY_SHA)
    for name in ('agent022-report.json', 'agent022-source-checks.json', 'agent022-abi-layout.json',
                 'agent022-abi-probe.cpp', 'agent023-abi-probe.cpp', 'agent027-summary.json',
                 'agent045-root-verification.json', 'agent051-root-verification.json',
                 'agent045-quantize-boundary-protocol.json', 'agent051-robot-protocol.json',
                 'protocol-v2.json', 'AGENT_CONTRACT.md'):
        inputs.append(native.record(E / name))
    inputs += [native.record(ROOT / 'comparison' / name) for name in
               ('parameter100.py', 'parameter100_features.py', 'candidate_host.py', 'run.py',
                'parameter100_native.py', 'parameter100_pulse_observer.py', 'parameter100_pitch_family.py')]
    inputs += [native.record(ROOT / 'plugins/VoxShift/src' / name) for name in ('VoiceEngine.h', 'VoxShift.cpp')]
    domain._verify(inputs)
    save(out('geometry.json'), geometry())
    old = Path(parent['project']) / 'src/Parameter100Engine.h'
    old_text = old.read_text()
    new_text, replacements = source(old_text)
    TEMPLATE.write_text(new_text)
    out('source-diff.patch').write_text(''.join(difflib.unified_diff(old_text.splitlines(True), new_text.splitlines(True),
                                                              fromfile='C010-r4-uncompensated/Parameter100Engine.h',
                                                              tofile=REVISION + '/Parameter100Engine.h')))
    definition = copy.deepcopy(parent['definition'])
    definition.update({'revision': REVISION,
        'source_law': 'Frozen C010-r4 source tree/manifest with bounded per-channel mode P laws, target cache and Link eligibility; all pulse geometry/output processing preserved.',
        'qualified_domain': {'rate_hz': [8000,192000], 'analysis_hz': [60,1100], 'nominalP': [.5,2],
                             'mode_P': geometry()['mode_ratio_bounds'], 'F': [.5,2],
                             'mode': ['Transpose','Quantize','Robot'], 'link': 'false or true when effective F in [.5,2]'},
        'mode_laws': {'Transpose': 'fsynth=f*2^(Pitch/12)', 'Quantize': 'fsynth=A440Hz(round(MIDI(f)))*2^(Pitch/12)',
                      'Robot': 'fsynth=A440Hz(60+Pitch)', 'P': 'fsynth/f per channel'},
        'quantize_cache': 'Recompute nearest-note target only when actual channel tracker Hz changes in Quantize; retain across mode/Link/voicing edges; full reset clears ClockState cache.',
        'fallback': 'Unchanged aligned C011 STFT for acquisition, unvoiced, invalid rates/modes/control domain, accepted estimate outside60..1100 or effective F outside[.5,2]; never clamp F.',
        'out_of_domain': ['Effective linked F outside[.5,2], including steady combined+/-24 semitones', 'Arbitrarily fast forced generation toggles'],
        'maximum_synthesis_increment': f'{MAX_SYNTH_HZ}/8000={MAX_SYNTH_HZ/8000}',
        'persistent_generation_grain_capacity_bound': 'ceil((D+2*r/60+1)*2264.464920615683/r)+4<=660',
        'phase_policy': 'Existing analysis/synthesis phases persist through all qualified mode/Link changes; only existing ineligibility/reacquisition/reset creates a generation. No direct mode/Link flush.',
        'observer_latestP_semantics': 'Unchanged nominal Pitch ratio; channel effective P is an immutable private birth snapshot.',
        'effective_formant_law': 'Existing smoothing: pitch+=coef*(c.pitch-pitch); formant+=coef*(c.formant+(Link?pitch:0)-formant); F=2^(formant/12). Reset uses c.formant+(Link?c.pitch:0).',
        'F_domain_policy': 'Strict F in[.5,2]. No widening to[.25,4], no F clamp, unchanged D/history.',
        'native_qualification': 'Unmeasured; source/math/build/ABI proof only.'})
    generated, built = [], []
    for project, export, name in ((BASE/'project', True, 'build.json'), (BASE/'project-exportoff', False, 'exportoff-build.json')):
        generated.append(generate(project, parent, definition, inputs, export))
        domain._verify(inputs)
        build = native.build_project(project, project/'build-provenance.json')
        save(out(name), build)
        built.append(build)
        domain._verify(inputs)
    for build in built:
        project = Path(build['project'])
        for item in parent['source_files']:
            rel = Path(item['path']).relative_to(Path(parent['project'])/'src')
            expected = TEMPLATE.read_bytes() if rel.name=='Parameter100Engine.h' else Path(item['path']).read_bytes()
            assert (project/'src'/rel).read_bytes() == expected
        assert (project/'plugin.json').read_bytes() == Path(parent['manifest']['path']).read_bytes()
    obs = lambda text: text[text.index('struct P100Observation {'):text.index('\nclass Engine {')]
    assert obs(old_text) == obs(new_text)
    assert old_text[old_text.index('    bool interpolate('):old_text.index('\npublic:')] == new_text[new_text.index('    bool interpolate('):new_text.index('\npublic:')]
    assert old_text[old_text.index('        auto fallback=c;fallback.drive=0;fallback.mix=1;fallback.gain=1;fallback.bypass=false;', old_text.index('void tick(')):] == new_text[new_text.index('        auto fallback=c;fallback.drive=0;fallback.mix=1;fallback.gain=1;fallback.bypass=false;', new_text.index('void tick(')):]
    layout_old = json.loads((E/'agent022-abi-layout.json').read_text())
    probe = out('abi-probe.cpp')
    probe.write_text('#include "'+str(E/'agent023-abi-probe.cpp')+'"\n')
    argv = [arg.replace(parent['project'], built[0]['project']).replace(str(E/'agent022-abi-probe.cpp'), str(probe)) for arg in layout_old['compile_argv']]
    argv[argv.index('-o')+1] = str(BASE/'agent060-abi-probe')
    result = subprocess.run(argv, capture_output=True, text=True, check=False)
    out('abi-compile.log').write_text(result.stdout+result.stderr)
    result.check_returncode()
    layout = json.loads(subprocess.run([str(BASE/'agent060-abi-probe')],capture_output=True,text=True,check=True).stdout)
    observer.validate_layout(layout)
    for key in ('version','pointer_bytes','observation_bytes','observation_alignment','effect_bytes','effect_object_offset','effect_object_semantics','fields'):
        assert layout[key] == layout_old[key]
    layout.update({'observation_header': native.record(TEMPLATE), 'compile_argv': argv,
                   'probe_binary': native.record(BASE/'agent060-abi-probe'),
                   'probe_scope': 'Existing sizeof/alignof/offsetof-only probe; no Engine construction/tick/plugin load.'})
    save(out('abi-layout.json'), layout)
    symbols = []
    for build in built:
        result = subprocess.run(['/usr/bin/nm','-gU',build['binary']['path']],capture_output=True,text=True,check=True)
        exports = [line.split()[-1] for line in result.stdout.splitlines() if line.split()]
        assert ('_voxshift_p100_observer' in exports) == build['observer_export']
        symbols.append({'observer_export':build['observer_export'],'exports':exports})
    assert generated[0]['build_definitions'] | {'P100_OBSERVER_EXPORT':0} == generated[1]['build_definitions']
    checks = {'schema':'voxshift-agent060-r5-source-verification-v1','status':'built_source_math_ABI_verified_no_hosting',
              'revision':REVISION,'parent_build':native.record(PARENT),'template':native.record(TEMPLATE),
              'generator':native.record(__file__),'source_diff':native.record(out('source-diff.patch')),
              'query_build':native.record(out('build.json')),'exportoff_build':native.record(out('exportoff-build.json')),
              'abi':native.record(out('abi-layout.json')),'geometry':native.record(out('geometry.json')),
              'proof':{'complete_source_tree_equals_frozen_parent_except_exact_header_derivation':True,
                       'unchanged_manifest_Legacy_entry':True,'unchanged_interpolation_and_grain_output':True,
                       'unchanged_D_history_Drive_Mix_Output_Bypass':True,'ABI3_all_fields_unchanged':True,
                       'query_off_source_manifest_bytes_equal':True,'query_off_only_definition_difference':'P100_OBSERVER_EXPORT',
                       'native_query_off_equivalence':'Unmeasured','symbols':symbols,
                       'source_replacement_count':len(replacements),'gain_A':1,
                       'source_phase_reset_logic_unchanged':True,'strict_F_domain':[.5,2]},
              'preserved_input_inventory_count':len(inputs),
              'preserved_input_inventory_sha256':hashlib.sha256(json.dumps(inputs,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
              'full_preservation_inventory':built[0]['model_provenance'],
              'host_loads':0,'engine_ticks':0,'audio_renders':0,'PCM_or_audio_accesses':0,'reference_accesses':0,'heldout_accesses':0}
    domain._verify(inputs)
    save(out('source-checks.json'), checks)
    save(out('prospective-plan.json'), pilot_plan(built))
    out('report.md').write_text('''C010-r5-modes-link is compiled privately and unpromoted. It derives from frozen
C010-r4-uncompensated; LegacyEngine, entry, manifest, ABI3 (all fields,800bytes),
source interpolation, S=T/F, A=1, q=a+F(t-s), D/history and final processing remain
unchanged. Only mode-ratio/cache/eligibility logic and explanatory comments differ.
Query/off siblings share exact sources; only observer export differs. Their actual
audio equivalence remains unmeasured.

Each channel now schedules Transpose, Quantize nearest-note-then-Pitch, or Robot
MIDI60+Pitch from its own tracker. Quantize logarithm/exponent recompute only on
actual channel tracker-frequency changes; full reset clears cache. Qualified
Mode/Link changes preserve both phases and existing grains. Link keeps the
existing smoothed nominal Pitch contribution to Formant; effective F outside
[.5,2] explicitly selects the aligned old STFT without clamping. Linked isolated
Pitch+/-12 with Formant0 is inside; linked combined+/-24 is outside. Extending F
to[.25,4] would require wider future-center lookahead and is not implemented.

Maximum synthesis frequency2264.464921Hz gives increment.283059 at8k. Every real
rate8..192k retains causal margin>=443samples and required history<=14598<32768.
Persistent-generation grain bound rises to660<1024; the unchanged arbitrary rapid
forced generation-toggle capacity limit remains. These are analytic/source
bounds, independently crosschecked at184001 integer rates, not native audio
qualification. Source/reset/output preservation and SDK compilation pass.

The prospective static pilot specifies14 cases/28 query-off outputs using only
existing public baseline/Q045/Robot051 input bodies. It includes independent
Quantize boundary, Robot source-frequency/pitch, isolated Link endpoints, explicit
Link fallback extremes, neutral impulse and silence. Root must resolve/verify
archive bindings and authorize execution. Automation continuity, all-rate native
audio, reference fidelity, aliasing, CPU, listening and hardware remain untested.
No Engine tick, plugin hosting, PCM/audio/reference/held-out access, production
edit, installation or commit occurred in this work.
''')
    report = {'schema':'voxshift-agent060-r5-report-v1','status':checks['status'],'candidate_id':'C010','revision':REVISION,
              'query_binary':built[0]['binary'],'exportoff_binary':built[1]['binary'],
              'query_build':native.record(out('build.json')),'exportoff_build':native.record(out('exportoff-build.json')),
              'source_checks':native.record(out('source-checks.json')),'abi':native.record(out('abi-layout.json')),
              'geometry':native.record(out('geometry.json')),'prospective_plan':native.record(out('prospective-plan.json')),
              'report':native.record(out('report.md')),'reproduction':native.record(__file__),
              'prospective_plan_authorized':False,'host_loads':0,'engine_ticks':0,'audio_renders':0,
              'PCM_or_audio_accesses':0,'reference_accesses':0,'heldout_accesses':0,'promotion':False,
              'sonic_identity_verdict':None}
    domain._verify(inputs)
    save(out('report.json'), report)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
