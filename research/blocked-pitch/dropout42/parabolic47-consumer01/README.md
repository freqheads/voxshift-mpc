# Parabolic47 synchronous selector prototype

Source-only preparation for an explicit VoxShift selector experiment. No
compiler, component run, renderer, SDK host, package, pin change or device action
is authorized by this directory. Execution remains blocked pending root review
of an exact fresh component plan. The final helper header and actual affected
FTZ/DAZ/rounding qualification receipt are now bound for root-approved bounded
local component diagnostics. Exact closed-form witness-note provenance is
also bound. No consumer compile or run has occurred here.

The intended isolated overlay contains only `src/AdaptiveVoiceTracker.h` and
`src/LowLatencyVoiceEngine.h`. The first appends
`VoiceYinSelection::earliestNearRefinedGlobalMinimum` while keeping
the existing default and old selector branches literal. The second explicitly
opts the experimental synchronous renderer into that enum. Production source,
settings, metadata and pins remain unchanged. Hybrid continues rejecting the
new enum; it must not silently run the old ranker for the new mode.

The old finite integer-lag scan and `yinGlobalMinimum` retain their meaning.
The new mode ranks all existing endpoint-aware troughs that pass the original
integer confidence subtraction and threshold. It finds the minimum ranking
score among that eligible set, then selects the earliest trough within the
existing absolute `.01` gap and counts every alternative. Published confidence
remains `clamp(1. - b, 0., 1.)`; selected-period interpolation remains the old
expression. Raw backend results, curves, clocks, window, history and cadence
are inputs to this consumer policy and are unchanged.

All new generic fitting arithmetic comes from DSP Lab's experimental helper;
there is no copied polynomial implementation in the consumer. Finite negative
centers retain their raw score explicitly. Invalid/refused fits retain the raw
score. Endpoint policy is also explicit: calculate `period = lag + fit.offset`
for ranking only, and use raw `b` whenever the existing 65..1000-Hz period clamp
would change that same period. Compare the clamped and unclamped period
directly, with no epsilon or subtraction-based coordinate reconstruction.

The final local provider for the bounded component proposal is
`/private/tmp/voxshift-parabolic47-dsp-lab/src/dsp_lab/include/dsp_lab/runtime_parabolic_minimum.hpp`,
SHA-256 `ee4947406d4df89cc49e79071927c1af03705501188c78ceaf8e9085f70f20d8`.
It is one unpublished additive header over the published58 shared base, with
the old 64 headers unchanged. A future dependency closure is those exact 64
headers **plus** this exact final new header; it is not a 64-only build. No
consumer pin is upgraded. Include
`<dsp_lab/runtime_parabolic_minimum.hpp>` and call
`dsp_lab::runtime::experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5)`.
The consumer uses `refined()`, `value` and `offset`; an offset is qualified only
when `refined()` is true. All other results use raw `b`. The provider owns the
polynomial and numeric refusal statuses, while VoxShift owns eligibility,
ranking gap, physical period bounds and published confidence.

Independent source review found no blocker and confirmed exact patch
reconstruction, default/old-branch text preservation and the new policy's
control flow. This is static source evidence. Compiler context can still
change floating-point behavior, so compiled default equality and the complete
actual-backend component cohort remain future checks.

A separate `yinRefinedGlobalMinimum` starts as NaN and is reset at every
resolver entry. It records the active eligible ranking minimum, which can
include raw fallbacks. `yinNearMinimumTroughs` describes the active policy's
admitted set and can change the ambiguity diagnostic by intent. It is not a
preserved old raw-band count. Lower-fundamental uncertainty remains exposed.

The local result getter exposes the new diagnostic automatically. Existing
renderer observations, guidance packets and the frozen 91-column probe do not.
Accepted external guidance can differ from lane-local evidence, so a later
observer must name the source and distinguish raw, full-range selection,
confirmation and audible render eligibility. Compare established fields
individually; the extra C++ field changes layout and padding.

For source-only policy checks, defining the existing
`VOXSHIFT_REALTIME_TEST_ACCESS` guard permits the friend
`vox::AdaptiveVoiceTrackerTestAccess`. It can call private
`refinedTroughRankingScore(lag,a,b,c)` and the new-only
`selectRefinedFullCurve(first,last,curveAtLag)` template. The getter executes
synchronously and is never stored. Before calling the latter directly, the
friend must set the instance settings, copy the intended raw result into
`result_.fullRangeSelection`, clear voice/frequency/period/confidence and
lag/trough counts, and reset the new minimum to NaN, matching outer resolver
entry. This direct unit path does not test or replace the outer raw finite
scan: that remains part of the separate actual-backend cohort. Artificial
curves are policy contracts and must not be reported as tracker/voice evidence.

`PROSPECTIVE_CASES.json` retains the complete original 90-case finite cohort and
adds bounded ranking/fallback cases plus two closed-form harmonic witnesses.
Those witnesses describe stationary-mean ranking geometry, not actual 096
curves or a demonstrated vocal fix. No octave certainty, quality acceptance,
CPU improvement or callback-budget result follows from this preparation.

The exact retained mathematical provenance is
`../parabolic-ranking47/MATH_ASSESSMENT.md`
(SHA-256 `04d0ff155461ec17beae1e0f4d53ad62746c9042f1b36e1b739298343aea5611`),
`analytic_cmndf47.py`
(`3142a12a1f947822d7b88ec5b4a54a0d3f2c77af44e76955813115e18f41a2f0`)
and `analytic-result.json`
(`4309554ef2d54496665bbd42cfc1c3fb44a890aaa63776a464f71af89240d91a`)
in that same directory. Cases `full220-equal20` and `analysis800-equal5`
identify the two requested witnesses. These files were hashed/read, not run.
The illustration uses floor lower search bounds (44/22); the consumer retains
its backend's ceil bounds (45/23). Some additional analytic limit cases record
negative fitted minima; the consumer's helper refuses those fits. Consequently
the analytic result is mathematical provenance, not a drop-in consumer oracle.
Prior document hashes and unchanged source identities are retained in
`BINDING_HISTORY.json`.

Provider numerical admission is backed by
`evidence/blocked-pitch/dropout42/parabolic47-provider04/result.json`
(SHA-256 `ba36da4c0e037088cdaa8178826312b75d20f42f41556c17f64226b59fd03786`),
whose schema/status, zero return code and final header identity were parsed and
verified read-only. Root approved this affected gate for bounded component
diagnostics. Full provider suite/package work is still pending; there is no
published pin or complete-suite claim here. The declared revision uses
integer-bit domain checks and raw fallbacks for nonzero subnormals and
unsupported magnitudes before arithmetic. Initial953 provider failures and
all earlier document identities remain in the retained revision history; no
consumer compiled against that superseded header.
