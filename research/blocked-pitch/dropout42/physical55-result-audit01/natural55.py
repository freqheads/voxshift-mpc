"""Independent retained natural55 scalar audit; never reads audio or renders."""
from pathlib import Path
import json,math,struct
from collections import Counter
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;REPO=DROP.parents[2];OWN=REPO/'evidence/blocked-pitch/dropout42'
ROLES=('SDK','physical54','integrated55-off','integrated55-on')
STATUS={0:'qualified',1:'noAudibleReference',2:'invalidReference',3:'outputClockCapped',4:'unrelatedBasis',5:'noCommonLattice',6:'noCommonPartial',7:'incoherentStereo',8:'ambiguousCorrespondence'}


def identity(path):
    p=Path(path);return dict(path=str(p.absolute()),sha256=sha256(p),bytes=p.stat().st_size)


def delta(old,new):
    return dict(old=old,new=new,absolute_change=new-old,relative_change=(new/old-1.) if old else None)


def main():
    source=OWN/'natural-phase55-run03/result.json';d=json.loads(source.read_text());plan=json.loads(Path(d['plan']['path']).read_text());checks={};cases=[]
    checks['completed']=d['status']=='full_natural_signals_and_unfitted_guards_complete'
    checks['plan_identity']=identity(d['plan']['path'])==d['plan']
    checks['all23_bound_source_metadata_identities']=len(plan['sources'])==23 and all(identity(x['path'])==x for x in plan['sources'])
    checks['eight_builds_exit0']=len(d['builds'])==8 and all(x['returncode']==0 and x['dependencies']['all_shared_in_role_snapshot'] and x['dependencies']['no_live_root_or_borrowed_mpc_support'] for x in d['builds'])
    checks['original80_10_band_and_no_guidance']=plan['runtime']['analysis_band_hz']==[80,10000] and plan['runtime']['arm']==0 and plan['runtime']['no_pitch_guidance']
    checks['voicing_fields_in_exact112_guard']=len(plan['protected'])==112 and all(x in plan['protected'] for x in ('render_active','model_valid','voiced_weight','pitch_voiced','render_eligible','render_confirmed'))
    selector=[]
    needle='            adaptive.yinSelection=VoiceYinSelection::earliestNearRefinedGlobalMinimum;\n'
    for project,baseline in (('physical54','physical-phase54-consumer01'),('integrated55','physical-phase55-consumer01')):
        old=(DROP/baseline/'src/LowLatencyVoiceEngine.h').read_text();new=Path(plan['projects'][project]['overlays'][0]['path']).read_text();selector.append(old.count(needle)==1 and old.replace(needle,'')==new)
    checks['natural_only_selector_derivatives_exact_one_line']=all(selector)
    role_spec={x['id']:x for x in plan['roles']};fixture_map={x['id']:x for x in plan['fixtures']}
    for case in d['cases']:
        fixture=fixture_map[case['id']];roles=case['roles'];on=roles[ROLES[3]]['observations'];off=roles[ROLES[2]]['observations'];ix={x:i for i,x in enumerate(on['birth_fields'])}
        check=dict(four_roles=set(roles)==set(ROLES),SDK_exact_retained_PCM=roles['SDK']['complete_PCM_sha256']==fixture['expected_PCM'],
            exact112_voicing_tracker_control_guard=len({r['protected'] for r in roles.values()})==1,
            exact42_current_source_capture_geometry=len({roles[x]['source_protected'] for x in ROLES[1:]})==1,
            accepted_birth_masks_exact_all4=len({r['accepted_birth_mask'] for r in roles.values()})==1,
            exact54_to55OFF_output_common280=roles['physical54']['complete_PCM_sha256']==roles['integrated55-off']['complete_PCM_sha256'] and roles['physical54']['common280']==roles['integrated55-off']['common280'],
            every_safety_counter_zero=all(all(v==0 for v in r['safety'].values()) for r in roles.values()),
            exact_model_entries_all4=all(r['observations']['entry_frames']==fixture['fixed_model_entry_frames'] for r in roles.values()),
            all_original128_windows_retained=all([x['frame'] for x in r['observations']['original_entry128']]==fixture['fixed_model_entry_frames'] and all(x['stop']==x['frame']+128 for x in r['observations']['original_entry128']) for r in roles.values()),
            case_scratch_reported_removed=case['owned_workspace_removed'])
        captures_ok=[]
        for name in ROLES:
            xs=[x for x in case['captures'] if x['role']==name];spec=role_spec[name]
            captures_ok.append(len(xs)==2 and {x['trace'] for x in xs}=={False,True} and all(x['complete_PCM_sha256']==roles[name]['complete_PCM_sha256'] for x in xs))
            for capture in xs:
                m=capture['metadata'];captures_ok.append(m['rate']==44100 and m['block']==128 and m['frames']==fixture['input']['frames'] and m['latency_samples']==0 and not m['timed']
                    and m['natural51_readonly'] and not m['synthetic_guidance_allowed'] and m['handoff48_arm']==0 and m['trace_columns']==plan['columns']
                    and m['integrated55_compile_enabled']==spec['integrated'] and m['integrated55_observe_enabled']==spec['observe']
                    and m['capture_representation50_compile_enabled']==spec['capture'] and m['source_clock51_compile_enabled']==spec['source'] and m['physical54_clock_enabled']==spec['physical']
                    and struct.pack('<8f',*m['normalized_controls'])==struct.pack('<8f',*fixture['normalized_controls'])
                    and m['fp_environment']['caller_controls_preserved'] and m['fp_environment']['callback_controls_stable'])
        check['all8_captures_TRACE_controls_scope_FP']=len(case['captures'])==8 and all(captures_ok)
        counts={};branches={}
        for role in ROLES[2:]:
            obs=roles[role]['observations'];rows=obs['birth_rows'];fields=obs['birth_fields'];pos={x:i for i,x in enumerate(fields)}
            check[role+'_finite_metadata']=obs['all_birth_metadata_valid'] and len(rows)==obs['birth_count'] and all(len(row)==15 and all(v is not None and math.isfinite(v) for v in row) and row[0]==1. for row in rows)
            recomputed={key:dict(Counter(str(int(row[pos['h55_new_'+key]])) for row in rows)) for key in ('birth_status','birth_ordinary_drift','birth_released_entry','birth_partial_release_entry')}
            check[role+'_histograms_recomputed']=recomputed==obs['birth_counts'];counts[role]=recomputed
        rows=on['birth_rows']
        for branch in ('birth_released_entry','birth_partial_release_entry','birth_ordinary_drift'):
            branches[branch]={STATUS[k]:v for k,v in Counter(int(row[ix['h55_new_birth_status']]) for row in rows if row[ix['h55_new_'+branch]]==1.).items()}
        positions={x:i for i,x in enumerate(on['fixed_fields'])};fixed={int(f):row for f,row in zip(on['fixed_frames'],on['fixed_rows'])};entry_rows=[]
        for frame in on['entry_frames']:
            before=fixed[frame-1];current=fixed[frame];weight=before[positions['voiced_weight']]
            expected_released=before[positions['model_valid']]==0. and weight==0.;expected_partial=before[positions['model_valid']]==0. and weight>0.
            row=dict(frame=frame,prior_model_valid=before[positions['model_valid']],prior_voiced_weight=weight,
                released=bool(current[positions['h55_new_birth_released_entry']]),partial=bool(current[positions['h55_new_birth_partial_release_entry']]),
                status=STATUS[int(current[positions['h55_new_birth_status']])])
            row['predicate_exact']=row['released']==expected_released and row['partial']==expected_partial;entry_rows.append(row)
        check['all_full_partial_entry_predicates_recomputed']=all(x['predicate_exact'] for x in entry_rows)
        comparisons=[];window_changes=[]
        for reference in ROLES[:2]:
            oldlevels={(x['partition'],x['stem'],x['channel']):x for x in roles[reference]['observations']['raw_levels']}
            for level in on['raw_levels']:
                key=(level['partition'],level['stem'],level['channel']);old=oldlevels[key]
                comparisons.append(dict(reference=reference,partition=key[0],stem=key[1],channel=key[2],peak=delta(old['peak'],level['peak']),RMS=delta(old['rms'],level['rms']),old_peak_frame=old['peak_frame'],new_peak_frame=level['peak_frame']))
            oldwindows={x['frame']:x for x in roles[reference]['observations']['original_entry128']}
            for window in on['original_entry128']:
                for channel in ('l','r'):
                    for stem in ('periodic','innovation','wet','output','dry'):
                        old=oldwindows[window['frame']]['channels'][channel][stem];new=window['channels'][channel][stem]
                        window_changes.append(dict(reference=reference,frame=window['frame'],channel=channel,stem=stem,peak=delta(old['peak'],new['peak']),RMS=delta(old['rms'],new['rms'])))
        window_summaries=[]
        for reference in ROLES[:2]:
            for stem in ('periodic','innovation','wet','output','dry'):
                xs=[x for x in window_changes if x['reference']==reference and x['stem']==stem]
                window_summaries.append(dict(reference=reference,stem=stem,channel_windows=len(xs),
                    peak_change_counts=dict(Counter('increase' if x['peak']['absolute_change']>0 else 'decrease' if x['peak']['absolute_change']<0 else 'equal' for x in xs)),
                    largest_absolute_peak_increases=sorted(xs,key=lambda x:x['peak']['absolute_change'],reverse=True)[:3],
                    largest_relative_peak_increases=sorted((x for x in xs if x['peak']['relative_change'] is not None),key=lambda x:x['peak']['relative_change'],reverse=True)[:3]))
        main=None
        if case['id']=='splice-04':
            p={x:i for i,x in enumerate(case['all_role_body_peak_context_fields'])};j=case['all_role_body_peak_context_frames'].index(17922)
            main={name:{key:roles[name]['all_role_body_peak_context_rows'][j][p[key]] for key in ('source_hz','voiced_weight','wet_l','wet_r','periodic_l','innovation_l','model_gain_l')} for name in ROLES}
        rejected_lost=sum(row[ix['h55_new_birth_status']]==8. and row[ix['h55_new_birth_correspondence_maximum_order']]==0. for row in rows)
        cases.append(dict(id=case['id'],checks=check,birth_count=on['birth_count'],recomputed_histograms=counts,branch_statuses=branches,
            full_and_partial_entry_rows=entry_rows,whole_levels= comparisons,all_original_entry128_changes=window_changes,entry128_summaries=window_summaries,
            old_main_frame17922_context=main,rejected_order_metadata_lost_count=rejected_lost,
            missing_dense_trace_limitation='Field/voicing equality is verified by retained whole-trace hash guards; counts are recomputed from retained scalar birth/context records, not discarded dense signals.'))
    checks['two_complete_cases']=len(cases)==2 and all(all(c['checks'].values()) for c in cases)
    checks['outer_scratch_reported_removed_and_independently_absent']=d['owned_workspace_removed'] and not Path(d['owned_workspace']).exists()
    checks['no_render_audio_timing_or_device_claim']=not any(d[x] for x in ('interpretation_blocked','audio_retained','dense_trace_retained','timing_scored','device_action')) and plan['no_production_promotion']
    out=OWN/'natural-phase55-result-audit01';out.mkdir(exist_ok=True)
    report=dict(schema='voxshift-natural55-retained-scalar-audit-v1',status='PASS_EXECUTION_GUARDS_MIXED_SIGNAL_RESULTS_NOT_QUALITY_QUALIFIED' if all(checks.values()) else 'FAIL',
        recipe=identity(__file__),input=identity(source),plan=d['plan'],checks=checks,cases=cases,
        limitations=['Natural clips have no true-F0/formant or perceptual artifact ground truth.','Original global YIN selection is restored by an explicit separate one-line natural derivative; frozen controlled54/55 remain intact.',
            'All112 protected fields preserve tracker/admission/voicing exactly, so this candidate does not reduce acquisition time or change the start of voiced rendering.',
            'Raw local peak increases are retained with absolute levels and RMS; their audible harm is not established by a peak metric alone.',
            'Most partial-release births remain unqualified; current55 does not establish a complete handoff/onset fix.',
            'Full/rejected branch diagnostics retain the known metadata limitation and need the separate diagnostic patch.','This natural run is production contraction only; both-FP synthetic units/Nyquist do not replace both-FP natural qualification.',
            'The requested70Hz–15kHz filter is not combined here; no CPU/callback/concurrent-project, hardware, install or production-promotion claim.'],
        compiler_renderer_audio_device_invoked=False)
    write_json(out/'review.json',report);print(report['status']);print(checks);print('review_sha256',sha256(out/'review.json'))


if __name__=='__main__':main()
