def context(source, reference, rate):
    """Freeze VoxShift's exact input/reference-only active/dropout decisions."""
    step = max(1, round(rate * .010))
    rows = []
    for start in range(0, len(source), step):
        stop = min(start + step, len(source))
        inp = [rms(source[start:stop, c], dtype=np.float64) for c in range(2)]
        ref = [rms(reference[start:stop, c], dtype=np.float64) for c in range(2)]
        rows.append({'start_frame': start, 'stop_frame': stop,
                     'input_rms_fs': inp, 'reference_rms_fs': ref,
                     'active': [i >= 10**(-50/20) or r >= .001 for i, r in zip(inp, ref)],
                     'input_active': [i >= 10**(-50/20) for i in inp],
                     'baseline_dropout': [i >= 10**(-50/20) and r < .001*i
                                          for i, r in zip(inp, ref)]})
    return rows