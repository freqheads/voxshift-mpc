def apply_gate(candidate, rate, context):
    """Apply only the frozen plugin's stated broad-band/harmonic inequalities."""
    raw = band_values(candidate,rate)
    indices = [r['stft_index'] for r in context['complete_windows']]
    assert raw.shape[2] == context['stft_total_windows']
    cdb = raw[:,:,indices]
    rdb = np.asarray(context['reference_band_db'])
    active_band = np.asarray(context['active_band'],bool)
    delta = cdb-rdb
    active_window = np.asarray([r['active'] for r in context['complete_windows']],bool).T
    scored = active_band & active_window[np.newaxis,:,:]
    inactive = ~active_band & active_window[np.newaxis,:,:]
    ceiling = np.maximum(rdb+.5,-80.)
    inactive_margin = cdb-ceiling
    failures=[]
    channels=[]
    for channel in range(2):
        vals=delta[:,channel,:][scored[:,channel,:]]
        absolute=np.abs(vals)
        stats={'channel':channel,'active_cells':len(vals),'inactive_cells':int(inactive[:,channel,:].sum()),
               'active_rms_delta_db':float(np.sqrt(np.mean(vals*vals))) if len(vals) else None,
               'active_p99_absolute_delta_db':float(np.quantile(absolute,.99,method='linear')) if len(vals) else None,
               'active_max_absolute_delta_db':float(np.max(absolute)) if len(vals) else None,
               'inactive_max_margin_db':float(np.max(inactive_margin[:,channel,:][inactive[:,channel,:]])) if inactive[:,channel,:].any() else None}
        for name,limit in [('active_rms_delta_db',.1),('active_p99_absolute_delta_db',.3),('active_max_absolute_delta_db',.5)]:
            if stats[name] is not None and stats[name]>limit:
                failures.append({'gate':name,'channel':channel,'actual':stats[name],'limit':limit})
        channels.append(stats)
    for band,channel,window in np.argwhere(scored & (np.abs(delta)>.5)):
        failures.append({'gate':'active_cell_delta_db','band':int(band),'channel':int(channel),'window':int(window),
                         'actual':float(delta[band,channel,window]),'limit':.5})
    for band,channel,window in np.argwhere(inactive & (inactive_margin>0)):
        failures.append({'gate':'inactive_band_added_energy','band':int(band),'channel':int(channel),'window':int(window),
                         'candidate_db':float(cdb[band,channel,window]),'ceiling_db':float(ceiling[band,channel,window]),
                         'margin_db':float(inactive_margin[band,channel,window])})
    broadband_pass=not failures
    harmonics=[]
    h=context['harmonics']
    if h['applicable']:
        for region in h['regions']:
            for frozen in region['channels']:
                channel=frozen['channel']
                levels=harmonic_levels(np.asarray(candidate,np.float64),h['frequency_hz'],rate,
                    start_frame=region['start_frame'],stop_frame=region['stop_frame'],max_harmonics=h['max_harmonics'],channel=channel)
                assert len(levels)==len(frozen['reference_db'])
                deltas=np.asarray(levels)-np.asarray(frozen['reference_db'])
                # Harmonic API levels use 20log10 amplitude; squared amplitudes have the same dB value.
                caps=np.maximum(np.asarray(frozen['reference_db'])+.5,-80.)
                for index,(value,active) in enumerate(zip(deltas,frozen['active'])):
                    if active and abs(value)>.25:
                        failures.append({'gate':'active_harmonic_delta_db','region':region['name'],'channel':channel,
                                         'harmonic':index+1,'actual':float(value),'limit':.25})
                    elif not active and levels[index]>caps[index]:
                        failures.append({'gate':'inactive_harmonic_added_energy','region':region['name'],'channel':channel,
                                         'harmonic':index+1,'candidate_db':levels[index],'ceiling_db':float(caps[index])})
                harmonics.append({'region':region['name'],'channel':channel,'candidate_db':levels,'delta_db':deltas.tolist(),
                                  'inactive_ceiling_db':caps.tolist(),'active':frozen['active']})
    cells=[]
    for band,channel,window in np.argwhere(scored):
        cells.append({'band':int(band),'channel':int(channel),'window':int(window),
            'start_frame':context['complete_windows'][window]['start_frame'],
            'reference_db':float(rdb[band,channel,window]),'candidate_db':float(cdb[band,channel,window]),
            'delta_db':float(delta[band,channel,window])})
    worst=sorted(cells,key=lambda cell:abs(cell['delta_db']),reverse=True)[:20]
    worst_inactive=[]
    for band,channel,window in np.argwhere(inactive):
        worst_inactive.append({'band':int(band),'channel':int(channel),'window':int(window),
            'start_frame':context['complete_windows'][window]['start_frame'],
            'reference_db':float(rdb[band,channel,window]),'candidate_db':float(cdb[band,channel,window]),
            'ceiling_db':float(ceiling[band,channel,window]),'margin_db':float(inactive_margin[band,channel,window])})
    worst_inactive=sorted(worst_inactive,key=lambda cell:cell['margin_db'],reverse=True)[:20]
    return {'channels':channels,'candidate_band_db':cdb.tolist(),'raw_band_delta_db':delta.tolist(),
            'inactive_ceiling_db':ceiling.tolist(),'inactive_margin_db':inactive_margin.tolist(),
            'active_window':active_window.tolist(),'scored_active_cells':scored.tolist(),'scored_inactive_cells':inactive.tolist(),
            'worst_active_cells':worst,'worst_inactive_cells':worst_inactive,'harmonics':harmonics,
            'broadband_pass':broadband_pass,'designated_grid_harmonic_pass':not any('harmonic' in row['gate'] for row in failures) if h['applicable'] else None,
            'failures':failures,'pass':not failures}