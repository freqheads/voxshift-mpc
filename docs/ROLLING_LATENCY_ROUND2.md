# Rolling latency: follow-on study

The previous efficiency campaign is merged into main at `45f15fa`.
This follow-on study continues work on callback headroom and transformed
response. Studio remains the default. The rolling renderer has no fixed
2,048-sample output queue; that alone does not qualify its sound, response or
execution cost.

At 44.1 kHz, a fixed 128-frame callback has **2.902494 ms** to finish. The
additional goals remain mean cost at most 2 ms, p99 at most 2.4 ms and no
observed callback at or above the deadline. Transformed response below 5 ms,
preferably below 1 ms, is a separate objective. These measurements do not
establish physical monitoring delay or installed MPC application performance.

## Reusing capture calculations

Two optional changes reuse work within a model capture:

- Skip the outer log/significance metadata loop when the selected envelope
  does not use it. Retain peak, magnitude-floor and phase metadata.
- Store spectrum magnitudes in existing envelope scratch, so later envelope
  passes reuse the same values instead of repeating complex magnitudes.

The combined candidate preserves output, ten stems and full serialized
diagnostics exactly in 250 paired cases under production and disabled
contraction. Four additional captures compare the disabled changes with
merged main. Detached envelope checks cover both capacities, four envelope
profiles, silence, reset and rejected model updates. This is a finite
preservation result, not independent pitch/formant or listening acceptance.

The actual SDK wrapper was built for Mac and ARM64 with the same frozen
headers and explicit compiler/macro receipts. Untimed cross-candidate quality
and each binary's own output/state identity passed before timing. Each cell
below aggregates six runs of 2,048 callbacks following 242 warmup callbacks.
All rows and outliers are retained.

| MPC candidate input | Mean wall time | p99 | Maximum | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: |
| 65 Hz diagnostic | 1.844 ms | 2.762 ms | 3.447 ms | 62 / 12,288 |
| 110 Hz diagnostic | 1.392 ms | 2.072 ms | 2.314 ms | 0 / 12,288 |

Paired median process-CPU reductions are 4.21% and 3.61%, respectively. The
65 Hz reference has 174 wall deadline misses and 44 CPU deadline misses; the
candidate has 62 wall misses and no CPU misses. CPU improvement does not
remove wall scheduling delays. The 65 Hz deadline and p99 goals still fail.
Different measurement windows are not combined into a cumulative speedup.

The Mac comparison reduces paired process CPU by 2.31% and 1.71%; its largest
candidate wall callback is 2.023 ms. Mac performance does not qualify MPC.
The [source-bound report](../evidence/latency-round2/capture-metadata.json)
contains source identities, quality scope and unfiltered aggregate statistics.
Full synthetic callback rows remain in the local campaign; source paths and
hashes identify those supplemental records. Temporary device test binaries and
generated payloads were removed after measurement. No private recording was
transferred and no installed plugin was changed.

## Compiler and prepared-table checks

An isolated O2/O3 comparison keeps capture metadata reuse enabled and preserves
all 250 paired outputs, stems and diagnostics exactly. On MPC, the paired
median CPU reductions are only 0.027% at 65 Hz and 0.072% at 110 Hz. At 65 Hz,
O3 misses 88 wall deadlines versus 38 for O2 in that same measurement window;
its maximum is 3.563 ms. The actual ARM O2/O3 plugin binaries are
byte-identical (SHA-256 `b4d3f45653e0e7dfa8445cc5261c6a4c6db7e8726095c633617aa76e24e65a31`);
there is no code-generation improvement on that target. O3 remains unselected. Its Mac CPU reductions of
2.58% and 3.14% do not establish an MPC gain. The
[compiler report](../evidence/latency-round2/compiler-o3.json) retains the
unfiltered reference and candidate distributions, including Mac outliers.

The prepared float-difference reader passes all 250 paired finite quality
cases under both contraction policies. Output, all ten stems and ordinary
snapshot/control/schedule diagnostics match exactly between its enabled and
disabled builds. Raw diagnostic serialization differs in the explicitly
declared `engine_bytes` field: 3,011,824 versus 3,077,368 bytes. Older frozen
reference streams are a separate tolerance comparison, with all limits
unchanged; they are not claimed byte-identical. Actual setup/readiness checks
cover profiles 1–4, reset and unsupported rounding mode. The
[quality receipt](../evidence/latency-round2/prepared-delta-quality.json)
records its original editable-header source binding. The SDK timing build
uses the same header bytes from published commit `96a079d`, verified through
a fresh Git install. In its separate six-pair MPC timing window, process CPU
regresses by 0.25% at 65 Hz and 0.72% at 110 Hz. The 65 Hz candidate has
23 wall deadline misses, p99 2.653 ms and maximum 3.276 ms. Its observed wall
time improvement does not establish compute improvement. It remains unselected;
the [timing report](../evidence/latency-round2/prepared-delta-timing.json)
retains both distributions and the independent audit is separate evidence.

## Paired-step cache evaluation

The optional shared paired-step view changes evaluation grouping while retaining
the same cache, frame ring, source support, capture cadence and final session
validation. In 250 paired core cases, final output and raw diagnostics match
exactly, as do all ten stems in 248 cases. Two 8 kHz sine cases have innovation
stem differences below 9e-16 FS. Both engines occupy 3,011,824 bytes. Every
unchanged numerical, spectral, quiet-band and applicable harmonic gate passes.
This finite preservation result does not establish pitch/formant response or
listening acceptance.

The actual SDK wrapper uses published shared commit `956fda7` and matching
frozen source/header hashes. OWN and CROSS quality checks precede timing. MPC
paired median process-CPU reductions are 0.73% at 65 Hz and 1.04% at 110 Hz.
The 65 Hz candidate has mean wall time 1.869 ms, p99 2.770 ms and maximum
3.455 ms, with 83 wall misses versus 48 for its reference; neither has a CPU
deadline miss. At 110 Hz neither variant misses a deadline. The candidate
remains unselected. The Mac results establish no MPC improvement. See the
[paired-cache report](../evidence/latency-round2/paired-cache.json) for all
unfiltered distributions and quality scope. Temporary synthetic device payloads
were removed; the installed plugin and MPC app were unchanged.


## Prepared power-basis cache

A separate optional shared owner converts FIR coefficients into a degree-nine
power basis during setup. New cached frames are formed directly with those
coefficients; reads use Horner or Estrin evaluation. It retains the raw owners,
source support, update clock and whole-batch fallback. There is no per-read
conversion of old frames or additional output queue.

Across 250 triplets (750 captures), both candidates pass the unchanged core
quality gates. Final output matches the ordinary cache in every case. All ten
stems and ordinary diagnostics match in 246 cases; four sine cases have tiny
innovation-field differences at most 1.12e-16 FS. The owner adds 40 bytes and
its borrowed session adds eight bytes; engine size is 3,011,864 bytes. These
are finite preservation results, with independent response and listening
qualification still outstanding.

Using the matching fresh Git pin `7c6dd6e`, paired MPC process-CPU reductions
at 65 Hz are 2.15% for Horner and 3.36% for Estrin; at 110 Hz they are 1.38%
and 2.35%. In its same-window comparison, Estrin has 45 wall deadline misses
versus 111 for its reference. Its 65 Hz mean wall time is 1.829 ms, p99
2.757 ms and maximum 3.247 ms. Both have zero CPU deadline misses. Neither
candidate meets the low-note wall deadline/p99 goals. All 110 Hz variants have
zero observed deadline misses. The
[power-cache report](../evidence/latency-round2/power-cache.json) retains
unfiltered distributions. Independent source/plan and raw-row checks pass: 196,608 callback rows,
96 OWN identities and eight distinct CROSS checks. The summary’s CROSS index
keeps only the last comparison per case; all distinct CROSS files and their
pre-timing gate order remain retained. Temporary device payloads were removed after measurement.
The installed plugin was unchanged.


## Combined local checks

The next build combines Estrin evaluation with removal of one duplicate caller
geometry check and optional interior envelope weights. The shared cache and
original fallback retain their finite-age, bounds, epoch and whole-session
validation. Weights reuse an identical ordered sequence for full triangular
vocal-envelope windows; truncated edges retain their original loop.

All 250 combined core cases pass unchanged gates and match prior power2 output,
ten stems and raw diagnostics exactly. Four extra isolated-weight captures are
included in the 504-capture cohort. Every core and SDK timing case uses
`sourceLineNaturalCubic`, whose triangular interior-weight path is inactive.
These runs establish no weights-specific CPU gain or complete vocal180/vocal300
integration claim; their detached model checks are separate evidence.

MPC paired CPU reductions against the same-window metadata-enabled reference
are 3.41% at 65 Hz and 2.23% at 110 Hz. The 65 Hz candidate has 35 wall misses
versus 41, mean wall time 1.805 ms, p99 2.719 ms and maximum 3.606 ms. Its
maximum CPU time is 2.700 ms, with no CPU misses. Both 110 Hz variants have
zero deadlines, but candidate wall mean regresses from 1.336 ms to 1.412 ms.
The wall/p99 goals remain unmet.

Mac outliers remain: reference65 has two wall misses/max4.085 ms;
candidate110 has five/max5.653 ms. The
[full scalar report](../evidence/latency-round2/local-combined.json) and
independent audit retain all 98,304 rows,48 OWN identities and four CROSS
comparisons, with4,522 checks passing. Device payloads were removed; this is
not an installed MPC application or physical monitoring-latency result.

## Pitch-estimate numerical repair

An independent trace found a finite negative rolling difference at one lag
even though literal current-history reconstruction is positive. At 48 kHz
and 800 Hz this rejects a correct estimate and creates a 64-sample unmodelled
gap. The targeted shared repair reconstructs only finite negative lags from
the exact current history and re-estimates at the same sample clock.
It does not clamp by epsilon, shorten history or change cadence.

The focused prefix test removes that gap, with identical output and trace
before the event. It does not qualify the full post-event response. The
maintained caller is still experimental and needs integrated qualification.
The additive DSP Lab repair, prepared coefficient, paired-view and power-history APIs are published
at the historical dev20 commit `7c6dd6ec93fda02e96fc8dbef047d3fb803bd9cf` in
[DSP Lab draft PR #22](https://github.com/freqheads/dsp-lab/pull/22). At that
checkpoint both consumer requirements selected it, and a clean Git installation
verified version `1.2.0.dev20` and the tested shared header identities. The
capture-metadata timing above intentionally retains the earlier dev17 pin
to isolate its two local changes; it is not timing evidence for the new pin.

## Final local composition

The current published shared pin is
`2eee12f04f6883c447615d6c4f16ecaf4d028ac7` (`1.2.0.dev21`). The final local
consumer binds engine `388c65b5`, envelope `17269796` and policy `756eb8c5`;
the [source-bound receipt](../evidence/latency-round2/final-local-quality.json)
contains full hashes and links the original reports. Historical timings above
keep their original pins and are not timings of this composition.

The optional helpers reuse an accepted capture peak, reuse an exact original-bin
magnitude, and optionally replace a Natural source-envelope exp/log roundtrip.
The [API reference](api/cycle-envelope.md) defines units, original-bin lifetime,
rounding, rejection and whole-path fallback requirements. All new switches
default to zero and add no host control or saved-state field.

| Variant | Pitch backend / update | Peak reuse | Exact target magnitude | Natural approximation | Measured engine bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| 0 | Ordinary NEON / deferred8 | 0 | 0 | 0 | 3,011,864 |
| 1 | SoA / deferred8 | 1 | 1 | 0 | 3,011,912 |
| 2 | SoA / deferred8 | 1 | 1 | 1 | 3,011,912 |
| 3 | TwoSum / eager | 1 | 1 | 1 | 3,011,848 |

All use profile 3, paired FFT/read sessions, Estrin power2, cache-owned geometry,
metadata elision and magnitude cache. Interior weights are compiled in but
inactive for the actual `sourceLineNaturalCubic` envelope. Prepared differences,
negative-difference repair, paired-step view, binary-product, periodic,
settled-generation and interval-only options stay disabled. The
[backend guide](ROLLING100_PITCH_BACKENDS073.md#current-published-composition)
explains the update-policy difference in variant 3.

Across 250 quartets (1,000 complete-core captures), every variant passes the
unchanged numerical, diagnostic, spectral/quiet-HF and applicable harmonic
gates under production and disabled contraction at five rates. All six variant
pairs have exact float32 output, ten stems and complete snapshots in every case.
Full diagnostic records are retained: variants 1/2 match exactly; other pairs
differ only by measured engine size. Variant 0 also matches the prior combined
cohort, and ordinary Studio/default-zero preprocessing is preserved.

The Natural shortcut is still a declared roundoff approximation; detached
coefficient and working-state differences remain evidence even where float32
rendered samples match. Eligible Natural bins bypass the exact magnitude helper;
its fallback uses that helper when enabled. No duplicate saving is implied.
The receipt also records finite compile/rejection, fallback, layout and failure
checks. This extends the earlier three-mode core result; neither result is
native/VST3 SDK, target callback or production admission.

## Final callback comparison

The matching SDK build uses the published dev21 headers and the four variants
above. Each variant passed its own complete output/state/observer identity
checks and all three cross-candidate quality checks before timing. Each table
cell aggregates six AB/BA pairs with 242 warmup and 2,048 measured callbacks per
run. These are new same-window comparisons against `final-original`, which
already includes the prior power/cache improvements. Percentages from different
windows must not be added together.

| MPC input / candidate | Paired CPU reduction | Mean wall | p99 wall | Maximum wall | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| 65 Hz / exact SoA | 2.52% | 1.768 ms | 2.646 ms | 3.275 ms | 31 / 12,288 |
| 65 Hz / approximate SoA | 4.01% | 1.674 ms | 2.499 ms | 3.182 ms | 5 / 12,288 |
| 65 Hz / approximate TwoSum/eager | −7.25% | 1.922 ms | 2.716 ms | 3.126 ms | 31 / 12,288 |
| 110 Hz / exact SoA | 2.65% | 1.341 ms | 1.913 ms | 2.138 ms | 0 / 12,288 |
| 110 Hz / approximate SoA | 4.38% | 1.236 ms | 1.694 ms | 1.916 ms | 0 / 12,288 |
| 110 Hz / approximate TwoSum/eager | −11.90% | 1.544 ms | 2.089 ms | 2.308 ms | 0 / 12,288 |

Positive percentages are improvements; TwoSum/eager regresses and remains
unselected. The approximate SoA reference has 15 low-note wall misses versus
the candidate's five. Every MPC cell has zero process-CPU deadline misses, but
every candidate still fails the 65 Hz wall deadline and p99 headroom goals.
The broader 61-case timing qualification was therefore not run. No candidate
is admitted for production. The exact SoA 110 Hz pooled wall mean also regresses
slightly, despite its CPU reduction.

All Mac outliers remain in the [full scalar report](../evidence/latency-round2/final-composition-timing.json).
The Mac TwoSum/eager 110 Hz candidate has one wall miss and maximum 3.870 ms;
its reference has one miss/max 3.143 ms. The exact SoA 110 Hz reference has one
miss/max 4.001 ms. Other Mac candidate cells have no observed misses. Mac timing
does not establish MPC performance.

The SDK probe invokes whole `processReplacing` callbacks back-to-back, without
a periodic audio-device release. Its wall clock includes preemption and its
process CPU clock has different scope; neither is an installed MPC audio-host
scheduling measurement. Setup, parameter setters, warmup, I/O and teardown are
outside the clocks. CPU identifiers are sampled only at callback boundaries.
The probe sets/restores the SDK denormal mode internally; surrounding rounding
queries do not record the full in-callback floating-point environment.
Temporary device payloads were removed. Studio remains the ordinary default,
and no installation or restart was performed.

These finite checks do not resolve independent absolute pitch/formant/stereo
response, listening, physical monitoring or inherited state/NaN issues.
Earlier transformed-response failures remain blockers; zero output queue does
not establish response below 5 ms.

## Independent signal laws and retained failures

A separate calibrated native study tests the original and approximate SoA builds
at 65/110 Hz across all nine −12/0/+12 Pitch/Formant combinations. Source-only
observer calibration precedes plugin output access. All 72 output-channel pitch
checks pass within 25 cents (largest observed error 0.064 cents). Each variant
has 14 formant cases pass the one-semitone criterion and four remain inconclusive
because harmonic spacing limits resolution. All 160 identifiable-lobe checks
pass; the largest error is 0.533 semitones. This is a steady-state diagnostic
result, separate from transformed response, real vocals and listening.

The [full scalar receipt](../evidence/latency-round2/functional-signal-laws.json)
retains every failure and inconclusive result. Four prospective whole-native
neutral exact-unity checks fail, with maximum difference 1.1921e-7 FS. The accepted
native Output setting maps to +7.1526e-7 dB, rather than exact unity, and all four
outputs equal the source multiplied by that mapping. This is a descriptive
explanation; the frozen exact-unity gate remains failed. The raw transformed
peak reaches **4.57453 FS** in this extreme-control diagnostic. No gain fitting,
normalization or output-headroom acceptance is inferred.

A separate source-bound regression confirms that all four final builds retain
the known 48 kHz/800 Hz finite-negative difference at frame 6,402, followed by
64 frames without selected pitch evidence. Repair remains disabled. Twelve
observer/parity captures match complete output, ten stems and public traces.
This is preserved failure evidence, not a repaired tracker or a response pass.

## Experimental source switches

All switches below default to `0`; none adds a host parameter or saved-state
field. Supply them as compile definitions only in a declared research build.

| Compile definition | Behavior and limits |
| --- | --- |
| `VOXSHIFT_RESEARCH_SKIP_NON_R4_METADATA` | Skips unused capture metadata for non-R4 envelopes in nonzero runtime profiles. |
| `VOXSHIFT_RESEARCH_ENVELOPE_MAGNITUDE_CACHE` | Reuses magnitudes in extended-capacity envelope scratch in nonzero runtime profiles; detached default-capacity behavior is retained. |
| `VOXSHIFT_RESEARCH_SETTLED_GENERATION_READS` | Avoids previous-generation reads after a completed blend, with fallback guards. Its first MPC CPU benefit was below 1% and did not meet the deadline; it is unselected. |
| `VOXSHIFT_RESEARCH_INTERVAL_CAPTURE_ONLY` | With a nonzero capture interval, suppresses intervening crossing captures. Changes scheduling and model age; the first unchanged numerical/spectral preflight failed, so it remains rejected. Zero interval retains crossing captures. |
| `VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR` | Requires the new shared API and a nonzero runtime profile. Applies only to adaptive tracker estimates; scratch holds 32 repairs and each application permits 32,768 pair evaluations. This is not a complete-callback work bound. |
| `VOXSHIFT_RESEARCH_PREPARED_FLOAT_DELTAS` | Selects the separate prepared float-difference reader in nonzero runtime profiles. Setup and every rendering thread must retain round-to-nearest throughout use; setup checks alone cannot establish another thread's lifetime policy. The matching cache-basis overload is published; finite quality passes, but its separate MPC CPU comparison regresses and it remains unselected. |
| `VOXSHIFT_RESEARCH_PAIRED_CACHE_EVALUATION` | Selects the shared paired-step view only with profile 3 and cached read sessions. Finite quality passes; the MPC primary timing does not meet the low-note deadline goals. |
| `VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION` | Experimental degree-nine power FIR cache: 0 ordinary, 1 Horner, 2 Estrin. Requires profile 3/read sessions and rejects unqualified combinations. Finite core quality passes; separate primary MPC timing improves CPU but still fails low-note wall deadline/p99 goals. No default change. |
| `VOXSHIFT_RESEARCH_CACHE_OWNS_GEOMETRY` | Removes the duplicate caller support/floor guard with profile3/readsession1 and ordinary or power2 cache; shared checks/full fallback remain. |
| `VOXSHIFT_RESEARCH_ENVELOPE_INTERIOR_WEIGHTS` | Reuses ordered interior coefficients for vocal180/vocal300 profiles. The measured natural profile does not execute this path; no weights-specific CPU gain is established. |
| `VOXSHIFT_RESEARCH_PITCH_BACKEND` | 0 retains the original tracker schedule; 1 selects eager TwoSum; 2 selects SoA/deferred8. Nonzero modes require profile 3/common rolling/paired FFT/read sessions and the matching published dev21 API. Mode 1 changes the update policy; final finite core checks establish no callback gain. |
| `VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE` | 0/1; in nonzero runtime profiles, reports the exact accepted analysis peak so capture can reuse it. Rejection retains the original scan and failure path. |
| `VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE` | 0/1; in nonzero runtime profiles, passes the exact same-operation original-bin magnitude to an explicit helper. Finite stale or mismatched values are outside the contract. |
| `VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE` | 0/1; profile 3 and lifetime round-to-nearest only. Natural valid significant source bins with magnitude in inclusive `[2^-48,2^48]` may bypass the source exp/log roundtrip. This is an approximation; other cases retain the declared exact-helper/original fallback. |

`AdaptiveVoiceTracker::negativeDifferenceRepairStatistics()` is available only
with repair enabled. It returns detached counters by value and requires
processing to be suspended and serialized against prepare/reset/tick. It is
not an audio-thread telemetry or automation interface. Reset clears counters;
the fixed caller-owned scratch adds no processing-time allocation.

With prepared differences enabled, the suspended query
`RealtimeEngine::preparedFloatDeltasReady()` reports whether setup accepted the
prepared bank. A false result retains the ordinary checked float path and its
complete-call fallback. A true result does not certify a later host callback's
floating-point mode. The separate owner adds 65,536 bytes of slope payload
plus readiness and padding, with no output queue or new sample history.

Reusable repair and coefficient preparation live in DSP Lab. VoxShift retains
capture composition, acceptance thresholds and fixture policy. Historical
response failures, quiet-band failures and rejected table-density experiments
remain failures. The next candidates require complete signal, response,
stereo, state and callback checks before any default promotion.
