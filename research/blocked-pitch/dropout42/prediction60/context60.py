"""Seal read-only component60 context and the corrected local chronology.

Uses only hash-bound scalar reports. Source activity is the existing -45dBFS
descriptor, not an auditory gate. Raw complete-window rows remain in the
authoritative capture result; no quiet row or failure is removed there.
"""
from pathlib import Path
import argparse,json,math,sys
import numpy as np
from dsp_lab.provenance import sha256,write_json

ROOT=Path(__file__).resolve().parents[4];OWN=ROOT/'evidence/blocked-pitch/dropout42'
NEW=OWN/'prediction60-completion-run02/result.json'
NEW_SHA='a00328b3f5edc7377137753be115c67d8ab331669a1cd68d89c521303ef7dd09'
OLD=OWN/'target-power58-natural-run01/result.json'
OLD_SHA='21ca37f79878686c53e852888ed4b15d4400ac871b7db3ef7b5fc4befb4df46d'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('Use -I -B')
    if sha256(NEW)!=NEW_SHA or sha256(OLD)!=OLD_SHA:raise ValueError('Retained scalar identity changed')
    new=json.loads(NEW.read_text());old=json.loads(OLD.read_text());out=args.output.resolve()
    if not out.is_relative_to(OWN) or out.exists():raise ValueError('Fresh owned scalar report required')
    out.mkdir();cases=[]
    for case in new['cases']:
        baseline=case['roles']['literal2cd'];prior=next(c for c in old['cases'] if c['id']==case['id'] and c['arithmetic']=='production')['roles']['clean2cd']
        body=prior['energies']['body']['l']['dry']['frames'];entries=prior['first_engagement']['entries']
        count=sum(max(0,min(e['stop'],body)-e['frame']) for e in entries)
        row=dict(id=case['id'],body_frames=body,model_valid_body_frames=count,model_valid_body_fraction=count/body,
            model_valid_entries=len(entries),coverage_interpretation='Includes actual silence/unvoiced source; not a tracking-failure percentage',
            model_gain_body=baseline['model_gain_body'],source_active_cross_terms={})
        for width in (441,882,2205):
            q=baseline['fixed_cross_energy'][str(width)];index={name:at for at,name in enumerate(q['fields'])};channels={}
            for channel,records in q['channels'].items():
                active=[r for r in records if r[index['source_rms']]>=10**(-45/20)]
                values=[r[index['wet_vs_incoherent_sum_db']] for r in active if r[index['wet_vs_incoherent_sum_db']] is not None]
                channels[channel]=dict(total_windows=len(records),source_active_windows=len(active),defined_cross_db_windows=len(values),
                    minimum_db=min(values),p01_db=float(np.quantile(values,.01)),median_db=float(np.median(values)),maximum_db=max(values))
            row['source_active_cross_terms'][str(width)]=channels
        if case['id']=='splice-04':
            gain=baseline['derived_nonproduction_without_modelGain']['acceptedOutputGain'];examples=[]
            for frame in (230643,231084):
                stages={}
                for role,state in case['roles'].items():
                    q=state['fixed_cross_energy']['441'];index={name:at for at,name in enumerate(q['fields'])}
                    record=next(r for r in q['channels']['l'] if r[index['start']]==frame)
                    stages[role]={name:record[index[name]]*(gain if name in ('periodic_rms','innovation_rms','wet_rms') else 1.)
                        for name in ('source_rms','periodic_rms','innovation_rms','wet_rms','wet_vs_incoherent_sum_db')}
                derived=baseline['derived_nonproduction_without_modelGain']['channels']['l']['fixed_window_RMS']['441'][frame//441]
                examples.append(dict(frame=frame,seconds=frame/44100,window_frames=441,channel='l',
                    accepted_output_gain=gain,stages=stages,derived_W_outModel_without_modelGain_rms=derived))
            before,after=examples
            ratio=lambda name:20*math.log10(after['stages']['literal2cd'][name]/before['stages']['literal2cd'][name])
            row['gain_motion_example']=dict(windows=examples,source_rms_change_db=ratio('source_rms'),
                periodic_rms_change_db=ratio('periodic_rms'),innovation_rms_change_db=ratio('innovation_rms'),wet_rms_change_db=ratio('wet_rms'),
                derived_without_modelGain_change_db=20*math.log10(after['derived_W_outModel_without_modelGain_rms']/before['derived_W_outModel_without_modelGain_rms']),
                inference='Applied modelGain accounts for much of this local periodic-content dip. Innovation maintains whole-wet level. This does not identify the heard pulse or remove remaining W/target motion.')
            row['model_valid_intervals_5_13_to_5_25_seconds']=[dict(frame=e['frame'],stop=e['stop'],frames=e['stop']-e['frame'],
                start_seconds=e['frame']/44100,stop_seconds=e['stop']/44100) for e in entries if e['frame']<5.25*44100 and e['stop']>5.13*44100]
        cases.append(row)
    report=dict(schema='voxshift-prediction60-component-context-v1',
        sources=[dict(path=str(NEW),sha256=NEW_SHA),dict(path=str(OLD),sha256=OLD_SHA)],
        recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),cases=cases,
        chronology_correction='Several 29–377-sample valid intervals occur near5.13–5.17s; a longer2059-sample interval spans about5.169–5.216s. Relevant later interval230888–231149 lasts261samples. Do not characterize every nearby interval as short.',
        focused_audition=dict(clip='splice-04',start_seconds=5.,stop_seconds=5.6,
            files=[item for item in new['audio_exports'] if Path(item['path']).name in
                ('splice-04__literal2cd_periodic_at_output_gain.wav','splice-04__derived_nonproduction_W_outModel_no_modelGain_at_output_gain.wav')],
            question='Does the same chopping remain when only applied modelGain is omitted from the periodic component?',
            not_a_preference_or_quality_ranking=True,no_new_render=True,no_old_key_access=True),
        interpretation_limits=['Carrier-window cross terms are not an auditory pulsing score',
            'Unknown ground-truth vocal voicing prevents labeling every model-valid withdrawal an error',
            'Removing gain from a derived component is not a production treatment',
            'No model-valid cause attribution without the exact eligibility/confidence/phase evidence at each boundary'],
        no_audio_read=True,no_new_capture=True,no_device_action=True)
    write_json(out/'result.json',report);print(json.dumps(dict(path=str(out/'result.json'),sha256=sha256(out/'result.json'))))


if __name__=='__main__':main()
