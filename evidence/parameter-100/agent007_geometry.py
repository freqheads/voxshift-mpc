#!/usr/bin/env python3
"""C007 own-source geometry checks; no native execution or audio access."""
from __future__ import annotations
import argparse
import math
from pathlib import Path
import random

from dsp_lab.provenance import sha256, write_json


def hann(u, support):
    return .5 * (1 + math.cos(math.pi * u / support)) if abs(u) < support else 0.


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    rng = random.Random(7007)
    ratios = [2 ** (step / 12) for step in (-12, -9, -6, -3, 0, 3, 6, 9, 12)]
    budgets, transitions = [], []
    pair_checks = stencil_checks = 0
    minimum_weight = float('inf')
    minimum_finalization_lead = float('inf')
    newest_margin = oldest_margin = float('inf')
    for sr in (8000, 44100, 48000, 96000, 192000):
        maximum_period = sr / 65
        maximum_gap = maximum_support = 2 * maximum_period + 1
        delay = max(2048, math.ceil(4096 * sr / 48000))
        required_delay = math.ceil(2 * maximum_support + 1 + 4)
        anchor_age = maximum_period + 1
        required_history = math.ceil(delay + anchor_age + maximum_support + 4) + 1
        synthesis_entries = math.ceil((delay + maximum_support + 1) / (sr / 2000)) + 4
        analysis_entries = math.ceil(32768 / (sr / 1000)) + 4
        # Only the latest same-generation analysis epoch <= center is needed;
        # 512 entries cover at least .512 s, much longer than Tmax at all rates.
        # Retaining epochs over the full history is unnecessary in the source.
        latest_anchor_retention_entries = math.ceil((anchor_age + 1) / (sr / 1000)) + 2
        assert delay >= required_delay and required_history <= 32768
        assert synthesis_entries <= 1024 and latest_anchor_retention_entries <= 512
        lead = delay - maximum_gap - 1 - maximum_support
        assert lead >= 4
        minimum_finalization_lead = min(minimum_finalization_lead, lead)
        budgets.append({'sample_rate': sr, 'delay': delay, 'required_delay': required_delay,
                        'maximum_support': maximum_support, 'minimum_history': required_history,
                        'minimum_synthesis_entries': synthesis_entries,
                        'full_history_epoch_entries_not_required': analysis_entries,
                        'minimum_latest_anchor_retention_entries': latest_anchor_retention_entries,
                        'minimum_finalization_lead': lead})

        # Include the agent005 fast-endpoint/slow-interior counterexample.
        low_steps = math.ceil((1 - 2000 / sr) / (32.5 / sr))
        fraction = (1 - low_steps * 32.5 / sr) / (2000 / sr)
        gap = low_steps + fraction
        old_support = sr / 2000
        fixed_support = max(old_support, gap)
        assert gap > 2 * old_support and gap <= maximum_support
        transition_minimum = min(hann(gap * i / 1024, fixed_support)
                                 + hann(gap * i / 1024 - gap, fixed_support)
                                 for i in range(1025))
        assert transition_minimum >= 1 - 2e-12
        transitions.append({'sample_rate': sr, 'gap': gap,
                            'birth_only_uncovered_samples': gap - 2 * old_support,
                            'neighbor_support': fixed_support,
                            'minimum_pair_weight': transition_minimum})

        # Distances deliberately vary independently of endpoint period. This
        # is a stronger geometric stress than assuming local stationarity.
        gaps = [sr / 2000, maximum_support - 1] * 16
        gaps += [rng.uniform(sr / 2000, maximum_support - 1) for _ in range(256)]
        periods = [rng.uniform(sr / 1000, maximum_period) for _ in range(len(gaps) + 1)]
        p = [rng.choice(ratios) for _ in periods]
        f = [rng.choice(ratios) for _ in periods]
        supports = [max(periods[k] / p[k], periods[k] / f[k],
                        gaps[k - 1] if k else 0,
                        gaps[k] if k < len(gaps) else 0)
                    for k in range(len(periods))]
        assert max(supports) <= maximum_support
        for k, gap in enumerate(gaps):
            for i in range(65):
                u = gap * i / 64
                weight = hann(u, supports[k]) + hann(u - gap, supports[k + 1])
                minimum_weight = min(minimum_weight, weight)
                assert weight >= 1 - 2e-12
                pair_checks += 1

        for pvalue in ratios:
            for fvalue in ratios:
                for hz in (65, 125, 250, 500, 1000):
                    period = sr / hz
                    for support in (max(period / pvalue, period / fvalue), maximum_support):
                        for age in (0, anchor_age / 2, anchor_age):
                            for u in (-support, -.99 * support, 0, .99 * support, support):
                                now = 3 * 32768 + 17
                                q = now - delay - age + (fvalue - 1) * u
                                integer = math.floor(q)
                                right = now - (integer + 2)
                                left = (integer - 1) - (now - 32768 + 1)
                                assert right >= 0 and left >= 0
                                newest_margin = min(newest_margin, right)
                                oldest_margin = min(oldest_margin, left)
                                stencil_checks += 1
    result = {
        'schema': 'voxshift-p100-agent007-geometry-v1',
        'status': 'analytic_geometry_only_not_native_or_sonic_qualification',
        'script_sha256': sha256(__file__), 'budget_table': budgets,
        'neighbor_pair_positions_checked': pair_checks,
        'minimum_neighbor_pair_weight': minimum_weight,
        'source_stencil_checks': stencil_checks,
        'minimum_newest_stencil_margin': newest_margin,
        'minimum_oldest_stencil_margin': oldest_margin,
        'minimum_conservative_finalization_lead': minimum_finalization_lead,
        'agent005_transition_repairs': transitions,
        'constant_domain_maximum_local_active_grain_bound': 9,
        'limits': ['No native engine execution, input/output sample or plugin-host observation.',
                   'Geometry does not establish tracker accuracy, antialiasing, audio quality, CPU or reference similarity.',
                   'Actual clock gaps, support immutability, stencil checks and fallback counts require native observations.'],
        'plugin_loads': 0, 'audio_reads': 0, 'audio_renders': 0,
    }
    write_json(args.output, result)
    print({'output': str(args.output), 'sha256': sha256(args.output),
           'pair_checks': pair_checks, 'stencil_checks': stencil_checks})


if __name__ == '__main__':
    main()
