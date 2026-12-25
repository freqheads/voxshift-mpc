"""Independent stdlib-only metadata audit; never imports qualification recipes."""
from pathlib import Path
import hashlib
import json
import math
import struct
import time

ROOT = Path('/private/tmp/voxshift-snapshot32-qualification')
OUT = Path('/private/tmp/voxshift-snapshot32-native-audit')
SDK = Path('/private/tmp/voxshift-snapshot32-sdk-preparation')
RUNTIME = dict(package='freqheads-dsp-lab', version='1.2.0.dev30',
               source_commit='8a2b8359943843c3a99485769f4d340724faedc1')
TOOLS = dict(package='freqheads-dsp-lab', version='1.2.0.dev31',
             source_commit='9907517c53538c7f931437ab9368131868d1fe37')
STUDY = 'current14_runtime30_backend5_snapshot0_to1_full27_to28'
ROLES = {'quality-reference', 'pin17-reference', 'reference', 'candidate'}
COMMON5 = dict(VOXSHIFT_STUDIO_RENDERER=0, VOXSHIFT_GUIDED_STEREO_RENDERER=0,
              VOXSHIFT_RUNTIME_PROFILE=3, VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1,
              VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1)
checks = []
inputs = {}
failures = []

def check(name, condition):
    checks.append(name)
    if not condition:
        failures.append(name)

def read(path):
    path = Path(path)
    assert 'device-quality-timing32' not in path.parts
    assert path.suffix in {'.json', '.py', '.h', '.cpp', '.log'}
    size = path.stat().st_size
    assert size < 16000000, (path, size)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    inputs[str(path)] = {'bytes': size, 'sha256': digest}
    return data

def load(path):
    return json.loads(read(path))

def pointer(name, value):
    data = read(value['path'])
    check(name, hashlib.sha256(data).hexdigest() == value['sha256'])
    return data

def jpointer(name, value):
    return json.loads(pointer(name, value))

def identity(name, value):
    check(name + ':runtime', value['compiled_runtime'] == RUNTIME)
    check(name + ':tools', value['capture_tools'] == TOOLS)

plan = load(ROOT / 'native-plan32.json')
summary = load(ROOT / 'native-quality32/summary.json')
admission = load(ROOT / 'native-admission32.json')
binding = load(ROOT / 'execution-binding32.json')
manifest = load(ROOT / 'execution-manifest32.json')
source_binding = load(ROOT / 'source-binding32.json')
policy = load(ROOT / 'policy32.json')
tools_config = load(ROOT / 'capture-tools31.json')
contract = load(ROOT / 'tested30-python-contract.json')
for name, value in [('plan', plan), ('summary', summary), ('admission', admission),
                    ('binding', binding)]:
    identity(name, value)
check('plan_schema', plan['schema'] == 'voxshift-snapshot32-full-priority-callback-plan-v1')
check('study', plan['study'] == binding['study'] == admission['study'] == STUDY)
check('summary_schema', summary['schema'] == 'voxshift-snapshot32-full-priority-callback-result-v1')
check('native_only_status', summary['target'] == 'native' and
      summary['status'] == 'completed_native_preflights_only_no_timing_no_cpu_admission')
check('untimed_only', summary['preflights_only'] is True and
      summary['timing_started'] is False and summary['cpu_admission'] is False and
      not summary['pairs'] and not summary['comparisons'] and
      not summary['recorded_timing_case_starts'])
check('no_cpu_or_production_admission', admission['full80_quality_pitch_bridge_gate_pass'] is True and
      admission['complete_ARM_callback_gate_pass'] is False and
      admission['CPU_admission_for_declared_synthetic_standalone_callback_cohort_only'] is False and
      admission['production_or_listening_or_physical_delay_admission'] is False)
check('fixed128_44100_fullstream', (plan['rate'], plan['block'], plan['warmup'], plan['iterations']) ==
      (44100, 128, 242, 2048))
check('policy_exact', plan['policy'] == policy and policy['no_filtering_or_retries'] is True)
for name, p in [('plan_source',plan['source_binding']),('plan_execution',plan['execution_binding']),
                ('binding_source',binding['source_binding']),('binding_manifest',binding['execution_manifest']),
                ('plan_tools',plan['capture_tools_binding']),('manifest_source',manifest['source_binding']),
                ('manifest_tools',manifest['capture_tools']),('manifest_contract',manifest['tested30_python_contract']),
                ('admission_summary',admission['summary']),('admission_process',admission['source_process']),
                ('admission_member',admission['native_member_witness']),('plan_member',plan['native_member_witness'])]:
    pointer(name, p)
functional=jpointer('source_functional_receipt',plan['quality_receipt'])
check('source_functional_lineage',functional['passed'] is True and functional['study']==STUDY and
      functional['execution_binding']==plan['execution_binding'])

original = jpointer('original20_plan', plan['parent_input_plan'])
old30 = load('/private/tmp/voxshift-interleave30-qualification/native-plan30.json')
quality30 = load('/private/tmp/voxshift-interleave30-qualification/quality-plan30.json')
cases = plan['cases']
ids = [c['id'] for c in cases]
case_fields = ('id','hz','fixture','pitch','formant','mode','drive','mix','bypass','link','output')
def case_projection(values):
    return [{k: c[k] for k in case_fields} for c in values]
check('original20_cases', len(cases) == len(set(ids)) == 20 and
      case_projection(cases) == case_projection(original['cases']) == case_projection(old30['cases']))
check('original_priority_order', plan['timing_case_order'] == old30['timing_case_order'])
check('six_alternating_pairs', plan['orders'] == [['reference','candidate'],['candidate','reference']]*3)
check('summary_case_sets', set(summary['preflights']) == set(summary['case_cleanup']) ==
      set(summary['baseline30_to32_bridges']) == set(ids))
check('preflight_counts', summary['preflight_counts'] ==
      dict(primary_quality_roles=60,additional_baseline30=20,total=80,independent_stereo_pitch_checks=12))

build32 = jpointer('sdk32_receipt', binding['sdk_build32'])
build30 = load('/private/tmp/voxshift-interleave30-qualification/build30.json')
build17 = load('/private/tmp/voxshift-pitch-band-cpu/build.json')
check('sdk_runtime30', build32['dsp_lab'] == build30['dsp_lab'] == RUNTIME)
check('historical17_runtime', build17['dsp_lab']['source_commit']=='a9406cb434876ba8ab3d977e418b573e49b562d4')
check('compiler_metadata_unchanged',build32['compiler_files']==build30['compiler_files'] and
      build32['tool_versions']==build30['tool_versions'])
check('installed59_receipt_equal', len(build32['shared_headers']) == 59 and
      build32['shared_headers'] == build30['shared_headers'])
check('build32_exit_cleanup', build32['candidate32']['returncode'] == 0 and
      build32['owned_compiler_cache_removed'] is True)
origins = plan['role_origins']
check('four_artifact_roles', set(origins) == set(plan['libraries']) == ROLES and
      origins == binding['role_origins'] == manifest['role_origins'])
for role in ROLES:
    o = origins[role]
    receipt = jpointer('role_receipt:'+role, o['receipt'])
    project = receipt['candidate32'] if role == 'candidate' else receipt['projects'][o['role']]
    check('actual_project:'+role, o['project'] == project)
    library = plan['libraries'][role]
    rel = str(Path(library['path']).relative_to(project['path']))
    check('origin_library:'+role, project['binaries'][rel] == library['sha256'])
check('quality_reference_COMMON5', origins['quality-reference']['role'] == 'quality_reference' and
      origins['quality-reference']['project']['definitions'] == COMMON5)
check('historical17_COMMON5',{k:int(v) for k,v in (s.split('=',1) for s in build17['definitions'])}==COMMON5)
check('baseline30_actual_candidate', origins['reference']['role'] == 'candidate' and
      plan['libraries']['reference']['sha256'] == '8709e2c20dc4d5495c5cb469d43d1c2498b5b54c5fa4e094f0c60c1ef2fb6ad1')
baseline = origins['reference']['project']
candidate = origins['candidate']['project']
changed_sources = [k for k in baseline['source14'] if baseline['source14'][k] != candidate['source14'][k]]
check('source14_only_snapshot_header', len(baseline['source14']) == len(candidate['source14']) == 14 and
      changed_sources == ['AdaptiveVoiceTracker.h'] and candidate['source14']['AdaptiveVoiceTracker.h'] ==
      source_binding['snapshot_header_sha256'] == '477d71f6583f80dc83e3689e32accc0454686e9e6d937bb30eb3030d35a8781f')
check('actual_snapshot_header',hashlib.sha256(read(Path(candidate['path'])/'src/AdaptiveVoiceTracker.h')).hexdigest()==
      source_binding['snapshot_header_sha256'])
bd = baseline['definitions']; cd = candidate['definitions']
check('full27_to28_only_snapshot_flag', len(bd) == 27 and len(cd) == 28 and
      {k:v for k,v in cd.items() if k != 'VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT'} == bd and
      cd['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT'] == 1)
expected_backend = dict(reference_selector=5,candidate_selector=5,compiled_arithmetic=2,storage=1,
                        update=1,startup=1,maximum_pending=7,reference_replay=1,candidate_replay=1,
                        reference_snapshot=0,candidate_snapshot=1)
check('backend_traits', plan['candidate_backend'] == summary['candidate_backend'] == expected_backend)
deps = manifest['compiled_dependencies']
runtime_deps = [p for p in deps if '/dsp_lab/include/' in p]
check('no_tools31_cpp_dependency', runtime_deps and all('interleave30-published-env/' in p for p in runtime_deps)
      and not any('snapshot32-tools31-env/' in p for p in deps))

publication = jpointer('tools_publication', tools_config['publication_evidence'])
pointer('tools_provenance_api', tools_config['provenance_api'])
check('tools31_installed_identity', tools_config['package'] == publication['package'] == TOOLS and
      publication['noneditable'] is True and publication['direct_url']['vcs_info']['commit_id'] == TOOLS['source_commit'])
check('tested30_python_contract', publication['module_sha256'] == publication['expected_module_sha256'] ==
      contract['module_sha256'] and len(contract['module_sha256']) == 9 and
      publication['provenance_existing_functions'] == publication['expected_provenance_existing_functions'] ==
      contract['provenance_existing_functions'] and len(contract['provenance_existing_functions']) == 4 and
      publication['versions'] == contract['versions'])
check('snapshot_helper17_tests', publication['ArtifactSnapshot_tests_passed'] is True and
      publication['ArtifactSnapshot_test_count'] == 17 and publication['final_actual_returncode'] == 0 and
      publication['final_run_case_cleanup_complete'] is True)
for name, p in publication['module_identities'].items():
    pointer('installed_module:'+name, p)
for name, digest in source_binding['local_source_files'].items():
    expected = digest['sha256'] if isinstance(digest, dict) else digest
    check('bound_local_source:'+name, hashlib.sha256(read(ROOT/name)).hexdigest() == expected)
check('quality_adapter_byte_identical30',read(ROOT/'alternative_quality30.py')==
      read('/private/tmp/voxshift-interleave30-qualification/alternative_quality30.py'))
named = quality30['frozen_named_quality_source_bindings']
check('unchanged_named_quality_policy', named == plan['quality_source_binding'] ==
      binding['quality_source_bindings'] == summary['numerical_quality']['named_function_sources'])
for name, p in named.items():
    check('frozen_quality_source:'+name, hashlib.sha256(read(name)).hexdigest() == p['sha256'])
check('quality_function_counts', sorted(len(v.get('functions',{})) for v in named.values()) == [0,3,7])

process = load(ROOT/'process-native-preflights32.json')
expected_members = {'summary.json','numerical-quality/summary.json','numerical-quality/calibration.json',
                    'numerical-quality/spectral-calibration/calibration.json'}
for case in ids:
    expected_members.update(f'{case}-{role}-preflight.json' for role in ROLES)
    expected_members.add(f'{case}-baseline30-candidate32-bridge.json')
    expected_members.update(f'numerical-quality/{case}-{suffix}.json' for suffix in
                            ('quality','reference-context','pin17-bridge'))
actual_members = {str(p.relative_to(ROOT/'native-quality32')) for p in (ROOT/'native-quality32').rglob('*.json')}
check('native164_exact_membership', len(expected_members) == 164 and
      expected_members == actual_members == set(process['evidence_files']))
for rel, digest in process['evidence_files'].items():
    check('evidence_hash:'+rel, hashlib.sha256(read(ROOT/'native-quality32'/rel)).hexdigest() == digest)

pitch_errors=[]
pitch_count=0
preflight_count=0
callback_rows=0
for case in cases:
    cid=case['id']
    expected_controls=[(case['output']+24)/36,(case['pitch']+12)/24,(case['formant']+12)/24,
                       case['link'],case['mode']/2,case['drive']/100,case['mix']/100,case['bypass']]
    expected_controls=[float(format(struct.unpack('f',struct.pack('f',x))[0],'.9g')) for x in expected_controls]
    check('bounded_original_controls:'+cid, -24<=case['output']<=12 and -12<=case['pitch']<=12 and
          -12<=case['formant']<=12 and 0<=case['link']<=1 and 0<=case['mode']<=2 and
          0<=case['drive']<=100 and 0<=case['mix']<=100 and 0<=case['bypass']<=1)
    check('four_captures:'+cid,set(summary['preflights'][cid])==ROLES)
    for role in ROLES:
        label=cid+':'+role
        raw=load(ROOT/'native-quality32'/f'{cid}-{role}-preflight.json')
        m=raw['metadata']; own=raw['own']; child=raw['child_process']
        preflight_count+=1
        check('raw_own:'+label,own==summary['preflights'][cid][role]['own'])
        check('raw_pass:'+label,raw['status']=='passed_child_and_metadata_gates' and child['returncode']==0)
        check('child_argv:'+label,raw['argv']==child['argv'] and raw['argv'][0]==plan['probe']['path'] and
              raw['argv'][1]==plan['libraries'][role]['path'] and raw['argv'][2:4]==['44100','128'])
        check('child_observed_exit:'+label,child['transport']=='dsp_lab.hosts.render_float32' and
              'subprocess.run(check=True)' in child['exit_evidence'] and
              child['started_unix']<=child['ended_unix'])
        check('raw_telemetry:'+label,m['schema']=='voxshift-software-alternative-static-controls-telemetry-v1'
              and (m['rate'],m['block'],m['frames'],m['latency_samples'],m['timed'])==(44100,128,293120,0,False))
        check('raw_controls:'+label,m['normalized_controls']==own['normalized_controls']==expected_controls)
        check('raw_own_metadata:'+label,all(own[k]==m[k] for k in
              ('rate','block','frames','latency_samples','clock','fp_environment')))
        rows=m['callbacks']; callback_rows+=len(rows)
        check('untimed_rows:'+label,len(rows)==2290 and all(len(x)==4 and
              all(isinstance(a,(int,float)) and math.isfinite(a) for a in x) and x[:2]==[0,0] for x in rows))
        check('fp_metadata:'+label,m['fp_environment']['all_observed_round_to_nearest'] is True and
              m['fp_environment']['observed_caller_fpcr_preserved'] is True)
        pitch=summary['preflights'][cid][role]['unfitted_output_pitch']
        check('pitch_raw_mirror:'+label,pitch==m.get('unfitted_output_pitch'))
        if pitch is not None:
            pitch_count+=1
            check('pitch_gate:'+label,pitch['cents_limit']==25.0 and pitch['fitting']=='none' and
                  pitch['passed'] is True and len(pitch['channels'])==2)
            for ch in pitch['channels']:
                e=ch['error_cents'];pitch_errors.append(abs(e))
                check('pitch_channel:'+label+':'+str(ch['channel']),ch['passed'] is True and
                      ch['observation']['voiced'] is True and math.isfinite(e) and abs(e)<=25.0)
    bridge=load(ROOT/'native-quality32'/f'{cid}-baseline30-candidate32-bridge.json')
    check('bridge_summary:'+cid,bridge==summary['baseline30_to32_bridges'][cid])
    check('bridge_exact:'+cid,all(bridge[k] is True for k in ('array_equal','full_output_bytes_exact',
          'accepted_controls_exact','relevant_metadata_exact','compared_before_case_workspace_cleanup','pass'))
          and bridge['reference_own']==summary['preflights'][cid]['reference']['own']==
          bridge['candidate_own']==summary['preflights'][cid]['candidate']['own'] and
          (bridge['frames'],bridge['channels'])==(293120,2))
    cleanup=summary['case_cleanup'][cid]
    check('case_cleanup:'+cid,cleanup['removed'] is True and not Path(cleanup['workspace']).exists())
check('80_captures_12_stereo_pitch',preflight_count==80 and pitch_count==12 and len(pitch_errors)==24)

numerical=load(ROOT/'native-quality32/numerical-quality/summary.json')
check('numerical_summary_exact',numerical==summary['numerical_quality'])
check('numerical_all20',numerical['actual_cases']==numerical['expected_cases']==20 and
      set(numerical['cases'])==set(numerical['pin17_bridge'])==set(ids) and
      all(numerical[k] is True for k in ('calibration_pass','numeric_spectral_pass','pin17_pin30_exact_pass','pass')))
harmonic_cases=0
for cid in ids:
    quality=jpointer('quality:'+cid,numerical['cases'][cid])
    check('quality_gates:'+cid,quality['pass'] is True and quality['numeric']['pass'] is True and
          not quality['numeric']['failures'] and quality['spectral']['pass'] is True and
          quality['spectral']['broadband_pass'] is True and not quality['spectral']['failures'])
    if quality['spectral']['designated_grid_harmonic_pass'] is not None:
        harmonic_cases+=1
        check('harmonic_gate:'+cid,quality['spectral']['designated_grid_harmonic_pass'] is True)
    context=jpointer('reference_context:'+cid,quality['reference_context'])
    check('reference_context_bound:'+cid,context['before_candidate_output_access'] is True and
          context['reference_own']==summary['preflights'][cid]['quality-reference']['own'] and
          context['policy_source']==named)
    historical=load(ROOT/'native-quality32/numerical-quality'/f'{cid}-pin17-bridge.json')
    check('historical17_bridge:'+cid,historical==numerical['pin17_bridge'][cid] and
          historical['case']==cid and all(historical[k] is True for k in
          ('full_output_bytes_exact','accepted_controls_exact','pass')) and
          summary['preflights'][cid]['quality-reference']['own']==summary['preflights'][cid]['pin17-reference']['own'])
calibration=load(ROOT/'native-quality32/numerical-quality/calibration.json')
spectral=jpointer('spectral_calibration',calibration['spectral'])
numeric_controls=calibration['numeric_controls']; spectral_controls=spectral['controls']
check('original_calibration_source',calibration['source_functions']==named)
check('8scalar20spectral_controls',len(numeric_controls)==8 and len(spectral_controls)==20 and
      calibration['pass'] is True and spectral['pass'] is True and
      all(c['correct_outcome'] is True and c['expected_pass']==c['observed_pass']==c['report']['pass']
          for c in numeric_controls+spectral_controls) and
      all(any(c['expected_pass'] is v for c in controls) for controls in (numeric_controls,spectral_controls) for v in (True,False)))

def process_check(name, artifact_name):
    p=load(ROOT/name)
    identity(name,p)
    check(name+':exit_args_cleanup',p['schema']=='voxshift-snapshot32-process-exit-v1' and
          p['study']==STUDY and p['returncode']==0 and p['argv']==p['actual_completed_process_args'] and
          p['argv'][0]==tools_config['python'] and p['finalized_after_run_case_cleanup'] is True and
          p['started_unix']<=p['ended_unix'] and p['execution_binding']==plan['execution_binding'] and
          p['artifact']['path']==str(ROOT/artifact_name))
    pointer(name+':artifact',p['artifact'])
    expected_stage={'process-native-preflights32.json':'native-preflights',
                    'process-native-witness32.json':'native-witness',
                    'process-arm-witness32.json':'arm-witness'}[name]
    check(name+':stage',p['stage']==expected_stage)
    return p

process_check('process-native-preflights32.json','native-quality32/summary.json')
members={}
for name,target,proc in [('native-witness32.json','native','process-native-witness32.json'),
                         ('arm-witness32.json','device','process-arm-witness32.json')]:
    w=load(ROOT/name);wp=process_check(proc,name);identity(name,w)
    check(name+':scope_status',w['target']==target and w['passed'] is True and
          w['status']=='passed_actual_source_bound_member_witness' and w['cleanup_passed'] is True and
          w['finalized_after_cleanup'] is True and w['source_binding']==plan['source_binding'] and
          w['execution_binding']==plan['execution_binding'] and wp['started_unix']<=w['started_unix']<=
          w['ended_unix']<=wp['ended_unix'])
    pointer(name+':runner',w['runner']);pointer(name+':witness_source',w['witness_source'])
    check(name+':four_runs',set(w['runs'])=={'production-0','production-1','off-0','off-1'})
    for key,run in w['runs'].items():
        f=run['functional'];flag=int(key[-1])
        actual_invocation = (run['argv']==run['actual_argv'] and
              hashlib.sha256(run['stderr'].encode()).hexdigest()==run['stderr_sha256']
              if target=='native' else run['argv']==[run['remote_command']] and
              run['transport']=='existing verified SDK Remote.run')
        check(name+':actual_run:'+key,run['returncode']==0 and actual_invocation and
              json.loads(run['stderr'])==f)
        expected=dict(snapshot_flag=flag,expected_snapshot_flag=flag,selector=5,requested=5,compiled=2,
                      storage=1,update=1,startup=1,maximum_pending=7,replay_requested=1,replay_compiled=1,
                      RealtimeEngine_size=3012384,RealtimeEngine_align=8,frames=11025,rate=44100,
                      floats_per_frame=10,output_and_eight_stems_bytes=441000,latency_samples=0,
                      adaptive_samples=11025,crossing_samples=11025,yin_samples=11025)
        check(name+':traits:'+key,all(f[k]==v for k,v in expected.items()) and f['passed'] is True and
              f['schema']=='voxshift32-actual-engine-witness-v1' and f['adaptive_active'] is True and
              f['finite_output'] is True and all(f[k]>0 for k in
              ('yin_estimate_sample','pitch_updates','model_updates','target_updates')) and
              all(f[k]==0 for k in ('model_failures','filter_failures','future_reads','stale_reads',
              'tick_allocations','tick_frees','reset_allocations','reset_frees')) and
              all(math.isfinite(f[k]) for k in ('model_gain_l','model_gain_r')) and
              run['finite_shape']==[11025,10] and run['output_bytes']==441000)
        wb=jpointer(name+':build:'+key,w['builds'][key.rsplit('-',1)[0]])
        check(name+':built_binary:'+key,run['binary']==wb['builds'][run['build_key']]['binary'] and
              wb['builds'][run['build_key']]['returncode']==0 and wb['dsp_lab']==RUNTIME)
    for contraction,comparison in w['comparisons'].items():
        check(name+':exact_pair:'+contraction,all(comparison[k] is True for k in
              ('array_equal','full_output_bytes_exact','finite_output_eight_stem_shape','layout_exact','passed')) and
              w['runs'][contraction+'-0']['output_sha256']==w['runs'][contraction+'-1']['output_sha256'])
    members[target]={'runs':len(w['runs']),'same_contraction_exact_pairs':len(w['comparisons']),
                     'output_bytes_per_run':441000,'frames':11025,'channels_plus_stems':10,
                     'cleanup_passed':w['cleanup_passed'],'scope':w['scope']}
    if target=='device':
        check('arm_architecture',w['architecture']=='aarch64')
        pointer('arm_authorization',w['authorization'])
        check('arm_transferred_binary_receipts',all(
              w['transferred_binary_hashes'][key.rsplit('-',1)[0]+'-flag'+key[-1]]==run['binary']['sha256']
              for key,run in w['runs'].items()))

sdk_outer=load(SDK/'outer-build32-process.json')
sdk_verification=load(SDK/'sdk-build-verification32.json')
check('SDK_outer_actual_exit_args_cleanup',sdk_outer['returncode']==0 and
      sdk_outer['argv']==sdk_outer['actual_completed_process_args'] and
      sdk_outer['run_case_returned_after_owned_workspace_cleanup'] is True and
      sdk_outer['old_project_files_unchanged'] is True and
      sdk_verification['outer_returncode']==sdk_verification['sdk_returncode']==0 and
      sdk_verification['installed59_exact'] is True and sdk_verification['source14_exact'] is True and
      sdk_verification['cache_and_outer_cleanup_independently_verified'] is True)
wv=load(SDK/'witness-build-verification32.json')
check('witness_build_verification',wv['runtime30_header59_exact'] is True and
      wv['all_actual_full28_plus_two_test_macros_exact'] is True and
      wv['reviewed_sources_and_SDK_projects_unchanged'] is True and
      wv['owned_cache_and_outer_cleanup_verified'] is True)
for contraction,records in wv['receipts'].items():
    b=jpointer('witness_compile:'+contraction,records['build'])
    o=jpointer('witness_outer:'+contraction,records['outer'])
    check('witness_outer_exit_args:'+contraction,o['returncode']==0 and
          o['argv']==o['actual_completed_process_args'])
    check('all4_compile_exits:'+contraction,len(b['builds'])==4 and
          all(x['returncode']==0 for x in b['builds'].values()))

check('final_native_pass_flags',all(summary[k] is True for k in
      ('all_untimed_output_pitch_gates_pass','all_declared_preflights_completed',
       'all20_baseline30_candidate32_full_stream_bridges_pass','all_local_audio_workspaces_removed',
       'cleanup_passed','finalized_after_cleanup')))
key_names=['native-plan32.json','source-binding32.json','execution-manifest32.json','execution-binding32.json',
           'policy32.json','native-quality32/summary.json','native-quality32/numerical-quality/summary.json',
           'process-native-preflights32.json','native-admission32.json','native-witness32.json','arm-witness32.json',
           'process-native-witness32.json','process-arm-witness32.json']
result=dict(schema='voxshift-snapshot32-independent-native-metadata-audit-v1',
            completed_unix=time.time(),passed=not failures,check_count=len(checks),failures=failures,
            counts=dict(cases=20,untimed_captures=preflight_count,independent_stereo_pitch_records=pitch_count,
                        pitch_channel_observations=len(pitch_errors),untimed_callback_rows=callback_rows,
                        historical17_COMMON5_exact_bridges=20,baseline30_candidate32_exact_bridges=20,
                        native_evidence_JSON_members=len(expected_members),scalar_calibration_controls=len(numeric_controls),
                        spectral_calibration_controls=len(spectral_controls),applicable_harmonic_cases=harmonic_cases,
                        installed_runtime_headers_receipt=59,recorded_consumed_runtime_header_paths=len(runtime_deps)),
            maximum_absolute_recorded_pitch_error_cents=max(pitch_errors),pitch_limit_cents=25.0,
            compiled_runtime=RUNTIME,capture_tools=TOOLS,artifact_roles=plan['role_policy'],
            candidate_native_binary_recorded_sha256=plan['libraries']['candidate']['sha256'],
            candidate_snapshot_header_sha256=source_binding['snapshot_header_sha256'],
            metadata_identities={n:inputs[str(ROOT/n)] for n in key_names},
            source_identities={k:v for k,v in inputs.items() if Path(k).suffix in {'.py','.h','.cpp'}},
            member_witnesses=members,
            limits=['Metadata and source-hash audit only; no audio arrays decoded or outputs independently rerendered.',
                    'Full-stream exactness and quality outcomes verified against finalized digest-bound comparison receipts.',
                    'Capture-child exit0 uses the recorded guarded render_float32 API return; actual parent CompletedProcess args/exit0 are recorded separately.',
                    'Runtime/header/compiler/library corpus not rehashed; artifact roles and digests checked against immutable actual build metadata.',
                    'Legacy member layout is static; adaptive activity dynamic and fullRange policy source-bound; no dynamic per-lag SIMD counter.',
                    'Device timing directory not opened. No Mac CPU, complete ARM callback, scheduler, automation, listening, physical-delay or production admission.'],
            operations=dict(standard_library_metadata_only=True,audio_opened=False,recipes_imported=False,
                            tests_builds_renders_device_network_Git_actions=False,workers=False,
                            active_qualification_files_modified=False,device_timing_directory_opened=False))
(OUT/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps({'passed':result['passed'],'check_count':len(checks),'failures':failures,
                  'counts':result['counts'],'max_pitch_error_cents':max(pitch_errors),
                  'audit_path':str(OUT/'audit.json')}))
