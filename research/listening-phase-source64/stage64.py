"""Pending full-output A/B adapter; no rendering or automatic promotion.

Only source preparation is currently authorized. Actual plan preparation and
copy/browser phases wait for root's completed64 result review and release.
"""
from pathlib import Path
from importlib import util
import argparse,json,resource,secrets,shutil,signal,sys,time
from dsp_lab import listening
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256,toolchain,write_json

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OWN=ROOT/'evidence/blocked-pitch/dropout42';PRIVATE=ROOT/'measurements/listening/phase-source64-01'
PLAN=HERE/'STAGE_PLAN.json';SOURCE_RECIPE=HERE/'SOURCE_RECIPE.json'
HELPER=ROOT/'research/listening-released53/stage53.py'
SHARED_CHECKS=ROOT/'research/listening-target58/checks53.mjs'
ATTRIBUTION_PLAN=OWN/'phase-source64-attribution-plan03/plan.json'
ATTRIBUTION_SHA='61ca5d6a4be46d5faf22b2a7a21a708c164aa7c7055acdf1b5a4a1bbdc90e148'
COPY=('This is a comparison of two full VoxShift builds with phase and source-model continuity changes. '
      'Original levels and complete recordings are preserved; no normalization is applied. '
      'These builds are not production accepted. Focus on pulsing and voice continuity.')


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def helper_module():
    spec=util.spec_from_file_location('phase_source64_existing_listening_helpers',HELPER);m=util.module_from_spec(spec)
    sys.modules[spec.name]=m;spec.loader.exec_module(m);return m


def key_stats(keys):
    # Stat only. No old/new answer key is opened, decoded or hashed.
    return {str(k):dict(size=k.stat().st_size,mode=k.stat().st_mode,mtime_ns=k.stat().st_mtime_ns,inode=k.stat().st_ino)for k in keys}


def source():
    need(not SOURCE_RECIPE.exists()and not PRIVATE.exists(),'Fresh source-only recipe/root required')
    need(sha256(ATTRIBUTION_PLAN)==ATTRIBUTION_SHA,'Reviewed forthcoming64 plan required')
    checks=SHARED_CHECKS.read_text()
    old="document.body.textContent.includes('Both recordings use VoxShift')&&document.body.textContent.includes('Broader sound-quality and performance acceptance is pending')"
    new="document.body.textContent.includes('two full VoxShift builds')&&document.body.textContent.includes('phase and source-model continuity changes')&&document.body.textContent.includes('not production accepted')"
    need(checks.count(old)==1,'One existing banner assertion required');(HERE/'checks53.mjs').write_text(checks.replace(old,new,1))
    p=json.loads(ATTRIBUTION_PLAN.read_text())
    recipe=dict(schema='voxshift-phase-source64-listening-source-v1',status='SOURCE_ONLY_waiting_root_result_review_release',recipe=identity(__file__),
        attribution_plan=identity(ATTRIBUTION_PLAN),helper=identity(HELPER),checks=identity(HERE/'checks53.mjs'),listening_module=identity(listening.__file__),
        expected_manifest=str(Path(p['audio_exports']['root'])/'manifest.json'),roles=['00','11'],clips=[dict(id='splice-04',frames=716160),dict(id='splice-06',frames=1327104)],
        private_root=str(PRIVATE),banner=COPY,bounds=dict(stage_seconds=60,browser_seconds=60),
        policy='Four existing actual full-output WAVs, exact byte/PCM copies, no render/crop/normalization/fit; fresh unread key outside public session',
        release_condition='Root must review completed64 result and explicitly release before prepare/stage/browser; this source receipt grants no execution')
    write_json(SOURCE_RECIPE,recipe);print(json.dumps(identity(SOURCE_RECIPE)))


def prepare(args):
    need(not PLAN.exists()and not PRIVATE.exists(),'Fresh actual artifact plan/root required')
    need(args.result and args.result_sha and sha256(args.result)==args.result_sha,'Exact root-reviewed completed result required')
    r=json.loads(args.result.read_text());need(r['schema']=='voxshift-phase-source64-attribution-result-v1'and r['status']=='full_attribution_complete_all_failures_retained'
        and r['all_structural_checks_passed']and not r['failures']and r['captures_completed']==36 and r['owned_workspace_removed']and r['all_case_workspaces_removed'],
        'Completed structural cohort and verified cleanup required before pending audition')
    need(r['plan']==identity(ATTRIBUTION_PLAN)and sha256(ATTRIBUTION_PLAN)==ATTRIBUTION_SHA,'Exact reviewed64 source cohort required')
    declared=json.loads(ATTRIBUTION_PLAN.read_text());manifest_path=Path(declared['audio_exports']['root'])/'manifest.json';manifest=json.loads(manifest_path.read_text())
    need(manifest['plan']==r['plan']and manifest['files']==r['audio_exports'],'Actual64 export manifest differs')
    pairs=[]
    for clip,frames in (('splice-04',716160),('splice-06',1327104)):
        case=next(c for c in r['cases']if c['id']==clip);inputs=[]
        for role in ('00','11'):
            matches=[x for x in manifest['files']if Path(x['path']).name==clip+'__role'+role+'_output.wav']
            need(len(matches)==1,'One full output per fixed role/clip required')
            inputs.append(dict(file=matches[0],PCM_sha256=case['roles'][role]['PCM_sha256']))
        pairs.append(dict(id=clip,frames=frames,inputs=inputs))
    sessions=sorted(p.resolve()for p in (ROOT/'measurements/listening').glob('*/session')if p.is_dir());keys=[p.parent/'answer-key.json'for p in sessions]
    plan=dict(schema='voxshift-phase-source64-artifact-listening-plan-v1',recipe=identity(__file__),source_recipe=identity(SOURCE_RECIPE),
        source_result=identity(args.result),source_manifest=identity(manifest_path),attribution_plan=identity(ATTRIBUTION_PLAN),
        helper=identity(HELPER),checks=identity(HERE/'checks53.mjs'),listening_module=identity(listening.__file__),tools=toolchain(),pairs=pairs,
        private_root=str(PRIVATE),public_copy=COPY,protected_public_sessions=[str(p)for p in sessions],protected_key_metadata=key_stats(keys),
        bounds=dict(stage_seconds=60,browser_seconds=60),no_new_render=True,no_normalization_crop_fade_fit=True,
        key_policy='Fresh entropy; key0600 outside public tree, never read or hashed',retention='Keep until user finishes this new full-output audition',
        no_production_or_CPU_acceptance=True)
    need(plan['tools']['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Pinned tools316 required');write_json(PLAN,plan);print(json.dumps(identity(PLAN)))


def stage(report,p,h):
    need(not PRIVATE.exists()and PRIVATE.parent.resolve()==PRIVATE.parent,'Fresh nonsymlink audition root required');expected={};pairs=[]
    for pair in p['pairs']:
        item=dict(id=pair['id']+'/full-phase-source-comparison')
        for side,spec in zip(('first','second'),pair['inputs']):
            source=spec['file'];need(identity(source['path'])==source,'Audited full WAV changed');audio=read_float32_stereo(source['path'],44100)
            need(audio.shape==(pair['frames'],2)and h.pcm(audio)==spec['PCM_sha256'],'Full actual engine PCM differs')
            expected[source['sha256']]=(pair['frames'],spec['PCM_sha256']);item[side]=source['path'];item[side+'_sha256']=source['sha256'];del audio
        pairs.append(item)
    need(len(expected)==4,'Four distinct full artifacts required');PRIVATE.mkdir(mode=0o700);report['owned_root_created']=True
    report['prepared']=listening.prepare_ab(pairs,PRIVATE/'session',answer_key=PRIVATE/'answer-key.json',seed=secrets.randbits(128),
        metadata=dict(purpose='Full VoxShift phase/source continuity audition; not production accepted',normalization='none',offset_frames=0))
    page=PRIVATE/'session/index.html';html=page.read_text();marker='<h1>Local A/B listening</h1>';need(html.count(marker)==1,'One shared player banner required');page.write_text(html.replace(marker,marker+'\n<p>'+COPY+'</p>',1))
    for path in PRIVATE.rglob('*'):need(not path.is_symlink(),'No persistent symlinks');path.chmod(0o700 if path.is_dir()else 0o600)
    media=list((PRIVATE/'session/media').glob('*.wav'));need(len(media)==4 and{sha256(path)for path in media}==set(expected),'Exact byte copies required')
    for path in media:
        frames,digest=expected[sha256(path)];audio=read_float32_stereo(path,44100);need(audio.shape==(frames,2)and h.pcm(audio)==digest,'Copied complete PCM differs');del audio
        report['assets'].append(dict(file=identity(path),frames=frames))
    key=PRIVATE/'answer-key.json';need(key.stat().st_mode&0o777==0o600 and not key.is_relative_to(PRIVATE/'session'),'Private0600 key required outside player')
    need(report['prepared']['case_count']==2 and report['prepared']['asset_count']==4,'Exactly two cases/four assets required')
    report.update(status='exact_four_assets_staged_pending_browser',key_never_read_or_hashed=True,captures=0,builds=0,full_plugin_builds=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=('source','prepare','stage','browser'));parser.add_argument('--result',type=Path);parser.add_argument('--result-sha');parser.add_argument('--reviewed-plan-sha');parser.add_argument('--receipt',type=Path);parser.add_argument('--stage-receipt',type=Path)
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if args.phase=='source':source();return
    if args.phase=='prepare':prepare(args);return
    need(sha256(PLAN)==args.reviewed_plan_sha,'Exact reviewed artifact plan required');p=json.loads(PLAN.read_text())
    for name in ('recipe','source_recipe','source_result','source_manifest','attribution_plan','helper','checks','listening_module'):need(identity(p[name]['path'])==p[name],'Bound source/artifact changed')
    need(toolchain()==p['tools'],'Bound tools changed');need(args.receipt and args.receipt.is_absolute()and args.receipt.is_relative_to(OWN)and not args.receipt.exists(),'Fresh owned absolute receipt required')
    h=helper_module();before={path:h.files_state(Path(path))for path in p['protected_public_sessions']};keys=[Path(path)for path in p['protected_key_metadata']];need(key_stats(keys)==p['protected_key_metadata'],'Old key metadata changed')
    report=dict(schema='voxshift-phase-source64-listening-'+args.phase+'-v1',status='started',plan=identity(PLAN),assets=[],new_render=False,device_action=False,audible_automated_playback=False)
    previous=signal.getsignal(signal.SIGALRM);core=resource.getrlimit(resource.RLIMIT_CORE);started=time.monotonic()
    def expire(signum,frame):raise TimeoutError('Bounded local audition phase expired')
    signal.signal(signal.SIGALRM,expire);signal.alarm(p['bounds'][args.phase+'_seconds']);resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
    try:
        if args.phase=='stage':stage(report,p,h)
        else:
            original=h.files_state;h.ROOT,h.PLAN,h.HERE=PRIVATE,PLAN,HERE;h.files_state=lambda base=PRIVATE/'session':original(base);h.browser(report,args)
    except BaseException as error:
        report.update(status='failed_artifact_or_browser',error_type=type(error).__name__,error=str(error))
        if args.phase=='stage'and report.get('owned_root_created'):shutil.rmtree(PRIVATE);report['failed_owned_root_removed']=not PRIVATE.exists()
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous);resource.setrlimit(resource.RLIMIT_CORE,core)
        if report.get('scratch'):report['scratch_removed']=not Path(report['scratch']).exists()
        report['old_public_sessions_unchanged']=all(state==h.files_state(Path(path))for path,state in before.items());report['old_key_metadata_unchanged']=key_stats(keys)==p['protected_key_metadata'];report['elapsed_seconds']=time.monotonic()-started;write_json(args.receipt,report)
        need(report['old_public_sessions_unchanged']and report['old_key_metadata_unchanged'],'Old player/key metadata changed')
    print(json.dumps(dict(phase=args.phase,status=report['status'],cases=2,assets=4)))


if __name__=='__main__':main()
