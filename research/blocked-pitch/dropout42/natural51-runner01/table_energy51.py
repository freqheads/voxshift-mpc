"""Retained-only new-table powers at every fixed natural51 model entry."""
from pathlib import Path
import json
import math
import statistics
import struct
from dsp_lab.provenance import sha256,write_json

REPO=Path(__file__).resolve().parents[4]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SOURCE=OWN/'natural51-run01/result.json'
SOURCE_SHA='3020a6fb8cb29c71ffed2402ad9757fc07c450a0a24e6689b195ffa062cea939'
OUT=OWN/'natural51-analysis01/table-energy-addendum.json'
ROLES=('SDK-oldglobal','capture50-disabled-oldglobal','capture50-on-oldglobal','source51-disabled-oldglobal','source51-on-oldglobal')


def identical(a,b):return struct.pack('>d',float(a))==struct.pack('>d',float(b))


def run():
    assert not OUT.exists() and sha256(SOURCE)==SOURCE_SHA
    source=json.loads(SOURCE.read_text());cases=[]
    for case in source['cases']:
        contexts={}
        for role in ROLES:
            table=case['roles'][role]['chronology']['fixed_baseline_entry_context']
            contexts[role]={row[0]:dict(zip(table['fields'],row[1])) for row in table['rows']}
        q=case['roles'][ROLES[0]]['chronology'];entryframes=[e['frame'] for e in q['model_entries']]
        assert all([e['frame'] for e in case['roles'][role]['chronology']['model_entries']]==entryframes for role in ROLES)
        values={};distributions={}
        for role in ROLES:
            rows=[];perchannel={'l':[],'r':[]}
            for frame in entryframes:
                state=contexts[role][frame]
                assert state['h50_capture_tables_available']==1. and state['h48_new_capture_sample']==frame
                row=dict(frame=frame,partition='body' if frame<q['original_body_frames'] else 'zero_suffix',generation_id=state['h48_new_id'],channels={})
                for channel in ('l','r'):
                    a=state['h51_new_source_mean_square_'+channel];b=state['h51_new_target_mean_square_'+channel]
                    ratio=b/a if a is not None and b is not None and math.isfinite(a) and math.isfinite(b) and a>0 else None
                    row['channels'][channel]=dict(source_mean_square=a,target_mean_square=b,target_over_source_power_ratio=ratio)
                    if frame<q['original_body_frames'] and ratio is not None and math.isfinite(ratio):perchannel[channel].append((ratio,frame,a,b))
                rows.append(row)
            values[role]=rows;distributions[role]={}
            for channel,points in perchannel.items():
                ratios=[x[0] for x in points];maximum=max(ratios) if ratios else None
                at=next((x for x in points if x[0]==maximum),None)
                distributions[role][channel]=dict(finite_body_entries=len(points),body_entry_count=sum(f<q['original_body_frames'] for f in entryframes),
                    minimum=min(ratios) if ratios else None,median=statistics.median(ratios) if ratios else None,
                    maximum=maximum,maximum_first_frame=at[1] if at else None,maximum_source_mean_square=at[2] if at else None,
                    maximum_target_mean_square=at[3] if at else None,maximum_exact_tie_count=sum(x[0]==maximum for x in points))
        invariant=all(identical(contexts[ROLES[0]][f]['h51_new_'+kind+'_mean_square_'+c],contexts[role][f]['h51_new_'+kind+'_mean_square_'+c])
            for f in entryframes for role in ROLES for kind in ('source','target') for c in ('l','r'))
        assert invariant
        requested={}
        for frame in (17796,68575,274533):
            if frame not in entryframes:continue
            requested[str(frame)]={role:next(x for x in values[role] if x['frame']==frame) for role in ROLES}
        distinction=None
        if case['id']=='splice-04':
            distinction={}
            for frame in (17796,17922):
                state=contexts['source51-on-oldglobal'][frame]
                distinction[str(frame)]=dict(generation_id=state['h48_new_id'],capture_sample=state['h48_new_capture_sample'],
                    source_mean_square_l=state['h51_new_source_mean_square_l'],target_mean_square_l=state['h51_new_target_mean_square_l'],
                    role='source51-on-oldglobal',meaning='Model entry table' if frame==17796 else 'Later peak table, a different generation')
        cases.append(dict(id=case['id'],all_fixed_model_entry_count=len(entryframes),all_new_entry_table_powers_exact_across_five_roles=invariant,
            all_fixed_entry_raw_powers_and_ratios=values,body_ratio_distributions=distributions,requested_entry_examples=requested,
            entry_vs_later_peak_generation_distinction=distinction))
    report=dict(schema='voxshift-natural51-entry-table-energy-addendum-v1',source=dict(path=str(SOURCE),sha256=SOURCE_SHA),
        recipe=dict(path=str(Path(__file__)),sha256=sha256(__file__)),cases=cases,
        conclusion='At all230 fixed model-entry captures bothchannels new source/target table powers are exactly invariant acrossallfive roles. Ratios vary above and below1. Energy change from formant mapping is observed, not declared a defect or normalized away.',
        limits=['New-table entry energy does not establish a later peak cause: captures replace generations after entry; clip04 entry17796 uses generation42 but peak17922 uses generation45.',
            'A table mean-square ratio describes stored arrays before interpolation/blending/gain/innovation. It is not an instantaneous audible gain, artifact detector or natural pitch truth.',
            'Body distributions cover all fixed original model-entry captures, not all later successful captures; zero-suffix entries are retained separately if present.',
            'No new render, normalization, quality threshold, audio decode, observer or device action. Both cases remain failed and unheard as candidates.'],
        no_audio_or_renderer_access=True,quality_promotion=False)
    write_json(OUT,report)
    print(json.dumps(dict(path=str(OUT),sha256=sha256(OUT),bytes=OUT.stat().st_size)))


if __name__=='__main__':run()
