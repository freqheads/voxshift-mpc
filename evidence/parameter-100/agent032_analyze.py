"""Bounded read-only C033 validation; use the pinned P100 Python interpreter.

No hosts, renders, fitting, heldout inputs, production or shared DSP changes.
Public output is anonymous scalar evidence; full observations/identities stay
under the retained private candidate run. Existing reports are never changed.
"""
import argparse
import json
import math
from pathlib import Path
import sys

from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import harmonic_levels
from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from parameter100 import checked_file
from parameter100_features import compare_features
from parameter100_harmonic_balance import compare_d220_balance, measure_d220_relative_phase

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
C033 = Path('/private/tmp/voxshift-p100-runs/C033-drive-001/report.json')
C033_SHA = '0d0e47cf8510b4676b49c8819d00862eda090b4d52d01a4fe7729f781204e1f1'
POLICY_SHA = '95d86518bbdca850c1052a7377c7659c2483f7195097e2278c45fb65654fc956'
PRIVATE = C033.parent / 'agent032-full-analysis.json'


def load(record):
    return json.loads(checked_file(record).read_text())


def record(path, digest):
    return {'path': str(path), 'sha256': digest}


def delta_db(a, b):
    return 20 * math.log10(b / a) if a > 0 and b > 0 else None


def compact_feature(value):
    natural = value.get('natural_pitch_comparison')
    return {'windows':[[*x['rms_level_delta_db_per_channel'],x['absolute_band_rms_error_db'],
                       x['shape_only_rms_error_db'],x['shape_only_profiled_level_offset_db'],
                       x['active_band_channel_cells'],x['candidate_only_active_band_channel_cells'],
                       x['first_YIN_frequency_delta_cents']] for x in value['windows']],
            'natural_pitch':None if natural is None else [natural[k] for k in (
                'jointly_selected_period_count','total_frame_count','first_minimum_median_absolute_cents',
                'first_minimum_p95_absolute_cents')]}


def rounded(value):
    if isinstance(value, float):
        return float(format(value, '.9g'))
    if isinstance(value, list):
        return [rounded(x) for x in value]
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return value


def higher_d220(audio, measurements, policy):
    """P100 diagnostic only: same existing Hann H1..H8, extended through H32."""
    floors = policy['analysis']['drive_harmonics']
    absolute, relative = floors['active_absolute_floor_dbfs'], floors['active_relative_floor_dbc']
    rows = []
    for existing in measurements['windows']:
        start, stop = existing['observed_frames']
        levels = harmonic_levels(audio, 220, 48000, start_frame=start,
                                 stop_frame=stop, max_harmonics=32, channel=0)
        if len(levels) != 32 or levels[:8] != existing['drive_harmonic_levels_dbfs']:
            raise ValueError('H1..H8 must exactly reproduce retained core observations')
        dbc = [x - levels[0] for x in levels]
        prominent = [bool(levels[0] >= absolute and x >= absolute and ratio >= relative)
                     for x, ratio in zip(levels, dbc)]
        # The floor remains in raw sums, including inconclusive weak groups.
        energy = sum(10 ** (x / 10) / 2 for x in levels[8:])
        rows.append({'source_time_frames': existing['source_time_frames'],
            'observed_frames': existing['observed_frames'],
            'channel0_h1_h32_dbfs': levels, 'channel0_h1_h32_dbc': dbc,
            'channel0_h1_h32_prominent': prominent,
            'raw_h9_h32_mean_square': energy,
            'raw_h9_h32_energy_dbc': 10 * math.log10(energy / (10 ** (levels[0] / 10) / 2)),
            'prominent_h9_h32': [n for n in range(9, 33) if prominent[n - 1]],
            'h9_h32_status': 'descriptive_prominent_higher_harmonics' if any(prominent[8:])
                              else 'inconclusive_all_higher_harmonics_below_floors'})
    return rows


def higher_pair(a, b):
    result = []
    for left, right in zip(a, b):
        union = [n for n in range(9, 33) if left['channel0_h1_h32_prominent'][n-1]
                 or right['channel0_h1_h32_prominent'][n-1]]
        result.append({'reference_prominent': left['prominent_h9_h32'],
            'candidate_prominent': right['prominent_h9_h32'], 'union_prominent': union,
            'candidate_only_prominent': [n for n in union if not left['channel0_h1_h32_prominent'][n-1]],
            'reference_only_prominent': [n for n in union if not right['channel0_h1_h32_prominent'][n-1]],
            'raw_h9_h32_energy_delta_db': 10 * math.log10(right['raw_h9_h32_mean_square'] / left['raw_h9_h32_mean_square']),
            'all_h9_h32_absolute_level_delta_db': [b-a for a,b in zip(left['channel0_h1_h32_dbfs'][8:],right['channel0_h1_h32_dbfs'][8:])],
            'all_h9_h32_ratio_delta_db': [b-a for a,b in zip(left['channel0_h1_h32_dbc'][8:],right['channel0_h1_h32_dbc'][8:])]})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'evidence/parameter-100/agent032-c033-validation.json')
    args = parser.parse_args()
    baseline = load(record(BASE, BASE_SHA))
    candidate = load(record(C033, C033_SHA))
    policy_path = ROOT/'evidence/parameter-100/protocol-v2.json'
    policy = load(record(policy_path, POLICY_SHA))
    if (baseline['status'] != 'complete_measured_baseline' or baseline['completed_audio_outputs'] != 338
            or candidate['status'] != 'complete_measured_candidate'
            or candidate['completed_audio_outputs'] != 44 or candidate['unavailable_states'] != 0
            or len(candidate['rows']) != 40 or not candidate['retain_audio']):
        raise ValueError('Expected root-verified complete retained baseline/C033')
    captured = {x['id']: load(x['result']) for x in candidate['rows']}
    if any(x['status'] != 'captured' or not x['audio_retained'] for x in captured.values()):
        raise ValueError('All C033 outputs must remain captured and retained')
    sentinel, private_sentinel = [], []
    # Exact raw WAV equality is an own-native Drive0 functional sentinel only.
    # In particular bypass-audible is not covered: its physical Drive is25.
    pairs = [(key,x['capture'],baseline['captures']['native'][key]) for key,x in captured.items()
             if x['controls']['Drive'] == 0]
    pairs += [('calibration/'+key,value,baseline['calibrations']['native'][key])
              for key,value in candidate['calibrations'].items() if value['controls']['Drive'] == 0]
    for key, new, old in pairs:
        if new['controls'] != old['controls'] or new['profile'] != old['profile']:
            raise ValueError('Sentinel controls/profile mismatch')
        old_path, new_path = checked_file(old['output']), checked_file(new['output'])
        equal = old_path.read_bytes() == new_path.read_bytes()
        if not equal:
            raise ValueError('C033 Drive0 functional sentinel changed')
        sentinel.append({'kind': 'calibration' if key.startswith('calibration/') else 'sonic_or_silence',
                         'profile': new['profile'], 'controls': new['controls'], 'raw_wav_equal': equal})
        private_sentinel.append({'id': key, 'baseline': old['output'], 'C033': new['output']})
    private_rows, d220_summary, material_summary, compression = [], [], [], []
    phase_summary = []
    for row in baseline['rows']:
        if row['family'] != 'Drive':
            continue
        actual = captured[row['native_id']]
        if actual['controls'] != row['controls'] or actual['profile'] != row['profile']:
            raise ValueError('Actual C033 matching controls/profile required')
        captures = {'LAB':baseline['captures']['reference'][row['reference_id']],
                    'baseline':baseline['captures']['native'][row['native_id']], 'C033':actual['capture']}
        measurements = {key:load(value['measurement']) for key,value in captures.items()}
        if actual['measurements'] != measurements['C033']:
            raise ValueError('Candidate embedded features differ from retained measurement')
        for value in captures.values():
            if value['controls'] != row['controls']:
                raise ValueError('Matched physical controls required')
        comparisons = {name:{view:compare_features(measurements[left][view],measurements[right][view],policy)
                        for view in ('raw','fixed_neutral_time')}
                       for name,left,right in [('baseline_vs_LAB','LAB','baseline'),
                                               ('C033_vs_LAB','LAB','C033'),
                                               ('C033_vs_baseline','baseline','C033')]}
        if comparisons['baseline_vs_LAB'] != row['feature_comparison']:
            raise ValueError('Reused baseline features do not reproduce stored comparison')
        matching=[x for x in actual['reference_comparisons'] if x['reference_id']==row['reference_id']]
        if len(matching)!=1 or matching[0]['features'] != comparisons['C033_vs_LAB']:
            raise ValueError('C033 features do not reproduce stored comparison')
        item={'id':row['id'],'controls':row['controls'],'captures':captures,
              'measurements':measurements,'feature_comparisons':comparisons}
        full={key:value['raw']['full'] for key,value in measurements.items()}
        if row['profile']=='D220':
            phase, higher = {}, {}
            for key,value in captures.items():
                path=checked_file(value['output'])
                audio=read_float32_stereo(path,48000)
                delay=measurements[key]['fixed_neutral_time']['measured_neutral_delay_added_frames']
                phase[key]=measure_d220_relative_phase(audio,policy,neutral_delay=delay)
                higher[key]={view:higher_d220(audio,measurements[key][view],policy)
                             for view in ('raw','fixed_neutral_time')}
                checked_file(value['output'])
            balance={name:{view:compare_d220_balance(measurements[left][view],measurements[right][view],policy,
                    **({'reference_phase':phase[left],'candidate_phase':phase[right]} if view=='fixed_neutral_time' else {}))
                    for view in ('raw','fixed_neutral_time')}
                    for name,left,right in [('baseline_vs_LAB','LAB','baseline'),('C033_vs_LAB','LAB','C033'),
                                            ('C033_vs_baseline','baseline','C033')]}
            higher_comparisons={name:{view:higher_pair(higher[left][view],higher[right][view])
                                  for view in ('raw','fixed_neutral_time')}
                    for name,left,right in [('baseline_vs_LAB','LAB','baseline'),('C033_vs_LAB','LAB','C033'),
                                            ('C033_vs_baseline','baseline','C033')]}
            item.update(balance=balance,higher_harmonics=higher,higher_comparisons=higher_comparisons)
            fixed=balance['C033_vs_LAB']['fixed_neutral_time']
            before=balance['baseline_vs_LAB']['fixed_neutral_time']
            native_change=balance['C033_vs_baseline']['fixed_neutral_time']
            for i,level in enumerate(policy['profiles']['D220']['plateau_peak_dbfs']):
                values={'LAB':fixed['magnitude_comparison']['reference']['windows'][i],
                        'baseline':before['magnitude_comparison']['candidate']['windows'][i],
                        'C033':fixed['magnitude_comparison']['candidate']['windows'][i]}
                current={'drive_percent':row['controls']['Drive'],'input_peak_dbfs':level,
                         'H1_gain_db':{k:v['channel0_h1_gain_db'] for k,v in values.items()},
                         'RMS_gain_db_per_channel':{k:v['rms_gain_db_per_channel'] for k,v in values.items()},
                         'H1_H8_dbfs':{k:v['channel0_harmonic_levels_dbfs'] for k,v in values.items()},
                         'H2_H8_prominent':{k:v['channel0_h2_h8_prominent'] for k,v in values.items()},
                         'H2_H8_union_prominent':{k:[h['harmonic'] for h in v['fixed_neutral_time']['magnitude_comparison']['windows'][i]['harmonics'] if h['union_prominent']]
                                                 for k,v in balance.items()},
                         'relative_phase_H2_H3_degrees':{k:phase[k]['windows'][i]['raw_relative_phase_h2_h3_degrees'] for k in phase},
                         'phase_deltas_H2_H3':{k:{'raw':[p['raw_delta_degrees'] for p in v['fixed_neutral_time']['windows'][i]['phase']],
                              'joint':[p['jointly_prominent'] for p in v['fixed_neutral_time']['windows'][i]['phase']]}
                              for k,v in balance.items()},
                         'H9_H32_energy_dbc':{k:v['fixed_neutral_time'][i]['raw_h9_h32_energy_dbc'] for k,v in higher.items()},
                         'H9_H32_mean_square':{k:v['fixed_neutral_time'][i]['raw_h9_h32_mean_square'] for k,v in higher.items()},
                         'H9_H32_prominent':{k:v['fixed_neutral_time'][i]['prominent_h9_h32'] for k,v in higher.items()},
                         'H9_H32_union':{k:v['fixed_neutral_time'][i]['union_prominent'] for k,v in higher_comparisons.items()},
                         'H9_H32_unilateral':{k:{j:v['fixed_neutral_time'][i][j] for j in ('candidate_only_prominent','reference_only_prominent')}
                                            for k,v in higher_comparisons.items()},
                         'C033_minus_baseline_H1_H8_db': [b-a for a,b in zip(values['baseline']['channel0_harmonic_levels_dbfs'],values['C033']['channel0_harmonic_levels_dbfs'])],
                         'existing_band_errors':{k:compact_feature(v['fixed_neutral_time'])['windows'][i] for k,v in comparisons.items()}}
                d220_summary.append(current)
                for n in (2,3):
                    old=before['windows'][i]['phase'][n-2]
                    new=fixed['windows'][i]['phase'][n-2]
                    if old['jointly_prominent'] and new['jointly_prominent']:
                        phase_summary.append({'drive_percent':row['controls']['Drive'],'input_peak_dbfs':level,'harmonic':n,
                            'baseline_minus_LAB_degrees':old['raw_delta_degrees'],'C033_minus_LAB_degrees':new['raw_delta_degrees'],
                            'absolute_phase_error_reduction_degrees':abs(old['raw_delta_degrees'])-abs(new['raw_delta_degrees'])})
            compression.append({'drive_percent':row['controls']['Drive'],
                'input_peak_intervals_dbfs':[v['input_peak_levels_dbfs'] for v in fixed['magnitude_comparison']['reference']['intervals']],
                'H1_slopes':{key:[v['channel0_h1_output_per_input_slope'] for v in source['intervals']]
                    for key,source in [('LAB',fixed['magnitude_comparison']['reference']),('baseline',before['magnitude_comparison']['candidate']),('C033',fixed['magnitude_comparison']['candidate'])]},
                'RMS_slopes_per_channel':{key:[v['rms_output_per_input_slope_per_channel'] for v in source['intervals']]
                    for key,source in [('LAB',fixed['magnitude_comparison']['reference']),('baseline',before['magnitude_comparison']['candidate']),('C033',fixed['magnitude_comparison']['candidate'])]}})
        else:
            material_summary.append({'profile':row['profile'],'drive_percent':row['controls']['Drive'],
                'whole_record':{k:{field:v[field] for field in ('rms_per_channel','peak_per_channel','dc_per_channel')}
                                for k,v in full.items()},
                'whole_record_RMS_delta_db_per_channel':{name:[delta_db(full[left]['rms_per_channel'][ch],full[right]['rms_per_channel'][ch]) for ch in range(2)]
                    for name,left,right in [('baseline_vs_LAB','LAB','baseline'),('C033_vs_LAB','LAB','C033'),('C033_vs_baseline','baseline','C033')]},
                'features':{k:{view:compact_feature(vv) for view,vv in v.items()} for k,v in comparisons.items()}})
        private_rows.append(item)
    if len(private_rows)!=26 or len(d220_summary)!=21 or len(material_summary)!=19:
        raise ValueError('All7 Drive settings/3D220 levels/4natural anchors required')
    processors=['LAB','baseline','C033']
    comparison_order=['baseline_vs_LAB','C033_vs_LAB','C033_vs_baseline']
    for value in d220_summary:
        for key in ('H1_gain_db','RMS_gain_db_per_channel','H1_H8_dbfs','H2_H8_prominent',
                    'relative_phase_H2_H3_degrees','H9_H32_energy_dbc','H9_H32_mean_square','H9_H32_prominent'):
            value[key]=[value[key][name] for name in processors]
        for key in ('H2_H8_union_prominent','H9_H32_union','existing_band_errors'):
            value[key]=[value[key][name] for name in comparison_order]
        value['phase_deltas_H2_H3']=[[value['phase_deltas_H2_H3'][name][field] for field in ('raw','joint')]
                                     for name in comparison_order]
        value['H9_H32_unilateral']=[[value['H9_H32_unilateral'][name][field] for field in
                                    ('candidate_only_prominent','reference_only_prominent')] for name in comparison_order]
    d220_columns=list(d220_summary[0])
    for value in material_summary:
        value['whole_record']=[[value['whole_record'][name][field] for field in
                                ('rms_per_channel','peak_per_channel','dc_per_channel')] for name in processors]
    public={'schema':'voxshift-p100-agent032-C033-actual-validation-v1',
        'status':'measured_discrete_even_harmonic_orientation_improvement_no_sonic_identity_verdict',
        'baseline_report_sha256':BASE_SHA,'C033_report_sha256':C033_SHA,
        'reproducer_sha256':sha256(Path(__file__)),
        'scope':{'baseline_audio_outputs':338,'C033_audio_outputs':44,'C033_logical_rows':40,'C033_unavailable_states':0,
            'Drive_comparisons':26,'D220_settings':7,'D220_levels_per_setting':3,'D220_verified_WAV_reads':21,
            'H125_settings':7,'natural_profiles':['D001','D002','D003','D004'],'natural_Drive_settings':[0,50,100],
            'new_hosts':0,'new_renders':0,'heldout_reads':0,'source_or_runtime_changes':0},
        'measurement_policy':{'sample_rate':48000,'block_size':128,'harmonic_channel':0,
            'harmonic_floors':policy['analysis']['drive_harmonics'],'new_diagnostic_harmonics':list(range(9,33)),
            'higher_harmonics':'DSP Lab harmonic_levels; same Hann windows; H1..H8 reproduced exactly; -240dBFS raw projection floor retained',
            'phase':'Existing DSP Lab rectangular harmonic_components helper; harmonic-relative phase; both-processor magnitude qualification; no phase pass budget',
            'neutral_delay_frames':{k:v['neutral']['impulse_peak_delay_samples_per_channel'] for k,v in baseline['calibrations'].items()},
            'C033_neutral_delay_frames':candidate['calibrations']['neutral']['impulse_peak_delay_samples_per_channel'],
            'no_fits':'No gain/delay/polarity/phase/frequency fit or per-state normalization',
            'nonharmonic_scope':'Existing raw/fixed channelwise bands and RMS plus full-record levels remain retained; harmonic projections do not partition nonharmonic energy, identify THD+N or measure energy above H32/7040Hz.'},
        'Drive0_own_native_sentinels':sentinel,
        'Drive0_equality_scope':'Raw WAV bytes only, C033 versus frozen OWN native at actual physical Drive0. No LAB bitidentity requirement; no Drive>0 equality demand.',
        'compact_legends':{'D220_columns':d220_columns,
            'processor_order':processors,'comparison_order':comparison_order,
            'D220_processor_fields':['H1_gain_db','RMS_gain_db_per_channel','H1_H8_dbfs','H2_H8_prominent',
                'relative_phase_H2_H3_degrees','H9_H32_energy_dbc','H9_H32_mean_square','H9_H32_prominent'],
            'D220_comparison_fields':['H2_H8_union_prominent','phase_deltas_H2_H3','H9_H32_union','H9_H32_unilateral','existing_band_errors'],
            'whole_record_material':'processor_order; each contains stereo RMS,peak,DC arrays',
            'phase_pair':['raw_H2_H3_delta_degrees','joint_H2_H3_prominence_flags'],
            'unilateral_pair':['candidate_only','reference_only'],
            'feature_windows':['RMS_delta_L_db','RMS_delta_R_db','absolute_band_RMS_error_db',
            'shape_only_RMS_error_db','shape_profiled_offset_db','union_active_band_channel_cells',
            'candidate_only_active_band_channel_cells','first_YIN_delta_cents_unadjudicated'],
            'natural_pitch':['joint_selected_period_count','total_frames','first_minimum_median_absolute_cents_unadjudicated',
                             'first_minimum_p95_absolute_cents_unadjudicated'],
            'phase_deltas':'raw wrapped H2/H3 degrees; joint true qualifies description only; no phase pass budget'},
        'D220_all_levels':[[value[key] for key in d220_columns] for value in d220_summary],
        'jointly_prominent_phase_change':phase_summary,
        'compression_all_settings':compression,'H125_and_all_natural_anchors':material_summary,
        'full_observations_local':str(PRIVATE),
        'retention':'Full raw/fixed core observations, H1..H32 curves, weak phase/components, all union/unilateral masks and retained output identities stay local. Natural per-frame alternatives remain retained; quiet D002 is included.',
        'selection_authority':'Measured recommendation to coordinator only; no promotion or listening/sonic-identity verdict.'}
    write_json(PRIVATE,{'schema':public['schema'],'private':True,'baseline_report':record(BASE,BASE_SHA),
        'C033_report':record(C033,C033_SHA),'sentinels':private_sentinel,'rows':private_rows})
    # Compact, rounded public scalars; full precision is retained locally.
    args.output.write_text(json.dumps(rounded(public),separators=(',',':'),allow_nan=False)+'\n')
    if args.output.stat().st_size>=100000:
        raise ValueError('Compact public evidence must remain under100KB')
    print(json.dumps({'output':str(args.output),'bytes':args.output.stat().st_size,
        'private_full_observations':str(PRIVATE),'sentinel_count':len(sentinel),
        'phase_summary':phase_summary},indent=2))


if __name__=='__main__':
    main()
