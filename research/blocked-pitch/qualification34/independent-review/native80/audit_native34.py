"""Independent stdlib-only metadata audit; never imports qualification recipes."""
from pathlib import Path
import hashlib
import json
import math
import struct
import shlex
import time

ROOT = Path('/private/tmp/voxshift-blocked34-qualification-retained')
OUT = Path(__file__).resolve().parent
SDK = Path('/private/tmp/voxshift-blocked34-sdk-successor')
RUNTIME = dict(package='freqheads-dsp-lab', version='1.2.0.dev30',
               source_commit='8a2b8359943843c3a99485769f4d340724faedc1')
TOOLS = dict(package='freqheads-dsp-lab', version='1.2.0.dev31',
             source_commit='9907517c53538c7f931437ab9368131868d1fe37')
STUDY = 'current14_sdk32_snapshot1_selector5_runtime30_to_sdk34_selector6_blocked8_runtime32'
CANDIDATE_RUNTIME = dict(package='freqheads-dsp-lab',version='1.2.0.dev32',source_commit='f3918c06f135b2a4a621f492a584627b6115c55f')
HISTORICAL_RUNTIME = dict(package='freqheads-dsp-lab',version='1.2.0.dev17',source_commit='a9406cb434876ba8ab3d977e418b573e49b562d4')
RUNTIMES = {'quality-reference':RUNTIME,'pin17-reference':HISTORICAL_RUNTIME,'reference':RUNTIME,'candidate':CANDIDATE_RUNTIME}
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
    assert not any(part.startswith('device-quality-timing') for part in path.parts)
    assert path.suffix in {'.json','.py','.h','.cpp','.log','.txt','.md','.diff'}
    size = path.stat().st_size
    limit = 150000000 if path == ROOT/'native-quality34/summary.json' else 16000000
    assert size < limit, (path, size)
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
    check(name + ':runtime', value['compiled_runtimes'] == RUNTIMES)
    check(name + ':tools', value['capture_tools'] == TOOLS)


def file_hash(path):
    path=Path(path).resolve(strict=True)
    assert path.suffix.lower() not in {'.wav','.wave','.aif','.aiff','.flac','.mp3','.ogg','.f32','.npy','.raw'}
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1048576),b''):digest.update(block)
    value=digest.hexdigest()
    inputs[str(path)]={'bytes':path.stat().st_size,'sha256':value}
    return value

def artifact(name,row):
    check(name,file_hash(row['path'])==row['sha256'])

def file_identity(path):
    return {'path':str(Path(path).resolve(strict=True)),'sha256':file_hash(path)}

def run():

    plan = load(ROOT/'native-plan34.json')
    summary = load(ROOT/'native-quality34/summary.json')
    admission = load(ROOT/'native-admission34.json')
    binding = load(ROOT/'execution-binding34.json')
    manifest = load(ROOT/'execution-manifest34.json')
    source_binding = load(ROOT/'source-binding34.json')
    policy = load(ROOT/'policy34.json')
    tools_config = jpointer('capture_tools_binding',plan['capture_tools_binding'])
    contract = load(ROOT/'tested30-python-contract.json')
    for name,value in [('plan',plan),('summary',summary),('admission',admission),('binding',binding)]:identity(name,value)
    check('plan_schema',plan['schema']=='voxshift-blocked34-full-priority-callback-plan-v1')
    check('study',plan['study']==binding['study']==admission['study']==STUDY)
    check('summary_schema',summary['schema']=='voxshift-blocked34-full-priority-callback-result-v1')
    check('native_only_status',summary['target']=='native' and summary['status']=='completed_native_preflights_only_no_timing_no_cpu_admission')
    check('untimed_only',summary['preflights_only'] is True and summary['timing_started'] is False and summary['cpu_admission'] is False and not summary['pairs'] and not summary['comparisons'] and not summary['recorded_timing_case_starts'])
    check('no_cpu_or_production_admission',admission['full80_quality_pitch_bridge_gate_pass'] is True and admission['complete_ARM_callback_gate_pass'] is False and admission['CPU_admission_for_declared_synthetic_standalone_callback_cohort_only'] is False and admission['production_or_listening_or_physical_delay_admission'] is False)
    check('fixed128_44100_fullstream',(plan['rate'],plan['block'],plan['warmup'],plan['iterations'])==(44100,128,242,2048))
    check('policy_exact',plan['policy']==policy and policy['no_filtering_or_retries'] is True)
    for name,row in [('plan_source',plan['source_binding']),('plan_execution',plan['execution_binding']),('binding_source',binding['source_binding']),('binding_manifest',binding['execution_manifest']),('plan_tools',plan['capture_tools_binding']),('manifest_source',manifest['source_binding']),('manifest_tools',manifest['capture_tools']),('admission_summary',admission['summary']),('admission_process',admission['source_process']),('admission_member',admission['native_member_witness']),('plan_member',plan['native_member_witness'])]:pointer(name,row)
    functional=jpointer('source_functional_receipt',plan['quality_receipt'])
    check('source_functional_lineage',functional['passed'] is True and functional['study']==STUDY and functional['execution_binding']==plan['execution_binding'])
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
          set(summary['baseline32_to34_bridges']) == set(ids))
    check('preflight_counts', summary['preflight_counts'] ==
          dict(primary_quality_roles=60,additional_baseline32=20,total=80,independent_stereo_pitch_checks=12))


    build34=jpointer('sdk34_receipt',binding['sdk_build34'])
    check('sdk038_identity',binding['sdk_build34']==dict(path=str(SDK/'build34.json'),sha256='038ec6e69800137a1c26a685b1f687a4238d2ac36442b1e7cd5906ea8c84897b'))
    build32=load('/private/tmp/voxshift-snapshot32-sdk-preparation/build32.json')
    build30=load('/private/tmp/voxshift-interleave30-qualification/build30.json')
    build17=load('/private/tmp/voxshift-pitch-band-cpu/build.json')
    runtime=jpointer('actual_published32_runtime_binding',source_binding['runtime32_binding'])
    check('runtime32_f391',runtime['package']==build34['after']['package']==CANDIDATE_RUNTIME and runtime['status']=='published_fresh_install_bound')
    check('SDK34_build_bindings',build34['status']=='built_candidate_only_no_audio_no_timing' and build34['before']==build34['after'] and build34['bindings_unchanged'] is True and build34['owned_compiler_cache_removed'] is True and build34['candidate34']['returncode']==0)
    check('SDK32_baseline_origin',build34['baseline32']['project']==build32['candidate32'] and build32['dsp_lab']==build30['dsp_lab']==RUNTIME)
    check('compiler_metadata_unchanged',build32['compiler_files']==build30['compiler_files']==build34['after']['legacy']['compiler_files'])
    check('historical_runtime17_identity',build17['dsp_lab']==HISTORICAL_RUNTIME)
    candidate_log=pointer('actual_SDK34_build_log',build34['candidate34']['build_log']).decode()
    sdk_commands=[shlex.split(line.strip()[2:]) for line in candidate_log.splitlines() if line.lstrip().startswith('$ ') and '/src/VoxShift.cpp' in line]
    check('actual_two_SDK34_commands',len(sdk_commands)==2)
    for index,command in enumerate(sdk_commands):
        definitions={token[2:].split('=',1)[0]:int(token.split('=',1)[1]) for token in command if token.startswith('-DVOXSHIFT_') and '=' in token}
        check('actual_SDK34_full28_flags:'+str(index),definitions==build34['candidate34']['definitions'] and [token for token in command if token.startswith('-O')]==['-O2'] and not any('fast-math' in token or 'fp-contract' in token or 'denormal' in token or token in ('-Ofast','-flto') for token in command))
    check('shared60_inventory',len(runtime['headers60'])==60 and runtime['headers60']==build34['after']['headers60'] and runtime['headers60']['runtime_blocked_yin.hpp']==source_binding['blocked_header_sha256']=='bcb803d48c1f6dbbda94a5b1de41e0a01e7dfad6a951898b67cac436deee03b3')
    for name,expected in runtime['headers60'].items():check('actual_runtime32_header:'+name,file_hash(Path(runtime['include'])/'dsp_lab'/name)==expected)
    for name,expected in runtime['python_modules'].items():check('actual_runtime32_build_API:'+name,file_hash(Path(runtime['include']).parent/(name+'.py'))==expected)
    direct=jpointer('published32_direct_url',runtime['direct_url'])
    check('noneditable_published32',direct.get('vcs_info',{}).get('commit_id')==CANDIDATE_RUNTIME['source_commit'] and not direct.get('dir_info',{}).get('editable'))
    pointer('published32_installation',runtime['publication_install_receipt'])
    origins=plan['role_origins']
    check('four_artifact_roles',set(origins)==set(plan['libraries'])==ROLES and origins==binding['role_origins']==manifest['role_origins'])
    for role in ROLES:
        origin=origins[role];receipt=jpointer('role_receipt:'+role,origin['receipt'])
        project=receipt['candidate34'] if role=='candidate' else receipt['candidate32'] if role=='reference' else receipt['projects'][origin['role']]
        check('actual_project:'+role,origin['project']==project and origin['compiled_runtime']==RUNTIMES[role])
        library=plan['libraries'][role];relative=str(Path(library['path']).relative_to(project['path']))
        check('origin_library:'+role,project['binaries'][relative]==library['sha256']);artifact('actual_library:'+role,library)
    check('quality_reference_COMMON5',origins['quality-reference']['role']=='quality_reference' and origins['quality-reference']['project']['definitions']==COMMON5)
    check('historical17_COMMON5',{k:int(v) for k,v in (s.split('=',1) for s in build17['definitions'])}==COMMON5)
    check('actual_SDK32_reference',origins['reference']['project']==build32['candidate32'] and plan['libraries']['reference']['sha256']=='ec2390e6294c7507f7c07adc5b3eb19e75bf326fc8002045b3db719cd4efd156')
    baseline=origins['reference']['project'];candidate=origins['candidate']['project']
    changed_sources={k for k in baseline['source14'] if baseline['source14'][k]!=candidate['source14'][k]}
    check('source14_three_selector_headers',len(baseline['source14'])==len(candidate['source14'])==14 and changed_sources=={'AdaptiveVoiceTracker.h','VoxShiftRenderer.h','VoxShiftRuntimePolicy.h'})
    for name,expected in candidate['source14'].items():check('actual_source14:'+name,file_hash(Path(candidate['path'])/'src'/name)==expected)
    bd=baseline['definitions'];cd=candidate['definitions']
    check('full28_only_selector5_to6',len(bd)==len(cd)==28 and cd==dict(bd,VOXSHIFT_RESEARCH_PITCH_BACKEND=6) and bd['VOXSHIFT_RESEARCH_PITCH_BACKEND']==5 and bd['VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP']==bd['VOXSHIFT_RESEARCH_CROSSING_RESULT_SNAPSHOT']==1)
    expected_tracker={'reference_selector':5,'candidate_selector':6,'reference_snapshot':1,'candidate_snapshot':1,'candidate_actual_active_type':'dsp_lab::runtime::experimental::BlockedRollingYin8','candidate_block_size':8,'candidate_preserves_accumulator_sequence':False,'cross_role_output_exactness':'descriptive; unchanged numeric/spectral/pitch gates required'}
    check('actual_tracker_contract',plan['tracker_contract']==summary['tracker_contract']==expected_tracker)
    for target,files in candidate['compiled_dependencies'].items():
        for path,expected in files.items():check('candidate_compiled_dependency:'+target+':'+path,file_hash(path)==expected)
    proof=jpointer('retained_dependency_proof',manifest['historical_sdk32_dependency_proof'])
    check('retained04e_bound',manifest['historical_sdk32_dependency_proof']==binding['historical_sdk32_dependency_proof']==dict(path=str(ROOT/'historical-sdk32-dependency-proof34.json'),sha256='04eabe5e13e407ac0ea19ec9962cf0bc52534c666b636c50c23cc10c6f3fe877'))
    check('retained_proof_scope',proof['schema']=='voxshift-blocked34-historical-sdk32-dependency-proof-v1' and proof['pass'] is True and proof['raw_dependency_text_recovered'] is False and proof['raw_depfile_live_presence_required'] is False)
    declaration=jpointer('retired_declaration',proof['declaration'])
    proof_records={name:jpointer('retired_record:'+name,row) for name,row in proof['evidence_records'].items()}
    check('proof_evidence_declaration',proof['evidence_records']==declaration['records'] and proof_records['build32']==build32)
    verification32=proof_records['sdk_verification32'];manifest32=proof_records['execution_manifest32'];cleanup=proof_records['cleanup32']
    check('retained_cleanup_complete',cleanup['status']=='completed' and cleanup['all_removed_paths_verified_absent'] is True)
    for target,expected in declaration['expected_retired'].items():
        rows=[row for row in cleanup['files'] if row['path']==expected['path']]
        check('retired_original_identity:'+target,rows==[{k:expected[k] for k in ('path','bytes','sha256')}] and manifest32['sdk_depfiles'][expected['path']]=={k:expected[k] for k in ('path','sha256')} and not Path(expected['path']).exists())
        files=verification32['compiled_dependencies'][target]['all_actual_dependency_sha256']
        check('retained_target_count:'+target,len(files)==expected['dependency_count'])
        for path,digest in files.items():check('physical_historical_target:'+target+':'+path,file_hash(path)==digest)
    for path,digest in manifest32['compiled_dependencies'].items():check('physical_historical_union:'+path,file_hash(path)==digest)
    for name,digest in proof['shared59'].items():check('physical_shared59:'+name,file_hash(Path('/private/tmp/voxshift-interleave30-published-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab')/name)==digest)
    for path,digest in proof['candidate32_libraries'].items():check('physical_SDK32_library:'+path,file_hash(path)==digest)
    check('proof_source14_shared59',proof['source14']==baseline['source14'] and proof['shared59']==build32['shared_headers'] and len(proof['shared59'])==59)
    runtime_deps=[p for files in candidate['compiled_dependencies'].values() for p in files if '/dsp_lab/include/' in p]
    check('candidate32_provider_only',runtime_deps and all(str(Path(runtime['include']).resolve()) in p for p in runtime_deps) and not any('snapshot32-tools31-env/' in p for p in runtime_deps))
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
    root_inputs=jpointer('root_inputs',manifest['root_inputs'])
    source_freeze=root_inputs['authorized_source_freeze'];artifact('retained_source_freeze',source_freeze)
    check('exact9da_source_freeze',source_freeze==dict(path=str(ROOT/'source-freeze-sha256.txt'),sha256='9da578c405cbfa8f503d3c3bcaa0f8d144ab71f784d0e2035817196e6a0c1f81'))
    for line in Path(source_freeze['path']).read_text().splitlines():
        expected,relative=line.split('  ',1);check('bound_retained_source:'+relative,file_hash(ROOT/relative)==expected)
    check('tested_contract_original_bytes',read(ROOT/'tested30-python-contract.json')==read('/private/tmp/voxshift-snapshot32-qualification/tested30-python-contract.json'))
    check('quality_adapter_byte_identical30',read(ROOT/'alternative_quality30.py')==
          read('/private/tmp/voxshift-interleave30-qualification/alternative_quality30.py'))
    named = quality30['frozen_named_quality_source_bindings']
    check('unchanged_named_quality_policy', named == plan['quality_source_binding'] ==
          binding['quality_source_bindings'] == summary['numerical_quality']['named_function_sources'])
    for name, p in named.items():
        check('frozen_quality_source:'+name, hashlib.sha256(read(name)).hexdigest() == p['sha256'])
    check('quality_function_counts', sorted(len(v.get('functions',{})) for v in named.values()) == [0,3,7])

    process = load(ROOT/'process-native-preflights34.json')
    expected_members = {'summary.json','numerical-quality/summary.json','numerical-quality/calibration.json',
                        'numerical-quality/spectral-calibration/calibration.json'}
    for case in ids:
        expected_members.update(f'{case}-{role}-preflight.json' for role in ROLES)
        expected_members.add(f'{case}-baseline32-candidate34-bridge.json')
        expected_members.update(f'numerical-quality/{case}-{suffix}.json' for suffix in
                                ('quality','reference-context','pin17-bridge'))
    actual_members = {str(p.relative_to(ROOT/'native-quality34')) for p in (ROOT/'native-quality34').rglob('*.json')}
    check('native164_exact_membership', len(expected_members) == 164 and
          expected_members == actual_members == set(process['evidence_files']))
    for rel, digest in process['evidence_files'].items():
        check('evidence_hash:'+rel, hashlib.sha256(read(ROOT/'native-quality34'/rel)).hexdigest() == digest)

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
            raw=load(ROOT/'native-quality34'/f'{cid}-{role}-preflight.json')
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
        bridge=load(ROOT/'native-quality34'/f'{cid}-baseline32-candidate34-bridge.json')
        check('bridge_summary:'+cid,bridge==summary['baseline32_to34_bridges'][cid])
        check('bridge_numeric_metadata:'+cid,bridge['schema']=='voxshift-blocked34-baseline32-candidate34-sdk-numeric-comparison-v1' and all(bridge[k] is True for k in ('accepted_controls_exact','relevant_metadata_exact','compared_before_case_workspace_cleanup','exactness_is_descriptive','pass')) and bridge['numeric']['pass'] is True and not bridge['numeric']['failures'] and bridge['spectral']['pass'] is True and not bridge['spectral']['failures'] and bridge['reference_own']==summary['preflights'][cid]['reference']['own'] and bridge['candidate_own']==summary['preflights'][cid]['candidate']['own'] and (bridge['frames'],bridge['channels'])==(293120,2))
        check('bridge_exactness_descriptive:'+cid,isinstance(bridge['array_equal'],bool) and isinstance(bridge['full_output_bytes_exact'],bool) and bridge['full_output_bytes_exact']==(bridge['reference_own']['output_sha256']==bridge['candidate_own']['output_sha256']))
        cleanup=summary['case_cleanup'][cid]
        check('case_cleanup:'+cid,cleanup['removed'] is True and not Path(cleanup['workspace']).exists())
    check('80_captures_12_stereo_pitch',preflight_count==80 and pitch_count==12 and len(pitch_errors)==24)

    numerical=load(ROOT/'native-quality34/numerical-quality/summary.json')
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
        historical=load(ROOT/'native-quality34/numerical-quality'/f'{cid}-pin17-bridge.json')
        check('historical17_bridge:'+cid,historical==numerical['pin17_bridge'][cid] and
              historical['case']==cid and all(historical[k] is True for k in
              ('full_output_bytes_exact','accepted_controls_exact','pass')) and
              summary['preflights'][cid]['quality-reference']['own']==summary['preflights'][cid]['pin17-reference']['own'])
    calibration=load(ROOT/'native-quality34/numerical-quality/calibration.json')
    spectral=jpointer('spectral_calibration',calibration['spectral'])
    numeric_controls=calibration['numeric_controls']; spectral_controls=spectral['controls']
    check('original_calibration_source',calibration['source_functions']==named)
    check('8scalar20spectral_controls',len(numeric_controls)==8 and len(spectral_controls)==20 and
          calibration['pass'] is True and spectral['pass'] is True and
          all(c['correct_outcome'] is True and c['expected_pass']==c['observed_pass']==c['report']['pass']
              for c in numeric_controls+spectral_controls) and
          all(any(c['expected_pass'] is v for c in controls) for controls in (numeric_controls,spectral_controls) for v in (True,False)))


    check('parent_actual_exit_args_cleanup',process['schema']=='voxshift-blocked34-process-exit-v1' and process['study']==STUDY and process['stage']=='native-preflights' and process['returncode']==0 and process['argv']==process['actual_completed_process_args'] and process['argv'][0]==tools_config['python'] and process['finalized_after_run_case_cleanup'] is True and process['execution_binding']==plan['execution_binding'] and process['artifact']==admission['summary'] and process['started_unix']<=process['ended_unix'])
    member=jpointer('actual_native34_member',plan['native_member_witness'])
    check('actual_native34_member_scope',member['schema']=='voxshift-blocked34-native-witness-run-v1' and member['status']=='completed_native_witness_only' and member['target']=='native' and member['pass'] is True and member['cleanup_passed'] is True and member['finalized_after_cleanup'] is True and member['before']==member['after'] and member['bindings_unchanged'] is True)
    member_check=jpointer('strict_member_check',root_inputs['native_witness_check'])
    member_parent=jpointer('actual_member_parent',root_inputs['native_witness_parent'])
    check('strict_member_check_pass',member_check['schema']=='voxshift-blocked34-native-witness-receipt-check-v1' and member_check['pass'] is True and member_check['actual_native_runs']==10 and member_check['ARM_binaries_executed'] is False and member_check['summary']==plan['native_member_witness'])
    check('actual_member_parent_exit',member_parent['actual_exec_command_result']['exit_code']==0 and member_parent['attempt']==1 and member_parent['launch_attempt']==2)
    pointer('member_driver',member['driver']);pointer('member_source_freeze',member['native_source_freeze'])
    check('member_source_context_stable',member['source_context']==member['source_context_after'])
    actual_member_runs=0
    for contraction in ('production','off'):
        compile_row=member['before']['compile_receipts'][contraction];compiled=jpointer('member_compile:'+contraction,compile_row)
        check('member_compile_complete:'+contraction,len(compiled['builds'])==6 and compiled['sdk_build34']==binding['sdk_build34'] and compiled['bindings_unchanged'] is True and compiled['owned_compiler_cache_removed'] is True)
        for name,entry in compiled['builds'].items():
            check('member_compile_exit:'+contraction+name,entry['returncode']==0);artifact('member_binary:'+contraction+name,entry['binary']);artifact('member_dependency:'+contraction+name,entry['dependency_file'])
        for role in ('baseline32','candidate34','candidate34-forced'):
            forced=role.endswith('-forced');key=contraction+'-'+role
            row=member['forced_controls' if forced else 'normal_rows'][key]
            check('member_role_rows:'+key,row['pass'] is True and len(row['runs'])==(1 if forced else 2))
            for run in row['runs']:
                actual_member_runs+=1;d=run['diagnostic']
                check('member_actual_child:'+key,run['returncode']==(23 if forced else 0) and run['argv']==run['actual_completed_process_args']==[run['binary']['path']] and run['binary']==compiled['builds'][role+'-native']['binary'] and run['stdout_before_cleanup']['bytes']==441000 and run['finite_shape']==[11025,10] and run['scratch_removed'] is True and run['diagnostic_gate_pass'] is True)
                check('member_actual_stderr:'+key,json.loads(pointer('member_stderr:'+key,run['stderr']).decode())==d)
                check('member_clocks_state:'+key,d['schema']=='voxshift34-actual-active-member-witness-v1' and d['passed'] is (not forced) and d['actual_active_type_exact'] is True and d['actual_adaptive_active'] is True and d['legacy_yin_samples']==0 and d['yin_samples']==11025 and d['yin_estimate_sample']==11011 and d['yin_queries']==333 and d['required_history']==1383 and d['window']==704 and d['minimum_lag']==45 and d['maximum_lag']==678 and d['actual_clock_exact'] is True and d['actual_published_result_bits_exact'] is True and d['member_state_reset_valid'] is True and d['layout_in_owner_bounds'] is True and d['latency_samples']==0)
                check('member_allocation:'+key,[d[k] for k in ('tick_allocations','tick_frees','reset_allocations','reset_frees')]==([11025,11025,2,2] if forced else [0,0,0,0]))
                check('member_failures_activity:'+key,all(d[k]==0 for k in ('model_failures','filter_failures','future_reads','stale_reads')) and all(d[k]>0 for k in ('pitch_updates','model_updates','target_updates')))
                if role!='baseline32':
                    check('member_blocked_actual_type:'+key,d['actual_active_type']=='dsp_lab::runtime::experimental::BlockedRollingYin8' and d['selector']==6 and d['block_size']==8 and d['compiled_lanes']==4 and d['preservesAccumulatorSequence'] is False and d['actual_phase_exact'] is True and d['member_storage_stable_across_reset'] is True)
                    check('member_blocked_storage:'+key,d['initial_state']['vectors']==d['active_state']['vectors']==d['reset_state']['vectors'] and d['active_state']['phase']==1 and d['active_state']['since_estimate']==14)
            if not forced:check('member_own_replay:'+key,row['own_replay_all10_bits_exact'] is True and row['runs'][0]['stdout_before_cleanup']['sha256']==row['runs'][1]['stdout_before_cleanup']['sha256'])
        comparison=member['comparisons'][contraction];numeric=jpointer('member_numeric:'+contraction,{k:comparison['numeric'][k] for k in ('path','sha256')})
        check('member_numeric_rawdry:'+contraction,comparison['pass'] is True and comparison['raw_dry_bits_exact'] is True and numeric['pass'] is True and not numeric['failures'])
    check('actual10_native_member_runs',actual_member_runs==10)
    check('final_native_pass_flags',all(summary[k] is True for k in ('all_untimed_output_pitch_gates_pass','all_declared_preflights_completed','all20_baseline32_candidate34_numeric_stream_gates_pass','all_local_audio_workspaces_removed','cleanup_passed','finalized_after_cleanup')))
    return dict(schema='voxshift-blocked34-independent-native-metadata-audit-v1',completed_unix=time.time(),passed=not failures,check_count=len(checks),failures=failures,
                scope='Independent retained Native80 metadata/JSON/source/hash audit only; no rerender, audio, device or CPU experiment.',
                native_admission=file_identity(ROOT/'native-admission34.json'),source_process=file_identity(ROOT/'process-native-preflights34.json'),summary=file_identity(ROOT/'native-quality34/summary.json'),historical_dependency_proof=file_identity(ROOT/'historical-sdk32-dependency-proof34.json'),source14=candidate['source14'],candidate_runtime=CANDIDATE_RUNTIME,
                counts=dict(cases=20,untimed_captures=preflight_count,independent_stereo_pitch_records=pitch_count,pitch_channel_observations=len(pitch_errors),untimed_callback_rows=callback_rows,historical17_COMMON5_exact_bridges=20,baseline32_candidate34_numeric_spectral_bridges=20,native_evidence_JSON_members=len(expected_members),scalar_calibration_controls=len(numeric_controls),spectral_calibration_controls=len(spectral_controls),applicable_harmonic_cases=harmonic_cases,actual_native_member_runs=actual_member_runs),
                maximum_absolute_recorded_pitch_error_cents=max(pitch_errors),pitch_limit_cents=25.,compiled_runtimes=RUNTIMES,capture_tools=TOOLS,artifact_roles=plan['role_policy'],inputs=inputs,
                limits=['Retained process/metadata/source/hash evidence checked without audio rerender or array analysis.','Same-role exactness and synthetic numeric/spectral outcomes remain their source-bound recorded claims. Cross-role wet byte equality is descriptive.','No physical monitoring, transformed-response, private54, listening, ARM callback or default admission.'],operations=dict(standard_library_only=True,recipes_imported=False,audio_opened=False,tests_builds_renders_device_network_Git_actions=False,active_qualification_files_modified=False))

if __name__=='__main__':
    import sys,traceback
    if (OUT/'audit.json').exists():raise FileExistsError('Fresh independent audit only; no overwrite/retry')
    started=time.time()
    try:
        result=run()
    except BaseException as error:
        result=dict(schema='voxshift-blocked34-independent-native-metadata-audit-v1',passed=False,failures=[*failures,type(error).__name__+': '+str(error)],check_count=len(checks),scope='Failed retained metadata audit; no rerender or source edits.',error_traceback=traceback.format_exc(),native_admission=None,source_process=None,summary=None,historical_dependency_proof=None,source14=None,candidate_runtime=CANDIDATE_RUNTIME,inputs=inputs)
    (OUT/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    receipt=dict(schema='voxshift-blocked34-independent-native-audit-execution-v1',started_unix=started,ended_unix=time.time(),passed=result['passed'],auditor=file_identity(__file__),audit=file_identity(OUT/'audit.json'),operations='Read-only metadata/JSON/source/hash; no audio/plugin/compiler/device execution.')
    (OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'check_count':result['check_count'],'failures':result['failures'],'audit_path':str(OUT/'audit.json')}),flush=True)
    raise SystemExit(0 if result['passed'] else 1)
