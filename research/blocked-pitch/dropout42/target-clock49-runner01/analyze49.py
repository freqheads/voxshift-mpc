"""Read-only scalar audit of the one completed49 run; never accesses media."""
from pathlib import Path
import json
import math

from dsp_lab.provenance import sha256, write_json


REPO = Path(__file__).resolve().parents[4]
OWN = REPO/'evidence/blocked-pitch/dropout42'
SOURCE = OWN/'target-clock49-run01/result.json'
OUT = OWN/'target-clock49-audit01'
ROLES = ('baseline48','target49-disabled','target49-enabled')


def identity(path):
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def main():
    data = json.loads(SOURCE.read_text())
    plan_path = Path(data['plan']['path'])
    plan = json.loads(plan_path.read_text())
    assert identity(plan_path) == data['plan']
    assert data['status'] == 'single_case_exact_guards_and_descriptive_observations_complete'
    assert data['exact_guards_passed'] and not data['interpretation_blocked'] and data['owned_workspace_removed']
    assert not data['audio_retained'] and not data['dense_trace_retained'] and not data['device_action'] and not data['timing_scored']
    assert len(plan['protected_columns']) == 184 and len(plan['common_columns']) == 196
    assert len(set(data['protected_full_trace_sha256'].values())) == 1
    assert data['common_full_trace_sha256']['baseline48'] == data['common_full_trace_sha256']['target49-disabled']
    assert len(data['captures']) == 6 and len(data['builds']) == 6
    for role in ROLES:
        pair = [row for row in data['captures'] if row['role'] == role]
        assert len(pair) == 2 and all(row['status'] == 'capture_complete' for row in pair)
        assert len({row['pcm_sha256'] for row in pair}) == 1
        if role != 'target49-enabled':
            assert pair[0]['pcm_sha256'] == plan['retained_complete_transport_pcm_sha256']
    obs = data['observations']
    rows = obs['same_frame_rows']
    assert len({row['frame'] for row in rows}) == len(rows)
    births = []
    for row in rows:
        state = row['protected_common_exact_all_roles']
        assert row['frame'] == state['frame'] and set(state) == set(plan['protected_columns'])
        for role in ROLES:
            assert set(row['roles'][role]['changed']) == set(plan['explicitly_changeable_columns'])
        disabled = row['roles']['target49-disabled']['target49']
        assert disabled == dict(h49_new_target_phase=None,h49_old_target_phase=None,h49_clock_available=0.)
        assert all(value is None for value in row['roles']['baseline48']['target49'].values())
        enabled = row['roles']['target49-enabled']['target49']
        assert enabled['h49_clock_available'] == 1.
        if state['h48_new_valid'] == 1. and state['h48_new_capture_sample'] == row['frame']:
            assert enabled['h49_new_target_phase'] == state['output_phase']
            births.append(dict(frame=row['frame'],generation_id=state['h48_new_id']))
    peak_contrasts = []
    for channel in ('l','r'):
        peaks = {row['role']:row for row in obs['peaks'] if row['channel'] == channel}
        for role,peak in peaks.items():
            row = next(row for row in rows if row['frame'] == peak['frame'])
            assert abs(row['roles'][role]['changed']['wet_'+channel]) == peak['absolute_peak']
        baseline,candidate = peaks['baseline48'],peaks['target49-enabled']
        peak_contrasts.append(dict(channel=channel,baseline=baseline,candidate=candidate,
            absolute_change=candidate['absolute_peak']-baseline['absolute_peak'],
            relative_change_percent=100.*(candidate['absolute_peak']/baseline['absolute_peak']-1.),
            change_db=20.*math.log10(candidate['absolute_peak']/baseline['absolute_peak'])))
    projections = {(row['role'],row['event'],row['stem']):row['measurement'] for row in obs['event_projections']}
    event_contrasts = []
    for event in plan['fixed_event_supports']:
        for stem in plan['metric_policy']['stems']:
            baseline = projections[('baseline48',event['id'],stem)]
            assert baseline == projections[('target49-disabled',event['id'],stem)]
            candidate = projections[('target49-enabled',event['id'],stem)]
            for before,after in zip(baseline['channels'],candidate['channels']):
                event_contrasts.append(dict(event=event['id'],stem=stem,channel=before['channel'],
                    baseline_components=before['components'],candidate_components=after['components'],
                    signed_complex_change=[[z[0]-a[0],z[1]-a[1]] for a,z in zip(before['components'],after['components'])],
                    baseline_magnitudes=before['magnitudes'],candidate_magnitudes=after['magnitudes'],
                    signed_magnitude_change=[z-a for a,z in zip(before['magnitudes'],after['magnitudes'])],
                    baseline_residual_rms=before['fixed_basis_residual_rms'],candidate_residual_rms=after['fixed_basis_residual_rms']))
    sparse_contrasts = []
    for stem in ('periodic_l','wet_l','output_l'):
        row = max(rows,key=lambda r:abs(r['roles']['target49-enabled']['changed'][stem]-r['roles']['baseline48']['changed'][stem]))
        before,after = (row['roles'][role]['changed'][stem] for role in ('baseline48','target49-enabled'))
        sparse_contrasts.append(dict(stem=stem,frame=row['frame'],baseline=before,candidate=after,signed_change=after-before,
                                    scope='Maximum only across retained selected sparse frames, never a whole-signal error bound'))
    OUT.mkdir(exist_ok=False)
    report = dict(schema='voxshift-target-clock49-retained-scalar-audit-v1',status='retained_scalar_checks_passed',
        recipe=identity(Path(__file__)),source=identity(SOURCE),plan=identity(plan_path),
        full_trace_guard_receipt_valid=True,full_trace_independently_recomputed=False,
        sparse_frames=len(rows),selected_generation_changes=len(obs['selected_generation_change_frames']),
        exact_capture_birth_anchor_rows=len(births),capture_birth_anchor_failures=0,birth_rows=births,
        peak_contrasts=peak_contrasts,event_contrasts=event_contrasts,event_bases=obs['event_bases'],
        sparse_contrasts=sparse_contrasts,
        conclusions=dict(whole_wet_peak='Small reduction only; a large transition excursion remains.',
            event_55='Small decrease on scripted-down; increase on scripted-up. Raw event coefficients are nonstationary observations, not stationary55Hz truth.',
            gain='All model gain/correlation/reference/source/capture/global fields are protected by the exact full-trace receipt; changing the target clock did not remove their excursion.',
            anchoring='Exactly agrees at all712 retained birth rows; no unobserved birth or every-tick recurrence claim.'),
        limits=['One existing synthetic sine/script, one control setting, production FP, native observer only.',
            'No new renderer, audio decode, fitting, resampling, private listening, reference access, device or CPU measurement.',
            'No harmonic-family energy sum or new acceptance threshold. No event component ratios without a prospective activity gate.',
            'Full scan peaks/full-trace equality are execution receipts; retained sparse rows independently confirm selected values only.',
            'Runner implementation self-audit; source independence was provided by root/lifecycle review. This scalar audit is separate from root execution.',
            'No sonic, production-default, hardware, real-vocal or callback-deadline acceptance.'])
    write_json(OUT/'result.json',report)
    print(json.dumps(dict(status=report['status'],report=identity(OUT/'result.json'),
        peak_change_percent=peak_contrasts[0]['relative_change_percent'],birth_rows=len(births))))


if __name__ == '__main__':
    main()
