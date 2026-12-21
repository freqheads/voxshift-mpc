"""Compose the predeclared Drive transient protocol using the unchanged core."""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'comparison'))
import parameter100 as core

EVIDENCE = ROOT / 'evidence/parameter-100'
PARENT = Path('/private/tmp/voxshift-p100-final-plan.json')
PARENT_SHA = '8e1f36793a78a7abd33cf4f00e5cc59407b7bf49ef15116d1a3231c5557faba1'
PROTOCOL = EVIDENCE / 'agent034-transient-protocol.json'
PLAN = Path('/private/tmp/voxshift-p100-agent034-transient-plan.json')


def prepare():
    for path in (PROTOCOL, PLAN):
        if path.exists():
            raise FileExistsError(path)
    parent = core.read(core.checked_file({'path': str(PARENT), 'sha256': PARENT_SHA}))
    original = core.read(core.checked_file(parent['protocol']))
    policy = copy.deepcopy(original)
    profiles = {}
    for name, amplitude in [('TP025', .25), ('TN025', -.25), ('TP001', .001), ('TN001', -.001)]:
        profiles[name] = {'kind': 'impulse', 'frames': 156000, 'impulse_frame': 12000,
                          'amplitudes': [amplitude, amplitude]}
    policy.update(schema='voxshift-p100-drive-transient-protocol-v1',
                  status='adopted_before_first_signal_capture',
                  natural_primary_ids=[], natural_anchor_case_ids=[])
    policy['profiles'] = {**profiles, **{key: original['profiles'][key] for key in ('IMPULSE', 'ZERO')}}
    policy['cases'] = [{'id': f'transient-drive-{value}', 'family': 'DriveTransient',
                        'profiles': list(profiles),
                        'controls': {**policy['defaults'], 'Drive': value}}
                       for value in (0, 50, 100)]
    policy['counts'] = {'distinct_native_sonic': 12, 'distinct_reference_sonic': 12, 'auxiliary_native': 0}
    policy['agent034_prospective'] = {
        'objective': 'Measure input-amplitude-dependent nonlinear transient responses at Drive0/50/100 to investigate the recovery discrepancy in agent036. Baseline descriptor study; no LTI impulse-response, sonic-equivalence or listening claim.',
        'parent_protocol_sha256': parent['protocol']['sha256'],
        'native_candidate': 'C011-tracker; existing binary, no source changes',
        'retained_outputs': {'native_sonic': 12, 'reference_sonic': 12,
                             'fresh_calibration_silence': 10, 'total': 34, 'auxiliary': 0},
        'reference_controls': 'Drive0/5/10 reference units; other controls exactly mapped from explicit native defaults by unchanged reference_controls.',
        'lifecycle': 'Unchanged capture_baseline: fresh process and backend instance per physical case, program/default and setter order from adopted core; no reuse, normalization, reported-latency compensation or retries.',
        'calibration': 'Four original impulse contexts and neutral ZERO per processor explicitly repeated by unchanged core; one fresh neutral impulse peak delay per processor used for all own transient descriptors. Both channel peak delays retained; channel0 offset shared exactly as core.',
        'original_core_measurements': 'Keep unchanged raw and fixed-neutral-time full levels, pitch alternatives and original H-source-time window36000..96000; this window is valid inside156000frames. These late-window features are incidental and do not replace the whole-transient analysis.',
        'time_axis': 'Raw sample index retained. For fixed-neutral-time descriptors t=(sample_index-12000-neutral_calibration_delay)/48000. Negative-time startup remains retained and described separately; no per-case fitted alignment.',
        'whole_transient_segment': 'All samples from fixed neutral-time0 through end of each complete156000frame output, no adaptive activity mask or subtraction of silence. Pre-zero samples described separately.',
        'channelwise_scalars': ['raw full-record DC/RMS/peak and clipping counts',
            'signed peak and absolute-peak time in whole transient relative to common neutral offset',
            'sum(y^2)/sample_rate in whole transient, energy centroid integral(t*y^2)/integral(y^2), energy quantile times at50/90/99percent; zero-energy values null',
            'remaining energy fractions at10/25/50/100/250/500/1000/2000ms, normalized only as a labeled descriptor by own whole-transient energy; raw energy retained',
            'signed DC, RMS, peak and energy in fixed post-zero windows0..10,10..25,25..50,50..100,100..250,250..500,500..1000,1000..2000ms and final500ms',
            'pre-zero whole startup DC/RMS/peak/energy and final100ms-before-zero DC/RMS/peak/energy'],
        'envelope': 'Complete nonoverlapping480frame(10ms) bins from raw frame0 through end, preserving final partial bin; per-bin channelwise DC/RMS/peak/energy and exact raw/fixed times retained locally. No smoothing or fitted exponential time constant.',
        'polarity_decomposition': 'For each processor, Drive and absolute input amplitude, use full raw time-coincident arrays yplus and yminus. odd=(yplus-yminus)/2 and even=(yplus+yminus)/2; retain both raw polarities, signed components and same whole-transient/window/envelope descriptors locally. Shared startup/DC appears in even and can contaminate small-amplitude results; this is a polarity diagnostic, not subtraction for a generic parity score. No processor-to-processor raw-audio subtraction.',
        'amplitude_diagnostic': 'Compare raw and polarity-component energy/peak/centroid/window scalars between0.25 and0.001 without fitting gain. Optional amplitude-normalized values divide by the declared input amplitude only and are explicitly labeled; no output matching.',
        'silence_limits': 'Fresh neutral silence and raw pre-event outputs report startup/noise context; no Drive50/100 silence exists, so no same-Drive baseline subtraction or noise-corrected recovery claim.',
        'recovery_interpretation': 'Descriptors only. No recovery pass/fail, threshold crossing, 20Hz filter, physical time constant, inferred pole, attack/release fit or frequency-dependent mechanism attribution is introduced.',
        'candidate_scope': 'C035-r2 is not rendered or promoted by this34output baseline plan; later candidate work needs separate exact root authorization.',
        'retention': 'All34 raw outputs,6 inputs, controls/readbacks, host/capture manifests, original measurements, both polarities and any failed attempts retained. No retries/overwrite/deletion.',
        'analysis_source_policy': 'Agent034 numbered analysis may compose NumPy equations for the target descriptors and existing DSP Lab audio/provenance APIs only; no reusable infrastructure, host, source, runtime or frozen-core edits.',
    }
    core.write_json(PROTOCOL, policy)
    plan = core.make_plan(PROTOCOL, core.checked_file(parent['development_manifest']),
                          EVIDENCE / 'agent011-tracker-build.json',
                          core.checked_file(parent['runtime']), parent['reference']['path'],
                          Path('/private/tmp/voxshift-p100-runs'))
    core.write_json(PLAN, plan)
    print(json.dumps({'protocol_sha256': core.sha256(PROTOCOL), 'private_plan_sha256': core.sha256(PLAN),
                      'planned_sonic_outputs': plan['planned_sonic_outputs'],
                      'planned_calibration_silence_outputs': plan['planned_calibration_silence_outputs'],
                      'planned_audio_bytes': plan['planned_audio_bytes'], 'plugin_loads': 0}))


if __name__ == '__main__':
    prepare()
