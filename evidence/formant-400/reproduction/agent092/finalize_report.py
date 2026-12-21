"""Read-only scalar audit and report export; performs no plugin render."""
import sys
sys.dont_write_bytecode = True
from datetime import datetime, timezone
import json
from pathlib import Path

from dsp_lab.provenance import sha256, write_json

ROOT = Path('/private/tmp/voxshift-formant-400')
TASK = Path('/private/tmp/voxshift-f400-agent092')
DEST = ROOT/'evidence/formant-400'
raw_path = TASK/'finalists-once/report.json'
raw = json.loads(raw_path.read_text())
pre = json.loads((TASK/'final-pre-render-verification.json').read_text())
seal_path = Path(pre['seal'])
seal = json.loads(seal_path.read_text())
sealed = {e['candidate_id']: e for e in seal['candidates']}
manifest = json.loads((TASK/'finalists.json').read_text())
ids = ['S003', 'S007', 'R067']
defaults = dict(Output=0, Pitch=0, Formant=0, Link=0, Mode=0, Drive=0, Mix=100, Bypass=0)
sequence = [0, -12, 12, 0, -3, 3, 0, 12, -12, 0, 3, -3, 0]
formants = [-12, -3, 0, 3, 12]
assert list(raw['processors']) == ids
assert raw['gate_pass'] and not raw['failures'] and raw['tracked_unchanged']
assert sha256(seal_path) == pre['seal_sha256']
assert sha256(TASK/'gate.py') == pre['script_sha256'] == 'e129d8e256ece383c450a58cf19ad2306e332fd469da18ed3fb070d3e522d1c2'
assert sha256(TASK/'PLAN.md') == pre['plan_sha256']
assert sha256(TASK/'finalists.json') == pre['execution_manifest_sha256']
assert sha256(pre['source_manifest']) == pre['source_manifest_sha256']
identity_checks = {}
for e in manifest['processors']:
    s = sealed[e['id']]
    assert e['binary'] == s['binary'] and e['binary_sha256'] == s['binary_sha256'] and e['source_sha256'] == s['source_sha256']
    matches = {e['binary']: sha256(e['binary']) == s['binary_sha256']}
    matches.update({p: sha256(p) == h for p, h in s['source_sha256'].items()})
    assert all(matches.values())
    identity_checks[e['id']] = matches

summary, all_pids = {}, []
for name, row in raw['processors'].items():
    acquisitions = row['acquisitions']
    assert len(acquisitions) == 32
    control_checks, input_checks, restored_controls = [], [], []
    normalized_errors, physical_errors = [], []
    for case, a in acquisitions.items():
        cfg = a['configuration']
        mode = cfg['mode']
        all_pids.append(a['worker_pid'])
        initial = {**defaults, 'Formant': cfg.get('formant', 0)}
        group_requests = [{key: item['requested'] for key, item in group.items()} for group in a['control_readbacks']]
        expected_groups = [initial]
        if mode == 'transitions':
            expected_groups += [{'Formant': f} for f in sequence]
        elif mode in ['state_aged', 'state_continuation', 'state_fresh_controls']:
            expected_groups += [{**defaults, 'Formant': -3}]
            if mode == 'state_aged':
                expected_groups += [{**defaults, 'Formant': 12}]
        assert group_requests == expected_groups, (name, case, group_requests)
        control_checks.append({'case': case, 'all_physical_requests_match_predeclared_recipe': True})
        for group in a['control_readbacks']:
            for item in group.values():
                normalized_errors.append(abs(item['normalized_readback']-item['normalized_requested']))
                physical_errors.append(abs(item['physical_readback']-item['requested']))
                assert item['within_tolerance']
        fixture = 'transitions' if mode == 'transitions' else 'history' if mode == 'history' else 'probe'
        assert a['input_sha256'] == raw['fixtures'][fixture]['sha256']
        assert a['output']['frames'] == raw['fixtures'][fixture]['frames']
        assert a['output']['finite'] and a['status'] == 'complete'
        for key in ['prefix', 'dirty_history']:
            assert a.get(key, {'finite': True})['finite']
        input_checks.append({'case': case, 'fixture': fixture, 'exact_input_hash_and_output_length': True})
        if mode.startswith('state'):
            snapshot = a.get('immediate_restored_snapshot', a.get('after_process_snapshot'))
            expected = [2/3, .5, 9/24, 0, 0, 0, 1, 0]
            assert all(abs(actual-want) <= 1e-6 for actual, want in zip(snapshot['normalized'][:8], expected))
            assert snapshot['program'] == 3 and snapshot['normalized'][10] == .5
            restored_controls.append({'case': case, 'output_controls_match_isolated_minus3': True, 'program_3_and_preset_3_preserved': True})
        worker_path = TASK/'finalists-once'/name/case/'worker.json'
        assert json.loads(worker_path.read_text()) == a
    assert {a['reported_latency_samples'] for a in acquisitions.values()} == {2417}
    assert row['transitions']['replay']['byte_equal']
    assert all(row['history'][str(f)]['replay']['byte_equal'] for f in formants)
    assert all(row['mains_reset'][str(f)][key]['byte_equal'] for f in formants for key in ['aged_reset_vs_fresh', 'aged_reset_replay'])
    assert all(row['state'][key]['byte_equal'] for key in ['aged_restore_vs_fresh_chunk', 'aged_restore_replay', 'aged_restore_vs_fresh_controls'])
    transition = acquisitions['transitions-main']['output']
    summary[name] = {
        'binary': row['identity']['binary'], 'binary_sha256': row['identity']['binary_sha256'],
        'acquisitions': len(acquisitions), 'expectations': row['expectations'],
        'reported_latency_samples_all_acquisitions': 2417,
        'control_audit': control_checks, 'input_audit': input_checks,
        'restored_state_control_audit': restored_controls,
        'maximum_normalized_readback_error': max(normalized_errors),
        'maximum_physical_readback_error_across_units_descriptive': max(physical_errors),
        'transition_peak': transition['peak'], 'transition_rms': transition['rms'],
        'whole_transition_max_adjacent_sample_step': transition['max_adjacent_step'],
        'largest_exact_event_boundary_step': max(x['exact_boundary_step'] for x in row['transitions']['boundaries']),
        'largest_adjacent_step_within_event_plusminus128_frames': max(x['max_adjacent_step_256_frames'] for x in row['transitions']['boundaries']),
        'startup_2048': transition['startup_2048'],
        'long_gap_last4096_peak_by_formant': {f: h['gaps'][2]['last4096']['peak'] for f, h in row['history'].items()},
        'tail_last4096_peak_by_formant': {f: h['gaps'][3]['last4096']['peak'] for f, h in row['history'].items()},
        'state': row['state'],
    }
assert len(all_pids) == 96 and len(set(all_pids)) == 96
assert len(list((TASK/'finalists-once').glob('*/*/worker.json'))) == 96
assert not list((TASK/'finalists-once').rglob('failure.json'))
tracked_after_export = {p: sha256(p) == h for p, h in raw['tracked_before'].items()}
assert all(tracked_after_export.values())

cal_path = DEST/'agent089-report.json'
cal = json.loads(cal_path.read_text())
assert cal['pass']
calibration = {'source': str(cal_path), 'source_sha256': sha256(cal_path),
               'ownership': 'Agent089 independently measured neutral-impulse calibration; Agent092 did not render calibration or apply compensation',
               'B088': cal['known_source_B088_calibration'],
               'finalists': {name: cal['candidates'][name]['calibration'] for name in ids}}
assert all(calibration['finalists'][name]['reported_latency_samples'] == 2417 and calibration['finalists'][name]['measured_peak_delay_samples'] == [2419, 2419] for name in ids)

partial = json.loads((TASK/'preflight-001/report.json').read_text())
interruption = json.loads((TASK/'preflight-001/interruption.json').read_text())
bpre_path = TASK/'preflight-002/report.json'
bpre = json.loads(bpre_path.read_text())
correction_path = TASK/'checkpoint-latency-correction.json'
correction = json.loads(correction_path.read_text())
assert sha256(correction['original_checkpoint']) == correction['original_checkpoint_sha256']
assert sha256(correction['corrected_checkpoint']) == correction['corrected_checkpoint_sha256']
assert sha256(correction['original_checkpoint_json']) == correction['original_checkpoint_json_sha256']

report = {
    'agent': '092', 'status': 'completed_once', 'created_utc': datetime.now(timezone.utc).isoformat(),
    'objective': 'Actual same-instance isolated-formant transitions, gap/re-acquisition, mains-reset and edited-preset serialized-state functional behavior',
    'pass': raw['gate_pass'], 'finalist_campaign_execution_count': 1,
    'finalist_native_acquisitions': 96, 'expected_acquisitions_per_finalist': 32,
    'hidden_retries': False, 'threshold_changes': False, 'candidate_or_recipe_changes_after_final_rendering': False,
    'unchanged_gate_script': {'path': str(TASK/'gate.py'), 'sha256': sha256(TASK/'gate.py')},
    'predeclared_plan': {'path': str(TASK/'PLAN.md'), 'sha256': sha256(TASK/'PLAN.md'), 'text': (TASK/'PLAN.md').read_text()},
    'pre_render_verification': pre, 'postrun_candidate_identity_checks': identity_checks,
    'postrun_tracked_identity_checks': tracked_after_export,
    'run': {'command': ['/private/tmp/voxshift-formant-env/bin/python', '-B', str(TASK/'gate.py'), '--manifest', str(TASK/'finalists.json'), '--output', str(TASK/'finalists-once')],
            'exec_command_timeout_ms': 900000, 'exit_code': 0, 'raw_report': str(raw_path), 'raw_report_sha256': sha256(raw_path),
            'log': str(TASK/'finalists-once.log'), 'log_sha256': sha256(TASK/'finalists-once.log')},
    'candidates': summary, 'full_gate': raw, 'independent_calibration_context': calibration,
    'preserved_preflight_interruption': {'details': interruption, 'partial_report': partial,
                                         'original_preflight_status': 'incomplete; no whole-original or complete-preflight gate pass; no original acquisition repeated'},
    'independent_first_B088_preflight': {'report': str(bpre_path), 'sha256': sha256(bpre_path),
                                         'pass': bpre['gate_pass'], 'acquisitions': 32,
                                         'reported_latency_samples_all_32': 2417,
                                         'relationship': 'First B088 acquisition; no original acquisition repeated or replaced'},
    'checkpoint_prose_correction': correction,
    'limits': ['48 kHz / 128-frame desktop native ABI functional scope only.',
               'Event boundary steps, whole-output peaks, startup and silence residuals are descriptive; no audibility or continuity threshold was declared.',
               'Mains-off/on and chunk restore are reset paths; state chunks do not preserve live audio history. The first process after chunk restore resets DSP.',
               '2048 and 4096 in startup statistics denote observation-window sizes, not reported or calibrated latency.',
               'Inherited early startup output and nonzero silent-gap/tail residuals are retained, without zeroing or trimming.',
               'No reference-fidelity, listener, hardware, resource, deployment or promotion verdict follows from this functional pass.',
               'No private F400 manifest or audio, reserved input, vendor binary or vendor processing was accessed. No install or publication.'],
}

json_target = DEST/'agent092-report.json'
md_target = DEST/'agent092-report.md'
assert not json_target.exists() and not md_target.exists()
write_json(TASK/'agent092-report.json', report)
write_json(json_target, report)
lines = ['# F400 native transitions, reset and history', '',
         'S003, S007 and R067 each completed the unchanged, predeclared 32-acquisition native gate once: 96 acquisitions at 48 kHz / 128 frames. All outputs and prefixes were finite; explicit controls/readbacks, named fresh replays, mains-off/on reset against fresh output, edited-preset chunk restoration and fresh-state output comparisons passed. All 22 tracked identities and exact finalist source/binary maps remained unchanged.', '',
         'One continuous instance traversed `0,-12,+12,0,-3,+3,0,+12,-12,0,+3,-3,0`. Each of the five formants also received 0.128-, 1.024- and 4.096-second silence gaps with re-acquisition. No warmup, startup or tail was discarded. DSP Lab supplied float32 child transport, signal/RMS/dB primitives, workspaces and provenance; existing own-plugin ABI helpers supplied lifecycle/process/chunk semantics.', '',
         '| Exact binary | Finite / replay / reset / state | Peak | Whole max adjacent step | Max exact event step | Max event-neighborhood step |',
         '|---|---|---:|---:|---:|---:|']
for name, s in summary.items():
    lines.append(f"| {name} | Pass | {s['transition_peak']:.9g} | {s['whole_transition_max_adjacent_sample_step']:.9g} | {s['largest_exact_event_boundary_step']:.9g} | {s['largest_adjacent_step_within_event_plusminus128_frames']:.9g} |")
lines += ['',
          'All 96 acquisitions reported 2,417 samples of latency. Agent089 separately measured a 2,419-sample neutral wet peak for each exact finalist and B088; Agent092 applied no compensation and performed no calibration render. The 2,048-frame startup observation window is not a latency assertion.', '',
          'All three transition recipes first produced nonzero output at frame 34, with the same first-2,048-frame peak of 0.0061547603. After each 4.096-second silent gap, the last-4,096-frame peak was 0.0000017783607 at every formant. Trailing-window peaks ranged from 0.0000033568531 to 0.0000072112562. These inherited startup/tail observations and every per-event/gap/re-acquisition value remain in JSON; no audibility or quality verdict is inferred.', '',
          'Mains-off/on matched fresh output byte-for-byte at -12/-3/0/+3/+12. Aged-instance chunk restoration matched fresh chunk restoration and fresh reset controls exactly. Edited program 3, all eleven normalized values and immediate chunk bytes restored exactly. Restored output differed from uninterrupted continuation, consistent with the own SDK resetting audio history on the first process after state load.', '',
          'Preflight-001 remains incomplete: a mistaken 1,000 ms parent timeout interrupted original testing after two finite, identical transition acquisitions. It was not rerun or replaced and has no complete-original gate pass. The independent first B088 preflight completed its 32 acquisitions. The original checkpoint prose incorrectly said B088 reported 2,048; the original Markdown/hash and checkpoint JSON are preserved, and a separate correction records the existing 2,417-sample metadata in all 32 B088 acquisitions. No rerender was used for that correction.', '',
          'The JSON retains exact identities, complete native scalar results, control/input audits, failures/interruption, unchanged script/plan hashes and correction provenance. Functional scope only: no sonic-equivalence, listening, hardware, deployment or promotion claim. No private F400 or vendor audio/binary access, tuning, installation or publication.']
text = '\n'.join(lines)+'\n'
(TASK/'agent092-report.md').write_text(text)
md_target.write_text(text)
write_json(TASK/'final-export-inventory.json', {'agent092_report_json': {'path': str(json_target), 'sha256': sha256(json_target)},
                                              'agent092_report_md': {'path': str(md_target), 'sha256': sha256(md_target)},
                                              'audit_script_sha256': sha256(__file__), 'native_acquisitions': 96, 'pass': True})
print(json.dumps({'pass': True, 'native_acquisitions': 96, 'json': str(json_target), 'json_sha256': sha256(json_target), 'md': str(md_target), 'md_sha256': sha256(md_target)}))
