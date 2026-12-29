"""Five-capture SDK counterpart using retained binaries and shared transport.

prepare reads source/receipt metadata only. execute requires that exact plan and
root-reviewed hash. No build, reference host, generic I/O wrapper or page exists.
"""
from pathlib import Path
from importlib import metadata
import argparse
import importlib.util
import json
import math
import resource
import shutil
import sys

import numpy as np
from scipy.io import wavfile

from dsp_lab.audio import read_float32_stereo
from dsp_lab.hosts import render_float32
from dsp_lab.metrics import rms
from dsp_lab.provenance import sha256, write_json
from dsp_lab.waveform import compare, stats
from dsp_lab.workspace import audio_workspace, run_case


HERE = Path(__file__).resolve().parent
DROP = HERE.parent
REPO = DROP.parents[2]
OWN = REPO/'evidence/blocked-pitch/dropout42'
SEED = HERE/'PROSPECTIVE_PLAN.json'
SEED_SHA = '70b021843395635edde53703726ee04870e6a8c35d975cbee840f4f797db85fe'
NATIVE = DROP/'parabolic47-native01/native47.py'
NATIVE_SHA = '73427f4527e6b95f21a87543a2bc14e0532804645602c93f71d8d29e6a5f2c81'
REFERENCE_RESULT = OWN/'reference48-capture-run02/result.json'
PRIVATE = Path('/private/tmp/voxshift-sdk48-active01')
RATE, BLOCK = 44100, 128
GAIN = 0.707945704460144
INPUT_FIELDS = ('frames', 'body_frames', 'old_transport_frames',
                'decoded_f32_sha256', 'body_decoded_f32_sha256',
                'old_transport_prefix_decoded_f32_sha256',
                'suffix_decoded_f32_sha256', 'suffix_all_zero')


def bindings(reference_result):
    if Path(reference_result).absolute() != REFERENCE_RESULT.absolute():
        raise ValueError('Only the explicitly successful reference48 run02 may be bound')
    # Reject missing/failed/partial results before imports of consumer helpers.
    actual = json.loads(REFERENCE_RESULT.read_text())
    if (actual.get('schema') != 'voxshift-reference48-capture-v1'
            or actual.get('status') != 'all8_reference_only_captures_complete_no_candidate_pairing'
            or len(actual.get('cases', [])) != 8 or not actual.get('owned_scratch_removed')):
        raise ValueError('Complete successful actual reference run02 required; failed run01 is not a substitute')
    if sha256(SEED) != SEED_SHA or sha256(NATIVE) != NATIVE_SHA:
        raise ValueError('Frozen SDK proposal/native47 decoder source changed')
    spec = importlib.util.spec_from_file_location('sdk48_frozen_native47', NATIVE)
    native = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = native
    spec.loader.exec_module(native)
    require, identity = native.require, native.identity
    seed = json.loads(SEED.read_text())
    require(not PRIVATE.exists(), 'SDK cache must be new; prepare never creates it')
    require(identity(actual['plan']['path']) == actual['plan'], 'Actual reference plan changed')
    reference_plan = json.loads(Path(actual['plan']['path']).read_text())
    require(reference_plan['schema'] == 'voxshift-reference48-executable-source-plan-v1',
            'Reviewed exact reference plan schema required')
    require(identity(reference_plan['recipe']['path']) == reference_plan['recipe'],
            'Actual reference recipe changed')
    for bound in reference_plan['sources']:
        require(identity(bound['path']) == bound, 'Reference transitive source changed')
    reference = native.load(Path(reference_plan['recipe']['path']), 'sdk48_frozen_reference_recipe')
    require(reference.NATIVE == NATIVE and reference.NATIVE_SHA == NATIVE_SHA,
            'Reference/native47 source identity differs')
    g, _, _ = native.helpers()
    require(g.old.tools() == reference_plan['environment']['coordinator'],
            'Use the unchanged qualified a788 coordinator')
    require(identity(sys.executable) == reference_plan['environment']['coordinator_python']
            and {name: metadata.version(name) for name in ('numpy', 'scipy')}
            == reference_plan['environment']['coordinator_versions'],
            'Coordinator interpreter/dependencies differ from input freeze')
    freeze_path = REFERENCE_RESULT.parent/'input-freeze.json'
    freeze = json.loads(freeze_path.read_text())
    require(freeze['all_frozen_before_first_host_load'] is True
            and freeze['prepared_media_outside_git'] is True
            and freeze['environment'] == reference_plan['environment']
            and freeze['full_bundle_sha256'] == reference_plan['reference']['full_bundle_sha256'],
            'Actual reference input-freeze/environment/bundle differs')
    frozen_inputs = {Path(row['path']).stem: row for row in freeze['inputs']}
    require(set(frozen_inputs) == {'calibration', 'splice-04', 'splice-06'}
            and len(freeze['inputs']) == 3, 'All three distinct frozen prepared inputs required')
    require([row['id'] for row in actual['cases']] == [row['id'] for row in reference_plan['cases']],
            'Exact eight reference captures and ordering required')
    reference_rows, manifests = {}, []
    for row, declared in zip(actual['cases'], reference_plan['cases'], strict=True):
        require(row['status'] == 'complete_reference_only_no_candidate_pair'
                and row['returncode'] == 0 and row['input'] == frozen_inputs[declared['input_id']]
                and row['settings'] == freeze['settings'][row['id']],
                'Completed reference case/source/control freeze required')
        path = REFERENCE_RESULT.parent/row['id'].replace('/', '-')/'manifest.json'
        manifest = json.loads(path.read_text())
        require(manifest['status'] == 'captured' and manifest['sample_rate'] == RATE
                and manifest['block_size'] == BLOCK and manifest['reset'] is False
                and manifest['host_latency_compensation'] is False
                and manifest['normalization'] == 'none' and manifest['parameter_atol'] == 1.e-6
                and manifest['settings'] == declared['controls']
                and manifest['input']['sha256'] == row['input']['wav']['sha256']
                and manifest['plugin_sha256'] == freeze['full_bundle_sha256']
                and manifest['dsp_lab']['source_commit'] == reference_plan['environment']['host_pin'],
                'Successful raw reference manifest differs')
        for name, wanted in declared['controls'].items():
            accepted = manifest['readback'][name]
            require((type(accepted) is type(wanted) and accepted == wanted)
                    if isinstance(wanted, (bool, str)) else
                    (math.isfinite(float(accepted)) and math.isclose(accepted, wanted, rel_tol=0., abs_tol=1.e-6)),
                    'Reference physical readback differs')
        require(row['views']['raw_trim0_offset0']['frames'] == row['input']['frames'],
                'Complete reference support required')
        reference_rows[row['id']] = row
        manifests.append(identity(path))
    require(actual['private_cache']['root'] == str(reference.PRIVATE)
            and actual['private_cache']['active_fixture_retained'] is True
            and len(actual['private_cache']['retained_raw_voice']) == 4,
            'Successful four-file raw reference cache required')
    for case in seed['cases']:
        row = reference_rows[case['reference_case']]
        require(row['input'] == frozen_inputs[case['input_id']], 'Matched case input differs')
        if case['input_id'] != 'calibration':
            retained = row['retained_raw_voice']
            manifest_path = REFERENCE_RESULT.parent/row['id'].replace('/', '-')/'manifest.json'
            retained_manifest = json.loads(manifest_path.read_text())
            require(retained in actual['private_cache']['retained_raw_voice']
                    and retained['byte_exact_raw_trim0'] is True
                    and retained['capture_manifest'] in manifests
                    and retained['prepared_input'] == row['input']
                    and retained['controls'] == next(c['controls'] for c in reference_plan['cases'] if c['id'] == row['id'])
                    and retained['readback'] == retained_manifest['readback']
                    and retained['file']['sha256'] == retained_manifest['output']['sha256']
                    and retained['decoded_f32_sha256'] == row['views']['raw_trim0_offset0']['decoded_f32_sha256'],
                    'Retained raw reference lineage differs')
    for bound in seed['artifacts'].values():
        require(identity(bound['path']) == bound, 'Retained original SDK artifact changed')
    for name in ('baseline_record', 'splice_plan', 'native47_result', 'source_fixture_plan'):
        require(identity(seed[name]['path']) == seed[name], 'Frozen original SDK source/receipt changed')
    fixed = [SEED, NATIVE, Path(__file__), freeze_path, REFERENCE_RESULT,
             Path(actual['plan']['path']), Path(reference_plan['recipe']['path'])]
    fixed += [Path(p['path']) for p in reference_plan['sources']]
    fixed += [Path(seed[name]['path']) for name in
              ('baseline_record', 'splice_plan', 'native47_result', 'source_fixture_plan')]
    shared = [Path(sys.modules[function.__module__].__file__) for function in
              (read_float32_stereo, render_float32, rms, compare, stats, audio_workspace, run_case)]
    return native, g, reference, seed, reference_plan, actual, frozen_inputs, reference_rows, {
        'reference_result': identity(REFERENCE_RESULT), 'reference_input_freeze': identity(freeze_path),
        'reference_plan': actual['plan'], 'reference_manifests': manifests,
        'sources': [identity(path) for path in sorted(set(fixed+shared))],
        'coordinator': g.old.tools(),
    }


def prepare(args):
    native, g, reference, seed, reference_plan, actual, inputs, rows, bound = bindings(args.reference_result)
    g.old.require(np.float32(GAIN).tobytes().hex() == 'ee3b353f', 'Fixed accepted Float gain differs')
    out = g.old.output(args.output)
    plan = dict(schema='voxshift-sdk48-executable-plan-v1', status='metadata_frozen_not_rendered',
        recipe=native.identity(__file__), bindings=bound, artifacts=seed['artifacts'],
        inputs=inputs, fixtures=reference_plan['fixtures'], cases=seed['cases'],
        reference_plan=actual['plan'], reference_retained=[rows[c['reference_case']]['retained_raw_voice']
            for c in seed['cases'] if c['input_id'] != 'calibration'],
        sample_rate=RATE, block=BLOCK, program=0, timed=False,
        transport=seed['existing_call_contract'], gain=seed['gain_policy'],
        prefix_policy=seed['Drive15_prefix_gate'], calibration=seed['neutral_calibration'],
        pairing=seed['pairing_gate'], retention=seed['retention'], bounds=seed['bounds'],
        outer_receipt='Root invokes complete execute through shared run_case(timeout=180,capture_output=True,text=True). An outer hard-timeout handler owns any cleanup the killed Python process cannot perform.',
        preparation=dict(metadata_and_own_artifact_hashes_only=True, private_audio_decoded=False,
            SDK_or_reference_host_loaded=False, current_repository_HEAD_selects_binary=False),
        root_review_required=True, quality_or_listening_acceptance=False, device_action=False)
    shutil.copyfile(__file__, out/'sdk48.used.py')
    write_json(out/'plan.json', plan)
    print(json.dumps(dict(status=plan['status'], plan=native.identity(out/'plan.json'))))


def execute(args):
    native, g, reference, seed, reference_plan, actual, inputs, rows, bound = bindings(REFERENCE_RESULT)
    old, require = g.old, g.old.require
    plan_id, plan = old.read_bound(args.plan)
    require(plan_id['sha256'] == args.reviewed_plan_sha and native.identity(__file__) == plan['recipe']
            and plan['schema'] == 'voxshift-sdk48-executable-plan-v1' and plan['bindings'] == bound
            and plan['artifacts'] == seed['artifacts'] and plan['cases'] == seed['cases']
            and plan['inputs'] == inputs and len(plan['cases']) == 5,
            'Exact successful-reference/source/artifact plan and root review required')
    require(not PRIVATE.exists(), 'Never overwrite an active SDK cache')
    out = old.output(args.output)
    report = dict(schema='voxshift-sdk48-counterpart-result-v1', status='started', plan=plan_id,
        cases=[], pairs=[], all5_source_gates_passed=False, voice_pairing_qualified=False,
        quality_or_listening_acceptance=False, device_action=False, timing_scored=False,
        private_cache=dict(root=str(PRIVATE), created_by_this_phase=False, retained_raw_voice=[]),
        scratch_workspaces=[], owned_scratch_removed=False)
    previous_core = resource.getrlimit(resource.RLIMIT_CORE)
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, previous_core[1]))
        # Verify the four existing reference files without changing their cache.
        for retained in plan['reference_retained']:
            path = Path(retained['file']['path'])
            require(path.is_file() and not path.is_symlink() and native.identity(path) == retained['file'],
                    'Live raw reference file differs from the successful actual receipt')
        PRIVATE.mkdir(mode=0o700)
        report['private_cache']['created_by_this_phase'] = True
        PRIVATE.chmod(0o700)
        with audio_workspace() as scratch:
            report['scratch_workspaces'].append(str(scratch))
            prepared = {}
            for name, frozen in inputs.items():
                if name == 'calibration':
                    samples = reference.calibration()
                else:
                    fixture = next(f for f in plan['fixtures'] if f['id'] == name)
                    source = native.source_audio(fixture, g)
                    samples = np.pad(source, ((0, 44100+(-(len(source)+44100)) % BLOCK), (0, 0)))
                    del source
                path = scratch/(name+'.wav')
                wavfile.write(path, RATE, samples)
                decoded = read_float32_stereo(path, RATE)
                proof = dict(frames=len(decoded), body_frames=frozen['body_frames'],
                    old_transport_frames=frozen['old_transport_frames'],
                    decoded_f32_sha256=old.decoded_hash(decoded),
                    body_decoded_f32_sha256=old.decoded_hash(decoded[:frozen['body_frames']]),
                    old_transport_prefix_decoded_f32_sha256=old.decoded_hash(decoded[:frozen['old_transport_frames']]),
                    suffix_decoded_f32_sha256=old.decoded_hash(decoded[frozen['body_frames']:]),
                    suffix_all_zero=not bool(np.any(decoded[frozen['body_frames']:])))
                require(np.array_equal(decoded, samples) and all(proof[k] == frozen[k] for k in INPUT_FIELDS)
                        and sha256(path) == frozen['wav']['sha256']
                        and path.stat().st_size == frozen['wav']['bytes'],
                        'Complete regenerated reference WAV/PCM/body/old-prefix/suffix identity differs')
                prepared[name] = dict(path=str(path), proof=proof, wav=native.identity(path))
                del samples, decoded
            write_json(out/'input-freeze.json', dict(reference=plan['bindings']['reference_input_freeze'],
                prepared=prepared, all_frozen_before_first_SDK=True))
            for case in plan['cases']:
                for artifact in plan['artifacts'].values():
                    require(native.identity(artifact['path']) == artifact, 'SDK artifact changed before capture')
                c = case['physical']
                meta_path = scratch/(case['id'].replace('/', '-')+'-sdk.json')
                source = read_float32_stereo(prepared[case['input_id']]['path'], RATE)
                require(old.decoded_hash(source) == inputs[case['input_id']]['decoded_f32_sha256'],
                        'Frozen input changed before SDK child')
                argv = [plan['artifacts']['probe']['path'], plan['artifacts']['library']['path'],
                    str(RATE), str(BLOCK), str(meta_path), str(c['Pitch']), str(c['Formant']), '0',
                    str(c['Drive']), str(c['Mode']), str(c['Mix']), str(c['Bypass']), str(c['Link']), str(c['Output'])]
                row = dict(id=case['id'], status='started', argv=argv, input=prepared[case['input_id']],
                    physical_controls=c, reference_case=case['reference_case'])
                report['cases'].append(row)
                try:
                    output = render_float32(argv, source, timeout=20)
                    meta = json.loads(meta_path.read_text())
                    callbacks = len(source)//BLOCK
                    require(output.shape == source.shape and meta['schema'] ==
                        'voxshift-software-alternative-static-controls-telemetry-v1'
                        and meta['rate'] == RATE and meta['block'] == BLOCK and meta['frames'] == len(source)
                        and meta['timed'] is False and meta['latency_samples'] == 0,
                        'Complete fixed-role actual SDK metadata/shape differs')
                    accepted = np.asarray(meta['normalized_controls'], dtype='<f4')
                    expected = np.asarray(case['expected_normalized_f32'], dtype='<f4')
                    require(accepted.shape == (8,) and accepted.tobytes() == expected.tobytes(),
                            'Exact accepted Float SDK control bits differ')
                    fp = meta['fp_environment']
                    snapshots = [fp[name] for name in ('setup_before_load', 'preloop_after_prepare',
                                                       'postloop_before_controls_and_close')]
                    require(fp['all_observed_round_to_nearest'] is True
                            and fp['observed_caller_fpcr_preserved'] is True
                            and all(s['round_to_nearest'] is True and s['fpcr_available'] is True for s in snapshots)
                            and len({s['rounding'] for s in snapshots}) == 1
                            and len({s['fpcr_hex'] for s in snapshots}) == 1,
                            'Caller RNE/FPCR metadata differs; no in-callback FP inference is made')
                    require(len(meta['callbacks']) == callbacks
                            and all(r == [0, 0, -1, -1] for r in meta['callbacks'])
                            and len(meta['cpu_boundaries']) == callbacks
                            and all(r == [-1, -1] for r in meta['cpu_boundaries']),
                            'Timing must remain disabled for every actual SDK callback')
                    row['metadata'] = {k: v for k, v in meta.items() if k not in ('callbacks', 'cpu_boundaries')}
                    row['disabled_timing_callback_rows_verified'] = callbacks
                    row['complete_output_decoded_f32_sha256'] = old.decoded_hash(output)
                    if case['old_output_hash'] is not None:
                        count = inputs[case['input_id']]['old_transport_frames']
                        prefix = old.decoded_hash(output[:count])
                        require(prefix == case['old_output_hash'], 'Drive15 entire original transport prefix differs')
                        row['historical_Drive15_prefix'] = dict(frames=count, sha256=prefix, exact=True)
                    row['complete_output'] = stats(output.astype(np.float64))
                    if case['input_id'] == 'calibration':
                        row['actual_sdk_impulse_observation'] = reference.impulse_observation(output)
                        row['matched_reference_impulse_observation'] = rows['cal-neutral']['impulse_observation_raw']
                        row['reference_reported_latency'] = rows['cal-neutral']['reported_latency_samples_after_prepared_processing']
                        row['no_measured_delay_assertion_or_offset'] = True
                    else:
                        destination = PRIVATE/(case['id'].replace('/', '-')+'.wav')
                        require(not destination.exists(), 'Never overwrite an SDK voice capture')
                        wavfile.write(destination, RATE, output)
                        destination.chmod(0o600)
                        check = read_float32_stereo(destination, RATE)
                        require(check.shape == output.shape and old.decoded_hash(check) == old.decoded_hash(output),
                                'Raw retained SDK Float32 WAV roundtrip differs')
                        row['retained_raw_voice'] = dict(file=native.identity(destination),
                            decoded_f32_sha256=old.decoded_hash(check), frames=len(check),
                            reference_case=case['reference_case'], input=row['input'], controls=c,
                            normalized_controls=meta['normalized_controls'], fixed_gain_applied_to_SDK=False)
                        report['private_cache']['retained_raw_voice'].append(row['retained_raw_voice'])
                        del check
                    row['status'] = 'complete_all_source_metadata_FP_shape_hash_gates'
                    del source, output
                except BaseException as error:
                    row.update(status='failed_stop_new_launches', error_type=type(error).__name__, error=str(error))
                    if meta_path.is_file() and 'metadata' not in row:
                        row['metadata_text'] = meta_path.read_text(errors='replace')[:16384]
                    raise
                finally:
                    write_json(out/(case['id'].replace('/', '-')+'-result.json'), row)
                    write_json(out/'result.json', report)
            require(len(report['cases']) == 5 and all(row['status'] ==
                'complete_all_source_metadata_FP_shape_hash_gates' for row in report['cases']),
                'All five SDK cases must pass before any cross-plugin metrics')
            report['all5_source_gates_passed'] = True
            for case in plan['cases'][1:]:
                sdk_row = next(row for row in report['cases'] if row['id'] == case['id'])
                retained = sdk_row['retained_raw_voice']
                reference_row = rows[case['reference_case']]
                raw_reference = reference_row['retained_raw_voice']
                require(native.identity(raw_reference['file']['path']) == raw_reference['file']
                        and native.identity(retained['file']['path']) == retained['file'],
                        'Raw pair file changed after capture/source gates')
                sdk = read_float32_stereo(retained['file']['path'], RATE)
                raw = read_float32_stereo(raw_reference['file']['path'], RATE)
                require(sdk.shape == raw.shape == (inputs[case['input_id']]['frames'], 2)
                        and old.decoded_hash(sdk) == retained['decoded_f32_sha256']
                        and old.decoded_hash(raw) == raw_reference['decoded_f32_sha256'],
                        'Complete raw voice pair PCM/shape differs from validated captures')
                fixed = np.multiply(raw, np.float32(GAIN), dtype=np.float32)
                pair = dict(id=case['id'], input=inputs[case['input_id']], offset_frames=0,
                    raw_reference_trim0=compare(raw.astype(np.float64), sdk.astype(np.float64), RATE, 0),
                    fixed_accepted_Float_gain_reference=compare(fixed.astype(np.float64), sdk.astype(np.float64), RATE, 0),
                    reference_fixed_gain=GAIN, fixed_reference_view_f32_sha256=old.decoded_hash(fixed),
                    fitted_gain=False, fitted_delay=False, raw_reference_unchanged=True,
                    quality_or_listening_acceptance=False)
                report['pairs'].append(pair)
                del sdk, raw, fixed
            require(len(report['pairs']) == 4 and len(report['private_cache']['retained_raw_voice']) == 4
                    and {p.name for p in PRIVATE.iterdir()} == set(plan['retention']['files'])
                    and PRIVATE.stat().st_mode & 0o777 == 0o700
                    and all(p.is_file() and not p.is_symlink() and p.stat().st_mode & 0o777 == 0o600
                            for p in PRIVATE.iterdir()),
                    'Exactly four complete raw SDK voice files in private mode0700 root required')
            report.update(status='all5_SDK_captures_and4_raw_fixed_reference_pairs_complete',
                          voice_pairing_qualified=True)
    except BaseException as error:
        report.update(status='failure_retained_stop_no_retry', error_type=type(error).__name__, error=str(error))
        raise
    finally:
        resource.setrlimit(resource.RLIMIT_CORE, previous_core)
        report['owned_scratch_removed'] = all(not Path(p).exists() for p in report['scratch_workspaces'])
        if report['private_cache']['created_by_this_phase'] and report['status'] != 'all5_SDK_captures_and4_raw_fixed_reference_pairs_complete':
            try:
                shutil.rmtree(PRIVATE)
            except OSError as error:
                report['private_cache']['partial_cache_cleanup_error'] = str(error)
            report['private_cache']['partial_cache_removed'] = not PRIVATE.exists()
        else:
            report['private_cache']['active_fixture_retained'] = report['status'] == 'all5_SDK_captures_and4_raw_fixed_reference_pairs_complete'
        write_json(out/'result.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--reference-result', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('execute')
    p.add_argument('--plan', type=Path, required=True)
    p.add_argument('--reviewed-plan-sha', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.flags.optimize:
        raise ValueError('Use the qualified isolated -I -B coordinator without -O')
    (prepare if args.command == 'prepare' else execute)(args)


if __name__ == '__main__':
    main()
