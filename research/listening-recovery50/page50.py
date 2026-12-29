"""Restore the two completed Reference48 auditions at a persistent local path.

This composition uses published DSP Lab page generation, WAV reading,
provenance, temporary workspaces and browser checks. It does not render audio,
load plugins, rebuild the SDK, implement a player, or collect another preference.
"""
from pathlib import Path
from importlib import metadata
import argparse
import hashlib
import json
import shutil
import sys

import numpy as np
from scipy.io import wavfile
from dsp_lab import listening
from dsp_lab.audio import read_float32_stereo
from dsp_lab.browser import browser_check
from dsp_lab.provenance import ArtifactSnapshot, sha256, toolchain, write_json
from dsp_lab.workspace import audio_workspace


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLAN = HERE / 'PAGE_PLAN.json'
PLAN_SHA = '544be0a6288ad64107a2686ab1a9d4c027cffe9aec3aff1a953f6cd197ba964d'
OWN = REPO / 'evidence/blocked-pitch/dropout42'
ENV = REPO / '.sdk-tools/listening-recovery50-env/bin/python'
OLD_BROWSER = OWN / 'ab-listening47-actual-page01.json'
OLD_CHECK_SHA = 'd736b6df497d7ca2bfd6231b69dbd759834ab79cc64fa3099f1e436f49950500'
RAW_REFERENCE = {
    'splice-04/drive0': dict(
        wav='333c3447a9420c23e0c619865a45d254dfd35aa83a9af4dbb2b25dc9af72777e',
        pcm='86ff4ff474e0b92f41b46e8eea40280a403a4e845160e981e4186746e0ffe3cf'),
    'splice-06/drive0': dict(
        wav='499eeb0237a77921d9c9a01d8d212c25e0ebfe447fa766df1847c8fb462566e6',
        pcm='b639e1ec5553490c9af3f5e41372e69bff9530d4d1a538e84e14a32c6b20178c'),
}


def bindings(reviewed):
    if reviewed != PLAN_SHA or sha256(PLAN) != PLAN_SHA:
        raise ValueError('Exact reviewed persistent-page source plan required')
    if Path(sys.executable).absolute() != ENV.absolute():
        raise ValueError('Use the declared lexical recovery50 environment')
    plan = json.loads(PLAN.read_text())
    direct = json.loads(metadata.distribution('freqheads-dsp-lab').read_text('direct_url.json'))
    provider = toolchain()
    if (provider['source_commit'] != plan['shared_pin']
            or direct['vcs_info']['commit_id'] != plan['shared_pin']
            or direct['vcs_info']['requested_revision'] != plan['shared_pin']
            or direct.get('dir_info', {}).get('editable')
            or sha256(listening.__file__) != plan['shared_listening_module_sha256']):
        raise ValueError('Fresh noneditable published3160 listening API required')
    return plan, provider, direct


def stage(args):
    if args.receipt.exists():
        raise FileExistsError(args.receipt)
    report = dict(schema='voxshift-reference48-persistent-page-stage-v1', status='started',
                  rendered=False, host_loaded=False, device_action=False,
                  listener_preferences_already_recorded=True, new_listener_acceptance=False)
    created_session = False
    created_key = False
    session = key = temporary = None
    try:
        plan, provider, direct = bindings(args.reviewed_plan_sha)
        root = Path(plan['persistent_private_root'])
        if root != REPO / 'measurements/listening/reference48-recovery50' or root.is_symlink():
            raise ValueError('Only the declared persistent ignored root is allowed')
        session, key = root/'session', root/'answer-key.json'
        if session.exists() or key.exists():
            raise FileExistsError('A completed or partial session/key already exists; never overwrite')
        sources = [
            (args.sdk04, args.reference04),
            (args.sdk06, args.reference06),
        ]
        report.update(plan=dict(path=str(PLAN), sha256=PLAN_SHA),
                      source=dict(path=str(Path(__file__)), sha256=sha256(__file__)),
                      provider=provider, direct_url=direct,
                      persistent_root=str(root), inputs=[], final_assets=[])
        with ArtifactSnapshot() as snapshot:
            for row, (sdk_path, ref_path) in zip(plan['cases'], sources, strict=True):
                for path in (sdk_path, ref_path):
                    if not path.is_file() or path.is_symlink():
                        raise ValueError('Each regenerated source must be a regular local WAV')
                sdk = dict(snapshot.identity(sdk_path), bytes=sdk_path.stat().st_size)
                reference = dict(snapshot.identity(ref_path), bytes=ref_path.stat().st_size)
                if (sdk['sha256'] != row['expected_SDK_WAV_sha256']
                        or reference['sha256'] != RAW_REFERENCE[row['pair_id']]['wav']
                        or sdk['bytes'] != row['expected_WAV_bytes_each']
                        or reference['bytes'] != row['expected_WAV_bytes_each']):
                    raise ValueError('Regenerated raw WAV differs; do not claim identical restoration')
                report['inputs'].append(dict(pair_id=row['pair_id'], SDK=sdk, raw_reference=reference))
            root.mkdir(parents=True, exist_ok=True)
            root.chmod(0o700)
            with audio_workspace() as temporary:
                arguments, expected = [], {}
                for row, (sdk_path, ref_path) in zip(plan['cases'], sources, strict=True):
                    sdk = read_float32_stereo(sdk_path, 44100)
                    raw = read_float32_stereo(ref_path, 44100)
                    if (sdk.shape != (row['frames'], 2) or raw.shape != sdk.shape
                            or hashlib.sha256(np.asarray(sdk, dtype='<f4').tobytes()).hexdigest()
                                != row['expected_SDK_complete_PCM_sha256']
                            or hashlib.sha256(np.asarray(raw, dtype='<f4').tobytes()).hexdigest()
                                != RAW_REFERENCE[row['pair_id']]['pcm']):
                        raise ValueError('Complete regenerated raw PCM differs from the heard audio')
                    fixed = np.multiply(raw, np.float32(plan['gain']), dtype=np.float32)
                    if (np.float32(plan['gain']).tobytes().hex() != plan['gain_Float32_bits_le']
                            or hashlib.sha256(np.asarray(fixed, dtype='<f4').tobytes()).hexdigest()
                                != row['expected_fixed_reference_complete_PCM_sha256']):
                        raise ValueError('Declared exact Float reference view differs')
                    fixed_path = temporary/(row['pair_id'].replace('/', '-')+'-fixed-reference.wav')
                    wavfile.write(fixed_path, 44100, fixed)
                    if sha256(fixed_path) != row['expected_fixed_reference_WAV_sha256']:
                        raise ValueError('Fixed reference WAV bytes differ from the heard asset')
                    arguments.append(dict(id=row['pair_id'], first=str(sdk_path), second=str(fixed_path),
                        first_sha256=row['expected_SDK_WAV_sha256'],
                        second_sha256=row['expected_fixed_reference_WAV_sha256']))
                    expected[row['expected_SDK_WAV_sha256']] = (
                        row['frames'], row['expected_SDK_complete_PCM_sha256'])
                    expected[row['expected_fixed_reference_WAV_sha256']] = (
                        row['frames'], row['expected_fixed_reference_complete_PCM_sha256'])
                    del sdk, raw, fixed
                created_session = created_key = True
                prepared = listening.prepare_ab(arguments, session, answer_key=key,
                    seed=plan['seed'], metadata=dict(
                        purpose='Persistent exact-audio restoration for the already-unblinded timestamp follow-up',
                        original_response='Both cases: B has fewer pulses; Case1 reference, Case2 SDK',
                        source_plan_sha256=PLAN_SHA, normalization='none', offset_frames=0))
                report['shared_session'] = prepared
                if prepared['case_count'] != 2 or prepared['asset_count'] != 4:
                    raise ValueError('Exactly two cases and four unchanged assets required')
                assignments = json.loads(key.read_text())
                wanted = [dict(case_id='C0001', pair_id='splice-04/drive0', A='first', B='second'),
                          dict(case_id='C0002', pair_id='splice-06/drive0', A='second', B='first')]
                if assignments['cases'] != wanted or assignments['session_id'] != prepared['session_id']:
                    raise ValueError('A/B assignments differ from the completed user comparison')
                report['assignments_checked_after_recorded_feedback'] = wanted
                public = json.loads((session/'session.json').read_text())
                if (len(public['cases']) != 2
                        or [c['label'] for c in public['cases']] != ['Case 1', 'Case 2']):
                    raise ValueError('Shared neutral public labels differ')
                files = sorted(session.rglob('*.wav'))
                if len(files) != 4 or {sha256(path) for path in files} != set(expected):
                    raise ValueError('Final copied audio is not the exact four heard WAVs')
                for directory in [session, *[p for p in session.rglob('*') if p.is_dir()]]:
                    directory.chmod(0o700)
                for path in [key, *[p for p in session.rglob('*') if p.is_file()]]:
                    if path.is_symlink():
                        raise ValueError('No final session symlinks allowed')
                    path.chmod(0o600)
                for path in files:
                    frames, pcm_hash = expected[sha256(path)]
                    audio = read_float32_stereo(path, 44100)
                    if (audio.shape != (frames, 2)
                            or hashlib.sha256(np.asarray(audio, dtype='<f4').tobytes()).hexdigest() != pcm_hash):
                        raise ValueError('Final copied complete PCM differs')
                    report['final_assets'].append(dict(file=dict(snapshot.identity(path), bytes=path.stat().st_size), frames=frames,
                        complete_PCM_sha256=pcm_hash, duration_seconds=frames/44100))
                    del audio
                if sum(p.stat().st_size for p in files) != plan['final_asset_logical_bytes']:
                    raise ValueError('Final asset byte count differs')
            report.update(status='exact_audio_and_assignments_restored_pending_browser',
                identical_audio_restoration=True, retained_until='User explicitly completes the timestamp review',
                link=str(session/'index.html'), key_outside_session=not key.is_relative_to(session),
                temporary_views_removed=not temporary.exists(), automatic_cleanup_of_active_preview=False)
    except BaseException as error:
        report.update(status='failed_no_identical_restoration_claim', error_type=type(error).__name__, error=str(error))
        if created_session and session is not None and session.exists():
            shutil.rmtree(session)
        if created_key and key is not None and key.exists():
            key.unlink()
        raise
    finally:
        if temporary is not None:
            report['temporary_views_removed'] = not temporary.exists()
        write_json(args.receipt, report)


def browser(args):
    if args.receipt.exists():
        raise FileExistsError(args.receipt)
    plan, provider, direct = bindings(args.reviewed_plan_sha)
    root = Path(plan['persistent_private_root'])
    session = root/'session'
    stage_result = json.loads(args.stage_receipt.read_text())
    if (stage_result['status'] != 'exact_audio_and_assignments_restored_pending_browser'
            or stage_result['link'] != str(session/'index.html')):
        raise ValueError('Completed exact-audio staging receipt required')
    files = sorted(p for p in session.rglob('*') if p.is_file())
    before = {str(p): [p.stat().st_dev, p.stat().st_ino, p.stat().st_size,
                      p.stat().st_mtime_ns, p.stat().st_mode, sha256(p)] for p in files}
    original = json.loads(OLD_BROWSER.read_text())['checks_source']
    if hashlib.sha256(original.encode()).hexdigest() != OLD_CHECK_SHA:
        raise ValueError('Previously qualified shared-consumer browser checks changed')
    context = 'page.assert(data.other_paused&&data.muted&&data.volume===0);'
    if original.count(context) != 1:
        raise ValueError('One exact consumer assertion insertion point required')
    # Consumer-specific duration assertions; browser transport/player logic stays shared.
    checks_source = original.replace(context, context + '\n    page.assert(Math.abs(data.duration_seconds-'
        '({C0001:716160,C0002:1327104}[id]/44100))<=1/44100);', 1)
    report = dict(schema='voxshift-reference48-persistent-page-browser-v1', status='started',
        target=str(session/'index.html'), stage_receipt=dict(path=str(args.stage_receipt), sha256=sha256(args.stage_receipt)),
        provider=provider, original_checks_sha256=OLD_CHECK_SHA,
        checks_sha256=hashlib.sha256(checks_source.encode()).hexdigest(),
        scope='Owned muted Chrome, local files and loopback browser control only; no listener or DSP acceptance',
        external_audio_transfer=False, audible_playback=False, device_action=False,
        file_stat_and_hash_before=before)
    workspace = None
    try:
        with audio_workspace() as workspace:
            checks = workspace/'checks.mjs'
            checks.write_text(checks_source)
            try:
                report['browser'] = browser_check(session/'index.html', workspace/'browser',
                                                  checks=checks, timeout=60)
            except BaseException:
                report['failure_diagnostics'] = {}
                for name in ('report.json', 'checks.json', 'driver.log', 'browser.log'):
                    diagnostic = workspace/'browser'/name
                    if diagnostic.is_file():
                        report['failure_diagnostics'][name] = diagnostic.read_text(errors='replace')
                raise
            if report['browser']['status'] != 'passed' or len(report['browser']['checks']) != 8:
                raise ValueError('All eight actual-page checks required')
            report['driver_log'] = (workspace/'browser/driver.log').read_text()
        after = {str(p): [p.stat().st_dev, p.stat().st_ino, p.stat().st_size,
                         p.stat().st_mtime_ns, p.stat().st_mode, sha256(p)] for p in files}
        if after != before:
            raise ValueError('Browser changed the persistent page or audio assets')
        report.update(status='passed', file_stat_and_hash_unchanged=True,
                      all_four_complete_durations_asserted=True,
                      persistent_link=str(session/'index.html'))
    except BaseException as error:
        report.update(status='failed', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report['owned_browser_workspace_removed'] = workspace is not None and not workspace.exists()
        write_json(args.receipt, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('stage')
    for name in ('sdk04', 'sdk06', 'reference04', 'reference06'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--reviewed-plan-sha', required=True)
    p.add_argument('--receipt', type=Path, required=True)
    p = sub.add_parser('browser')
    p.add_argument('--stage-receipt', type=Path, required=True)
    p.add_argument('--reviewed-plan-sha', required=True)
    p.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use the declared lexical recovery environment with -I -B and assertions enabled')
    (stage if args.command == 'stage' else browser)(args)


if __name__ == '__main__':
    main()
