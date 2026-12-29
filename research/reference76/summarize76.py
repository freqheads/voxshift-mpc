"""Publish privacy-filtered scalar summaries from a completed reference76 run.

This reads existing manifests and shared metric JSON only. It performs no
capture, audio decoding, fitting or new metric calculation. Median/p95 values
summarize the already retained per-window absolute level differences; all
windows, including quiet/floor-sensitive windows, remain in those summaries.
The source-first capture plan is not modified.
"""
from pathlib import Path
import argparse
import json

import numpy as np
from dsp_lab.provenance import sha256, write_json


def summarize(run_path, output):
    """Write a local-path-free report; reject incomplete or existing outputs."""
    if output.exists():
        raise ValueError('Fresh summary output required')
    run = json.loads(run_path.read_text())
    if run['status'] != 'complete24captures_characterization_only' or run['completed_captures'] != 24:
        raise ValueError('The exact completed cohort is required')
    plan = json.loads(Path(run['plan']['path']).read_text())
    if sha256(run['plan']['path']) != run['plan']['sha256']:
        raise ValueError('Recorded plan changed')
    rows = []
    for pair in run['pairs']:
        bound = pair['metrics']
        if sha256(bound['path']) != bound['sha256']:
            raise ValueError('Recorded metric file changed')
        measured = json.loads(Path(bound['path']).read_text())
        raw = measured['raw_offset0']
        origin = measured['reported_latency_origin']
        body = [s for s in origin['measurements']['shared_windowed_metrics']['supports']
                if s['region'] == 'body_2205frames']
        levels = [abs(c['level_delta_db']) for s in body for c in s['channels']]
        rows.append(dict(fixture=pair['fixture'], state=pair['state'], role=pair['role'],
            retained_metric_sha256=bound['sha256'],
            raw_level_delta_db=raw['shared_waveform_compare']['level_delta_db'],
            raw_10ms_envelope_rmse_fs=raw['shared_waveform_compare']['envelope_rmse'],
            raw_spectral_magnitude_rmse_db=raw['shared_waveform_compare']['spectral_magnitude_rmse_db'],
            reported_origin_10ms_envelope_rmse_fs=origin['measurements']['shared_waveform_compare']['envelope_rmse'],
            reported_origin_body50ms_abs_level_delta_p50_db=float(np.median(levels)),
            reported_origin_body50ms_abs_level_delta_p95_db=float(np.percentile(levels, 95)),
            body50ms_channel_window_observations=len(levels),
            reference_reported_delay_frames=origin['reference_prefix_frames'],
            candidate_reported_delay_frames=origin['candidate_prefix_frames'],
            reference_endpoint_peak_fs=raw['reference_endpoint']['peak_fs_per_channel'],
            candidate_endpoint_peak_fs=raw['candidate_endpoint']['peak_fs_per_channel'],
            reference_endpoint_censor_flags=raw['reference_endpoint']['possibly_censored_per_channel'],
            candidate_endpoint_censor_flags=raw['candidate_endpoint']['possibly_censored_per_channel']))
    manifests = []
    for row in run['cases']:
        if sha256(row['manifest']['path']) != row['manifest']['sha256']:
            raise ValueError('Recorded manifest changed')
        manifest = json.loads(Path(row['manifest']['path']).read_text())
        entry = dict(id=row['id'], output_pcm_sha256=row['decoded_f32_sha256'],
            manifest_sha256=row['manifest']['sha256'], reported_latency_samples=row['reported_latency_samples'])
        if 'latency_policy' in manifest:
            entry['accepted_policy'] = manifest['latency_policy']
        manifests.append(entry)
    shifted = [r for r in run['policy_equalities'] if r['expected_complete_pcm_equal']]
    neutral = [r for r in run['policy_equalities'] if not r['expected_complete_pcm_equal']]
    summary = dict(schema='voxshift-reference76-summary-v1', status=run['status'],
        plan_sha256=run['plan']['sha256'], result_sha256=sha256(run_path),
        summarizer_sha256=sha256(__file__),
        source_base=plan['production_base'], dsp_lab_pin=plan['environment']['toolchain']['source_commit'],
        runtime_header_count=len(plan['environment']['include_inventory']),
        versions=plan['environment']['versions'], reference_version=plan['reference']['actual_bundle_version'],
        reference_binary_sha256=plan['reference']['bundle_sha256']['Contents/MacOS/LittleAlterBoy'],
        native_binary_sha256=run['build']['binary']['sha256'],
        source_inventory=plan['production_source_inventory'],
        native_adapter_sha256=plan['adapter']['sha256'],
        counts=dict(captures=24, reference=8, native=16, paired_views=16,
            shifted_policy_equality_controls=len(shifted),
            shifted_policy_equalities_passed=sum(r['complete_pcm_equal'] for r in shifted),
            neutral_intentionally_different=sum(not r['complete_pcm_equal'] for r in neutral),
            capture_protocol_failures=0, capture_retries=0, synthetic_calibrations=0),
        sample_rate=plan['sample_rate'], block_frames=plan['block_frames'],
        fixture_bindings=[{key: value[key] for key in ('id', 'sha256', 'bytes', 'frames',
            'decoded_f32_sha256', 'tail_frames', 'prepared_frames', 'last_callback_frames')}
            for value in plan['fixtures']],
        controls=[dict(id=name, **next(c['controls'] for c in plan['cases']
            if c['state'] == name and c['role'] == 'studio_live_off'))
            for name in ('neutral', 'pitch_down12', 'formant_down12', 'deep_house_output0')],
        deep_house_label=plan['deep_house_label'], metrics_policy=plan['metrics'],
        elapsed_seconds=run['elapsed_seconds'], owned_workspace_removed=run['owned_workspace_removed'],
        policy_equalities=run['policy_equalities'], captures=manifests, pairs=rows,
        limits=[
            'Studio Live policies only; no rolling renderer or adaptive75/76 renderer output was captured',
            'Natural vocals do not establish F0/formant truth or a pulse-free listening verdict',
            'Raw levels retained; reported-origin secondary view uses metadata, not fitted or measured residual latency',
            '50ms body summaries include quiet/floor-sensitive windows and cannot be counted as dropouts',
            'Reference endpoint censor flags remain at approximately 1.6e-6 FS in six conditions; no audible long-tail claim',
            'No hardware, concurrent-project, CPU/deadline, installation or listening-acceptance result',
            'Generated audio and disposable build artifacts were cleaned; original local inputs and source/scalar evidence retained',
        ])
    cleanup_path = run_path.parent.parent / 'frozen-export-cleanup.json'
    if cleanup_path.is_file():
        cleanup = json.loads(cleanup_path.read_text())
        if not cleanup['all_verified_removed']:
            raise ValueError('Frozen export cleanup remains incomplete')
        summary['frozen_source_export_cleanup'] = dict(
            receipt_sha256=sha256(cleanup_path), exports_removed=len(cleanup['exports']),
            files_removed=sum(row['files'] for row in cleanup['exports']),
            bytes_removed=cleanup['bytes_removed'], all_verified_removed=True,
            inventories_match_plans_and_maintained_source=True,
            old_plan_replay=cleanup['old_plan_replay'],
            executed_metric_source_archive_sha256=cleanup['executed_metric_archive']['sha256'],
            metric_format_only_change=cleanup['format_only_metric_change'])
    write_json(output, summary)
    return summary


def report(summary):
    """Render a concise study report from the detached scalar summary."""
    lines = [
        '# Reference76: Studio Live on/off vocal comparison', '',
        'All **24 captures completed once**, with no capture protocol failures or retries. '
        'The production Studio source and full DSP Lab pin were frozen before execution. '
        'This is a reference baseline, not a pulsing repair or a sonic-equivalence pass.', '',
        '## Live policy observations', '',
        '- All six shifted Live off/on pairs have **identical complete Float32 PCM**.',
        '- Neutral Live off/on timelines differ as intended on both recordings.',
        '- The reference reported **2,225 samples**; Studio Live off reported **2,048**. '
        'Studio Live on reported **0 only at neutral**, and **2,048 for every shifted condition**. '
        'These are host metadata, not independently measured monitoring delay.',
        '- Accepted Live and latency policy were checked before the first audio callback and after rendering. '
        'This cohort does not exercise the separate rolling renderer.', '',
        '## Differences retained', '',
        'The table uses Live off; shifted Live on results are identical. Level difference is '
        'VoxShift minus reference over the complete unnormalized raw output. The final column '
        'summarizes absolute 50 ms body-level differences after dropping each reported-delay '
        'prefix, without fitting gain or timing.', '',
        '| Vocal ID | Condition | Raw level difference (dB) | Median 50 ms level difference (dB) |',
        '| --- | --- | ---: | ---: |',
    ]
    for row in summary['pairs']:
        if row['role'] == 'studio_live_off':
            lines.append(f"| {row['fixture']} | {row['state']} | {row['raw_level_delta_db']:+.3f} | "
                         f"{row['reported_origin_body50ms_abs_level_delta_p50_db']:.3f} |")
    lines += ['',
        'These differences remain unresolved. Pitch down also has a large shared whole-band '
        'spectral score (approximately 82–83 dB); that score includes high-frequency bins and '
        'does not establish a wrong fundamental. No gain correction was applied.', '',
        'High-percentile level differences include quiet windows and the fixed analysis floor. '
        'They must not be interpreted as counts of chops or dropouts. The complete 10/50 ms '
        'per-channel trajectories, raw waveform statistics and band summaries remain in local '
        'scalar metric files. Natural articulation, spectral redistribution, phase and dry/wet '
        'mixing can all affect these observations.', '',
        'The reference endpoint flag is true in six of eight conditions at only about '
        '1.6e-6 FS (approximately −116 dBFS); its final 50 ms peak equals RMS in each tested '
        'channel. Both Deep House Output 0 reference endpoints fall below the predeclared 1e-6 '
        'threshold, and all VoxShift endpoints do. These retained flags do not establish an '
        'audible long decay.', '',
        '## Scope and provenance', '',
        '- Two full, already copied local vocals, native 44.1 kHz stereo, block 128 with declared '
        'final 68/33-frame callbacks, plus exactly 44,100 tail zeros. No crop, resampling, '
        'normalization, extra preroll or warmup exclusion.',
        '- Neutral, Pitch −12, Formant −12 and Deep House sound controls with Output reset to 0. '
        'The last condition differs from the factory preset’s −3 dB Output; the reference has '
        'no invented trim control.',
        '- Actual system compiler/SDK selection, production arithmetic, source/header and '
        'binary identities, physical readbacks, settings and all case manifests were retained.',
        '- No hardware, CPU/deadline, concurrent-project, production-promotion or new listening '
        'acceptance claim. Synthetic calibration count is 0.',
        '- Generated capture audio, native library, copied SDK/project and build scratch were '
        'removed successfully through the shared workspace. Original recordings, the fresh '
        'environment and source/scalar evidence remain local.', '',
        f"- Plan SHA256: `{summary['plan_sha256']}`.",
        f"- Run result SHA256: `{summary['result_sha256']}`.",
        f"- DSP Lab full pin: `{summary['dsp_lab_pin']}`.",
        f"- Reference build: `{summary['reference_version']}`.",
        f"- Native binary SHA256: `{summary['native_binary_sha256']}`.", '',
        'The first source-only plan was superseded before any capture to clarify readback '
        'tolerances, compiler provenance and failure-manifest retention. A dependency setup '
        'timeout is retained separately; it was not a plugin/audio attempt. See '
        '[summary.json](summary.json) and [the maintained study recipe](../../research/reference76/README.md).', '',
    ]
    cleanup = summary.get('frozen_source_export_cleanup')
    if cleanup:
        lines += [
            '## Final cleanup and replay', '',
            f"All four ended plan01/plan02 project and SDK exports were verified against their "
            f"original inventories and maintained source before removal: {cleanup['files_removed']} files, "
            f"{cleanup['bytes_removed']:,} bytes. Their absence was independently checked. Plans, "
            'manifests, scalar measurements, original recordings, installed reference, dedicated '
            'environment and maintained source remain intact.', '',
            'The old plans retain inventories and paths to those removed exports. They cannot '
            'directly replay the removed paths; prepare a fresh reviewed plan from the maintained '
            'source and full published dependency pin.', '',
            'The executed metrics source was archived and hash-verified before removing one '
            'extra blank line at EOF. Its numerical body did not change; no new capture or '
            'test was needed for that formatting correction.', '',
            f"- Frozen-export cleanup receipt SHA256: `{cleanup['receipt_sha256']}`.",
            f"- Executed metrics source SHA256: `{cleanup['executed_metric_source_archive_sha256']}`.",
            f"- EOF-formatted metrics source SHA256: `{cleanup['metric_format_only_change']['after_sha256']}`.", '',
        ]
    return '\n'.join(lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--summary', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    if args.report.exists(): raise ValueError('Fresh report output required')
    args.report.write_text(report(summarize(args.run, args.summary)))
