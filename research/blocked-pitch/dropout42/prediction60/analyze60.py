"""Read-only scalar analysis of the completed prediction60 causal cohort.

No audio/key/host is opened. Changes in source-relative adjacent RMS are
descriptive; no auditory or release gate is invented here. The complete-cycle
span measures between known200ms fixture cells, not within-cycle fidelity.
"""
from pathlib import Path
import argparse,json,math,sys
from dsp_lab.provenance import sha256,write_json

ROOT=Path(__file__).resolve().parents[4];OWN=ROOT/'evidence/blocked-pitch/dropout42'
RESULT=OWN/'prediction60-completion-run02/result.json'
RESULT_SHA='a00328b3f5edc7377137753be115c67d8ab331669a1cd68d89c521303ef7dd09'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use -I -B')
    if sha256(RESULT)!=RESULT_SHA:raise ValueError('Completed causal result changed')
    source=json.loads(RESULT.read_text())
    if not source['all_invariants_passed'] or not source['owned_workspace_removed'] or source['failures']:
        raise ValueError('Completed and clean causal cohort required')
    out=args.output.resolve()
    if not out.is_relative_to(OWN) or out.exists():raise ValueError('Fresh owned scalar report required')
    out.mkdir();natural=[];synthetic=[]
    for case in source['cases']:
        baseline=case['roles']['literal2cd'];rows=[]
        for name,state in case['roles'].items():
            for width,metrics in state['source_relative_continuity'].items():
                for stem,channels in metrics.items():
                    for channel,value in channels.items():
                        original=baseline['source_relative_continuity'][width][stem][channel]
                        rows.append(dict(role=name,width=int(width),stem=stem,channel=channel,count=value['count'],
                            p99_absolute_adjacent_source_relative_change_db=value['p99'],
                            maximum_absolute_adjacent_source_relative_change_db=value['maximum'],
                            delta_p99_db=value['p99']-original['p99'],delta_maximum_db=value['maximum']-original['maximum']))
        natural.append(dict(id=case['id'],continuity=rows,
            predictor_interventions={name:{key:state['prediction'][key] for key in ('used_vs_original_changed_frames','used_vs_original_maximum_absolute_difference')}
                for name,state in case['roles'].items()},
            derived_component_without_modelGain=baseline['derived_nonproduction_without_modelGain']))
    for case in source['synthetic']:
        roles={}
        for name,state in case['roles'].items():
            cross=state['complete_cycle_cross_energy'];fields={key:at for at,key in enumerate(cross['fields'])};channels={}
            for channel,rows in cross['channels'].items():
                values={key:[row[fields[key]] for row in rows] for key in ('source_rms','periodic_rms','innovation_rms','wet_rms','wet_vs_incoherent_sum_db')}
                wet=values['wet_rms'];dry=values['source_rms']
                channels[channel]=dict(cells=len(rows),cell_frames=cross['width'],values=values,
                    wet_between_complete_cell_span_db=20*math.log10(max(wet)/min(wet)),
                    source_between_complete_cell_span_db=20*math.log10(max(dry)/min(dry)))
            roles[name]=dict(steady_pitch=state['steady_pitch'],channels=channels)
        synthetic.append(dict(id=case['id'],roles=roles))
    report=dict(schema='voxshift-prediction60-scalar-analysis-v1',
        source=dict(path=str(RESULT),sha256=RESULT_SHA),recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        natural=natural,synthetic=synthetic,physical_capture_accounting=source['capture_accounting'],
        interpretation_limits=['No user audition of these components has been recorded here',
            'Source-relative adjacent RMS is not a pulsing detector or natural-voice quality score',
            'Between200ms cycle-cell stability does not establish within-cycle fidelity',
            'Output-only oracles may discard voiced consonants and are not release candidates',
            'No callback/miss/ARM/device claim'],
        no_new_capture=True,no_audio_read=True,no_key_access=True)
    write_json(out/'result.json',report);print(json.dumps(dict(path=str(out/'result.json'),sha256=sha256(out/'result.json'))))


if __name__=='__main__':main()
