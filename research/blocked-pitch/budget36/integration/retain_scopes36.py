"""Retain only investigator023's completed scopes; no build/render/test/device."""
from pathlib import Path
import difflib
import gzip
import hashlib
import json
import shutil
import sys

sys.dont_write_bytecode=True
from dsp_lab.provenance import ArtifactSnapshot,sha256,write_json
from dsp_lab.workspace import audio_workspace

REPO=Path(__file__).resolve().parents[4]
TMP=Path('/private/tmp/voxshift-budget36')
RESEARCH=REPO/'research/blocked-pitch/budget36'
EVIDENCE=REPO/'evidence/blocked-pitch/budget36'
SCOPES={'consumer-exact':'consumer-exact36','grid-quality':'grid-quality36','integration':'integration36'}
DRIVERS={
 'consumer-exact':('prepare_exact36.py','check_exact36.py','build_exact36.py','native_exact36.py','adaptive_voice_tracker_probe.exact36.cpp','resolver-exact36.patch'),
 'grid-quality':('grid_quality36.py','remaining_grid_quality36.py'),
 'integration':('build_sdk36.py','native_published36.py','build_desktop36.py','host_worker36.py','run_tests36.py','run_host_setup_corrected36.py')}
EXACT_RECEIPTS=('source-provenance.json','tracker-comparison.json','sdk-build.json','native-output-comparison.json','attempt1-orchestration-timeout.json','cleanup.json')
INTEGRATION_RECEIPTS=('sdk-build.json','native-output-comparison.json','desktop-build.json','desktop-test-processes.json',
 'actual-host-result.json','actual-host-summary.json','host-setup-correction.json','capture-recipe-adaptation.json')
SMALL_LOGS=('unchanged-adapter-tests.log','prior-six-actual-host-methods.log','actual-host-setup-corrected.log','desktop-configure.log')

def identity(path):return {'path':str(path),'sha256':sha256(path),'bytes':Path(path).stat().st_size}
def inventory(root):return {str(p.relative_to(root)):identity(p)for p in sorted(root.rglob('*'))if p.is_file()}

def retain():
    assert not (EVIDENCE/'integration/retention.json').exists()
    assert {p.name:sha256(p)for p in (REPO/'plugins/VoxShift/src').iterdir()if p.is_file()}==json.loads((TMP/'integration36/sdk-build.json').read_text())['source14']
    records={scope:[]for scope in SCOPES};staging=None
    with ArtifactSnapshot()as snapshot,audio_workspace()as staging:
        def save(scope,source,relative,*,research=False,compressed=False):
            before=snapshot.identity(source);raw=Path(source).read_bytes();assert hashlib.sha256(raw).hexdigest()==before['sha256']
            data=gzip.compress(raw,mtime=0)if compressed else raw
            destination=(RESEARCH if research else EVIDENCE)/scope/relative
            assert not destination.exists(),destination
            temp=staging/str(len(sum(records.values(),[])));temp.write_bytes(data)
            destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(temp,destination)
            assert destination.read_bytes()==data and snapshot.identity(source)==before
            if compressed:assert gzip.decompress(destination.read_bytes())==raw
            row={'original':identity(source),'retained':{'path':str(destination.relative_to(REPO)),'sha256':sha256(destination),'bytes':destination.stat().st_size},
                 'transformation':'gzip exact original bytes,mtime0'if compressed else'byte-identical copy'}
            records[scope].append(row);return row
        def generated(scope,name,value,*,research=False,text=False,origins=()):
            path=(RESEARCH if research else EVIDENCE)/scope/name;assert not path.exists(),path
            path.parent.mkdir(parents=True,exist_ok=True)
            if text:path.write_text(value)
            else:write_json(path,value)
            records[scope].append({'derived_from':[identity(p)for p in origins],
                'retained':{'path':str(path.relative_to(REPO)),'sha256':sha256(path),'bytes':path.stat().st_size},'transformation':'explicit derived provenance/scalar summary; original measurements unchanged'})
        for scope,dirname in SCOPES.items():
            source=TMP/dirname
            for name in DRIVERS[scope]:save(scope,source/name,name,research=True)
            names=EXACT_RECEIPTS if scope=='consumer-exact'else INTEGRATION_RECEIPTS if scope=='integration'else tuple(p.name for p in sorted(source.glob('*.json')))
            for name in names:save(scope,source/name,'cleanup-initial.json'if scope=='consumer-exact'and name=='cleanup.json'else name)
            if scope in('consumer-exact','integration'):
                for p in sorted((source/'dependencies').glob('*.d')):save(scope,p,'dependencies/'+p.name+'.gz',compressed=True)
        for name in SMALL_LOGS:save('integration',TMP/'integration36'/name,name)
        history=TMP/'integration36/history/host-attempt1-gui-registration-abort'
        for path in sorted(history.iterdir()):save('integration',path,'history/host-attempt1-gui-registration-abort/'+path.name)
        # SDK/VST3 metadata are small; actual binaries are deliberately omitted.
        for source,name in((TMP/'integration36/build/params.json','metadata/sdk-params.json'),
                           (TMP/'integration36/plugin.json','metadata/plugin.json'),
                           (TMP/'integration36/desktop-artifacts/VoxShift.vst3/Contents/Info.plist','metadata/vst3-Info.plist'),
                           (TMP/'integration36/desktop-artifacts/VoxShift.vst3/Contents/Resources/moduleinfo.json','metadata/vst3-moduleinfo.json')):
            save('integration',source,name)
        for name in('desktop-deps-PluginProcessor.log','desktop-deps-AdapterTests.log'):
            save('integration',TMP/'integration36'/name,'dependencies/'+name+'.gz',compressed=True)
        desktop=json.loads((TMP/'integration36/desktop-build.json').read_text())
        published=json.loads((TMP/'integration36/sdk-build.json').read_text())
        proof=[]
        for unit in desktop['actual_compiled_composition']:
            stem=Path(unit['file']).stem;path=TMP/'integration36'/('desktop-deps-'+stem+'.log')
            dependencies=[line.strip()for line in path.read_text().splitlines()if line.startswith('    /')]
            relevant=[value for value in dependencies if value.startswith(str(TMP/'integration36/src')+'/')or value.startswith(published['runtime']['include']+'/')]
            proof.append({'translation_unit':Path(unit['file']).name,'actual_argv':unit['argv'],
                'observed_unique28':unit['observed_unique28'],'processor_source_override':unit['processor_source_override'],
                'all_dependency_path_count':len(dependencies),'relevant_dependency_paths':relevant,'raw_dependency_log':identity(path),
                'complete_dependency_list_retained_as':'dependencies/'+path.name+'.gz',
                'isolated_source_and_published_header_dependencies_verified':unit['isolated_source_and_published_header_dependencies_verified']})
        generated('integration','actual-compiled-dependency-proof.json',proof,origins=(TMP/'integration36/desktop-build.json',TMP/'integration36/desktop-deps-PluginProcessor.log',TMP/'integration36/desktop-deps-AdapterTests.log'))
        old=TMP/'consumer-exact36/source-bindings/runtime_blocked_yin.hpp'
        new=TMP/'consumer-exact36/source-bindings/runtime_blocked_yin-current-comment.hpp'
        difference=''.join(difflib.unified_diff(old.read_text().splitlines(True),new.read_text().splitlines(True),fromfile='development/runtime_blocked_yin.hpp',tofile='published/runtime_blocked_yin.hpp'))
        assert difference.count('\n-//')==difference.count('\n+//')==1
        generated('consumer-exact','shared-comment-only.diff',difference,research=True,text=True,origins=(old,new))
        old_headers=json.loads((TMP/'consumer-exact36/sdk-build.json').read_text())['shared_headers'];new_headers=published['runtime']['headers']
        changes=[name for name in sorted(set(old_headers)|set(new_headers))if old_headers.get(name)!=new_headers.get(name)]
        assert changes==['dsp_lab/runtime_blocked_yin.hpp']
        generated('consumer-exact','shared-comment-provenance.json',{'development_header':identity(old),'published_header':identity(new),
            'published_pin':published['runtime']['package']['source_commit'],'all63_header_inventory_only_difference':changes,
            'recipe':'Install published pin into an isolated environment; copy its header into an owned DSP Lab workspace, reverse shared-comment-only.diff, then require the recorded development SHA256. Never edit the installed package. No generic header body is retained here.'},research=True,origins=(old,new))
        for scope,dirname in SCOPES.items():
            source=TMP/dirname;omitted=[]
            for path in sorted((source/'src').glob('*'))if(source/'src').exists()else():
                canonical=REPO/'plugins/VoxShift/src'/path.name
                assert sha256(path)==sha256(canonical)
                omitted.append({'original':identity(path),'canonical_maintained_source':str(canonical.relative_to(REPO)),
                    'retention':'duplicate maintained source excluded; unique before/after change is resolver-exact36.patch and source14 hashes'})
            for name in('sdk-build.log','desktop-build.log'):
                path=source/name
                if path.exists():omitted.append({'original':identity(path),'retention':'repeated build output omitted; actual compiler/builder argv and relevant composition retained in build JSON receipts'})
            if scope=='consumer-exact':
                path=source/'adaptive_voice_tracker_probe.original.cpp';canonical=REPO/'tests/adaptive_voice_tracker_probe.cpp';assert sha256(path)==sha256(canonical)
                omitted.append({'original':identity(path),'canonical_maintained_source':str(canonical.relative_to(REPO)),'retention':'unchanged original fixture source excluded; unique adapted field/curve probe retained'})
            manifest={'schema':'voxshift-budget36-scope-retention-map-v1','scope':scope,'original_root':str(source),
                'entries':records[scope],'omitted_duplicate_or_repeated_sources':omitted,
                'original_absolute_paths_are_historical':True,'origin_mapping':'Each original path/hash resolves to its retained repository path/hash, exact compressed dependency proof, canonical maintained source, immutable pin/comment recipe or explicitly omitted repeated output.',
                'no_private_audio_or_private_fingerprints':True,'no_audio_or_measurement_execution':True,
                'copy_bytes':sum(row['retained']['bytes']for row in records[scope]),'copy_files':len(records[scope])}
            path=EVIDENCE/scope/'retention.json';path.parent.mkdir(parents=True,exist_ok=True);write_json(path,manifest)
    index={'schema':'voxshift-budget36-owned-scope-retention-index-v1','scopes':{},'curator':identity(Path(__file__)),
           'staging_removed':staging is not None and not staging.exists(),'source14_matches_maintained':True}
    for scope in SCOPES:
        path=EVIDENCE/scope/'retention.json';value=json.loads(path.read_text());index['scopes'][scope]={'manifest':identity(path),'files':value['copy_files'],'bytes':value['copy_bytes']}
    write_json(EVIDENCE/'integration/retention-index.json',index)
    print(json.dumps(index['scopes'],indent=2))

def cleanup():
    # This stage only removes verified owned bulk artifacts. Small original
    # metadata remains available while the root is reading its current paths.
    manifests={scope:json.loads((EVIDENCE/scope/'retention.json').read_text())for scope in SCOPES}
    for manifest in manifests.values():
        for row in manifest['entries']:
            kept=REPO/row['retained']['path'];assert identity(kept)['sha256']==row['retained']['sha256']
    source14=json.loads((TMP/'integration36/sdk-build.json').read_text())['source14']
    assert {p.name:sha256(p)for p in (REPO/'plugins/VoxShift/src').iterdir()if p.is_file()}==source14
    plan=[]
    for name in('consumer-exact36','integration36'):
        root=TMP/name
        for p in sorted((root/'src').rglob('*'))if(root/'src').exists()else():
            if p.is_file():assert sha256(p)==source14[p.name];plan.append(identity(p))
        for p in sorted((root/'build').rglob('*')):
            if p.is_file()and p.suffix in('.dylib','.so'):plan.append(identity(p))
        for leaf in('sdk-build.log','desktop-build.log','desktop-deps-PluginProcessor.log','desktop-deps-AdapterTests.log'):
            p=root/leaf
            if p.is_file():plan.append(identity(p))
    exact=TMP/'consumer-exact36'
    for name in('adaptive_voice_tracker_probe.original.cpp','adaptive_voice_tracker_probe.exact36.cpp'):
        p=exact/name
        if p.is_file():plan.append(identity(p))
    artifacts=TMP/'integration36/desktop-artifacts'
    for p in sorted(artifacts.rglob('*')):
        if p.is_file():plan.append(identity(p))
    write_json(EVIDENCE/'integration/cleanup-removal-plan.json',{'schema':'voxshift-budget36-owned-bulk-cleanup-plan-v1','files':plan,'bytes':sum(row['bytes']for row in plan)})
    removed=[]
    for row in plan:
        path=Path(row['path']);assert identity(path)==row;path.unlink();removed.append(row)
    for name in('consumer-exact36/src','integration36/src','integration36/desktop-artifacts'):
        path=TMP/name
        if path.exists():shutil.rmtree(path)
    leftovers={scope:inventory(TMP/dirname)for scope,dirname in SCOPES.items()}
    result={'schema':'voxshift-budget36-owned-bulk-cleanup-result-v1','removed_files':len(removed),'removed_bytes':sum(row['bytes']for row in removed),
        'all_planned_files_removed':all(not Path(row['path']).exists()for row in removed),
        'maintained_source14_unchanged':{p.name:sha256(p)for p in (REPO/'plugins/VoxShift/src').iterdir()if p.is_file()}==source14,
        'remaining':leftovers,'remaining_reasons':{
            'original small JSON/driver/provenance/dependency metadata':'Root explicitly remains reading current metadata paths. Exact copies/retention maps now exist in repository.',
            'consumer-exact36/source-bindings':'Root-added generic-header source bindings retained in temporary space pending root ownership/reading completion; only one-line comment diff, hashes and immutable pin were curated.',
            'package-check36':'Explicitly excluded from cleanup until root has copied package archives.',
            'environments/Git stores/other workers/practical35 and SDK34 sources':'Not owned by this cleanup and left unchanged.'},
        'no_test_render_device_or_git_operation':True}
    write_json(EVIDENCE/'integration/cleanup-result.json',result)
    print(json.dumps({'removed_files':result['removed_files'],'removed_bytes':result['removed_bytes'],'remaining_bytes':sum(row['bytes']for files in leftovers.values()for row in files.values()),'all_planned_files_removed':result['all_planned_files_removed']}))

if __name__=='__main__':
    if sys.argv[1:]==['retain']:retain()
    elif sys.argv[1:]==['cleanup']:cleanup()
    else:raise SystemExit('retain | cleanup')
