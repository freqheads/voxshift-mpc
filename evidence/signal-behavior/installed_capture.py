#!/usr/bin/env python3
"""Once-only installed VoxShift VST2 signal campaign; no reference hosting.

VoxShift owns the explicit ABI, controls, fixture matrix and interpretation.
DSP Lab supplies renderer transport, audio validation, provenance and metrics.
This adapter never installs, builds, tunes or edits a plugin/runtime.
"""
import sys
sys.dont_write_bytecode = True
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import traceback

import numpy as np
from scipy.io import wavfile
from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT/'evidence/signal-behavior'
sys.path.insert(0, str(ROOT/'comparison'))
sys.path.insert(0, str(ROOT/'evidence/formant-500/reproduction/agent093'))
import native75
from formant200_validation import checked_file

BUNDLE = Path('/Users/cnolet/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift/VST/macOS-arm64/VoxShift.vst')
BINARY = BUNDLE/'Contents/MacOS/voxshift'
RUNTIME = Path('/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json')
RUNTIME_SHA = 'b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331'
HOST = ROOT/'comparison/candidate_host.py'
INSTALL_RECEIPT = ROOT/'evidence/desktop-install-0.2.0.json'


def record(path):
    return {'path':str(Path(path).resolve()), 'sha256':sha256(path)}


def sources():
    result = {f'f0-{f0}':native75.profile(f0) for f0 in native75.FREQUENCIES}
    impulse = np.zeros((48000,2),np.float32)
    impulse[12000] = [.25,-.125]
    result['impulse'] = impulse
    return result


def input_identities(inputs):
    return {key:{'frames':len(audio),'channels':2,'sample_rate':48000,
                 'interleaved_float32_sha256':hashlib.sha256(audio.astype('<f4').tobytes()).hexdigest()}
            for key,audio in inputs.items()}


def runtime_records():
    """Bind this new campaign to the unchanged independently frozen V3 runtime."""
    checked_file({'path':str(RUNTIME),'sha256':RUNTIME_SHA})
    runtime = json.loads(RUNTIME.read_text())
    if (Path(sys.executable) != Path(runtime['python'])
            or Path(sys.prefix) != Path(runtime['prefix_validated'])
            or toolchain() != runtime['dsp_lab']
            or runtime['source_kind'] != 'unpublished_patch'
            or runtime['source_commit'] is not None or runtime['published'] is not False):
        raise ValueError('Exact unchanged packaged functional V3 interpreter required')
    records = [record(RUNTIME),runtime['source_archive'],runtime['source_patch'],
               runtime['wheel'],runtime['sdist'],runtime['package_report'],
               runtime['Pillow_package'],*runtime['dependency_files']]
    for key in ('installed_files','distribution_metadata_files'):
        records += [{'path':p,'sha256':h} for p,h in runtime[key].items()]
    for item in records:
        checked_file(item)
    return runtime,records


def plan(path, output):
    if path.exists() or path.is_symlink() or output.exists() or output.is_symlink():
        raise FileExistsError('Plan and acquisition output must be new')
    runtime,records = runtime_records()
    receipt = json.loads(INSTALL_RECEIPT.read_text())
    identity = sha256(BINARY)
    if identity != receipt['binary_sha256']:
        raise ValueError('Installed binary differs from the historical installation receipt')
    declaration = {
        'schema':'voxshift-installed-signal-native75-plan-v1',
        'status':'declared_before_any_installed_binary_hosting',
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'objective':'Measure actual installed VoxShift signal contents and expected pitch/formant behavior, independently of similarity to Little Altar Boy.',
        'artifact':{'label':'installed VoxShift 0.2.0 macOS-arm64 VST2',
                    'binary':record(BINARY),'bundle':str(BUNDLE),
                    'bundle_sha256':bundle_hashes(BUNDLE),'installation_receipt':record(INSTALL_RECEIPT),
                    'algorithm_scope':'Installed production/STFT artifact identified by installation receipt; distinct from uninstalled F500 TD-PSOLA finalists. No source-to-binary equivalence is inferred from matching names.'},
        'runtime':record(RUNTIME),'runtime_python':runtime['python'],
        'runtime_source_kind':runtime['source_kind'],'runtime_published':False,
        'runtime_identity_records_checked':len(records),
        'capture_adapter':record(__file__),'host':record(HOST),
        'profile_and_measurement_adapter':record(native75.__file__),
        'inherited_measurement_policy':native75.policy(),
        'inputs':input_identities(sources()),
        'matrix':{'input_f0_hz':list(native75.FREQUENCIES),
                  'pitch_semitones':list(native75.STEPS),'formant_semitones':list(native75.STEPS),
                  'static_captures':75,'neutral_impulse_captures':1,
                  'order':'neutral impulse first, then input F0 outermost, Pitch middle, Formant innermost in declared order'},
        'controls':dict(native75.DEFAULTS),'program':0,'sample_rate':48000,'block_size':128,
        'timing':'Fresh process and instance per row; all eight controls before mains-on; no discarded warmup; no latency compensation, normalization, trimming or fitted gain/delay/polarity.',
        'expected_behavior':{
            'pitch_hz':'input_f0 * 2^(Pitch/12); Formant-only changes should retain the fundamental',
            'envelope_scale':'2^(Formant/12): -12/0/+12 = 0.5/1/2; Pitch-only changes should retain absolute-frequency envelope',
            'duration':'Every static output has 204000 stereo frames (4.25 seconds); impulse has 48000 frames; no duration change is requested',
            'numerics':'Finite float32 stereo input/output; raw peak/RMS/DC and clipping sample count at |x|>=1 are reported without a new amplitude/DC quality threshold',
            'latency':'Retain reported latency and independently measured signed impulse peak delay per channel without compensation; all row-reported delays should equal neutral reported delay',
            'descriptor_limits':'Unmodified native75.measure_audio provides target-free YIN candidates and envelope descriptor curves. Its inherited 20-cent/1-semitone gates are labeled descriptive historical criteria, not a new universal working verdict. Multiple minima and envelope-confidence limitations remain visible.'},
        'output':str(output),'audio_retention':'All four inputs and all 76 outputs, configs, manifests, per-row descriptors and original failures remain in the new local owned directory. No audio or plugin binary enters Git.',
        'failure_policy':'One attempt per declared row, stop on first infrastructure/identity/manifest/measurement failure; no retry/overwrite/substitution. Direct owned paths preserve existing files. Save any subprocess partial stdout attached to an exception. Inaccessible in-process buffers after a native crash and hard-kill cleanup cannot be recovered or claimed retained.',
        'independent_readback':'Each written input/output WAV is reread as finite 48 kHz stereo float32 and byte-compared immediately. A second full WAV reread and immutable-file hash pass precede terminal completion.',
        'forbidden_claims':['No reference comparison or bit-exactness requirement to Little Altar Boy','No automatic all-properties functional, listening, hardware, install or release verdict','No claim that installed artifact is a TD-PSOLA finalist'],
        'authorization':'Root must review exact plan and adapter SHA before any hosting; a separate authorization JSON binds the plan digest.'}
    path.parent.mkdir(parents=True,exist_ok=True)
    write_json(path,declaration)
    return declaration


def execute(plan_path, plan_sha, authorization_path):
    declaration = json.loads(checked_file({'path':str(plan_path),'sha256':plan_sha}).read_text())
    authorization = json.loads(Path(authorization_path).read_text())
    if (authorization.get('status') != 'authorized_installed_native75_capture'
            or authorization.get('installed_plan_sha256') != plan_sha
            or authorization.get('adapter_sha256') != declaration['capture_adapter']['sha256']):
        raise ValueError('Exact reviewed root execution authorization required')
    for key in ('capture_adapter','host','profile_and_measurement_adapter'):
        checked_file(declaration[key])
    runtime,records = runtime_records()
    checked_file(declaration['artifact']['binary'])
    if bundle_hashes(BUNDLE) != declaration['artifact']['bundle_sha256']:
        raise ValueError('Installed bundle changed after plan')
    inputs = sources()
    if input_identities(inputs) != declaration['inputs']:
        raise ValueError('Declared input samples changed')
    output_root = Path(declaration['output'])
    output_root.mkdir(parents=True,exist_ok=False)
    for name,path in [('plan.json',plan_path),('authorization.json',authorization_path),
                      ('capture_adapter.py',__file__)]:
        shutil.copy2(path,output_root/name)
    report = {'schema':'voxshift-installed-signal-native75-capture-v1',
              'status':'running','created_utc':datetime.now(timezone.utc).isoformat(),
              'plan_sha256':plan_sha,'installed_binary_sha256':sha256(BINARY),
              'runtime':declaration['runtime'],'capture_attempts':0,'completed_captures':0,
              'current_case':None,'rows':[],'no_reference_plugin_used':True,
              'full_functional_or_release_verdict':None}
    write_json(output_root/'report.json',report)
    candidate = {'binary_sha256':declaration['artifact']['binary']['sha256']}
    captured_records=[]

    def capture(identifier,source_key,controls):
        source = inputs[source_key]
        report['current_case']=identifier;report['capture_attempts']+=1
        write_json(output_root/'report.json',report)
        case=output_root/identifier;case.mkdir()
        config={'plugin':str(BINARY),'rate':48000,'block':128,'controls':controls,'program':0}
        write_json(case/'config.json',config)
        try:
            audio=render_float32([sys.executable,'-B',HOST,case/'config.json',case/'manifest.json'],source)
            wavfile.write(case/'output.wav',48000,audio)
            reread=read_float32_stereo(case/'output.wav',48000)
            if reread.shape != source.shape or reread.tobytes()!=audio.tobytes():
                raise ValueError('Independent output WAV byte identity mismatch')
            manifest=json.loads((case/'manifest.json').read_text())
            native75.validate_manifest(manifest,candidate,controls,len(source))
            captured_records.extend(record(case/name) for name in ('config.json','manifest.json','output.wav'))
            report['completed_captures']+=1
            return case,reread,manifest
        except BaseException as error:
            partial=getattr(error,'output',None)
            if isinstance(partial,bytes) and partial:
                (case/'partial-stdout.f32').write_bytes(partial)
            write_json(case/'failure.json',{'type':type(error).__name__,'message':str(error),
                'traceback':traceback.format_exc(),'retry':False})
            raise

    try:
        input_dir=output_root/'inputs';input_dir.mkdir()
        for name,audio in inputs.items():
            path=input_dir/(name+'.wav');wavfile.write(path,48000,audio)
            if read_float32_stereo(path,48000).tobytes()!=audio.tobytes():
                raise ValueError('Input WAV byte identity mismatch')
            captured_records.append(record(path))
        case,audio,manifest=capture('neutral-impulse','impulse',dict(native75.DEFAULTS))
        report['calibration']={'reported_latency_samples':manifest['reported_latency_samples'],
            'peak_delay_samples':[int(np.argmax(np.abs(audio[:,ch])))-12000 for ch in range(2)],
            'peak_per_channel':np.max(np.abs(audio),axis=0).astype(float).tolist(),
            'output':str(case/'output.wav'),'output_sha256':sha256(case/'output.wav'),
            'config':record(case/'config.json'),'manifest':record(case/'manifest.json')}
        write_json(case/'measurements.json',report['calibration'])
        captured_records.append(record(case/'measurements.json'))
        for f0 in native75.FREQUENCIES:
            for pitch in native75.STEPS:
                for formant in native75.STEPS:
                    identifier=f'installed-f0{f0}-p{pitch}-f{formant}'
                    controls={**native75.DEFAULTS,'Pitch':pitch,'Formant':formant}
                    case,audio,manifest=capture(identifier,f'f0-{f0}',controls)
                    if manifest['reported_latency_samples']!=report['calibration']['reported_latency_samples']:
                        raise ValueError('Reported latency changed from neutral calibration')
                    row={'id':identifier,'f0':f0,'pitch':pitch,'formant':formant,
                         'input':str(input_dir/(f'f0-{f0}.wav')),
                         'output':str(case/'output.wav'),'output_sha256':sha256(case/'output.wav'),
                         'config':record(case/'config.json'),'manifest':record(case/'manifest.json'),
                         'measurements':native75.measure_audio(audio,f0,pitch,formant),
                         'clipping_sample_count':np.sum(np.abs(audio)>=1,axis=0).astype(int).tolist(),
                         'reported_latency_samples':manifest['reported_latency_samples']}
                    write_json(case/'measurements.json',row)
                    captured_records.append(record(case/'measurements.json'))
                    report['rows'].append(row)
                    write_json(output_root/'report.json',report)
        report['inherited_descriptor_aggregate']=native75.aggregate(report['rows'])
        immutable = [record(p) for p in output_root.rglob('*')
                     if p.is_file() and p.name!='report.json']
        wavs = sorted(output_root.rglob('*.wav'))
        if len(wavs)!=80:
                raise ValueError('Expected 4 input and 76 output WAVs retained')
        for path in wavs:
            audio=read_float32_stereo(path,48000)
            frames=48000 if path.parent.name=='neutral-impulse' or path.name=='impulse.wav' else 204000
            if len(audio)!=frames:
                raise ValueError('Second complete WAV reread duration mismatch')
        for item in records+captured_records+immutable:
            checked_file(item)
        for key in ('capture_adapter','host','profile_and_measurement_adapter'):
            checked_file(declaration[key])
        if bundle_hashes(BUNDLE)!=declaration['artifact']['bundle_sha256']:
            raise ValueError('Installed bundle changed during acquisition')
        report.update(status='complete_descriptive_installed_signal_campaign',current_case=None,
                      retained_wavs_second_read=80,source_runtime_bundle_unchanged=True,
                      successful_retries=0)
        write_json(output_root/'report.json',report)
        write_json(output_root/'artifacts.json',{
            'files':bundle_hashes(output_root),
            'policy':'All files as of terminal report; this artifact index excludes itself.'})
        return report
    except BaseException as error:
        report.update(status='failed_no_retry',error={'type':type(error).__name__,
                      'message':str(error),'traceback':traceback.format_exc()})
        write_json(output_root/'report.json',report)
        write_json(output_root/'failure.json',report)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='action',required=True)
    prepare=commands.add_parser('plan');prepare.add_argument('--plan',type=Path,required=True)
    prepare.add_argument('--output',type=Path,required=True)
    run=commands.add_parser('execute');run.add_argument('--plan',type=Path,required=True)
    run.add_argument('--plan-sha',required=True);run.add_argument('--authorization',type=Path,required=True)
    args=parser.parse_args()
    if args.action=='plan':
        result=plan(args.plan.resolve(),args.output.resolve())
        print(json.dumps({'plan_sha256':sha256(args.plan),
                          'adapter_sha256':result['capture_adapter']['sha256'],'host_loads':0}))
    else:
        result=execute(args.plan.resolve(),args.plan_sha,args.authorization.resolve())
        print(json.dumps({'status':result['status'],'completed_captures':result['completed_captures']}))


if __name__=='__main__':
    main()
