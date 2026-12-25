#!/usr/bin/env python3
"""Private Mac-only vocal preservation adapter; preparation never opens audio.

Only the six predeclared development copies and the existing nine-case grid are
accepted. DSP Lab owns decode/transport/scratch/metrics; the existing plugin host
owns ABI/lifecycle/controls. No install, remote execution or timing is provided.
"""
from pathlib import Path
import argparse
import ast
import hashlib
import importlib.util
import json
import math
import os
import sys

PIN='b4796fbdd031515a6bb59392d12bafedd94d8603'
HERE=Path(__file__).resolve().parent
ROOT=Path('/private/tmp/voxshift-rolling-startup')
MANIFEST=Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/measurements/pitch-guard-inputs/clip-manifest.json')
COMPOSITION=HERE/'composition-definitions25-full.json'
SOURCE_BINDING=HERE/'source-binding25.json'
COMMON=['VOXSHIFT_STUDIO_RENDERER=0','VOXSHIFT_GUIDED_STEREO_RENDERER=0',
        'VOXSHIFT_RUNTIME_PROFILE=3','VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1',
        'VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1']
IDS=tuple(f'splice-{i:02d}' for i in range(1,7))
RATE,BLOCK=44100,128
ORDER=['Link=0','Output','Pitch','Formant','Mode','Drive','Mix','Bypass','Link=requested','read_all']
HARMONICS={'applicable':False,'reason':'Natural source has no independently qualified known-F0 harmonic grid; synthetic harmonic/pitch checks remain separate.'}


def read(path):return json.loads(Path(path).read_text())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def ident(path):
    path=Path(path).resolve(strict=True);return {'path':str(path),'sha256':digest(path)}
def save(path,value):
    from dsp_lab.provenance import write_json
    write_json(path,value)
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result);return result

def package():
    from dsp_lab.provenance import toolchain
    value=toolchain()
    if PIN.startswith('PENDING_') or value.get('source_commit')!=PIN or value.get('editable_install'):
        raise ValueError('Root must fill the immutable published pin before preparation/capture')
    return value

def public_grid():
    # Reuse only the public grid/function and host default literals. No legacy
    # module import, pin check, acquisition fixture or top-level action executes.
    host=ROOT/'comparison/candidate_host.py';vocal=ROOT/'comparison/realtime_vocals.py'
    htree=ast.parse(host.read_text());vtree=ast.parse(vocal.read_text())
    assigned=lambda node,name:isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in node.targets)
    defaults=[n for n in htree.body if assigned(n,'DEFAULTS')]
    parameters=[n for n in htree.body if assigned(n,'PARAMETERS')]
    grid=[n for n in vtree.body if assigned(n,'GRID')]
    functions=[n for n in vtree.body if isinstance(n,ast.FunctionDef) and n.name=='control_cases']
    if not all(len(nodes)==1 for nodes in (defaults,parameters,grid,functions)) or functions[0].decorator_list:
        raise ValueError('Public control recipe changed')
    namespace={'__builtins__':{'dict':dict}}
    exec(compile(ast.Module(body=defaults+parameters+grid+functions,type_ignores=[]),str(vocal),'exec'),namespace)
    cases=namespace['control_cases']()
    if len(cases)!=9 or [(c['controls']['Pitch'],c['controls']['Formant']) for c in cases]!=[(p,f) for p in (-12,0,12) for f in (-12,0,12)]:
        raise ValueError('Existing nine-control grid changed')
    return cases,json.loads(json.dumps(namespace['PARAMETERS'])),{'host':ident(host),'public_grid_source':ident(vocal)}

def selected_clips():
    manifest=read(MANIFEST);by_id={r.get('id'):r for r in manifest['records']}
    result=[]
    for name in IDS:
        row=by_id[name];probe=row.get('local_probe',{})
        if not (row.get('exact_copy_verified') is True and row.get('copy_complete_before_local_header_or_audio_read') is True
                and row.get('audio_content_read_before_copy') is False and row.get('local_sha256')==row.get('source_sha256_after_copy')
                and probe.get('sample_rate')==RATE and probe.get('channels')==2 and probe.get('all_samples_finite') is True and probe.get('frames',0)>0):
            raise ValueError('Development acquisition metadata invalid: '+name)
        path=Path(row['local_path'])
        if not path.is_absolute() or str(path).startswith('/Volumes/') or any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file():
            raise ValueError('Require existing regular local copy: '+name)
        # This records existing acquisition metadata only. No payload/hash/header
        # read occurs here; reserved records are never resolved or selected.
        result.append({'id':name,'local_path':str(path),'source_sha256':row['local_sha256'],
                       'frames':int(probe['frames']),'rate':RATE,'channels':2})
    return result

def build_binding(path):
    from dsp_lab.cpp import get_include
    build=read(path);installed=package()
    if build.get('status')!='built-no-timing' or build.get('composition')!='full' or build.get('dsp_lab')!=installed:
        raise ValueError('Require matching completed full-composition pin25 build')
    if build['definitions_file']!=ident(COMPOSITION) or build['source_binding']!=ident(SOURCE_BINDING):
        raise ValueError('Build composition/source receipt changed')
    selected=read(COMPOSITION);binding=read(SOURCE_BINDING)
    if (not isinstance(selected,dict) or len(selected)!=27 or any(type(value) is not int for value in selected.values())
            or build['definitions']!={'reference':COMMON,'candidate':[f'{key}={value}' for key,value in selected.items()]}):
        raise ValueError('Require exact full27 candidate and COMMON reference definitions')
    if (binding.get('schema')!='voxshift-startup25-bounded-magnitude-source-binding-v1'
            or binding.get('shared_pin')!=PIN or binding.get('dsp_lab')!=installed
            or binding['compositions']['full']['definitions']!=selected
            or binding['compositions']['full'].get('explicit_candidate_only') is not True):
        raise ValueError('Source receipt pin/package/full composition differs')
    shared={p.name:digest(p) for p in (get_include()/'dsp_lab').glob('*.hpp')}
    if len(shared)!=55 or build['shared_headers']!=shared or binding['shared_headers']!=shared:
        raise ValueError('Require exact installed/build/source-receipt shared55 header closure')
    if (set(binding['source_roots'])!={'reference','candidate'} or set(binding['source_files'])!={'reference','candidate'}
            or set(build['projects'])!={'reference','candidate'}):
        raise ValueError('Require exactly reference/candidate source maps')
    libraries={}
    for label in ('reference','candidate'):
        project=Path(build['projects'][label]['path']);source=project/'src'
        expected=binding['source_files'][label]
        original={p.name:digest(p) for p in Path(binding['source_roots'][label]).iterdir() if p.is_file()}
        snapshot={p.name:digest(p) for p in source.iterdir() if p.is_file()}
        if len(expected)!=14 or original!=expected or snapshot!=expected or build['projects'][label]['source_headers']!=expected:
            raise ValueError('Frozen original/build consumer source14 map changed')
        renderer=(source/'VoxShiftRenderer.h').read_text()
        if 'settings.minimumRenderPitchHz = 110.;' not in renderer:
            raise ValueError('Both actual source snapshots must retain confirmed110 policy')
        binaries=[(project/name,sha) for name,sha in build['projects'][label]['binaries'].items() if Path(name).suffix=='.dylib']
        if len(binaries)!=1 or digest(binaries[0][0])!=binaries[0][1]:raise ValueError('Require exact native SDK library')
        libraries[label]=ident(binaries[0][0])
    return build,libraries

def prepare(args):
    if sys.platform!='darwin':raise ValueError('Local Mac-only workflow')
    package();build,libraries=build_binding(args.build)
    cases,parameters,sources=public_grid();quality=module(HERE/'alternative_quality25.py','vocal25_quality_prepare')
    value={'schema':'voxshift-private-vocal25-freeze-v1','status':'prepared-no-audio-access','package':package(),
           'runner':ident(__file__),'build':ident(args.build),'composition_recipe':ident(COMPOSITION),'quality_adapter':ident(HERE/'alternative_quality25.py'),
           'quality_source_bindings':quality.source_binding(),'manifest':ident(MANIFEST),'libraries':libraries,
           'consumer_definitions':build['definitions'],'source_binding':build['source_binding'],
           'public_sources':sources,'cases':cases,'parameters':parameters,'clips':selected_clips(),
           'policy':{'cohort_ids':list(IDS),'case_count':54,'rate':RATE,'block':BLOCK,'preroll_frames':4410,
                     'zero_tail_frames':44100,'final_zero_alignment_to_block':True,'full_source':True,
                     'crop':False,'resample':False,'normalize':False,'fitting':False,'own_replays_per_library':2,
                     'all_reference_contexts_before_any_candidate':True,'harmonics':HARMONICS,'meter_telemetry':False,
                     'recordings_and_private_provenance_remain_local':True},
           'limits':['Unfitted numerical/local/band/quiet-HF preservation, not natural pitch/formant truth or listening.',
                     'Existing native host uses no suspended engine observer; source/macros/build receipts bind the110 policy.',
                     'No per-callback timings or MPC/installed-host/physical latency claim.']}
    out=args.output.resolve();out.mkdir(mode=0o700,parents=True,exist_ok=False)
    save(out/'freeze.json',value)
    print(json.dumps({'status':'prepared-no-audio-access','freeze':str(out/'freeze.json'),'cases':54}))

def verified(path):
    value=read(path)
    if value.get('schema')!='voxshift-private-vocal25-freeze-v1' or value['runner']!=ident(__file__) or value['package']!=package():
        raise ValueError('Frozen runner/package changed')
    for key in ('build','quality_adapter','manifest','composition_recipe','source_binding'):
        if value[key]!=ident(value[key]['path']):raise ValueError('Frozen '+key+' changed')
    build,libraries=build_binding(value['build']['path'])
    if (value['composition_recipe']!=ident(COMPOSITION) or value['source_binding']!=ident(SOURCE_BINDING)
            or value['consumer_definitions']!=build['definitions']):
        raise ValueError('Frozen full composition/source receipt changed')
    cases,parameters,sources=public_grid()
    if libraries!=value['libraries'] or cases!=value['cases'] or parameters!=value['parameters'] or sources!=value['public_sources'] or selected_clips()!=value['clips']:
        raise ValueError('Frozen inputs/controls/sources changed')
    quality=module(HERE/'alternative_quality25.py','vocal25_quality_verify')
    if quality.source_binding()!=value['quality_source_bindings']:raise ValueError('Numeric/spectral policy changed')
    return value

def capture(args):
    out=args.output.absolute();summary=out/'summary.json';scratch=None;output_created=False
    report={'schema':'voxshift-private-vocal25-preservation-v1','status':'initializing',
            'requested_freeze':os.fspath(args.freeze),'private_local':True,'expected_cases':54,
            'cases':[],'calibration_pass':None,'audio_retained':False,'pass':False}
    def run():
        nonlocal scratch
        report['status']='verifying-inputs';save(summary,report)
        import numpy as np
        from dsp_lab.audio import read_stereo
        from dsp_lab.hosts import render_float32
        from dsp_lab.workspace import audio_workspace
        if sys.platform!='darwin':raise ValueError('Local Mac-only workflow')
        freeze=verified(args.freeze)
        report.update(status='calibrating-policy',freeze=ident(args.freeze),limits=freeze['limits'])
        save(summary,report)
        quality_module=module(HERE/'alternative_quality25.py','vocal25_quality_capture')
        q=quality_module.Quality(out/'calibration',RATE,freeze['quality_source_bindings'])
        report.update(status='reference-contexts',calibration_pass=q.calibration['pass'])
        save(summary,report)
        contexts={};decoded={}
        raw_hash=lambda a:hashlib.sha256(np.asarray(a,dtype='<f4').tobytes()).hexdigest()
        def transport(clip):
            path=Path(clip['local_path'])
            if digest(path)!=clip['source_sha256']:raise ValueError('Local development payload changed')
            source=np.asarray(read_stereo(path,sample_rate=RATE),dtype=np.float32)
            if source.shape!=(clip['frames'],2) or not np.isfinite(source).all():raise ValueError('Native-rate stereo decode mismatch')
            key=raw_hash(source)
            if clip['id'] in decoded and decoded[clip['id']]!=key:raise ValueError('Decoded local copy changed')
            decoded[clip['id']]=key
            audio=np.concatenate((np.zeros((4410,2),np.float32),source,np.zeros((44100,2),np.float32)))
            extra=(-len(audio))%BLOCK
            if extra:audio=np.concatenate((audio,np.zeros((extra,2),np.float32)))
            return audio,extra
        def render(label,case,audio,scratch,tag):
            verified(args.freeze)
            config={'plugin':freeze['libraries'][label]['path'],'rate':RATE,'block':BLOCK,'program':0,
                    'controls':case['controls'],'control_order':ORDER,'latency_policy':'native',
                    'telemetry':False,'realtime_observation':False}
            config_path=scratch/(tag+'-config.json');metadata=scratch/(tag+'-host.json');save(config_path,config)
            output=render_float32([sys.executable,freeze['public_sources']['host']['path'],config_path,metadata],audio)
            observed=read(metadata)
            checks={'shape':output.shape==audio.shape,'finite':bool(np.isfinite(output).all()),
                    'rate_block_frames':observed.get('sample_rate')==RATE and observed.get('block_size')==BLOCK and observed.get('frames')==len(audio),
                    'zero_queue':observed.get('reported_latency_samples')==0,'program':observed.get('program')==0,
                    'raw_transport':observed.get('host_latency_compensation') is False and observed.get('normalization')=='none',
                    'binary':observed.get('plugin_sha256')==freeze['libraries'][label]['sha256'],
                    'state_available':observed.get('requested_state_available') is True,'readback':set(observed.get('readback',{}))==set(case['controls'])}
            for name,low,high in freeze['parameters']:
                actual=observed.get('readback',{}).get(name,{}).get('normalized')
                checks['readback']=checks['readback'] and actual is not None and math.isfinite(actual) and abs(actual-(case['controls'][name]-low)/(high-low))<=1e-6
            save(out/(tag+'-host.json'),{'checks':checks,'observation':observed})
            if not all(checks.values()):raise ValueError('Native host contract failed')
            return output,{'output_sha256':raw_hash(output),'normalized_controls':observed['readback'],'checks':checks}
        with audio_workspace() as temporary:
            scratch=Path(temporary)
            # Freeze ALL54 baseline-dependent masks before ANY candidate output.
            for clip in freeze['clips']:
                audio,padding=transport(clip)
                for case in freeze['cases']:
                    key=clip['id']+'--'+case['id'];ref,own=render('reference',case,audio,scratch,key+'-reference')
                    replay,_=render('reference',case,audio,scratch,key+'-reference-replay')
                    if ref.tobytes()!=replay.tobytes():raise ValueError('Reference own replay differs')
                    context={'numeric':q.numeric['context'](audio,ref,RATE),
                             'spectral':q.spectral['reference_context'](audio,ref,RATE,None,HARMONICS),
                             'reference_own':own,'source_float32_sha256':decoded[clip['id']],
                             'full_transport_sha256':raw_hash(audio),'frames':len(audio),'final_zero_padding_frames':padding,
                             'before_candidate_output_access':True}
                    context_path=out/(key+'-reference-context.json');save(context_path,context)
                    contexts[key]={'path':str(context_path),'sha256':digest(context_path)}
                    np.save(scratch/(key+'-reference.npy'),ref,allow_pickle=False)
                    del ref,replay
                del audio
            report['status']='candidate-comparisons';report['reference_contexts']=contexts;save(out/'summary.json',report)
            for clip in freeze['clips']:
                audio,padding=transport(clip)
                for case in freeze['cases']:
                    key=clip['id']+'--'+case['id'];receipt=contexts[key]
                    if digest(receipt['path'])!=receipt['sha256']:raise ValueError('Baseline context changed')
                    context=read(receipt['path']);reference=np.load(scratch/(key+'-reference.npy'),allow_pickle=False)
                    if raw_hash(audio)!=context['full_transport_sha256'] or padding!=context['final_zero_padding_frames']:raise ValueError('Transport changed')
                    candidate,own=render('candidate',case,audio,scratch,key+'-candidate')
                    replay,_=render('candidate',case,audio,scratch,key+'-candidate-replay')
                    exact_own=candidate.tobytes()==replay.tobytes()
                    numeric=q.numeric['numeric_report'](reference,candidate,context['numeric'],RATE,q.policy)
                    spectral=q.spectral['apply_gate'](candidate,RATE,context['spectral'])
                    result={'id':key,'controls':case['controls'],'numeric':numeric,'spectral':spectral,
                            'harmonic_scope':HARMONICS,'reference_context':receipt,'candidate_own':own,
                            'own_replay_exact':exact_own,'complete_cross_output_exact':reference.tobytes()==candidate.tobytes(),
                            'pass':bool(exact_own and numeric['pass'] and spectral['pass'])}
                    result_path=out/(key+'-quality.json');save(result_path,result)
                    report['cases'].append({'id':key,'path':str(result_path),'sha256':digest(result_path),'pass':result['pass']})
                    save(out/'summary.json',report)
                    del reference,candidate,replay
                del audio
        verified(args.freeze)
        report['pass']=len(report['cases'])==54 and all(row['pass'] for row in report['cases'])
        report['status']='passed-preservation' if report['pass'] else 'failed-preservation-retained'
    try:
        out.mkdir(mode=0o700,parents=True,exist_ok=False);output_created=True;os.chmod(out,0o700)
        # Dependency-independent private bootstrap only. Normal reports use DSP Lab.
        initial=out/'.summary-initial.json'
        initial.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');initial.replace(summary)
        run()
    except (Exception,KeyboardInterrupt) as error:
        report.update(failure_stage=report['status'],status='failed-retained' if output_created else 'failed-output-unavailable',
                      **{'pass':False},error_type=type(error).__name__,private_error=str(error))
    finally:
        if output_created:
            if scratch is None:
                report['audio_cleanup']='Audio workspace not entered; no source/output audio scratch created'
            else:
                try:
                    removed=not scratch.exists()
                    if removed:
                        report['audio_cleanup']='DSP Lab audio workspace removed on context exit; transient arrays released on return'
                    else:
                        report.update(status='failed-retained',**{'pass':False},audio_retained=True,
                                      audio_cleanup='DSP Lab scratch path remains; cleanup is not confirmed')
                except OSError as error:
                    report.update(status='failed-retained',**{'pass':False},audio_retained=None,
                                  audio_cleanup='Unable to verify DSP Lab scratch removal',private_cleanup_error=str(error))
            try:
                save(summary,report)
            except Exception as error:
                report.update(status='failed-retained',**{'pass':False},private_report_write_error=str(error),
                              report_write_error_type=type(error).__name__)
                # Retain failure even when DSP Lab itself cannot import/write.
                fallback=out/'.summary-failure.json'
                fallback.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');fallback.replace(summary)
    if not output_created:
        print(json.dumps({'status':'failed-output-unavailable'}));return 1
    print(json.dumps({'status':report['status'],'cases':len(report['cases']),'summary':str(summary)}))
    return 0 if report['pass'] else 1

def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='command',required=True)
    a=commands.add_parser('prepare');a.add_argument('--build',type=Path,default=HERE/'build25-full.json');a.add_argument('--output',type=Path,required=True);a.set_defaults(func=prepare)
    a=commands.add_parser('capture');a.add_argument('--freeze',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.set_defaults(func=capture)
    args=p.parse_args();return args.func(args)
if __name__=='__main__':raise SystemExit(main())
