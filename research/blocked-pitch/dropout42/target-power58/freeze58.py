"""Freeze candidate58 source and prospective VoxShift cohorts; reads no audio."""
from pathlib import Path
import importlib.util, json, sys
from dsp_lab.provenance import sha256, toolchain, write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
BASE='2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e'


def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use-I-B')
    if toolchain()['source_commit']!='3160e600016fb92effabd4c3dd222598dac817c8':raise ValueError('Tools316 required')
    path=HERE/'generate58.py';spec=importlib.util.spec_from_file_location('target58_source_generator',path)
    g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    live=ROOT/'plugins/VoxShift/src/LowLatencyVoiceEngine.h';baseline=HERE/'baseline/LowLatencyVoiceEngine.h';candidate=HERE/'src/LowLatencyVoiceEngine.h'
    if sha256(live)!=BASE or sha256(baseline)!=BASE or candidate.read_text()!=g.build(baseline.read_text()):raise ValueError('Exact source overlay required')
    flags_plan=ROOT/'evidence/blocked-pitch/dropout42/natural-phase55-plan04/plan.json';flags=json.loads(flags_plan.read_text())['flags']
    if len(flags)!=32 or '-DVOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1' not in flags:raise ValueError('Exact actual32flags required')
    stationary=[]
    for family in ('pure-tone','equal-H20','three-formant-800-1600-3200','high-harmonic-removal'):
        for hz in (110.,220.,440.):
            for pitch in (-12.,0.,12.):
                for formant in (-12.,0.,12.):
                    stationary.append(dict(id=f'{family}-{hz:g}-P{pitch:g}-F{formant:g}',family=family,source_hz=hz,pitch_st=pitch,formant_st=formant))
    moving=[]
    for family in ('AM5Hz-depth035-offset065','attack5ms','attack20ms','attack100ms','decay20ms','continuous-220-330-220','continuous-110-220-110'):
        for phase in (0.,.25,.5,.75):
            for pitch,formant in ((-12.,-3.),(-12.,-12.),(0.,-12.),(0.,12.),(12.,0.),(12.,12.)):
                moving.append(dict(id=f'{family}-phase{phase:g}-P{pitch:g}-F{formant:g}',family=family,initial_phase_cycles=phase,pitch_st=pitch,formant_st=formant))
    plan=dict(schema='voxshift-target-power58-source-prospective-plan-v1',status='source_prepared_no_compile_audio_or_execution',
        source_base_commit='working-integrated-clean56-header',source_base_sha256=BASE,
        files=[identity(p) for p in (path,Path(__file__),HERE/'CONTRACT.md',baseline,candidate,HERE/'target-power58.patch')],
        source_only_selector='settings.targetAcPower58=vox::TargetAcPowerPolicy58::matchedCarrierStereoMax2; // explicit ON role, never implicit',
        off_selector='settings.targetAcPower58=vox::TargetAcPowerPolicy58::preserveExisting;',
        tools=toolchain(),runtime_source_commit='58b0d3df78611089b80d910fad3a3295360c69d2',
        runtime_plan=identity(ROOT/'evidence/blocked-pitch/dropout42/handoff48-plan03/plan.json'),
        flags_origin=identity(flags_plan),flags=flags,
        path_variants=[dict(id='packed-adaptive',flags=flags,fixed_transform=0),dict(id='ordinary-fixed2048',flags=flags,fixed_transform=1)],
        path_scope='Same full32/backend6/heap1/paired1 composition. Setup adaptive routes packed; setup fixed2048 routes ordinary. Unsupported adaptive+paired0 proposal failed compile before ordinary rendering and remains retained; it is NOT qualified by these supported paths.',
        fp_modes=['production-contraction','-ffp-contract=off'],roles=['literal-clean2cd','overlay-policy-off','overlay-policy-on'],
        setup=dict(sample_rates=[44100,48000],block=128,analysis_only_band_hz=[70,15000],minimum_render_hz=110,
            stabilize_target_phase=False,scale_source_phase_residuals=False,
            minimum_pitch_window_periods=1,model_gain_seconds=.00035,output_queue_samples=0,
            maximum_ac_boost_amplitude=2.,maximum_ac_boost_db=6.020599913279624,
            exact_proportional_shortcut='P == F',constant_scalar_scope='one common stereo scalar per accepted generation/retune'),
        numerical_cases=['zero-both','DC-only','tiny-normal','subnormal-energy','nonfinite-energy','source-zero-target-positive',
            'source-positive-target-zero','ratio-overflow','ratio-underflow','subnormal-ratio','desired-alpha-exact2','desired-alpha-greater2',
            'left-only','right-only','pan-minus075','pan-plus075','inverted-stereo','second-channel-failure-transaction',
            'capture','retune64samples','reset','invalid-policy-setup'],
        stationary_cases=stationary,moving_cases=moving,
        fixture_generation=dict(rate_policy='actual native-rate formula, no resampled fixture substitution',
            source='DSP Lab signals/time_axis plus existing VoxShift authored harmonic/envelope adapters; exact generated sample hashes must be frozen before first render',
            known_envelope_oracle='Not part of candidate or acceptance. Any later AM identification oracle must be separately labelled and frozen.'),
        scalar_gates=dict(off_complete_PCM='exact clean2cd',proportional_complete_PCM='exact same clean2cd P==F role',
            protected_state='exact tracker/publications/source/capture/source_table/phase/gain/voicing/innovation/control clocks',
            coefficient_DC='exact',coefficient_energy_relative='64 * N * epsilon(double), qualified match cases only',
            source_symmetry='same baseline bins; removed source energy retained separately',
            pitch_error_cents=25.,formant_error_semitones=1.,octave_up_source_odd_leak_dBr=-30.,
            ideal_target_controls='Must identify and pass existing objective before scoring corresponding row; failures/unqualified rows retained',
            fallback_cases='All retained with exact alpha1 +explicit reason, never called exact equalpower',
            new_thresholds_fitted_to_04_06=False),
        full_vocals=dict(fixtures_plan=identity(ROOT/'evidence/blocked-pitch/dropout42/released53-plan01/plan.json'),
            completed_clean56=identity(ROOT/'evidence/blocked-pitch/dropout42/production-entry56-vocals-run02/result.json'),
            fixture_ids=['splice-04','splice-06'],input_policy='Original full body, original tail/framing/physical controls; local Mac only',
            masks=['full-body','full-suffix','full-transport','all-current-model-entries-first882samples','original-fixed-context'],
            anchors=[17918,18112,674066,674198,674232],
            objectives=['raw-levels','crest','continuity','independent-shifted-coverage','per-capture-alpha-and-reason','64sample-retune-alpha-stability'],
            numerical_sound_acceptance='Not established for natural clips; no promotion from peak/RMS improvement alone'),
        invariants=['unchanged70-15analysis','no target phase algorithm change','no source admission change','no output limiter/gain clamp',
            'no output normalization','no future sample read','no additional history','no added delay','no callback allocation','no extra spectrum buffer','no extra FFT'],
        costs=dict(packed='extra support/fullsource energy scans, sqrt and AC scalar multiplies',
            ordinary='same +coefficient-only prepass repeating target coefficient/log-exp work',
            fixed_state='small telemetry structs/counters; no spectrum allocation',CPU_deadline_qualified=False),
        required_review_before_run=True,no_device_or_install=True,no_live_source_mutation=True)
    write_json(HERE/'source-plan.json',plan);print(json.dumps(identity(HERE/'source-plan.json')))


if __name__=='__main__':main()
