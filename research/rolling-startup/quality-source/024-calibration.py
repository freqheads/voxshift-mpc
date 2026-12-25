def calibration():
    rows=[]
    for rate in (8000,44100,48000,96000,192000):
        t=time_axis(rate,round(.32*rate))
        ref=stereo(tone(t,220,.1),tone(t,220,.07))
        context=reference_context(ref,ref,rate,None,{'applicable':False,'reason':'Broadband calibration'})
        spur=np.zeros_like(ref)
        start,stop=round(.128*rate),round(.160*rate)
        spur[start:stop,0]=tone(t,.43*rate,.02)[start:stop]
        for name,candidate,expected in [('identity',ref.copy(),True),('gain_0_2db',(ref*10**(.2/20)).astype(np.float32),False),
                                        ('isolated_new_HF_spur',ref+spur,False)]:
            report=apply_gate(candidate,rate,context)
            rows.append({'rate':rate,'control':name,'expected_pass':expected,'observed_pass':report['pass'],
                         'correct_outcome':report['pass']==expected,'input_sha256':bytes_sha(ref),'candidate_sha256':bytes_sha(candidate),
                         'context':context,'report':report})
        zero=np.zeros_like(ref)
        quiet=reference_context(zero,zero,rate,None,{'applicable':False,'reason':'Quiet identity'})
        report=apply_gate(zero,rate,quiet)
        rows.append({'rate':rate,'control':'quiet_identity','expected_pass':True,'observed_pass':report['pass'],
                     'correct_outcome':report['pass'],'context':quiet,'report':report})
    result={'schema':'worker024-spectral-calibration-v1','pass':all(row['correct_outcome'] for row in rows),'controls':rows,
            'limits':'Broad-band new-content control only; no fine-bin discrimination claim. Harmonic differential threshold .25dB is not expected to reject uniform .2dB by itself.'}
    write_json(OWN/'calibration.json',result)
    return result