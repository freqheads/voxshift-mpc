def numeric_report(reference, candidate, frozen_context, rate, policy):
    whole = windowed_residual_metrics(reference, candidate, supports=[(0, len(reference))],
                                     normalization_floor=1e-12, level_floor=1e-12)
    local = windowed_residual_metrics(reference, candidate,
                supports=[(r['start_frame'], r['stop_frame']) for r in frozen_context],
                normalization_floor=1e-4, level_floor=1e-12)
    failures = apply_numeric_policy(whole, local, frozen_context, policy)
    # Raw-jump policy is edgewise, and deliberately distinct from residual edges.
    r64, c64 = np.asarray(reference, np.float64), np.asarray(candidate, np.float64)
    rjump, cjump = np.abs(np.diff(r64, axis=0)), np.abs(np.diff(c64, axis=0))
    raw = []
    for channel in range(2):
        rframes = np.flatnonzero(rjump[:, channel] > .5)
        cframes = np.flatnonzero(cjump[:, channel] > .5)
        raw.append({'channel': channel,
                    'reference_max_fs': float(np.max(rjump[:, channel])),
                    'candidate_max_fs': float(np.max(cjump[:, channel])),
                    'reference_over_0_5fs': [{'right_frame': int(k+1), 'change_fs': float(rjump[k, channel])} for k in rframes],
                    'candidate_over_0_5fs': [{'right_frame': int(k+1), 'change_fs': float(cjump[k, channel])} for k in cframes]})
        for k in cframes[rjump[cframes, channel] <= .49]:
            failures.append({'gate': 'new_raw_jump', 'channel': channel, 'right_frame': int(k+1),
                             'candidate_change_fs': float(cjump[k, channel]), 'reference_change_fs': float(rjump[k, channel])})
    residual = c64-r64
    return {'whole': whole, 'local10ms': local, 'raw_jumps': raw,
            'absolute_residual_quantiles': [
                {'channel': c, 'probabilities': [0, .5, .95, .99, 1],
                 'values_fs': np.quantile(np.abs(residual[:, c]), [0, .5, .95, .99, 1], method='linear').tolist()}
                for c in range(2)],
            'global_waveform_descriptive': compare(r64, c64, rate, offset=0) if len(reference) >= 1024 else None,
            'reference_stats_descriptive': stats(r64), 'candidate_stats_descriptive': stats(c64),
            'failures': failures, 'pass': not failures}