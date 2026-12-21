#!/usr/bin/env python3
"""Check P100's own prospective grain geometry on synthetic numbers only.

No plugin, audio file, private manifest or vendor implementation is accessed.
This is a study-specific mathematical diagnostic, not a new metric/host API.
"""
import argparse
import json
import math
from pathlib import Path

from dsp_lab.provenance import sha256, write_json


def next_power_of_two(value):
    return 1 << (int(value) - 1).bit_length()


def hann(distance, support):
    return .5 * (1 + math.cos(math.pi * distance / support)) if abs(distance) < support else 0.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path,
                        default=Path(__file__).with_name('agent005-geometry.json'))
    args = parser.parse_args()
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError('Use a new geometry report destination')
    ratios = [2 ** (step / 12) for step in (-12, -9, -6, -3, 0, 3, 6, 9, 12)]
    rows = []
    stencil_cases = 0
    newest_margin = oldest_margin = float('inf')
    minimum_static_weight = float('inf')
    maximum_active_bound = 0
    for pitch in ratios:
        for formant in ratios:
            support = max(1 / formant, 1 / pitch)
            interval = 1 / pitch
            assert formant * support >= 1 - 1e-12
            assert support >= interval - 1e-12
            neighbors = math.ceil(support / interval) + 2
            for index in range(257):
                at = index * interval / 256
                weight = sum(hann(at - k * interval, support)
                             for k in range(-neighbors, neighbors + 2))
                minimum_static_weight = min(minimum_static_weight, weight)
            maximum_active_bound = max(maximum_active_bound,
                                       math.ceil(2 * support / interval) + 1)
    assert minimum_static_weight >= 1 - 2e-12
    transitions = []
    for rate in (8000, 44100, 48000, 96000, 192000):
        maximum_period = rate / 65
        maximum_support = 2 * maximum_period
        maximum_excursion = 2 * maximum_period
        delays = {
            'static_or_global': max(2048, math.ceil(2048 * rate / 48000)),
            'neighbor_finalized': max(2048, math.ceil(4096 * rate / 48000)),
        }
        table = {'sample_rate': rate, 'maximum_source_period_samples': maximum_period,
                 'maximum_half_support_samples': maximum_support,
                 'maximum_abs_resampling_excursion_samples': maximum_excursion,
                 'anchor_age_bound_samples': maximum_period, 'scheduling_lag_samples': 0,
                 'options': {}}
        for name, delay in delays.items():
            required_delay = (math.ceil(max(maximum_support, maximum_excursion + 4))
                              if name == 'static_or_global'
                              else math.ceil(2 * maximum_support + 4))
            history = math.ceil(delay + 3 * maximum_period + 4) + 1
            synthesis = math.ceil((delay + maximum_support) / (rate / 2000)) + 4
            analysis = math.ceil(history / (rate / 1000)) + 4
            assert delay >= required_delay
            table['options'][name] = {
                'candidate_delay_samples': delay, 'candidate_delay_seconds': delay / rate,
                'minimum_sufficient_delay_samples': required_delay,
                'minimum_history_samples': history,
                'power_of_two_history_samples': next_power_of_two(history),
                'minimum_synthesis_entries': synthesis,
                'power_of_two_synthesis_entries': next_power_of_two(synthesis),
                'minimum_analysis_entries': analysis,
                'power_of_two_analysis_entries': next_power_of_two(analysis),
            }
            for frequency in (65, 125, 250, 500, 1000):
                period = rate / frequency
                for pitch in ratios:
                    for formant in ratios:
                        support = max(period / formant, period / pitch)
                        assert support <= maximum_support + 1e-9
                        assert abs(formant - 1) * support <= maximum_excursion + 1e-9
                        for age in (0, period / 2, period):
                            for distance in (-support, -.99 * support, 0,
                                             .99 * support, support):
                                now = 3 * history + 17
                                q = now - delay - age + (formant - 1) * distance
                                integer = math.floor(q)
                                right = now - (integer + 2)
                                left = (integer - 1) - (now - history + 1)
                                assert right >= 0 and left >= 0
                                newest_margin = min(newest_margin, right)
                                oldest_margin = min(oldest_margin, left)
                                stencil_cases += 1
        rows.append(table)
        minimum_hz, maximum_hz = 32.5, 2000.
        low_steps = math.ceil((1 - maximum_hz / rate) / (minimum_hz / rate))
        final_fraction = (1 - low_steps * minimum_hz / rate) / (maximum_hz / rate)
        gap = low_steps + final_fraction
        endpoint_support = rate / maximum_hz
        assert 0 < final_fraction <= 1
        assert gap > 2 * endpoint_support
        transitions.append({
            'sample_rate': rate, 'clock_hz_range': [minimum_hz, maximum_hz],
            'slow_increment_steps': low_steps, 'last_fast_step_fraction': final_fraction,
            'center_gap_samples': gap,
            'each_endpoint_local_half_support_samples': endpoint_support,
            'uncovered_gap_samples': gap - 2 * endpoint_support,
            'meaning': 'A bounded phase clock can have fast endpoints and a slow interior. Local birth supports alone do not prove transition coverage.',
        })
    result = {
        'schema': 'voxshift-p100-agent005-synthetic-geometry-v1',
        'status': 'design_geometry_checks_passed_no_native_or_audio_evidence',
        'script_sha256': sha256(__file__),
        'contract_sha256': sha256(Path(__file__).with_name('agent005-clock-support-contract.md')),
        'domain': {'rates_hz': [8000, 44100, 48000, 96000, 192000],
                   'source_hz': [65, 1000], 'P_range': [.5, 2], 'F_range': [.5, 2],
                   'anchor_age_max_periods': 1, 'scheduling_lag_samples': 0,
                   'stencil': 'floor(q)-1 through floor(q)+2; write current sample first'},
        'static_ratio_pairs_checked': len(ratios) ** 2,
        'static_weight_positions_per_pair': 257,
        'minimum_summed_hann_weight': minimum_static_weight,
        'static_local_active_entry_conservative_bound': maximum_active_bound,
        'source_stencil_cases_checked': stencil_cases,
        'minimum_newest_stencil_margin_samples': newest_margin,
        'minimum_oldest_stencil_margin_samples': oldest_margin,
        'old_support_uncovered_fraction_P05_F2': 1 - 2 * .5 / 2,
        'budget_table': rows, 'local_snapshot_transition_counterexamples': transitions,
        'all_rates_fit_32768_history_1024_synthesis_512_analysis': all(
            option['minimum_history_samples'] <= 32768
            and option['minimum_synthesis_entries'] <= 1024
            and option['minimum_analysis_entries'] <= 512
            for row in rows for option in row['options'].values()),
        'limits': [
            'Analytic/sampled geometry only; no observer, C++ engine, native memory access or output sound was tested.',
            'The table requires the declared anchor-age and scheduling-lag bounds. Larger bounds require recomputation.',
            'Static local support is not a proof for arbitrary within-cycle control/period changes.',
            'Link, Robot and Quantize can require different effective-ratio domains.',
            'Geometric safety/coverage does not establish antialiasing, envelope fidelity, perceived pitch, reference similarity or hardware performance.',
        ],
        'builds': 0, 'plugin_host_loads': 0, 'audio_reads': 0, 'audio_renders': 0,
        'private_manifest_reads': 0, 'production_source_changes': False,
    }
    assert result['all_rates_fit_32768_history_1024_synthesis_512_analysis']
    write_json(args.output, result)
    print(json.dumps({'output': str(args.output), 'sha256': sha256(args.output),
                      'stencil_cases': stencil_cases,
                      'minimum_hann_weight': minimum_static_weight}))


if __name__ == '__main__':
    main()
