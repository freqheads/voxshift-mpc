# Adaptive evidence cache

`VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=1` enables an optional optimization
in `AdaptiveVoiceTracker`. It defaults to `0`. It changes no plugin parameter,
preset, host channel layout or saved-state field.

The crossing and full-range detectors still consume every chronological
analysis sample. The cache skips rebuilding aggregate evidence while both
detector results and the set of unexpired crossing candidates are unchanged.
It refreshes on a crossing publication, a full-range publication, reset, or the
first sample at which a candidate expires. For a finite candidate period `P`,
that expiry is the first integer age greater than `P`, namely `floor(P) + 1`.

Evidence ages and support bounds advance every sample. The original public
`updated` predicate remains unchanged, including selection changes on expiry.
The confidence threshold, harmonic alternatives, stability rule, confirmation
and provisional-pitch permissions remain unchanged. This optimization adds no
audio queue, detector history or confirmation wait.

## Build and lifecycle

Pass the definition through the existing compiler flags for a rolling build:

```text
-DVOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=1
```

Values other than `0` or `1` are rejected at compile time. The measured
configuration must identify its complete runtime policy and DSP Lab commit;
one extra definition does not replace the existing optimized rolling policy.
The ordinary Studio default is unchanged.

Prepare the tracker outside processing. Reset invalidates cached evidence and
the next ordinary tick rebuilds it. Tick and reset allocate no extra storage,
start no thread and perform no I/O. The enabled cache adds fixed per-instance
state for validity and the next expiry age. Mono and stereo composition remain
the engine's responsibility.

As with the existing exact-value caches, preserve the processing floating-point
environment and prepare/reset when it changes. Skipped arithmetic does not
replay floating-point exception flags or `errno`; the preservation objective
concerns published values and complete signal output.

## Qualification

The [focused recipe](../research/adaptive67/README.md) checks complete explicit
tracker fields and curves, exact expiry boundaries, reset and invalid input,
and complete engine output through automation, partitions and lifecycle changes.
The separate full-vocal bridge compares the literal source with the candidate
disabled and enabled, preserving complete output, all observer fields and raw
model-table bytes within each floating-point policy.

Performance requires separate paired measurements after correctness passes.
Keep startup, quiet/re-entry cases and callback outliers visible. A native
tracker or engine result does not qualify the MPC wrapper, the installed
project, helper-thread deadlines or CPU headroom on other hardware.

The first focused run passes 202 checks across twelve comparison pairs under
both contraction policies, with ARM64 flush-to-zero off/on checks for the
tracker. The separate [natural bridge](../evidence/blocked-pitch/dropout42/evidence-cache66-natural-run02/summary.json)
passes all 24 captures and 80 checks: complete output, 169 observer fields and
model-table bytes remain exact within each arithmetic policy. The earlier
bridge's cross-policy control-metadata failure is retained; the corrected plan
uses exact literal controls for each policy without adjusting audio or relaxing
output comparisons. These results establish preservation, not CPU improvement.

## Exploratory CPU observations

The completed [local performance cohort](../evidence/blocked-pitch/dropout42/metadata-cache67-performance-run03/summary.json)
contains 48 captures and 12,288 callbacks at 44.1 kHz / 128 frames. It is
explicitly exploratory shared-host evidence: other local plugin work continued,
with no quiet interval or controlled competing load. All timed outputs match
their untimed binary oracles, with positive tracker evidence or active engine
models/wet correction. These gates establish an active, output-preserving
workload; they do not establish a causal speedup.

Median descriptive process-CPU changes are mixed. The tracker observes
−2.60% / +1.63% for cold stable/changing input and +10.03% / +5.94% after the
declared warm prelude. The complete engine observes +9.80% / +1.52% cold and
−0.89% / −1.63% warm. Positive values mean lower candidate CPU. These ratios
are confounded by uncontrolled host work and must not be generalized to MPC.

Reference/candidate wall execution-cost misses are 7/12, process-CPU misses
0/0, and scheduled-finish misses 124/172. Every callback and outlier remains
in the raw evidence; these standalone observations are not installed-plugin
audio-dropout counts. Paced batch wall totals include waiting. The probe uses
OS process-startup floating-point state with RNE checked before/after, without
enforcing or observing denormal modes; it makes no production-FP claim.

The cache therefore remains default off. The
[consolidated report](../evidence/adaptive67/REPORT.md) preserves the focused and
natural checks, original metadata failure, two zero-timed prepared attempts,
exact source patch and cleanup. No device install, restart or performance
promotion follows from this study.

This cache does not change pitch selection or repair the reported pulsing.
See [adaptive analysis](ROLLING100_ADAPTIVE_ANALYSIS.md) for the detector and
confirmation policies, and [validation](VALIDATION.md) for acceptance limits.
