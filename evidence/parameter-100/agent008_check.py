#!/usr/bin/env python3
"""Independent C006/C007 source-bound audit; synthetic arithmetic only, no audio."""
from __future__ import annotations
from collections import deque
import math
from pathlib import Path
import sys

from dsp_lab.provenance import sha256, toolchain, write_json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'evidence/parameter-100/agent008-history-audit.json'
PIN = '63643e8aa908042e96864ad5cbc1815e4a34211c'
FILES = (
    'comparison/native_templates/Parameter100Engine.h',
    'comparison/native_templates/Parameter100AdaptiveEngine.h',
    'comparison/parameter100_native.py', 'comparison/parameter100_support.py',
    'plugins/VoxShift/src/VoiceEngine.h', 'plugins/VoxShift/src/VoxShift.cpp',
    'requirements-dsp-lab.txt',
    'evidence/parameter-100/agent005-clock-support-contract.md',
    'evidence/parameter-100/agent006-native-core.md',
    'evidence/parameter-100/agent007-adaptive-support.md',
    'evidence/parameter-100/agent008_check.py',
)


def main():
    runtime = toolchain()
    assert runtime['source_commit'] == PIN
    before = {p: sha256(ROOT / p) for p in FILES}
    rows, stencils, bursts = [], [], []
    for name, coefficient, extra in (('C006', 2048, 0), ('C007', 4096, 1)):
        for sr in (8000, 24000, 44100, 48000, 96000, 192000):
            D = max(2048, math.ceil(coefficient * sr / 48000))
            S, A = 2 * sr / 65 + extra, sr / 65 + 1
            required_D = math.ceil(S + 5 if name == 'C006' else 2 * S + 5)
            required_H = math.ceil(D + A + S + 4) + 1
            assert D >= required_D and required_H <= 32768
            assert 0 <= D - 2048 < 32768 and D < 32768
            rows.append(dict(candidate=name, rate=sr, D=D, S=S, A=A,
                             required_D=required_D, required_H=required_H,
                             history_margin=32768-required_H,
                             source_step=1, fallback_extra_delay=D-2048))
            now = 3 * 32768 + 17
            worst_left, worst_right = 2**63, -(2**63)
            for F in (.5, .5-1e-8, 1, 2, 2+1e-8):
                for age in (0, A):
                    for u in (-S+1e-7, 0, S-1e-7):
                        q = now-D-age+(F-1)*u
                        lo, hi = math.floor(q)-1, math.floor(q)+2
                        assert lo >= now-32768+1 and hi <= now
                        worst_left, worst_right = min(worst_left, lo), max(worst_right, hi)
            stencils.append(dict(candidate=name, rate=sr, input_clock=now,
                                 oldest_available=now-32768+1,
                                 minimum_stencil_index=worst_left,
                                 maximum_stencil_index=worst_right,
                                 obsolete_16384_ring_oldest=now-16384+1,
                                 obsolete_ring_stale_samples=max(0, now-16384+1-worst_left)))
            # Exact prune/add queue branches for an engineering eligibility
            # sequence active[n] = n%2==0. Sustained voiced input and per-sample
            # Link toggles produce this eligibility without resetting Tracker.
            grains = deque()
            first_failure = None
            for n in range(2049):
                t = n-D
                while grains and t-grains[0] >= S:
                    grains.popleft()
                if n % 2 == 0:
                    if len(grains) == 1024:
                        first_failure = n
                        break
                    grains.append(n)
            assert first_failure == 2048 and len(grains) == 1024
            bursts.append(dict(candidate=name, rate=sr, first_failure_samples_after_first_seed=first_failure,
                               retained_grains=1024, attempted_seed=1025,
                               oldest_center=grains[0], source_clock=first_failure-D,
                               oldest_prunable=False))
    # Since max/ceil delay branches have slopes exceeding the required slope,
    # the smallest analytic margin is at their crossover: 48k and 24k.
    continuous = {
        'C006_minimum_delay_margin_samples': 2048 - 2*48000/65 - 5,
        'C007_minimum_finalization_budget_margin_samples': 2048 - 4*24000/65 - 7,
        'explanation': 'For sr below crossover the fixed delay margin decreases; above it the lower bound coefficient*sr/48000 grows faster than required support. Ceil only increases delay.'}
    assert min(v for v in continuous.values() if isinstance(v, float)) > 0
    positive_stencils = [104, 109, 117]
    reported_minimum = 0
    for index in positive_stencils:
        reported_minimum = min(reported_minimum, index)
    assert reported_minimum != min(positive_stencils)
    defects = [
        dict(id='D008-1', severity='diagnostic', candidates=['C006','C007'],
             source='P100Observation.minimumRead default 0; interpolate uses min(previous,i-1)',
             counterexample=dict(actual_requested_lower_indices=positive_stencils,
                                 true_minimum=min(positive_stencils), reported_minimum=reported_minimum),
             implication='Positive-only read ranges report a fictitious zero minimum; this does not alter DSP reads.'),
        dict(id='D008-2', severity='bounded fallback / incomplete capacity proof', candidates=['C006','C007'],
             source='advanceClocks reseeds after every inactive interval; old generations remain in the retained grain queue',
             counterexample='Sustained voiced input, Link false/true on alternating ticks: 1025th seed rejected 2048 samples after the first voiced seed at every checked rate. Synthetic queue origin is the first seed, not plugin reset.',
             implication='The stated <=579 retained-center bound applies to a continuous generation, not arbitrary eligibility changes. Rejections are counted and safe; coverage/transition behavior needs native qualification.'),
    ]
    after = {p: sha256(ROOT / p) for p in FILES}
    assert before == after
    report = dict(schema=1, agent='P100-agent008', scope='independent source audit and synthetic arithmetic; no native execution, audio, hosting or vendor inspection',
                  command=f'{sys.executable} -B {Path(__file__).resolve()}', dsp_lab=runtime,
                  source_sha256=before, stable_sources=True,
                  domain=dict(rate_hz=[8000,192000], analysis_hz=[65,1000], P=[.5,2], F=[.5,2], mode='Transpose', link=False),
                  equations=dict(cursor='t=n-D; source step is exactly1, independent of P/F', read='q-t=-age+(F-1)*u', stencil='floor(q)-1 through floor(q)+2',
                                 history='H>=ceil(D+A+S+4)+1', counter_overflow='full reset at INT64_MAX-4*History'),
                  bounds=rows, extremal_stencils=stencils, continuous_rate_argument=continuous,
                  reseed_counterexamples=bursts, defects=defects,
                  conclusions=['32768 history, delayed dry/generation reads, fallback history, and checked Catmull-Rom indexing are conditionally safe under the reviewed source bounds.',
                               'C007 finalization has ample lookahead; pending grains are excluded from interpolation and retained at maximum possible support.',
                               'No source cursor multiplication by P/F, positive overwritten-as-zero case, or unguarded future ring read was found.',
                               'Analytical bounds do not establish native observations, tracker correctness, audible timing, alias quality, or Little AlterBoy fidelity.'])
    write_json(OUT, report)
    print(str(OUT))


if __name__ == '__main__':
    main()
