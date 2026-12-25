def baseline_flags(meta, start, stop):
    rows = []
    for snap in meta['snapshots']:
        if start <= snap['frame'] < stop:
            obs = snap['engine']['snapshot']['observation']
            rows.append({'frame': snap['frame'], **{key: obs[key] for key in (
                'voiced','pitchReady','modelValid','templateValid','pitchProvisional',
                'pitchIntegerMultipleAmbiguity','pitchLowerFundamentalUnexcluded','pitchCrossingYinConflict')}})
    return rows