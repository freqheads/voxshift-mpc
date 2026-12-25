"""Blocked drafting history. Do not execute; final recipes have reviewed manual corrections."""
raise SystemExit("Historical source generator is blocked; use frozen reviewed qualification recipes.")
"""Source-only native/device admission assembly from the frozen28 validator."""
from pathlib import Path
import ast,re
OUT=Path('/private/tmp/voxshift-twosum29-qualification')
old=Path('/private/tmp/voxshift-finite-render28/studies/finite-only/admit_render_fft28.py').read_text()
nodes={n.name:n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef)}
def version(s):
 s=s.replace('voxshift-render-fft28','voxshift-twosum29').replace('compare_render_fft28.py','compare_twosum29.py').replace('compare_render_fft28','compare_twosum29')
 s=re.sub(r'(?<!\d)28(?!\d)','29',s)
 return s.replace('candidate_render_plan','candidate_backend')
process=version(ast.get_source_segment(old,nodes['process']))
callbacks=ast.get_source_segment(old,nodes['callbacks'])
admit=version(ast.get_source_segment(old,nodes['result_admission']))
HEADER='''"""TwoSum29 fixed source-bound SDK/qualification stages; future root execution.
Existing DSP Lab run_case owns process/scratch; existing source-bound callbacks
own output/quality/timing. Completed native guard/Studio scopes are reused.
"""
from pathlib import Path
import argparse,json,math,sys,time
from dsp_lab.provenance import sha256,write_json
from dsp_lab.workspace import run_case
from twosum29_policy import PIN,OUT,STUDY,MANIFEST,bound,owners,ident,match,arm_authorization
RATE,BLOCK,WARMUP,ITERATIONS,PAIRS=44100,128,242,2048,6
FRAMES=(WARMUP+ITERATIONS)*BLOCK
DEADLINE=BLOCK/RATE
READY=OUT/'execution-binding29.json'

def readiness(args):
    b,package=bound()
    from alternative_quality29 import source_binding
    if source_binding()!=b['quality_source_bindings']:raise ValueError('Frozen named public quality functions/policy changed')
    if READY.exists():raise FileExistsError(READY)
    write_json(READY,{'schema':'voxshift-twosum29-execution-binding-v1','study':STUDY,'dsp_lab':package,'source_manifest':ident(MANIFEST),'source_binding':ident(OUT/'source-binding29.json'),'owner_scopes':owners(b),'built_or_measured_by_qualification':False})
    print(READY)

def ready():
    b,package=bound();row=json.loads(READY.read_text())
    if row.get('schema')!='voxshift-twosum29-execution-binding-v1' or row.get('study')!=STUDY or row.get('dsp_lab')!=package or row.get('source_manifest')!=ident(MANIFEST) or row.get('source_binding')!=ident(OUT/'source-binding29.json') or row.get('owner_scopes')!=owners(b):raise ValueError('Frozen exact-source/pin/owner readiness required')
    return b

def stage(args):
    ready();name=args.stage
    receipt=OUT/('process-'+name+'29.json');log=OUT/('process-'+name+'29.log')
    if receipt.exists() or log.exists():raise FileExistsError('Fresh named stage output required; no overwrite/retry')
    scripts={'guards':'reuse_guard_default29.py','build':'build_twosum29.py','functional':'source_functional29.py','probe-build':'build_telemetry_probe29.py','arm-witness-build':'build_arm_witness29.py'}
    files={'guards':'reused-owner-scopes29.json','build':'build29-full.json','functional':'source-functional29-full.json','probe-build':'probe-build29.json','arm-witness-build':'arm-witness-build29.json'}
    if name in scripts:
        command=[sys.executable,str(OUT/scripts[name])];artifact=OUT/files[name]
    elif name=='arm-witness':
        functional_admission()
        if not args.root_authorization:raise ValueError('Root ARM authorization required')
        arm_authorization(ident(args.root_authorization))
        command=[sys.executable,str(OUT/'run_arm_witness29.py'),'--root-authorization',str(args.root_authorization.resolve(strict=True))];artifact=OUT/'arm-witness29.json'
    else:
        functional_admission()
        if not args.plan or not args.output or not args.quiet_window:raise ValueError('Exact plan/fresh output/root-owned window name required')
        target='native' if name=='native-preflights' else 'device'
        if target=='device':
            if not args.root_authorization:raise ValueError('Root ARM authorization required')
            arm_authorization(ident(args.root_authorization))
        if args.output.exists():raise FileExistsError(args.output)
        command=[sys.executable,str(OUT/'compare_twosum29.py'),'run','--plan',str(args.plan.resolve(strict=True)),'--target',target,'--quiet-window',args.quiet_window,'--output',str(args.output.resolve())]
        if target=='native':command+=['--preflights-only']
        artifact=args.output.resolve()/'summary.json'
    if artifact.exists():raise FileExistsError(artifact)
    row={'schema':'voxshift-twosum29-process-exit-v1','study':STUDY,'stage':name,'execution_binding':ident(READY),'argv':command,'started_unix':time.time(),'returncode':None,'artifact':None,'evidence_files':{},'log':None}
    write_json(receipt,row)
    try:
        with log.open('w') as stream:result=run_case(command,stdout=stream,stderr=stream)
        row['returncode']=result.returncode
    except BaseException as error:row['error']=repr(error);raise
    finally:
        row['ended_unix']=time.time()
        if log.is_file():row['log']=ident(log)
        if artifact.is_file():
            row['artifact']=ident(artifact)
            if name in ('native-preflights','device'):row['evidence_files']={str(p.relative_to(artifact.parent)):sha256(p) for p in sorted(artifact.parent.rglob('*.json')) if p.is_file()}
        write_json(receipt,row)
    print(receipt)
    if row['returncode']!=0:raise SystemExit(row['returncode'] if row['returncode']>0 else 1)

def functional_admission():
    b,package=bound();records={name:process(name) for name in ('guards','build','functional','probe-build')}
    guards=json.loads(Path(records['guards']['artifact']['path']).read_text())
    if guards.get('passed') is not True or guards['source_binding']!=ident(OUT/'source-binding29.json'):raise ValueError('Actual reused completed owner admission required')
    build=json.loads(Path(records['build']['artifact']['path']).read_text())
    if build.get('schema')!='voxshift-twosum29-gated-build-v1' or build.get('status')!='built-no-timing' or build['dsp_lab']!=package or build['source_binding']!=ident(OUT/'source-binding29.json') or build['candidate_backend']!=b['candidate_backend']:raise ValueError('Actual source-bound29 SDK pair required')
    for role,entry in build['projects'].items():
        if entry['returncode']!=0 or entry['source_headers']!=b['source_files'][role]:raise ValueError('Actual built14/source status changed')
        for relative,digest in entry['binaries'].items():
            if sha256(Path(entry['path'])/relative)!=digest:raise ValueError('Built target library changed')
    functional=json.loads(Path(records['functional']['artifact']['path']).read_text())
    if functional.get('schema')!='voxshift-twosum29-routing-functional-v1' or functional.get('passed') is not True or functional['build_receipt']!=records['build']['artifact'] or functional['supplemental_actual_member_witness_reused']!=owners(b):raise ValueError('Unchanged routing + exact-source reused native member witness required')
    if len(functional['comparison']['variants'])!=2 or not all(v['functional']['passed'] for v in functional['comparison']['variants']):raise ValueError('Original routing fixture failed')
    probe=json.loads(Path(records['probe-build']['artifact']['path']).read_text())
    if probe['dsp_lab']!=package or probe['source_sha256']!=sha256(OUT/'alternative_telemetry_probe.cpp'):raise ValueError('Exact generic telemetry source/pin required')
    for target in ('native','arm64'):
        if probe['builds'][target]['returncode']!=0:raise ValueError('Actual target probe compile failed')
        match(probe['builds'][target])
    return build

'''
MAIN='''\ndef main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('readiness');s.set_defaults(func=readiness)
    s=sub.add_parser('stage');s.add_argument('--stage',choices=('guards','build','functional','probe-build','arm-witness-build','arm-witness','native-preflights','device'),required=True);s.add_argument('--plan',type=Path);s.add_argument('--output',type=Path);s.add_argument('--quiet-window');s.add_argument('--root-authorization',type=Path);s.set_defaults(func=stage)
    s=sub.add_parser('admit');s.add_argument('--target',choices=('native','device'),required=True);s.add_argument('--output',type=Path,required=True);s.set_defaults(func=result_admission)
    args=p.parse_args();args.func(args)
if __name__=='__main__':main()
'''
(OUT/'admit_twosum29.py').write_text(HEADER+process+'\n\n'+callbacks+'\n\n'+admit+'\n'+MAIN)
for p in OUT.glob('*.py'):ast.parse(p.read_text(),filename=str(p))
print('TwoSum29 fixed stage/native/device validator source parsed only; no execution')
