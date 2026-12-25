# Optional deferred SoA TwoSum pitch backend

`VOXSHIFT_RESEARCH_PITCH_BACKEND=4` is an explicit common-rolling research
selection. Both requirements files pin DSP Lab
`a565afbbbfeeaeebe193451c12f1a19dc6deb69a` (`1.2.0.dev29`). It combines the
existing shared TwoSum pair helper with separate lag storage and both deferred
schedules. Ordinary Studio and pitch selector 0 remain the defaults; selectors
0–3 retain their established policies. Native and MPC synthetic preflights and the local vocal preservation cohort
pass. The MPC callback screen retained one cold deadline miss and six untimed
cases, so the candidate remains unpromoted.

## Alias and compile requirements

[`VoxShiftRuntimePolicy.h`](../plugins/VoxShift/src/VoxShiftRuntimePolicy.h)
selects this shared type:

```cpp
using PitchTracker = dsp_lab::runtime::NeumaierRollingYin<
    dsp_lab::runtime::RollingYinBackend::neon4SoATwoSum,
    dsp_lab::runtime::RollingYinLagUpdate::deferred8,
    dsp_lab::runtime::RollingYinStartupLagUpdate::deferred8>;
```

The active `AdaptiveVoiceTracker::fullRange_` and legacy
`RealtimeEngine::pitchTracker_` retain this same alias for the selected runtime
profile. The consumer adds no copied arithmetic implementation or tracker API.

| Compile definition | Requirement for selector 4 |
| --- | --- |
| `VOXSHIFT_STUDIO_RENDERER` / `VOXSHIFT_GUIDED_STEREO_RENDERER` | Both `0`: common rolling only. |
| `VOXSHIFT_RUNTIME_PROFILE` | `3`, the double-FMA cache profile. |
| `VOXSHIFT_RESEARCH_PAIRED_REAL_FFT` | `1`. |
| `VOXSHIFT_RESEARCH_CACHED_READ_SESSION` | `1`. |
| `VOXSHIFT_RESEARCH_BATCHED_PITCH_STARTUP` | `1`; selector 4/startup 0 rejects. |
| `VOXSHIFT_RESEARCH_POWER_CACHE_EVALUATION` | Existing ordinary `0` or Estrin `2`. |
| Cache-owned geometry, envelope interior weights, envelope magnitude cache, metadata elision | Existing caller-selected `0`/`1`; selector 4 does not set them. |

Prepared float deltas, negative-difference repair, paired-cache evaluation,
binary source product, certified periodic reads, settled-generation reads and
interval-only capture must remain disabled under the existing research-pitch
guards. Fast-math and finite-only assumptions reject. Preserve production
compiler, contraction and denormal settings when comparing builds; do not use
new flags to force equality.

[`VoxShiftRenderer.h`](../plugins/VoxShift/src/VoxShiftRenderer.h) rejects
selector 4 with Studio or guided rolling before the renderer include split.
RuntimePolicy separately checks the profile, schedules, shared enum contract
and composition. The final guardfix01 receipts below bind that public entry;
the earlier one-header receipt is historical. These definitions are compile
choices, with no runtime switch, preset field or parameter. The ordinary
default remains `VOXSHIFT_RESEARCH_PITCH_BACKEND=0` and eager startup 0 unless
an explicit research build selects otherwise.

Consumer selector numbers and shared backend numbers are different contracts:
consumer selector 2 requests shared ordinary-SoA backend 3; consumer selector 4
requests shared SoA/TwoSum backend 4. The old shared `neon4TwoSum=2` request
still requires eager updates. The new shared composition appends ordinal 4;
it does not loosen that old restriction or change shared scalar/eager/eager
defaults or template arity.

## Arithmetic, state and units

Qualified AArch64 builds report `requestedBackend=neon4SoATwoSum` (4),
`compiledBackend()=neon4TwoSum` (2), `lagStoragePolicy=separate`, both update
policies `deferred8`, and `maximumPendingSamples=7`. Compiled backend describes
paired arithmetic, not storage or dynamic execution at every lag. Other
targets retain requested backend 4 and separate storage while reporting scalar
compiled backend 0 and using the original scalar Neumaier fallback; those
targets need their own complete-consumer qualification.

The shared implementation reuses its existing binary64 TwoSum residual only
for paired lag updates. Scalar seam/frontier lanes, current const-query replay,
energy and normalization remain ordinary Neumaier. Separately rounded squares,
chronological newest-add/count increment, oldest-remove/count decrement and
per-frame exact zero clearing remain in order. The low component is not
renormalized. No sample/history precision, filter, threshold, interpolation,
pitch-family policy, capture/model refresh, publication cadence or output
control changes accompany selector 4. Profile 3 retains its declared certified
float raw history and float-stored sinc tables with existing mixed arithmetic;
tracker high/low, energy, model and phase precision remain as declared.

Before readiness, startup batches only observed pairs; it may retain up to
seven updates and flushes at eight or before the original first estimate.
The steady deferred schedule remains unchanged. Rate/frequency units are Hz;
windows, lags, cadence and evidence clocks count input samples. At 44.1 kHz the
canonical adaptive tracker still searches 65–1,000 Hz with 704 comparison
samples, a 29-sample estimate cadence, maximum lag 678 and interpolation lag
679. Readiness still requires `windowSamples + maximumLag + 1` accepted
samples. The analysis-only 80 Hz high-pass/10 kHz low-pass and confirmed 110 Hz
rendering gate remain; unsupported rendering uses the existing current-sample
full-band fallback. None of these values is a host buffer or added output
delay.

Preparation allocates outside processing. Reset retains prepared storage and
clears histories/pending work; invalid-input handling, transactional shared
preparation and move rules remain. Serialize lifecycle, processing and queries
and keep the large owner outside the callback stack. Current const queries
replay pending work locally without changing owner state; explicit materialized
flushes do not add samples or publish estimates. No callback-end flush, new
queue, allocation, host control, native ID, Link mapping, saved state or private
observer field is added. See the shared
[policy](https://github.com/freqheads/dsp-lab/blob/a565afbbbfeeaeebe193451c12f1a19dc6deb69a/docs/api/neumaier-policies.md),
[startup](https://github.com/freqheads/dsp-lab/blob/a565afbbbfeeaeebe193451c12f1a19dc6deb69a/docs/api/neumaier-startup.md)
and [rolling API contracts](https://github.com/freqheads/dsp-lab/blob/a565afbbbfeeaeebe193451c12f1a19dc6deb69a/docs/api/rolling-pitch.md).

Use the qualified stable round-to-nearest environment with masked FP traps,
without fast-math or unsafe reassociation. Native FZ-off/FZ-on are separate
bounded qualification scopes. The tracker does not check/change rounding,
trap masks or denormal mode. Deferred work can change exception timing within
push, flush and local replay; no arbitrary-mode, trap, errno or universal
bit-equality contract follows from an arithmetic receipt.

## Validation scope

The following completed checks are source-bound evidence, retained in the
[study archive](../evidence/twosum-pitch/REPORT.md) with its
[source snapshot](../research/twosum-pitch/README.md). They do not qualify the
new renderer's complete sound or target callback budget.

| Evidence | Completed scope |
| --- | --- |
| Shared29 [validation receipt](https://github.com/freqheads/dsp-lab/blob/a565afbbbfeeaeebe193451c12f1a19dc6deb69a/docs/validation/neumaier-soa-twosum29-validation.json) | AppleClang 21 arm64, production-default and contraction-off, masked RNE/FZ0/FZ1. Pending0–7, high/low/count, const-query/materialization, startup/seams/quiet/lifecycle/allocation and old-policy preservation; 233 Python tests with three optional external skips, 65 CTest passes, 77 native example invocations, fresh package/install checks. |
| Final [consumer29 correctness closure](../evidence/twosum-pitch/compatibility/consumer-closure.json) | Eight preprocessing and eight layout comparisons; six complete rolling streams and six Studio compiled-profile streams exact against their bound reference; 14 guard cases (two valid, 12 rejected), actual selected-member processing, lifecycle/allocation checks and positive controls. This is native C++ fixture evidence. |
| Actual selected tracker/layout witness | Apple arm64 selector 4 reports requested4/compiled2/separate/deferred8/startup8 with maximum pending 7. Its actual tracker is 328 bytes/alignment 8, equal to selector 2's ordinary SoA tracker; the tested `RealtimeEngine` is 3,012,384 bytes/alignment 8 for both. These are compiler/ABI/composition observations, not a portable layout guarantee or per-lag instruction counter. |
| Final [Studio guardfix01 native/VST3 compatibility](../evidence/twosum-pitch/compatibility/studio-receipt.json) | Fresh native and VST3 builds, adapter CTest, six actual host methods/81 static cases, native27→native29 exact output and accepted control readbacks for 81 cases at 44.1/48/96 kHz and blocks37/128/511, matching public C exports and parameter dump. This is Studio preservation; its declared 2,048-sample shifted-path latency remains. |
| [Native synthetic preflights](../evidence/twosum-pitch/native/summary.json) and [independent audit](../evidence/twosum-pitch/native-review/native-audit.json) | All 60 preflights pass: 20 unchanged unfitted numerical/spectral/quiet-HF/applicable-harmonic cases, 12 stereo pitch gates, calibration controls and 20 exact old17→fresh29 reference bridges. The audit verifies 137,400 untimed callback rows and complete output/control/FP identities. Maximum observed absolute synthetic pitch error is 0.242365 cents; candidate/reference output is byte-identical in 8/20 cases, descriptively. No timing occurred. |
| [Local vocal preservation](../evidence/twosum-pitch/vocal-preservation-summary.json) | Six development clips × nine controls: all 54 full-startup/body/tail/alignment numerical and spectral cases pass. Own replays are exact; 6/54 reference/candidate outputs are byte-identical, descriptively. Private inputs and per-case evidence stay local, generated audio was removed. This is preservation, not natural pitch/formant ground truth or listening. |
| [Current rolling VST3 format](../evidence/twosum-pitch/compatibility/rolling-vst3-receipt.json) | Actual full27 selector4/startup1 composition built with unchanged desktop flags. Full adapter suite passes 200 exact audio cohorts, 8,624 linked gestures and 8,192 exact callbacks; six actual-host methods pass with zero skips/errors/failures and 35 exact full native/export/mono comparisons. Queue0, state/program/Link/editor lifecycle and strict signature checks pass. The historical five-method helper return remains false and unaccepted; a distinct six-method wrapper validates the executed scope. |
| [MPC witness and callback screen](../evidence/twosum-pitch/REPORT.md) | Actual selected-member/layout/zero-allocation witness and all 60 hardware preflights pass. Fourteen six-pair cases complete, retaining one cold 3.921559 ms wall / 3.914750 ms CPU miss against 2.902494 ms; six cases remain untimed. Independent audit verifies 384,720 timed rows, 137,400 preflight rows and 7,535 reported statistics/gates. All complete-cohort admission flags remain false. |
| [Maintained compile tests](../evidence/twosum-pitch/compatibility/maintained-test-result.json) | Five tests pass, covering selector-4 supported traits and invalid public-renderer combinations, retained aliases and the separate FFT owner/guards. This is compile-contract evidence. |

The archived compatibility receipts bind final RuntimePolicy SHA256
`c0e8726ea41e154b5ed1af83ecef7b51ab0895746be41f34a387e8d4afac738f`
and Renderer SHA256
`3f10a782c0d01f7a95fe3f3982601e72a858d7f3192b5fb9ad2672400597306a`;
the installed Neumaier header SHA256 is
`2441ee734764c91404fcaf3100ee61dd1a41e434864dd92a015908914ded48b8`.
The short exact selector2/selector4 witness and 8/20 byte-identical native cases
are descriptive, not universal equality claims. The separate native
preflights establish only their declared synthetic output/quiet-band/pitch
scope; they do not establish natural pitch/formant accuracy, broad automation
or state behavior, response or listening. Studio compiled-profile streams do
not independently qualify optional formant-only branches.

The MPC callback screen failed its unchanged cold-inclusive gate and the
admission validator refused it. Thirteen of fourteen cases pass all absolute
cohorts and ten pass all comparative cohorts; neither admits six untimed cases.
All seven candidate/reference wall-or-CPU miss rows and their neighbors remain
in the [audit](../evidence/twosum-pitch/device-review/device-audit.json).
The coordinated window required device exclusivity only; other Mac jobs could
continue. All input was buffered before the MPC callback loop and serialization
followed it. No quiet-Mac, cross-window speedup or outlier-cause claim follows.
Broader response, natural pitch/formant accuracy, listening and physical
monitoring delay remain separate. Keep prior failures. Timing must cover complete
cold and steady callbacks at 44.1 kHz/fixed128 against `128/44100 = 2.902494… ms`,
with headroom, untrimmed tails and misses. Average/kernel cost, zero queued
samples, acquisition/model age and transformed response are distinct measures.
No default, installation or reduced-delay admission follows from these checks.

The later [core-0 stage diagnostic](../research/cold-stage-profiling/stage29/REPORT.md)
uses fresh plain and instrumented builds, two fixed synthetic prefixes and
128 callbacks per prefix. All four native and all four MPC children exit
successfully, with exact audio equality between each plain/instrumented pair,
complete timing records and successful cleanup. Every MPC callback starts and
ends on core 0. The plain runs reach 4.210019 ms for the 800 Hz downshift and
5.809849 ms for the 110.5 Hz upshift, exceeding the 2.902494 ms callback period.
Pitch analysis is the largest measured child stage in the 800 Hz case;
cycle reconstruction also contributes substantially in the lower-note case.
These inclusive stages overlap and include instrumentation overhead. Core
affinity, prefix length and cache conditions differ from the earlier unpinned
screen, so this diagnostic locates work to investigate and does not replace
that failed screen or establish a production speedup.

## Historical policies and method references

The dev28 checked-finite FFT and per-size prepared-plan-bank APIs were removed
after their failed qualification. Preserve the
[rejected trial record](../evidence/render-fft-runs/REPORT.md) and original
[`6fd999b8fa89183fc27d8815918e4b2e60a3b5ca` source/API](https://github.com/freqheads/dsp-lab/blob/6fd999b8fa89183fc27d8815918e4b2e60a3b5ca/docs/RUNTIME_DSP.md).
Their historical docs, preflights and retained failures do not describe current
API availability. The [earlier backend study](ROLLING100_PITCH_BACKENDS073.md)
likewise keeps its dev20/dev23 checkpoints and separate selector-3 FFT trial.

The maintained shared guide cites A. Neumaier, ZAMM 54 (1974), 39–51,
[DOI:10.1002/zamm.19740540106](https://doi.org/10.1002/zamm.19740540106), for
the original magnitude-selected compensation; and T. Ogita, S. M. Rump and
S. Oishi, *Accurate Sum and Dot Product*, SIAM J. Sci. Comput. 26(6) (2005),
1955–1988, [DOI:10.1137/030601818](https://doi.org/10.1137/030601818), for the
standard TwoSum transform and its references. These explain arithmetic under
their assumptions; they do not establish this consumer's sound, FP-environment
generality or CPU/latency result. Reusable mechanisms stay in DSP Lab;
VoxShift's sound-specific policy and acceptance remain local.
