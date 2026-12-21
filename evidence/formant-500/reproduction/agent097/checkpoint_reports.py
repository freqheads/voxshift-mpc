#!/usr/bin/env python3
"""Identity-safe checkpoint while the once-only telemetry campaign completes."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'comparison'))
import formant500_capture as capture
from dsp_lab.provenance import sha256, write_json


def main():
    folder = ROOT / 'evidence/formant-500'
    repro = folder / 'reproduction/agent097'
    target, md = folder / 'agent097-audit-checkpoint.json', folder / 'agent097-audit-checkpoint.md'
    if any(p.exists() or p.is_symlink() for p in (target, md)):
        raise FileExistsError('Checkpoint reports must be new')
    fresh = capture.study.read_json(repro / 'fresh-audit.json')
    engineering = capture.study.read_json(repro / 'engineering-audit.json')
    summary = []
    for candidate in fresh['candidates']:
        row = {'id': candidate['id'], 'qualifies': candidate['qualifies'], 'comparators': {}}
        for comparator in ('original', 'B088'):
            group = candidate['aggregate']['fixed_delay'][comparator]['natural']['shifted']
            row['comparators'][comparator] = {'component_means_db': group['mean_change_db'],
                'mixed_mean_db': group['mixed_mean_db'], 'component_medians_db': group['median_change_db'],
                'worst_component_regression_db': {k: v['change_db'] for k, v in group['worst'].items()},
                'individual_guard_breaches': len(candidate['independent_strict_endpoint'][comparator]['individual_guard_failures'])}
        summary.append(row)
    report = {'schema': 'voxshift-f500-agent097-checkpoint-v1',
        'status': 'fresh_and_available_engineering_audited_telemetry_pending',
        'fresh_audit_complete': True, 'available_engineering_audio_audit_complete': True,
        'ordinary_plus_telemetry_full_recomputation_complete': False,
        'rerenders': 0, 'host_loads': 0, 'fresh_finalists': summary,
        'strict_eligible_order': fresh['descriptive_assessment_order']['eligible_order'],
        'research_incumbent_retained': True, 'research_incumbent': 'B088',
        'S003_affects_qualification_or_ties': False,
        'fresh_case_calibration_pairs_independently_verified': 342,
        'raw_and_fixed_metrics_recomputed_exactly': True,
        'source_and_runtime_files_verified_unchanged': 6656,
        'original_source_files_rehashed_twice': 6, 'exact_calibration_input_arrays_verified': 6,
        'retained_stereo_outputs_remeasured': 150, 'retained_stereo_inputs_verified': 10,
        'retained_level_F32_outputs_remeasured': 300, 'retained_level_F32_inputs_verified': 10,
        'stereo_routing_pass': engineering['stereo']['routing_pass'],
        'stereo_strict_independence_pass': engineering['stereo']['strict_independence_pass'],
        'ABI_recorded_gate_result': engineering['ABI']['recorded_gate_result'],
        'neutral_missing_historical_bounds': engineering['neutral']['unavailable_historical_waveform_bounds'],
        'retention_deviation': engineering['retention_deviation'],
        'historical_original_reset_baseline': {'complete': False, 'acquisitions': 2, 'expected': 32},
        'ordinary_terminal_report_review_scope': 'Recorded selected-F0 72/75 and envelope32/50 per finalist; selected octave alternatives and envelope confidence failures remain unresolved. Independent225-row numeric recomputation awaits terminal telemetry.',
        'all_requested_functional_properties_pass': False,
        'development_phase_adverse_finding': fresh['development_phase_adverse_finding'],
        'scope': fresh['scope'],
        'complete_local_fresh_audit_file_sha256': fresh['complete_local_audit_file_sha256'],
        'complete_local_engineering_audit_file_sha256': engineering['complete_local_engineering_audit_file_sha256'],
        'public_components': {name: {'path': 'reproduction/agent097/' + name, 'sha256': sha256(repro / name)}
            for name in ('fresh-audit.json', 'engineering-audit.json', 'source-identity-aggregate.json', 'calibration-input-aggregate.json')}}
    frozen = capture.study.read_json(folder / 'finalists-frozen-execution.json')
    reserved = capture.study.read_json(capture.common.checked_file({'path': frozen['private_manifest_path'], 'sha256': capture.PRIVATE_SHA256}))
    fields = ('source_path','source_sha256','source_decoded_pcm_sha256','prepared_path','prepared_sha256',
              'prepared_decoded_pcm_sha256','private_collection_name','private_song_family','private_source_group','private_broad_family_id')
    forbidden = {e[k] for e in reserved['inputs'] for k in fields if k in e and isinstance(e[k], str) and len(e[k]) >= 8}
    text = json.dumps([report, fresh, engineering])
    if any(value in text for value in forbidden):
        raise ValueError('Private identity occurs in public checkpoint components')
    report['privacy_review'] = {'new_private_identity_values_screened': len(forbidden), 'hits': 0}
    write_json(target, report)
    lines = ['# F500 independent audit checkpoint', '',
        'No finalist qualifies. Independent rereading reproduced all fresh raw/fixed metrics and the unchanged empty eligible order. B088 remains the research incumbent.', '',
        '| Finalist | Mean residual delta vs B088 | Mean spectral delta vs B088 | Guard breaches vs B088 |',
        '| --- | ---: | ---: | ---: |']
    for row in summary:
        c = row['comparators']['B088']; m = c['component_means_db']
        lines.append(f"| {row['id']} | {m['residual_rms_dbfs']:+.6f} dB | {m['spectral_magnitude_rmse_db']:+.6f} dB | {c['individual_guard_breaches']} |")
    lines += ['',
        'All three also breach the original comparator guard. Both component means must be strictly below zero against both mandatory comparators, with every natural shifted component at or below +1 dB. S003 remains secondary and cannot affect qualification or ties.', '',
        'Completed: all 342 fresh case/calibration pairs, exact prepared inputs/padding and impulse inputs, physical controls/readbacks, finite lengths/rates/reset/latency, reference archives, complete source/build/native/runtime identities, and both metric views. Six original natural source files matched on two hash passes. Every fresh capture tree remained unchanged. Zero captures or rerenders by this auditor.', '',
        'Independent engineering remeasurement covers 150 stereo WAV outputs/10 inputs and 300 level F32 outputs/10 inputs. Every recorded numeric observation matches. Stereo routing passes; strict independence fails at all four tested nonzero formants for each finalist. The level/onset/tail gate passes. ABI invalid-control and malformed-state strict safety failures remain recorded failures.', '',
        'New neutral, ABI, reset and rate raw audio is unavailable because inherited runners retained hashes/scalars only. Those families cannot support independent later audio reread. Three neutral waveform bounds lack historical audio, and the original reset baseline remains 2/32 complete. These gaps remain explicit, and no replay occurred.', '',
        'Pending: full independent recomputation of 225 ordinary native rows plus retained telemetry after its terminal report. The ordinary terminal report records 72/75 selected-F0 and 32/50 envelope rows passing per finalist. Multiple YIN minima and envelope confidence failures remain unresolved; the complete functional verdict stays false.', '',
        'All 16 development phase alternatives have worse MAE than B088, with 212 per-contrast regressions. F100–F400 are development. Fresh scope is six natural stems/six song groups, four conservative collection groups and two linked pairs; six independent singers are not established. There is no listening, sonic-identity, release, resource-budget or hardware qualification verdict.', '',
        'Public components preserve every anonymous raw/fixed row, component mean/median, group, regression, neutral/synthetic result and S003 measurement. Full private identities, individual audio hashes and audio remain local. Privacy screening found zero new private identity values. Public changes remain staged without commit/publication/pin/push/merge.', '']
    md.write_text('\n'.join(lines))
    print({'checkpoint_json_sha256':sha256(target),'checkpoint_md_sha256':sha256(md),'privacy_hits':0,'rerenders':0})


if __name__ == '__main__':
    main()
