# Worker073 optional pitch backend composition

The draft and revision sections below retain their original source/pin scope.
For the current dev29 selector 4, see
[the published composition](#current-published-composition-dev29) and the
[TwoSum backend guide](TWOSUM_PITCH_BACKEND.md).

The original source-only draft changes `plugins/VoxShift/src/VoxShiftRuntimePolicy.h`.
Generic arrays, arithmetic and tracker mechanics remain in DSP Lab. Apply from
`/private/tmp/voxshift-latency-round2` only after checking the preimage hashes in
worker073's `source-manifest.json`. The source policy preimage is
`babbc5b43ddb69deec902a4be06e9763f6138a173084b3ba1f8bf796fb3110b7`.

| Build selector `VOXSHIFT_RESEARCH_PITCH_BACKEND` | Shared backend | Lag update |
| --- | --- | --- |
| 0 or undefined | Original `neon4` | Original eager for profile1, deferred8 for profiles2/3/4 |
| 1 | Appended `neon4TwoSum=2` | **Eager**, pending complete consumer quality |
| 2 | Appended `neon4SoA=3` | Original profile3 **deferred8**, pending complete consumer quality |

Selector1 changes both the residual backend and the current profile3 lag-update
policy from deferred8 to eager because the TwoSum shared qualification is eager
only. It cannot establish a pure arithmetic comparison to the current profile3
candidate. A later TwoSum/deferred8 study needs its own shared support and gates.
Selector2 preserves deferred8. Do not combine TwoSum and SoA through this selector.
On non-AArch64 targets the shared implementation's existing scalar fallback
still needs source-bound qualification; no SIMD or throughput claim follows.

At the original draft checkpoint, the published consumer pin was
`7c6dd6ec93fda02e96fc8dbef047d3fb803bd9cf` (dev20); it supports selector0 only.
Nonzero modes deliberately name both appended shared enums, assert ordinals
0/1/2/3, and need the next matching published shared pin. This draft does not
edit either requirements file or install anything. No new shared feature-version
macro is assumed. Old pins lack the named enum contract and cannot compile a
nonzero mode. Root must repeat this check against the actual new pinned header.

Nonzero modes require profile3, common rolling (`STUDIO_RENDERER=0`,
`GUIDED_STEREO_RENDERER=0`), paired real FFT1 and cached read session1. They permit
power-cache0 or selected Estrin power2; cache-owned geometry, envelope interior
weights, magnitude cache and metadata elision each remain caller-selected0/1.
The intended future combined candidate uses power2/geometry1/interiorweights1/
magnitude1/metadata1/pairedFFT1/session1. These switches are preserved, not set
by the pitch selector. Permission to compile a composition is not qualification.
Prepared float deltas, negative-difference repair, paired-cache view, binary
source product, certified periodic, settled-generation reads, interval-only
capture, fast-math and finite-only assumptions reject until separately qualified.

Both `AdaptiveVoiceTracker::fullRange_` (active adaptive analysis) and
`RealtimeEngine::pitchTracker_` (legacy tracker) already use the same
`runtime_policy::PitchTracker` alias for nonzero runtime profiles. No tracker
caller, envelope, engine, plugin wrapper, build mapping, parameter, native ID,
program, Link mapping or saved state is edited. With selector0, original alias
branches and ARM assertion remain literal copies. The owned source-only reverse
projection returns the exact preimage bytes; this is not compiler preprocessing,
layout/ABI, output equality, quality or timing evidence.

Root validation still required after quiet release: compile the new shared
contract and rejection matrix, compare selector0 compiled macro/dependency/
class/IR/API/layout and complete output against dev20 under production and
alternate contraction, then test selectors1/2 with complete consumer gates.
Retain quiet harmonics/tails, low-note pitch/formant and response failures,
automation/reset/stereo/fallback/stability checks and unchanged thresholds.
Only after quality passes measure complete callback44.1kHz/fixed128 with
headroom, untrimmed tails and the2.902494ms deadline. Keep execution time,
acquisition/model age and transformed response distinct. No admission, default,
quality, physical-delay or CPU change is claimed here.

## Revision002: shared API receipt correction

Worker076 found a real source blocker in original worker073 proposal05de5ca:
its SoA ARM assertion required `compiledBackend()==neon4SoA`. Exact worker072
header29673245 instead reports physical `neon4` on AArch64 for the SoA request.
The original proposal, patch, result and all receipts are retained unchanged;
do not use that original nonzero-mode2 assertion against this shared API.

Revision002 changes only that conditional ARM SoA receipt: require physical
`compiledBackend()==neon4`, `requestedBackend==neon4SoA` and public
`lagStoragePolicy==RollingYinLagStorage::separate`. The mode2 alias still selects
SoA/deferred8. All aliases, guards and ordinary selector0 source stay unchanged.
The exact shared header is
`29673245a53cd6b9dd87a694230f569e0a258388833fb3dd9147afead32c0f94`.
This source review is not compilation, API execution or consumer qualification.

<a id="current-published-composition"></a>

## Historical published composition (dev23)

At this study checkpoint, both requirements selected `14408a8869c6dcfd449c7cda8c153b2607a7a13a`
(`1.2.0.dev23`), which provides all declared modes. The corrected policy tested in this study
has SHA-256 `756eb8c531e316d8d20e4e5bb7763c78567f2d4c39eb8a529cc25d3b5cf0595b`;
the published pitch header remains `29673245a53cd6b9dd87a694230f569e0a258388833fb3dd9147afead32c0f94`.
The original draft and Revision002 above retain their historical scope.

All selectors remain compile-time and default to zero. Mode 1 selects
`neon4TwoSum/eager`, changing both arithmetic and the profile-3 update policy;
mode 2 selects `neon4SoA/deferred8`. The latter keeps ordinary Neumaier arithmetic
and separate high/low lag storage, flushing by eight samples or the original
estimate point with at most seven pending samples. TwoSum/deferred8 is rejected.
On AArch64, SoA requests report physical `compiledBackend()==neon4`,
`requestedBackend==neon4SoA` and `lagStoragePolicy==separate`. Other targets
retain scalar fallbacks and require their own complete-consumer evidence.
See the immutable [shared policy API](https://github.com/freqheads/dsp-lab/blob/14408a8869c6dcfd449c7cda8c153b2607a7a13a/docs/api/neumaier-policies.md).

The finite [final local cohort](ROLLING_LATENCY_ROUND2.md#final-local-composition)
qualifies declared combinations under unchanged preservation gates. It contains
no callback timing or absolute response admission. Engine sizes are observations
of the tested build, not an ABI guarantee. The new envelope helper contracts are
in the [API reference](api/cycle-envelope.md). Native/VST3 controls/state, listening,
physical delay and the inherited response/deadline failures retain separate gates.

## Historical consumer selector 3 proposal: FFT YIN

The source-only [FFT pitch integration](FFT_PITCH_BACKEND.md) appends selector 3
without changing the historical 0/1/2 bodies or default 0. It is a different
shared experimental algorithm, with no Neumaier backend/storage/startup traits.
Common rolling/profile 3 is required; batched Neumaier startup 1 and legacy
negative repair are rejected. The trial uses backend3/startup 0 and retains the
other full26 render definitions. Its diagnostic numerical/work policy is
[frozen explicitly](validation/fft-pitch-trial-policy.json), including the
W-scaled literal repair budget and uncertified-curve opt-in. A matching
immutable shared dev27 API is required before building. No requirement pin,
parameter/state/default choice or compiled/quality/timing admission is changed.

## Current published composition (dev29)

Both current requirements select
`a565afbbbfeeaeebe193451c12f1a19dc6deb69a` (`1.2.0.dev29`). Consumer selector
`VOXSHIFT_RESEARCH_PITCH_BACKEND=4` selects the appended shared
`neon4SoATwoSum=4` request with separate binary64 high/low lag storage,
`RollingYinLagUpdate::deferred8` and
`RollingYinStartupLagUpdate::deferred8`. It reuses the existing TwoSum helper;
the old shared `neon4TwoSum=2` request still requires eager updates.

| Consumer selector | Current shared selection | Schedule |
| --- | --- | --- |
| 0 or undefined | Existing profile-dependent tracker | Existing policy; default unchanged. |
| 1 | `neon4TwoSum=2`, interleaved | Eager; changes the profile-3 update policy. |
| 2 | `neon4SoA=3`, ordinary Neumaier | Deferred8; startup follows the existing startup switch. |
| 3 | Experimental FFT setup owner | Separate algorithm; Neumaier startup 1 is rejected. |
| 4 | `neon4SoATwoSum=4`, separate storage | Explicit deferred8/startup8; consumer startup 0 is rejected. |

Selector 4 requires profile 3, common rolling, paired real FFT 1 and cached
read sessions 1. The public renderer entry rejects Studio/guided selections;
other composition and unsafe-FP guards remain. It adds no control, state field,
filter, history reduction, publication tick or callback-end flush. The active
adaptive tracker and legacy tracker retain the same selected alias. On
qualified AArch64 builds, requested backend 4 reports compiled arithmetic 2
plus separate storage; non-AArch64 uses the established scalar fallback 0.
See the [exact alias, requirements and observations](TWOSUM_PITCH_BACKEND.md).

Shared29 package/component checks, consumer source/guard/lifecycle fixtures and
final Studio native/VST3 compatibility passed their declared local scopes.
The [native synthetic report](../evidence/twosum-pitch/REPORT.md) now records all
60 preflights passing, including 20 quality cases, 12 stereo pitch gates and
20 exact reference bridges; the independent audit covers 137,400 untimed rows.
Five maintained compile tests, the 54-case local vocal preservation cohort
and actual rolling VST3 adapter/host scope also pass. The MPC screen retained
one cold wall/CPU miss after fourteen cases, leaving six untimed and complete
CPU/deadline admission false. Broader response/listening and natural
pitch/formant accuracy remain separate; historical failures stay retained. Ordinary
Studio and pitch selector 0 remain the defaults. The rejected finite/bank FFT
additions from dev28 are absent from this pin; their
[failed trial record](../evidence/render-fft-runs/REPORT.md) and
[original immutable API](https://github.com/freqheads/dsp-lab/blob/6fd999b8fa89183fc27d8815918e4b2e60a3b5ca/docs/RUNTIME_DSP.md)
retain their original scope.
