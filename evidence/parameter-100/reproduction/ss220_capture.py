"""Execute the predeclared P100 SS220 supplement through the frozen core.

Only the target-specific seven Drive states, SS220 input recipe and feature
interpreter live here. DSP Lab and the existing core own hosting, archive
validation, file I/O/provenance and resource guards. All outputs are retained.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100 as core
import parameter100_drive as drive
from scipy.io import wavfile

PARENT_SHA = '8e1f36793a78a7abd33cf4f00e5cc59407b7bf49ef15116d1a3231c5557faba1'
BASELINE_SHA = 'b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3'


def prepare(destination):
    if destination.exists():
        raise FileExistsError(destination)
    source = drive.supplement_fixture()
    parent = core.read('/private/tmp/voxshift-p100-final-plan.json')
    rows = [{'id': 'SS220-D' + str(value), 'profile': drive.SS220_ID,
             'controls': core.controls({**parent['policy']['defaults'], 'Drive': value})}
            for value in drive.DRIVE_PERCENT]
    plan = {'parent': {'path': '/private/tmp/voxshift-p100-final-plan.json', 'sha256': PARENT_SHA},
            'baseline': {'path': '/private/tmp/voxshift-p100-runs/baseline-001/report.json', 'sha256': BASELINE_SHA},
            'source_records': [core.record(__file__), core.record(drive.__file__)],
            'recipe': drive.supplement_spec(),
            'input_pcm_sha256': hashlib.sha256(source.astype('<f4').tobytes()).hexdigest(),
            'rows': rows, 'planned_audio_outputs': 14,
            'retention': 'All input/output audio, manifests, configs, measurements and failures retained; no retries.'}
    core.write_json(destination, plan)
    return core.sha256(destination)


def execute(plan_path, plan_sha, authorization, output):
    plan = core.read(core.checked_file({'path': str(plan_path), 'sha256': plan_sha}))
    permission = core.read(authorization)
    if permission.get('supplement_plan_sha256') != plan_sha or permission.get('scope') != 'SS220-only-14-retained-outputs':
        raise ValueError('Exact SS220-only root authorization required')
    baseline = core.read(core.checked_file(plan['baseline']))
    if baseline['status'] != 'complete_measured_baseline':
        raise ValueError('Complete frozen baseline required')
    for item in plan['source_records']:
        core.checked_file(item)
    parent = core.preflight(plan['parent']['path'], PARENT_SHA, output, authorization, 'baseline')
    source = drive.supplement_fixture()
    if drive.supplement_spec() != plan['recipe'] or hashlib.sha256(source.astype('<f4').tobytes()).hexdigest() != plan['input_pcm_sha256']:
        raise ValueError('Prospective SS220 source changed')
    output.mkdir()
    for folder in ('inputs', 'configs', 'logs', 'native', 'reference'):
        (output / folder).mkdir()
    input_path = output / 'inputs/SS220.wav'
    wavfile.write(input_path, parent['policy']['sample_rate'], source)
    if core.read_float32_stereo(input_path, 48000).tobytes() != source.tobytes():
        raise ValueError('Independent input WAV read differs')
    report = {'schema': 'voxshift-p100-ss220-retained-supplement-v1', 'status': 'running',
              'execution_backend': 'normal_licensed_interfaces', 'supplement_plan_sha256': plan_sha,
              'parent_plan_sha256': PARENT_SHA, 'baseline_report_sha256': BASELINE_SHA,
              'input': core.record(input_path), 'recipe': plan['recipe'], 'captures': {},
              'completed_audio_outputs': 0, 'current_case': None, 'successful_retries': 0,
              'sonic_identity_verdict': None}
    core.write_json(output / 'report.json', report)
    try:
        for processor in ('reference', 'native'):
            report['captures'][processor] = []
            delay = baseline['calibrations'][processor]['neutral']['impulse_peak_delay_samples_per_channel'][0]
            for row in plan['rows']:
                report['current_case'] = [processor, row['id']]
                captured = core._capture(processor, row, source, input_path, output, parent,
                                         core._native_runner, core._reference_runner)
                if captured['status'] != 'captured':
                    raise ValueError('SS220 state unavailable; no retry')
                audio = core.read_float32_stereo(core.checked_file(captured['output']), 48000)
                measurements = {view: drive.measure_supplement(audio, parent['policy'], neutral_delay=offset)
                                for view, offset in [('raw', 0), ('fixed_neutral_time', delay)]}
                second = core.read_float32_stereo(core.checked_file(captured['output']), 48000)
                recomputed = {view: drive.measure_supplement(second, parent['policy'], neutral_delay=offset)
                              for view, offset in [('raw', 0), ('fixed_neutral_time', delay)]}
                if audio.tobytes() != second.tobytes() or measurements != recomputed:
                    raise ValueError('Independent second SS220 WAV read/features differ')
                case = Path(captured['output']['path']).parent
                core.write_json(case / 'measurements.json', measurements)
                captured.update(measurement=core.record(case / 'measurements.json'),
                                independent_second_read_and_feature_recomputation=True)
                report['captures'][processor].append(captured)
                report['completed_audio_outputs'] += 1
                core.write_json(output / 'report.json', report)
        for item in [*plan['source_records'], plan['parent'], plan['baseline'], parent['runtime'],
                     *parent['source_records'], *parent['build_records'],
                     *core.read(parent['runtime']['path'])['guard_records']]:
            core.checked_file(item)
        if core.bundle_hashes(parent['reference']['path']) != parent['reference']['bundle_sha256']:
            raise ValueError('Reference bundle changed')
        core._guard(parent, output)
        report.update(status='complete_measured_ss220_supplement', current_case=None,
                      all_accessible_audio_retained=True, source_runtime_inputs_unchanged=True)
        core.write_json(output / 'report.json', report)
        return report['status']
    except BaseException as error:
        report.update(status='failed_unrankable_no_retry', error={'type': type(error).__name__,
                      'message': str(error), 'traceback': traceback.format_exc()})
        core.write_json(output / 'failure.json', report)
        core.write_json(output / 'report.json', report)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prepare', 'execute'))
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--plan-sha')
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    print(json.dumps({'plan_sha256': prepare(args.plan)} if args.mode == 'prepare' else
                     {'status': execute(args.plan, args.plan_sha, args.authorization, args.output)}))
