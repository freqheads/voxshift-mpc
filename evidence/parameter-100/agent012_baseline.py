"""Read only the root-verified complete baseline's synthetic Pitch/Formant rows."""
import collections
import json
import math
from pathlib import Path
import sys

from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100_pitch_family import measure_pitch_family, compare_pitch_families
from agent012_reproduce import scalar_grid

BASELINE = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASELINE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'


def checked_record(record):
    path = Path(record['path'])
    if sha256(path) != record['sha256']:
        raise ValueError('Supplied verified record hash mismatch')
    return path


def main():
    source_files = ('comparison/parameter100_pitch_family.py',
                    'evidence/parameter-100/agent012_baseline.py',
                    'evidence/parameter-100/agent012_reproduce.py',
                    'tests/test_parameter100_pitch_family.py',
                    'comparison/parameter100_features.py',
                    'evidence/parameter-100/protocol-v2.json')
    source_before = {str(p):sha256(ROOT/p) for p in source_files}
    if sha256(BASELINE) != BASELINE_SHA:
        raise ValueError('Root-verified complete baseline report changed')
    baseline = json.loads(BASELINE.read_text())
    if baseline['status'] != 'complete_measured_baseline' or baseline['completed_audio_outputs'] != 338:
        raise ValueError('Complete root-verified baseline required')
    policy = json.loads((ROOT / 'evidence/parameter-100/protocol-v2.json').read_text())
    rate = policy['sample_rate']
    source = policy['analysis']['H_source_time_frames']
    selected = [row for row in baseline['rows'] if row['profile'] in ('H125','H250')
                and row['family'] in ('Pitch','Formant')]
    cache, comparisons, public_rows = {}, [], []
    for index, row in enumerate(selected):
        f0 = {'H125':125., 'H250':250.}[row['profile']]
        intended = f0 * 2 ** (row['controls']['Pitch'] / 12)
        measured = {}
        for processor, id_key in (('reference','reference_id'),('native','native_id')):
            key = (processor,row[id_key])
            if key not in cache:
                capture = baseline['captures'][processor][row[id_key]]
                if (capture['status'] != 'captured' or not capture['audio_retained']
                        or not capture['independent_second_read_and_feature_recomputation']
                        or capture['profile'] != row['profile'] or capture['controls'] != row['controls']):
                    raise ValueError('Matching verified retained capture required')
                output_path = checked_record(capture['output'])
                measure_path = checked_record(capture['measurement'])
                existing = json.loads(measure_path.read_text())['fixed_neutral_time']
                delay = baseline['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
                window = existing['windows'][0]
                if (window['source_time_frames'] != source
                        or window['observed_frames'] != [n + delay for n in source]
                        or existing['measured_neutral_delay_added_frames'] != delay
                        or existing['full']['sample_rate'] != rate):
                    raise ValueError('Fixed independently measured neutral-time window required')
                audio = read_float32_stereo(output_path, rate)
                if len(audio) != existing['full']['frames']:
                    raise ValueError('Complete audio length mismatch')
                observed = measure_pitch_family(audio,rate,pitch_observation=window['pitch'],
                                                start_frame=window['observed_frames'][0],
                                                stop_frame=window['observed_frames'][1],
                                                intended_frequency_hz=intended)
                cache[key] = observed
            measured[processor] = cache[key]
        compared = compare_pitch_families(measured['reference'],measured['native'])
        comparisons.append({'id':row['id'],'family':row['family'],'controls':row['controls'],
                            'reference_id':row['reference_id'],'native_id':row['native_id'],
                            'comparison':compared})
        summary = {'id':row['id'],'family':row['family'],'profile':row['profile'],
                   'controls':row['controls'],'reference_id':row['reference_id'],
                   'native_id':row['native_id'],'intended_frequency_hz':intended,
                   'candidate_minus_reference_cents':compared['candidate_minus_reference_cents']}
        for processor, observed in measured.items():
            frequency = observed['adjudicated_fundamental_hz']
            grids = []
            for grid in observed['all_yin_candidate_grids']:
                grids.append({**scalar_grid(grid), 'spectral_grid_residuals':grid['spectral_grid_residuals']})
            summary[processor] = {
                'status':observed['status'],'adjudicated_fundamental_hz':frequency,
                'resolved_frequency_minus_intended_cents':1200*math.log2(frequency/intended) if frequency else None,
                'observed_frames':observed['observed_frames'],
                'yin_first_frequency_hz':observed['yin_observation']['frequency_hz'],
                'all_yin_candidates':observed['yin_observation']['candidates'],
                'all_candidate_grid_summary':grids,
                'intended_grid_witness':scalar_grid(observed['intended_grid_witness'])}
        public_rows.append(summary)
        print(json.dumps({'done':index+1,'total':len(selected),'id':row['id'],
                          'native_status':summary['native']['status'],
                          'native_hz':summary['native']['adjudicated_fundamental_hz'],
                          'reference_status':summary['reference']['status'],
                          'reference_hz':summary['reference']['adjudicated_fundamental_hz']}),flush=True)
    full_path = Path('/private/tmp/voxshift-agent012-baseline-pitch-family-full.json')
    write_json(full_path,{'baseline_report_sha256':BASELINE_SHA,'comparisons':comparisons})
    source_after = {str(p):sha256(ROOT/p) for p in source_files}
    if source_before != source_after:
        raise ValueError('Analysis source/policy changed during measurement')
    result = {'schema':'voxshift-p100-agent012-baseline-pitch-family-v1',
              'status':'complete_verified_baseline_stationary_pitch_formant_diagnostics',
              'baseline_report_sha256':BASELINE_SHA,
              'root_verified_baseline_output_count':338,
              'scope':'All nine isolated Pitch and Formant values on H125/H250; no natural inputs, new hosting, target-aware selection, source changes or listening verdict.',
              'logical_rows':len(public_rows),'unique_retained_audio_reads':len(cache),
              'output_and_existing_measurement_hashes_rechecked':2*len(cache),
              'all_fixed_source_time_frames':source,
              'neutral_delay_frames':{p:baseline['calibrations'][p]['neutral']['impulse_peak_delay_samples_per_channel'][0]
                                      for p in ('native','reference')},
              'python':sys.executable,'dsp_lab':toolchain(),
              'source_sha256':source_after,'source_policy_unchanged_before_after':True,
              'policy':next(iter(cache.values()))['policy'],
              'status_counts':{p:dict(collections.Counter(row[p]['status'] for row in public_rows))
                               for p in ('native','reference')},
              'rows':public_rows,
              'limits':'Prospective generated-calibrated diagnostic floors and twelve retained peaks only. Missing/weak H1, multiple families, off-grid or sparse evidence remain unresolved; no desired grid is substituted. Native/reference feature fidelity and intended behavior remain separate claims.'}
    write_json(ROOT/'evidence/parameter-100/agent012-baseline-pitch-family.json',result)
    secondary_c006(rate, source, source_after)


def secondary_c006(rate, source, source_hashes):
    report_path = ROOT/'evidence/parameter-100/agent016-observation-report.json'
    report_sha = sha256(report_path)
    report = json.loads(report_path.read_text())
    if (report['status'] != 'complete' or report['completed_pairs'] != 45
            or not report['all_export_query_pairs_byte_equal']):
        raise ValueError('Completed authorized own-source observer study required')
    selected = [r for r in report['rows'] if r['case']['input_hz'] in (125,250)
                and ((r['case']['controls']['Pitch']==-12 and r['case']['controls']['Formant']==0)
                     or (r['case']['controls']['Pitch']==0 and r['case']['controls']['Formant']==12))]
    rows, full = [], []
    for row in selected:
        pair = json.loads(checked_record(row['result']).read_text())
        feature = json.loads(checked_record(pair['features']).read_text())
        output = next(record for record in pair['outputs'] if record['kind']=='query')
        audio = read_float32_stereo(checked_record(output['audio']),rate)
        delay = feature['declared_delay_added_frames']
        if (feature['source_time_window'] != source
                or feature['observed_window'] != [n+delay for n in source]
                or pair['reported_delay_samples'] != delay or len(audio) != feature['full']['frames']
                or not output['wav_independently_reread_exact']):
            raise ValueError('Matching complete secondary observer audio/window required')
        observed = measure_pitch_family(audio,rate,pitch_observation=feature['pitch_observation'],
                                        start_frame=feature['observed_window'][0],
                                        stop_frame=feature['observed_window'][1],
                                        intended_frequency_hz=feature['expected_pitch_hz'])
        rows.append({'id':row['case']['id'],'input_hz':row['case']['input_hz'],
                     'controls':row['case']['controls'],'status':observed['status'],
                     'adjudicated_fundamental_hz':observed['adjudicated_fundamental_hz'],
                     'intended_frequency_hz':feature['expected_pitch_hz'],
                     'observed_frames':feature['observed_window'],
                     'all_yin_candidates':observed['yin_observation']['candidates'],
                     'all_candidate_grid_summary':[{**scalar_grid(grid),'spectral_grid_residuals':grid['spectral_grid_residuals']}
                                                   for grid in observed['all_yin_candidate_grids']],
                     'intended_grid_witness':scalar_grid(observed['intended_grid_witness'])})
        full.append({'id':row['case']['id'],'observation':observed})
    if (sha256(report_path) != report_sha
            or source_hashes != {p:sha256(ROOT/p) for p in source_hashes}):
        raise ValueError('Secondary analysis source/provenance changed')
    write_json(Path('/private/tmp/voxshift-agent012-c006-pitch-family-full.json'),{'rows':full})
    write_json(ROOT/'evidence/parameter-100/agent012-c006-secondary-pitch-family.json',{
        'schema':'voxshift-p100-agent012-secondary-c006-pitch-family-v1',
        'status':'complete_existing_authorized_own_source_observer_audio_diagnostic',
        'parent_observer_report_sha256':report_sha,'source_sha256':source_hashes,
        'unique_retained_audio_reads':len(rows),'output_pair_feature_hashes_rechecked':3*len(rows),
        'timing':'Existing observer declared constant-delay source window; distinct from baseline independently measured neutral-delay calibration.',
        'new_host_loads':0,'new_audio_renders':0,'binary_reads':0,'rows':rows,
        'limits':'Separate C006-r2 own-source implementation, not the baseline candidate. No reference audio or scoring; all unresolved cases retained; intended-grid witness never selects the observed family.'})


if __name__ == '__main__':
    main()
