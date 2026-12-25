# Render FFT trials: quality passed, callback deadline failed

Neither optional render-plan candidate qualifies for the default. Both kept the
full26 rolling tracker, deferred8/startup8, the original analysis filters,
histories, cadence, controls and audible bandwidth. Each passed all 60 fresh
native and all 60 MPC preflights, including 20 quality cases,12 independent stereo
pitch gates and 20 exact original17 reference bridges.

The target was 44.1 kHz/128 frames: 2.902494331 ms per complete callback. All cold,
warmup and measured callbacks remained in the six alternating pairs per case.

| Separate candidate | Timed cases | Candidate wall/CPU miss callbacks | Worst wall / CPU | Untimed cases |
| --- | ---: | ---: | ---: | ---: |
| Checked finite arithmetic | 2 | 3 | 5.260030 / 5.212666 ms | 18 |
| Per-size prepared-plan bank | 2 | 7 | 5.690842 / 5.640542 ms | 18 |

Both stopped after finishing six pairs of `rich-110.5-p+12`, exactly as the
prospective rule required. The preceding 220Hz pitch-down case had zero candidate
misses. No favorable rerun, omitted callback, fitted gain/alignment, normalization,
threshold change or shortened cohort was used. The full CPU-admission validator
refused both stopped cohorts. Execution time is distinct from added audio delay;
these numbers are standalone SDK callback measurements, not installed-app
monitoring latency.

The finite misses were pair 1/callback 11 (5.114776 ms, core 0→0), pair 1/callback 12
(4.811729 ms, core 0→6), and pair 3/callback 11 (5.260030 ms, core 0→0). The bank's seven
misses were pair 3/callbacks 11–17, all core 0→0. Indices are zero-based and every
miss was in warmup. CPU endpoints describe observations and do not prove a
scheduler, frequency or code-cache cause.

Independent audits verified 54,960 timed and 137,400 preflight rows per candidate,
all retained statistics, output/control identities and the 18-case untimed lists.
See the [finite audit](finite-only/reviews/finite-device-audit28.md),
[bank audit](plan-bank-only/reviews/bank-device-audit28.md) and their complete
scalar miss CSVs. Compact quality/OWN/clock records and exact-hash indexes point
to the retained local raw metadata. Generated audio was disposable and remains
outside Git. The device's exact owned temporary files were removed; no plugin
install, MPC restart, governor, priority or affinity change occurred.

Shared dev28 also failed its Linux default-contraction strict sample-bit tests
for both helpers. Contraction-off controls passed; the exact generated instruction
cause remains unproven. Passing local macOS component/package checks do not erase
that separate CI failure. Source and evidence remain pinned to
`6fd999b8fa89183fc27d8815918e4b2e60a3b5ca`. The additions are rejected for the next
candidate package, with their immutable source/history retained.

The existing Studio regression checks passed separately: 81 native27/native28
cases compared 28,277,424 complete bytes exactly; six actual VST3 host methods
passed, including 81 native/export cases, state and Link feedback. Default-layout
and existing full output streams also matched. Compiling the three optional
Studio profile numbers did not independently exercise every formant-only branch.
No listening, natural54, physical-delay, universal C++ ABI or default-promotion
claim follows from these tests.

[Reproduction/source](../../research/render-fft-runs/README.md) ·
[Source reconstruction](../../research/render-fft-runs/tested-source/reconstruction.json) ·
[Compact outcomes](summary.json)
