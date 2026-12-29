"""Restore only the two previously auditioned Drive0 reference captures.

DSP Lab owns ordinary licensed hosting, controls, WAV I/O and process lifetime.
The persistent private root is shared with the separately qualified SDK restore.
Any regenerated output difference is reported, never called historical identity.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import resource
import shutil
import subprocess
import sys

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import bundle_hashes, sha256, toolchain, write_json
from dsp_lab.workspace import run_case

REPO = Path(__file__).resolve().parents[4]
OWN = REPO/'evidence/blocked-pitch/dropout42'
PRIOR = OWN/'reference48-capture-run02/result.json'
PRIOR_SHA = '83434b5ad23641a345bf16f12f5113df57df4b071d7ff094d7eed069d0654f0a'
PLAN = OWN/'reference48-capture-plan02/plan.json'
PLAN_SHA = 'f903363674d032ddbf6f56ab0453b8c325a40012389c43ef89c42ecf5c9925ad'
ENV = OWN/'listening-recovery50-env01.json'
ENV_SHA = 'dd45399d26826b583302742a5ec554bee03da90230e0c08f7cbd0e228e444795'
HOST_REVIEW = OWN/'reference48-host-source-recovery50.json'
HOST_REVIEW_SHA = '6e686700ec119e057c8a4d27384b6657a8647fe3b0db1d448ed0d7aac3e65260'
PIN = '3160e600016fb92effabd4c3dd222598dac817c8'
IDS = ('splice-04', 'splice-06')
ORDER = ('formantlink','bypass','shiftmode','pitch_semitones','formant_semitones','drive','mix')
RATE, BLOCK = 44100, 128
GAIN = np.float32(0.707945704460144)


def require(value, message):
    if not value:
        raise ValueError(message)


def pcm_hash(audio):
    # Established VoxShift identity: interleaved, little-endian Float32 samples.
    return hashlib.sha256(np.ascontiguousarray(audio, dtype='<f4').tobytes()).hexdigest()


def execute(args):
    require(sha256(PRIOR) == PRIOR_SHA and sha256(PLAN) == PLAN_SHA,
            'The successful historical reference result and reviewed plan must remain unchanged')
    require(sha256(ENV) == ENV_SHA and sha256(HOST_REVIEW) == HOST_REVIEW_SHA,
            'Exact fresh tools and unchanged host-body review required')
    require(GAIN.tobytes().hex() == 'ee3b353f','The declared fixed Float gain changed')
    env = json.loads(ENV.read_text())
    review = json.loads(HOST_REVIEW.read_text())
    require(toolchain()['source_commit'] == PIN and env['python'] == sys.executable
            and all(v['byte_exact'] for v in review['bodies'].values()),
            'Use the reviewed fresh noneditable full-pin tools interpreter')
    for value in env['modules'].values():
        require(sha256(value['path']) == value['sha256'], 'The installed shared module changed')
    prior, plan = json.loads(PRIOR.read_text()), json.loads(PLAN.read_text())
    require(prior['status'] == 'all8_reference_only_captures_complete_no_candidate_pairing'
            and len(prior['cases']) == 8, 'Complete prior reference acquisition required')
    rows = {c['id'].split('/')[0]:c for c in prior['cases'] if c['id'].endswith('/drive0')}
    declared = {c['id'].split('/')[0]:c for c in plan['cases'] if c['id'].endswith('/drive0')}
    require(set(rows) == set(declared) == set(IDS), 'Exactly the two prior Drive0 conditions required')
    root = args.root.resolve(strict=True)
    require(root.is_relative_to(REPO/'measurements/listening') and root.stat().st_mode & 0o777 == 0o700,
            'Use the persistent ignored private listening root')
    sdk = json.loads(args.sdk_report.read_text())
    require(sdk['status'] == 'both_prior_SDK_outputs_restored_exactly'
            and [c['id'] for c in sdk['cases']] == [x+'/drive0' for x in IDS]
            and all(c['prior_SDK_PCM_exact'] and c['prior_SDK_WAV_exact'] for c in sdk['cases']),
            'Both exact SDK restorations must pass before loading the reference')
    handoff = json.loads((root/'inputs/input-freeze.json').read_text())
    require(handoff['exact_to_reference48'] is True and set(handoff['inputs']) == set(IDS),
            'Exactly two shared prepared input WAVs required')
    plugin = Path(plan['reference']['plugin']['bundle'])
    plugin_hashes = bundle_hashes(plugin)
    require(plugin_hashes == plan['reference']['full_bundle_sha256'],
            'The original installed licensed reference bundle changed')
    output_root = root/'reference'
    require(not output_root.exists() and not args.report.exists(), 'Never overwrite existing reference recovery')
    report = dict(schema='voxshift-listening-recovery50-reference-v1',status='started',
        recipe=dict(path=str(Path(__file__).resolve()),sha256=sha256(__file__)),
        tools=toolchain(),environment_receipt_sha256=ENV_SHA,host_body_review_sha256=HOST_REVIEW_SHA,
        historical_result_sha256=PRIOR_SHA,sdk_restore_report_sha256=sha256(args.sdk_report),
        private_root=str(output_root),plugin_bundle_sha256=plugin_hashes,cases=[],
        sample_rate=RATE,block_frames=BLOCK,reset=False,parameter_atol=1.e-6,
        no_service_or_license_change=True,no_device_action=True,no_audio_network_transfer=True)
    core = resource.getrlimit(resource.RLIMIT_CORE)
    created = False
    try:
        resource.setrlimit(resource.RLIMIT_CORE,(0,core[1]))
        # Complete input verification occurs before the first plugin host starts.
        prepared = {}
        for name in IDS:
            path = root/'inputs'/(name+'.wav')
            expected = rows[name]['input']
            require(not path.is_symlink() and sha256(path) == expected['wav']['sha256']
                    and path.stat().st_size == expected['wav']['bytes'], 'The shared prepared WAV differs')
            audio = read_float32_stereo(path,RATE)
            require(audio.shape == (expected['frames'],2) and pcm_hash(audio) == expected['decoded_f32_sha256']
                    and pcm_hash(audio[:expected['body_frames']]) == expected['body_decoded_f32_sha256']
                    and pcm_hash(audio[:expected['old_transport_frames']]) == expected['old_transport_prefix_decoded_f32_sha256']
                    and pcm_hash(audio[expected['body_frames']:]) == expected['suffix_decoded_f32_sha256']
                    and not np.any(audio[expected['body_frames']:]), 'Complete prepared input PCM/body/prefix/suffix differs')
            prepared[name] = dict(path=str(path),sha256=sha256(path),frames=len(audio),decoded_f32_sha256=pcm_hash(audio))
            require(prepared[name] == handoff['inputs'][name], 'SDK/reference prepared input handoff differs')
            del audio
        report['inputs'] = prepared
        output_root.mkdir(mode=0o700);created=True
        for name in IDS:
            prior_row = rows[name]
            case = declared[name]
            controls = {key:case['controls'][key] for key in ORDER}
            require(list(controls) == list(ORDER) and controls['drive'] == 0,
                    'Only ordered historical Drive0 controls permitted')
            settings = output_root/(name+'-controls.json')
            write_json(settings,controls);settings.chmod(0o600)
            capture = output_root/(name+'-drive0')
            command = [sys.executable,'-I','-B','-m','dsp_lab','capture-effect',str(plugin),prepared[name]['path'],
                       '--output',str(capture),'--settings',str(settings),'--sample-rate','44100',
                       '--block','128','--no-reset','--parameter-atol','1e-6']
            row = dict(id=name+'/drive0',status='started',command=command)
            report['cases'].append(row)
            child = run_case(command,timeout=20,stdout=subprocess.PIPE,text=True)
            row.update(returncode=child.returncode,stdout=child.stdout)
            child.check_returncode()
            manifest_path = capture/'manifest.json'
            manifest = json.loads(manifest_path.read_text())
            require(manifest['status'] == 'captured' and manifest['sample_rate'] == RATE
                    and manifest['block_size'] == BLOCK and manifest['reset'] is False
                    and manifest['host_latency_compensation'] is False and manifest['normalization'] == 'none'
                    and manifest['settings'] == controls and list(manifest['settings']) == list(ORDER)
                    and manifest['parameter_atol'] == 1.e-6 and manifest['plugin_sha256'] == plugin_hashes
                    and manifest['input']['sha256'] == prepared[name]['sha256']
                    and manifest['dsp_lab']['source_commit'] == PIN
                    and manifest['reported_latency_samples'] == prior_row['reported_latency_samples_after_prepared_processing'],
                    'The ordinary host capture manifest differs from the declared condition')
            for key,wanted in controls.items():
                got = manifest['readback'][key]
                require((type(got) is type(wanted) and got == wanted) if isinstance(wanted,(bool,str))
                        else math.isclose(got,wanted,rel_tol=0.,abs_tol=1.e-6), 'Physical control readback differs')
            raw_path = capture/'output.wav';raw_path.chmod(0o600)
            require(sha256(raw_path) == manifest['output']['sha256'], 'Captured WAV identity differs from its manifest')
            raw = read_float32_stereo(raw_path,RATE)
            require(raw.shape == (prepared[name]['frames'],2), 'Complete raw reference shape differs')
            raw_pcm = pcm_hash(raw)
            fixed_pcm = pcm_hash(np.multiply(raw,GAIN,dtype=np.float32))
            row.update(status='complete',file=str(raw_path),sha256=sha256(raw_path),bytes=raw_path.stat().st_size,
                frames=len(raw),decoded_f32_sha256=raw_pcm,fixed_reference_pcm_sha256=fixed_pcm,
                manifest=dict(path=str(manifest_path),sha256=sha256(manifest_path)),
                reported_latency_samples=manifest['reported_latency_samples'],
                prior_reference_WAV_exact=sha256(raw_path) == prior_row['retained_raw_voice']['file']['sha256'],
                prior_reference_PCM_exact=raw_pcm == prior_row['views']['raw_trim0_offset0']['decoded_f32_sha256'],
                prior_fixed_reference_PCM_exact=fixed_pcm == prior_row['views']['fixedFloat_trim_offset0']['decoded_f32_sha256'])
            # Keep durable scalar/manifest provenance outside generated audio.
            shutil.copyfile(manifest_path,args.report.parent/(name+'-reference-manifest.json'))
            write_json(args.report,report)
            del raw
        report['all_historical_identities_exact'] = all(c['prior_reference_WAV_exact'] and c['prior_reference_PCM_exact']
            and c['prior_fixed_reference_PCM_exact'] for c in report['cases'])
        report['status'] = ('both_prior_reference_outputs_restored_exactly' if report['all_historical_identities_exact']
                            else 'both_reference_captures_complete_regenerated_differences')
    except BaseException as error:
        report.update(status='failed_stop_no_retry',error_type=type(error).__name__,error=str(error))
        if created:
            for path in output_root.rglob('failure.json'):
                shutil.copyfile(path,args.report.parent/(path.parent.name+'-reference-failure.json'))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE,core)
        if created and report['status'] == 'failed_stop_no_retry':
            shutil.rmtree(output_root)
            report['incomplete_reference_outputs_removed'] = not output_root.exists()
        write_json(args.report,report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--sdk-report',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Use -I -B without -O')
    require(args.report.parent.is_dir(),'Create the durable evidence directory before invocation')
    execute(args)
