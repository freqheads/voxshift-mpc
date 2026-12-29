"""Summarize retained native47 scalar JSON after the coordinator announces exit.

This reads only its explicit result JSON. No imports of execution adapters,
reference rows, media, traces, native libraries, generators or native tools.
It does not assign a sonic pass, fit outputs or combine natural cases.
"""
from pathlib import Path
import argparse
import hashlib
import json

ROLES = ('api-old-global', 'refined-global')
NATURAL = [f'splice-{i:02d}' for i in range(1, 7)] + ['vocal-0', 'vocal-1']
WITNESSES = ['equal20-Fs44100-F0220-phase0','equal20-Fs44100-F0220-phase025',
             'equal5-Fs22050-F0800-phase0','equal5-Fs22050-F0800-phase025']
CONTROLS = ['steady220','identity-am220']
EXPECTED = NATURAL + WITNESSES + CONTROLS
COUNTERS = ('model_updates','model_failures','table_generation','target_table_updates','phase_table_size',
            'capture_schedule_attempts','capture_schedule_commits','capture_schedule_failures','capture_schedule_missed_busy')
STATES = ('render_eligible','render_confirmed','render_active','model_valid','voiced_weight')


def require(value, message):
    if not value:
        raise ValueError(message)


def identity(path):
    raw = path.read_bytes()
    return dict(path=str(path.resolve()),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw))


def distribution_tail(value):
    return {key:value[key] for key in ('count','minimum','maximum','percentiles') if key in value}


def delta(before, after):
    if isinstance(before, (int,float)) and not isinstance(before,bool) and isinstance(after,(int,float)) and not isinstance(after,bool):
        return after - before
    return None


def counter_deltas(before, after):
    return {name:dict(baseline=before.get(name),candidate=after.get(name),
                     candidate_minus_baseline=delta(before.get(name),after.get(name)))
            for name in sorted(set(before) | set(after))}


def state_events(role):
    trace = role.get('trace',{})
    return trace.get('native_prefix_events',trace.get('full_trace_events',{}))


def role_scalars(role):
    stems = role['original_prefix']
    correction = stems['correction_pre_drive_wet_minus_dry']
    events = state_events(role)
    columns = role.get('scalar_trace_columns',{})
    return dict(original_prefix=stems,
        correction_energy_sum_squared_samples=correction['rms']**2 * correction['frames'] * 2,
        wet_adjacent_step=role.get('wet_adjacent_step'),
        render_events={name:events[name] for name in (*STATES,'voiced_weight_exact_zero','voiced_weight_positive_to_exact_zero') if name in events},
        scalar_states={name:columns[name] for name in STATES if name in columns},
        model_table_counter_summaries={name:columns[name] for name in COUNTERS if name in columns},
        counter_reset_markers=events.get('counter_reset_markers'),
        counter_scope='Counter maxima and changes are retained as such; no maximum is silently relabeled as an uncensored event count.',
        partial_prefix_supports=role.get('partial_prefix_supports',{}), framing_suffix=role.get('framing_suffix'),
        identity_guard=role.get('identity_guard'))


def envelope_summary(case):
    result = {}
    increases = []
    for width, envelope in case['envelopes'].items():
        report = {key:envelope[key] for key in ('window_frames','actual_window_ms','total_full_windows',
            'union_loss_count','union_neighbor_window_count','unassessed_partial_prefix_frames')}
        report['roles'] = envelope['roles']
        report['tail_deltas'] = {}
        a,b = (envelope['roles'][role] for role in ROLES)
        for metric in ('wet_relative_level_change_absolute_db','output_relative_level_change_absolute_db'):
            report['tail_deltas'][metric] = {}
            for group in ('all','union_loss_neighbors','outside_union_loss_neighbors'):
                before,after = a[metric][group],b[metric][group]
                pairs = {}
                for label,x,y in (('p99',before.get('percentiles',{}).get('99'),after.get('percentiles',{}).get('99')),
                                  ('maximum',before.get('maximum'),after.get('maximum'))):
                    pairs[label] = dict(baseline=x,candidate=y,candidate_minus_baseline=delta(x,y))
                    if group == 'all' and x is not None and y is not None and y > x:
                        increases.append(dict(window_frames=int(width),actual_window_ms=envelope['actual_window_ms'],
                            metric=metric,tail=label,baseline=x,candidate=y,candidate_minus_baseline=y-x,
                            description='Larger unfitted absolute adjacent relative-level-change tail; descriptive potential regression.'))
                report['tail_deltas'][metric][group] = pairs
        result[width] = report
    return result,increases


def pitch_summary(roles):
    paired = {role:roles[role]['paired_reference'] for role in ROLES}
    result = dict(channels={},
        limits=['Reference periodicity is not trueF0. Native centers/supports are unfitted.',
            'Supports overlap8x; repeated samples and run fragments are correlated, not unique duration.',
            'Independent confirmed_hz-vs-reference and selected-correct AND render_confirmed masks were not retained.',
            'Only exactly named confirmation joints below are available; confirmation marginals cannot supply missing intersections.'])
    for channel in ('0','1'):
        before,after = (paired[role]['channels'][channel] for role in ROLES)
        require(before['reference_counts']==after['reference_counts'],'Reference accounting differs across roles')
        item = dict(reference_counts=before['reference_counts'],groups={},confirmation_marginals={})
        for name in ('all_reference_channel','analysis_channel_matched'):
            a,b = before['groups'][name],after['groups'][name]
            item['groups'][name] = dict(
                center_observations={role:paired[role]['channels'][channel]['groups'][name]['center_observations'] for role in ROLES},
                repeated_support_sample_observations={role:paired[role]['channels'][channel]['groups'][name]['repeated_support_sample_observations'] for role in ROLES},
                center_masks=counter_deltas(a['center_counts'],b['center_counts']),
                repeated_support_masks=counter_deltas(a['repeated_support_mask_counts'],b['repeated_support_mask_counts']),
                paired_support_events={role:paired[role]['channels'][channel]['groups'][name]['paired_support_events'] for role in ROLES})
        for role in ROLES:
            reference = roles[role]['trace']['input_pitch_comparison']['channels'][channel]
            item['confirmation_marginals'][role] = dict(
                reference_counts=reference['reference_counts'], center_states=reference.get('center_states'),
                support_states={key:reference['support_states'][key] for key in
                    ('confirmed_available','render_confirmed','render_eligible','model_valid')},
                independent_joint_confirmed_frequency_error_not_available=True)
        result['channels'][channel] = item
    return result


def summarize(raw, result_identity):
    require(raw['schema']=='voxshift-parabolic47-native-result-v1','Wrong retained result schema')
    cases = raw.get('cases',[])
    require([case['id'] for case in cases]==EXPECTED[:len(cases)],'Observed cases are not the prospective ordered prefix')
    by_id = {case['id']:case for case in cases}
    summary = dict(schema='voxshift-parabolic47-native-scalar-summary-v1',source_result=result_identity,
        retained_status=raw['status'],execute_elapsed_seconds_not_CPU_benchmark=raw.get('execute_elapsed_seconds'),
        owned_workspace_removed=raw.get('owned_workspace_removed'),cases=[],
        natural_case_order=NATURAL,witness_case_order=WITNESSES,control_case_order=CONTROLS,
        scope='Scalar-only extraction after phase exit. All prospective cases remain listed; no overall sonic pass or quality promotion.',
        reference_limits='All inconclusive/final-tail counts remain in per-channel reference_counts; no bridging or F0-truth claim.',
        source_input_or_private_reference_or_audio_or_trace_read=False)
    for name in EXPECTED:
        if name not in by_id:
            summary['cases'].append(dict(id=name,status='not_executed_before_phase_exit',interpretation_blocked=True))
            continue
        case = by_id[name]
        roles = {row['role']:row for row in case.get('roles',[])}
        guards = {role:{key:roles[role].get(key) for key in
            ('trace_pcm_exact','actual_sdk_pcm_exact','original_sdk_pcm_exact','interpretation_blocked')}
            for role in ROLES if role in roles}
        complete = case['status']=='complete' and case.get('interpretation_blocked') is False and set(roles)==set(ROLES)
        item = dict(id=name,status=case['status'],native_rate=case['native_rate'],guards=guards,
            interpretation_blocked=not complete,original_frames=case['original_frames'],framing_zero_frames=case['framing_zero_frames'],
            owned_case_workspace_removed=case.get('owned_case_workspace_removed'),
            capture_statuses=[dict(label=row['label'],status=row['status']) for row in case.get('captures',[])])
        summary['cases'].append(item)
        if not complete:
            item['limit']='Incomplete or blocked case: no signal interpretation produced from partial aggregates.'
            continue
        require(all(roles[role]['trace_pcm_exact'] is True and roles[role]['actual_sdk_pcm_exact'] is True and
                    roles[role]['interpretation_blocked'] is False for role in ROLES) and
                    roles[ROLES[0]]['original_sdk_pcm_exact'] is True,'Complete case has a failed mandatory PCM guard')
        item['roles'] = {role:role_scalars(roles[role]) for role in ROLES}
        item['envelopes'],item['larger_level_change_tails'] = envelope_summary(case)
        events = {role:state_events(roles[role]) for role in ROLES}
        item['eligibility_losses'] = {role:events[role].get('render_eligible',{}).get('active_to_inactive') for role in ROLES}
        item['eligibility_changes'] = {role:roles[role]['scalar_trace_columns']['render_eligible']['changes'] for role in ROLES}
        item['model_table_changes'] = {role:{key:roles[role]['scalar_trace_columns'][key]['changes']
            for key in COUNTERS if key in roles[role]['scalar_trace_columns']} for role in ROLES}
        if name in NATURAL:
            item['pitch_reference'] = pitch_summary(roles)
        else:
            item['known_signal_observations'] = {role:roles[role]['known_signal_observations'] for role in ROLES}
            item['eligibility_loss_limit'] = 'A missing loss count is unavailable in retained scalars, not zero; actual active-frame counts and state changes remain reported.'
    summary['complete_case_count'] = sum(not c['interpretation_blocked'] for c in summary['cases'])
    summary['all14_complete_measurements'] = summary['complete_case_count']==14 and raw['status']=='all14_native_cases_actual_two_sdk_trace_guards_and_unfitted_aggregates_complete'
    return summary


def fmt(value):
    return 'unavailable' if value is None else f'{value:.6g}' if isinstance(value,float) else str(value)


def transition(before,after):
    return fmt(before)+' → '+fmt(after)


def markdown(summary):
    lines=['# Native47 scalar observations','',f"Retained phase status: `{summary['retained_status']}`. Complete measurements: {summary['complete_case_count']}/14.",
        '', 'Each arrow is API-old-global → refined-global. These are individual observations, without an overall sonic verdict. Wall elapsed time is not a CPU benchmark.',
        '', '## All eight natural originals','',
        '| Original | Window | Wet/source change p99 (maximum), dB | Final/source change p99 (maximum), dB | Eligibility losses |',
        '|---|---:|---|---|---|']
    for case in summary['cases'][:8]:
        if case['interpretation_blocked']:
            lines.append(f"| {case['id']} | unavailable | {case['status']} | interpretation blocked | unavailable |")
            continue
        for envelope in case['envelopes'].values():
            values=[]
            for metric in ('wet_relative_level_change_absolute_db','output_relative_level_change_absolute_db'):
                tails=envelope['tail_deltas'][metric]['all']
                values.append(transition(tails['p99']['baseline'],tails['p99']['candidate'])+' ('+
                    transition(tails['maximum']['baseline'],tails['maximum']['candidate'])+')')
            losses=case['eligibility_losses']
            lines.append(f"| {case['id']} | {fmt(envelope['actual_window_ms'])} ms | {values[0]} | {values[1]} | {transition(losses[ROLES[0]],losses[ROLES[1]])} |")
    lines+=['','Larger tails are retained in `larger_level_change_tails` per original; no case is omitted because a metric worsens. The JSON also preserves union-loss-neighbor partitions, partial supports, correction energy, and all model/table counter changes.',
        '', '## Native reference centers, analysis-channel matched','',
        '| Original/channel | Reference conclusive / inconclusive / tail rows | Matched centers | Selected within100c | Selected near octave | Raw-within100 ∩ selected-octave ∩ render-confirmed |',
        '|---|---|---|---|---|---|']
    for case in summary['cases'][:8]:
        if case['interpretation_blocked']:
            continue
        for channel,data in case['pitch_reference']['channels'].items():
            counts=data['reference_counts']
            group=data['groups']['analysis_channel_matched']
            masks=group['center_masks']
            tail=counts.get('inconclusive_final_tail_records',0)
            stats=[]
            for name in ('selected_within100_reference','selected_near_octave_reference',
                         'raw_within100_and_selected_near_octave_and_render_confirmed'):
                stats.append(transition(masks[name]['baseline'],masks[name]['candidate']))
            exposure=group['center_observations']
            refs=f"{counts.get('high_confidence_active_periodicity',0)} / {counts.get('inconclusive',0)} / {tail}"
            lines.append(f"| {case['id']}/{channel} | {refs} | {transition(exposure[ROLES[0]],exposure[ROLES[1]])} | {' | '.join(stats)} |")
    lines+=['','The last column is exactly the named three-way joint mask, not all confirmed-frequency errors. Independent confirmed-frequency agreement and selected-correct ∩ render-confirmed were not retained. Private periodicity references are not trueF0. Overlapping support counts/run fragments are correlated and are not unique durations.',
        '', '## Four harmonic witnesses and two controls','',
        '| Case | Rate | Render-eligible original frames | Correction RMS | Final target-basis first projection, L |',
        '|---|---:|---|---|---|']
    for case in summary['cases'][8:]:
        if case['interpretation_blocked']:
            lines.append(f"| {case['id']} | {case.get('native_rate','unavailable')} | {case['status']} | interpretation blocked | unavailable |")
            continue
        known=case['known_signal_observations']
        a,b=(known[role] for role in ROLES)
        active=[known[role]['parts']['whole_original']['state_counts']['render_eligible'] for role in ROLES]
        corrections=[case['roles'][role]['original_prefix']['correction_pre_drive_wet_minus_dry']['rms'] for role in ROLES]
        target=[known[role]['projection_support']['stems']['output'][0][0] for role in ROLES]
        lines.append(f"| {case['id']} | {case['native_rate']} | {transition(*active)} | {transition(*corrections)} | {transition(*target)} at {fmt(a['nominal_output_basis_hz'])} Hz |")
    lines+=['','Projections are unfitted finite rectangular-window observations with leakage. Intended110/400Hz bases do not turn an internal tracker octave into an output-octave conclusion. 22.05kHz is supplemental native SDK evidence. Identity guards and body/tail model/eligibility/correction details remain in JSON.',
        '', 'No private input/reference rows, audio, traces, native tools or new runs were read or launched by this scalar summarizer.','']
    return '\n'.join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--result',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    require(not args.output.exists(),'Fresh scalar summary output required')
    result_id=identity(args.result)
    raw=json.loads(args.result.read_text())
    summary=summarize(raw,result_id)
    require(identity(args.result)==result_id,'Result changed during scalar-only summary')
    args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    (args.output/'README.md').write_text(markdown(summary))
    print(json.dumps(dict(summary=identity(args.output/'summary.json'),report=identity(args.output/'README.md'),
        complete_cases=summary['complete_case_count'],source_result=result_id)))


if __name__=='__main__':
    main()
