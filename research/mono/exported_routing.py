"""VoxShift exported-format channel routing checks using DSP Lab's host.

The caller releases each renderer only after its actual VST3 build/CTest and
signature checks. This test observes accepted mono/stereo buffers and fixed
routing identities; Pedalboard exposes no advertised-bus-count API. It does
not fit/compensate latency, compare reference sound, install or open a device.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
HOST_SITE=ROOT/'.venv/lib/python3.13/site-packages'
sys.path.append(str(HOST_SITE))

import numpy as np
from dsp_lab.hosts import load_plugin
from dsp_lab.metrics import rms
from dsp_lab.provenance import bundle_hashes,sha256,toolchain,write_json
from dsp_lab.signals import stereo,time_axis,tone
from dsp_lab.workspace import audio_workspace,run_case

OUT=ROOT/'evidence/mono/exported-routing01'
PLAN=OUT/'plan.json'
FORMAT_RESULT=ROOT/'evidence/mono/formats-run03/result.json'
BUNDLES=ROOT/'measurements/builds/mono-layout/formats-run03'
HOST_PROVENANCE=ROOT/'evidence/mono/reference-routing01/host-provenance.json'
TOOLS='3160e600016fb92effabd4c3dd222598dac817c8'
RATE,BLOCK,FRAMES=44100,128,132300
HOST_KEYS=('output_db','pitch_st','formant_st','link','mode','drive','mix','bypass')
IDS=('output','pitch','formant','link','mode','drive','mix','bypass')
LOW=(-24.,-12.,-12.,0.,0.,0.,0.,0.)
HIGH=(12.,12.,12.,1.,2.,100.,100.,1.)
CONTROLS={
    'shift_wet100':(0.,-12.,-3.,0.,0.,0.,100.,0.),
    'shift_Mix0':(0.,-12.,-3.,0.,0.,0.,0.,0.),
    'shift_Bypass':(0.,-12.,-3.,0.,0.,0.,100.,1.),
}
FIXTURES=('mono','equal','left_only','right_only','antiphase','unequal','different_tones')


def need(value,message):
    if not value:raise ValueError(message)


def identity(path):
    path=Path(path).resolve();return dict(path=str(path),sha256=sha256(path),bytes=path.stat().st_size)


def digest(audio):
    return hashlib.sha256(np.ascontiguousarray(audio,dtype='<f4').tobytes()).hexdigest()


def fixtures():
    t=time_axis(RATE,FRAMES)
    x=np.ascontiguousarray(tone(t,220.,.15)+tone(t,440.,.05)+tone(t,660.,.025),dtype=np.float32)
    y=np.ascontiguousarray(tone(t,330.,.11)+tone(t,660.,.025),dtype=np.float32)
    x[:RATE//4]=0.;x[2*RATE:]=0.;y[:RATE//4]=0.;y[2*RATE:]=0.
    zero=np.zeros(FRAMES,np.float32)
    return dict(mono=x[:,None],equal=stereo(x,x),left_only=stereo(x,zero),right_only=stereo(zero,x),
        antiphase=stereo(x,-x),unequal=stereo(x,.25*x),different_tones=stereo(x,y))


def normalized(physical):
    return {key:float(np.float32((value-low)/(high-low)))
        for key,value,low,high in zip(HOST_KEYS,physical,LOW,HIGH)}


def prepare(args):
    need(not OUT.exists(),'Fresh exported-routing evidence root required')
    need(toolchain()['source_commit']==TOOLS,'Tools316 required ahead of optional host site')
    previous=json.loads(HOST_PROVENANCE.read_text())
    files=[item for item in previous['files'] if Path(item['path']).is_relative_to(HOST_SITE)
        or '/dsp_lab/hosts.py' in item['path']]
    for item in files:need(identity(item['path'])==item,'Existing host dependency changed')
    data=fixtures()
    renderers=[args.renderer]if args.renderer else['studio','rolling','guided']
    p=dict(schema='voxshift-exported-mono-routing-plan-v1',status='prepared_no_plugin_loaded',
        recipe=identity(__file__),tools=toolchain(),host_site=str(HOST_SITE),host_provenance=identity(HOST_PROVENANCE),
        host_files=files,pedalboard_version=importlib.metadata.version('pedalboard'),
        renderers=renderers,format_result=str(FORMAT_RESULT),bundles=str(BUNDLES),
        release='Root must release each renderer after actual bundle/CTest/codesign succeeds',
        rate=RATE,block=BLOCK,frames=FRAMES,fixtures={name:dict(shape=list(value.shape),sha256=digest(value))for name,value in data.items()},
        controls={name:dict(physical=list(values),normalized=normalized(values))for name,values in CONTROLS.items()},
        host_parameter_mapping=dict(zip(IDS,HOST_KEYS)),captures_per_renderer=21,total_captures=21*len(renderers),
        assertions=['Actual mono input returns one channel; actual stereo input returns two',
            'All complete raw outputs finite and nonzero on intentionally active sides',
            'No stereo-to-mono sum: antiphase wet output remains nonzero; unequal/different inputs remain distinct',
            'Wet silent-side leakage <=1e-7; dry/bypass silent-side leakage <=1e-7',
            'Mix0/Bypass antiphase sum and unequal quarter-scaling residual <=1e-6',
            'Mono/equal wet output differs from corresponding Mix0 output; no bypassed-effect false pass',
            'Exact accepted normalized Float readbacks before/after raw reset=False rendering'],
        timing='Fresh plugin per case, one complete raw host call at128 frames/reset=False; preserve leading/tail frames. Record reported latency only; no compensation, trim or fitted timing.',
        limits='Accepted buffer shapes are observed, not advertised VST3 bus metadata. Actual one-lane selection is tested separately in compiled AdapterTests. No sonic parity, output-frequency, callback, hardware or CPU claim.',
        bounds=dict(renderer_child_seconds=180),audio_retained=False,no_private_audio=True,no_device=True,no_install=True)
    OUT.mkdir(parents=True);write_json(PLAN,p);print(json.dumps(identity(PLAN)))


def admission(p,renderer):
    need(renderer in p['renderers'],'One declared renderer required')
    need(identity(__file__)==p['recipe'] and toolchain()==p['tools'],'Frozen recipe/tools changed')
    for item in p['host_files']:need(identity(item['path'])==item,'Bound host dependency changed')
    result_path=Path(p['format_result']);result=json.loads(result_path.read_text())
    build=next(item for item in result['builds'] if item['id']==renderer)
    need(build['status']=='built_tested_uninstalled','Renderer build/CTest not qualified')
    for suffix in ('build','ctest','codesign'):
        command=next(item for item in result['commands'] if item['id']==renderer+'-'+suffix)
        need(command['returncode']==0,'Actual renderer '+suffix+' failed')
    entry=next(item for item in result['bundles'] if item['renderer']==renderer)
    bundle=Path(p['bundles'])/renderer/'VoxShift.vst3'
    need(Path(entry['path'])==bundle and bundle_hashes(bundle)==entry['files'],'Qualified exported bundle changed')
    return bundle,dict(format_result=identity(result_path),build=build,bundle=entry)


def capture(args):
    p=json.loads(PLAN.read_text());need(sha256(PLAN)==args.reviewed_plan_sha,'Exact root-reviewed routing plan required')
    bundle,qualified=admission(p,args.renderer)
    output=OUT/args.renderer;need(output.is_dir(),'Parent-owned renderer evidence required')
    report=dict(schema='voxshift-exported-mono-routing-result-v1',status='started',plan=identity(PLAN),renderer=args.renderer,
        qualified=qualified,tools=toolchain(),pedalboard=p['pedalboard_version'],cases=[],checks=[],failures=[],
        reported_latency_policy='Recorded metadata only, not a measured/compensated output delay',
        no_audio_saved=True,no_fitting=True,private_audio=False,device_action=False,installed=False,CPU_timing=False)
    save=lambda:write_json(output/'result.json',report)
    def check(ok,label,**context):
        row=dict(passed=bool(ok),label=label,**context);report['checks'].append(row)
        if not ok:report['failures'].append(row)
    started=time.monotonic();save()
    try:
        data=fixtures()
        for name,source in data.items():need(digest(source)==p['fixtures'][name]['sha256'],'Fixed synthetic input changed')
        results={}
        for control,settings in p['controls'].items():
            for fixture in FIXTURES:
                source=np.ascontiguousarray(data[fixture],dtype=np.float32)
                report['active_case']=dict(control=control,fixture=fixture,input_shape=list(source.shape),
                    input_sha256=digest(source),status='loading_before_capture')
                save();plugin=load_plugin(bundle)
                try:
                    need(plugin.name=='VoxShift','Wrong exported plugin loaded')
                    params=plugin.parameters;need(set(HOST_KEYS)<=set(params),'Required VoxShift host control missing')
                    if 'program' in params:params['program'].raw_value=0.
                    params['link'].raw_value=0.
                    if 'live' in params:params['live'].raw_value=0.
                    for key in HOST_KEYS:
                        if key!='link':params[key].raw_value=settings['normalized'][key]
                    params['link'].raw_value=settings['normalized']['link']
                    before={key:float(params[key].raw_value)for key in HOST_KEYS}
                    need(before==settings['normalized'],'Exact normalized Float setup rejected')
                    labels={key:str(params[key].string_value)for key in HOST_KEYS}
                    rendered=np.asarray(plugin(np.ascontiguousarray(source.T),RATE,buffer_size=BLOCK,reset=False))
                    raw_shape=list(rendered.shape)
                    if rendered.ndim==1:rendered=rendered[None,:]
                    rendered=np.ascontiguousarray(rendered.T,dtype=np.float32)
                    after={key:float(plugin.parameters[key].raw_value)for key in HOST_KEYS}
                    row=dict(control=control,fixture=fixture,input_shape=list(source.shape),raw_host_output_shape=raw_shape,
                        output_shape=list(rendered.shape),input_sha256=digest(source),output_sha256=digest(rendered),
                        normalized_before=before,normalized_after=after,display_values=labels,
                        host_parameter_keys=sorted(params),live_exposed='live'in params,
                        reported_latency_samples=int(plugin.reported_latency_samples),finite=bool(np.isfinite(rendered).all()),
                        peak=[float(np.max(np.abs(rendered[:,ch])))for ch in range(rendered.shape[1])],
                        rms=[float(rms(rendered[:,ch],dtype=np.float64))for ch in range(rendered.shape[1])])
                    report['cases'].append(row)
                    check(rendered.shape==source.shape and row['finite'],'shape/finite actual exported output',control=control,fixture=fixture)
                    check(before==after,'accepted Float controls preserved',control=control,fixture=fixture)
                    need(rendered.shape==source.shape and row['finite'],'Complete actual output shape/finite failure')
                    active=[1]if fixture=='right_only'else[0]if fixture=='left_only'else range(source.shape[1])
                    check(all(row['rms'][ch]>1.e-6 for ch in active),'active channel remains nonzero',control=control,fixture=fixture)
                    if fixture in ('left_only','right_only'):
                        silent=1 if fixture=='left_only'else 0
                        check(row['peak'][silent]<=1.e-7,'silent-side routing isolation',control=control,fixture=fixture)
                    if fixture in ('unequal','different_tones'):
                        check(not np.array_equal(rendered[:,0],rendered[:,1]),'stereo input information preserved',control=control,fixture=fixture)
                    if fixture=='antiphase':
                        check(min(row['rms'])>1.e-5,'antiphase does not cancel to mono sum',control=control)
                    if control!='shift_wet100' and fixture in ('antiphase','unequal'):
                        residual=rendered[:,0]+rendered[:,1]if fixture=='antiphase'else rendered[:,1]-.25*rendered[:,0]
                        row['dry_routing_residual_peak']=float(np.max(np.abs(residual)))
                        check(row['dry_routing_residual_peak']<=1.e-6,'dry/bypass fixed channel relationship',control=control,fixture=fixture)
                    results[(control,fixture)]=rendered
                    report['active_case']=None
                    save();print(json.dumps(dict(renderer=args.renderer,control=control,fixture=fixture,channels=rendered.shape[1])),flush=True)
                finally:params=None;plugin=None
        for fixture in ('mono','equal'):
            check(not np.array_equal(results[('shift_wet100',fixture)],results[('shift_Mix0',fixture)]),
                'shifted wet path is active',fixture=fixture)
        need(len(report['cases'])==21,'Fixed21-case renderer cohort incomplete')
        need(bundle_hashes(bundle)==qualified['bundle']['files'],'Exported bundle changed during captures')
        report.update(status='complete_all_fixed_routing_cases',passed=not report['failures'],captures_completed=21)
    except BaseException as error:
        report.update(status='failed_or_incomplete',passed=False,error_type=type(error).__name__,error=str(error));raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started;save()


def run(args):
    p=json.loads(PLAN.read_text());need(sha256(PLAN)==args.reviewed_plan_sha,'Exact root-reviewed routing plan required')
    admission(p,args.renderer)
    output=OUT/args.renderer;need(not output.exists(),'Fresh renderer evidence required; no overwrite/retry')
    output.mkdir();work=None;child=None;started=time.monotonic()
    report=dict(schema='voxshift-exported-routing-child-execution-v1',renderer=args.renderer,plan=identity(PLAN),status='started')
    try:
        with audio_workspace()as work:
            report['owned_workspace']=str(work)
            argv=[sys.executable,'-I','-B',str(Path(__file__).resolve()),'capture','--renderer',args.renderer,
                '--reviewed-plan-sha',args.reviewed_plan_sha,'--output-root',str(OUT)]
            report['argv']=argv;write_json(output/'execution.json',report)
            child=run_case(argv,capture_output=True,text=True,timeout=180)
            (output/'stdout.txt').write_text(child.stdout);(output/'stderr.txt').write_text(child.stderr)
            report['returncode']=child.returncode;child.check_returncode()
            final=json.loads((output/'result.json').read_text());need(final['passed'],'Fixed routing assertions failed')
            report['status']='renderer_routing_passed'
    except BaseException as error:
        report.update(status='failed_or_incomplete',error_type=type(error).__name__,error=str(error));raise
    finally:
        report.update(elapsed_seconds=time.monotonic()-started,owned_workspace_removed=work is not None and not work.exists())
        write_json(output/'execution.json',report)
    print(json.dumps(dict(renderer=args.renderer,status=report['status'],result=str(output/'result.json'))))


def main():
    global OUT,PLAN,FORMAT_RESULT,BUNDLES
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('phase',choices=('prepare','run','capture'))
    parser.add_argument('--renderer',choices=('studio','rolling','guided'));parser.add_argument('--reviewed-plan-sha')
    parser.add_argument('--output-root',type=Path,default=OUT)
    parser.add_argument('--format-result',type=Path,default=FORMAT_RESULT,
        help='Prepare only: qualification receipt for the declared exported bundles')
    parser.add_argument('--bundles',type=Path,default=BUNDLES,
        help='Prepare only: uninstalled bundle root containing renderer/VoxShift.vst3')
    args=parser.parse_args();need(sys.flags.isolated and sys.dont_write_bytecode,'Use-I-B')
    OUT=args.output_root.resolve();PLAN=OUT/'plan.json'
    FORMAT_RESULT=args.format_result.resolve();BUNDLES=args.bundles.resolve()
    need(OUT.is_relative_to(ROOT/'evidence/mono')and FORMAT_RESULT.is_relative_to(ROOT/'evidence/mono'),
        'Consumer evidence/qualification paths must stay under evidence/mono')
    need(BUNDLES.is_relative_to(ROOT/'measurements/builds'),'Use an uninstalled measured bundle root')
    if args.phase=='prepare':prepare(args)
    elif args.phase=='run':run(args)
    else:capture(args)


if __name__=='__main__':main()
