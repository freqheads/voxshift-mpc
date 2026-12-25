"""Source/receipt audit only. Never imports or executes the experiment recipes."""
from pathlib import Path
import datetime
import hashlib
import json
import math
import re

ROOT = Path('/private/tmp/voxshift-fft-pitch27')
OUT = ROOT / 'independent-device-plan-review27.json'
checks = []
files = {}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    path = Path(path)
    files[str(path)] = sha(path)
    return json.loads(path.read_text())

def ident(path):
    return {'path': str(path), 'sha256': sha(path)}

def check(name, passed, detail=None):
    row = {'name': name, 'passed': bool(passed)}
    if detail is not None:
        row['detail'] = detail
    checks.append(row)

def delta(a, b, prefix=''):
    if type(a) is not type(b):
        return [prefix]
    if isinstance(a, dict):
        result = []
        for key in sorted(a.keys() | b.keys()):
            result += delta(a[key], b[key], prefix+'/'+key) if key in a and key in b else [prefix+'/'+key]
        return result
    return [] if a == b else [prefix]

native = load(ROOT/'native-plan27.json')
device = load(ROOT/'device-plan27.json')
prior = load(ROOT/'independent-native-plan-review27.json')
check('preserved_native_audit_sha', files[str(ROOT/'independent-native-plan-review27.json')] == 'a8ec3e8e57ff3fce488bd48e62dee9b0d09f12abcf817929cbf91a33e5d7a4b4')
check('preserved_native121_passed', len(prior['checks']) == 121 and not prior['failed_checks'] and all(x['passed'] for x in prior['checks']))
check('preserved_native_plan_binding', prior['plan'] == ident(ROOT/'native-plan27.json'))
for path, digest in prior['files'].items():
    check('prior_native_bound_file_unchanged:'+Path(path).name, sha(path) == digest)
for item in prior['dependency_receipts']:
    check('prior_dependency_receipt_unchanged:'+Path(item['path']).name, sha(item['path']) == item['sha256'])
expected_delta = sorted([f'/libraries/{role}/{key}' for role in ('reference','candidate','pin17-reference') for key in ('path','sha256')] + ['/probe/path','/probe/sha256'])
actual_delta = delta(native, device)
check('only_exact_eight_target_identity_leaf_changes', actual_delta == expected_delta, actual_delta)
for key in native:
    if key not in ('libraries', 'probe'):
        check('native_device_exact:'+key, native[key] == device[key])
for plan_name, plan in [('native', native), ('device', device)]:
    for role, item in plan['libraries'].items():
        check(plan_name+'_actual_library:'+role, ident(item['path']) == item)
    for key in ('parent_input_plan','adapter','probe_source','probe_recipe','build_receipt','quality_receipt','quality_adapter','probe','remote_adapter'):
        check(plan_name+'_actual_binding:'+key, ident(plan[key]['path']) == plan[key])
    check(plan_name+'_backend_policy_binding', ident(plan['candidate_backend']['policy_source']['path']) == plan['candidate_backend']['policy_source'])
check('44k128_deadline_exact', device['rate'] == 44100 and device['block'] == 128 and device['deadline_seconds'] == 128/44100)
check('all_cold_rows_and_six_ABBA_contract', device['warmup'] == 242 and device['iterations'] == 2048 and device['orders'] == [['reference','candidate'],['candidate','reference']]*3)

run_root = ROOT/'native-preflights27-001'
summary = load(run_root/'summary.json')
quality_root = run_root/'numerical-quality'
quality = load(quality_root/'summary.json')
check('native_observed_plan_exact', summary['plan'] == ident(ROOT/'native-plan27.json'))
check('native_completed_no_timing_status', summary['status'] == 'completed_native_preflights_only_no_timing_no_cpu_admission' and summary['target'] == 'native')
check('native_observed60_no_timing_no_admission', summary['preflights_only'] is True and summary['all_declared_preflights_completed'] is True and summary['timing_started'] is False and summary['cpu_admission'] is False and summary['no_timing_or_cpu_admission'] is True)
check('native_timing_and_device_empty', summary['pairs'] == {} and summary['comparisons'] == {} and summary['device'] == {} and summary['recorded_timing_case_starts'] == [])
check('native_unasserted_CPU_outcomes', summary['all_declared_cases_timed'] is False and summary['absolute_headroom_pass'] is None and summary['comparative_no_increase_observed'] is None)
check('native_cleanup_closed', summary['temporary_cleanup'] == 'DSP Lab audio_workspace scopes closed; no generated audio retained')
check('native_candidate_backend_exact', summary['candidate_backend'] == native['candidate_backend'])
case_ids = [case['id'] for case in native['cases']]
check('native_case_orders_and_cohort', summary['preflight_case_order'] == case_ids and summary['timing_case_order'] == native['timing_case_order'] and list(summary['preflights']) == case_ids and len(case_ids) == 20)
check('native_all60_leaf_cohort_exact', sorted(path.name for path in run_root.glob('*-preflight.json')) == sorted(f'{case}-{role}-preflight.json' for case in case_ids for role in ('reference','pin17-reference','candidate')))
check('native_quality_summary_exact_inline', summary['numerical_quality'] == quality)
check('native_quality_all20_flags', quality['expected_cases'] == quality['actual_cases'] == 20 and quality['pass'] is True and quality['calibration_pass'] is True and quality['numeric_spectral_pass'] is True and quality['pin17_pin27_exact_pass'] is True)
check('native_quality_cohorts_and_source_bindings', list(quality['cases']) == case_ids and list(quality['pin17_bridge']) == case_ids and quality['named_function_sources'] == native['quality_source_binding'])

pitch_gates = []
all_owns = {}
for case in native['cases']:
    key = case['id']
    own_by_role = {}
    for role in ('reference','pin17-reference','candidate'):
        tag = key+':'+role
        record = load(run_root/f'{key}-{role}-preflight.json')
        own = record['own']
        meta = record['metadata']
        expected_tail = [str(case[k]) for k in ('pitch','formant')] + ['0'] + [str(case[k]) for k in ('drive','mode','mix','bypass','link','output')]
        check('native_argv_exact:'+tag, record['argv'][:4] == [native['probe']['path'],native['libraries'][role]['path'],'44100','128'] and record['argv'][5:] == expected_tail and len(record['argv']) == 14)
        check('native_contract_exact:'+tag, all(meta[k] == v for k,v in {'rate':44100,'block':128,'frames':293120,'latency_samples':0,'timed':False,'clock':'clock_gettime(CLOCK_PROCESS_CPUTIME_ID)'}.items()))
        check('native_untimed2290_rows:'+tag, len(meta['callbacks']) == 2290 and all(row == [0,0,-1,-1] for row in meta['callbacks']) and meta['cpu_boundaries'] == [row[2:] for row in meta['callbacks']])
        check('native_OWN_summary_exact:'+tag, own == summary['preflights'][key][role]['own'])
        check('native_OWN_metadata_exact:'+tag, all(own[k] == meta[k] for k in ('rate','block','frames','latency_samples','clock','normalized_controls','fp_environment')) and bool(re.fullmatch('[0-9a-f]{64}',own['output_sha256'])))
        physical = [case[k] for k in ('output','pitch','formant','link','mode','drive','mix','bypass')]
        expected_controls = [(x-lo)/span for x,lo,span in zip(physical,[-24,-12,-12,0,0,0,0,0],[36,24,24,1,2,100,100,1])]
        check('native_actual_controls:'+tag, len(meta['normalized_controls']) == 8 and all(abs(a-b) <= 1e-7 for a,b in zip(meta['normalized_controls'],expected_controls)))
        fp = meta['fp_environment']
        points = [fp[k] for k in ('setup_before_load','preloop_after_prepare','postloop_before_controls_and_close')]
        check('native_observed_FP_snapshots:'+tag, fp['all_observed_round_to_nearest'] is True and fp['observed_caller_fpcr_preserved'] is True and all(p['round_to_nearest'] is True and p['rounding'] == 0 and p['fpcr_available'] is True for p in points) and len(set(p['fpcr_hex'] for p in points)) == 1 and 'Outside-callback' in fp['callback_scope'])
        pitch = meta.get('unfitted_output_pitch')
        applicable = case['fixture'] == 'rich' and case['hz'] in (220.,800.) and abs(case['pitch']) == 12
        check('native_pitch_gate_applicability:'+tag, (pitch is not None) == applicable and pitch == summary['preflights'][key][role]['unfitted_output_pitch'])
        if pitch is not None:
            pitch_gates.append(pitch)
            expected_hz = case['hz']*2**(case['pitch']/12)
            check('native_pitch_observed_gate:'+tag, pitch['expected_hz'] == expected_hz and pitch['passed'] is True and pitch['fitting'] == 'none' and pitch['final_observation_seconds'] == .5 and pitch['cents_limit'] == 25. and len(pitch['channels']) == 2 and all(c['passed'] is True and abs(c['error_cents']) <= 25 and math.isclose(c['error_cents'],1200*math.log2(c['observation']['frequency_hz']/expected_hz),abs_tol=1e-9) for c in pitch['channels']))
        own_by_role[role] = own
    all_owns[key] = own_by_role
    item = quality['cases'][key]
    leaf = load(item['path'])
    context = load(quality_root/f'{key}-reference-context.json')
    bridge = load(quality_root/f'{key}-pin17-bridge.json')
    check('native_quality_leaf_bound:'+key, item['sha256'] == sha(item['path']) and item['pass'] is True and leaf['case'] == case)
    harmonic_applicable = case['mode'] == 0 and case['fixture'] in ('rich','boundary-hf')
    check('native_quality_leaf_gates:'+key, leaf['pass'] is True and leaf['numeric']['pass'] is True and leaf['spectral']['pass'] is True and leaf['numeric']['failures'] == [] and leaf['spectral']['failures'] == [] and leaf['spectral']['broadband_pass'] is True and leaf['spectral']['designated_grid_harmonic_pass'] is (True if harmonic_applicable else None))
    check('native_quality_context_exact:'+key, leaf['reference_context'] == ident(quality_root/f'{key}-reference-context.json') and context['case'] == case and context['before_candidate_output_access'] is True and context['reference_own'] == own_by_role['reference'] and context['policy_source'] == native['quality_source_binding'])
    check('native_bridge_exact_observed_identity:'+key, bridge == quality['pin17_bridge'][key] and bridge['pass'] is True and bridge['full_output_bytes_exact'] is True and bridge['accepted_controls_exact'] is True and own_by_role['reference']['output_sha256'] == own_by_role['pin17-reference']['output_sha256'] and own_by_role['reference']['normalized_controls'] == own_by_role['pin17-reference']['normalized_controls'])
    check('native_candidate_exactness_descriptive:'+key, leaf['exact_complete_output'] == (own_by_role['reference']['output_sha256'] == own_by_role['candidate']['output_sha256']))
    whole = leaf['numeric']['whole']
    local = leaf['numeric']['local10ms']
    supports = local['supports']
    check('native_numeric_whole_local_complete_support:'+key, whole['frames'] == local['frames'] == 293120 and whole['channels'] == local['channels'] == 2 and len(whole['supports']) == 1 and whole['supports'][0]['start_frame'] == 0 and whole['supports'][0]['stop_frame'] == 293120 and len(supports) == 665 and supports[0]['start_frame'] == 0 and supports[-1]['stop_frame'] == 293120 and all(a['stop_frame'] == b['start_frame'] for a,b in zip(supports,supports[1:])) and all(len(s['channels']) == 2 for s in supports))
    expected_harmonics = case['mode'] == 0 and case['fixture'] in ('rich','boundary-hf')
    check('native_harmonic_applicability_unchanged:'+key, context['spectral']['harmonics']['applicable'] == expected_harmonics and bool(leaf['spectral']['harmonics']) == expected_harmonics)
    check('native_spectral_all_band_support:'+key, len(context['spectral']['complete_windows']) == 412 and len(context['spectral']['edges_hz']) == 11 and len(leaf['spectral']['candidate_band_db']) == len(leaf['spectral']['scored_active_cells']) == len(leaf['spectral']['scored_inactive_cells']) == 10 and all(len(band) == 2 and all(len(channel) == 412 for channel in band) for band in leaf['spectral']['candidate_band_db']))

check('native12_pitch_gates_pass', len(pitch_gates) == 12 and summary['all_untimed_output_pitch_gates_pass'] is True)
check('native4_pitch_calibrations_pass', len(summary['observer_calibration']) == 4 and [r['expected_hz'] for r in summary['observer_calibration']] == [110.,400.,440.,1600.] and all(r['passed'] is True and r['fitting'] == 'none' and r['cents_limit'] == 25. and len(r['channels']) == 2 and all(c['passed'] is True and abs(c['error_cents']) <= 25 for c in r['channels']) for r in summary['observer_calibration']))
cal = load(quality_root/'calibration.json')
spectral_cal = load(quality_root/'spectral-calibration/calibration.json')
check('native_scalar8_calibrations_observed', len(cal['numeric_controls']) == 8 and cal['pass'] is True and all(c['correct_outcome'] is True and c['observed_pass'] == c['expected_pass'] == (c['control'] in ('identity','quiet_identity')) for c in cal['numeric_controls']))
check('native_spectral20_calibrations_observed', len(spectral_cal['controls']) == 20 and spectral_cal['pass'] is True and all(c['correct_outcome'] is True and c['observed_pass'] == c['expected_pass'] for c in spectral_cal['controls']) and cal['spectral'] == dict(ident(quality_root/'spectral-calibration/calibration.json'), **{'pass':True}))
check('native_calibration_source_bindings', cal['source_functions'] == native['quality_source_binding'])

artifact_report = ROOT/'independent-device27-artifact-delta.json'
if artifact_report.exists():
    artifact = load(artifact_report)
    check('independent_ARM_artifact_delta_review', artifact['failure_count'] == 0 and artifact['target_binding_blockers'] == [] and len(artifact['checks']) == 121 and all(row['passed'] for row in artifact['checks']))
else:
    check('independent_ARM_artifact_delta_review', False, 'Pending separate source/receipt ARM audit')

stable = all(sha(path) == digest for path,digest in files.items())
check('all_audited_files_stable', stable)
failed = [row for row in checks if not row['passed']]
report = {
    'schema':'voxshift-dev27-independent-device-plan-review-v1',
    'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'reviewer':'/root/production_promotion_audit',
    'status':'source-receipts-ready-pending-owner-quiet-window' if not failed else 'blocked-retained',
    'ready_for_owner_authorized_device_run':not failed,
    'device_executed_by_this_review':False,
    'timing_or_production_accepted':False,
    'device_plan':ident(ROOT/'device-plan27.json'),
    'preserved_native_audit':ident(ROOT/'independent-native-plan-review27.json'),
    'native_quality_summary':ident(run_root/'summary.json'),
    'exact_native_to_device_delta':actual_delta,
    'native_observed_gates':{'own_preflights':60,'cases':20,'pitch_gates':12,'observer_calibrations':4,'scalar_calibrations':8,'spectral_calibrations':20,'all20_pin17_reference_bridge_exact':True,'timing_started':False,'cpu_admission':False},
    'retained_audit_comparator_attempt':{'path':str(ROOT/'independent-device-plan-review27-attempt001.json'),'sha256':sha(ROOT/'independent-device-plan-review27-attempt001.json'),'note':'Initial audit comparator incorrectly treated complete_windows as a count rather than a list, required true for intentionally inapplicable harmonic gates rather than null, and expected a different child receipt schema. Corrected only the audit comparator; no experiment source, plan, receipt, gate, threshold or output changed.'},
    'checks':checks,
    'failed_checks':failed,
    'files':files,
    'limits':[
        'Source/receipt audit only: no recipe execution, build, network, remote action or device timing by this review.',
        'Readiness is for the exact bound experimental device plan under the owner-authorized serial quiet window. Owner validation/quiet-window completion remains a separate prerequisite.',
        'Native quality success is not device quality success. The device run must execute all60 fresh device preflights and their calibration, numerical, spectral, quiet-HF, harmonic,12pitch and exact original17 bridge gates before timing.',
        'All20 cases, sixAB/BA pairs,242cold+2048measured callbacks and the inclusive >=128/44100 miss rule remain mandatory; prospective stop retains failed/untimed evidence.',
        'Output payloads were intentionally discarded by the capture recipe. This audit independently binds retained OWN hashes/controls/FP metadata and quality receipts; it does not reconstruct audio or rerender.',
        'No actual device quality, deadline/headroom, production/default/physical-delay/listening or installed-app underrun acceptance is established.'
    ]
}
OUT.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'report':str(OUT),'sha256':sha(OUT),'checks':len(checks),'failures':len(failed),'failed_checks':failed},indent=2))
