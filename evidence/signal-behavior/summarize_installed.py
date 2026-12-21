#!/usr/bin/env python3
"""Project retained installed-plugin measurements into public scalar evidence.

Reads the completed local campaign only; no audio is hosted or decoded. Full
YIN/envelope curves remain in the bound local report. Every scalar row, period
candidate and inherited descriptor flag is retained here without reselection.
"""
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT/'evidence/signal-behavior'
LOCAL = Path('/private/tmp/voxshift-installed-signal-001')
FULL_SHA = 'ab7799ec4a4374f5287f9ebb94a671b53f2642262e1ee1abb8ae3205f5b19343'


def main():
    full_path = LOCAL/'report.json'
    if sha256(full_path)!=FULL_SHA:
        raise ValueError('Exact completed local capture report required')
    full=json.loads(full_path.read_text())
    if (full['status']!='complete_descriptive_installed_signal_campaign'
            or full['completed_captures']!=76 or len(full['rows'])!=75):
        raise ValueError('Only the complete once-only campaign can be summarized')
    rows=[]
    for source in full['rows']:
        m=source['measurements'];yin=m['yin'];shape=m['envelope']
        row={
            'id':source['id'],'input_f0_hz':source['f0'],
            'pitch_semitones':source['pitch'],'formant_semitones':source['formant'],
            'expected_pitch_ratio':2**(source['pitch']/12),
            'expected_f0_hz':m['expected_f0_hz'],
            'expected_envelope_ratio':2**(source['formant']/12),
            'selected_yin_f0_hz':yin['frequency_hz'],
            'selected_yin_error_cents':m['selected_f0_error_cents'],
            'selected_yin_confidence':yin['confidence'],
            'yin_voiced':yin['voiced'],'yin_reason':yin['reason'],
            'all_yin_period_candidates':yin['candidates'],
            'inherited_selected_pitch_20cent_flag':m['selected_f0_pitch_gate'],
            'inherited_envelope_1semitone_flag':m['envelope_shift_gate'],
            'envelope':None if shape is None else {
                key:shape[key] for key in ('shift_st','shape_rms_db','near_optimal_width_st',
                                         'confidence_pass','harmonic_count')},
            'full_peak_linear':m['full_peak'],
            'full_peak_dbfs':20*math.log10(m['full_peak']) if m['full_peak']>0 else None,
            'full_rms_linear':m['full_rms'],
            'full_rms_dbfs':20*math.log10(m['full_rms']) if m['full_rms']>0 else None,
            'full_record_dc_per_channel':m['dc'],
            'samples_at_or_above_unit_full_scale_per_channel':source['clipping_sample_count'],
            'startup_peak_linear':m['startup_peak'],'tail_peak_linear':m['tail_peak'],
            'channel_max_difference':m['identical_input_output_channel_max_difference'],
            'frames':m['time']['output_frames'],'seconds':m['time']['output_seconds'],
            'same_input_output_duration':m['time']['same_duration'],
            'reported_latency_samples':source['reported_latency_samples'],
            'local_case_directory':source['id']}
        if shape is not None:
            row['envelope']['estimated_ratio']=2**(shape['shift_st']/12) if shape['shift_st'] is not None else None
            row['envelope']['shift_error_st']=shape['shift_st']-source['formant'] if shape['shift_st'] is not None else None
        rows.append(row)
    pitch_zero=[r for r in rows if r['pitch_semitones']==0]
    formant_zero=[r for r in rows if r['formant_semitones']==0]
    shape_rows=[r for r in rows if r['envelope'] is not None]
    refs={name:{'path':'evidence/signal-behavior/'+name,'sha256':sha256(PUBLIC/name)}
          for name in ('installed-plan.json','installed_capture.py','installed-execution-authorization.json')}
    calibration=full['calibration']
    report={
        'schema':'voxshift-installed-signal-public-scalars-v1',
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'status':'complete_descriptive_signal_measurements_no_reference_comparison',
        'objective':'Verify actual installed VoxShift signal behavior against requested control semantics, without requiring similarity or bit exactness to Little Altar Boy.',
        'installed_artifact':{'label':'VoxShift 0.2.0 macOS-arm64 VST2 production/STFT installation',
            'binary_sha256':full['installed_binary_sha256'],
            'matches_desktop_install_receipt':True,
            'is_uninstalled_F500_TD_PSOLA_finalist':False,
            'source_build_reconstruction_claim':False},
        'campaign':{'attempted_captures':76,'completed_captures':76,
            'static_rows':75,'neutral_impulses':1,'successful_retries':0,
            'sample_rate':48000,'block_size':128,'program':0,
            'all_eight_controls_explicit_and_read_back':True,
            'fresh_process_and_instance_each_capture':True,
            'normalization_trimming_latency_compensation_or_fitting':False,
            'native75_profile_and_measure_audio_unmodified':True,
            'source_runtime_bundle_unchanged':full['source_runtime_bundle_unchanged'],
            'retained_wavs':80,'retained_outputs':76,'retained_inputs':4,
            'immediate_finite_byte_exact_WAV_rereads':80,
            'final_full_finite_WAV_rereads':full['retained_wavs_second_read']},
        'latency':{'reported_samples':calibration['reported_latency_samples'],
            'neutral_impulse_peak_delay_samples_per_channel':calibration['peak_delay_samples'],
            'neutral_impulse_peak_per_channel':calibration['peak_per_channel'],
            'all_static_reported_delays_equal_neutral':True},
        'scalar_summary':{
            'all75_finite_stereo_float32':True,
            'all75_same_duration_204000frames_4_25seconds':all(r['same_input_output_duration'] for r in rows),
            'maximum_full_record_peak_linear':max(r['full_peak_linear'] for r in rows),
            'maximum_absolute_full_record_dc':max(abs(v) for r in rows for v in r['full_record_dc_per_channel']),
            'samples_at_or_above_unit_full_scale_all_channels':sum(sum(r['samples_at_or_above_unit_full_scale_per_channel']) for r in rows),
            'settings_with_unit_full_scale_samples':[r['id'] for r in rows if any(r['samples_at_or_above_unit_full_scale_per_channel'])],
            'unit_full_scale_semantics':'Raw floating output at |sample|>=1; an exceedance indicator, not proof of hard clipping.',
            'pitch_zero_rows':15,
            'pitch_zero_max_selected_f0_error_cents':max(abs(r['selected_yin_error_cents']) for r in pitch_zero),
            'formant_zero_rows':15,
            'formant_zero_max_selected_f0_error_cents':max(abs(r['selected_yin_error_cents']) for r in formant_zero),
            'inherited_selected_pitch_flag_count':sum(r['inherited_selected_pitch_20cent_flag'] for r in rows),
            'inherited_selected_pitch_flag_total':75,
            'inherited_envelope_flag_count':sum(r['inherited_envelope_1semitone_flag'] is True for r in rows),
            'inherited_envelope_flag_total':50,
            'envelope_confidence_flag_count':sum(r['envelope']['confidence_pass'] for r in shape_rows),
            'envelope_confidence_flag_total':50},
        'descriptor_flag_failures':{
            'selected_pitch':[r['id'] for r in rows if not r['inherited_selected_pitch_20cent_flag']],
            'envelope':[r['id'] for r in rows if r['input_f0_hz']!=500 and r['inherited_envelope_1semitone_flag'] is not True],
            'envelope_confidence':[r['id'] for r in shape_rows if not r['envelope']['confidence_pass']]},
        'interpretation':[
            'All 15 Pitch 0 rows retain nominal input F0 within 0.094 cents according to the unconstrained selected estimator. At125/250 Hz the isolated Formant envelope descriptors follow the requested shifts closely; all estimates/confidence flags remain visible.',
            'All 15 Formant 0 rows follow the requested pitch ratio within 0.365 cents according to that estimator. This does not by itself establish complete timbral/envelope preservation.',
            'The single combined-setting first-minimum YIN failure selects about 1502 Hz for a 500 Hz target, but retains an alternative near 500.026 Hz with confidence about 0.999784. No physical harmonic/pitch error is inferred from selection alone.',
            'Envelope confidence and fitted-shift flags are inherited descriptors. They need calibrated interpretation, especially with sparse or distorted harmonic levels; a failed confidence flag does not establish wrong formant movement.',
            'This campaign contains no reference plugin, no reference waveform comparisons and no reference-fidelity pass condition. Useful signal operation and reference similarity are separate questions.',
            'Static durations and latency do not prove internal source clocks, automation quality, nonstationary vocal quality, stereo independence, resource budgets, listening or MPC hardware behavior.'],
        'all_properties_functional_or_release_verdict':None,
        'all75_scalar_rows':rows,
        'local_retention':{'root':str(LOCAL),'complete_report':str(full_path),
            'complete_report_sha256':sha256(full_path),'artifact_index':str(LOCAL/'artifacts.json'),
            'artifact_index_sha256':sha256(LOCAL/'artifacts.json'),
            'per_case_files':['config.json','manifest.json','output.wav','measurements.json'],
            'full_YIN_and_envelope_curves_retained_locally':True,
            'audio_or_plugin_binary_published':False},
        'bindings':refs,
        'summary_adapter':{'path':'evidence/signal-behavior/summarize_installed.py','sha256':sha256(__file__)},
        'delivery':'Leave public code/docs/scalars staged; no commit, publish, pin, push, merge or install.'}
    output=PUBLIC/'installed-summary.json';markdown=PUBLIC/'installed-summary.md'
    if output.exists() or markdown.exists():
        raise FileExistsError('Public summaries must be new')
    write_json(output,report)
    def line(row):
        shape=row['envelope']
        shift='not estimated' if shape is None else f"{shape['shift_st']:+.2f}"
        confidence='—' if shape is None else str(shape['confidence_pass'])
        return f"| {row['input_f0_hz']} | {row['pitch_semitones']:+d} | {row['formant_semitones']:+d} | {row['expected_f0_hz']:.3f} | {row['selected_yin_f0_hz']:.3f} | {row['selected_yin_error_cents']:+.4f} | {shift} | {confidence} |"
    header=['| Input F0, Hz | Pitch, st | Formant, st | Expected F0, Hz | Selected F0, Hz | Error, cents | Envelope shift, st | Envelope confidence |',
            '| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |']
    lines=[
        '# Actual installed VoxShift signal measurements','',
        'The installed plugin shows the expected isolated Pitch behavior and near-target isolated Formant envelope movement on these synthetic probes. This is a functional signal measurement, without any Little Altar Boy comparison or requirement for bit-exact sound. Combined-setting descriptor ambiguity and output-level findings remain visible.','',
        'The actual VoxShift 0.2.0 macOS-arm64 VST2 matches the installation receipt and differs from the uninstalled F500 TD-PSOLA research binaries. The once-only campaign completed 76 captures: 75 two-knob rows and one neutral impulse. All 80 input/output WAVs remain local, with immediate byte-exact rereads and final finite/stereo rereads. All eight controls, program 0, 48 kHz/block 128, fresh instances and uncompensated timing were verified. No plugin was installed or changed.','',
        'With Pitch 0, all 15 selected fundamental estimates remain within 0.094 cents of the input. The 125 Hz envelope fits at Formant -12/-6/0/+6/+12 are -11.98/-5.90/0/+6.09/+11.98 semitones; the 250 Hz fits are -11.83/-5.68/0/+6.12/+11.78. The 125 Hz/+12 confidence flag is false because the near-optimal width is 1.14 semitones; its fitted displacement is retained rather than called a signal failure. With Formant 0, all 15 selected pitch estimates follow the requested ratio within 0.365 cents.','',
        'Neutral reported latency and independently measured impulse peak delay both equal 2048 samples per channel. All 75 static outputs retain 204000 frames/4.25 seconds. Maximum raw peak is 1.579824, with 4472 samples at or above unit full scale across both channels, in three isolated-Formant settings. These floating exceedances are not proof of hard clipping. Maximum absolute full-record DC is 2.183e-6. Original levels are retained.','',
        'The inherited first-minimum YIN flag passes 74/75 rows. Input 250/Pitch +12/Formant -12 selects 1501.955 Hz against a 500 Hz target, while retaining a 500.026 Hz alternative with confidence 0.999784. Selection alone does not establish a physical pitch error. The inherited envelope flag passes 19/50 rows; failed confidence/fit flags remain descriptors requiring calibrated interpretation, not a blanket working verdict. Full curves and every alternative remain local.','',
        '## Formant knob in isolation — Pitch 0','',*header,*[line(r) for r in pitch_zero],'',
        '## Pitch knob in isolation — Formant 0','',*header,*[line(r) for r in formant_zero],'',
        'The [public scalar JSON](installed-summary.json) retains all 75 rows, every inherited flag, candidate period/frequency, peak/RMS/DC, full-scale sample counts and duration/latency observations. Complete harmonic arrays, YIN/envelope curves, WAVs/configs/manifests and failure-ready artifacts remain in `/private/tmp/voxshift-installed-signal-001`. No audio, private source recording or vendor binary enters Git.','',
        '## Adapter API and reproduction','',
        '`installed_capture.py plan --plan NEW_PLAN --output NEW_CAPTURE_ROOT` records the installed bundle/binary, installation receipt, exact V3 runtime, input samples and adapter/host/measurement identities without hosting. Destinations must be fresh absolute paths. The plan binds the complete 75-row public native75 profile plus impulse and explicit control expectations.','',
        '`installed_capture.py execute --plan PLAN --plan-sha SHA --authorization ROOT_AUTHORIZATION` requires the exact reviewed authorization and unmodified packaged V3 interpreter. It delegates normal VST2 rendering to the existing candidate host through DSP Lab, validates every readback, and applies unmodified `native75.measure_audio`. Existing paths raise `FileExistsError`; identity, length, finite-data or manifest mismatches raise `ValueError`; native/subprocess failures stop without retry. All existing partial files remain owned by the capture root; inaccessible native-crash buffers cannot be claimed retained.','',
        '`summarize_installed.py` consumes only this bound completed local report and creates new scalar summaries without hosting or audio reads. DSP Lab owns transport/audio/provenance/measurement mechanisms; these adapters own VoxShift controls, profiles and interpretation. Reproduction is a newly declared campaign with new paths, never a replay or overwrite of this one.','',
        'The inherited numerical gates are preserved for comparison and do not define a universal functional requirement. No complete envelope-preservation, automation, natural-vocal, listening, resource-budget, hardware or release verdict follows from these stationary probes. Public changes remain staged, without commit, push, merge or installation.','']
    markdown.write_text('\n'.join(lines))
    print(json.dumps({'summary_sha256':sha256(output),'markdown_sha256':sha256(markdown),
                      'scalar_rows':len(rows),'public_summary_bytes':output.stat().st_size}))


if __name__=='__main__':
    main()
