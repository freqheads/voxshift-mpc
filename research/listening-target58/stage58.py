"""Reproduce four completed production58 artifacts and stage a NEW local A/B.

Uses existing stage53 helpers/browser assertions and DSP Lab's blind player,
Float transport, provenance and workspaces. Answer keys are never read/hashed.
"""
from pathlib import Path
from importlib import util
import argparse, hashlib, json, resource, secrets, shutil, signal, sys, warnings
import numpy as np
from scipy.io import wavfile
from dsp_lab import listening
from dsp_lab.audio import read_stereo, read_float32_stereo
from dsp_lab.provenance import sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace, run_case
from dsp_lab.hosts import render_float32

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1];OWN=REPO/'evidence/blocked-pitch/dropout42'
ROOT=REPO/'measurements/listening/target-level58-01';PLAN=HERE/'STAGE_PLAN.json';SOURCE=Path('plugins/VoxShift/src')
RESULT=OWN/'target-power58-natural-run01/result.json';RESULT_SHA='21ca37f79878686c53e852888ed4b15d4400ac871b7db3ef7b5fc4befb4df46d'
STAGE53=REPO/'research/listening-released53/stage53.py'
OLD_PUBLIC=[REPO/'measurements/listening/reference48-recovery50/session',REPO/'measurements/listening/released53-01/session']
COPY='This is a new comparison of a previous and a revised VoxShift version. Both recordings use VoxShift. It is separate from the earlier reference A/B. Broader sound-quality and performance acceptance is pending.'


def need(ok,message):
    if not ok:raise ValueError(message)


def identity(path):
    p=Path(path).resolve();return dict(path=str(p),sha256=sha256(p),bytes=p.stat().st_size)


def load(path,name):
    spec=util.spec_from_file_location(name,path);m=util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m


def producer():
    need(sha256(RESULT)==RESULT_SHA,'Exact retained incomplete run01 required; production artifacts only')
    r=json.loads(RESULT.read_text());path=Path(r['plan']['path']);need(identity(path)==r['plan'],'Exact executed natural plan required');p=json.loads(path.read_text())
    need(r['owned_workspace_removed'] and r['status']=='failure_or_incomplete_retained','Retained original failure/cleanup required')
    need(toolchain()==p['tools'] and toolchain()['source_commit']=='3160e600016fb92effabd4c3dd222598dac817c8','Exact noneditable tools316 required')
    for item in (p['probe'],p['candidate'],p['compiler']):need(identity(item['path'])==item,'Actual frozen compile input changed')
    inv=load(REPO/'research/blocked-pitch/worker41/loading41.py','audition58_existing_inventory')
    bridge=load(REPO/'research/blocked-pitch/worker41/heap_bridge41.py','audition58_existing_dependencies')
    need(inv.inventory(Path(p['source_snapshot']))==p['baseline_inventory'] and inv.inventory(Path(p['include']))==p['header_inventory'],'Frozen source/runtime closure differs')
    cases={c['id']:c for c in r['cases'] if c['arithmetic']=='production'}
    need(set(cases)=={'splice-04','splice-06'},'Exactly completed production04/06 required')
    for case in cases.values():
        for role in ('clean2cd','candidate58explicitON'):
            captures=[c for c in case['captures'] if c['role']==role]
            need(len(captures)==2 and captures[0]['complete_PCM_sha256']==captures[1]['complete_PCM_sha256']==case['roles'][role]['complete_PCM_sha256'],'Completed production TRACE0/1 artifact agreement required')
    return p,cases,inv,bridge


def prepare(args):
    p,cases,inv,bridge=producer();need(not PLAN.exists() and not ROOT.exists(),'Fresh plan/root required')
    checks=(REPO/'research/listening-released53/checks53.mjs').read_text()
    old='page.assert(Math.abs(data.duration_seconds-({C0001:716160,C0002:1327104}[id]/44100))<=1/44100);'
    new='page.assert([716160/44100,1327104/44100].some(d=>Math.abs(data.duration_seconds-d)<=1/44100));'
    need(checks.count(old)==1,'One existing consumer duration assertion required');checks=checks.replace(old,new,1)
    old='  page.assert(state.cases===2&&state.players.length===2&&state.players.every(p=>p.controls&&p.muted&&p.volume===0));'
    new=old+"\n  page.assert(await page.evaluate(`document.body.textContent.includes('Both recordings use VoxShift')&&document.body.textContent.includes('Broader sound-quality and performance acceptance is pending')`));"
    need(checks.count(old)==1,'Existing first muted assertion required');checks=checks.replace(old,new,1)
    old=" console.log('LOCAL_AB_DECODE '+JSON.stringify(durations));"
    new=" page.assert(durations.length===4&&['C0001','C0002'].every(id=>{const x=durations.filter(d=>d.case_id===id);return x.length===2&&Math.abs(x[0].duration_seconds-x[1].duration_seconds)<=1/44100})&&new Set(durations.map(d=>Math.round(d.duration_seconds*44100))).size===2);\n"+old
    need(checks.count(old)==1,'Existing duration report required');checks=checks.replace(old,new,1);(HERE/'checks53.mjs').write_text(checks)
    plan=dict(schema='voxshift-target58-artifact-listening-plan-v1',status='source_prepared_no_compile_render_or_audio_read',
        source_receipt=identity(RESULT),executed_natural_plan=identity(Path(json.loads(RESULT.read_text())['plan']['path'])),
        recipe=identity(__file__),stage53=identity(STAGE53),checks=identity(HERE/'checks53.mjs'),listening_module=identity(listening.__file__),
        tools=toolchain(),private_root=str(ROOT),roles=['clean2cd','candidate58explicitON'],policy='production only, exact completed PCM reproduction, not replacement measurement',
        expected_PCM={clip:{role:cases[clip]['roles'][role]['complete_PCM_sha256'] for role in ('clean2cd','candidate58explicitON')} for clip in ('splice-04','splice-06')},
        fixtures=[dict(id=f['id'],frames=f['input']['frames'],body_frames=f['input']['body_frames'],normalized_controls=f['normalized_controls']) for f in p['fixtures']],
        public_copy=COPY,source_plan_snapshot=str(Path(json.loads(RESULT.read_text())['plan']['path'])),
        bounds=dict(stage_seconds=180,compile_seconds=30,render_seconds=45,browser_seconds=60),
        no_normalization_crop_fade_fit=True,new_random_seed='System entropy, passed to sharedprepare_ab, never printed or read back; new key never read/hashed',
        persistent_retention='Keep four final WAVs/session/private key until user finishes this NEW review',
        old_public_sessions=[str(x) for x in OLD_PUBLIC],no_old_or_new_key_read=True,local_only=True,no_chat_audio_or_network_or_MPC=True)
    write_json(PLAN,plan);print(json.dumps(identity(PLAN)))


def stage(report,p,helper):
    natural,cases,inv,bridge=producer();expected={};pairs=[]
    need(not ROOT.exists() and ROOT.parent.resolve()==ROOT.parent,'Fresh nonsymlink private root required')
    with audio_workspace() as work:
        report['scratch']=str(work);include=work/'include';shutil.copytree(natural['include'],include);probe=work/'observer58.cpp';shutil.copyfile(natural['probe']['path'],probe);binaries={}
        for role in [r for r in natural['roles'] if r['id'] in p['roles']]:
            sdk=work/role['id'];shutil.copytree(natural['base_sdk'],sdk);shutil.rmtree(sdk/SOURCE);shutil.copytree(natural['source_snapshot'],sdk/SOURCE)
            if role['candidate']:shutil.copyfile(natural['candidate']['path'],sdk/SOURCE/'LowLatencyVoiceEngine.h')
            wanted=natural['candidate_inventory'] if role['candidate'] else natural['baseline_inventory']
            need(inv.inventory(sdk/SOURCE)==wanted and all(inv.inventory(sdk/q)==v for q,v in natural['support_inventory'].items()),'Actual reproduction source/support differs')
            binding=bridge.Role(role['id'],sdk,include,natural['runtime_source_commit'],tuple(natural['flags']),wanted,natural['header_inventory'],natural['support_inventory'])
            binary=work/(role['id']+'-trace0');dep=work/(role['id']+'.d')
            argv=[natural['compiler']['path'],'-std=c++17','-O2','-fno-fast-math','-pthread',*natural['flags'],'-DVOXSHIFT_REALTIME_TEST_ACCESS=1','-DVOXSHIFT_REENTRY56_TRACE=0',
                '-DVOXSHIFT_TARGET_POWER58_OBSERVER_API='+str(role['observer_API']),'-DVOXSHIFT_TARGET_POWER58_EXPLICIT_ON='+str(role['explicit_ON']),
                '-isystem',natural['compiler_system_include'],'-I'+str(sdk/SOURCE),'-I'+str(sdk/'framework'),'-I'+str(include),'-MD','-MF',str(dep),str(probe),'-o',str(binary)]
            child=run_case(argv,capture_output=True,text=True,timeout=p['bounds']['compile_seconds']);row=dict(role=role['id'],argv=argv,returncode=child.returncode,stdout=child.stdout,stderr=child.stderr);report['builds'].append(row);child.check_returncode()
            row.update(binary=identity(binary),dependencies=bridge.prove_dependencies(dep,binding,extra_sources={probe:sha256(probe)}));binaries[role['id']]=binary
        for fixture in natural['fixtures']:
            original=Path(fixture['original']['local_path']);need(sha256(original)==fixture['original']['local_sha256'],'Original local fixture changed')
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always');source=np.ascontiguousarray(read_stereo(original,44100),dtype='<f4')
            fixed=fixture['input'];need(len(caught)==1 and source.shape==(fixed['body_frames'],2) and helper.pcm(source)==fixed['body_decoded_f32_sha256'],'Original full decode differs')
            transport=np.pad(source,((0,44100+(-(len(source)+44100))%128),(0,0)))
            need(transport.shape==(fixed['frames'],2) and helper.pcm(transport)==fixed['decoded_f32_sha256'],'Original full tail/framing differs')
            pair=dict(id=fixture['id']+'/new-previous-revised-VoxShift')
            for button,role in zip(('first','second'),p['roles']):
                meta=work/(fixture['id']+'-'+role+'.json');argv=[str(binaries[role]),'44100','128','-',str(meta),*[format(float(np.float32(v)),'.9g') for v in fixture['normalized_controls']]]
                output=render_float32(argv,transport,timeout=p['bounds']['render_seconds']);metadata=json.loads(meta.read_text());digest=helper.pcm(output)
                old=next(c for c in cases[fixture['id']]['captures'] if c['role']==role and c['trace'] is False)
                row=dict(clip=fixture['id'],role=role,argv=argv,expected_PCM_sha256=p['expected_PCM'][fixture['id']][role],actual_PCM_sha256=digest,metadata=metadata);report['captures'].append(row)
                need(output.shape==transport.shape and digest==row['expected_PCM_sha256'] and metadata==old['metadata'],'Exact completed production PCM or metadata reproduction failed BEFORE WAV creation')
                wav=work/(fixture['id']+'-'+role+'.wav');wavfile.write(wav,44100,output);wav.chmod(0o600);digest_wav=sha256(wav)
                need(digest_wav not in expected,'Four distinct artifacts required');expected[digest_wav]=(fixed['frames'],digest)
                pair[button]=str(wav);pair[button+'_sha256']=digest_wav;row['WAV']=identity(wav);del output
            pairs.append(pair);del source,transport
        ROOT.mkdir(mode=0o700);ROOT.chmod(0o700);report['owned_root_created']=True
        # The seed/key are intentionally not printed, read or hashed.
        report['prepared']=listening.prepare_ab(pairs,ROOT/'session',answer_key=ROOT/'answer-key.json',seed=secrets.randbits(128),
            metadata=dict(purpose='NEW previous/revised VoxShift artifact audition',source_result_sha256=RESULT_SHA,normalization='none',offset_frames=0))
        page=ROOT/'session/index.html';html=page.read_text();marker='<h1>Local A/B listening</h1>'
        need(html.count(marker)==1,'Exact shared page banner site required');page.write_text(html.replace(marker,marker+'\n<p>'+COPY+'</p>',1))
        for file in ROOT.rglob('*'):
            need(not file.is_symlink(),'No persistent symlinks');file.chmod(0o700 if file.is_dir() else 0o600)
        need(report['prepared']['case_count']==2 and report['prepared']['asset_count']==4,'Exactly two cases/four assets required')
        media=list((ROOT/'session/media').glob('*.wav'));need(len(media)==4 and {sha256(f) for f in media}==set(expected),'Final WAV identities differ')
        for file in media:
            frames,digest=expected[sha256(file)];audio=read_float32_stereo(file,44100);need(audio.shape==(frames,2) and helper.pcm(audio)==digest,'Final copied complete PCM differs');del audio
            report['assets'].append(dict(file=identity(file),frames=frames,complete_PCM_sha256=digest))
            ignored=run_case(['git','-C',str(REPO),'check-ignore','--quiet','--',str(file)],capture_output=True,text=True,timeout=10);ignored.check_returncode()
        public=json.loads((ROOT/'session/session.json').read_text());durations=[]
        for case in public['cases']:
            need(set(case)=={'id','label','audio'} and case['label'] in ('Case 1','Case 2'),'Neutral public schema required')
            lengths={expected[sha256(ROOT/'session'/url)][0] for url in case['audio'].values()};need(len(lengths)==1,'Paired durations differ');durations.append(lengths.pop())
        need(sorted(durations)==[716160,1327104],'Exactly both complete original prefixes/tails required')
        key=ROOT/'answer-key.json';need(key.stat().st_mode&0o777==0o600 and not key.is_relative_to(ROOT/'session'),'Outside0600 key required')
    report.update(status='exact_four_assets_staged_pending_browser',scratch_removed=not work.exists(),key_never_read_or_hashed=True,persistent_retention='Until user finishes this NEW review')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=('prepare','stage','browser'));parser.add_argument('--reviewed-plan-sha');parser.add_argument('--receipt',type=Path);parser.add_argument('--stage-receipt',type=Path);a=parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    if a.phase=='prepare':prepare(a);return
    need(sha256(PLAN)==a.reviewed_plan_sha,'Exact reviewed58 listening plan required');p=json.loads(PLAN.read_text())
    for key in ('recipe','stage53','checks','listening_module','source_receipt','executed_natural_plan'):need(identity(p[key]['path'])==p[key],'Bound artifact/listening source changed')
    need(a.receipt and a.receipt.is_absolute() and a.receipt.is_relative_to(OWN) and not a.receipt.exists(),'Fresh owned absolute receipt required')
    helper=load(STAGE53,'audition58_existing_stage53');before={str(path):helper.files_state(path) for path in OLD_PUBLIC}
    report=dict(schema='voxshift-target58-artifact-audition-'+a.phase+'-v1',status='started',plan=identity(PLAN),builds=[],captures=[],assets=[],
        artifact_reproduction_only=True,no_new_measurement_or_promotion=True,device_action=False,external_audio_transfer=False,audible_automated_playback=False)
    core=resource.getrlimit(resource.RLIMIT_CORE);old_alarm=signal.getsignal(signal.SIGALRM)
    def expired(signum,frame):raise TimeoutError('Original bounded listening artifact phase expired')
    resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]));signal.signal(signal.SIGALRM,expired);signal.alarm(p['bounds']['stage_seconds'] if a.phase=='stage' else p['bounds']['browser_seconds']+5)
    try:
        if a.phase=='stage':stage(report,p,helper)
        else:
            original_state=helper.files_state;helper.ROOT=ROOT;helper.PLAN=PLAN;helper.HERE=HERE;helper.files_state=lambda base=ROOT/'session':original_state(base)
            helper.browser(report,a)
    except BaseException as error:
        report.update(status='failed_artifact_reproduction_or_page',error_type=type(error).__name__,error=str(error));
        if a.phase=='stage' and report.get('owned_root_created'):shutil.rmtree(ROOT);report['failed_owned_root_removed']=not ROOT.exists()
        raise
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,old_alarm);resource.setrlimit(resource.RLIMIT_CORE,core)
        if report.get('scratch'):report['scratch_removed']=not Path(report['scratch']).exists()
        report['old_public_sessions_unchanged']=all(state==helper.files_state(Path(path)) for path,state in before.items());write_json(a.receipt,report)
        need(report['old_public_sessions_unchanged'],'Protected old public session changed')


if __name__=='__main__':main()
