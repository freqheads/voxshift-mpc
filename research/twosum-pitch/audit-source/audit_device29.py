"""Independent finalized device29 artifact audit; no campaign modules imported."""
from pathlib import Path
import ast, csv, datetime, hashlib, json, math, re, statistics
import numpy as np

ROOT=Path('/private/tmp/voxshift-twosum29-qualification')
OUT=Path(__file__).resolve().parent
ENV=Path('/private/tmp/voxshift-twosum29-published-env/lib/python3.13/site-packages')
PYTHON='/private/tmp/voxshift-twosum29-published-env/bin/python'
STUDY='full26_selector4_deferred8_startup1'
PIN='a565afbbbfeeaeebe193451c12f1a19dc6deb69a'
DEADLINE=128/44100
WARMUP,ITERATIONS,PAIRS=242,2048,6
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
J=lambda p:json.loads(Path(p).read_text())
I=lambda p:{'path':str(p),'sha256':H(p)}


def expect(ok,message):
    if not ok:raise AssertionError(message)


def close(a,b):return math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)


def quantile(values,p):
    values=sorted(values);position=(len(values)-1)*p;lo=int(position);hi=min(lo+1,len(values)-1)
    return values[lo]+(values[hi]-values[lo])*(position-lo)


def run():
    root=ROOT;checks=[];stat_checks=0;mismatches=[];remote_dirs=set()
    # Actual finalized device exit is checked before any device result is opened.
    proc_path=root/'process-device29.json';proc=J(proc_path)
    expect(proc['returncode']==0 and proc['ended_unix']>=proc['started_unix'] and proc['stage']=='device' and proc['study']==STUDY,'final actual exited device process first')
    def binding(kind,row):
        expect(not re.search(r'(?:workers/|agent)(?:070|094|060)(?:/|$)',row['path']),'prohibited source')
        expect(I(row['path'])=={k:row[k] for k in ('path','sha256')},kind+' hash/path');checks.append({'kind':kind,**I(row['path'])})
    def compare(actual,expected,path):
        nonlocal stat_checks
        if isinstance(expected,dict):
            expect(isinstance(actual,dict) and set(actual)==set(expected),path+' dictionary keys')
            for key,value in expected.items():compare(actual[key],value,path+'/'+str(key))
        elif isinstance(expected,list):
            expect(isinstance(actual,list) and len(actual)==len(expected),path+' list length')
            for n,value in enumerate(expected):compare(actual[n],value,path+'/'+str(n))
        else:
            stat_checks+=1
            if actual!=expected:mismatches.append({'path':path,'reported':actual,'recomputed':expected})
    def clock_stats(values):
        return {'mean':float(values.mean()),'p99':float(np.percentile(values,99,method='linear')),'max':float(values.max()),'misses_ge_deadline':int(np.count_nonzero(values>=DEADLINE))}
    def describe(rows,with_count=False):
        arr=np.asarray(rows,dtype=float)
        cohorts={'all_callbacks_including_cold':arr,'warmup':arr[:WARMUP],'measured':arr[WARMUP:]}
        return {name:({'callbacks':len(part)} if with_count else {})|{clock:clock_stats(part[:,n]) for n,clock in enumerate(('wall','cpu'))} for name,part in cohorts.items()}
    for key in ('artifact','log','execution_binding'):binding('device_process_'+key,proc[key])
    summary=J(proc['artifact']['path']);folder=Path(proc['artifact']['path']).parent
    expect(summary['temporary_cleanup']=='Exact owned binaries/metadata and empty remote directory removed','final actual device cleanup required')
    source=J(root/'source-binding29.json');manifest=J(root/'preparation-manifest29.json')
    expect(H(root/'preparation-manifest29.json')=='dcef16630e5004f08fe46206024fe3a43be2bfead7d95b73ee8713a998240e56','exact frozen reviewed source manifest')
    for name,digest in manifest['files'].items():binding('frozen_source',{'path':str(root/name),'sha256':digest})
    native_review=Path('/private/tmp/voxshift-twosum29-native-independent-review/native-audit.json')
    binding('completed_independent_native_review',{'path':str(native_review),'sha256':'bf3cf33dff1b7f9f4399a91a6a4b6ea8ee2e05a46cb6411df4c578c2754b3e6e'})
    native_audit=J(native_review)
    for row in native_audit['file_bindings']:binding('reused_native_closure_'+row['kind'],row)
    binding('native_admission',native_audit['native_admission'])
    native_admission=J(native_audit['native_admission']['path'])
    expect(native_admission['target']=='native' and native_admission['full60_quality_pitch_bridge_gate_pass'] is True and native_admission['complete_ARM_callback_gate_pass'] is False,'limited matching native gate')
    package={'package':'freqheads-dsp-lab','version':'1.2.0.dev29','source_commit':PIN}
    expect(source['dsp_lab']==package,'actual shared29 package')
    installed={p.name:H(p) for p in (ENV/'dsp_lab/include/dsp_lab').glob('*.hpp')}
    expect(installed==source['shared_headers'] and len(installed)==59,'all59 installed headers exact')
    direct=J(ENV/'freqheads_dsp_lab-1.2.0.dev29.dist-info/direct_url.json')
    expect(direct['vcs_info']['commit_id']==PIN and not direct.get('dir_info',{}).get('editable'),'immutable noneditable29')
    ready=J(root/'execution-binding29.json')
    expect(proc['execution_binding']==I(root/'execution-binding29.json') and ready['source_manifest']==I(root/'preparation-manifest29.json') and ready['source_binding']==I(root/'source-binding29.json'),'source/execution closure')
    build=J(root/'build29-full.json');probe=J(root/'probe-build29.json')
    expect(build['dsp_lab']==probe['dsp_lab']==package and build['candidate_backend']==source['candidate_backend'] and build['shared_headers']==source['shared_headers'],'actual29 target artifacts')
    for role,entry in build['projects'].items():
        expect(entry['returncode']==0 and entry['source_headers']==source['source_files'][role],'actual built14 role')
        for name,digest in entry['source_headers'].items():binding('actual_project_'+role,{'path':str(Path(entry['path'])/'src'/name),'sha256':digest})
        for relative,digest in entry['binaries'].items():binding('actual_library_'+role,{'path':str(Path(entry['path'])/relative),'sha256':digest})
    selected=J(root/'composition-definitions29-full.json')
    expect(build['definitions']['reference']==source['reference_definitions'] and build['definitions']['candidate']==[f'{k}={v}' for k,v in selected.items()] and len(selected)==27 and selected['VOXSHIFT_RESEARCH_PITCH_BACKEND']==4 and selected['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==1,'actual COMMON5/exact27 selector4/startup1')
    expect(not {'VOXSHIFT_RESEARCH_FINITE_RENDER_FFT','VOXSHIFT_RESEARCH_RENDER_FFT_BANK'}&set(selected),'ordinary render path only')
    for role,path in source['source_roots'].items():expect({p.name:H(p) for p in Path(path).iterdir() if p.is_file()}==source['source_files'][role] and len(source['source_files'][role])==14,'source14 unchanged')
    for path,row in source['quality_source_bindings'].items():
        binding('quality_source',{'path':path,'sha256':row['sha256']})
        if 'functions' in row:
            text=Path(path).read_text();nodes={n.name:n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)}
            expect(all(hashlib.sha256(ast.get_source_segment(text,nodes[name]).encode()).hexdigest()==digest for name,digest in row['functions'].items()),'named quality functions exact')
    authorization=J(root/'root-arm-authorization29.json')
    expect(authorization['schema']=='voxshift-twosum29-root-arm-research-execution-v1' and authorization['approved'] is True and authorization['source_manifest']==I(root/'preparation-manifest29.json') and authorization['native_admission']==I(root/'native-admission29.json'),'distinct actual root ARM authorization binds exact native/source gates')
    witness=J(root/'arm-witness29.json');wbuild=J(root/'arm-witness-build29.json')
    expect(witness['schema']=='voxshift-twosum29-actual-arm-witness-v1' and witness['passed'] is True and witness['status']=='passed_actual_source_bound_ARM_member_witness' and witness['architecture']=='aarch64' and witness['cleanup']=='Exact owned witness binaries and empty directory removed','actual completed ARM member witness')
    expect(witness['source_binding']==wbuild['source_binding']==I(root/'source-binding29.json') and witness['dsp_lab']==wbuild['dsp_lab']==package and witness['authorization']==wbuild['authorization']==I(root/'root-arm-authorization29.json') and witness['build']==I(root/'arm-witness-build29.json'),'actualARM source/build/authorization closure')
    expect(wbuild['witness_source']==source['fixtures']['engine29.cpp'] and wbuild['build_receipt']==I(root/'build29-full.json') and wbuild['status']=='built_not_executed','exact frozen engine fixture ARM build')
    for stage in ('arm-witness-build','arm-witness'):
        record=J(root/('process-'+stage+'29.json'))
        expect(record['returncode']==0 and record['ended_unix']>=record['started_unix'] and record['execution_binding']==I(root/'execution-binding29.json'),'completed actualARM witness process')
        expected_script='build_arm_witness29.py' if stage=='arm-witness-build' else 'run_arm_witness29.py'
        expect(record['argv']==[PYTHON,str(root/expected_script),'--root-authorization',str(root/'root-arm-authorization29.json')],'actualARM witness argv')
        for key in ('log','artifact','execution_binding'):binding(stage+'_'+key,record[key])
    expect(set(witness['runs'])==set(wbuild['builds'])=={'2','4'},'both actual selector witnesses')
    for selector,compiled in ((2,1),(4,2)):
        row=witness['runs'][str(selector)];functional=row['functional'];compiled_row=wbuild['builds'][str(selector)]
        binding('witness_binary_'+str(selector),compiled_row)
        expect(compiled_row['returncode']==0 and '-O2' in compiled_row['argv'] and '-mcpu=cortex_a55' in compiled_row['argv'] and compiled_row['argv'][compiled_row['argv'].index('-target')+1]=='aarch64-linux-gnu.2.31','actual A55 witness compile')
        definitions=dict(selected,VOXSHIFT_RESEARCH_PITCH_BACKEND=selector)
        expect([v[2:] for v in compiled_row['argv'] if v.startswith('-DVOXSHIFT_') and v!='-DVOXSHIFT_REALTIME_TEST_ACCESS=1']==[f'{k}={v}' for k,v in definitions.items()] and '-DVOXSHIFT_REALTIME_TEST_ACCESS=1' in compiled_row['argv'],'exact actualARM selector definitions/friend fixture')
        expect(row['returncode']==0 and row['output_bytes']==11025*8 and re.fullmatch('[0-9a-f]{64}',row['output_sha256']),'complete actualARM witness stream')
        expect(functional['schema']=='voxshift29-actual-engine-witness-v1' and functional['passed'] and (functional['selector'],functional['requested'],functional['compiled'],functional['storage'],functional['update'],functional['startup'],functional['maximum_pending'])==(selector,4 if selector==4 else 3,compiled,1,1,1,7),'actual selected member traits/compiled arithmetic')
        expect(functional['rate']==44100 and functional['frames']==11025 and functional['latency_samples']==0 and functional['finite_output'] and all(functional[k]>0 for k in ('pitch_updates','model_updates','target_updates')),'actual processed witness model path')
        expect(all(functional[k]==0 for k in ('tick_allocations','tick_frees','reset_allocations','reset_frees','model_failures','filter_failures','future_reads','stale_reads')) and not functional.get('forced_allocation_control'),'actualARM zero C++ RT allocation/model/read failures')
        expect(all(math.isfinite(functional[k]) for k in ('model_gain_l','model_gain_r')),'finite actualARM model gains')
    for key in ('actual_member_tracker_size','actual_member_tracker_align','RealtimeEngine_size','RealtimeEngine_align'):expect(witness['runs']['2']['functional'][key]==witness['runs']['4']['functional'][key],'observed actualARM member/engine layout equality')
    window_path=root/'device-window29.json';window=J(window_path)
    expect(window['schema']=='voxshift-twosum29-device-window-v1' and window['window']==summary['quiet_window'] and window['started_unix']<=proc['started_unix'],'actual device window identity/lifetime')
    expect(window['scope']=='MPC device exclusivity only; other Mac work may continue. No Mac CPU or cross-window quiet-context speedup claim.' and len(window['fresh_ACKs'])==3 and all(v.startswith('DEVICE-FREE') for v in window['fresh_ACKs'].values()),'three recorded fresh DEVICE-FREE ACKs/device-only scope')
    expect(window['user_authorized_cross_chat_coordination'] is True and window['MPC_app_install_restart_or_scheduling_changes'] is False and window['cold_callbacks_thresholds_and_case_stop_unchanged'] is True,'unchanged root device coordination boundary')
    binding('device_window_source',window['source'])
    expect(all(window['source_verified_clock_boundaries'].values()),'recorded buffered input/output boundary source review')
    probe_text=(root/'alternative_telemetry_probe.cpp').read_text()
    expect(probe_text.index('std::fread')<probe_text.index('if(!mpcLoad')<probe_text.index('for(std::size_t n=0;n<callbacks;++n)')<probe_text.index('std::fwrite') and 'const auto callback=[&]{plugin.e->processReplacing(plugin.e,in,out,block);};' in probe_text and 'measure_batch(callback,0,1)' in probe_text,'input buffered before loop/output after; only processReplacing in measured callback')
    plan=J(summary['plan']['path']);binding('device_plan',summary['plan'])
    expect(plan['study']==STUDY and plan['target_identity']==summary['target']=='device' and plan['package']==package and summary['candidate_backend']==plan['candidate_backend']==source['candidate_backend'],'actual device study/package/backend')
    expect(plan['root_arm_authorization']==I(root/'root-arm-authorization29.json') and plan['arm_member_witness']==I(root/'arm-witness29.json'),'target plan bound actualARM authorization/witness')
    for key in ('parent_input_plan','adapter','probe_source','probe_recipe','build_receipt','quality_receipt','quality_adapter','probe','remote_adapter'):binding('plan_'+key,plan[key])
    for role,row in plan['libraries'].items():binding('ARM_library_'+role,row)
    for role in ('reference','candidate'):
        project=build['projects'][role];relative='build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
        expect(plan['libraries'][role]=={'path':str(Path(project['path'])/relative),'sha256':project['binaries'][relative]},'actual ARM target library')
    original=J(build['prior_reference_build']['path']);old_project=original['projects']['reference'];relative='build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so'
    expect(original['dsp_lab']['source_commit']=='a9406cb434876ba8ab3d977e418b573e49b562d4' and plan['libraries']['pin17-reference']=={'path':str(Path(old_project['path'])/relative),'sha256':old_project['binaries'][relative]},'actual ARM old17 bridge')
    expect(plan['probe']=={k:probe['builds']['arm64'][k] for k in ('path','sha256')} and plan['quality_source_binding']==source['quality_source_bindings'],'actual ARM probe and frozen quality')
    expect(proc['argv']==[PYTHON,str(root/'compare_twosum29.py'),'run','--plan',str(root/'device-plan29.json'),'--target','device','--quiet-window',summary['quiet_window'],'--output',str(folder)],'actual exact executed device command')
    expect(proc['started_unix']<=summary['started_unix']<=summary['ended_unix']<=proc['ended_unix'],'summary inside finalized process')
    cases=plan['cases'];ids=[c['id'] for c in cases]
    expect(cases==J(root/'original20-inputs-controls29.json')['cases'] and len(ids)==len(set(ids))==20 and summary['preflight_case_order']==ids and list(summary['preflights'])==ids,'all original20 input/control metadata/order')
    expect((plan['rate'],plan['block'],plan['warmup'],plan['iterations'],plan['deadline_seconds'])==(44100,128,WARMUP,ITERATIONS,DEADLINE) and plan['orders']==[['reference','candidate'],['candidate','reference']]*3,'fixed callbacks/pairs')
    expect(summary['all_declared_preflights_completed'] and summary['all_untimed_output_pitch_gates_pass'] and not summary['preflights_only'] and summary['timing_started'],'all before-timing gates complete')
    actual_evidence={str(p.relative_to(folder)):H(p) for p in sorted(folder.rglob('*.json')) if p.is_file()}
    timed_cases=list(summary['comparisons'])
    expect(actual_evidence==proc['evidence_files'] and len(actual_evidence)==124+12*len(timed_cases),'complete raw evidence closure with exactly12 timed records per case')
    def raw_record(path,case,label,timed):
        raw=J(path);meta=raw['metadata'];own=raw['own'];argv=raw['argv'];directory=str(Path(argv[0]).parent);remote_dirs.add(directory)
        expect(re.fullmatch(r'/tmp/voxshift-pitch-band\.[A-Za-z0-9]+',directory) and argv[:5]==[directory+'/probe',directory+'/'+label+'.so','44100','128',directory+'/metadata.json'],'exact owned remote role argv')
        expect([float(x) for x in argv[5:]]==[float(case['pitch']),float(case['formant']),float(timed)]+[float(case[k]) for k in ('drive','mode','mix','bypass','link','output')],'actual static controls/timed selector')
        expect(all(meta[k]==v for k,v in {'rate':44100,'block':128,'frames':293120,'latency_samples':0,'timed':timed}.items()),'complete raw callback contract')
        rows=meta['callbacks'];expect(len(rows)==2290 and all(len(r)==4 and all(math.isfinite(x) for x in r) and r[0]>=0 and r[1]>=0 for r in rows),'all2290 finite four-column callbacks')
        if timed:expect(all(r[0]>0 and all(isinstance(x,int) and 0<=x<=7 for x in r[2:]) for r in rows),'actual positive wall/core endpoints')
        else:expect(all(r[:2]==[0,0] and r[2:]==[-1,-1] for r in rows),'untimed clocks zero/endpoints unavailable')
        expect(meta['cpu_boundaries']==[r[2:] for r in rows],'CPU endpoints complete duplicate')
        for key in ('normalized_controls','rate','block','frames','latency_samples','clock','fp_environment'):expect(own[key]==meta[key],'raw OWN '+key)
        expect(own['clock']=='clock_gettime(CLOCK_PROCESS_CPUTIME_ID)' and re.fullmatch('[0-9a-f]{64}',own['output_sha256']),'full output digest/processCPU clock')
        controls=[(case[k]-lo)/span for k,lo,span in zip(('output','pitch','formant','link','mode','drive','mix','bypass'),(-24,-12,-12,0,0,0,0,0),(36,24,24,1,2,100,100,1))]
        expect(len(own['normalized_controls'])==8 and all(abs(a-b)<=1e-7 for a,b in zip(own['normalized_controls'],controls)),'normalized controls exact')
        expect(meta['fp_environment']['all_observed_round_to_nearest'] and meta['fp_environment']['observed_caller_fpcr_preserved'],'outside-callback FP contract')
        return raw
    preflight_rows=[];pitches=[]
    for case in cases:
        cid=case['id'];expect(list(summary['preflights'][cid])==['reference','pin17-reference','candidate'],'original three preflight roles')
        for label,item in summary['preflights'][cid].items():
            path=folder/(cid+'-'+label+'-preflight.json');raw=raw_record(path,case,label,False);pitch=raw['metadata'].get('unfitted_output_pitch')
            expect(raw['own']==item['own'] and pitch==item['unfitted_output_pitch'],'raw/summary complete OWN and pitch identity')
            if pitch is not None:
                expected_hz=case['hz']*2**(case['pitch']/12)
                expect(pitch['passed'] and pitch['fitting']=='none' and pitch['expected_hz']==expected_hz and pitch['cents_limit']==25. and [c['channel'] for c in pitch['channels']]==[0,1],'stereo25-cent pitch metadata')
                for ch in pitch['channels']:
                    error=1200*math.log2(ch['observation']['frequency_hz']/expected_hz)
                    expect(ch['observation']['voiced'] and math.isfinite(error) and abs(error)<=25 and ch['passed'] and close(error,ch['error_cents']),'actual independent pitch arithmetic/25cent gate')
                pitches.append({'case':cid,'role':label,'errors_cents':[c['error_cents'] for c in pitch['channels']]})
            preflight_rows.append({'case':cid,'role':label,**I(path),'callbacks':2290,'own':raw['own'],'pitch_gate':pitch is not None})
        expect(summary['preflights'][cid]['reference']['own']==summary['preflights'][cid]['pin17-reference']['own'],'full old17/shared17 to fresh original17/shared29 OWN bridge')
    expect(len(preflight_rows)==60 and len(pitches)==12,'all60/12 before timing')
    expect(len(summary['observer_calibration'])==4 and [p['expected_hz'] for p in summary['observer_calibration']]==[110.,400.,440.,1600.] and all(p['passed'] and p['cents_limit']==25 and all(c['passed'] and abs(c['error_cents'])<=25 for c in p['channels']) for p in summary['observer_calibration']),'four observer calibrations')
    quality = J(folder / 'numerical-quality/summary.json')
    expect(quality == summary['numerical_quality'] and quality['pass'] and quality['expected_cases'] == quality['actual_cases'] == 20 and quality['calibration_pass'] and quality['numeric_spectral_pass'] and quality['pin17_pin29_exact_pass'] and list(quality['cases']) == ids and list(quality['pin17_bridge']) == ids and quality['named_function_sources'] == source['quality_source_bindings'], 'all20 complete quality/bridge/cohort identities')
    calibration = J(folder / 'numerical-quality/calibration.json')
    expect(calibration['pass'] and len(calibration['numeric_controls']) == 8 and all(v['correct_outcome'] and v['expected_pass'] == v['observed_pass'] == (v['control'] in ('identity', 'quiet_identity')) for v in calibration['numeric_controls']), 'all eight scalar calibration controls with expected outcomes')
    binding('spectral_calibration', calibration['spectral'])
    spectral_calibration = J(calibration['spectral']['path'])
    expect(spectral_calibration['pass'] and len(spectral_calibration['controls']) == 20 and all(v['correct_outcome'] and v['expected_pass'] == v['observed_pass'] for v in spectral_calibration['controls']), 'all20 spectral calibration controls')
    policy=J('/private/tmp/voxshift-latency2/root/safe-unfitted-arithmetic-policy.json')['unfitted_arithmetic_gate'];quality_rows=[]
    for case in cases:
        cid=case['id'];qref=quality['cases'][cid];binding('quality_case',qref);q=J(qref['path']);expect(q['case']==case and qref['pass'] and q['pass'] and q['numeric']['pass'] and q['spectral']['pass'] and not q['numeric']['failures'] and not q['spectral']['failures'],'per-case complete quality pass');binding('reference_context',q['reference_context']);context=J(q['reference_context']['path']);expect(context['case']==case and context['before_candidate_output_access'] and context['reference_own']==summary['preflights'][cid]['reference']['own'] and context['policy_source']==source['quality_source_bindings'],'pre-candidate context binding')
        bridge=J(folder/'numerical-quality'/(cid+'-pin17-bridge.json'));expect(bridge==quality['pin17_bridge'][cid] and bridge['pass'] and bridge['full_output_bytes_exact'] and bridge['accepted_controls_exact'],'old17 full byte/control bridge')
        numeric=q['numeric'];whole=numeric['whole'];local=numeric['local10ms'];expect(whole['frames']==local['frames']==293120 and whole['channels']==local['channels']==2 and whole['arithmetic']==local['arithmetic']=='float64_before_subtraction','numeric complete support')
        expect(len(whole['supports'])==1 and whole['supports'][0]['start_frame']==0 and whole['supports'][0]['stop_frame']==293120 and len(local['supports'])==len(context['numeric'])==665,'numeric coverage count')
        expect([m['channel'] for m in whole['supports'][0]['channels']]==[0,1] and all([m['channel'] for m in support['channels']]==[0,1] for support in local['supports']),'both complete scalar channels')
        for m in whole['supports'][0]['channels']:
            if m['reference_rms_fs']>=policy['whole_case_if_reference_rms_at_least']:
                expect(m['nrms']<=policy['whole_case_max_nrms_E_over_R'] and m['residual_rms_fs']<=policy['whole_case_max_residual_rms_fs'] and m['max_abs_error_fs']<=policy['whole_case_max_absolute_sample_error_fs'] and abs(m['level_delta_db'])<=policy['whole_case_max_absolute_level_delta_db'],'whole scalar thresholds')
            else:expect(m['residual_rms_fs']<=policy['quiet_case_max_residual_rms_fs'] and m['max_abs_error_fs']<=policy['quiet_case_max_absolute_sample_error_fs'],'quiet scalar thresholds')
            expect(m['peak_increase_fs']<=.005 and abs(m['residual_dc_fs'])<=1e-5 and m['max_adjacent_residual_difference_fs']<=.005,'peak/DC/edge thresholds')
        stop=0
        for support,frozen in zip(local['supports'],context['numeric']):
            expect(support['start_frame']==stop==frozen['start_frame'] and support['stop_frame']==frozen['stop_frame'],'all local support continuity');stop=support['stop_frame']
            for m in support['channels']:
                ch=m['channel'];active=frozen['active'][ch];dropout=frozen['input_active'][ch] and m['candidate_rms_fs']<.001*frozen['input_rms_fs'][ch]
                expect(m['frozen_active']==active and m['baseline_dropout']==frozen['baseline_dropout'][ch] and m['candidate_dropout']==dropout and not(dropout and not frozen['baseline_dropout'][ch]),'local activity/dropout')
                if active:expect(m['nrms']<=.01 and m['adjacent_residual_rms_fs']<=.0005,'local active thresholds')
                if active and m['reference_rms_fs']>=.001:expect(abs(m['level_delta_db'])<=.1,'local level threshold')
        expect(stop==293120,'local final support')
        spec=q['spectral'];frozen=context['spectral'];expect(spec['broadband_pass'] and spec['designated_grid_harmonic_pass']==(True if frozen['harmonics']['applicable'] else None),'spectral pass components');expect(frozen['nperseg']==2822 and frozen['hop']==706 and len(frozen['complete_windows'])==412,'full spectral supports')
        expect(all(w['stft_index']==n+2 and w['center_frame']==(n+2)*706 and w['start_frame']==w['center_frame']-1411 and w['stop_frame']==w['start_frame']+2822 and w['stop_frame']<=293120 for n,w in enumerate(frozen['complete_windows'])),'all complete frozen STFT-grid support coordinates')
        expect(len(spec['candidate_band_db'])==len(frozen['reference_band_db'])==len(frozen['active_band'])==len(frozen['edges_hz'])-1 and len(spec['channels'])==2,'all spectral bands and stereo channels')
        active_values=[[],[]];inactive_values=[[],[]]
        for band,cchannels in enumerate(spec['candidate_band_db']):
            expect(len(cchannels)==len(frozen['reference_band_db'][band])==len(frozen['active_band'][band])==2,'complete stereo spectral band')
            for ch,values in enumerate(cchannels):
                expect(all(len(v)==412 for v in (values,frozen['reference_band_db'][band][ch],frozen['active_band'][band][ch],spec['raw_band_delta_db'][band][ch],spec['inactive_ceiling_db'][band][ch],spec['inactive_margin_db'][band][ch],spec['scored_active_cells'][band][ch],spec['scored_inactive_cells'][band][ch])),'all spectral windows')
                for n,cdb in enumerate(values):
                    rdb=frozen['reference_band_db'][band][ch][n];delta=cdb-rdb;cap=max(rdb+.5,-80.);margin=cdb-cap;aw=frozen['complete_windows'][n]['active'][ch];ab=frozen['active_band'][band][ch][n]
                    expect(close(spec['raw_band_delta_db'][band][ch][n],delta) and close(spec['inactive_ceiling_db'][band][ch][n],cap) and close(spec['inactive_margin_db'][band][ch][n],margin),'stored spectral arithmetic')
                    expect(spec['scored_active_cells'][band][ch][n]==(aw and ab) and spec['scored_inactive_cells'][band][ch][n]==(aw and not ab),'frozen spectral masks')
                    if aw and ab:expect(abs(delta)<=.5,'active spectral cell threshold');active_values[ch].append(delta)
                    if aw and not ab:expect(margin<=0,'quiet/inactive spectral cap');inactive_values[ch].append(margin)
        for ch,row in enumerate(spec['channels']):
            vals=active_values[ch];margins=inactive_values[ch];expect(row['active_cells']==len(vals) and row['inactive_cells']==len(margins),'all spectral cell counts')
            if vals:
                rms=(sum(x*x for x in vals)/len(vals))**.5;p99=quantile([abs(x) for x in vals],.99);mx=max(map(abs,vals));expect(rms<=.1 and p99<=.3 and mx<=.5 and close(row['active_rms_delta_db'],rms) and close(row['active_p99_absolute_delta_db'],p99) and close(row['active_max_absolute_delta_db'],mx),'spectral aggregate thresholds')
            if margins:expect(close(row['inactive_max_margin_db'],max(margins)),'inactive aggregate')
        h=frozen['harmonics'];expected_applicable=case['mode']==0 and case['fixture'] in ['rich','boundary-hf'];expect(h['applicable']==expected_applicable,'prospective harmonic applicability')
        expected_harmonics=[]
        if h['applicable']:
            for region in h['regions']:
                for hrow in region['channels']:expected_harmonics.append((region,hrow))
        expect(len(spec['harmonics'])==len(expected_harmonics),'all harmonic regions/channels')
        for measured,(region,hr) in zip(spec['harmonics'],expected_harmonics):
            expect(measured['region']==region['name'] and measured['channel']==hr['channel'] and measured['active']==hr['active'],'harmonic identity/mask')
            expect(len(measured['candidate_db'])==len(hr['reference_db'])==len(measured['delta_db'])==len(measured['inactive_ceiling_db'])==len(hr['active']),'complete harmonic arrays')
            for cdb,rdb,delta,cap,active in zip(measured['candidate_db'],hr['reference_db'],measured['delta_db'],measured['inactive_ceiling_db'],hr['active']):
                expect(close(delta,cdb-rdb) and close(cap,max(rdb+.5,-80.)),'harmonic arithmetic');expect(abs(delta)<=.25 if active else cdb<=cap,'harmonic threshold')
        quality_rows.append({'case':cid,'quality':I(qref['path']),'context':I(q['reference_context']['path']),'bridge':I(folder/'numerical-quality'/(cid+'-pin17-bridge.json')),'local_windows':665,'complete_spectral_windows':412,'spectral_active_cells':sum(map(len,active_values)),'spectral_inactive_cells':sum(map(len,inactive_values)),'harmonic_applicable':h['applicable'],'harmonic_channel_regions':len(spec['harmonics']),'exact_candidate_output':q['exact_complete_output'],'whole_max_abs_error_fs':max(m['max_abs_error_fs'] for m in whole['supports'][0]['channels']),'whole_max_nrms':max(m['nrms'] for m in whole['supports'][0]['channels'])})
    expect(timed_cases==list(summary['pairs'])==summary['recorded_timing_case_starts']==plan['timing_case_order'][:len(timed_cases)] and 0<len(timed_cases)<=20,'exact completed timing-order prefix')
    expected_names={f'{cid}-pair{n}-{label}.json' for cid in timed_cases for n in range(6) for label in ('reference','candidate')}
    expect(expected_names=={p.name for p in folder.glob('*-pair*-*.json')},'all and only complete timed raw files')
    timed_files=[];misses=[];recomputed={};paired_recomputed={};cpu_counts={};migrations=[];total_rows=0
    for cid in timed_cases:
        case=next(c for c in cases if c['id']==cid);reported=summary['pairs'][cid]
        expect(reported['pair_count']==6 and len(reported['pairs'])==6 and reported['filtering']=='none' and reported['normalization']=='raw batch totals divided only by explicit iterations','six unfiltered alternating pairs')
        all_rows={label:[] for label in ('reference','candidate')};derived_pairs=[];per_run=[]
        for n,pair in enumerate(reported['pairs']):
            order=plan['orders'][n]
            expect(pair['pair_index']==n and pair['metadata']['order']==order and list(pair['metadata']['callback_summary'])==order,'pair position and declared AB/BA order')
            totals={};summaries={}
            for label in order:
                path=folder/f'{cid}-pair{n}-{label}.json';raw=raw_record(path,case,label,True)
                expect(raw['own']==summary['preflights'][cid][label]['own'],'every timed complete OWN equals own preflight')
                rows=raw['metadata']['callbacks'];array=np.asarray(rows,dtype=float);total_rows+=len(rows);all_rows[label].append(array)
                desc=describe(rows,True);compare(pair['metadata']['callback_summary'][label],desc,f'{cid}/pair{n}/{label}/cohorts');summaries[label]=desc
                measured=array[WARMUP:]
                totals[label]={'wall_seconds':float(measured[:,0].sum()),'cpu_seconds':float(measured[:,1].sum()),'iterations':ITERATIONS,'warmup_iterations':WARMUP}
                compare(pair[label],totals[label],f'{cid}/pair{n}/{label}/totals')
                cores={}
                for index,row in enumerate(rows):
                    key=f'{row[2]}->{row[3]}';cores[key]=cores.get(key,0)+1;cpu_counts[key]=cpu_counts.get(key,0)+1
                    if row[2]!=row[3]:migrations.append({'case':cid,'pair':n,'role':label,'callback_index_zero_based':index,'cpu_before':row[2],'cpu_after':row[3]})
                    if row[0]>=DEADLINE or row[1]>=DEADLINE:
                        misses.append({'case':cid,'pair':n,'role':label,'callback_index_zero_based':index,'callback_ordinal_one_based':index+1,'cohort':'warmup' if index<WARMUP else 'measured','start_frame':index*128,'stop_frame_exclusive':(index+1)*128,'wall_seconds':row[0],'cpu_seconds':row[1],'wall_miss_ge_deadline':row[0]>=DEADLINE,'cpu_miss_ge_deadline':row[1]>=DEADLINE,'cpu_before':row[2],'cpu_after':row[3],'raw_file':str(path)})
                timed_files.append({'case':cid,'pair':n,'role':label,**I(path),'callbacks':2290,'warmup_callbacks':242,'measured_callbacks':2048,'every_positional_row_used_once':True,'whole_OWN_equals_preflight':True,'cpu_endpoint_counts':cores,'cohorts':desc})
            derived={}
            for clock in ('wall','cpu'):
                key=clock+'_seconds';a,b=(totals[label][key]/ITERATIONS for label in ('reference','candidate'))
                derived[clock]={'reference_seconds_per_iteration':a,'candidate_seconds_per_iteration':b,'speedup':a/b if a>0 and b>0 else None,'reduction_percent':100*(1-b/a) if a>0 and b>0 else None}
            compare(pair['derived'],derived,f'{cid}/pair{n}/derived');derived_pairs.append(derived)
            per_run.append({'pair_index':n,'order':order,'totals':totals,'cohorts':summaries,'derived_descriptive_same_device_window_only':derived,
                            'candidate_minus_reference':{cohort:{clock:{field:summaries['candidate'][cohort][clock][field]-summaries['reference'][cohort][clock][field] for field in ('p99','max')} for clock in ('wall','cpu')} for cohort in ('all_callbacks_including_cold','warmup','measured')}})
        statistics_recomputed={}
        for clock in ('wall','cpu'):
            statistics_recomputed[clock]={}
            for metric in ('reference_seconds_per_iteration','candidate_seconds_per_iteration','speedup','reduction_percent'):
                values=[p[clock][metric] for p in derived_pairs];undefined=sum(v is None for v in values)
                median=statistics.median(values) if not undefined else None
                statistics_recomputed[clock][metric]={'count':6,'undefined_count':undefined,'minimum':min(values) if not undefined else None,'median':median,'maximum':max(values) if not undefined else None,'mad':statistics.median(abs(v-median) for v in values) if not undefined else None}
        compare(reported['statistics'],statistics_recomputed,cid+'/paired_statistics')
        paired_recomputed[cid]={'pair_count':6,'statistics':statistics_recomputed,'pairs':per_run}
        aggregate={}
        for label,runs in all_rows.items():
            cohorts={'all_callbacks_including_cold':np.concatenate(runs),'warmup':np.concatenate([r[:WARMUP] for r in runs]),'measured':np.concatenate([r[WARMUP:] for r in runs])}
            expect([len(v) for v in cohorts.values()]==[13740,1452,12288],'complete six-run cold/warmup/measured supports')
            aggregate[label]={cohort:{clock:clock_stats(array[:,j]) for j,clock in enumerate(('wall','cpu'))} for cohort,array in cohorts.items()}
        compare(summary['comparisons'][cid]['cohorts'],aggregate,cid+'/aggregate')
        gates={}
        for cohort in ('all_callbacks_including_cold','warmup','measured'):
            a,b=(aggregate[label][cohort]['wall'] for label in ('reference','candidate'))
            gates[cohort]={'deadline_count_no_worse':b['misses_ge_deadline']<=a['misses_ge_deadline'],'p99_no_worse':b['p99']<=a['p99'],'maximum_no_worse':b['max']<=a['max'],'absolute_zero_misses':b['misses_ge_deadline']==0,'absolute_max_below_deadline':b['max']<DEADLINE,'mean_headroom':b['mean']<=.002,'p99_headroom':b['p99']<=.0024}
        compare(summary['comparisons'][cid]['gates'],gates,cid+'/gates');recomputed[cid]={'cohorts':aggregate,'gates':gates}
    expect(total_rows==len(timed_cases)*12*2290 and len(timed_files)==len(timed_cases)*12==len({r['path'] for r in timed_files}),'every retained timed row and record used exactly once')
    remaining=plan['timing_case_order'][len(timed_cases):]
    failing={cid:{cohort:values['wall'] for cohort,values in recomputed[cid]['cohorts']['candidate'].items() if values['wall']['misses_ge_deadline']>0 or values['wall']['p99']>.0024 or values['wall']['max']>=DEADLINE} for cid in timed_cases}
    stop=None
    if any(failing.values()):
        expect(not any(failing[cid] for cid in timed_cases[:-1]) and bool(failing[timed_cases[-1]]),'stop at first completed prospectively failing case')
        stop={'after_complete_case':timed_cases[-1],'completed_pairs':6,'candidate_failed_cohorts':failing[timed_cases[-1]],'rule':plan['policy']['conditional_stop'],'remaining_cases_not_timed':remaining}
        compare(summary['prospective_early_stop'],stop,'prospective_stop')
        expect(summary['status']=='stopped_by_prospective_case_gate','retained stopped status')
    else:
        expect(len(timed_cases)==20 and summary['status']=='completed_descriptive_callback_comparison' and summary['prospective_early_stop'] is None,'complete20 required without prospective stop')
    all_timed=len(timed_cases)==20
    among=all(g['deadline_count_no_worse'] for c in recomputed.values() for g in c['gates'].values())
    comparative=all_timed and all(g[key] for c in recomputed.values() for g in c['gates'].values() for key in ('deadline_count_no_worse','p99_no_worse','maximum_no_worse'))
    absolute=all_timed and all(g[key] for c in recomputed.values() for g in c['gates'].values() for key in ('absolute_zero_misses','absolute_max_below_deadline','mean_headroom','p99_headroom'))
    expect(summary['all_declared_cases_timed']==all_timed and summary['deadline_count_no_increase_observed_among_timed_cases']==among and summary['deadline_count_no_increase_observed']==(all_timed and among) and summary['comparative_no_increase_observed']==comparative and summary['absolute_headroom_pass']==absolute,'all final flags recomputed')
    gate_pass=all_timed and comparative and absolute and stop is None
    expect(summary['cpu_admission'] is False,'descriptive run carries no self-admission')
    admission_path=root/'device-admission29.json';device_admission=None
    if admission_path.exists():
        expect(gate_pass,'failed or incomplete cohort cannot have positive device admission')
        device_admission=J(admission_path)
        expect(device_admission['target']=='device' and device_admission['source_process']==I(proc_path) and device_admission['summary']==I(folder/'summary.json') and device_admission['complete_ARM_callback_gate_pass'] is True and device_admission['CPU_admission_for_declared_synthetic_standalone_callback_cohort_only'] is True and device_admission['production_or_listening_or_physical_delay_admission'] is False,'exact limited device admission')
    expect(not mismatches,'raw statistic/gate mismatch: '+json.dumps(mismatches[:3]))
    expect(len(remote_dirs)==1 and summary['device']['architecture'].strip()=='aarch64','one exact owned directory and observed ARM identity')
    preflight_mtime=max(Path(r['path']).stat().st_mtime_ns for r in preflight_rows)
    quality_mtime=max(p.stat().st_mtime_ns for p in (folder/'numerical-quality').rglob('*.json'))
    timed_mtime=min(Path(r['path']).stat().st_mtime_ns for r in timed_files)
    expect(max(preflight_mtime,quality_mtime)<timed_mtime,'all preflights/quality files precede timings')
    expect(actual_evidence=={str(p.relative_to(folder)):H(p) for p in sorted(folder.rglob('*.json')) if p.is_file()},'complete evidence postcheck unchanged')
    candidate_misses=[r for r in misses if r['role']=='candidate']
    result={'schema':'voxshift-twosum29-independent-device-artifact-audit-v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'status':'complete_declared_callback_gates_pass_pending_root_decision' if gate_pass else 'confirmed_failed_or_incomplete_callback_cohort_no_CPU_admission',
            'complete_declared_callback_gate_pass':gate_pass,'source_process':I(proc_path),'process_returncode':proc['returncode'],
            'summary':I(folder/'summary.json'),'plan':I(summary['plan']['path']),'shared_package':package,
            'source_manifest':I(root/'preparation-manifest29.json'),'completed_native_review':I(native_review),'actual_ARM_witness':I(root/'arm-witness29.json'),
            'root_ARM_authorization':I(root/'root-arm-authorization29.json'),'device_window':I(window_path),'device_window_record':window,
            'method':'Independent retained-artifact/hash/source/JSON inspection and direct NumPy raw-row reductions after root DONE. No campaign recipe/validator import or execution, rerender, build, capture or device call.',
            'target':{'rate':44100,'block':128,'nominal_callback_seconds':DEADLINE,'warmup_callbacks_per_run':242,'measured_callbacks_per_run':2048,'all_callbacks_per_run':2290},
            'file_bindings':checks,'raw_JSON_count':len(actual_evidence),'raw_JSON_hashes':actual_evidence,
            'preflight_count':60,'preflight_callback_rows':137400,'preflights':preflight_rows,'independent_stereo_pitch_gates':pitches,'quality_cases':quality_rows,
            'timed_cases':timed_cases,'remaining_cases_not_timed':remaining,'timed_raw_file_count':len(timed_files),'timed_callback_rows':total_rows,
            'timed_files':timed_files,'recomputed_comparisons':recomputed,'recomputed_pairs':paired_recomputed,'recomputed_stop':stop,
            'reported_statistic_and_gate_checks':stat_checks,'reported_statistic_mismatches':mismatches,'reported_statistic_comparison':'Exact float equality using the same NumPy mean/sum/linear-percentile rules; direct Boolean gates have no tolerance.',
            'numpy_version':np.__version__,'all_wall_or_CPU_deadline_misses':misses,'candidate_wall_or_CPU_deadline_misses':candidate_misses,
            'cpu_endpoint_counts':cpu_counts,'cpu_endpoint_migrations':migrations,'device_identity':summary['device'],'remote_owned_directory':next(iter(remote_dirs)),
            'cleanup':summary['temporary_cleanup'],'device_admission':I(admission_path) if device_admission is not None else None,
            'file_order_corroboration':{'last_preflight_mtime_ns':preflight_mtime,'last_quality_mtime_ns':quality_mtime,'first_timed_mtime_ns':timed_mtime},
            'production_listening_or_physical_delay_admission':False,
            'limits':['Device exclusivity only; Mac work was allowed. No quiet-Mac or cross-window speedup inference. Paired ratios are descriptive within this one device window.',
                      'Incomplete/stopped/failed cases receive no CPU/deadline acceptance; every remaining case is explicitly untimed. Measured-only success does not remove cold misses.',
                      'Row identity is positional within the source-bound complete2290-callback capture; no independent per-row execution identifier or monotonic timestamp exists.',
                      'Transferred digest checks and remote cleanup are in the hash-bound source; no new device call was made to independently inspect remote state.',
                      'The root window receipt records three fresh DEVICE-FREE acknowledgements; this audit does not open other chats/private roots.',
                      'Outside-callback FP snapshots and CPU endpoints do not directly observe every inside-callback FP state or exclude migration away and back.',
                      'Generated full audio was discarded by owned capture cleanup. This review checks fresh retained metrics/full-output digests without rerendering.',
                      'Actual SDK processReplacing observations do not establish installed MPC app underruns, scheduling cause, physical monitoring delay, automation/state/natural54/listening or default/production acceptance.',
                      'Prior shared28 GCC/default-contraction and ARM failures remain separate retained outcomes. No merge, install, restart, release or deployment admission.']}
    report=OUT/'device-audit.json';report.write_text(json.dumps(result,indent=2)+'\n')
    fields=['case','pair','role','callback_index_zero_based','callback_ordinal_one_based','cohort','start_frame','stop_frame_exclusive','wall_seconds','cpu_seconds','wall_miss_ge_deadline','cpu_miss_ge_deadline','cpu_before','cpu_after','raw_file']
    csv_path=OUT/'deadline-misses.csv'
    with csv_path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(misses)
    print(json.dumps({'report':I(report),'miss_csv':I(csv_path),'gate_pass':gate_pass,'raw_JSON_count':len(actual_evidence),'timed_cases':timed_cases,'remaining_untimed':len(remaining),'timed_callback_rows':total_rows,'statistic_checks':stat_checks,'candidate_miss_rows':len(candidate_misses),'candidate_wall_misses':sum(r['wall_miss_ge_deadline'] for r in candidate_misses),'candidate_CPU_misses':sum(r['cpu_miss_ge_deadline'] for r in candidate_misses),'exact_statistic_mismatches':len(mismatches)}))


if __name__=='__main__':run()
