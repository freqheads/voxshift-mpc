"""Descriptive component cross-energy from retained58 scalar observations.

No audio is decoded or captured. The exact saved RMS values imply the cross
term W-P-I, where W=RMS(wet)^2 and P/I are periodic/innovation energies per
sample. This identifies possible local interference, without equating it to
the user's pulse, identifying a root cause, or inventing an auditory gate.
Entry128 windows are the original model-entry contexts, not representative
samples of all active audio. No row, quiet value, or undefined cell is omitted.
"""
from pathlib import Path
import argparse, math, sys
from dsp_lab.provenance import sha256, write_json
import json

ROOT=Path(__file__).resolve().parents[4]
OWN=ROOT/'evidence/blocked-pitch/dropout42'
REFERENCES={
 'production':('target-power58-natural-run01','21ca37f79878686c53e852888ed4b15d4400ac871b7db3ef7b5fc4befb4df46d'),
 'off':('target-power58-natural-completion-run02','c7b92b148100bec28ce8e7e086c87a3bd418fec9e1482ab78cdf5884e6257382'),
}


def interaction(periodic,innovation,wet):
    total=periodic+innovation;cross=wet-total
    return dict(periodic_mean_square=periodic,innovation_mean_square=innovation,wet_mean_square=wet,
        inferred_twice_cross_mean=cross,cross_over_incoherent_sum=cross/total if total>0 else None,
        wet_vs_incoherent_sum_db=10*math.log10(wet/total) if wet>0 and total>0 else None,
        inferred_component_correlation=cross/(2*math.sqrt(periodic*innovation)) if periodic*innovation>0 else None,
        defined_positive_component_energies=periodic>0 and innovation>0)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use -I -B')
    out=args.output.resolve()
    if not out.is_relative_to(OWN) or out.exists():raise ValueError('Fresh owned scalar result required')
    out.mkdir();rows=[];inputs=[]
    for policy,(folder,digest) in REFERENCES.items():
        path=OWN/folder/'result.json'
        if sha256(path)!=digest:raise ValueError('Retained scalar reference changed')
        inputs.append(dict(path=str(path),sha256=digest))
        report=json.loads(path.read_text())
        for case in report['cases']:
            if case['arithmetic']!=policy or 'candidate58explicitON' not in case['roles']:continue
            for name in ('clean2cd','candidate58explicitON'):
                state=case['roles'][name];row=dict(arithmetic=policy,clip=case['id'],role=name,channels={})
                for channel in ('l','r'):
                    body=state['energies']['body'][channel]
                    global_value=interaction(*[body[stem]['sum_squares']/body[stem]['frames'] for stem in ('periodic','innovation','wet')])
                    entries=[]
                    for entry in state['observations']['entry128']:
                        signals=entry['channels'][channel]
                        entries.append(dict(frame=entry['frame'],stop=entry['stop'],source_rms=signals['dry']['rms'],
                            wet_peak=signals['wet']['peak'],
                            **interaction(*[signals[stem]['rms']**2 for stem in ('periodic','innovation','wet')])))
                    row['channels'][channel]=dict(body=global_value,entry128=entries,
                        minimum_wet_vs_incoherent_sum_db=min((e['wet_vs_incoherent_sum_db'] for e in entries if e['wet_vs_incoherent_sum_db'] is not None),default=None),
                        entries_all_retained=len(entries),undefined_log_cells=sum(e['wet_vs_incoherent_sum_db'] is None for e in entries),
                        undefined_correlation_cells=sum(e['inferred_component_correlation'] is None for e in entries))
                rows.append(row)
    result=dict(schema='voxshift-retained58-stage-interaction-descriptive-v1',
        objective='Locate local periodic/innovation cross-energy using unchanged saved scalar contexts; hypothesis generation only',
        recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),references=inputs,cases=rows,
        arithmetic='Float64 calculation from retained RMS/sum-square scalars; no new sample-domain dot product or fit',
        known_limits=['model-entry128 windows only','no current perceptual pulse timestamps','wet/component Float rounding limits exact covariance identity',
            'interference alone does not diagnose pitch, model handoff or audible artifact'],
        audio_read=False,new_capture=False,source_modified=False,listening_key_access=False,device_action=False)
    write_json(out/'result.json',result)
    print(json.dumps(dict(path=str(out/'result.json'),sha256=sha256(out/'result.json'),cases=len(rows))))


if __name__=='__main__':main()
