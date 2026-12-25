def apply_numeric_policy(whole, local, frozen_context, policy):
    """Apply the frozen VoxShift scalar policy to generic measurements."""
    failures = []
    def require(gate, actual, limit, *, channel, window=None, absolute=False):
        tested = abs(actual) if absolute else actual
        if tested > limit:
            failures.append({'gate': gate, 'channel': channel, 'window': window,
                             'actual': actual, 'limit': limit, 'absolute': absolute})
    ar = policy['unfitted_arithmetic_gate']
    for m in whole['supports'][0]['channels']:
        c = m['channel']
        m['snr_db'] = None if m['residual_rms_fs'] == 0 else float(-20*np.log10(m['nrms']))
        m['zero_residual'] = m['residual_rms_fs'] == 0
        if m['reference_rms_fs'] >= ar['whole_case_if_reference_rms_at_least']:
            for gate, field, limit, absolute in [
                ('whole_nrms', 'nrms', ar['whole_case_max_nrms_E_over_R'], False),
                ('whole_residual_rms', 'residual_rms_fs', ar['whole_case_max_residual_rms_fs'], False),
                ('whole_peak_error', 'max_abs_error_fs', ar['whole_case_max_absolute_sample_error_fs'], False),
                ('whole_level_delta', 'level_delta_db', ar['whole_case_max_absolute_level_delta_db'], True),
            ]:
                require(gate, m[field], limit, channel=c, absolute=absolute)
        else:
            require('quiet_residual_rms', m['residual_rms_fs'], ar['quiet_case_max_residual_rms_fs'], channel=c)
            require('quiet_peak_error', m['max_abs_error_fs'], ar['quiet_case_max_absolute_sample_error_fs'], channel=c)
        require('whole_peak_increase', m['peak_increase_fs'], .005, channel=c)
        require('whole_dc_difference', m['residual_dc_fs'], 1e-5, channel=c, absolute=True)
        require('adjacent_residual_peak', m['max_adjacent_residual_difference_fs'], .005, channel=c)
    for index, (support, frozen) in enumerate(zip(local['supports'], frozen_context)):
        assert (support['start_frame'], support['stop_frame']) == (frozen['start_frame'], frozen['stop_frame'])
        for m in support['channels']:
            c = m['channel']
            if frozen['active'][c]:
                require('active10ms_nrms', m['nrms'], ar['local_windows']['max_nrms'], channel=c, window=index)
                require('active10ms_adjacent_residual_rms', m['adjacent_residual_rms_fs'], .0005, channel=c, window=index)
            if frozen['active'][c] and m['reference_rms_fs'] >= .001:
                require('active10ms_envelope_delta', m['level_delta_db'],
                        ar['local_windows']['max_absolute_envelope_delta_db_when_reference_rms_at_least_0_001'],
                        channel=c, window=index, absolute=True)
            dropout = frozen['input_active'][c] and m['candidate_rms_fs'] < .001*frozen['input_rms_fs'][c]
            m['baseline_dropout'] = frozen['baseline_dropout'][c]
            m['candidate_dropout'] = bool(dropout)
            m['frozen_active'] = frozen['active'][c]
            m['input_rms_fs'] = frozen['input_rms_fs'][c]
            if dropout and not frozen['baseline_dropout'][c]:
                failures.append({'gate': 'new_active10ms_dropout', 'channel': c, 'window': index,
                                 'actual': m['candidate_rms_fs'], 'limit': .001*frozen['input_rms_fs'][c]})
    return failures