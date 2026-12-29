"""Named VoxShift53 producer/page adapter; execute only after exact plan review."""
from pathlib import Path
from importlib import metadata, util
import argparse, hashlib, json, resource, shutil, sys, warnings
import numpy as np
from scipy.io import wavfile
from dsp_lab import listening
from dsp_lab.audio import read_stereo, read_float32_stereo
from dsp_lab.browser import browser_check
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; OWN=REPO/'evidence/blocked-pitch/dropout42'
PLAN=HERE/'STAGE_PLAN.json'; ROOT=REPO/'measurements/listening/released53-01'; SOURCE=Path('plugins/VoxShift/src')
OLD=REPO/'measurements/listening/reference48-recovery50/session'
ROLES=(('SDK-oldglobal','baseline',0),('released53-enabled','released53',1))

def need(ok,message):
    if not ok: raise ValueError(message)

def identity(path):
    return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)

def pcm(audio):
    return hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()

def bindings(args):
    need(sha256(PLAN)==args.reviewed_plan_sha,'Exact reviewed staging plan required'); p=json.loads(PLAN.read_text())
    for item in p['sources']: need(sha256(item['path'])==item['sha256'],'Bound source/result changed')
    direct=json.loads(metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json'))
    need(toolchain()['source_commit']==p['shared_pin'] and direct['vcs_info']['commit_id']==p['shared_pin'] and direct['vcs_info'].get('requested_revision')==p['shared_pin']
         and not direct.get('dir_info',{}).get('editable') and sha256(listening.__file__)==p['listening_module_sha256'],'Published3160 tools required')
    spec=util.spec_from_file_location('released53_audition_source',p['runner']); r=util.module_from_spec(spec)
    sys.modules[spec.name]=r; spec.loader.exec_module(r); prior,parts=r.preflight(Path(p['producer_plan']))
    result=json.loads(Path(p['producer_result']).read_text())
    need(result['status']=='both_full_clips_three_roles_and_compact_observations_complete' and result['owned_workspace_removed']
         and not result['interpretation_blocked'] and result['plan']['sha256']==sha256(p['producer_plan']),'Completed qualified53 source result required')
    need(ROOT.parent.resolve()==ROOT.parent and p['private_root']==str(ROOT),'Fixed nonsymlinked private parent required')
    return p,r,prior,parts,result

def files_state(base=ROOT/'session'):
    need(base.is_dir() and not base.is_symlink(),'Existing regular session directory required')
    return {str(f.relative_to(base)):dict(size=f.stat().st_size,mtime=f.stat().st_mtime_ns,mode=f.stat().st_mode,sha256=sha256(f))
            for f in base.rglob('*') if f.is_file()}

def stage(report,p,r,prior,parts,result):
    need(not ROOT.exists() and not ROOT.is_symlink(),'Fresh persistent root required; never overwrite')
    natural,restore,h,thin,bridge,loading,oldplan,previous,columns,permitted,protected,fixtures=parts
    cases={c['id']:c for c in result['cases']}; expected={}; pairs=[]
    with audio_workspace() as work:
        report['scratch']=str(work); include=work/'include'; shutil.copytree(prior['include'],include); binaries={}
        probe=work/'observer53.cpp'; shutil.copyfile(r.OBSERVER,probe)
        for name,project_name,enabled in ROLES:
            project=prior['projects'][project_name]; sdk=work/project_name; shutil.copytree(project['base_sdk'],sdk)
            if project['header']: shutil.copyfile(project['header']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
            need(loading.inventory(sdk/SOURCE)==project['source_inventory'] and all(loading.inventory(sdk/q)==v for q,v in project['support_inventory'].items()),'Isolated source closure differs')
            role=bridge.Role(name,sdk,include,prior['shared_header_origin'],tuple(prior['flags']),project['source_inventory'],prior['header_inventory'],project['support_inventory'])
            binary=work/(name+'-trace0'); dep=work/(name+'.d')
            argv=[prior['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*prior['flags'],
                  '-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_TEST_APPLIED_PITCH48=1','-DVOXSHIFT_TEST_CAPTURE_REPRESENTATION50=0',
                  '-DVOXSHIFT_TEST_SOURCE_CLOCK51=0','-DVOXSHIFT_TEST_FRESH_ENTRY52=0','-DVOXSHIFT_TEST_RELEASED_ENTRY53='+str(enabled),
                  '-DVOXSHIFT_DROPOUT42_TRACE=0','-isystem','/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1',
                  '-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
            child=run_case(argv,capture_output=True,text=True,timeout=30)
            report['builds'].append(dict(role=name,argv=argv,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr)); child.check_returncode()
            report['builds'][-1].update(binary=identity(binary),dependencies=bridge.prove_dependencies(dep,role,extra_sources={probe:sha256(probe)})); binaries[name]=binary
        for fixture in fixtures:
            original=Path(fixture['original']['local_path']); fixed=fixture['input']; clip=fixture['id']
            need(sha256(original)==fixture['original']['local_sha256'],'Original local source changed')
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always'); source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
            need(len(caught)==1 and source.shape==(fixed['body_frames'],2) and pcm(source)==fixed['body_decoded_f32_sha256'],'Original decode differs')
            transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)))
            need(transport.shape==(fixed['frames'],2) and pcm(transport)==fixed['decoded_f32_sha256'],'Complete transport differs')
            pair=dict(id=clip+'/drive0/released53')
            for button,(name,project,enabled) in zip(('first','second'),ROLES):
                meta=work/(clip+'-'+name+'.json'); controls=fixture['normalized_controls']
                argv=[str(binaries[name]),'44100','128','-',str(meta),*[format(float(np.float32(v)),'.9g') for v in controls],'110','.00035','0']
                output=render_float32(argv,transport,timeout=30); actual=json.loads(meta.read_text())
                recorded=next(c for c in cases[clip]['captures'] if c['role']==name and c['trace'] is False)
                digest=cases[clip]['roles'][name]['complete_PCM_sha256']
                observed=pcm(output); attempt=dict(clip=clip,role=name,argv=argv,status='checking',expected_PCM_sha256=digest,actual_PCM_sha256=observed,output_shape=list(output.shape),metadata=actual); report['captures'].append(attempt)
                need(output.shape==transport.shape and observed==digest and actual==recorded['metadata'],'Exact53 fullPCM/role/control/FP/transport metadata differs')
                wav=work/(clip+'-'+name+'.wav'); wavfile.write(wav,44100,output); wav.chmod(0o600); digest_wav=sha256(wav)
                need(digest_wav not in expected,'Four distinct recordings required; do not defeat shared deduplication')
                expected[digest_wav]=(fixed['frames'],digest); pair[button]=str(wav); pair[button+'_sha256']=digest_wav
                attempt.update(status='capture_complete',complete_PCM_sha256=observed,WAV=identity(wav)); del output
            pairs.append(pair); del source,transport
        need([f['id'] for f in fixtures]==['splice-04','splice-06'],'Frozen two-clip order required')
        ROOT.mkdir(mode=0o700); ROOT.chmod(0o700); report['owned_root_created']=True
        report['prepared']=listening.prepare_ab(pairs,ROOT/'session',answer_key=ROOT/'answer-key.json',seed=480406,
            metadata=dict(purpose='New SDK baseline versus Released53 qualitative audition',source_result_sha256=sha256(p['producer_result']),normalization='none',offset_frames=0))
        need(report['prepared']['case_count']==2 and report['prepared']['asset_count']==4,'Exactly two cases/four unchanged assets required')
        for f in ROOT.rglob('*'):
            need(not f.is_symlink(),'No persistent symlinks'); f.chmod(0o700 if f.is_dir() else 0o600)
        media=list((ROOT/'session/media').glob('*.wav')); need(len(media)==4 and {sha256(f) for f in media}==set(expected),'Final WAV identities differ')
        for f in media:
            frames,digest=expected[sha256(f)]; audio=read_float32_stereo(f,44100)
            need(audio.shape==(frames,2) and pcm(audio)==digest,'Final complete copied PCM differs')
            report['assets'].append(dict(file=identity(f),frames=frames,complete_PCM_sha256=digest)); del audio
        public=json.loads((ROOT/'session/session.json').read_text()); need([c['label'] for c in public['cases']]==['Case 1','Case 2'],'Neutral labels required')
        for c,frames in zip(public['cases'],(716160,1327104)):
            need(set(c)=={'id','label','audio'} and all(expected[sha256(ROOT/'session'/url)][0]==frames for url in c['audio'].values()),'Public case order or privacy differs')
        key=Path(report['prepared']['answer_key']); need(key==ROOT/'answer-key.json' and not key.is_relative_to(ROOT/'session') and key.stat().st_mode&0o777==0o600,'Private0600 key must remain outside session')
        need({f.relative_to(ROOT).as_posix() for f in ROOT.rglob('*') if f.is_file()}=={'answer-key.json','session/index.html','session/session.json',*[f.relative_to(ROOT).as_posix() for f in media]},'Only final four WAVs/page/manifest/key may persist')
        for f in media:
            ignored=run_case(['git','-C',str(REPO),'check-ignore','--quiet','--',str(f)],capture_output=True,text=True,timeout=10); ignored.check_returncode()
    report.update(status='exact_four_assets_staged_pending_browser',scratch_removed=not work.exists(),key_outside_session=True,persistent_retention='Until user explicitly finishes this comparison')

def browser(report,args):
    need(args.stage_receipt is not None and args.stage_receipt.is_absolute() and args.stage_receipt.is_relative_to(OWN),'Absolute owned stage receipt required')
    staged=json.loads(args.stage_receipt.read_text()); need(staged['status']=='exact_four_assets_staged_pending_browser','Successful exact stage receipt required')
    need(staged['plan']['sha256']==sha256(PLAN) and all(sha256(a['file']['path'])==a['file']['sha256'] for a in staged['assets']),'Staged plan/assets changed')
    before=files_state()
    with audio_workspace() as work:
        report['scratch']=str(work)
        try: report['browser']=browser_check(ROOT/'session/index.html',work/'browser',checks=HERE/'checks53.mjs',timeout=60)
        except BaseException:
            report['browser_failure']={n:(work/'browser'/n).read_text(errors='replace') for n in ('report.json','checks.json','driver.log','browser.log') if (work/'browser'/n).is_file()}
            raise
        need(report['browser']['status']=='passed' and len(report['browser']['checks'])==8,'All eight muted checks required')
    need(before==files_state(),'Browser changed persistent page/assets'); report.update(status='passed_muted_browser_only',scratch_removed=not work.exists(),persistent_files_unchanged=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('phase',choices=('stage','browser'))
    parser.add_argument('--reviewed-plan-sha',required=True); parser.add_argument('--receipt',type=Path,required=True); parser.add_argument('--stage-receipt',type=Path)
    args=parser.parse_args(); need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use-I-B without-O')
    need(args.receipt.is_absolute() and args.receipt.resolve()==args.receipt and args.receipt.is_relative_to(OWN) and not args.receipt.exists(),'Fresh absolute evidence receipt required')
    report=dict(schema='voxshift-released53-audition-'+args.phase+'-v1',status='started',builds=[],captures=[],assets=[],device_action=False,external_audio_transfer=False,audible_automated_playback=False,quality_promotion=False)
    core=resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1])); p,r,prior,parts,result=bindings(args); report['plan']=identity(PLAN); report['protected_preview_before']=files_state(OLD)
        if args.phase=='stage': stage(report,p,r,prior,parts,result)
        else: browser(report,args)
    except BaseException as error:
        report.update(status='failed_no_retry_or_listening_claim',error_type=type(error).__name__,error=str(error)[:4000])
        if args.phase=='stage' and report.get('owned_root_created'): shutil.rmtree(ROOT); report['failed_owned_root_removed']=not ROOT.exists()
        raise
    finally:
        if report.get('scratch'): report['scratch_removed']=not Path(report['scratch']).exists()
        if 'protected_preview_before' in report:
            try: report['protected_preview_unchanged']=report['protected_preview_before']==files_state(OLD)
            except BaseException as error: report.update(protected_preview_unchanged=False,protected_preview_error_type=type(error).__name__)
        if report.get('protected_preview_unchanged') is False: report['status']='failed_protected_preview_changed'
        resource.setrlimit(resource.RLIMIT_CORE,core); write_json(args.receipt,report)
        if report.get('protected_preview_unchanged') is False: raise ValueError('Protected previous audition changed')

if __name__=='__main__': main()
