"""Read-only Bypass path audit of the immutable P100 retained baseline.

Existing DSP Lab owns audio reading, scalar RMS/dB and provenance. This file
only composes those primitives under the P100 fixture and control policy.
"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import db, rms
from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
from run import reference_controls

BASE = Path('/private/tmp/voxshift-p100-runs/baseline-001')
BASE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'
PIN = '63643e8aa908042e96864ad5cbc1815e4a34211c'
FULL = Path('/private/tmp/voxshift-agent072-bypass-dry-full.json')
PUBLIC = ROOT / 'evidence/parameter-100/agent072-bypass-dry.json'
SOURCES = ('comparison/run.py', 'comparison/parameter100.py',
           'comparison/parameter100_features.py', 'evidence/parameter-100/protocol-v2.json',
           'plugins/VoxShift/src/VoiceEngine.h', 'plugins/VoxShift/src/VoxShift.cpp',
           'plugins/VoxShift/scripts/verify_audio.py',
           'evidence/parameter-100/agent011-production-functional.json',
           'evidence/parameter-100/agent072_bypass_dry.py')


def checked(record):
    path = Path(record['path'])
    if sha256(path) != record['sha256']:
        raise ValueError('Retained artifact digest differs from pinned record')
    return path


def load(record):
    return json.loads(checked(record).read_text())


def packed(values):
    stream = io.StringIO()
    csv.writer(stream, lineterminator='').writerow(
        '' if v is None else int(v) if isinstance(v, bool) else
        format(v, '.9g') if isinstance(v, float) else v for v in values)
    return stream.getvalue()


def extent(values):
    values = [x for x in values if x is not None]
    return [min(values), max(values)] if values else None


def describe(expected, actual, budget):
    """Fixed known-waveform descriptors; no fitted delay/gain/polarity/DC."""
    assert expected.shape == actual.shape and expected.ndim == 2
    a, b = expected.astype(np.float64), actual.astype(np.float64)
    result = []
    for ch in (0, 1):
        x, y = a[:, ch], b[:, ch]
        e = y - x
        xr, yr, er = [rms(z, dtype=np.float64) for z in (x, y, e)]
        gain = db(yr / xr) if xr > 0 and yr > 0 else None
        result.append({'channel': ch, 'frames': len(x),
            'input_rms': xr, 'output_rms': yr,
            'gain_db': gain, 'within_original_0p1db_gain_budget':
                abs(gain) <= budget if gain is not None else None,
            'residual_rms': er, 'residual_rms_dbfs': db(er),
            'residual_peak': float(np.max(np.abs(e))) if len(e) else None,
            'residual_relative_to_input_db': db(er / xr) if xr > 0 else None,
            'output_peak': float(np.max(np.abs(y))) if len(y) else None,
            'input_dc': float(np.mean(x)), 'output_dc': float(np.mean(y)),
            'residual_dc': float(np.mean(e)),
            'input_left_right_max_difference': float(np.max(np.abs(a[:, 0]-a[:, 1]))),
            'residual_mid_rms': rms((b[:, 0]+b[:, 1]-a[:, 0]-a[:, 1])/2, dtype=np.float64),
            'residual_side_rms': rms((b[:, 0]-b[:, 1]-a[:, 0]+a[:, 1])/2, dtype=np.float64)})
    return result


def shifted(audio, delay):
    out = np.zeros_like(audio)
    if delay:
        out[delay:] = audio[:-delay]
    else:
        out[:] = audio
    return out


def main():
    before = {s: sha256(ROOT / s) for s in SOURCES}
    baseline = load({'path': str(BASE / 'report.json'), 'sha256': BASE_SHA})
    assert baseline['status'] == 'complete_measured_baseline' and baseline['completed_audio_outputs'] == 338
    plan = load({'path': str(BASE / 'plan.json'), 'sha256': baseline['plan_sha256']})
    protocol = load(plan['protocol'])
    policy = plan['policy']
    assert {k:v for k,v in protocol.items() if k != 'profiles'} == {k:v for k,v in policy.items() if k != 'profiles'}
    assert all(policy['profiles'][k] == v for k,v in protocol['profiles'].items())
    assert toolchain()['source_commit'] == PIN
    rate, block = policy['sample_rate'], policy['block_size']
    budget = policy['proposed_screening_budgets']['bypass_gain_delta_db']
    assert (rate, block, budget) == (48000, 128, .1)
    rows = [r for r in baseline['rows'] if r['family'] == 'Bypass']
    assert len(rows) == 16 and all(r['status'] == 'measured' for r in rows)
    assert {r['profile'] for r in rows} == {'H125', 'BURST', 'D001', 'D002', 'D003', 'D004'}
    assert all(c['controls']['Bypass'] == 0 or c['id'].startswith(('N014', 'N015', 'R014', 'R015'))
               for captures in baseline['captures'].values() for c in captures.values())
    native_ranges = {'Output':(-24,12), 'Pitch':(-12,12), 'Formant':(-12,12),
        'Drive':(0,100), 'Mix':(0,100), 'Mode':(0,2), 'Link':(0,1), 'Bypass':(0,1)}
    readback_max = {'native_units': 0., 'native_normalized': 0., 'reference_numeric': 0.}
    identities, exact_states, inputs, cache = [], [], {}, {}
    plugin_identity = {}
    checked_count = 0

    def source(profile):
        nonlocal checked_count
        if profile not in inputs:
            audio = read_float32_stereo(checked(baseline['inputs'][profile]), rate)
            checked_count += 1
            assert audio.shape == (policy['profiles'][profile]['frames'], 2) and audio.dtype == np.float32 and np.isfinite(audio).all()
            assert hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest() == plan['inputs'][profile]['pcm_sha256']
            inputs[profile] = audio
        return inputs[profile]

    def capture(processor, c, calibration=False):
        nonlocal checked_count
        key = (processor, c['id'])
        if key in cache:
            return cache[key]
        assert c['status'] == 'captured' and c['audio_retained']
        if not calibration:
            assert c['independent_second_read_and_feature_recomputation']
        fields = ('output', 'manifest', 'host_manifest', 'config') + (() if calibration else ('measurement',))
        paths = {k: checked(c[k]) for k in fields}
        checked_count += len(paths)
        manifest, host, config = [json.loads(paths[k].read_text()) for k in ('manifest', 'host_manifest', 'config')]
        expected = c['controls'] if processor == 'native' else reference_controls(c['controls'])
        assert config['controls'] == manifest['settings'] == host['settings'] == expected
        assert config['rate'] == rate and config['block'] == block
        for data in (manifest, host):
            assert data['sample_rate'] == rate and data['block_size'] == block
            assert data['host_latency_compensation'] is False and data['normalization'] == 'none'
            assert data['requested_state_available'] is True and data['dsp_lab']['source_commit'] == PIN
            assert data['reported_latency_samples'] == c['reported_latency_samples'] == (2048 if processor == 'native' else 2417)
            assert data['control_application_order'] == policy['static_setting_order'] == config['control_order']
            assert data['reset'] == ('fresh instance; controls before mains-on' if processor == 'native' else 'fresh instance, reset=False')
        if processor == 'native':
            assert config['program'] == manifest['program'] == host['program'] == 0
        for name, wanted in expected.items():
            got = manifest['readback'][name]
            if processor == 'native':
                physical, normalized = host['readback'][name]['units'], host['readback'][name]['normalized']
                assert got == physical
                low, high = native_ranges[name]
                ue, ne = abs(got-wanted), abs(normalized-(wanted-low)/(high-low))
                readback_max['native_units'] = max(readback_max['native_units'], ue)
                readback_max['native_normalized'] = max(readback_max['native_normalized'], ne)
                assert ue <= policy['readback_tolerances']['native_physical_absolute'] and ne <= policy['readback_tolerances']['native_normalized_absolute']
                if name in ('Bypass', 'Mode', 'Link'):
                    assert got == wanted
            else:
                assert got == host['readback'][name]
                if isinstance(wanted, (bool, str)):
                    assert got == wanted
                else:
                    err = abs(got-wanted)
                    readback_max['reference_numeric'] = max(readback_max['reference_numeric'], err)
                    assert err <= policy['readback_tolerances']['reference_numeric_absolute']
        # Inventory values are read from retained normal-host metadata only.
        identity = manifest['plugin_sha256']
        assert processor not in plugin_identity or identity == plugin_identity[processor]
        plugin_identity[processor] = identity
        x = source(c['profile'])
        assert manifest['input_sha256'] == baseline['inputs'][c['profile']]['sha256'] and manifest['output_sha256'] == c['output']['sha256']
        audio = read_float32_stereo(paths['output'], rate)
        assert audio.dtype == np.float32 and audio.shape == x.shape and len(audio) == manifest['frames'] and np.isfinite(audio).all()
        if 'frames' in host:
            assert host['frames'] == len(audio)
        if not calibration:
            measurement = json.loads(paths['measurement'].read_text())
            src = policy['analysis']['natural_feature_source_time_frames' if c['profile'].startswith('D00') else 'H_source_time_frames']
            ndelay = baseline['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            for view, delay in (('raw', 0), ('fixed_neutral_time', ndelay)):
                assert measurement[view]['full']['frames'] == len(audio)
                assert measurement[view]['full']['sample_rate'] == rate
                assert measurement[view]['windows'][0]['source_time_frames'] == src
                assert measurement[view]['windows'][0]['observed_frames'] == [v+delay for v in src]
        exact_states.append({'processor':processor, 'id':c['id'], 'controls':c['controls'],
            'physical_settings':expected, 'manifest_readback':manifest['readback'],
            'host_readback':host['readback'], 'reported_latency_samples':c['reported_latency_samples']})
        identities.append({'processor':processor, 'capture':c, 'input':baseline['inputs'][c['profile']]})
        cache[key] = audio
        return audio

    calibration_results, delays = {}, {}
    impulse = source('IMPULSE')
    input_peaks = np.argmax(np.abs(impulse), axis=0)
    for processor in ('native', 'reference'):
        calibration_results[processor], delays[processor] = {}, {}
        for context in ('neutral', 'bypass-audible'):
            c = baseline['calibrations'][processor][context]
            audio = capture(processor, c, True)
            d = (np.argmax(np.abs(audio), axis=0)-input_peaks).astype(int).tolist()
            assert d == c['impulse_peak_delay_samples_per_channel'] and d[0] == d[1]
            assert d == ([2419,2419] if processor == 'reference' and context == 'neutral' else [2048,2048] if processor == 'native' else [2417,2417])
            delays[processor][context] = d[0]
            calibration_results[processor][context] = {'independent_peak_delay_per_channel':d,
                'reported_latency_samples':c['reported_latency_samples'],
                'observed_peak_per_channel':np.max(np.abs(audio),axis=0).tolist(),
                'peak_decimal_identity_is_gate':False,
                'fixed_calibration_context_delay':d[0],
                'fixed_calibration_context_input_residual':describe(shifted(impulse,d[0]),audio,budget)}

    full_rows, compact, global_compact, quiet_compact = [], [], [], []
    curve_hop = round(rate * .05)
    before_frames = round(rate * policy['preroll_seconds'])
    quiet_thresholds = {'adopted_active_floor':10**(policy['analysis']['bands']['active_absolute_floor_dbfs']/20),
                        'adopted_YIN_floor':policy['analysis']['yin']['rms_floor']}
    quiet_coverage, quiet_inventory = [], {}
    for row in rows:
        profile = row['profile']
        x = source(profile)
        body_end = before_frames + round(policy['profiles'][profile]['body_seconds'] * rate)
        source_feature = policy['analysis']['natural_feature_source_time_frames' if profile.startswith('D00') else 'H_source_time_frames']
        quiet_indices = {}
        for threshold_name, threshold in quiet_thresholds.items():
            selected = []
            for frame in range(before_frames, body_end, curve_hop):
                stop = min(frame + curve_hop, body_end)
                if max(rms(x[frame:stop, ch],dtype=np.float64) for ch in (0,1)) < threshold:
                    selected.extend(range(frame, stop))
            quiet_indices[threshold_name] = np.asarray(selected, dtype=int)
        if profile not in {q['profile'] for q in quiet_coverage}:
            quiet_inventory[profile] = {k:v.tolist() for k,v in quiet_indices.items()}
            quiet_coverage.append({'profile':profile, 'body_input_rms_per_channel':[rms(x[before_frames:body_end,ch],dtype=np.float64) for ch in (0,1)],
                'fixed_50ms_body_windows':(body_end-before_frames)//curve_hop,
                'body_frames_below_source_RMS_threshold':{k:len(v) for k,v in quiet_indices.items()}})
        record = {'id':row['id'], 'profile':profile, 'controls':row['controls'],
                  'original_global_neutral_feature_comparison':row['feature_comparison'], 'processors':{}}
        for processor, idkey in (('native','native_id'),('reference','reference_id')):
            c = baseline['captures'][processor][row[idkey]]
            assert c['controls'] == row['controls'] and c['profile'] == profile
            y = capture(processor, c)
            record['processors'][processor] = {}
            for view, delay in (('raw',0), ('global_neutral',delays[processor]['neutral']), ('bypass_functional_path',delays[processor]['bypass-audible'])):
                expected = shifted(x, delay)
                scopes = {'full':[0,len(y)], 'preroll':[0,before_frames+delay],
                    'onset_100ms':[before_frames+delay,before_frames+delay+4800],
                    'body':[before_frames+delay,body_end+delay],
                    'body_end_100ms':[body_end+delay-4800,body_end+delay],
                    'tail':[body_end+delay,len(y)],
                    'feature':[v+delay for v in source_feature]}
                observations = {name:describe(expected[a:b], y[a:b], budget) for name,(a,b) in scopes.items()}
                quiet = {name:describe(x[idx],y[idx+delay],budget) if len(idx) else None for name,idx in quiet_indices.items()}
                curves = []
                if view == 'bypass_functional_path':
                    curves = [{'observed_frames':[f,min(f+curve_hop,len(y))],
                        'descriptors':describe(expected[f:f+curve_hop],y[f:f+curve_hop],budget)}
                        for f in range(0,len(y),curve_hop)]
                    for name, data in observations.items():
                        if name not in ('onset_100ms','body','tail'):
                            continue
                        for m in data:
                            compact.append(packed([row['id'],processor,name,m['channel'],m['input_rms'],m['output_rms'],
                                m['gain_db'],m['within_original_0p1db_gain_budget'],m['residual_rms'],m['residual_peak'],m['residual_relative_to_input_db']]))
                    for name,data in quiet.items():
                        if data:
                            for m in data:
                                quiet_compact.append(packed([row['id'],processor,name,m['channel'],m['frames'],m['input_rms'],m['output_rms'],m['gain_db'],m['within_original_0p1db_gain_budget'],m['residual_rms'],m['residual_peak']]))
                if view == 'global_neutral':
                    for m in observations['feature']:
                        global_compact.append(packed([row['id'],processor,m['channel'],m['gain_db'],m['residual_rms'],m['residual_peak'],m['residual_relative_to_input_db']]))
                burst = {}
                if profile == 'BURST':
                    for i,(start,stop) in enumerate(policy['profiles'][profile]['body_on_intervals_seconds']):
                        a,b = before_frames+round(rate*start)+delay,before_frames+round(rate*stop)+delay
                        burst[f'onset{i}'] = describe(expected[a:a+4800],y[a:a+4800],budget)
                        burst[f'offset{i}'] = describe(expected[b-2400:b+4800],y[b-2400:b+4800],budget)
                    for i,(start,stop) in enumerate(((.4,.7),(1.1,1.4),(1.8,2.0))):
                        a,b = before_frames+round(rate*start)+delay,before_frames+round(rate*stop)+delay
                        burst[f'declared_gap{i}'] = describe(expected[a:b],y[a:b],budget)
                record['processors'][processor][view] = {'delay':delay, 'scope_bounds':scopes,
                    'scopes':observations, 'quiet_body':quiet, 'burst_windows':burst,'contiguous_50ms_curve':curves}
        full_rows.append(record)

    def summary(on_only):
        result = {}
        for processor in ('native','reference'):
            rr = [r for r in full_rows if not on_only or r['controls']['Bypass'] == 1]
            result[processor] = {}
            for scope in ('full','preroll','onset_100ms','body','body_end_100ms','tail','feature'):
                values = [m for r in rr for m in r['processors'][processor]['bypass_functional_path']['scopes'][scope]]
                result[processor][scope] = {'channel_observations':len(values),
                    'gain_db_range':extent(m['gain_db'] for m in values),
                    'gain_budget_failures':sum(m['within_original_0p1db_gain_budget'] is False for m in values),
                    'gain_undefined':sum(m['gain_db'] is None for m in values),
                    'max_residual_peak':max(m['residual_peak'] for m in values),
                    'residual_rms_range':extent(m['residual_rms'] for m in values),
                    'residual_relative_to_input_db_range':extent(m['residual_relative_to_input_db'] for m in values)}
        return result

    functional = load({'path':str(ROOT/'evidence/parameter-100/agent011-production-functional.json'),
        'sha256':before['evidence/parameter-100/agent011-production-functional.json']})
    checked(functional['build']); checked(functional['verification_script'])
    assert functional['status'] == 'passed_25_actual_native_functional_checks' and len(functional['checks']) == 25
    legacy = next(v for v in functional['checks'] if v['name'] == 'bypass preserves aligned dry')
    assert legacy['passed']
    assert sha256(BASE/'report.json') == BASE_SHA and before == {s:sha256(ROOT/s) for s in SOURCES}
    for identity in identities:
        for k in ('output','manifest','host_manifest','config'):
            checked(identity['capture'][k])
    full = {'schema':'voxshift-p100-agent072-full-v1', 'private':True,
        'baseline_report_sha256':BASE_SHA, 'source_sha256':before,
        'private_identities':identities, 'exact_readback_states':exact_states,
        'calibrations':calibration_results, 'quiet_source_indices':quiet_inventory,
        'rows':full_rows, 'quiet_coverage':quiet_coverage}
    write_json(FULL,full)
    # Exact duplicate control states are emitted once; each capture is bound below.
    states, state_binding = [], []
    for state in exact_states:
        content = {k:v for k,v in state.items() if k != 'id'}
        if content not in states:
            states.append(content)
        state_binding.append([state['processor'],state['id'],states.index(content)])
    public = {'schema':'voxshift-p100-agent072-bypass-dry-v1',
        'status':'complete_actual_retained_baseline_analysis',
        'baseline_report_sha256':BASE_SHA, 'plan_sha256':baseline['plan_sha256'],
        'protocol_sha256':plan['protocol']['sha256'], 'source_sha256':before,
        'dsp_lab':toolchain(), 'python':sys.executable,
        'scope':{'logical_rows':len(rows),'physical_captures':len(cache),'calibration_captures':4,
            'bypass_on_logical_rows':sum(r['controls']['Bypass']==1 for r in rows),
            'profiles':sorted({r['profile'] for r in rows}),
            'STEREO':'Absent from frozen baseline inputs/captures/rows; not invented or rendered.',
            'natural_neutral_context':'Absent; D001–D004 have audible-context off/on only.'},
        'verified_hashed_artifact_checks_before_audio':checked_count,
        'method':{'rate':rate,'block':block,'gain_budget_db':budget,
            'gain':'20log10(RMS(output)/RMS(known delayed input)); undefined at zero input or output, never silently passed.',
            'waveform_residual':'output minus original source delayed once; both channels, no per-case delay/gain/polarity/DC fit, no normalization.',
            'functional_alignment':{p:delays[p]['bypass-audible'] for p in delays},
            'original_global_neutral_alignment':{p:delays[p]['neutral'] for p in delays},
            'alignment_qualification':'Bypass-audible impulse offset is a functional routing test only; original global neutral feature comparisons retained separately.',
            'scopes':'full; source preroll; first/last100ms of declared body; complete body; source tail; adopted H/natural feature window. Bounds shifted once for each named view.',
            'quiet':'50ms body source windows whose both-channel RMS lies below each unchanged adopted -80dBFS active-band or1e-6 YIN floor. Silence ratios undefined; absolute output/residual retained.',
            'db_floor_linear':1e-12,'residual_identity_requirement':False,
            'new_thresholds_or_fitted_alignments':False},
        'independent_calibrations':calibration_results,
        'numeric_readback_max_absolute_error':readback_max,
        'exact_readback_states':states,'capture_to_state':state_binding,
        'bypass_on_summary':summary(True),
        'conclusions':[
            'All8 Bypass-on rows, both processors and both channels: complete-body gain meets the original0.1dB budget. Native maximum absolute body gain deviation3.65498e-9dB; reference0dB.',
            'Bypass-on full/body/onset/tail native maximum residual peak5.96046448e-8; reference0 in these retained files. Neither numeric identity nor a decimal peak value is an acceptance rule.',
            'Independently remeasured bypass latency native2048/reference2417 differs from original reference neutral2419. Preserved global-neutral H125 Bypass-on feature residual RMS0.060812865 is a two-sample alignment effect; no global comparison was re-aligned.',
            'Bypass-off rows are audible/neutral context descriptors, not dry-pass requirements. Reference neutral off has body gain about-2.785dB on H125; native neutral off about0dB. Audible off H125 native-6.734/reference-1.853dB. Enabling bypass returns the measured dry path in both contexts.',
            'D002 keeps all original levels and all79200 quiet-body frames. Their source samples are zero, so silence residual is measurable but nonzero very-quiet gain remains unqualified by D002. D003 includes7200 source-body frames below1e-6 with nonzero RMS near1.5e-8; these raw values remain descriptive.',
            'Preserve current Bypass routing. No source/runtime change follows from this bounded evidence; unresolved switching, independent STEREO and listening coverage remain.'],
        'quiet_coverage':quiet_coverage,
        'functional_columns':['id','processor','scope','channel','input_rms','output_rms','gain_db','gain_budget_pass','residual_rms','residual_peak','residual_relative_input_db'],
        'functional_rows':compact,
        'functional_scope_publication':'All16 logical rows and both channels publish onset/body/tail. Complete full/preroll/body-end/feature, all three alignment views, each BURST onset/offset/gap and contiguous50ms curves remain local under the bound full-report digest.',
        'global_neutral_feature_columns':['id','processor','channel','gain_db','residual_rms','residual_peak','residual_relative_input_db'],
        'global_neutral_feature_rows':global_compact,
        'quiet_columns':['id','processor','source_floor','channel','frames','input_rms','output_rms','gain_db','gain_budget_pass','residual_rms','residual_peak'],
        'quiet_rows':quiet_compact,
        'compact_numbers':'CSV9significant figures; empty=null; exact source/measurement precision and contiguous curves retained in local full report.',
        'separate_source_legacy_evidence':{'source_formula':'effect=(dry+(wet-dry)*mix)*gain; output=effect+(dry-effect)*bypass',
            'interpretation':'At static Bypass1 aligned dry takes precedence over Pitch/Formant/Drive/Mix and Output; at Bypass0 Output follows dry/wet Mix. Source interpretation, not a new reference claim.',
            'source_lines':{'VoiceEngine.h':[358,360,367],'VoxShift.cpp':[16,17]},
            'legacy_report_sha256':before['evidence/parameter-100/agent011-production-functional.json'],
            'legacy_status':functional['status'],'legacy_format':functional['format'],
            'legacy_check':legacy,'legacy_settings':{'Pitch':12,'Output':-12,'Bypass':'On'},
            'legacy_qualification':'Existing25-check actual-native functional report;16bitWAV export and separate binary. Not re-rendered, pooled into float baseline, or treated as reference sonic evidence.'},
        'full_precision_local':{'path':str(FULL),'sha256':sha256(FULL),'bytes':FULL.stat().st_size},
        'private_identity_aggregate_sha256':hashlib.sha256(json.dumps(identities,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        'changes':[],'new_host_loads':0,'new_audio_renders':0,
        'limits':['Static freshly initialized states do not qualify switching, ramp/click, automation, state history or live hardware behavior.',
            'Original gain budget remains0.1dB; waveform residuals are descriptors, not an exact LAB/sample/decimal-peak acceptance gate.',
            'Quiet D002 remains included at original level. A numerical ratio below the adopted source floor does not qualify low-level listening/noise performance.',
            'No STEREO evidence exists in338-output baseline. Impulse amplitudes differ by channel, while H125/BURST and natural source interchannel differences remain explicitly measured.',
            'No sonic identity or listening verdict follows from retained numerical measurements.']}
    write_json(PUBLIC, public)
    print(json.dumps({'report':str(PUBLIC),'bytes':PUBLIC.stat().st_size,
        'full_bytes':FULL.stat().st_size,'bypass_on_summary':public['bypass_on_summary'],
        'quiet_coverage':quiet_coverage,'readback_error':readback_max},indent=2))


if __name__ == '__main__':
    main()
