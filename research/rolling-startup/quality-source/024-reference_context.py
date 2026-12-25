def reference_context(source, reference, rate, meta, harmonic):
    values = band_values(reference, rate)
    n, hop, edges = settings(rate)
    centers = np.arange(values.shape[2])*hop
    complete = np.flatnonzero((centers-n//2 >= 0) & (centers+n//2 <= len(reference)))
    rows = []
    for index in complete:
        start, stop = int(centers[index]-n//2), int(centers[index]+n//2)
        inp = [rms(source[start:stop,c], dtype=np.float64) for c in range(2)]
        ref = [rms(reference[start:stop,c], dtype=np.float64) for c in range(2)]
        rows.append({'stft_index': int(index), 'center_frame': int(centers[index]),
                     'start_frame': start, 'stop_frame': stop, 'input_rms_fs': inp, 'reference_rms_fs': ref,
                     'active': [i >= 10**(-50/20) or r >= .001 for i,r in zip(inp,ref)],
                     'baseline_snapshots': baseline_flags(meta,start,stop) if meta else []})
    selected = values[:,:,complete]
    thresholds = np.maximum(-80, np.max(selected,axis=0,keepdims=True)-60)
    active = selected >= thresholds
    h = dict(harmonic)
    if harmonic['applicable']:
        h['regions'] = []
        for region in harmonic['regions']:
            start, stop = region['start_frame'], region['stop_frame']
            channel_rows=[]
            for channel in range(2):
                levels = harmonic_levels(np.asarray(reference,np.float64), harmonic['frequency_hz'],rate,
                    start_frame=start,stop_frame=stop,max_harmonics=harmonic['max_harmonics'],channel=channel)
                # A relative reference-only mask, with no candidate-selected qualification.
                threshold = max(levels)-60 if levels else None
                channel_rows.append({'channel':channel,'reference_db':levels,'active':[v>=threshold for v in levels],
                                     'threshold_db':threshold})
            h['regions'].append({**region,'channels':channel_rows,'baseline_snapshots':baseline_flags(meta,start,stop) if meta else []})
    return {'nperseg':n,'hop':hop,'edges_hz':edges,'power_floor':1e-14,
            'stft_window':'scipy default periodic Hann','boundary':'zeros','padded':True,
            'stft_total_windows':values.shape[2],'complete_windows':rows,
            'excluded_incomplete_windows':[{'stft_index':int(i),'center_frame':int(centers[i]),
                'start_frame':int(centers[i]-n//2),'stop_frame':int(centers[i]+n//2)}
                for i in range(len(centers)) if i not in complete],
            'reference_band_db':selected.tolist(),'active_band':active.tolist(),
            'reference_active_threshold_db':thresholds.tolist(),'harmonics':h}