"""One-shot text-only archive of the completed bounded-magnitude25 failure.

Never imports campaign/host/quality modules, opens recording acquisition
manifests/payloads, runs DSP/builds/timing/devices/network/Git, or deletes files.
Existing durable24 source and safe policy fragments are hashed references.
"""
from pathlib import Path
import ast
import datetime
import difflib
import hashlib
import json
import math
import re
import shlex
import sys

ROOT=Path('/private/tmp/voxshift-rolling-startup')
OUT=Path('/private/tmp/voxshift-bounded-magnitude25')
RUN=OUT/'device25-001'
RESEARCH=ROOT/'research/bounded-magnitude'
EVIDENCE=ROOT/'evidence/bounded-magnitude'
OLD_RESEARCH=ROOT/'research/rolling-startup'
PIN='b4796fbdd031515a6bb59392d12bafedd94d8603'
CHECKS=[]
COPIED=[]
REUSED=[]


def check(value,message):
    if not value:raise AssertionError(message)
    CHECKS.append(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_text())
def identity(path):
    path=Path(path)
    return {'path':str(path),'sha256':sha(path),'bytes':path.stat().st_size}


def save(path,value):
    path=Path(path)
    check(path.is_relative_to(RESEARCH) or path.is_relative_to(EVIDENCE),'scoped write:'+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(value if isinstance(value,str) else json.dumps(value,indent=2)+'\n')


def copy(source,destination,expected=None):
    source=Path(source);data=source.read_bytes();data.decode('utf-8')
    check(b'\0' not in data,'copied UTF8 text withoutNUL:'+source.name)
    if expected:check(sha(source)==expected,'exact copy binding:'+source.name)
    save(destination,data.decode('utf-8'))
    COPIED.append({'original':str(source),'archive':str(destination.relative_to(ROOT)),
                   'sha256':sha(destination),'bytes':len(data)})


def reuse(path,expected=None,purpose='unchanged durable source'):
    path=Path(path)
    check(path.is_relative_to(ROOT) and path.is_file() and not path.is_symlink(),'durable reused regular source:'+str(path))
    if expected:check(sha(path)==expected,'reused source exact:'+path.name)
    row={'archive':str(path.relative_to(ROOT)),'sha256':sha(path),'bytes':path.stat().st_size,'purpose':purpose}
    REUSED.append(row)
    return row


def patch_and_verify(before,after):
    pieces=[];changed=[]
    for name in sorted(before):
        old=before[name].read_text().splitlines(keepends=True);new=after[name].read_text().splitlines(keepends=True)
        if old==new:continue
        changed.append(name)
        patch=list(difflib.unified_diff(old,new,fromfile='a/src/'+name,tofile='b/src/'+name))
        rebuilt=[];pos=0;i=2
        while i<len(patch):
            match=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',patch[i]);check(bool(match),'patch hunk:'+name)
            start=int(match[1])-1;rebuilt.extend(old[pos:start]);pos=start;i+=1
            while i<len(patch) and not patch[i].startswith('@@ '):
                line=patch[i]
                if line.startswith((' ','-')):check(old[pos]==line[1:],'patch context:'+name);pos+=1
                if line.startswith((' ','+')):rebuilt.append(line[1:])
                i+=1
        rebuilt.extend(old[pos:]);check(rebuilt==new,'patch exact reconstruction:'+name);pieces.extend(patch)
    return ''.join(pieces),changed


def compact_numeric(value):
    result={k:v for k,v in value.items() if k not in ('local10ms','raw_jumps')}
    result['raw_jumps']=[{'channel':row['channel'],'reference_max_fs':row['reference_max_fs'],
        'candidate_max_fs':row['candidate_max_fs'],'reference_over_0_5fs_count':len(row['reference_over_0_5fs']),
        'candidate_over_0_5fs_count':len(row['candidate_over_0_5fs']),
        'full_event_indices':'Retained in indexed original local quality JSON.'} for row in value['raw_jumps']]
    local=value['local10ms'];rows=local['supports']
    result['local10ms']={k:v for k,v in local.items() if k!='supports'}
    result['local10ms']['support_count']=len(rows)
    result['local10ms']['worst_channel_metrics']=[]
    metrics=('nrms','max_abs_error_fs','residual_dc_fs','peak_increase_fs','level_delta_db',
             'adjacent_residual_rms_fs','max_adjacent_residual_difference_fs')
    for channel in (0,1):
        for metric in metrics:
            cells=[(row,next(c for c in row['channels'] if c['channel']==channel)) for row in rows]
            row,cell=max(cells,key=lambda pair:abs(pair[1][metric]))
            result['local10ms']['worst_channel_metrics'].append({'channel':channel,'metric':metric,
                'start_frame':row['start_frame'],'stop_frame':row['stop_frame'],'signed_value':cell[metric],
                'selection':'largest absolute value; descriptive, does not replace unchanged gate'})
    result['local10ms']['full_support_rows']='Retained only in the indexed original local quality JSON.'
    return result


def compact_spectral(value):
    return {key:value[key] for key in ('channels','worst_active_cells','worst_inactive_cells',
        'broadband_pass','designated_grid_harmonic_pass','failures','pass')}


def main():
    refresh=sys.argv[1:]==['--refresh']
    check(not sys.argv[1:] or refresh,'only explicit own-archive refresh accepted')
    if refresh:
        for folder in (RESEARCH,EVIDENCE):
            old_manifest=load(folder/'manifest.json')
            for name,item in old_manifest['files'].items():
                if folder==RESEARCH and name==Path(__file__).name:continue
                check(sha(folder/name)==item['sha256'],'exact pre-refresh owned archive:'+str(folder/name))
    else:
        check(set(RESEARCH.iterdir())=={Path(__file__)},'new research starts with builder only')
        check(not list(EVIDENCE.iterdir()),'new evidence starts empty')
    plan=load(OUT/'device-plan25.json');build=load(OUT/'build25-full.json');source=load(OUT/'source-binding25.json')
    summary=load(RUN/'summary.json');audit=load(RUN/'audit/audit-result.json');functional=load(OUT/'source-functional25-full.json')
    review=load(OUT/'independent-bound-plan-review.json')
    check(plan['package']['source_commit']==PIN and review['ready_for_MPC_target_screen'],'exact25 source/build/plan gate')
    check(review['plan']==summary['plan'] and len(review['checks'])==118 and not review['failed_checks'],'same118check reviewed plan')
    check(audit['passed'] and audit['checks']==1741 and audit['mismatches']==[],'1741rawchecks0mismatch')
    check(sha(RUN/'summary.json')==audit['summary']['sha256'] and sha(OUT/'device-plan25.json')==audit['plan']['sha256'],'audited summary/plan unchanged')
    for key in ('adapter','quality_adapter','probe_source','probe_recipe','build_receipt','quality_receipt','remote_adapter','parent_input_plan'):
        check(sha(plan[key]['path'])==plan[key]['sha256'],'bound plan artifact:'+key)
    for role,item in plan['libraries'].items():check(sha(item['path'])==item['sha256'],'bound library bytes, never copied:'+role)

    # Copy unique25 recipes; unchanged dependencies are durable hashed references.
    recipe_names=['build_magnitude25.py','source_functional25.py','build_telemetry_probe25.py',
                  'compare_magnitude25.py','alternative_quality25.py','composition-definitions25-full.json']
    for name in recipe_names:copy(OUT/name,RESEARCH/'recipes'/name)
    for name in ('qualify_vocals25.py','VOCAL-QUALIFICATION.md'):
        copy(OUT/name,RESEARCH/'vocal-source-only'/name)
    vocal=load(OUT/'independent-vocal-source-review-final.json')
    check(sha(OUT/'qualify_vocals25.py')==vocal['runner']['sha256'] and vocal['ready_for_prepare'],'reviewed source-only vocal runner exact')
    reuse(OLD_RESEARCH/'recipes/composition-definitions.json',sha(OUT/'composition-definitions.json'),'unchanged base25 composition dependency')
    reuse(OLD_RESEARCH/'recipes/alternative_telemetry_probe.cpp',plan['probe_source']['sha256'],'unchanged telemetry probe source')
    reuse(OLD_RESEARCH/'recipes/rolling100_arm_functional.py',plan['remote_adapter']['sha256'],'unchanged strict remote adapter source')
    reuse(OLD_RESEARCH/'recipes/rolling110_gate_probe.cpp',functional['probe']['sha256'],'unchanged actual-engine routing fixture')
    reuse(OLD_RESEARCH/'audit-source/full-audit_raw.py',load(RUN/'audit/audit-adaptation.json')['origin']['sha256'],'frozen24 auditor adapted by declared25 label/count changes')
    quality_binding=load(OLD_RESEARCH/'quality-source/binding.json')
    for origin,row in plan['quality_source_binding'].items():
        if 'functions' not in row:
            reuse(OLD_RESEARCH/'quality-source/safe-unfitted-arithmetic-policy.json',row['sha256'],'unchanged unfitted numerical acceptance policy')
        else:
            old=quality_binding[origin]
            check(old['source_sha256']==row['sha256'],'safe named quality source module binding:'+Path(origin).name)
            for name,digest in row['functions'].items():
                fragment=old['functions'][name];check(fragment['sha256']==digest,'same safe selected function:'+name)
                reuse(OLD_RESEARCH/fragment['archive'],digest,'only named AST function, no worker module top level')
    reuse(OLD_RESEARCH/'quality-source/binding.json',purpose='safe fragment provenance without whole historical modules')
    reuse(OLD_RESEARCH/'sdk-source-binding.json',purpose='unchanged SDK framework and host source identities')
    for name in ('candidate_host.py','realtime_vocals.py'):
        reuse(ROOT/'comparison'/name,purpose='existing source-only native vocal host/public grid; no module execution')

    # Reconstruct the complete tested14 map with3 unique25 files and11 prior24 files.
    source_map={};before={};after={}
    for role,entry in build['projects'].items():
        current=Path(entry['path'])/'src';actual={p.name:sha(p) for p in current.iterdir() if p.is_file()}
        check(len(actual)==14 and actual==entry['source_headers']==source['source_files'][role],'exact tested14 snapshot:'+role)
        check(actual=={p.name:sha(p) for p in Path(source['source_roots'][role]).iterdir() if p.is_file()},'live source still equals25 snapshot:'+role)
        source_map[role]={'original':str(current),'files':{}}
        for name,digest in sorted(actual.items()):
            prior=OLD_RESEARCH/'tested-source'/role/'src'/name
            if role=='candidate':before[name]=prior;after[name]=current/name
            if prior.is_file() and sha(prior)==digest:
                item=reuse(prior,digest,'unchanged tested25 '+role+' source')
            else:
                check(role=='candidate','reference source is entirely reusable')
                dest=RESEARCH/'tested-source/candidate/src'/name;copy(current/name,dest,digest)
                item={'archive':str(dest.relative_to(ROOT)),'sha256':digest,'bytes':dest.stat().st_size,'purpose':'unique25 tested candidate source'}
            source_map[role]['files'][name]=item
        manifest=Path(entry['path'])/'plugin.json';old_manifest=OLD_RESEARCH/'tested-source'/role/'plugin.json'
        source_map[role]['plugin_json']=reuse(old_manifest,sha(manifest),'unchanged plugin metadata')
    patch,changed=patch_and_verify(before,after)
    check(changed==['CycleEnvelopePolicy.h','LowLatencyVoiceEngine.h','VoxShiftRuntimePolicy.h'],'only3 bounded-magnitude candidate source changes')
    save(RESEARCH/'tested-source/full24-to-full25.patch',patch)
    save(RESEARCH/'tested-source/binding.json',{'schema':'voxshift-bounded25-tested14-source-map-v1','projects':source_map,
         'changed_from_full24':changed,'patch_reconstructs_candidate_exactly':True,'shared_pin':PIN,
         'shared_header_hashes':build['shared_headers'],'shared_implementation_not_vendored':True})

    binding_names=['source-binding25.json','pin25-install-verification.json','build25-full.json','probe-build25.json',
       'telemetry-probe-source25.json','source-functional25-full.json','device-plan25.json','quiet-magnitude25-001.json',
       'resume-magnitude25-001.json','device25-001.log','full-reference-build25.log','full-candidate-build25.log',
       'prepare25-step0.log','prepare25-step1.log','prepare25-step2.log']
    for name in binding_names:copy(OUT/name,EVIDENCE/'bindings'/name)
    install=load(OUT/'pin25-install-verification.json');copy(install['install_log']['path'],EVIDENCE/'bindings/pin25-install.log',install['install_log']['sha256'])
    for name in ('independent-source-review-attempt001.json','independent-source-review.json','independent-bound-plan-review.json',
                 'independent-vocal-source-review-initial.json','independent-vocal-source-review-final.json','compact-evidence-handoff25.json'):
        copy(OUT/name,EVIDENCE/'independent-reviews'/name)
    for name in ('audit-result.json','file-index.json','miss-index.json','audit-adaptation.json'):
        copy(RUN/'audit'/name,EVIDENCE/'audit'/name)
    copy(RUN/'audit/audit_raw.py',RESEARCH/'audit-source/audit_raw25.py',audit['audit_source_sha256'])
    dependencies=[f'full-{role}24-{target}.d' for role in ('reference','candidate') for target in ('native','arm64')]
    dependencies += [f'functional25-full-{role}.d' for role in ('reference','candidate')]+['probe25-native.d','probe25-arm64.d']
    for name in dependencies:copy(OUT/name,EVIDENCE/'bindings/dependencies'/name)

    ids=[case['id'] for case in plan['cases']];timed=list(summary['pairs']);untimed=summary['prospective_early_stop']['remaining_cases_not_timed']
    check(len(ids)==20 and timed==['rich-110.5-p+12'] and untimed==plan['timing_case_order'][1:],'exact first-case stop,19untimed')
    check(len(summary['preflights'])==20 and summary['numerical_quality']['pass'] and summary['numerical_quality']['pin17_pin25_exact_pass'],'all60preflight and20quality/bridge pass')
    check(len(audit['misses'])==6 and sum(m['label']=='candidate' for m in audit['misses'])==2,'all6wallmisses include2candidate')
    quality={}
    for case in ids:
        item=summary['numerical_quality']['cases'][case];report=load(item['path']);check(sha(item['path'])==item['sha256'],'quality binding:'+case)
        quality[case]={'source':identity(item['path']),'pass':report['pass'],'exact_complete_output':report['exact_complete_output'],
                       'numeric':compact_numeric(report['numeric']),'spectral':compact_spectral(report['spectral']),
                       'harmonic_array_policy':'Existing designated-grid harmonic gate result retained; dense level/delta arrays stay local.',
                       'limits':report['limits']}
    calibration=load(RUN/'numerical-quality/calibration.json');spectral=load(calibration['spectral']['path'])
    save(EVIDENCE/'quality-scalar-summary.json',{'schema':'voxshift-bounded25-scalar-quality-archive-v1','cases':quality,
         'numeric_calibration':[{k:x[k] for k in ('control','expected_pass','observed_pass','correct_outcome')} for x in calibration['numeric_controls']],
         'spectral_calibration':{'source':identity(calibration['spectral']['path']),'pass':spectral['pass'],
             'controls':[{k:x[k] for k in ('rate','control','expected_pass','observed_pass','correct_outcome')} for x in spectral['controls']]},
         'full_bulk_arrays':'All dense10ms/band/harmonic/calibration arrays remain in hash-indexed local raw JSON; no gate rescoring/fitting.'})
    save(EVIDENCE/'preflight-identities-and-pitch.json',{'preflights':summary['preflights'],'observer_calibration':summary['observer_calibration'],
         'all_untimed_output_pitch_gates_pass':summary['all_untimed_output_pitch_gates_pass'],'quality_summary':summary['numerical_quality'],
         'limit':'Recorded output digests/controls/FP identities, not independently recovered discarded audio.'})
    save(EVIDENCE/'per-case-callbacks.json',{'comparisons':summary['comparisons'],'six_pair_statistics':summary['pairs']})
    save(EVIDENCE/'all-misses.json',audit['misses'])
    wanted={}
    for miss in audit['misses']:
        indexes=set(range(max(0,miss['absolute_callback_index_0']-2),miss['absolute_callback_index_0']+3))
        wanted.setdefault(miss['raw_file'],set()).update(indexes)
        other=miss['case_id']+'-pair'+str(miss['pair_index'])+('-reference.json' if miss['label']=='candidate' else '-candidate.json')
        wanted.setdefault(other,set()).update(indexes)
    timed_identities=[];excerpts=[]
    for file in sorted(RUN.glob('*-pair*-*.json')):
        value=load(file);rows=value['metadata']['callbacks'];check(len(rows)==2290,'complete timed stream:'+file.name)
        timed_identities.append({'file':identity(file),'argv':value['argv'],'own':value['own']})
        if file.name in wanted:
            excerpts.append({'file':identity(file),'argv':value['argv'],'own':value['own'],
                 'rows':[{'absolute_callback_index_0':i,'sample_start_0':128*i,'cohort':'cold_warmup' if i<242 else 'measured','values':rows[i]} for i in sorted(wanted[file.name])]})
    check(len(timed_identities)==12,'all12timed process identities')
    save(EVIDENCE/'timed-identities.json',timed_identities)
    save(EVIDENCE/'miss-excerpts.json',{'deadline_seconds':128/44100,'columns':['wall_seconds','process_cpu_seconds','cpu_before','cpu_after'],
         'all_misses':audit['misses'],'neighbor_and_same_index_paired_rows':excerpts,
         'policy':'Every miss±2 callbacks and identical opposite-side paired indices. Excerpts never replace or filter complete local streams.',
         'cpu_limit':'Endpoint samples occur outside clocks; no intervening migration timing/frequency/load/scheduling cause is established.'})
    raw_index=load(RUN/'audit/file-index.json')
    for name,item in raw_index.items():
        file=RUN/name;check(sha(file)==item['sha256'] and file.stat().st_size==item['bytes'],'local raw index exact:'+name)
    retained_files=[p for p in sorted(RUN.rglob('*')) if p.is_file()]
    check(all(p.suffix in {'.json','.py'} for p in retained_files),'local retention indexes only known JSON/audit source, no audio')
    raw_files={str(p.relative_to(RUN)):identity(p) for p in retained_files}
    save(EVIDENCE/'local-retained-records.json',{'schema':'voxshift-bounded25-local-raw-retention-v1','root':str(RUN),
         'raw_callbacks_full_quality_and_reference_contexts_remain_local':True,'raw_audit_indexed_records':len(raw_index),
         'files':raw_files,'nothing_deleted':True,'source_audio':'Procedural synthetic outputs discarded by original runner; no audio is archived.'})
    result={key:summary[key] for key in ('schema','status','scope','quiet_window','started_unix','ended_unix','temporary_cleanup',
        'all_declared_cases_timed','deadline_count_no_increase_observed_among_timed_cases','deadline_count_no_increase_observed',
        'comparative_no_increase_observed','absolute_headroom_pass','prospective_early_stop')}
    result.update({'schema':'voxshift-bounded25-archive-summary-v1','shared_pin':PIN,'package_version':'1.2.0.dev25',
        'source_summary':identity(RUN/'summary.json'),'plan':identity(OUT/'device-plan25.json'),'timed_cases':timed,'untimed_cases':untimed,
        'preflight_files':60,'timed_files':12,'timed_callback_rows_both_sides':27480,'global_statistics_this_window_only':audit['global_statistics'],
        'preflight_quality_cases':20,'bridge_cases':20,'independent_pitch_gates':12,'calibration_pass':True,
        'complete_preflight_outputs_byte_exact':sum(q['exact_complete_output'] for q in quality.values()),
        'source_functional_passed':functional['passed'],'source_functional_complete_cross_output_exact':functional['comparison']['equal'],
        'independent_raw_checks':audit['checks'],'raw_mismatches':audit['mismatches'],'device':summary['device'],
        'policy':plan['policy'],'limits':audit['limits'],
        'vocal_source_only':'Runner/privacy recipe reviewed only at archival task assignment; no vocal freeze/manifest/audio payload is archived or opened by archivist.'})
    save(EVIDENCE/'summary.json',result)
    commands={'schema':'voxshift-bounded25-command-archive-v1','exact_build_log_commands':{},
         'functional_compiler_argv':[x['build_argv'] for x in functional['comparison']['variants']],
         'probe_build_argv':{k:v['argv'] for k,v in load(OUT/'probe-build25.json')['builds'].items()},
         'timed_process_argv':'timed-identities.json','outer_commands_reconstructed_not_claimed_recorded':True}
    for role in ('reference','candidate'):
        text=(OUT/f'full-{role}-build25.log').read_text()
        commands['exact_build_log_commands'][role]=[shlex.split(x.strip()[2:]) for x in text.splitlines() if x.strip().startswith('$ ')]
    python='/private/tmp/voxshift-magnitude-published25-env/bin/python';driver=plan['adapter']['path']
    commands['reconstructed_outer_commands']=[
      [python,str(OUT/'build_magnitude25.py'),'--composition','full'],
      [python,str(OUT/'source_functional25.py'),'--composition','full'],
      [python,str(OUT/'build_telemetry_probe25.py')],
      [python,driver,'plan','--baseline',plan['libraries']['reference']['path'],'--candidate',plan['libraries']['candidate']['path'],
       '--pin17-reference',plan['libraries']['pin17-reference']['path'],'--probe',plan['probe']['path'],'--build-receipt',plan['build_receipt']['path'],
       '--quality-receipt',plan['quality_receipt']['path'],'--root',plan['source_root'],'--parent-input-plan',plan['parent_input_plan']['path'],
       '--remote-adapter',plan['remote_adapter']['path'],'--sdk-snapshot',plan['sdk_snapshot'],'--output',str(OUT/'device-plan25.json')],
      [python,driver,'run','--plan',str(OUT/'device-plan25.json'),'--target','device','--quiet-window',summary['quiet_window'],'--output',str(RUN)]]
    save(EVIDENCE/'commands.json',commands)
    cleanup=[]
    for folder in [OUT/f'projects25/full/{role}/build' for role in ('reference','candidate')]+[OUT/f'zig25-{kind}-{side}' for kind in ('full','probe') for side in ('global','local')]+[OUT/'__pycache__']:
        files=[p for p in folder.rglob('*') if p.is_file() and not p.is_symlink()] if folder.is_dir() else []
        cleanup.append({'path':str(folder),'exists':folder.is_dir(),'regular_files':len(files),'logical_bytes':sum(p.stat().st_size for p in files),'removed':False})
    save(EVIDENCE/'cleanup-candidates.json',{'schema':'voxshift-bounded25-exact-owned-cleanup-candidates-v1','candidates':cleanup,
         'status':'Inventory only; nothing deleted. Owner must recheck active dependencies and separately authorize cleanup.',
         'replay_limit':'Plans/drivers bind these build outputs. Removing them prevents immediate replay until exact-source rebuild; archive is not cleanup/replay authorization.',
         'not_candidates':['all device25-001 raw evidence and quality/context JSON','all25 source/project/src and recipe/receipt/audit files',
           'published25 environment/toolchain','probe25-native and probe25-arm64 binaries','any vocal/private acquisition/recording/freeze/capture path',
           'shared26 active source/tests/artifacts','all Git/worktrees','all other experiments and old24 source/evidence']})
    save(RESEARCH/'reused-durable-source.json',{'schema':'voxshift-bounded25-durable-reused-source-v1','references':REUSED,
         'relocation':'Paths are repository-root relative. Stage exact referenced sources at frozen recipe paths for any separately authorized reproduction; never silently edit historical drivers.'})
    save(EVIDENCE/'copy-provenance.json',COPIED)
    save(RESEARCH/'README.md','''# Bounded magnitude25 frozen source

This archive preserves the completed full25 candidate as a retained failure.
The immutable DSP Lab pin is `b4796fbdd031515a6bb59392d12bafedd94d8603`
(`1.2.0.dev25`), with55 exact installed shared-header hashes in the receipts.
The full27 definitions add only bounded complex magnitude to full24's26.
Shared implementations remain supplied by that immutable package.

[Result and limits](../../evidence/bounded-magnitude/REPORT.md),
[tested14 source map](tested-source/binding.json),
[full24-to-full25 patch](tested-source/full24-to-full25.patch), and
[reused durable source](reused-durable-source.json) bind the exact source.
Three changed headers are stored here; all11 unchanged candidate and14
reference files, safe named quality fragments, policy, telemetry and routing
fixtures reference existing durable24 text by hash. The generated patch was
applied in memory to all prior14 files and reconstructed the tested candidate.
The source snapshots remain research artifacts; no production default changed.

`recipes/` retains the exact executed25 drivers and full compile definitions.
`audit-source/` preserves the independent raw auditor; its declared adaptation
and all independent reviews are in the evidence tree. Historical absolute
paths and earlier pending/prepared labels remain intact as provenance, with
later completed receipts establishing what ran. Reproduction requires exact
hashes, explicit source staging/versioned relocation and fresh output paths;
these files do not authorize rebuilding or rerunning a device measurement.

`vocal-source-only/` holds only the reviewed54-case runner and privacy procedure.
The six-development-clip/nine-control recipe is a future private local workflow,
not a vocal preservation result. No acquisition manifest, freeze, recording,
decode/hash, audio output or private input identity was opened/copied by this
archivist. Its source review readiness is distinct from any capture result.

Original detector80Hz–10kHz, search65–1000Hz, estimated110Hz render gate,
startup/history/cadence and zero audio output queue are retained source facts.
Callback execution duration is separate from algorithmic/physical delay.
No audio, binaries, caches, environments or private vocal manifests are archived.
''')
    save(EVIDENCE/'REPORT.md','''# Bounded magnitude25 callback failure

Full25 failed the declared cold callback deadline gate on its first timed case,
`rich-110.5-p+12`. Six AB/BA pairs completed;19 declared cases were not timed.
The candidate had2 wall/2 CPU misses; reference had4 wall/3 CPU misses.
All20 numerical/spectral/quiet-HF/applicable harmonic cases, exact old17-to-pin25
reference bridges,60 own preflights, calibration and12 independent output pitch
gates passed before any timing. Those output checks do not admit untimed cases.

The target is44100Hz/128frames: `128/44100` seconds, or2.9024943310657597ms.
Misses use inclusive `>=`. Each process retained242 cold/warmup+2048 measured
callbacks. The audit covers12 timed+60 preflight files and27,480 timed rows,
13,740 callbacks per side including every cold row:1,741 checks,0 mismatches.
All overall deadline-count/comparative/headroom flags remain false. The narrower
deadline-count comparison among the one timed case passed; it is not admission.

Candidate pair0 callback11 was4.428516ms wall/4.419625ms CPU (CPU0→4).
Pair4 callback11 was4.653688/4.630209ms (CPU0→5). Reference pair0 callbacks
11–14 were5.830310,6.520416,5.969732,2.919093ms wall; the final row was wall-only.
CPU endpoints occur outside clocks and do not establish migration timing,
per-core frequency/load or scheduling cause. No row is excluded or retried.
The candidate measured cohort alone had0 misses, mean1.351491ms,p991.508548ms,
max1.688804ms; that does not remove either cold failure. Do not pool this quiet
window with24 or claim a cumulative speedup.19 untimed cases remain unqualified.

FP snapshots all observed caller RNE and FPCR0 at recorded outside-callback
endpoints. The source/build/pin audit passed118 checks. Both source functional
variants passed5,078,198 checks with0 processing allocations/frees; complete
cross-output equality was false and is reported. These preservation diagnostics
are not independent natural formant accuracy, listening, automation, exhaustive
worst-case stability, installed MPC audio-underrun counts or physical delay.
Static controls only were measured. No internal execution counters are claimed.

The published shared pin is`b4796fbdd031515a6bb59392d12bafedd94d8603`
(`1.2.0.dev25`). Local pinned install/build/functional/device evidence is retained;
this archive performs no network/CI query and makes no cross-platform CI claim.

[Scalar summary](summary.json) · [all6 misses](all-misses.json) ·
[paired neighbor excerpts](miss-excerpts.json) · [raw audit](audit/audit-result.json) ·
[quality scalars](quality-scalar-summary.json) · [local full records](local-retained-records.json) ·
[commands](commands.json) · [source and privacy recipe](../../research/bounded-magnitude/README.md).

The complete raw callback streams, dense quality/calibration/context arrays and
recorded output digests remain local and hash-indexed. Archived±2 neighbors and
same-index opposite-side paired rows are excerpts, never replacements. Original
procedural synthetic output audio was discarded and cannot be rehashed now.
The reviewed private vocal workflow remains source-only in this archive.

[Cleanup candidates](cleanup-candidates.json) list only exact owned25 build/cache
paths, for separate owner review. Nothing was deleted, built, timed, rendered,
installed, restarted, transferred, pushed or deployed by this archival task.
''')
    attempt=OUT/'archive-size-attempt001.json'
    if attempt.is_file():
        note=load(attempt)
        save(EVIDENCE/'archive-sizing-note.json',{'schema':'voxshift-bounded25-archive-size-note-v1',
             'initial_attempt':identity(attempt),'initial_total_bytes':note['total_bytes'],'gate_bytes':note['gate_bytes'],
             'resolution':'Descriptive raw-jump index lists compacted to exact maxima/counts; complete source lists remain local and hash-indexed. No quality gate or raw callback row changed.'})

    # Validate untracked-inclusive archive text/JSON/source syntax and local Markdown links.
    permitted={'.md','.json','.py','.cpp','.h','.patch','.log','.d','.txt'}
    inspected=[];links=[]
    for folder in (RESEARCH,EVIDENCE):
        for file in sorted(folder.rglob('*')):
            if not file.is_file():continue
            relative=file.relative_to(folder);data=file.read_bytes();data.decode('utf-8')
            check(not file.is_symlink() and file.suffix in permitted and b'\0' not in data,'archive source/text only:'+str(relative))
            check(not any(x in {'build','__pycache__','.git','.venv','.zig-cache'} for x in relative.parts),'no cache/build/env component:'+str(relative))
            if file.suffix=='.json':load(file)
            if file.suffix=='.py':ast.parse(data,filename=str(file))
            if file.suffix=='.md':
                for target in re.findall(r'\[[^\]]*\]\(([^)]+)\)',data.decode('utf-8')):
                    if '://' not in target and not target.startswith('#'):
                        path=file.parent/target.split('#',1)[0];check(path.exists(),'local Markdown link:'+target);links.append(str(path))
            inspected.append(str(file.relative_to(ROOT)))
    save(EVIDENCE/'archive-validation.json',{'schema':'voxshift-bounded25-archive-validation-v1','passed':True,
         'checks':len(CHECKS),'mismatches':[],'checked_local_markdown_links':len(links),'inspected_text_files':len(inspected),
         'patch_reconstruction_verified':True,'archive_operations':'Text/hash/JSON/AST/copy only; no DSP/build/network/Git/device/audio/private-manifest/deletion.',
         'unique_candidate_source_files':changed,'reused_durable_references':len(REUSED)})
    for folder in (RESEARCH,EVIDENCE):
        files={str(p.relative_to(folder)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(folder.rglob('*')) if p.is_file() and p.name!='manifest.json'}
        save(folder/'manifest.json',{'schema':'voxshift-bounded25-archive-manifest-v1','files':files,'self_excluded':True})
    total=sum(p.stat().st_size for folder in (RESEARCH,EVIDENCE) for p in folder.rglob('*') if p.is_file())
    check(total<4_000_000,'combined archive smaller than4MB')
    print(json.dumps({'research':str(RESEARCH),'evidence':str(EVIDENCE),'checks':len(CHECKS),'bytes':total,
          'research_manifest_sha256':sha(RESEARCH/'manifest.json'),'evidence_manifest_sha256':sha(EVIDENCE/'manifest.json')},indent=2))


if __name__=='__main__':main()
