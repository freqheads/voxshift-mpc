"""Bounded interpretation of root-verified P100 Drive baseline, never hosting."""
import copy
import json
from pathlib import Path
import sys

from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100 import checked_file
from parameter100_harmonic_balance import compare_d220_balance, measure_d220_relative_phase

REPORT = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
REPORT_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'


def main():
    baseline = json.loads(checked_file({'path': str(REPORT), 'sha256': REPORT_SHA}).read_text())
    if baseline['status'] != 'complete_measured_baseline' or baseline['completed_audio_outputs'] != 338:
        raise ValueError('Expected completed root-verified338-output baseline')
    policy_path = ROOT / 'evidence/parameter-100/protocol-v2.json'
    if sha256(policy_path) != '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956':
        raise ValueError('Adopted protocol changed')
    policy = json.loads(policy_path.read_text())
    rows, d220 = [], []
    measurements_read, phase_reads = 0, 0
    for row in baseline['rows']:
        if row['family'] != 'Drive':
            continue
        measurements, captures = {}, {}
        for side in ('reference', 'native'):
            capture = baseline['captures'][side][row[side + '_id']]
            captures[side] = capture
            measurements[side] = json.loads(checked_file(capture['measurement']).read_text())
            measurements_read += 1
        result = {key: copy.deepcopy(row[key]) for key in
                  ('id','case_id','profile','controls','status','feature_comparison')}
        # Anonymous numeric descriptors only: never copy capture paths, input
        # identities, source manifests or individual PCM hashes into Git.
        result['existing_measurements'] = copy.deepcopy(measurements)
        for views in result['existing_measurements'].values():
            for view in views.values():
                if 'pitch_frames' in view:
                    view['pitch_frame_observations_retained_in_root_baseline'] = len(view.pop('pitch_frames'))
        if row['profile'] == 'D220':
            phases = {}
            for side in ('reference', 'native'):
                path = checked_file(captures[side]['output'])
                audio = read_float32_stereo(path, 48000)
                phases[side] = measure_d220_relative_phase(audio, policy,
                    neutral_delay=measurements[side]['fixed_neutral_time']['measured_neutral_delay_added_frames'])
                checked_file(captures[side]['output'])
                phase_reads += 1
            result['balance'] = {
                'raw': compare_d220_balance(measurements['reference']['raw'], measurements['native']['raw'], policy),
                'fixed_neutral_time': compare_d220_balance(
                    measurements['reference']['fixed_neutral_time'], measurements['native']['fixed_neutral_time'], policy,
                    reference_phase=phases['reference'], candidate_phase=phases['native'])}
            fixed = result['balance']['fixed_neutral_time']
            magnitude = fixed['magnitude_comparison']
            d220.append({'drive_percent':row['controls']['Drive'],
                'reference_h1_gain_db': [x['channel0_h1_gain_db'] for x in magnitude['reference']['windows']],
                'native_h1_gain_db': [x['channel0_h1_gain_db'] for x in magnitude['candidate']['windows']],
                'rms_level_delta_db_left': [x['rms_gain_delta_db_per_channel'][0] for x in magnitude['windows']],
                'reference_h2_dbc': [x['channel0_h2_h8_dbc'][0] for x in magnitude['reference']['windows']],
                'native_h2_dbc': [x['channel0_h2_h8_dbc'][0] for x in magnitude['candidate']['windows']],
                'reference_h3_dbc': [x['channel0_h2_h8_dbc'][1] for x in magnitude['reference']['windows']],
                'native_h3_dbc': [x['channel0_h2_h8_dbc'][1] for x in magnitude['candidate']['windows']],
                'reference_h1_slopes': [x['channel0_h1_output_per_input_slope'] for x in magnitude['reference']['intervals']],
                'native_h1_slopes': [x['channel0_h1_output_per_input_slope'] for x in magnitude['candidate']['intervals']],
                'union_h2_h8_counts': [x['union_prominent_count'] for x in magnitude['windows']],
                'prominent_absolute_level_rms_delta_db': [x['prominent_absolute_level_rms_delta_db'] for x in magnitude['windows']],
                'phase': [x['phase'] for x in fixed['windows']],
                'reference_even_minus_odd_db': [x['reference_balance']['raw_even_minus_odd_db'] for x in fixed['windows']],
                'native_even_minus_odd_db': [x['candidate_balance']['raw_even_minus_odd_db'] for x in fixed['windows']]})
        rows.append(result)
    if len(rows) != 26 or len(d220) != 7 or phase_reads != 14:
        raise ValueError('Unexpected Drive scope; natural baseline anchors are0/50/100 only')
    summary = []
    for row in rows:
        if row['profile'] == 'D220':
            continue
        view = row['feature_comparison']['fixed_neutral_time']
        window = view['windows'][0]
        natural = view.get('natural_pitch_comparison')
        summary.append({'id':row['id'],
            'rms_level_delta_db_per_channel':window['rms_level_delta_db_per_channel'],
            'shape_only_rms_error_db':window['shape_only_rms_error_db'],
            'absolute_band_rms_error_db':window['absolute_band_rms_error_db'],
            'natural_pitch_diagnostic':{k:v for k,v in natural.items() if k!='frames'} if natural else None})
    phase_summary = {str(n): [{'drive_percent':row['drive_percent'], 'input_peak_dbfs':level,
                    'candidate_minus_reference_degrees':window[n-2]['qualified_descriptive_delta_degrees']}
                    for row in d220 for level,window in zip((-30,-18,-6),row['phase'])
                    if window[n-2]['jointly_prominent']] for n in (2,3)}
    result = {'schema':'voxshift-p100-agent031-drive-baseline-v1',
        'status':'measured_baseline_interpretation_no_candidate_changes',
        'baseline_report_sha256':REPORT_SHA,
        'baseline_status':baseline['status'],
        'baseline_completed_audio_outputs':338,
        'adopted_protocol_sha256':sha256(policy_path),
        'helper_sha256':sha256(ROOT/'comparison/parameter100_harmonic_balance.py'),
        'reproducer_sha256':sha256(Path(__file__)),
        'scope':{'H125_settings':7,'D220_settings':7,
                 'natural_anonymous_profiles':['D001','D002','D003','D004'],
                 'natural_drive_settings':[0,50,100],
                 'comparison_rows':26,'existing_measurement_json_verified_reads':measurements_read,
                 'D220_WAV_verified_single_reads_for_new_phase':phase_reads,
                 'new_hosts':0,'new_renders':0,'heldout_reads':0,'source_changes':[]},
        'neutral_delays_samples':{side:baseline['calibrations'][side]['neutral']['impulse_peak_delay_samples_per_channel']
                                  for side in ('reference','native')},
        'harmonic_floors':copy.deepcopy(policy['analysis']['drive_harmonics']),
        'D220_summary':d220,'jointly_prominent_phase_summary':phase_summary,
        'H125_and_natural_summary':summary,'rows':rows,
        'findings':[
          'Neutral baseline differs: native D220 H1 gain is0dB; reference is about-2.71dB at all three levels. Keep this separate from Drive-induced behavior.',
          'At Drive100 native raw RMS exceeds reference by1.36/4.64/7.24dB across-30/-18/-6dBFS inputs; a fixed output pad cannot remove the level-dependent gap.',
          'At Drive100 high input, native H2 is about-41.3dBc versus reference-22.2dBc, while low-input H2 is close (-24.6vs-24.8dBc). Constant asymmetry scaling alone cannot match this level dependence.',
          'Reference high-level compression is substantially stronger: Drive100 H1 output/input slope over-18to-6dBFS is approximately-0.005 versus native0.185.',
          'At Drive50 and input-30dBFS, native H3 is about-29.9dBc versus reference-88.8dBc: excessive low-level odd distortion is also present, not only missing high-level even energy.',
          'Jointly prominent H2 relative phases differ by160.7to177.8degrees in five settings/windows, while jointly prominent H3 differences are approximately-1.1to-5.8degrees. This supports an even-harmonic orientation hypothesis, not exact shaper identification.',
          'Natural anchors exist only at Drive0/50/100. Drive100 native-minus-reference RMS differences are about5.5to6.9dB; all four anonymous development inputs remain represented.',
          'H125 spectral shape errors do not move monotonically with Drive and include neutral engine coloration; they cannot alone identify a saturation algorithm.'],
        'minimal_own_source_improvement_priority':[
          'Measure/propose a separately identified neutral wet gain correction; do not hide the existing roughly2.7dB neutral offset inside Drive scoring.',
          'Test the minimal OWN rational-shaper bias sign reversal (+0.12*amount to-0.12*amount) as a discrete candidate, not a fitted output phase: for a sine it reverses even-harmonic orientation while retaining odd harmonics. Measured H2 phases motivate the candidate; it does not solve magnitude or compression gaps.',
          'Prioritize the OWN saturate transfer/pre-gain/amount blend and high-level compression law using fixed neutral engine context; require improvement across all three D220 levels rather than merely reducing output gain.',
          'Preserve low-level even-harmonic agreement while reducing excessive low-level odd harmonics and restoring high-level even energy; consider a minimal own-source shaper family with explicit level-dependent curvature/asymmetry only after the Drive agents select candidates.',
          'Do not add output phase/delay/polarity fitting to imitate reference; distinguish a discrete own-source bias hypothesis from output fitting, and retain rectangular phase/Hann magnitude semantics.',
          'Recheck selected candidate on all seven Drive values, H125 and all four natural anchors through the existing framework; no sonic identity claim without separate listening evidence.'],
        'limitations':[
          'Hann magnitude and rectangular complex phase have different leakage/nonstationarity behavior.',
          'Union magnitude masks preserve unilateral energy; phase only qualifies jointly prominent H1/Hn in both processors. All weak phases remain in rows.',
          'No strong-partial/first-YIN-minimum adjudication, fitted gain/delay/polarity/frequency, control remapping or bit-exact criterion.',
          'Natural D002 remains the quiet/onset stress input; no replacement/activity selection or extra natural captures.',
          'No source changes/candidate captures/listening/native host validation were performed by this analysis.']}
    destination=ROOT/'evidence/parameter-100/agent031-drive-baseline.json'
    write_json(destination,result)
    print(json.dumps({'report':str(destination),'sha256':sha256(destination),'scope':result['scope'],
                      'D220_summary':d220,'H125_and_natural_summary':summary},indent=2))


if __name__=='__main__':
    main()
