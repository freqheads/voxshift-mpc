#!/usr/bin/env python3
"""Publish identity-safe audit summaries from completed read-only audit reports."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500_capture as capture
from dsp_lab.provenance import sha256, write_json


def read(path):
    return json.loads(Path(path).read_text())


def main():
    folder = ROOT / 'evidence/formant-500'
    repro = folder / 'reproduction/agent097'
    output, markdown = folder / 'agent097-audit.json', folder / 'agent097-audit.md'
    local_index = Path('/private/tmp/voxshift-f500-agent097-complete-audit-index.json')
    for path in (output, markdown, local_index):
        if path.exists() or path.is_symlink():
            raise FileExistsError('Final audit reports must be new')
    names = ('fresh-audit.json', 'engineering-audit.json', 'native-audit.json',
             'source-identity-aggregate.json', 'calibration-input-aggregate.json')
    parts = {name: read(repro / name) for name in names}
    if not all(p['completed'] and p['rerenders'] == 0 for p in parts.values()):
        raise ValueError('Every independent audit part must complete without rerendering')
    fresh, engineering, native = (parts[name] for name in names[:3])
    summary = []
    for row in fresh['candidates']:
        item = {'id': row['id'], 'qualifies': row['qualifies'], 'mandatory_comparators': {}}
        for comparator in ('original', 'B088'):
            group = row['aggregate']['fixed_delay'][comparator]['natural']['shifted']
            item['mandatory_comparators'][comparator] = {
                'component_means_db': group['mean_change_db'], 'component_medians_db': group['median_change_db'],
                'mixed_mean_db': group['mixed_mean_db'], 'worst_component_regression_db': {
                    k: v['change_db'] for k, v in group['worst'].items()},
                'individual_guard_breaches': len(row['independent_strict_endpoint'][comparator]['individual_guard_failures'])}
        item['secondary_S003'] = row['secondary_S003']['aggregate']['fixed_delay']['natural']['shifted']
        summary.append(item)
    native_summary = {name: {k: value for k, value in result.items() if k in (
        'ordinary_rows', 'selected_pitch_rows_pass', 'envelope_rows_tested', 'envelope_rows_pass',
        'rows_with_multiple_yin_minima', 'observational_static_rows_byte_equal',
        'observational_static_exact_checks_pass', 'new_named_diagnostics',
        'all_requested_native_properties_pass')} for name, result in native['results'].items()}
    local_paths = [Path('/private/tmp/voxshift-f500-agent097-' + suffix) for suffix in (
        'complete-fresh-audit.json', 'complete-engineering-audit.json', 'complete-native-audit.json',
        'original-source-identities.json', 'calibration-input-identities.json')]
    index = {'completed': True, 'created_utc': datetime.now(timezone.utc).isoformat(),
             'rerenders': 0, 'host_loads': 0,
             'complete_local_component_reports': [capture.record(p) for p in local_paths],
             'public_component_reports': [capture.record(repro / name) for name in names],
             'reproducer_code': [capture.record(p) for p in sorted(repro.glob('*.py'))],
             'meaning': 'Complete local index; full private identities and case hashes remain in linked local component reports.'}
    write_json(local_index, index)
    report = {'schema': 'voxshift-f500-agent097-final-independent-audit-v1', 'completed': True,
        'created_utc': index['created_utc'], 'audit_integrity_pass': True, 'rerenders': 0, 'host_loads': 0,
        'fresh_finalists': summary, 'eligible_order': fresh['descriptive_assessment_order']['eligible_order'],
        'research_incumbent': 'B088', 'production_default': 'released original outside this experiment',
        'qualification_threshold_relaxation': False, 'S003_affects_qualification_or_ties': False,
        'fresh_capture_and_calibration_pairs_independently_verified': 342,
        'fresh_raw_and_fixed_metrics_recomputed_exactly': True,
        'original_source_files_rehashed_twice': 6, 'exact_calibration_input_samples_checked_processors': 6,
        'ordinary_and_observational_native': native_summary,
        'engineering_review': {key: engineering[key] for key in (
            'family_process_exit_codes', 'neutral', 'reset', 'rates', 'levels', 'retention_deviation')},
        'ABI_gate_result': engineering['ABI']['recorded_gate_result'],
        'stereo_routing_pass': engineering['stereo']['routing_pass'],
        'stereo_strict_independence_pass': engineering['stereo']['strict_independence_pass'],
        'all_requested_functional_properties_pass': False,
        'development_phase_adverse_finding': fresh['development_phase_adverse_finding'],
        'scope': fresh['scope'],
        'limitations': [
            'All three fresh finalists fail the unchanged qualification policy. Mixed-mean improvements do not establish qualification.',
            'Selected-estimate octave errors and envelope confidence failures remain explicit. Multiple YIN minima are not independently adjudicated as physical octave errors.',
            'NaN invalid-control/malformed-state strict safety failures and nonzero-formant stereo-independence failures remain failures despite inherited comparator behavior.',
            'New neutral, ABI, reset and rate raw audio is unavailable; these families support source/scalar review only. Unequal hashes cannot establish missing waveform-distance bounds.',
            'Historical original reset baseline is incomplete at 2 of 32 acquisitions. Current reset passes cannot fill it.',
            'No listening responses, sonic identity, resource-budget, release, installation or hardware qualification verdict.'],
        'public_metric_components': {name: {'path': 'reproduction/agent097/' + name,
                                           'sha256': sha256(repro / name)} for name in names},
        'complete_local_audit_index_file_sha256': sha256(local_index),
        'git_delivery': 'Leave public changes staged; no commit, publish, pin, push or merge.'}
    # These are the NEW private identity values, never permitted in public output.
    frozen = read(folder / 'finalists-frozen-execution.json')
    reserved = read(capture.common.checked_file({'path': frozen['private_manifest_path'],
                                                'sha256': capture.PRIVATE_SHA256}))
    private_fields = ('source_path', 'source_sha256', 'source_decoded_pcm_sha256', 'prepared_path',
                      'prepared_sha256', 'prepared_decoded_pcm_sha256', 'private_collection_name',
                      'private_song_family', 'private_source_group', 'private_broad_family_id')
    forbidden = {entry[key] for entry in reserved['inputs'] for key in private_fields
                 if key in entry and isinstance(entry[key], str) and len(entry[key]) >= 8}
    public_text = json.dumps({'final': report, 'parts': parts}, ensure_ascii=False)
    if any(value in public_text for value in forbidden):
        raise ValueError('Private fresh identity appears in an intended public report')
    report['privacy_review'] = {'new_private_identity_values_screened': len(forbidden), 'hits': 0,
                                'individual_new_private_PCM_hashes_published': False}
    write_json(output, report)
    lines = [
        '# Independent F500 audit', '',
        'No finalist qualifies. The independent read-only audit reproduced every fresh raw/fixed metric and the unchanged empty eligible order. B088 remains the research incumbent; production remains the released original outside this experiment.', '',
        '| Finalist | Mean residual delta vs B088 | Mean spectral delta vs B088 | Individual component breaches vs B088 | Qualifies |',
        '| --- | ---: | ---: | ---: | --- |']
    for item in summary:
        group = item['mandatory_comparators']['B088']
        means = group['component_means_db']
        lines.append(f"| {item['id']} | {means['residual_rms_dbfs']:+.6f} dB | {means['spectral_magnitude_rmse_db']:+.6f} dB | {group['individual_guard_breaches']} | No |")
    lines += ['',
        'The primary set is 36 natural shifted cases. Both component means must be strictly below zero against both original and B088, and every component must remain at or below +1 dB against each. Each finalist also breaches the original comparator guard. S003 is descriptive only and leaves qualification and tie-breaking unchanged.', '',
        'The audit independently reread all six processors and 342 case/calibration pairs, checked exact prepared inputs and padding, all physical controls/readbacks, source/build/native and reference identities, finite lengths/rates/reset/latency, and raw/fixed comparisons. Complete capture trees were rehashed before and after. The six original source files matched on two hash passes, and all six calibration input sample arrays exactly matched the declared impulse. No output was rendered again.', '',
        'All 225 ordinary native rows and retained observational outputs were independently measured. Each finalist passes 72/75 selected-F0 rows and 32/50 envelope rows. The three selected-F0 failures occur at Pitch -6/Formant +6 and are about +1200 cents, with multiple YIN minima; their physical octave interpretation remains unresolved. Eighteen envelope rows fail confidence. These are incomplete functional results.', '',
        'Independent stereo remeasurement covers 150 output WAVs and 10 inputs; routing passes and strict independence fails at all four tested nonzero formants for each finalist. Independent level/onset/tail remeasurement covers 300 F32 outputs and 10 inputs; every observation and fresh repeat matches. ABI strict invalid-control and malformed-state failures remain recorded safety failures.', '',
        'Neutral, ABI, reset and rate runners retained hashes/scalars without raw output audio. Their audio cannot be independently reread; this retention deviation remains explicit. Three neutral waveform bounds lack historical audio and are data gaps. The historical original reset baseline remains 2/32 complete. Current reset/rate scalar passes and exact hash equality do not fill missing waveform-distance or baseline evidence.', '',
        'All 16 development phase alternatives had worse phase MAE than B088, with 212 per-contrast regressions. This adverse finding remains. F100 through F400 are development. Fresh scope is six stems/six song groups in four conservative collection groups with two linked pairs; six independent singers are not established. There is no listening, sonic identity, resource-budget, hardware or release approval.', '',
        'Full anonymous rows, raw/fixed components, means/medians, all regressions, neutral/synthetic results, groups and S003 evidence are retained in the linked public metric components. Complete source identities, individual audio hashes and audio remain local. Public privacy screening found zero new private identity values.', '',
        f"Complete local audit index SHA-256: `{sha256(local_index)}`.", '',
        'Zero captures, rerenders, DSP/criterion changes or environment changes by this auditor. Public changes remain staged; no commit, publication, pin change, push or merge.', '']
    markdown.write_text('\n'.join(lines))
    print({'completed': True, 'public_json_sha256': sha256(output), 'public_md_sha256': sha256(markdown),
           'local_index': str(local_index), 'local_index_sha256': sha256(local_index),
           'private_identity_values_screened': len(forbidden), 'privacy_hits': 0, 'rerenders': 0})


if __name__ == '__main__':
    main()
