"""Audit retained P100 Link states; no hosting, tuning or private input reads."""
import collections
import json
import math
from pathlib import Path
import sys

from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, toolchain, write_json
import dsp_lab.metrics
import dsp_lab.pitch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from candidate_host import control_actions
from parameter100_features import compare_features, shape_fit
from parameter100_pitch_family import measure_pitch_family, compare_pitch_families
from run import reference_controls

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001/report.json')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
OUT = ROOT / 'evidence/parameter-100/agent059-link-order.json'


def pitch_comparison(left, right):
    # Full observations live once in rows; preserve only comparison scalars here.
    return {k: v for k, v in compare_pitch_families(left, right).items()
            if k not in ('reference', 'candidate')}


def main():
    guarded = [Path(__file__), ROOT/'comparison/candidate_host.py', ROOT/'comparison/run.py',
               ROOT/'comparison/parameter100_features.py', ROOT/'comparison/parameter100_pitch_family.py',
               ROOT/'evidence/parameter-100/protocol-v2.json',
               ROOT/'evidence/parameter-100/agent064-link-semantics.json']
    guards = {str(p.relative_to(ROOT)): sha256(p) for p in guarded}
    assert sha256(BASE) == BASE_SHA
    baseline = json.loads(BASE.read_text())
    assert baseline['status'] == 'complete_measured_baseline' and baseline['completed_audio_outputs'] == 338
    policy = json.loads(guarded[5].read_text())
    rate, order = policy['sample_rate'], policy['static_setting_order']
    selected = [r for r in baseline['rows'] if r['family'] == 'Link']
    assert len(selected) == 28
    cache, rows, verified = {}, [], 0

    def checked(record):
        nonlocal verified
        path = Path(record['path'])
        assert sha256(path) == record['sha256']
        verified += 1
        return path

    for row in selected:
        result = {key: row[key] for key in ('id', 'profile', 'controls', 'native_id', 'reference_id')}
        expected_shift = row['controls']['Formant'] + row['controls']['Link'] * row['controls']['Pitch']
        result['expected_settled_formant_shift_st'] = expected_shift
        result['expected_settled_formant_ratio'] = 2 ** (expected_shift/12)
        observed = {}
        for proc in ('native', 'reference'):
            cid = row[proc+'_id']
            cap = baseline['captures'][proc][cid]
            assert cap['status'] == 'captured' and cap['audio_retained']
            assert cap['independent_second_read_and_feature_recomputation']
            assert cap['profile'] == row['profile'] and cap['controls'] == row['controls']
            paths = {key: checked(cap[key]) for key in ('output', 'manifest', 'host_manifest', 'config', 'measurement')}
            manifest, host, config, measures = [json.loads(paths[k].read_text())
                                               for k in ('manifest', 'host_manifest', 'config', 'measurement')]
            assert manifest['status'] == 'captured' and manifest['requested_state_available']
            assert host['requested_state_available']
            assert manifest['sample_rate'] == host['sample_rate'] == config['rate'] == rate
            assert manifest['block_size'] == host['block_size'] == config['block'] == policy['block_size']
            assert manifest['control_application_order'] == host['control_application_order'] == config['control_order'] == order
            assert manifest['input_sha256'] == baseline['inputs'][row['profile']]['sha256']
            assert manifest['output_sha256'] == cap['output']['sha256']
            expected = row['controls'] if proc == 'native' else reference_controls(row['controls'])
            actual = {k: v['units'] for k, v in host['readback'].items()} if proc == 'native' else host['readback']
            assert manifest['settings'] == host['settings'] == expected
            assert set(actual) == set(expected)
            errors = {}
            for name, value in expected.items():
                if isinstance(value, (bool, str)):
                    assert actual[name] == value
                else:
                    errors[name] = actual[name] - value
                    assert abs(errors[name]) <= (.0001 if proc == 'native' else .05)
            trace = host['control_application_trace']
            assert manifest['control_application_trace'] == trace
            if proc == 'native':
                assert [(t['name'], t['units']) for t in trace] == control_actions(row['controls'], order)
            else:
                names = dict(Pitch='pitch_semitones', Formant='formant_semitones', Link='formantlink',
                             Mode='shiftmode', Drive='drive', Mix='mix', Bypass='bypass')
                actions = [(names[n], reference_controls({**row['controls'], n: v})[names[n]])
                           for n, v in control_actions(row['controls'], order) if n != 'Output']
                assert [(t['name'], t['value']) for t in trace] == actions
            fixed = measures['fixed_neutral_time']
            delay = baseline['calibrations'][proc]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            assert fixed['measured_neutral_delay_added_frames'] == delay
            for w in fixed['windows']:
                assert w['observed_frames'] == [n+delay for n in w['source_time_frames']]
            aliases = [r['id'] for r in baseline['rows'] if r[proc+'_id'] == cid]
            item = dict(final_readback=actual, numeric_readback_errors=errors,
                        static_order_verified=True, control_application_trace=trace,
                        input_matches_profile=True, same_capture_logical_aliases=aliases,
                        reported_latency_samples=cap['reported_latency_samples'],
                        full_levels=fixed['full'],
                        fixed_windows=[{k: v for k, v in w.items() if k != 'shape_fit'} for w in fixed['windows']])
            if row['profile'] in ('H125', 'H250'):
                window = fixed['windows'][0]
                assert window['source_time_frames'] == policy['analysis']['H_source_time_frames']
                fit = shape_fit(window['harmonic_frequencies_hz'], window['harmonic_levels_dbfs'], policy)
                assert fit == window['shape_fit']
                intended = {'H125':125., 'H250':250.}[row['profile']] * 2**(row['controls']['Pitch']/12)
                audio = read_float32_stereo(paths['output'], rate)
                assert len(audio) == fixed['full']['frames']
                pitch = measure_pitch_family(audio, rate, pitch_observation=window['pitch'],
                        start_frame=window['observed_frames'][0], stop_frame=window['observed_frames'][1],
                        intended_frequency_hz=intended)
                frequency = pitch['adjudicated_fundamental_hz']
                item.update(output_sha256=cap['output']['sha256'], shape_fit=fit,
                            shape_shift_minus_expected_st=fit['shift_st']-expected_shift,
                            intended_pitch_hz=intended, pitch_family=pitch,
                            resolved_pitch_minus_intended_cents=1200*math.log2(frequency/intended) if frequency else None)
                observed[proc] = pitch
            result[proc] = item
            cache[(proc, cid)] = dict(measures=measures, output_sha256=cap['output']['sha256'])
        recomputed = compare_features(cache[('reference', row['reference_id'])]['measures']['fixed_neutral_time'],
                                      cache[('native', row['native_id'])]['measures']['fixed_neutral_time'], policy)
        assert recomputed == row['feature_comparison']['fixed_neutral_time']
        result['fixed_feature_comparison'] = recomputed
        result['raw_feature_comparison'] = row['feature_comparison']['raw']
        if observed:
            result['pitch_family_comparison'] = pitch_comparison(observed['reference'], observed['native'])
        rows.append(result)

    pairs = []
    for off in [r for r in rows if r['controls']['Link'] == 0]:
        on = next(r for r in rows if r['profile'] == off['profile'] and r['controls']['Pitch'] == off['controls']['Pitch'] and r['controls']['Link'] == 1)
        pair = dict(profile=off['profile'], pitch_st=off['controls']['Pitch'], off_id=off['id'], on_id=on['id'])
        for proc in ('native', 'reference'):
            a, b = cache[(proc, off[proc+'_id'])], cache[(proc, on[proc+'_id'])]
            item = dict(same_input_profile=True, output_wav_byte_equal=a['output_sha256']==b['output_sha256'],
                        on_minus_off_features=compare_features(a['measures']['fixed_neutral_time'], b['measures']['fixed_neutral_time'], policy))
            if 'shape_fit' in off[proc]:
                item['shape_shift_on_minus_off_st'] = on[proc]['shape_fit']['shift_st']-off[proc]['shape_fit']['shift_st']
                item['expected_shift_on_minus_off_st'] = off['controls']['Pitch']
                item['pitch_family_comparison'] = pitch_comparison(off[proc]['pitch_family'], on[proc]['pitch_family'])
            pair[proc] = item
        pairs.append(pair)
    synthetic = [r for r in rows if r['profile'] in ('H125', 'H250')]
    def extent(values):
        values = [v for v in values if v is not None]
        return [min(values), max(values)] if values else None
    summary = {}
    for proc in ('native', 'reference'):
        summary[proc] = dict(pitch_status_counts=dict(collections.Counter(r[proc]['pitch_family']['status'] for r in synthetic)),
            resolved_pitch_minus_intended_cents_range=extent(r[proc]['resolved_pitch_minus_intended_cents'] for r in synthetic),
            shape_shift_minus_expected_st_range=extent(r[proc]['shape_shift_minus_expected_st'] for r in synthetic),
            shape_fit_rms_db_range=extent(r[proc]['shape_fit']['fit_rms_db'] for r in synthetic))
    summary['native_minus_reference'] = {key: extent(r['fixed_feature_comparison']['windows'][0][key] for r in synthetic)
                for key in ('absolute_band_rms_error_db', 'shape_only_rms_error_db', 'shape_only_profiled_level_offset_db')}
    summary['native_minus_reference']['window_rms_level_delta_db_range'] = extent(r['fixed_feature_comparison']['windows'][0]['rms_level_delta_db_per_channel'][0] for r in synthetic)
    assert guards == {str(p.relative_to(ROOT)): sha256(p) for p in guarded}
    assert sha256(BASE) == BASE_SHA
    write_json(OUT, dict(schema='voxshift-p100-agent059-link-order-v1', status='complete_retained_baseline_static_and_feature_audit',
        baseline_report_sha256=BASE_SHA, baseline_complete_audio_outputs=338, logical_link_rows=len(rows),
        synthetic_link_rows=len(synthetic), anonymous_development_readback_rows=len(rows)-len(synthetic),
        verified_capture_artifact_hashes=verified, synthetic_audio_reads=2*len(synthetic),
        new_host_loads=0, new_audio_renders=0, binary_reads=0, dsp_edits=0,
        static_setting_order=order, expected_settled_law='P=2^(Pitch/12); F=2^((Formant+Link*Pitch)/12)',
        python=sys.executable, dsp_lab=toolchain(), source_sha256=guards,
        shared_primitive_sha256={n: sha256(m.__file__) for n,m in [('dsp_lab.metrics',dsp_lab.metrics),('dsp_lab.pitch',dsp_lab.pitch)]},
        source_policy_unchanged_before_after=True, summary=summary, rows=rows, on_off_same_input_pairs=pairs,
        limits=['Static final readbacks establish realized requested controls; they do not test dynamic linked knob gestures or infer vendor setter internals.',
                'Formant shape fit uses retained first-YIN harmonic grid, all original raw levels and losses; it is descriptive and not used to select pitch or assign pass/fail.',
                'Pitch-family policy preserves every alternative; intended grid is a separate witness and never selects observed pitch.',
                'No natural audio/input/private manifests were read; anonymous natural records cover readbacks, raw bands and levels only. All original audio and ambiguity remain retained.',
                'Neutral on/off equal audio is expected from the equal effective controls; cross-family aliases and same input reuse are not independent replication.',
                'These are frozen baseline results, not new C043 Robot-only-source captures or a listening/sonic identity verdict.']))
    print(json.dumps(dict(output=str(OUT), sha256=sha256(OUT), verified_capture_artifact_hashes=verified, summary=summary),indent=2))


if __name__ == '__main__':
    main()
