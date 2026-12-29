"""Source-first, reference-only eight-case capture composition.

The shared capture-effect CLI owns each fresh host, controls, audio I/O and
prepared latency report. Existing native47 owns original decoding. Root owns
the single outer run_case(timeout=240, capture_output=True) receipt. No SDK
candidate, automatic offset, new host wrapper or device entry point exists.
"""
from pathlib import Path
from importlib import metadata
import argparse
import json
import math
import os
import resource
import shutil
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.metrics import rms
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.signals import time_axis, tone, stereo
from dsp_lab.waveform import stats
from dsp_lab.workspace import audio_workspace, run_case

HERE=Path(__file__).resolve().parent
DROP=HERE.parent
REPO=DROP.parents[2]
OWN=REPO/'evidence/blocked-pitch/dropout42'
SEED=HERE/'PROSPECTIVE_PLAN.json'
SEED_SHA='c61f0cf7fd3fe82b0474db302a7f2419408cb31b2259534b456ea9cc4296e520'
NATIVE=DROP/'parabolic47-native01/native47.py'
NATIVE_SHA='73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'
HOST_PYTHON=Path('/private/tmp/voxshift-interleave30-published-env/bin/python')
HOST_SITE=HOST_PYTHON.parent.parent/'lib/python3.13/site-packages'
HOST_PIN='8a2b8359943843c3a99485769f4d340724faedc1'
ORDER=('formantlink','bypass','shiftmode','pitch_semitones','formant_semitones','drive','mix')
RATE,BLOCK=44100,128
TRIM=0.707945704460144
THRESHOLD=1.e-6
PRIVATE=Path('/private/tmp/voxshift-reference48-active01')


def bindings():
    if sha256(SEED)!=SEED_SHA or sha256(NATIVE)!=NATIVE_SHA:
        raise ValueError('Frozen reference source plan/native47 decoder required')
    import importlib.util
    spec=importlib.util.spec_from_file_location('reference48_frozen_native47',NATIVE)
    native=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=native
    spec.loader.exec_module(native)
    g,_,_=native.helpers()
    old=g.old
    old.require(not PRIVATE.exists(),'Active reference cache must be fresh; prepare does not create it')
    tools=old.tools()  # Existing isolated a788 coordinator; no host imported.
    seed=json.loads(SEED.read_text())
    for bound in seed['existing_consumer_adapters']:
        old.require(native.identity(bound['path'])==bound,'Reference mapping source changed')
    for key in ('source_binding_plan','native47_scalar_result_identity','clip_acquisition_manifest'):
        old.require(native.identity(seed[key]['path'])==seed[key],'Frozen source/result binding changed')
    listening=json.loads(Path(seed['source_binding_plan']['path']).read_text())
    native_plan=json.loads(Path(listening['native_plan']['path']).read_text())
    for bound in native_plan['helpers']:
        old.require(native.identity(bound['path'])==bound,'Frozen native47 helper changed')
    fixtures=listening['fixtures']
    old.require([f['id'] for f in fixtures]==['splice-04','splice-06'] and
        all(f['source_kind']=='development-original' and f['native_rate']==RATE for f in fixtures),
        'Only full original native44100 Splice04/06 permitted')
    # Import the maintained mapping; do not invoke its old reference_worker.
    before=list(sys.path)
    try:
        sys.path.insert(0,str(REPO/'comparison'))
        mapping=native.load(REPO/'comparison/run.py','reference48_existing_physical_map')
    finally:
        sys.path[:]=before
    maps={}
    for drive in (0,15):
        physical=dict(Output=0,Pitch=-12,Formant=-3,Link=0,Mode=0,Drive=drive,Mix=100,Bypass=0)
        mapped=mapping.reference_controls(physical)
        maps[drive]={name:mapped[name] for name in ORDER}
        expected=next(r['reference_controls'] for r in seed['reference_settings']
                      if r['voxshift_physical_drive_percent']==drive)
        old.require(maps[drive]==expected,'Maintained physical reference map differs')
    original_records=g.splice.records()
    for fixture in fixtures:
        old.require(g.splice.source_binding(original_records[fixture['id']])==
            {k:fixture[k] for k in ('id','sha256','bytes','frames')},'Original source bytes changed')
    host_dist=metadata.PathDistribution(HOST_SITE/'freqheads_dsp_lab-1.2.0.dev30.dist-info')
    direct=json.loads(host_dist.read_text('direct_url.json'))
    pedal_dist=metadata.PathDistribution(HOST_SITE/'pedalboard-0.9.26.dist-info')
    old.require(direct['vcs_info']['commit_id']==HOST_PIN and
        direct['vcs_info']['requested_revision']==HOST_PIN and not direct.get('dir_info',{}).get('editable')
        and pedal_dist.version=='0.9.26','Unmodified qualified host environment required')
    host_files=[HOST_PYTHON,HOST_SITE/'pedalboard_native.cpython-313-darwin.so',
        HOST_SITE/'freqheads_dsp_lab-1.2.0.dev30.dist-info/direct_url.json',
        HOST_SITE/'pedalboard-0.9.26.dist-info/METADATA',
        HOST_SITE/'pedalboard-0.9.26.dist-info/RECORD',
        HOST_SITE/'pedalboard/__init__.py',HOST_SITE/'pedalboard/_pedalboard.py']
    for name,expected in seed['selected_existing_host_environment']['shared_source_sha256'].items():
        old.require(sha256(HOST_SITE/'dsp_lab'/name)==expected,'Qualified8a2 shared source changed')
    host_files += [HOST_SITE/'dsp_lab'/name for name in
                   ('__init__.py','__main__.py','cli.py','capture.py','hosts.py','audio.py','provenance.py','workspace.py')]
    coordinator_files=[Path(sys.modules[fn.__module__].__file__) for fn in
                       (read_float32_stereo,rms,bundle_hashes,time_axis,stats,run_case)]
    fixed_files=[SEED,NATIVE,Path(listening['native_plan']['path']),
        Path(seed['source_binding_plan']['path']),Path(seed['clip_acquisition_manifest']['path']),
        REPO/'comparison/run.py',REPO/'comparison/candidate_host.py',REPO/'comparison/probe_recipes.py']
    fixed_files += [Path(h['path']) for h in native_plan['helpers']]
    environment=dict(coordinator=tools,coordinator_python=native.identity(sys.executable),
        coordinator_shared_sources=[native.identity(p) for p in sorted(set(coordinator_files))],
        coordinator_versions={name:metadata.version(name) for name in ('numpy','scipy')},
        host_python=str(HOST_PYTHON),host_pin=HOST_PIN,pedalboard='0.9.26',host_direct_url=direct,
        host_files=[native.identity(p) for p in host_files])
    plugin=Path(seed['reference_plugin']['bundle'])
    plugin_files=bundle_hashes(plugin)  # Opaque provenance hashes, no binary inspection.
    old.require(plugin_files['Contents/Info.plist']==seed['reference_plugin']['Info_plist']['sha256'],
        'Installed reference metadata identity changed')
    return native,g,seed,fixtures,maps,environment,[native.identity(p) for p in sorted(set(fixed_files))],plugin_files


def calibration():
    # Exact phase0 at body start; Float64 sums, one final stereo Float32 pack.
    left=np.zeros(3*RATE,dtype=np.float64)
    right=np.zeros_like(left)
    left[11025]=.125;right[11025]=.0625
    t=time_axis(RATE,RATE)
    body=np.zeros(RATE,dtype=np.float64)
    amplitude=.1*math.sqrt(2./20.)
    for harmonic in range(1,21):
        body += tone(t,220.*harmonic,amplitude)
    left[33075:77175]=body;right[33075:77175]=body
    packed=stereo(left,right)
    return np.pad(packed,((0,(-len(packed))%BLOCK),(0,0)))


def prepare(args):
    native,g,seed,fixtures,maps,environment,sources,plugin_files=bindings()
    old=g.old
    old.require(np.float32(TRIM).tobytes().hex()=='ee3b353f','Literal accepted SDK Float gain differs')
    cases=[dict(row,input_id='calibration') for row in seed['calibration_captures']]
    for fixture in fixtures:
        for drive in (0,15):
            cases.append(dict(id=fixture['id']+'/drive'+str(drive),input_id=fixture['id'],controls=maps[drive]))
    old.require([c['id'] for c in cases]==seed['prospective_order'],'Exact8 serial case order required')
    for case in cases:
        case['controls']={name:case['controls'][name] for name in ORDER}
    probe=calibration()  # Pure synthetic input hash only; no media decode/load/render.
    out=old.output(args.output)
    plan=dict(schema='voxshift-reference48-executable-source-plan-v1',status='source_prepared_not_executed',
        recipe=native.identity(__file__),sources=sources,environment=environment,
        reference=dict(plugin=seed['reference_plugin'],full_bundle_sha256=plugin_files),
        fixtures=fixtures,cases=cases,sample_rate=RATE,block_frames=BLOCK,
        calibration=dict(frames=132352,body_frames=132300,framing_zeros=52,
            impulse_sample=11025,impulse_left=.125,impulse_right=.0625,
            harmonic_body_support=[33075,77175],fundamental_hz=220.,equal_harmonics=20,
            per_line_amplitude_expression='0.1 * math.sqrt(2.0 / 20.0)',phase_cycles_at_body_start=0.,
            generator='shared time_axis/tone/stereo; Float64 ascending harmonic1..20 sums; Float32 pack once',
            decoded_f32_sha256=g.old.decoded_hash(probe)),
        original_input_policy=dict(leading_zeros=0,chronological_tail_zeros=44100,
            final_framing='(-original_frames-44100)%128 zeros; no resample/crop/normalize/warmup',
            source_decode='Exact native47.source_audio(fixture,g) development-original path; warningcount1 and decodedFloat32 hash guard',
            freeze_before_any_host='All3 prepared WAV/PCM hashes, body/native47-prefix/suffix hashes, controls JSON and full bundle/environment/source identities'),
        capture=dict(shared_cli='qualified-python -I -B -m dsp_lab capture-effect',
            sample_rate=RATE,block=BLOCK,no_reset=True,parameter_atol=1.e-6,
            fresh_instance_and_process_per_case=True,control_order=list(ORDER),
            accepted_readback='Shared apply_controls sets all7 controls then validates physical readbacks before processing; no output-trim parameter',
            output_roundtrip='Shared Float32 reader; exact shape/finite/WAV hash and decodedPCM hash after write',
            bounds=dict(expected_cases=8,serial=True,child_timeout_seconds=20,outer_timeout_seconds=240,
                core_soft_limit=0,no_retries=True,no_implicit_extension=True),
            outer_receipt='Root invokes complete execute with shared run_case(timeout=240,capture_output=True,text=True); child stderr is inherited into root outer receipt',
            failure='Stop new launches on first load/license/readback/shape/nonfinite/hash/timeout failure; retain scalar/manifest/stdout failure evidence then clean only owned scratch'),
        views=dict(primary='raw reference output, trim0, offset0, complete support',
            fixed_trim=dict(value=TRIM,Float32_bits_le='ee3b353f',expression='np.multiply(raw,np.float32(TRIM),dtype=np.float32)',
                fitted=False,nominal_output_db=-3,does_not_model_sdk_gain_startup=True)),
        impulse_observation=dict(raw_only=True,support=[11025,30870],half_open=True,absolute_threshold=THRESHOLD,
            onset='First abs(sample)>=1e-6 inside support, conclusive only if preimpulse[0,11025) peak is strictly below1e-6; otherwise ambiguous/inconclusive, no retune/subtract',
            peak='Per-channel first argmax abs in support; allzero support gives peak sample/delayNone; descriptive only',
            reported_latency='Manifest actual prepared44100/128 value; no2226 or2225 expectation/assertion; no automatic compensation'),
        metrics=dict(shared='dsp_lab.waveform.stats + rms(dtype=float64), complete raw and fixed-trim views separately',
            endpoint_frames=4410,tail_censored_if_endpoint_abs_peak_at_least=THRESHOLD,
            initial_silence_noise_context='Each matching calibration control raw[0,11025), recorded without noise subtraction',
            candidate_pairing=False,automatic_offset=False,voice_pair_metrics=False,
            future_pair_gate='Separately source-bound SDK must process this exact full extended input and reproduce old transport prefix; no existing no-tail47 output qualifies'),
        retention=dict(media='Owned shared audio_workspace on this Mac, outside Git; calibration WAVs and inputs removed on success/failure',
            private_root=str(PRIVATE),private_root_mode='0700',raw_voice_captures=4,
            private_files=['splice-04-drive0.wav','splice-04-drive15.wav','splice-06-drive0.wav','splice-06-drive15.wav'],
            active_fixture_purpose='Explicit next same-extended-input SDK/reference comparison and user audition; retain only full raw trim0 byte-exact WAVs',
            copy_gate='Only after each voice capture passes input/control/bundle/finite-shape/output-hash and scalar validation; retain copy hash/path/input/controls/manifest provenance',
            no_additional_fixed_trim_WAVs=True,
            phase_failure='Remove only this phase-created partial private root and retain cleanup result; never overwrite an existing root',
            durable='Plan/source/full hashes, input-freeze, manifests, child stdout/exit, scalar raw/fixedtrim/onset/tail summaries and failure checkpoint',
            existing_environments_originals_listening_keys_untouched=True),
        no_host_loaded=True,no_private_audio_decoded=True,no_device_action=True,
        no_sdk_or_dsp_or_pin_change=True,quality_or_listening_acceptance=False)
    shutil.copyfile(__file__,out/'reference48.used.py')
    write_json(out/'plan.json',plan)
    print(json.dumps(dict(status=plan['status'],plan=native.identity(out/'plan.json'))))


def impulse_observation(raw):
    rows=[]
    for channel in range(2):
        before=float(np.max(np.abs(raw[:11025,channel])))
        segment=np.abs(raw[11025:30870,channel])
        peak=float(np.max(segment))
        crossings=np.flatnonzero(segment>=THRESHOLD)
        conclusive=before<THRESHOLD
        first=int(11025+crossings[0]) if len(crossings) else None
        onset=first if conclusive else None
        peak_sample=int(11025+np.argmax(segment)) if peak>0. else None
        rows.append(dict(channel=channel,preimpulse_peak=before,preimpulse_below_threshold=conclusive,
            threshold=THRESHOLD,support=[11025,30870],first_threshold_crossing_in_support=first,
            onset_sample=onset,onset_delay_samples=onset-11025 if onset is not None else None,
            onset_status=('ambiguous_preimpulse_above_threshold' if not conclusive else
                'observed_not_latency_truth' if onset is not None else 'none_no_threshold_crossing'),
            support_all_zero=peak==0.,peak=peak,peak_sample=peak_sample,
            peak_delay_samples=peak_sample-11025 if peak_sample is not None else None,
            peak_status='zero_support' if peak==0. else 'descriptive_not_latency_truth'))
    return rows


def execute(args):
    native,g,seed,fixtures,maps,environment,sources,plugin_files=bindings()
    old=g.old
    plan_id,plan=old.read_bound(args.plan)
    old.require(plan_id['sha256']==args.reviewed_plan_sha and native.identity(__file__)==plan['recipe']
        and plan['schema']=='voxshift-reference48-executable-source-plan-v1'
        and environment==plan['environment'] and sources==plan['sources']
        and plugin_files==plan['reference']['full_bundle_sha256'] and fixtures==plan['fixtures'],
        'Exact root-reviewed source/environment/bundle/fixture plan required')
    old.require([c['id'] for c in plan['cases']]==seed['prospective_order'] and len(plan['cases'])==8,
        'Only original8 serial cases permitted')
    out=old.output(args.output)
    report=dict(schema='voxshift-reference48-capture-v1',status='started',plan=plan_id,cases=[],
        candidate_pairing_qualified=False,voice_metric_pairing=False,automatic_offset=False,
        expected_latency_asserted=False,quality_or_listening_acceptance=False,device_action=False,
        scratch_workspaces=[],owned_scratch_removed=False,
        private_cache=dict(root=str(PRIVATE),created_by_this_phase=False,retained_raw_voice=[],
            fixed_trim_audio_copies=0,purpose=plan['retention']['active_fixture_purpose']))
    previous_core=resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,previous_core[1]))
        old.require(not PRIVATE.exists(),'Never overwrite an existing active reference cache')
        PRIVATE.mkdir(mode=0o700)
        report['private_cache']['created_by_this_phase']=True
        PRIVATE.chmod(0o700)
        with audio_workspace() as inputs:
            report['scratch_workspaces'].append(str(inputs))
            prepared={}
            probe=calibration()
            old.require(old.decoded_hash(probe)==plan['calibration']['decoded_f32_sha256'],'Synthetic calibration hash differs')
            arrays=[('calibration',probe,132300,132352)]
            for fixture in fixtures:
                source=native.source_audio(fixture,g)
                original=len(source)
                extended=np.pad(source,((0,44100+(-(original+44100))%BLOCK),(0,0)))
                old.require(np.array_equal(extended[:original],source) and not np.any(extended[original:]),
                    'Original prefix or chronological zero suffix differs')
                arrays.append((fixture['id'],extended,original,fixture['transport_frames']))
            frozen=[]
            for name,samples,body_frames,old_transport in arrays:
                path=inputs/(name+'.wav')
                wavfile.write(path,RATE,samples)
                roundtrip=read_float32_stereo(path,RATE)
                old.require(np.array_equal(roundtrip,samples) and old.decoded_hash(roundtrip)==old.decoded_hash(samples),
                    'Prepared Float32 WAV roundtrip differs')
                prepared[name]=dict(path=str(path),frames=len(samples),body_frames=body_frames,
                    old_transport_frames=old_transport,wav=native.identity(path),decoded_f32_sha256=old.decoded_hash(samples),
                    body_decoded_f32_sha256=old.decoded_hash(samples[:body_frames]),
                    old_transport_prefix_decoded_f32_sha256=old.decoded_hash(samples[:old_transport]),
                    suffix_decoded_f32_sha256=old.decoded_hash(samples[body_frames:]),suffix_all_zero=not bool(np.any(samples[body_frames:])))
                frozen.append(prepared[name])
            del arrays,source,extended,samples,roundtrip,probe
            settings={}
            for case in plan['cases']:
                path=inputs/(case['id'].replace('/','-')+'-controls.json')
                write_json(path,case['controls']);settings[case['id']]=native.identity(path)
            write_json(out/'input-freeze.json',dict(inputs=frozen,settings=settings,
                full_bundle_sha256=plugin_files,environment=environment,all_frozen_before_first_host_load=True,
                prepared_media_outside_git=True))
            for case in plan['cases']:
                row=dict(id=case['id'],status='started',input=prepared[case['input_id']],settings=settings[case['id']])
                report['cases'].append(row)
                case_out=out/case['id'].replace('/','-');case_out.mkdir()
                with audio_workspace() as work:
                    report['scratch_workspaces'].append(str(work))
                    capture=work/'capture'
                    command=[str(HOST_PYTHON),'-I','-B','-m','dsp_lab','capture-effect',
                        plan['reference']['plugin']['bundle'],row['input']['path'],'--output',str(capture),
                        '--settings',row['settings']['path'],'--sample-rate',str(RATE),'--block',str(BLOCK),
                        '--no-reset','--parameter-atol','1e-6']
                    row['command']=command;row['timeout_seconds']=20
                    try:
                        child=run_case(command,timeout=20,stdout=subprocess.PIPE,text=True)
                        row['returncode']=child.returncode
                        (case_out/'child.stdout.log').write_text(child.stdout)
                        child.check_returncode()
                        manifest=json.loads((capture/'manifest.json').read_text())
                        shutil.copyfile(capture/'manifest.json',case_out/'manifest.json')
                        old.require(manifest['status']=='captured' and manifest['sample_rate']==RATE
                            and manifest['block_size']==BLOCK and manifest['reset'] is False
                            and manifest['host_latency_compensation'] is False and manifest['normalization']=='none'
                            and manifest['plugin_sha256']==plugin_files and manifest['settings']==case['controls']
                            and list(manifest['settings'])==list(ORDER) and manifest['parameter_atol']==1.e-6
                            and manifest['dsp_lab']['source_commit']==HOST_PIN
                            and manifest['input']['sha256']==row['input']['wav']['sha256'],
                            'Shared raw capture/control/bundle/input manifest differs')
                        for name,wanted in case['controls'].items():
                            actual=manifest['readback'][name]
                            old.require((type(actual) is type(wanted) and actual==wanted) if isinstance(wanted,(bool,str))
                                else math.isclose(actual,wanted,rel_tol=0.,abs_tol=1.e-6),'Reference physical readback differs')
                        output=capture/'output.wav'
                        old.require(sha256(output)==manifest['output']['sha256'],'Shared output WAV hash differs')
                        raw=read_float32_stereo(output,RATE)
                        old.require(raw.shape==(row['input']['frames'],2),'Complete reference output shape differs')
                        trimmed=np.multiply(raw,np.float32(TRIM),dtype=np.float32)
                        row['reported_latency_samples_after_prepared_processing']=manifest['reported_latency_samples']
                        row['views']={}
                        for name,values in (('raw_trim0_offset0',raw),('fixedFloat_trim_offset0',trimmed)):
                            endpoint=values[-4410:]
                            row['views'][name]=dict(decoded_f32_sha256=old.decoded_hash(values),frames=len(values),
                                complete=stats(values.astype(np.float64)),rms_linear=rms(values,dtype=np.float64),
                                endpoint_100ms=stats(endpoint.astype(np.float64)),endpoint_peak=float(np.max(np.abs(endpoint))),
                                tail_censored=bool(np.max(np.abs(endpoint))>=THRESHOLD),
                                normalization='none',offset_frames=0,fitted_gain=False)
                        if case['input_id']=='calibration':
                            row['impulse_observation_raw']=impulse_observation(raw)
                            row['initial_silence_raw']=stats(raw[:11025].astype(np.float64))
                        else:
                            destination=PRIVATE/(case['id'].replace('/','-')+'.wav')
                            old.require(not destination.exists(),'Never overwrite a retained reference WAV')
                            shutil.copyfile(output,destination)
                            destination.chmod(0o600)
                            retained=native.identity(destination)
                            old.require(retained['sha256']==manifest['output']['sha256'] and
                                retained['bytes']==output.stat().st_size,'Retained raw WAV copy is not byte-exact')
                            fixture=next(f for f in fixtures if f['id']==case['input_id'])
                            row['retained_raw_voice']=dict(file=retained,byte_exact_raw_trim0=True,
                                source_original={k:fixture[k] for k in ('id','sha256','bytes','frames','decoded_f32_sha256')},
                                prepared_input=row['input'],controls=case['controls'],readback=manifest['readback'],
                                capture_manifest=native.identity(case_out/'manifest.json'),
                                decoded_f32_sha256=row['views']['raw_trim0_offset0']['decoded_f32_sha256'])
                            report['private_cache']['retained_raw_voice'].append(row['retained_raw_voice'])
                        row['status']='complete_reference_only_no_candidate_pair'
                        del raw,trimmed,values,endpoint
                    except BaseException as error:
                        row.update(status='failed_stop_new_launches',error_type=type(error).__name__,error=str(error))
                        for name in ('manifest.json','failure.json'):
                            if (capture/name).is_file():shutil.copyfile(capture/name,case_out/name)
                        if isinstance(error,subprocess.TimeoutExpired) and error.stdout:
                            value=error.stdout.decode(errors='replace') if isinstance(error.stdout,bytes) else error.stdout
                            (case_out/'child.stdout.log').write_text(value)
                        raise
                    finally:
                        write_json(case_out/'result.json',row)
                        write_json(out/'result.json',report)
            old.require(len(report['private_cache']['retained_raw_voice'])==4 and
                {p.name for p in PRIVATE.iterdir()}==set(plan['retention']['private_files']) and
                PRIVATE.stat().st_mode&0o777==0o700,'Exactly4 private raw voice WAVs in mode0700 root required')
            report['status']='all8_reference_only_captures_complete_no_candidate_pairing'
    except BaseException as error:
        report.update(status='failed_stop_no_retry',error_type=type(error).__name__,error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,previous_core)
        report['owned_scratch_removed']=all(not Path(p).exists() for p in report['scratch_workspaces'])
        if report['private_cache']['created_by_this_phase'] and report['status']!='all8_reference_only_captures_complete_no_candidate_pairing':
            try:
                shutil.rmtree(PRIVATE)
            except OSError as cleanup_error:
                report['private_cache']['failure_cleanup_error']=str(cleanup_error)
            report['private_cache']['partial_cache_removed_on_failure']=not PRIVATE.exists()
        else:
            report['private_cache']['active_fixture_retained']=report['status']=='all8_reference_only_captures_complete_no_candidate_pairing'
        write_json(out/'result.json',report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    prepare_parser=sub.add_parser('prepare');prepare_parser.add_argument('--output',type=Path,required=True)
    execute_parser=sub.add_parser('execute');execute_parser.add_argument('--plan',type=Path,required=True)
    execute_parser.add_argument('--reviewed-plan-sha',required=True)
    execute_parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    (prepare if args.command=='prepare' else execute)(args)


if __name__=='__main__':main()
