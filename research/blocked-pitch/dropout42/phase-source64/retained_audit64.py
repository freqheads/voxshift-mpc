"""Independent retained-ledger/artifact audit of the single attribution64 run.

This does not rerender, read listening keys, recover deleted traces, or score
listening/deadline acceptance. Trace-derived hashes and direct-clock witnesses
are checked for consistency against the frozen prospective plan and each other.
"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json


ROOT = Path(__file__).resolve().parents[4]
OWN = ROOT / 'evidence/blocked-pitch/dropout42'
RESULT = OWN / 'phase-source64-attribution-run01/result.json'
OUT = OWN / 'phase-source64-attribution-independent-review01.json'
EXPECTED = '22345bccaface20ce85e5af9d7aad193e448551a8aa5ed36ce9992b4149fc6f6'


def identity(path):
    path = Path(path)
    return dict(path=str(path), sha256=sha256(path), bytes=path.stat().st_size)


def main():
    assert sys.flags.isolated and sys.dont_write_bytecode
    assert not OUT.exists() and sha256(RESULT) == EXPECTED
    r = json.loads(RESULT.read_text())
    p = json.loads(Path(r['plan']['path']).read_text())
    checks = []

    def check(ok, label, **context):
        checks.append(dict(label=label, passed=bool(ok), **context))

    check(r['plan'] == identity(r['plan']['path']), 'frozen plan identity')
    bound = p['inputs'] + p['prerequisites'] + [p[k] for k in
        ('recipe', 'composition', 'observer_amendment', 'gate_helper', 'probe')]
    check(all(identity(x['path']) == x for x in bound), 'bound source and prerequisite identities')
    check(r['status'] == 'full_attribution_complete_all_failures_retained'
          and r['all_structural_checks_passed'] and not r['failures'], 'completed structural status')
    check(len(r['checks']) == 193 and all(x['passed'] for x in r['checks']), 'all193 recorded checks pass')
    check(not r['keys_accessed'] and not r['device_action'] and not r['CPU_timing_scored'], 'declared task boundary')
    check([len(p[k]) for k in ('common_columns', 'birth_pair_columns', 'source_pair_columns')] == [141,155,149],
          'factorized field counts')
    check(len(r['builds']) == 8 and {x['id'] for x in r['builds']} ==
          {a+'-'+str(b) for a in ('00','10','01','11') for b in (0,1)}, 'exact eight builds')
    for b in r['builds']:
        role, trace = b['id'].split('-')
        check(b['returncode'] == 0 and '-O2' in b['argv'] and '-fno-fast-math' in b['argv']
              and '-DVOXSHIFT_REENTRY56_TRACE='+trace in b['argv']
              and '-DVOXSHIFT_TEST_BIRTH_C1_PHASE61='+role[0] in b['argv']
              and '-DVOXSHIFT_TEST_GENERATION_SOURCE_CLOCK='+role[1] in b['argv']
              and b['dependencies']['selected_shared_pin'] == '58b0d3df78611089b80d910fad3a3295360c69d2'
              and b['dependencies']['all_shared_in_role_snapshot']
              and b['dependencies']['no_live_root_or_borrowed_mpc_support'], 'actual compiler/dependency recipe', build=b['id'])

    roots = [r['owned_workspace']]
    counts = {}
    for group, expected_count in (('cases',16), ('synthetic',8), ('contracts',12)):
        cells = r[group]
        counts[group] = sum(len(c['captures']) for c in cells)
        check(counts[group] == expected_count, 'capture group accounting', group=group)
        for cell in cells:
            roots.append(cell['owned_workspace'])
            expected = [(a, b) for a in ('00','10','01','11') for b in
                        ((False,True) if group == 'cases' else ((True,) if group == 'synthetic' else (False,)))]
            check(Counter((q['role'],q['trace']) for q in cell['captures']) == Counter(expected),
                  'each fixed capture once', group=group, case=cell['id'])
            for q in cell['captures']:
                m = q['metadata']
                check(q['valid'] and q['TRACE0_clean'] and m['rate']==44100 and m['block']==128
                      and m['latency_samples']==0 and not m['timed']
                      and m['generation_source_clock_enabled']==int(q['role'][1])
                      and m['source_clock_sidecar_columns']==31 and m['trace_column_count']==169
                      and m['analysis_band_hz']==[70,15000]
                      and m['minimum_render_pitch_hz']==110 and not m['production_header_instrumented'],
                      'actual metadata boundary', group=group, case=cell['id'], role=q['role'], trace=q['trace'])
            if group == 'contracts':
                check(len({q['PCM_sha256'] for q in cell['captures']})==1,
                      'contract PCM equal across four roles', case=cell['id'])
                continue
            baseline = cell['roles']['00']
            if group == 'cases':
                ref = p['references'][cell['id']]
                check(baseline['PCM_sha256']==ref['state']['complete_PCM_sha256']
                      and baseline['all169_sha256']==ref['state']['all169_hash'], 'retained baseline fullPCM/all169 bridge', case=cell['id'])
                for q in (v for v in cell['captures'] if v['role']=='00'):
                    actual = {k:v for k,v in q['metadata'].items() if k not in
                              ('generation_source_clock_enabled','source_clock_sidecar_columns')}
                    expected = next(v['metadata'] for v in ref['captures'] if v['trace']==q['trace'])
                    check(actual == expected, 'retained same-TRACE metadata bridge', case=cell['id'], trace=q['trace'])
                for role in cell['roles']:
                    check(len({q['PCM_sha256'] for q in cell['captures'] if q['role']==role})==1,
                          'TRACE0/1 PCM bridge', case=cell['id'], role=role)
            for role, state in cell['roles'].items():
                check(all(state[k]==baseline[k] for k in
                          ('common_hash','tables','entry_frames','birth_count','source_hz_hash','gate_reasons')),
                      'all-role common tracker/geometry/table/gate equality', case=cell['id'], role=role)
                clock=state['clocks']; gate=state['gate_reasons']
                check(not any(state['safety'].values()) and state['readonly_stems_exact']
                      and clock['recurrence_passed'] and clock['schema_pass'] and not clock['errors']
                      and clock['consecutive_pre_post_snapshots_exact'] and clock['maximum_increment_absolute_error']==0
                      and clock['no_elapsed_time_reconstruction'] and gate['eligibility_reconstruction_exact']
                      and gate['mismatch_count']==0, 'direct witnesses and gate consistency', case=cell['id'], role=role)
                check(set(gate['per_reason']) == {'eligible','confirmed_below_floor','confirmed_above_1000',
                      'confirmed_nonfinite','unconfirmed'} and
                      sum(v['transport_frames'] for v in gate['per_reason'].values())==cell['input']['frames'] and
                      sum(v['body_frames'] for v in gate['per_reason'].values())==cell['input']['body_frames'],
                      'complete five-reason partition', case=cell['id'], role=role)
                if role[1]=='1':
                    check(clock['initial_reset_phases_zero'] and all(clock['path_counts'][k]>0
                          for k in p['required_nonempty_paths']), 'nonempty source-clock lifecycle', case=cell['id'], role=role)
                if group == 'synthetic':
                    f0 = state['source_F0']
                    check(f0['positive_frames']==f0['frames'] and f0['max_absolute_cents']<=25,
                          'known synthetic source-F0 control', case=cell['id'], role=role)
            for left,right in (('10','00'),('11','01')):
                a,b=cell['roles'][left],cell['roles'][right]
                check(a['birth_pair_hash']==b['birth_pair_hash'] and a['innovation_hash']==b['innovation_hash']
                      and a['clocks']['sidecar_sha256']==b['clocks']['sidecar_sha256'],
                      'birth-only protected hash equality', case=cell['id'], pair=[left,right])
            for left,right in (('01','00'),('11','10')):
                a,b=cell['roles'][left],cell['roles'][right]
                check(a['source_pair_hash']==b['source_pair_hash'] and a['target_reads_hash']==b['target_reads_hash']
                      and a['target_offsets_hash']==b['target_offsets_hash']
                      and a['source_reads_hash']!=b['source_reads_hash']
                      and a['clocks']['observed_phase_differs_global_samples']>0,
                      'source-only protected hashes and actual intervention', case=cell['id'], pair=[left,right])

    check(sum(counts.values())==r['captures_completed']==36, 'total36 captures')
    check(r['owned_workspace_removed'] and r['all_case_workspaces_removed'] and
          len(roots)==8 and all(not Path(x).exists() for x in roots), 'all eight physical scratch roots absent')
    artifacts=[]
    for item in r['audio_exports']:
        file=Path(item['path']); clip,role=file.stem.split('__role'); role=role.split('_')[0]
        cell=next(c for c in r['cases'] if c['id']==clip)
        audio=read_float32_stereo(file,44100)
        pcm=hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()
        check(identity(file)==item and audio.shape==(cell['input']['frames'],2)
              and pcm==cell['roles'][role]['PCM_sha256'] and np.isfinite(audio).all(),
              'full unchanged export bytes/PCM/frames', clip=clip,role=role)
        artifacts.append(dict(file=item,frames=len(audio),PCM_sha256=pcm,peak_lr=np.max(np.abs(audio),axis=0).tolist()))
        del audio
    check(len(artifacts)==8,'all eight exported actual full outputs')
    report=dict(schema='voxshift-phase-source64-independent-retained-audit-v1',recipe=identity(__file__),
        result=identity(RESULT),plan=r['plan'],status='passed_retained_ledger_artifact_review' if all(c['passed'] for c in checks) else 'failed_retained_review',
        checks=checks,failures=[c for c in checks if not c['passed']],counts=counts,export_artifacts=artifacts,
        physical_absent_scratch=roots,no_new_builds_or_captures=True,no_key_access=True,no_CPU_or_listening_acceptance=True,
        limits=['Retained witness/hash audit; deleted full traces are not reconstructed.',
                'Identity/Mix0/Bypass direct-output equality was source-reviewed and retained; no control PCM was retained to remeasure.',
                'Clock midstream reset, rejected capture and control retune paths remain unexercised.',
                'Raw output harmonic observations and mixed continuity tails do not establish pulse repair or production acceptance.'])
    write_json(OUT,report)
    print(json.dumps(dict(receipt=identity(OUT),status=report['status'],checks=len(checks),failures=len(report['failures']))))
    assert not report['failures']


if __name__=='__main__':
    main()
