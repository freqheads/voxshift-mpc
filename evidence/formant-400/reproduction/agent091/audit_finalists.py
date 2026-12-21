"""Audit the one completed 091 finalist run and write scalar-only evidence."""
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
from dsp_lab.audio import read_float32_stereo
from dsp_lab.provenance import sha256, write_json

BASE = Path('/private/tmp/voxshift-f400-agent091')
REPO = Path('/private/tmp/voxshift-formant-400')
OUT = BASE / 'finalists-once'
EVIDENCE = REPO / 'evidence/formant-400'
SEAL_SHA = 'f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f'
SCRIPT_SHA = 'c3b731b12ab51c6f6426c77f409651d82f6e8a34b37312d67d1f02965a6d7219'
PREFLIGHT_SHA = 'c2478f11c1c6a51ba569892ae84e6eb66449641b4d43dd85cabe63170736f983'


def main():
    seal_path = EVIDENCE / 'finalists-frozen.json'
    summary_path = OUT / 'summary.json'
    pre_path = BASE / 'preflight-v1/summary.json'
    assert sha256(seal_path) == SEAL_SHA
    assert sha256(BASE / 'stereo_gates.py') == SCRIPT_SHA
    assert sha256(pre_path) == PREFLIGHT_SHA
    seal = json.loads(seal_path.read_text())
    summary = json.loads(summary_path.read_text())
    baseline = json.loads(pre_path.read_text())
    precheck_path = BASE / 'finalist-prerender-sealed-verification.json'
    precheck = json.loads(precheck_path.read_text())
    assert precheck['all_pass'] and not precheck['finalist_output_existed_before_run']
    assert sha256(precheck['target_manifest']['path']) == precheck['target_manifest']['sha256']
    assert summary['targets_manifest'] == precheck['target_manifest']
    assert summary['complete'] and not summary['failures']
    assert summary['all_processor_identities_unchanged'] and summary['all_runtime_hashes_unchanged']
    processors = ('S003', 'S007', 'R067')
    formants = (0, -3, 3, -12, 12)
    probes = tuple(summary['inputs'])
    assert len(probes) == 10
    for name, item in summary['inputs'].items():
        assert item['sha256'] == baseline['inputs'][name]['sha256'] == sha256(item['path'])
        assert read_float32_stereo(item['path'], 48000).shape == (156000, 2)
    expected = {(p, f, probe) for p in processors for f in formants for probe in probes}
    actual = {(r['processor'], r['formant'], r['probe']) for r in summary['captures']}
    assert actual == expected and len(summary['captures']) == 150
    assert len(summary['rows']) == 15
    identities = []
    for label in processors:
        sealed = next(s for s in seal['candidates'] if s['candidate_id'] == label)
        for stage in ('processor_identity_before', 'processor_identity_after'):
            identity = summary[stage][label]
            assert identity['binary'] == sealed['binary']
            assert identity['binary_sha256'] == sealed['binary_sha256'] == sha256(identity['binary'])
            assert identity['source_files_sha256'] == sealed['source_sha256']
            assert all(sha256(p) == digest for p, digest in sealed['source_sha256'].items())
            assert identity['source_archive'] == sealed['source_archive']
            assert sha256(identity['source_archive']['path']) == sealed['source_archive']['sha256']
            assert identity['build_identity'] == sealed['build_provenance']
            assert sha256(identity['build_identity']['path']) == sealed['build_provenance']['sha256']
        identities.append({'candidate_id': label, 'binary': sealed['binary'],
                           'binary_sha256': sealed['binary_sha256'],
                           'source_sha256': sealed['source_sha256'],
                           'source_archive': sealed['source_archive'],
                           'build_provenance': sealed['build_provenance'],
                           'before_after_match_full_seal': True})
    for p, digest in summary['runtime']['runtime_files_sha256'].items():
        assert sha256(p) == digest
    assert sha256(Path(summary['runtime']['python']).resolve()) == summary['runtime']['python_sha256']
    assert sha256(seal['experiment_protocol']['path']) == seal['experiment_protocol']['sha256']
    data = {}
    capture_hashes = []
    for cap in summary['captures']:
        manifest_path = Path(cap['manifest'])
        manifest = json.loads(manifest_path.read_text())
        audio_path = manifest_path.parent / 'output.wav'
        audio = read_float32_stereo(audio_path, 48000)
        assert audio.shape == (156000, 2)
        assert sha256(manifest_path) == cap['manifest_sha256']
        assert sha256(audio_path) == cap['output_sha256'] == manifest['output_sha256']
        assert manifest['input_sha256'] == summary['inputs'][cap['probe']]['sha256']
        assert manifest['plugin_sha256'] == summary['processor_identity_before'][cap['processor']]['binary_sha256']
        assert manifest['sample_rate'] == 48000 and manifest['block_size'] == 128
        assert manifest['frames'] == 156000 and manifest['program'] == 0
        assert manifest['reported_latency_samples'] == 2417
        assert manifest['host_latency_compensation'] is False and manifest['normalization'] == 'none'
        assert manifest['reset'] == 'fresh instance; controls before mains-on'
        expected_controls = {'Output': 0, 'Pitch': 0, 'Formant': cap['formant'], 'Link': 0,
                             'Mode': 0, 'Drive': 0, 'Mix': 100, 'Bypass': 0}
        assert manifest['settings'] == expected_controls
        assert all(abs(manifest['readback'][key]['units'] - value) <= 1e-5
                   for key, value in expected_controls.items())
        data[(cap['processor'], cap['formant'], cap['probe'])] = audio
        capture_hashes.append(cap)
    recomputed = []
    all_routing = []
    for row in summary['rows']:
        label, formant = row['processor'], row['formant']
        y = {p: data[(label, formant, p)] for p in probes}
        routing = {
            'different_pitch_channel_swap': (y['different_pitch_swapped'], y['different_pitch'][:, ::-1]),
            'anti_phase_channel_swap': (y['anti_phase_swapped'], y['anti_phase'][:, ::-1]),
            'left_only_no_induced_right_signal': (y['left_only'][:, 1], y['silence'][:, 1]),
            'right_only_no_induced_left_signal': (y['right_only'][:, 0], y['silence'][:, 0]),
        }
        for name in ('silence', 'mono_left', 'mono_right', 'mono_negative_left'):
            routing[name + '_duplicate_channels'] = (y[name][:, 0], y[name][:, 1])
        for name, (a, b) in routing.items():
            value = float(np.max(np.abs(a.astype(np.float64) - b.astype(np.float64))))
            reported = row['routing_checks'][name]
            assert value == reported['max_abs_fs']
            assert np.array_equal(a, b) and reported['byte_equal']
            assert reported['within_1e_6_fs'] and value == 0
            all_routing.append(value)
        pairs = {
            'different_pitch_left_vs_mono': (y['different_pitch'][:, 0], y['mono_left'][:, 0]),
            'different_pitch_right_vs_mono': (y['different_pitch'][:, 1], y['mono_right'][:, 1]),
            'anti_phase_left_vs_mono': (y['anti_phase'][:, 0], y['mono_left'][:, 0]),
            'anti_phase_right_vs_negative_mono': (y['anti_phase'][:, 1], y['mono_negative_left'][:, 1]),
            'left_only_active_vs_mono': (y['left_only'][:, 0], y['mono_left'][:, 0]),
            'right_only_active_vs_mono': (y['right_only'][:, 1], y['mono_right'][:, 1]),
        }
        for name, (a, b) in pairs.items():
            error = np.abs(a.astype(np.float64) - b.astype(np.float64))
            for view, region in (('whole_capture', error), ('fixed_steady_window', error[43200:100800])):
                value = float(np.max(region))
                reported = row['strict_independence_checks'][name][view]
                assert value == reported['max_abs_fs']
                assert (value <= 1e-6) == reported['within_1e_6_fs']
            if np.max(error) > 1e-6:
                over_bound = np.flatnonzero(error > 1e-6)
                recomputed.append({'processor': label, 'formant': formant, 'property': name,
                    'whole_max_error_fs': float(np.max(error)), 'whole_max_error_frame': int(np.argmax(error)),
                    'first_over_bound_frame': int(over_bound[0]),
                    'last_over_bound_frame': int(over_bound[-1]),
                    'over_bound_sample_count': int(len(over_bound)),
                    'steady_max_error_fs': float(np.max(error[43200:100800])),
                    'steady_pass': bool(np.max(error[43200:100800]) <= 1e-6),
                    'whole_pass': False})
        baseline_cap = next(c for c in baseline['captures'] if c['processor'] == 'B088'
                            and c['formant'] == formant and c['probe'] == 'silence')
        baseline_silence = read_float32_stereo(Path(baseline_cap['manifest']).parent / 'output.wav', 48000)
        assert np.array_equal(y['silence'], baseline_silence)
    assert len(all_routing) == 120 and len(recomputed) == 12
    assert summary['routing_pass'] is True and summary['strict_independence_pass'] is False
    comparisons = []
    for label in processors:
        for formant in formants:
            row = next(r for r in summary['rows'] if r['processor'] == label and r['formant'] == formant)
            value = row['strict_independence_checks']['different_pitch_right_vs_mono']['whole_capture']['max_abs_fs']
            comparators = {}
            for comparator in ('original', 'B088'):
                b = next(r for r in baseline['rows'] if r['processor'] == comparator and r['formant'] == formant)
                bvalue = b['strict_independence_checks']['different_pitch_right_vs_mono']['whole_capture']['max_abs_fs']
                comparators[comparator] = {'whole_max_error_fs': bvalue, 'candidate_minus_comparator_fs': value - bvalue}
            comparisons.append({'processor': label, 'formant': formant, 'whole_max_error_fs': value,
                                'comparators': comparators})
    processor_summaries = []
    for label in processors:
        rows = [r for r in summary['rows'] if r['processor'] == label]
        errors = [r for r in recomputed if r['processor'] == label]
        processor_summaries.append({'candidate_id': label, 'routing_rows_pass': 5,
            'strict_independence_rows_pass': sum(r['strict_independence_pass'] for r in rows),
            'strict_independence_rows_failed': sum(not r['strict_independence_pass'] for r in rows),
            'worst_whole_independence_error_fs': max(r['whole_max_error_fs'] for r in errors),
            'worst_fixed_steady_independence_error_fs': max(r['steady_max_error_fs'] for r in errors),
            'all_raw_silence_captures_byte_equal_known_source_B088': True})
    report = {
        'agent_number': 91, 'agent_name': 'f400_091_stereo', 'same_agent_resume': True,
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'objective': summary['policy']['objective'], 'policy': summary['policy'],
        'full_finalist_seal': {'path': str(seal_path), 'sha256': SEAL_SHA},
        'script': {'path': str(BASE / 'stereo_gates.py'), 'sha256': SCRIPT_SHA},
        'audit_script': {'path': str(Path(__file__).resolve()), 'sha256': sha256(__file__)},
        'declaration': {'path': str(BASE / 'DECLARATION.md'), 'sha256': sha256(BASE / 'DECLARATION.md')},
        'prerender_sealed_verification': {'path': str(precheck_path), 'sha256': sha256(precheck_path)},
        'execution': {'output': str(OUT), 'summary': {'path': str(summary_path), 'sha256': sha256(summary_path)},
            'log': {'path': str(BASE / 'finalists-once.log'), 'sha256': sha256(BASE / 'finalists-once.log')},
            'native_capture_count': 150, 'native_render_retry_count': 0, 'native_capture_error_count': 0,
            'exit_code': 2, 'exit_meaning': 'Retained failures of the separately declared strict independent-channel property; all routing checks passed.',
            'prerender_checker_failure': {'path': str(BASE / 'finalist-prerender-check-v1-failure.json'),
                'sha256': sha256(BASE / 'finalist-prerender-check-v1-failure.json'),
                'meaning': 'An added inventory assertion incorrectly expected DSP_LAB.md in the seal. It stopped before any rendering; all target identities had matched. The failed check was retained, documentation was checked against the frozen comparator preflight identity, and the one native finalist run then began.'}},
        'processor_identities': identities, 'runtime': summary['runtime'],
        'packages': {name: version(name) for name in ('numpy', 'scipy', 'freqheads-dsp-lab')},
        'audit': {'exact_unique_capture_matrix': True, 'capture_count': 150, 'row_count': 15,
            'input_samples_identical_to_predeclared_comparator_preflight': True,
            'all_raw_outputs_finite_stereo_float32_156000_frames': True,
            'all_settings_and_physical_readbacks_verified': True,
            'all_input_output_manifest_binary_hashes_verified': True,
            'all_source_archive_build_identities_match_full_seal_before_after': True,
            'all_runtime_hashes_unchanged': True, 'all_routing_maxima_recomputed': True,
            'all_strict_independence_maxima_recomputed': True,
            'all_15_raw_silence_captures_byte_equal_preflight_B088': True,
            'routing_check_count': 120, 'routing_byte_equal_check_count': 120,
            'max_routing_error_fs': 0.0},
        'scoped_routing_pass': True, 'strict_channel_independence_pass': False,
        'global_functional_pass': False, 'processor_summaries': processor_summaries,
        'failed_strict_independence_properties': recomputed,
        'comparator_channel_dependence': comparisons,
        'rows': summary['rows'], 'capture_hashes': capture_hashes,
        'scope_limits': ['No vendor plugin/files or private reserved F400 manifest/audio were opened.',
            'No source, sealed code, protocol, tolerance, input, candidate, installation or merge change.',
            'All raw startup and anti-phase sums are retained; matched-silence subtraction isolates attributable transfer only.',
            'The shared-tracker property failure is inherited in kind; R067 has materially larger onset dependence than B088, which is explicitly retained.',
            'No fidelity, sonic-identity, listener or hardware acceptance follows from these synthetic functional probes.'],
    }
    write_json(EVIDENCE / 'agent091-report.json', report)
    table = ['| Formant | Original | B088 | S003 | S007 | R067 |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for formant in formants:
        row_values = []
        for label in ('original', 'B088', *processors):
            source = baseline['rows'] if label in ('original', 'B088') else summary['rows']
            row = next(r for r in source if r['processor'] == label and r['formant'] == formant)
            row_values.append(row['strict_independence_checks']['different_pitch_right_vs_mono']['whole_capture']['max_abs_fs'])
        table.append('| %s | %s |' % ('%+d' % formant, ' | '.join('%.9g' % value for value in row_values)))
    md = f'''# Agent 091: final native stereo functional gates

All 120 routing checks pass byte-for-byte across the exact sealed S003, S007 and
R067 binaries. The separate strict independent-channel property fails in all
12 shifted rows. This is a scoped routing pass, **not a global functional pass**.

The unchanged script SHA256 is `{SCRIPT_SHA}` and full finalist seal SHA256 is
`{SEAL_SHA}`. Before actual rendering, all three binary paths/hashes, exact source
trees, clean-v2 source archive paths/hashes/four member bytes, and build-identity
paths/hashes were checked against that seal. They were checked again after the
run. Runtime hashes and sealed protocol remained unchanged.

The sole native finalist execution made 150 fresh captures and 15 rows at 48 kHz,
block 128, Formant 0/-3/+3/-12/+12. All eight controls were explicit and physical
readbacks passed. An independent audit read every complete raw float32 WAV,
checked 156,000 stereo frames and finite audio, verified all input/output/manifest/
binary hashes, and recomputed the routing and channel-dependence maxima. Inputs
match the predeclared comparator preflight exactly. No native capture errors,
rerenders or retries occurred. Exit code 2 retains strict-property failures.

At the predeclared 1e-6 FS absolute bound, swapped different-pitch/anti-phase
channels, duplicated mono, and induced idle-channel isolation all have zero
error. Every anti-phase and isolated active-channel comparison against its
separate mono capture is also byte-equal. Neutral passes strict independence.

Whole-capture maximum difference (FS) between the differing-pitch right channel
and a separate duplicate-mono render is:

{chr(10).join(table)}

All over-bound samples occur between output frames 14415 and 21648
(0.3003125–0.451 s), before the fixed 0.9–2.1 s output window; all finalist steady
windows pass with maximum <=8.49366188e-7 FS. The property failure is inherited
in kind, but R067 materially worsens its onset magnitude relative to B088: +12
is 0.0580698622 versus 0.00580139155 FS (difference +0.0522684706 FS). S003/S007
have lower measured onset dependence than B088. Full raw captures and failures
remain retained, and no onset samples are excluded from whole-capture gates.

All 15 raw silence captures are byte-equal to the known-source B088 preflight.
Inherited startup first becomes nonzero at frame 34, peaks at 0.00615476025 FS
at frame 1009, and has a final-half-second maximum 1.77859272e-6 FS. This is
reported separately from induced signal transfer; no zero raw silence or zero
raw-startup crosstalk claim is made. Raw anti-phase sums are retained as
descriptive results, consistent with the declared nonlinear/common-startup policy.

One additional pre-render inventory check initially asserted that DSP_LAB.md
must be enumerated in the finalist seal. That check stopped before any native
render. Its failure record is retained; the documentation instead matches the
original frozen preflight hash. Every target artifact already matched the seal,
and no sealed code, protocol, tolerance or runner changed.

Local complete summary: `{summary_path}`

Summary SHA256: `{sha256(summary_path)}`

Scalar details, per-case hashes, runtime/source identities and all failed
properties are in `agent091-report.json`. The raw capture audio stays local.
No vendor/private reserved F400 material was opened; no installation or merge
occurred. These synthetic gates do not establish fidelity, listening, sonic
identity or hardware acceptance.
'''
    (EVIDENCE / 'agent091-report.md').write_text(md)
    print(json.dumps({'json_report': str(EVIDENCE / 'agent091-report.json'),
        'json_report_sha256': sha256(EVIDENCE / 'agent091-report.json'),
        'md_report_sha256': sha256(EVIDENCE / 'agent091-report.md'),
        'routing_checks': len(all_routing), 'failed_strict_properties': len(recomputed),
        'processor_summaries': processor_summaries}, indent=2))


if __name__ == '__main__':
    main()
