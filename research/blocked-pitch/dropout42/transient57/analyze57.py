"""Retained-scalar-only description; no audio, fitting, gates or optimization."""
from pathlib import Path
import argparse, json
from dsp_lab.provenance import sha256, write_json


def ratio(a,b):return a/b if b else None


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--result',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    d=json.loads(a.result.read_text());out=dict(schema='voxshift-transient57-retained-scalar-description-v1',
        result=dict(path=str(a.result.resolve()),sha256=sha256(a.result)),cases=[],causality_qualified=False,
        exact_completed56=d['transient57_exact_completed56'],no_audio_read=True,
        target_preinverse_coefficients_available=False,
        coefficient_units='Observer retains literal sums divided by active N^2 and peaks/N. CycleTransformPolicy uses common2048 forward scale. Corrected physical source values below multiply literal energy by (N/2048)^2 and magnitude by N/2048; no executed source/data is edited.',
        interpretation='Amplitude slope and endpoint discontinuity mix envelope, waveform and period-estimation effects; they do not independently identify AM causality.')
    for case in d['cases']:
        state=case['roles']['fixed'];obs=state['observations'];x=obs['transient57'];columns=x['columns']
        rows={int(row[0]):dict(zip(columns,row)) for row in x['selected_entry_birth_rows']}
        prefix={w['frame']:w for w in obs['entry128']};windows=[]
        for w in x['entry20ms']:
            for ch in ('l','r'):
                s=w['channels'][ch];context=s['wet_peak_context'];b=rows.get(s['wet_peak_preceding_birth'])
                row=dict(entry_frame=w['frame'],channel=ch,wet_peak=s['wet']['peak'],wet_peak_frame=s['wet']['peak_frame'],
                    wet_peak_offset_samples=s['wet_peak_offset_samples'],wet_peak_offset_ms=s['wet_peak_offset_samples']/44.1,
                    first128_wet_peak=prefix[w['frame']]['channels'][ch]['wet']['peak'],
                    dry_peak=s['dry']['peak'],model_gain_peak=s['model_gain']['peak'],wet_peak_context=context,
                    preceding_birth=b)
                if b:
                    row['table_factors']=dict(source_retained_coefficient_mean_square=b['source_coefficient_energy_'+ch]*(b['N']/2048.)**2,
                        source_largest_complex_coefficient_over_2048=b['source_coefficient_peak_'+ch]*(b['N']/2048.),
                        source_table_mean_square=b['source_rms_'+ch]**2,
                        target_to_source_peak=ratio(b['target_peak_'+ch],b['source_peak_'+ch]),
                        target_to_source_rms=ratio(b['target_rms_'+ch],b['source_rms_'+ch]),
                        target_to_source_crest=ratio(b['target_crest_'+ch],b['source_crest_'+ch]),
                        source_absolute_slope_over_rms=ratio(b['source_absolute_linear_slope_per_cycle_'+ch],b['source_rms_'+ch]),
                        source_endpoint_delta_over_rms=ratio(b['source_endpoint_delta_'+ch],b['source_rms_'+ch]),
                        target_endpoint_delta_over_rms=ratio(b['target_endpoint_delta_'+ch],b['target_rms_'+ch]),
                        target_quarter3_to_quarter0_rms=ratio(b['target_quarter3_rms_'+ch],b['target_quarter0_rms_'+ch]),
                        source_quarter3_to_quarter0_rms=ratio(b['source_quarter3_rms_'+ch],b['source_quarter0_rms_'+ch]))
                windows.append(row)
        out['cases'].append(dict(id=case['id'],entry_count=len(obs['entry_frames']),
            entry20ms_channel_windows=len(windows),
            windows_peak_later_than_first128=sum(w['wet_peak_offset_samples']>=128 for w in windows),
            windows_larger_than_first128=sum(w['wet_peak']>w['first128_wet_peak'] for w in windows),
            all_entry_windows=windows,top_ten_wet_peak_windows=sorted(windows,key=lambda w:w['wet_peak'],reverse=True)[:10],
            anchors=[w for w in windows if w['entry_frame']==674066]))
    write_json(a.output,out)


if __name__=='__main__':main()
