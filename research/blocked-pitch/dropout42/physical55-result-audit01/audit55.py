"""Retained-scalar audit only: no compiler, renderer, audio or device access."""
from pathlib import Path
import cmath,json,math
from collections import Counter
from dsp_lab.provenance import sha256,write_json

HERE=Path(__file__).resolve().parent;DROP=HERE.parent;REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'


def identity(path):
    p=Path(path);return dict(path=str(p.absolute()),sha256=sha256(p),bytes=p.stat().st_size)


def read(name):
    p=OWN/name/'result.json';return p,json.loads(p.read_text())


def bound(item):
    return identity(item['path'])==item


def control():
    path,d=read('controlled55-run01');plan=json.loads(Path(d['plan']['path']).read_text())
    frozen=json.loads((OWN/'physical54-run01/result.json').read_text())
    roles=('physical54-on','integrated55-off','integrated55-on');base,off,on=(d['roles'][x] for x in roles)
    limit=plan['phase_state_guard'];rows=[dict(row,role=name) for name in roles for row in d['roles'][name]['phase_continuity']]
    phase_checks=[]
    for name in roles:
        actual=d['roles'][name]['phase_continuity']
        expected={(channel,support['id'],support['frame'],support['stop_frame']) for channel in ('l','r') for support in limit['anchors']}
        phase_checks.append(len(actual)==4 and {(x['channel'],x['event'],x['anchor_frame'],x['stop_frame']) for x in actual}==expected)
        phase_checks.extend(x['frames']==x['defined_frames']==4411 and x['fully_defined'] and not x['undefined_frames']
            and math.isfinite(x['phase_error_max_cycles']) and x['phase_error_max_cycles']<=limit['phase_error_limit_cycles']
            and math.isfinite(x['increment_error_max_cycles']) and x['increment_error_max_cycles']<=limit['per_sample_increment_error_limit_cycles']
            and math.isfinite(x['raw_reader_partial_error_max']) and x['raw_reader_partial_error_max']<=limit['waveform_check']['absolute_limit']
            and x['common_coefficient_magnitude_min']>limit['minimum_component_common_coefficient'] and x['passed'] for x in actual)
    fiftyone={(x['support'],x['channel']):x['baseline110_magnitude'] for x in frozen['steady_checks'] if x['role']=='frozen51'}
    same54={(x['support'],x['channel']):x['magnitude'] for x in d['steady_checks'] if x['role']==roles[0]}
    steady=[]
    for row in d['steady_checks']:
        key=(row['support'],row['channel']);a=abs(row['magnitude']-fiftyone[key])/fiftyone[key];b=abs(row['magnitude']-same54[key])/same54[key]
        steady.append(dict(role=row['role'],support=key[0],channel=key[1],recomputed_vs_frozen51=a,recomputed_vs_same54=b,
            passed=math.isfinite(a+b) and a<=.001 and b<=.001 and row['retained_frozen51_magnitude']==fiftyone[key] and row['passed']))
    captures={name:[x for x in d['captures'] if x['role']==name] for name in roles}
    trace_checks=[]
    for name in roles:
        xs=captures[name];trace_checks.append(len(xs)==2 and {x['trace'] for x in xs}=={False,True}
            and all(x['status']=='capture_complete' and x['complete_PCM_sha256']==d['roles'][name]['complete_PCM_sha256'] for x in xs))
    birth_counts={};flags={}
    for name in roles[1:]:
        xs=d['roles'][name]['integrated55_births'];birth_counts[name]=dict(Counter(str(int(x['values']['h55_new_birth_status'])) for x in xs))
        flags[name]={key:int(sum(x['values']['h55_new_'+key]==1 for x in xs)) for key in ('birth_ordinary_drift','birth_released_entry','birth_partial_release_entry')}
    defects=[dict(kind='rejected_correspondence_diagnostics_lost',role=roles[2],frame=x['frame'],status=x['values']['h55_new_birth_status'],
                 reported_order=x['values']['h55_new_birth_correspondence_maximum_order'],reported_margin=x['values']['h55_new_birth_separation_margin_hz'],
                 target_full_order=x['values']['h55_new_target_full_maximum_significant_order'])
        for x in on['integrated55_births'] if x['values']['h55_new_birth_status']==8 and x['values']['h55_new_birth_correspondence_maximum_order']==0]
    checks=dict(result_complete=d['status']=='controlled55_original_fixture_and_guards_complete',plan_identity=bound(d['plan']),
        source55_plan_identity=bound(plan['source55_plan']),recipe_identity=bound(plan['recipe']),
        all_six_builds_exit0=len(d['builds'])==6 and all(x['status']=='compiled' and x['returncode']==0 and x['dependencies']['all_shared_in_role_snapshot'] and x['dependencies']['no_live_root_or_borrowed_mpc_support'] for x in d['builds']),
        all_six_TRACE_pairs_exact=all(trace_checks),
        original54_PCM_and_common243=base['complete_PCM_sha256']==frozen['roles']['physical54']['complete_PCM_sha256'] and base['hashes']['common243']==frozen['roles']['physical54']['hashes']['common243'],
        disabled55_PCM_common280_exact=base['complete_PCM_sha256']==off['complete_PCM_sha256'] and base['hashes']['common280']==off['hashes']['common280'],
        protected231_and_cache_exact=len({d['roles'][name]['hashes']['protected231'] for name in roles})==1 and len({d['roles'][name]['cache_hash'] for name in roles})==1,
        all_twelve_phase_rows_pass_literal_limits=len(rows)==12 and all(phase_checks),
        every_role_202_critical_births_qualified=all(x['critical_births']['count']==x['critical_births']['qualified']==202 and not x['critical_births']['unqualified_frames'] for x in (base,off,on)),
        direct_frozen51_and_same54_steady_guards=len(steady)==18 and all(x['passed'] for x in steady),
        all_coverage_true_and_safety_zero=all(all(x['coverage'].values()) and all(v==0 for v in x['safety'].values()) for x in (base,off,on)),
        birth_ledger5022_and_status_histograms=all(sum(birth_counts[name].values())==5022 and birth_counts[name]==d['roles'][name]['birth_status_counts'] for name in roles[1:]),
        scratch_reported_removed_and_independently_absent=d['owned_workspace_removed'] and not Path(d['owned_workspace']).exists(),
        no_timing_quality_device_audio_retention=not any(d[x] for x in ('interpretation_blocked','timing_scored','quality_promotion','device_action','audio_retained','dense_trace_retained')))
    out=OWN/'controlled55-result-audit01';out.mkdir(exist_ok=True)
    result=dict(schema='voxshift-controlled55-retained-scalar-audit-v1',status='PASS_DECLARED_GUARDS_WITH_DIAGNOSTIC_LIMITATION' if all(checks.values()) else 'FAIL',
        recipe=identity(__file__),input=identity(path),checks=checks,phase_max_cycles=max(x['phase_error_max_cycles'] for x in rows),
        increment_max_cycles=max(x['increment_error_max_cycles'] for x in rows),reader_max=max(x['raw_reader_partial_error_max'] for x in rows),
        steady_recomputed=steady,birth_counts=birth_counts,branch_flags=flags,diagnostic_defects=defects,
        original_levels={name:d['roles'][name]['raw_levels'] for name in roles},
        limitations=['No partial-release entry is exercised; only one initial fully released entry.','Two ordinary-drift alignments occur after the fixed scripted-controller window, not in the critical representation spans.',
            'Status8 remains a rejection but loses attempted-branch order/margin/ordinary metadata before early return.','No reduction in whole-run wet peak; baseline and55 peak are equal.',
            'This audit recomputes retained scalar gates/hashes, not dense4411-frame phase arrays that were intentionally cleaned.',
            'No natural-vocal, acquisition, latency, CPU/concurrent-load, hardware or production-promotion claim.'],
        compiler_renderer_audio_device_invoked=False)
    write_json(out/'review.json',result);return result


def nyquist():
    path,d=read('nyquist55-run01');plan=json.loads(Path(d['plan']['path']).read_text());cases=[];failures=[]
    builders=('ordinary-fixed2048','packed-adaptive');expected_keys=set()
    for builder in builders:
        for x in plan['controls']['internal']:expected_keys.add((x['id'],builder,float(x['rate']),float(x['source_hz']),float(x['live_hz']),float(x['P']),float(x['F'])))
        for rate in (44100.,48000.,96000.):
            for P in (.5,2.):
                for F in (.5,2.):expected_keys.add(('accepted_public_pitch_formant_extremes',builder,rate,220.,220.,P,F))
    active_errors=[];legacy_errors=[];expected_failures=[];captures_ok=[]
    for capture in d['captures']:
        enabled=capture['id'].endswith('-on');rows=capture['rows'];keys={(r['id'],r['builder'],r['rate'],r['source_hz'],r['live_hz'],r['P'],r['F']) for r in rows}
        captures_ok.append(capture['status']=='target_controls_complete' and capture['returncode']==0 and len(rows)==32 and keys==expected_keys)
        for row in rows:
            rate,sourceHz,liveHz,P=row['rate'],row['source_hz'],row['live_hz'],row['P'];playback=min(.45,P*sourceHz/rate)*rate
            n=2048
            if row['builder']=='packed-adaptive':
                n=64
                while n<math.ceil(2.*rate/sourceHz):n*=2
                if n*sourceHz<2.*rate:n*=2
            maximum=min(n//2-1,int(math.floor(rate*.5/sourceHz)))
            while maximum>0 and maximum*sourceHz>=rate*.5:maximum-=1
            flags=[row['builder_accepted'],row['source_coefficients_byte_exact'],row['target_finite'],row['table_size']==n,row['source_maximum_harmonic']==maximum,row['captured_clamped_playback_hz']==playback]
            flags.append(len(row['bins'])==14 and {(x['h'],x['channel']) for x in row['bins']}=={(h,c) for h in (1,2,3,49,50,51,100) for c in (0,1)})
            expected_max=0;actual_max_error=0.;row_failures=0
            for item in row['bins']:
                h,ch=item['h'],item['channel'];supported=h<=maximum
                input_value=cmath.rect(.1,.17*h+.23*ch) if supported else 0j
                current=supported and h*playback<rate*.5;legacy=supported and h*P*liveHz<rate*.5
                allowed=current if enabled else legacy
                if allowed:expected_max=max(expected_max,h)
                materialized=complex(*item['materialized']);supplied=complex(*item['input'])
                error=abs(materialized-(input_value if allowed else 0j));actual_max_error=max(actual_max_error,error)
                current_error=abs(materialized-(input_value if current else 0j));legacy_error=abs(materialized-(input_value if legacy else 0j))
                if enabled:active_errors.append(current_error)
                else:legacy_errors.append(legacy_error)
                flags.extend([math.isfinite(error),error<=1.e-6,abs(supplied-input_value)<=2.e-15,item['expected_allowed']==current,item['legacy_live_allowed']==legacy,item['source_supported']==supported])
                if enabled:flags.append(item['cache_within64_exact'])
                if not enabled and current_error>1.e-6:row_failures+=1
            flags.append(row['full_maximum_significant_order']==expected_max)
            if not enabled and not row['accepted_public_extremes']:
                flags.append(row_failures>0 and row['captured_clamped_law_passed'] is False);expected_failures.append((capture['id'],row['id'],row['builder']))
            if enabled:flags.append(row['captured_clamped_law_passed'] is True)
            record=dict(capture=capture['id'],id=row['id'],builder=row['builder'],rate=rate,P=P,F=row['F'],
                expected_full_order=expected_max,observed_full_order=row['full_maximum_significant_order'],unfitted_role_law_error=actual_max_error,passed=all(flags))
            cases.append(record)
            if not record['passed']:failures.append(record)
    checks=dict(result_complete=d['status']=='both_target_builders_nyquist_controls_complete',plan_identity=bound(d['plan']),
        source55_plan_identity=bound(plan['source55_plan']),recipe_identity=bound(plan['recipe']),cpp_identity=bound(plan['cpp']),
        four_builds_exit0=len(d['builds'])==4 and all(x['status']=='compiled' and x['returncode']==0 and x['dependencies']['all_shared_in_role_snapshot'] and x['dependencies']['no_live_root_or_borrowed_mpc_support'] for x in d['builds']),
        all_four_complete_cohorts=len(d['captures'])==4 and all(captures_ok),all128_expected_role_laws_recomputed=len(cases)==128 and not failures,
        all64_active_current_law_cases=sum(x['capture'].endswith('-on') and x['passed'] for x in cases)==64,
        all16_internal_legacy_failures_retained=len(expected_failures)==16,
        scratch_reported_removed_and_independently_absent=d['owned_workspace_removed'] and not Path(d['owned_workspace']).exists(),
        no_timing_quality_audio_or_device=d['no_audio_or_device'] and not any(d[x] for x in ('interpretation_blocked','timing_scored','quality_promotion')))
    out=OWN/'nyquist55-result-audit01';out.mkdir(exist_ok=True)
    result=dict(schema='voxshift-nyquist55-retained-scalar-audit-v1',status='PASS' if all(checks.values()) else 'FAIL',
        recipe=identity(__file__),input=identity(path),checks=checks,case_count=len(cases),active_cases=64,legacy_expected_failures=expected_failures,
        maximum_recomputed_active_coefficient_error=max(active_errors),maximum_recomputed_legacy_coefficient_error=max(legacy_errors),case_results=cases,failures=failures,
        limitations=['Direct target-builder tests with finite authored flat-R4 spectra, not a complete audio renderer or plugin host.',
            'Public Pitch/Formant extremes are direct P/F arguments; flat envelope isolates aliasing and does not validate natural-envelope or host control behavior.',
            'P8 cap case is explicitly injected internal coverage, outside public Pitch±12 knobs.',
            'Coefficient acceptance is measured at target-build times; arbitrary between-retune automation aliasing is not established.',
            'No natural-vocal pulsing, acquisition/latency, callback/CPU/concurrent-load, hardware or production claim.'],compiler_renderer_audio_device_invoked=False)
    write_json(out/'review.json',result);return result


if __name__=='__main__':
    for label,result in (('control',control()),('nyquist',nyquist())):
        print(label,result['status'],result['checks'])
