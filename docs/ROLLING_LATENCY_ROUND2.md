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

The shared pin at this checkpoint was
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

## Further callback headroom candidates

The requirements at this checkpoint selected DSP Lab dev22, commit
`95f53805efe73e0b6058492df14a5d1f84de9f54`. Its optional compact spline
factors and bounded normal-domain exponential are shared mechanisms. VoxShift
keeps their call sites, capture policy and acceptance limits local. Existing
studies above retain their original pins and results.

Three additional default-off switches build on the earlier approximate SoA
candidate. Compact factors reuse exact index-only spline calculations from one
immutable 400-byte engine owner. The single-divide option regroups bounded
Natural target scaling; the exponential option tries a bounded degree-nine
approximation only for that target envelope and retains the original fallback.
The [local API](api/cycle-envelope.md#further-natural-optimizations) documents
their domain, floating-point environment and failure contracts.

All 250 combined triplets (750 captures) pass the unchanged numerical,
spectral/quiet-HF, diagnostic and applicable harmonic gates under production
and disabled contraction. The new baseline matches the earlier approximate SoA
variant exactly in every case. Compact factors plus regrouping match output and
ten stems in 249 cases, with maximum difference 5.82e-11 FS. Adding the bounded
exponential has maximum difference 1.1921e-7 FS; its output matches exactly in
48 cases. All complete diagnostic differences and snapshots are retained.
Engine storage increases from 3,011,912 to 3,012,312 bytes. These are finite
preservation results; no callback speedup follows from operation counts.

The shared delivery passes 209 Python tests with three expected external-header
skips, all 50 CMake tests, API documentation checks, wheel/sdist and a fresh
wheel installation. A fresh Git installation of dev22 matches all 43 headers
used in the combined quality cohort. An initial local header-search failure and
network-blocked isolated package attempt remain recorded; corrected environment
and existing build tools pass. Historical reports are unchanged.

The next SDK build binds this exact source, published headers and three
selector combinations. Its native and ARM builds are complete; the subsequent OWN/CROSS and timing
results are reported below.
The new study uses a reviewed numerical-only projection of the original
acceptance policy and the existing generated diagnostic workload. Private
historical policy/cohort payloads are excluded from its executable dependency
checks. Numeric limits, fixtures, supports, masks, seeds and case order remain
unchanged; this is not a hermetic replay of the historical study.

## Next measured callback comparison

The matching dev22 SDK study compares the previous approximate SoA baseline
with compact factors plus single-division scaling, and with those two changes
plus the bounded target exponential. All actual native/ARM OWN/CROSS gates pass
before timing, including the SDK's FZ1 path. Each candidate retains six paired
runs and 12,288 measured callbacks per input/target. The independent audit passes
6,790 raw checks and 61 source checks across 196,608 rows, 96 exact OWN identities
and eight CROSS comparisons. Four CROSS comparisons are exact; the four with
bounded exp pass their original numerical limits with nonexact output.

| MPC input / candidate | Paired CPU reduction | Mean wall | p99 wall | Maximum wall | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| 65 Hz / compact + divide | 1.09% | 1.720 ms | 2.525 ms | 2.957 ms | 10 / 12,288 |
| 65 Hz / compact + divide + exp | 1.83% | 1.691 ms | 2.493 ms | 2.907 ms | 1 / 12,288 |
| 110 Hz / compact + divide | 0.94% | 1.257 ms | 1.854 ms | 2.078 ms | 0 / 12,288 |
| 110 Hz / compact + divide + exp | 1.21% | 1.276 ms | 1.833 ms | 2.028 ms | 0 / 12,288 |

These percentages are incremental comparisons against this study's baseline;
no cumulative speedup is calculated from different windows. The all-three
65 Hz reference has 11 wall misses versus the candidate's one. Its paired wall
median nevertheless regresses by 0.097%; fewer misses alone do not establish a
wall-time improvement. All MPC cells have zero CPU deadline misses. Neither
candidate meets the 65 Hz wall deadline or p99 headroom goals, so the broader
61-case timing qualification remains blocked.

The remaining callback takes 2.907132 ms, exceeding the 2.902494 ms deadline by
4.638 microseconds. Its process CPU time is 2.517082 ms. The corresponding
same-pair reference callback has wall/CPU 2.736210/2.545958 ms on another boundary
CPU. This observation does not identify the scheduler as the cause. The
[full scalar report](../evidence/latency-round2/next-composition-timing.json)
retains the single miss, neighbors and all untrimmed reference/candidate tails.
Mac 110 Hz outliers also remain: four candidate misses/max 4.000 ms without
bounded exp and ten/max 7.029 ms with it. Mac results do not qualify MPC.

Temporary device payloads were removed, and Quiet09 was explicitly closed.
Source/fixture/threshold semantics remain those declared above. The next
candidate investigates exact reuse of repeated unary calculations; this result
admits no default, installation, response-delay or production change.

## Exact control calculation reuse

The current requirements select dev23, commit
`14408a8869c6dcfd449c7cda8c153b2607a7a13a`. The new shared
`ExactUnaryCache<double>` stores a pure function's last finite input/result bits.
VoxShift uses two separate owners for Pitch/Formant calculations, with explicit
reset, function/context and stable-FP lifetime requirements. Signed-zero keys
remain distinct; nonfinite input or result never remains cached.

Mode 1 caches `exp2` after forming the original clamped/divided argument every
sample. Mode 2 forms the same clamped semitone input every sample and caches
both the original division and `exp2`. Both recalculate on a changed key.
Mode 2 distinguishes some inputs that mode 1 maps to the same divided argument;
the retained call-count witnesses show this tradeoff rather than assuming every
workload improves. There is no approximation, changed smoothing, capture
cadence, input history or audio queue. The [engine API](api/engine.md#optional-exact-control-ratio-reuse)
documents the local contract.

Across 250 triplets / 750 captures under production and disabled contraction,
all three pairs have exact complete output, ten stems and snapshots. The two
cache modes also have exact full diagnostics; comparisons with the uncached
baseline differ only by the measured 48-byte engine increase. Ordinary Studio,
explicit rolling and prior mode-1 preprocessing checks pass, as do lifecycle,
reset, automation, modes, Link, rate and FP-mode witnesses. These checks do not
establish a callback speedup. The matching SDK results follow below.

The shared delivery passes 211 Python tests with three expected external-header
skips, all 52 CMake tests, API checks, wheel/sdist and a fresh wheel install.
The published Git pin matches all 44 qualified shared headers exactly. The cache
is available through its explicit header; the ordinary runtime umbrella remains
unchanged. The format/control suites pass for frozen engine `4969165b` with
dev22: ordinary Studio and rolling-base profile3 with paired FFT/read sessions,
while the other research switches stay zero. The current source has separate
exact-token proof with the new cache disabled. These format checks do not
execute the opt-in Natural optimizations or cache modes, and they do not host
the exported VST3 bundle. No hardware monitoring-delay result is inferred.

## Exact reuse callback results

The dev23 SDK study compares the earlier all-three baseline with cache modes
1 and 2. All eight native/ARM CROSS comparisons are now exact, as are all 96
complete timed OWN output/state identities. The independent audit passes 6,798
raw checks and 64 source checks across 196,608 rows and 12 untimed preflights.
Every row and outlier remains included.

| MPC input / candidate | Paired CPU reduction | Mean wall | p99 wall | Maximum wall | Wall deadline misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| 65 Hz / exp2 cache | 0.43% | 1.676 ms | 2.484 ms | 2.917 ms | 1 / 12,288 |
| 65 Hz / division + exp2 cache | −1.28% | 1.728 ms | 2.539 ms | 3.187 ms | 13 / 12,288 |
| 110 Hz / exp2 cache | 0.47% | 1.216 ms | 1.675 ms | 1.879 ms | 0 / 12,288 |
| 110 Hz / division + exp2 cache | −0.26% | 1.298 ms | 1.880 ms | 2.081 ms | 0 / 12,288 |

Mode 1 provides a small incremental CPU improvement; its same-window 65 Hz
reference has six wall misses versus the candidate's one. The remaining
callback takes 2.917333 ms, 14.839 microseconds above the unchanged deadline,
with process CPU 2.523501 ms. It still fails both the deadline and p99 headroom
goals. Mode 2 regresses CPU and remains unselected. Its reference has zero
observed wall misses, but maximum 2.902458 ms leaves only 36.331 ns of measured
margin; its p99 still exceeds 2.4 ms. No robust headroom follows from that count.
All MPC process-CPU maxima remain below the deadline.

The [full scalar report](../evidence/latency-round2/memo-composition-timing.json)
retains every reference/candidate distribution, the remaining miss and all
13 mode-2 misses. The Mac mode-2 reference has 12 wall misses and maximum
13.035125 ms; these remain evidence. Wall minus process CPU alone does not
identify a scheduler cause. Percentages are same-window comparisons, not a
cumulative gain assembled from separate studies.

A final [assembly screen](../evidence/latency-round2/broadcast-screen.json)
rejects speculative prebroadcast storage before implementation: the actual
ARM tracker already uses replicate-load instructions, with no separate
broadcast instruction to remove. Extra arrays would add storage and pressure;
no backend or speedup is claimed. Source operation counts alone are insufficient.

These are focused low-note stress measurements, not a proven worst-case bound.
All knob extremes, modes, automation/stereo transitions, loaded projects and the
MPC app's audio scheduler retain broader qualification requirements. The averages
include the fixture's silence; p99/max and all tails remain mandatory. The
primary headroom failure blocks the full 61-case timing qualification.
Studio remains the ordinary default, and no plugin installation or restart was
performed. Known response, pitch-gap, malformed-state/NaN, listening and physical
monitoring-delay blockers remain. The current changes are published research
options rather than a production admission.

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
| `VOXSHIFT_RESEARCH_PITCH_BACKEND` | 0 retains the original tracker schedule; 1 selects eager TwoSum; 2 selects ordinary Neumaier SoA/deferred8; 3 selects the separate experimental FFT owner; 4 selects shared dev29 SoA TwoSum/deferred8/startup8. Nonzero modes require profile 3/common rolling/paired FFT/read sessions and the matching published pin (`a565afbbbfeeaeebe193451c12f1a19dc6deb69a` in the dev29 study). Selector 4 additionally requires batched startup 1 and rejects Studio/guided at the public entry; selector 3 rejects Neumaier startup 1. Old modes/defaults remain unchanged. Selector-4 native and MPC synthetic preflights pass; the MPC callback screen retains one cold deadline miss and six untimed cases. See the [current API and validation scopes](TWOSUM_PITCH_BACKEND.md); historical finite core checks establish no callback gain. |
| `VOXSHIFT_RESEARCH_CAPTURE_ENVELOPE_PEAK_REUSE` | 0/1; in nonzero runtime profiles, reports the exact accepted analysis peak so capture can reuse it. Rejection retains the original scan and failure path. |
| `VOXSHIFT_RESEARCH_PITCH_BACKEND=5` | Optional dev30 four-lag replay with the same selector-4 composition requirements, separate storage and original per-lag arithmetic. It retains eight-sample scheduling and history/publication timing. See [API and qualification](INTERLEAVED_PITCH_REPLAY.md); MPC performance admission is separate. |
| `VOXSHIFT_RESEARCH_TARGET_MAGNITUDE_REUSE` | 0/1; in nonzero runtime profiles, passes the exact same-operation original-bin magnitude to an explicit helper. Finite stale or mismatched values are outside the contract. |
| `VOXSHIFT_RESEARCH_NATURAL_SOURCE_MAGNITUDE` | 0/1; profile 3 and lifetime round-to-nearest only. Natural valid significant source bins with magnitude in inclusive `[2^-48,2^48]` may bypass the source exp/log roundtrip. This is an approximation; other cases retain the declared exact-helper/original fallback. |
| `VOXSHIFT_RESEARCH_COMPACT_RNE_SPLINE_FACTORS` | Profile3 optional immutable 400-byte factor owner; exact RNE index recurrence with ordinary preparation fallback. Construction stays outside processing; lifetime FP policy and exception-timing limits apply. |
| `VOXSHIFT_RESEARCH_NATURAL_SINGLE_DIVIDE` | Requires Natural source-magnitude mode; regroups eligible target scaling when target magnitude is also in `[2^-48,2^48]`. A declared roundoff approximation; other cases retain the prior expression. |
| `VOXSHIFT_RESEARCH_BOUNDED_NATURAL_EXP` | Profile3/Natural-source mode only; checked shared degree-nine normal-domain exp at the target envelope, with original `std::exp` fallback. No pitch/control exponential is changed. |
| `VOXSHIFT_RESEARCH_CONTROL_RATIO_MEMO` | 0 ordinary; 1 exact repeated-argument `exp2` reuse; 2 exact repeated-clamped-semitone division/`exp2` reuse. Two shared 24-byte owners, explicit reset/stable-FP contract. No held changed input, approximation or added queue. |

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
