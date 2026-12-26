"""Retain actual build/format evidence and clean only owned compiler scratch."""
import datetime,importlib.metadata,platform,re,subprocess,tarfile
from common import *

binding=check_binding()
for label in ('cmake-configure','cmake-build','ctest','actual-host-six-method-wrapper'):
    assert json.loads((OUT/'records'/f'{label}.json').read_text())['returncode']==0
host=json.loads((OUT/'records/actual-host-result.json').read_text())
assert host['six_method_wrapper_gate'] and host['actual_unittest_success'] and host['tests_run']==6
assert host['failures']==host['errors']==0 and not host['skips'] and host['historical_helper_return'] is False
assert host['historical_helper_acceptance'] is False
ctest=(OUT/'logs/ctest.log').read_text()
for expected in ('PASS 200 exact canonical/VST3-adapter audio cohorts','PASS 8624 uneven-rate linked gestures','8192 exact audio callbacks','PASS 4276 rapid uneven editor slider gestures','PASS actual JUCE editor Link/Bypass toggles'):
    assert expected in ctest
assert 'Studio-only internal-engine sound oracle is not applicable' in ctest
for label,argv in (
    ('vst-dependency-query',[NINJA,'-C',BUILD,'-t','deps']),
    ('vst-command-query',[NINJA,'-C',BUILD,'-t','commands']),
    ('codesign-verify',['/usr/bin/codesign','--verify','--deep','--strict',BUNDLE]),
    ('vst3-dynamic-libraries',['/usr/bin/otool','-L',BUNDLE/'Contents/MacOS/VoxShift']),
    ('native-dynamic-libraries',['/usr/bin/otool','-L',NATIVE]),
    ('desktop-compiler-version',[CXX,'--version']),
):
    assert run(label,argv)==0,label
commands=json.loads((BUILD/'compile_commands.json').read_text())
groups={};current=None
for line in (OUT/'logs/vst-dependency-query.log').read_text().splitlines():
    if ': #deps ' in line:
        current=line.split(': #deps ',1)[0];groups[current]=set()
    elif line.startswith('    ') and current:
        path=Path(line.strip());groups[current].add((path if path.is_absolute() else BUILD/path).resolve())
native_text=(OUT/'records/native-oracle-dependencies.d').read_text().replace('\\\n',' ')
native_paths={Path(token).resolve() for token in shlex.split(native_text.partition(':')[2])}
vst_paths=set().union(*groups.values())
closure={str(path):{'sha256':sha(path),'bytes':path.stat().st_size,'native_dependency':path in native_paths,'desktop_dependency':path in vst_paths}
    for path in sorted(native_paths|vst_paths) if path.is_file()}
actual_shared=[name for name in closure if '/dsp_lab/include/' in name]
native_shared=[name for name in actual_shared if closure[name]['native_dependency']]
desktop_shared=[name for name in actual_shared if closure[name]['desktop_dependency']]
assert native_shared and desktop_shared
assert all(Path(name).is_relative_to(SDK_ENV) for name in native_shared)
assert all(Path(name).is_relative_to(ENV) for name in desktop_shared)
assert set(actual_shared)==set(native_shared)|set(desktop_shared)
for group in (native_shared,desktop_shared):
    assert any(name.endswith('/runtime_blocked_yin.hpp') for name in group)
    assert all(closure[name]['sha256']==binding['shared_headers'][Path(name).name] for name in group)
engine_units=[];objective_cpp=[];compiler_by_suffix={}
for row in commands:
    argv=row.get('arguments') or shlex.split(row['command'])
    suffix=Path(row['file']).suffix;compiler_by_suffix.setdefault(suffix,set()).add(argv[0])
    object_path=argv[argv.index('-o')+1]
    dependency=groups.get(object_path,set())
    definitions={token[2:].split('=',1)[0]:token[2:].split('=',1)[1] if '=' in token else '1' for token in argv if token.startswith('-D')}
    observed={key:int(definitions[key]) for key in binding['definitions'] if key in definitions}
    item={'source':row['file'],'object':object_path,'compiler':argv[0],'definitions28_exact':observed==binding['definitions'],'ordered_optimization_flags':[token for token in argv if token.startswith('-O')],
        'fp_policy_flags':[token for token in argv if 'fast-math' in token or 'fp-contract' in token or 'denormal' in token],
        'includes_engine':any(path.name=='LowLatencyVoiceEngine.h' for path in dependency),'dependency_count':len(dependency)}
    if suffix=='.mm':
        assert argv[0]==str(CXX) and item['definitions28_exact'];objective_cpp.append(item)
    if item['includes_engine']:
        assert item['definitions28_exact'] and '-fno-fast-math' in argv and item['ordered_optimization_flags'][-1]=='-O3'
        assert not any('fp-contract' in token or 'denormal' in token or token in ('-ffast-math','-Ofast','-flto') for token in argv)
        engine_units.append(item)
assert {Path(row['source']).name for row in engine_units}=={'PluginProcessor.cpp','AdapterTests.cpp'}
assert objective_cpp
native_line=next(line.strip()[2:] for line in (OUT/'records/native-oracle-build.log').read_text().splitlines() if line.lstrip().startswith('$ ') and '/src/VoxShift.cpp' in line and '-dynamiclib' in line)
native_argv=shlex.split(native_line)
native_definitions={token[2:].split('=',1)[0]:token[2:].split('=',1)[1] for token in native_argv if token.startswith('-D') and '=' in token}
assert {key:int(native_definitions[key]) for key in binding['definitions']}==binding['definitions']
assert [token for token in native_argv if token.startswith('-O')]==['-O2']
write(OUT/'records/dependency-closure.json',{'schema':'voxshift-blocked34-actual-dependency-closure-v1','file_count':len(closure),'files':closure,
    'desktop_engine_translation_units':engine_units,'objective_cpp_actual_CXX_driver_units':objective_cpp,
    'compiler_by_suffix':{key:sorted(value) for key,value in compiler_by_suffix.items()},
    'OBJCXX_configure_variables_unused':'Project builds .mm through CXX; actual commands have the same wrapper and exact28 definitions. No ODR-dependent renderer/engine unit has a different composition.',
    'native_oracle_original_argv':native_argv,'native_compiler':identity(native_argv[0]),'desktop_compiler_wrapper':identity(CXX),'underlying_Apple_compiler':identity('/usr/bin/c++'),
    'actual_ordered_policy':'SDK native O2; engine-dependent desktop units O3,O2,-fno-fast-math,O3 with final O3. No added optimization/contraction/FZ/LTO override.',
    'shared_dependencies_only_from_bound_published32_environments':{'native':native_shared,'desktop':desktop_shared},
    'versions':{name:importlib.metadata.version(name) for name in ('numpy','scipy','pedalboard','ninja')},'platform':platform.platform(),'python':sys.version})
artifacts=json.loads((OUT/'records/build-binaries.json').read_text())
assert artifacts['bundle']==bundle_hashes(BUNDLE) and artifacts['native']==identity(NATIVE)
for name,relative in (('DSP-Lab-LICENSE.txt','desktop/licenses/DSP-Lab-LICENSE.txt'),('THIRD_PARTY_NOTICES.md','desktop/THIRD_PARTY_NOTICES.md'),('VoxShift-MPC-SDK-LICENSE.txt','LICENSE'),('VoxShift-LICENSE.txt','plugins/VoxShift/LICENSE')):
    assert sha(BUNDLE/'Contents/Resources/Content'/name)==sha(ROOT/relative)
assert sha(BUNDLE/'Contents/Resources/Content/JUCE-LICENSE.md')==sha(JUCE/'LICENSE.md')
write(OUT/'records/source-binding-after.json',check_binding())
build_files={str(path.relative_to(BUILD)):{'sha256':sha(path),'bytes':path.stat().st_size} for path in sorted(BUILD.rglob('*')) if path.is_file() and not path.is_symlink()}
write(OUT/'records/build-file-hashes.json',build_files)
with tarfile.open(OUT/'records/cmake-state.tar.gz','w:gz') as archive:
    for name in ('CMakeCache.txt','build.ninja','compile_commands.json','.ninja_deps','.ninja_log','CTestTestfile.cmake','Testing/Temporary/LastTest.log','CMakeFiles/CMakeConfigureLog.yaml','runtime-build-policy-Release.json'):
        path=BUILD/name
        if path.is_file():archive.add(path,arcname=name)
    for path in sorted(BUILD.rglob('*')):
        if path.is_file() and path.suffix in ('.h','.hpp','.cpp','.mm') and not path.is_symlink():archive.add(path,arcname=str(path.relative_to(BUILD)))
cleanup=[]
for relative in ('CMakeFiles','JUCE','VoxShift_vst3_helper','VoxShift_artefacts/Release/libVoxShift_SharedCode.a'):
    path=BUILD/relative
    if path.exists():
        assert path.is_relative_to(OUT) and not path.is_symlink()
        paths=[path] if path.is_file() else [p for p in path.rglob('*') if p.is_file() and not p.is_symlink()]
        cleanup.append({'path':str(path),'files':len(paths),'bytes':sum(p.stat().st_size for p in paths)})
write(OUT/'records/cleanup-plan.json',cleanup)
for item in cleanup:
    path=Path(item['path'])
    if path.is_dir():shutil.rmtree(path)
    else:path.unlink()
    item['removed']=not path.exists()
assert all(row['removed'] for row in cleanup)
write(OUT/'records/cleanup-results.json',{'paths':cleanup,'removed_bytes':sum(row['bytes'] for row in cleanup),'retained_for_pending_work':[str(BUNDLE),str(NATIVE),str(BUILD/'VoxShiftAdapterTests_artefacts/Release/VoxShiftAdapterTests')],'scope':'Only this owned study compiler/cache/helper/static-library scratch removed; no source/env/repo/qualification/device mutation'})
assert check_binding()==binding and artifacts['bundle']==bundle_hashes(BUNDLE)
summary=json.loads((OUT/'host/summary.json').read_text())
exact=[row for row in summary['checks'] if row.get('exact')]
complete_output=[row for row in exact if ('native_sha256' in row and 'vst3_sha256' in row) or row.get('case')=='actual-host-mono']
assert len(complete_output)==35
receipt={'schema':'voxshift-blocked34-full-rolling-vst3-native-format-validation-v1','status':'passed_declared_blocked34_format_adapter_and_six_actual_host_methods',
    'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source14':binding['source14'],'toolchain':binding['toolchain'],'definitions28':binding['definitions'],'installed_header_count':len(binding['shared_headers']),
    'build_mapping':identity(OUT/'records/build-mapping.json'),'source_binding_before':identity(OUT/'records/source-binding-before.json'),'source_binding_after':identity(OUT/'records/source-binding-after.json'),
    'native_oracle':'Exact existing SDK34 candidate34 SDK O2 library copied and hash-bound; no redundant SDK build',
    'native80_source_gate':binding['native80_source_gate'],
    'desktop_optimization_policy':'Existing effective O3 after explicit O2 and -fno-fast-math; no FP/contraction/FZ/LTO override',
    'builds':{'configure_exit':0,'vst3_and_adapter_build_exit':0,'ctest_exit':0,'ctest_tests':1},
    'compiled_adapter':{'unmodified':True,'exact_audio_cohorts':200,'linked_gestures':8624,'exact_callbacks':8192,'callback_sizes':[1,37,128,511],'editor_gestures':4276,'real_editor_buttons_program_notifications':True,'Studio_only_internal_engine_sound_oracles':'Explicitly inapplicable; not counted as rolling passes'},
    'actual_host':{'unmodified_rolling_body_and_current_test_methods':True,'actual_unittest_success':True,'methods':6,'skips':[],'errors':0,'failures':0,'static_cases':27,'static_rates':[44100,48000,96000],'static_block':128,'exact_rows':len(exact),'native_export_or_mono_complete_output_comparisons':len(complete_output),'reported_queue_samples':0,'neutral_impulse_peak_frame':0,'bypass_full_input_exact':True,'controls_state_program_Link_mono_editor_lifecycle':True,
        'historical_helper_stale5_return':False,'historical_helper_acceptance':False,'six_method_wrapper_gate':True,'result':identity(OUT/'records/actual-host-result.json'),'summary':identity(OUT/'host/summary.json')},
    'artifacts':artifacts,'dependency_closure':identity(OUT/'records/dependency-closure.json'),'strict_codesign_verify_exit':0,'bundled_license_copies_exact':True,
    'process_records':{name:identity(OUT/'records'/f'{name}.json') for name in ('cmake-configure','cmake-build','ctest','actual-host-six-method-wrapper','vst-dependency-query','vst-command-query','codesign-verify')},
    'cleanup':identity(OUT/'records/cleanup-results.json'),'source14_runtime_environment_tests_unchanged_during_this34_study':True,'source_changes_since_completed32':binding['source_changes_since_completed32'],
    'limits':'Local Apple Silicon generated-diagnostic format integration only. Separate from Studio2048 and from blocked34 CPU/sound/physical-response/listening/natural/ARM-device/default-promotion acceptance. No MPC, install, deployment, network or Git command.'}
write(OUT/'receipt.json',receipt)
write(OUT/'records/log-index.json',{p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted((OUT/'logs').glob('*.log'))})
print(json.dumps({'status':receipt['status'],'receipt':str(OUT/'receipt.json'),'sha256':sha(OUT/'receipt.json'),'actual_host_exact_rows':len(exact),'removed_bytes':sum(row['bytes'] for row in cleanup),'bundle':str(BUNDLE)},indent=2),flush=True)
