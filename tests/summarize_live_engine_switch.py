"""Publish finite, privacy-filtered scalar evidence for the Live engine switch.

Reads completed local reports only. No build, DSP, audio decode or plugin load.
"""
from pathlib import Path
import json

from dsp_lab.provenance import sha256, write_json

ROOT = Path(__file__).resolve().parents[1]
OWN = ROOT/'evidence/live-engine-switch'


def record(relative):
    path = ROOT/relative
    return dict(path=relative,sha256=sha256(path),bytes=path.stat().st_size)


def read(relative):
    return json.loads((ROOT/relative).read_text())


def main():
    routing_path = 'evidence/live-switch/native-routing01/result.json'
    preservation_path = 'evidence/live-switch/studio-wrapper-preservation01/result.json'
    extra_path = 'evidence/live-switch/native-routing02/result.json'
    tone_path = 'evidence/live-switch/pitch-response01/summary.json'
    routing, preservation, extra, tones = map(read, (routing_path,preservation_path,extra_path,tone_path))
    failed = read('evidence/live-engine-switch/formats01/result.json')
    formats = read('evidence/live-engine-switch/formats02/result.json')
    assert routing['passed'] and preservation['passed'] and extra['passed'] and tones['passed'] and formats['passed']
    assert failed['status'] == 'failed_or_incomplete_retained'
    unit = (OWN/'unit-suite.log').read_text()
    assert 'Ran 323 tests' in unit and 'OK (skipped=42)' in unit
    host = read('measurements/vst3-host/20261230T001049.928344Z/summary.json')
    assert host['status'] == 'passed' and len(host['test_methods']) == 6
    pin = []
    for label in ('default','fp-off'):
        for row in read('evidence/live-engine-switch/runtime-pin-'+label+'.json')['comparisons']:
            assert row['equal']
            pin.append(dict(FP=label,profile=row['profile'],equal=True,bytes_per_variant=row['variants'][0]['bytes']))
    paths = [routing_path,preservation_path,extra_path,tone_path,
        'evidence/live-engine-switch/formats01/result.json',
        'evidence/live-engine-switch/formats02/result.json',
        'evidence/live-engine-switch/unit-suite.log',
        'evidence/live-engine-switch/runtime-pin-default.json',
        'evidence/live-engine-switch/runtime-pin-fp-off.json',
        'measurements/vst3-host/20261230T001049.928344Z/summary.json']
    summary = dict(schema='voxshift-live-engine-switch-public-v1',
        contract=dict(live_off='Studio fixed-delay DSP',live_off_samples=2048,
            live_on='Adaptive rolling DSP',live_on_fixed_queue_samples=0,
            default_live=False,native_live_index=13,vst3_live_index=8,
            native_latency_API=2,state_version=4,parameter_IDs_preserved=True,
            selection='Once per callback, reset incoming prepared engine, tick only selected engine',
            history_handoff='Hard timeline switch; no crossfade that mixes delayed audio into Live'),
        tools=routing['tools'],wrapper_sha256=sha256(ROOT/'plugins/VoxShift/src/VoxShift.cpp'),
        shared_pin_preservation=pin,
        native_routing=[dict(FP=row['FP'],**row['observation']) for row in routing['runs']],
        studio_wrapper_preservation=[dict(FP=row['FP'],equal=row['report']['equal'],
            bytes_per_variant=row['report']['variants'][0]['bytes']) for row in preservation['studio_preservation']],
        extra_native_contracts=[dict(FP=row['FP'],**row['observation']) for row in extra['runs']],
        steady_pitch_response=dict(captures=tones['captures'],passed=tones['passed'],cases=tones['cases'],
            sample_rate=44100,block_frames=128,source_fundamental_hz=220.,
            late_window_seconds_after_voiced_onset=[1.,1.5],limit_cents=25.,
            scope='Two steady synthetic captures; not acquisition time or general vocal accuracy'),
        formats=dict(native_compiled=True,ARM32_compiled=True,ARM64_compiled=True,
            ARM_executed=False,arm_binary_identities=failed['arm_binaries'],
            vst3_built=True,JUCE='8.0.12',ctest_adapter_passed=True,
            actual_host_methods=host['test_methods'],actual_host_static_exact_pairs=81,
            no_hardware_or_listening_claim=True),
        unit_suite=dict(run=323,skipped=42,passed=281,
            actual_host_tests='Six methods separately executed in formats02; not counted from discovery skips'),
        retained_setup_failure=dict(attempt='formats01',stage='JUCE juceaide CMake configuration',
            reason='Local compiler could not locate algorithm; before VST3 build or audio tests',
            native_and_ARM_builds_had_passed=True,
            continuation='formats02 supplies selected SDK libc++ path to nested CMake environment; only native rebuilt, ARM not repeated'),
        cleanup=dict(all_workspaces_removed=all(row.get('owned_workspace_removed',False) for row in
            (routing,preservation,extra,failed,formats)) and tones['workspace_removed'],
            all_workspaces_physically_absent=all(not Path(row['owned_workspace']).exists() for row in
                (routing,preservation,extra,failed,formats)) and tones['workspace_absent'],
            generated_audio_or_build_bulk_retained=False,
            retained='Scalar reports/logs, exact executed source archives and reproducible source; environments/toolchains preserved'),
        source_preservation_reference=preservation['frozen_studio_reference'],
        provenance=[record(path) for path in paths],
        limits=['Zero fixed audio queue is not zero pitch acquisition or physical monitoring latency',
            'Native controlled-stack check is macOS, not proof of MPC loading at every host stack size',
            'No MPC installation, ARM execution, user-project scheduler, callback deadline or zero-miss acceptance',
            'Hard engine handoff may interrupt sound; use Live choice before performance',
            'Current correction requires confirmed source pitch >=110Hz; startup/lower/uncertain input can release to current full-band audio',
            'Existing adaptive tracking, pulsing and reference-difference failures remain unresolved'])
    assert summary['cleanup']['all_workspaces_removed'] and summary['cleanup']['all_workspaces_physically_absent']
    write_json(OWN/'summary.json',summary)


if __name__ == '__main__':
    main()
