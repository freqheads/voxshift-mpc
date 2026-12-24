# Rolling adaptive efficiency qualification

This is an ongoing development study of the common-tracker rolling renderer.
Studio remains the ordinary build default. The previous rolling campaign was
merged and pushed before this study began. See the [research notes](THROUGHPUT100_RESEARCH.md)
for cited methods and [renderer selection](api/renderers.md) for build choices.

## Complete callback measurements

Actual ARM64 SDK callbacks run on the MPC at 44.1 kHz with a fixed 128-frame
buffer. The deadline is 2.902494 ms. Each row below describes six runs of
2,048 measured callbacks, after 242 warmup callbacks per run. Every callback
and outlier is retained. These are standalone SDK measurements; they do not
measure the installed application's scheduling or physical monitoring delay.

| Cached degree-nine history candidate | Mean | p99 | Maximum | Deadline misses |
| --- | ---: | ---: | ---: | ---: |
| 110 Hz diagnostic input | 1.553 ms | 2.295 ms | 2.622 ms | 0 / 12,288 |
| 65 Hz diagnostic input | 2.200 ms | 3.465 ms | 4.249 ms | 2,691 / 12,288 |

These are separate cohorts. Direct paired process-CPU reductions against each
cohort's corresponding pre-cache candidate are approximately 15.1% and 21.7%,
respectively. They are not comparisons with the original Studio renderer.
An independent audit verified 56 execution receipts, all 98,304 measured rows
across four comparisons, and exact output and serialized observer agreement
with every timed binary's own untimed preflight. The low-frequency case still
fails the callback deadline. Passing one input does not qualify promotion.

Later public-runtime experiments add paired double transforms and validated
cache read sessions. The latest session comparison reports:

| Public double cache, paired transforms and read session | Mean | p99 | Maximum | Deadline misses |
| --- | ---: | ---: | ---: | ---: |
| 110 Hz diagnostic input | 1.461 ms | 2.143 ms | 2.408 ms | 0 / 12,288 |
| 65 Hz diagnostic input | 1.950 ms | 3.008 ms | 3.719 ms | 157 / 12,288 |

The paired-transform change reduces process CPU by about 7.5% at 65 Hz in its
own direct comparison; the read session reduces it by another 2.2% in a
separate direct comparison. These percentages have different reference runs
and are not added together. Float basis storage reduces memory but was slightly
slower on the measured MPC. All nine retained callback windows are available
in the [scalar timing report](../evidence/throughput100/callback-windows.json).
The 65 Hz case remains unqualified.

A later prepared binary-scale experiment preserves all 250 outputs, signal
stems and full diagnostics exactly. On the MPC it provides no process-CPU
improvement: the paired median changes are a 0.36% regression at 65 Hz and
essentially unchanged at 110 Hz. Its 65 Hz run still misses 69 of 12,288 wall
deadlines, with a 3.114 ms maximum. The lower observed wall tail in this
separate window does not establish a CPU gain. This flag stays disabled; the
read-session composition remains the preferred measured candidate.

The certified stereo periodic-reader experiment also preserves the tested
output, but process CPU regresses by 3.46% at 65 Hz and 1.21% at 110 Hz. It stays
disabled. A separate scheduling-only A76 compiler experiment keeps the original
A55 instruction set and floating-point settings and reduces paired process CPU
by 0.71% and 0.54%, respectively.

| Read-session composition with A76 scheduling | Mean | p99 | Maximum | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: |
| 110 Hz diagnostic input | 1.321 ms | 1.741 ms | 1.966 ms | 0 / 12,288 |
| 65 Hz diagnostic input | 1.812 ms | 2.543 ms | 3.085 ms | 46 / 12,288 |

The 65 Hz process-CPU maximum is 2.970 ms, with 34 CPU deadline misses.
This remains above the 2.902494 ms budget. These are separate paired cohorts;
percentages are not combined, and smaller machine code alone supplies no speed
claim. The original compiler policy remains the ordinary build recipe.

The final guarded paired-float FFT experiment passes the frozen synthetic
quality limits, including the exact A76 compiler cohort and tail/denormal
checks, with a 2.22e-6 full-scale maximum sample error. Complete callback CPU
regresses by 9.15% at 65 Hz and 6.11% at 110 Hz. The selected optional rolling
composition therefore keeps paired double transforms and ReadSession. The
[unapplied float research patch and reproduction guide](../research/throughput100/guarded-paired-float.md)
retain its code, guards, measured costs and explicit unqualified scopes.

An [independent audit](../evidence/throughput100/independent-audit.json) verifies
79,627 checks and all 344,064 unfiltered callback rows from windows 9–15,
including source/compiler bindings and complete own-run identities. This
checks retained receipts and source; deleted synthetic scratch payloads were
not re-rendered or reanalyzed. Audit integrity does not establish admission.

## Signal checks

The cached candidate passes the frozen synthetic scalar, high-frequency,
quiet-band and harmonic checks. The published double-cache/read-session
composition also passes all 40 unfitted comparisons on four authorized local
vocal clips, across five settings and two compiler contraction configurations.
Its maximum sample difference is 7.16e-7 full scale, all dry stems are exact and
neither side has a detected dropout. Internal source-frequency differences are
zero on 3,010 jointly voiced observations. Full audio, private input identities
and detailed traces stay local. The
[sanitized published-composition vocal report](../evidence/throughput100/published-vocal-preservation.json)
records aggregate scope and retained baseline anomalies; the
[earlier cached-composition report](../evidence/throughput100/cached-vocal-preservation.json)
remains unchanged. These are preservation results on the fixed development
cohort. They do not provide natural-vocal pitch/formant ground truth, listening
acceptance or qualification for a future float FFT composition.

Independent checks of the read-session and prepared-binary compositions pass
all 18 steady-state pitch/formant cases and 55 required stereo cases. The
independent-note stress cases remain failed outside the common one-voice
contract, and inherited startup failures remain visible.

The calibrated transformed-response study retains ten failed timing-regression
rows at 48 kHz against the original rolling baseline, with 24–72 additional
frames and seven failed confirmation rows. The read-session and binary-product
compositions are identical throughout that study. At 44.1 kHz there are no
corresponding relative-regression rows, but seven of 15 late feature tags remain
unrecognized. These outcomes do not qualify a sub-5 ms transformed response.
The corrected NaturalCubic profile was frozen before a fresh rerun; all outputs,
stems, diagnostics and observer traces exactly reproduce the retained first
attempt. No fixture or threshold was relaxed. See the
[sanitized signal report](../evidence/throughput100/signal-qualification.json)
for the rates, recognition windows, steady-state results and remaining scope.
The rejected certified-periodic composition passed its kernel, full synthetic
preservation and native/ARM primary preflights. Independent absolute, stereo
and transformed-response checks were not repeated for that rejected variant.

The final published double/read-session source also passes the native build
and VST3 adapter suite. The actual exported VST3 and native plugin produce
byte-identical output on nine declared synthetic cases. VST3 state replay and
invalid-state preservation pass separate adapter checks. The ordinary JUCE Release
build uses effective O3, while the native SDK recipe uses O2; the exported
comparison tests that concrete boundary.

All 61 native control workloads and 17 reset-boundary prefixes pass on the
tuned SDK candidate, with 470 plugin executions and 61 source-only fixtures.
The [public runtime matrix](THROUGHPUT_RUNTIME_CHECK.md) also passes all nine
compositions under default and disabled contraction from a clean source
export and the published pin. It covers 36 compiled probes and 6,631,200
stereo frames, with exact reset/replay Float bits. These checks retain their
format, platform and fixture limits; they do not establish full-workload ARM
deadlines or installed-host scheduling.

## Remaining admission

The rolling renderer has no original 2,048-sample output queue. Pitch acquisition,
transformed-response settling, callback execution and physical roundtrip delay
remain distinct measurements. Promotion requires complete callback headroom
across the declared workloads, intended parameter and stereo behavior, lifecycle
and adapter checks, and listening acceptance. No threshold, fixture, exclusion,
normalization or fitted alignment is changed to obtain a pass. The [sound policy](../evidence/throughput100/policy-v1.json)
and [44.1 kHz callback policy](../evidence/throughput100/cpu-primary-44100-v1.json)
remain frozen while the next candidates are evaluated.
