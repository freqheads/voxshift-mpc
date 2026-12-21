# C007: neighbor-finalized local support

C007 is a distinct **compile-only, unqualified own-source experiment**. It has
not been loaded, processed audio, read a private input, or accessed a reference
plugin. A coverage argument and successful compilation are not sonic evidence.

The source is `comparison/native_templates/Parameter100AdaptiveEngine.h`; the
derivation/build adapter is `comparison/parameter100_support.py`. The generated
project is `/private/tmp/voxshift-p100-models/C007/project`. C006-r2, its shared
generator and template remain unchanged. The current entry point and legacy
engine are byte-identical to C006-r2, preserving eleven parameters, seven
presets, meters, state restore, Drive/Mix/Output/Bypass and the normal plugin ABI.

## Support rule and future information

The independent analysis/synthesis clocks, input history and fixed source
cursor `t=n-D` are inherited from C006. For source-period snapshot T, birth
ratios P/F and consecutive accepted same-generation synthesis centers s:

```
base_k = max(T_k/F_k, T_k/P_k)
S_k = max(base_k, s_k-s_(k-1), s_(k+1)-s_k)
q_k(t) = a_k + F_k*(t-s_k)
```

This version uses symmetric local support. At birth it records `max(base,
previous gap)` but marks the grain **pending**. Only the next accepted center
can finalize its support; pending grains never contribute audio. Finalized
support is immutable. Before finalizing, the implementation checks that output
has not passed the possible left edge; a late update is counted and rejected.
Support-bound failures are separately counted and rejected. Pending grains
are retained through the maximum possible support, rather than pruned by the
smaller provisional support. A new voiced generation cannot finalize an old
generation's pending grain.

For adjacent completed centers separated by g, both supports are at least g.
On the interval between them, increasing Hann support cannot decrease either
weight, and the two Hann weights at support exactly g sum to one. Thus the
completed pair contributes at least one throughout that interval. This handles
agent005's fast-endpoint/slow-interior counterexample. Birth-only `max(T/F,T/P)`
does not have that guarantee and is not the implemented final policy.

At a generation edge the completed-pair premise may fail. The common weight
floor, generation and read checks still determine whether the grain path is
qualified. Aligned original STFT fallback remains observable; finite fallback
output is not credited as successful grain coverage. No startup audio is added.

## Conditional delay, history and capacity proof

Declared engineering domain: sample rate 8--192 kHz, accepted tracker frequency
65--1000 Hz, independent P/F in [.5,2], Transpose and Link off. Other modes,
Link, out-of-domain effective ratios, unvoiced/acquisition intervals and invalid
rates use the inherited counted fallback. This is not full-control TD-PSOLA
qualification. Tracker accuracy remains untested.

Let `Tmax=sr/65`, maximum anchor age `A=Tmax+1` and conservative maximum
synthesis gap/support `G=2*Tmax+1`. The extra sample covers discrete crossing
confirmation and small numerical endpoint error. Each base support is <=2Tmax;
neighbor gaps are <=G for the declared bounded phase clock. An unexpectedly
larger support/gap is rejected rather than silently clipped or extrapolated.

```
D = max(2048, ceil(4096*sr/48000))
D >= 2*G + 1 + 4
Emax = max(|F-1|*S) <= G
H >= ceil(D + A + Emax + 4) + 1
```

The doubled fixed delay intentionally pays for a future center plus the full
possible left support before output, including one scheduling sample and four
guard samples. At 48 kHz D=4096 samples (85.33 ms); at 192 kHz D=16384. The
largest tabulated H requirement is 25,253 samples, inside the inherited 32,768
ring. Every actual Catmull-Rom four-point stencil is still checked independently
against available absolute history. Dry is delayed by D and original STFT wet
by D-2048. Tail remains the SDK's unknown declaration, including the DC blocker.

The 1024-grain queue exceeds the conservative retained-center bound (maximum
579 in the checked rate table); no needed grain is deliberately evicted.
512 analysis epochs are more than needed for selecting the latest confirmed
anchor: 18 suffice under the declared analysis-gap/anchor-age bounds. The
implementation does not promise epoch storage for the entire history ring.
Crossing counts, actual occupancy, anchor ages and stencil counters still need
native confirmation. The analytic inequalities also hold between tabulated
rates: the delay coefficient exceeds `4/65` seconds with ample margin across
the entire declared rate domain.

## What was checked

`agent007_geometry.py` tested synthetic numbers only: 93,600 neighbor-pair
positions, 60,750 stencil configurations, the agent005 transition counterexample
at five rates, and delay/history/capacity bounds. Minimum sampled pair weight
was 0.9999999999999998; the smallest tested history margin was 7518 samples.
The ordinary SDK native compile succeeded without warnings in the retained
build log. The current complete derivation and source/compiler/framework
identities are in `agent007-build.json` and the generated model provenance.

Neither the geometry script nor the compile executes the C++ engine, so these
results do not validate its runtime counters, arithmetic or sound. No native,
reference, listening or hardware pass is claimed.

## Prospective native checks, requiring coordinator authorization

1. Query v2 observation size/version from a fresh suspended live instance using
   the shared native host callback. Verify eleven controls, prepared delay,
   preset/meter/state bindings and complete reset. Compare an ordinary own-build
   with the observation build on the same audio before trusting counters.
2. Silence and reset/rate-change cases: retained raw output, no added startup,
   stale state, invalid reads, finalization failures or source-clock skips.
3. Short steady probes at 65/125/250/500/1000 Hz and the five-by-five independent
   Pitch/Formant grid. Preserve actual ratio/analysis alternatives, envelope,
   absolute levels, off-grid/high-band energy and raw/fixed timing. Confirm
   nonzero qualified grain contribution and explain all fallback, including
   startup and end-of-voicing pending grains.
4. Engineering clock-injection fixtures for the exact agent005 counterexample,
   abrupt/ramped frequency and control transitions. A separately attested
   injection build must show no late finalization, support mutation after its
   first possible use, missing qualified coverage, stale reads or eviction.
   This does not replace normal-tracker audio qualification.
5. Content-coded bursts, voiced/unvoiced gaps, return to unity and asymmetric
   stereo. Check fixed cursor/content duration, generation boundaries, fallback
   alignment, reset/reacquisition and discontinuities separately.
6. Repeated ring wraps at 8/44.1/48/96/192 kHz and blocks 1/32/127/128/511 with
   explicitly scheduled events. Record minimum denominator, actual supports,
   largest gap, earliest finalization lead and all path/failure counters.
7. Compare real processing time, allocations/memory, retained/active grains,
   alias products, DC/peak/headroom and representative listening against C006
   and baseline. Only root-selected finalists proceed to the full framework,
   frozen heldout protocol and listening stage.

There is no antialias filter: Catmull-Rom interpolation, windowing and overlap
normalization alone cannot establish quality at F>1. Unvoiced content uses the
original STFT and switching quality is unqualified. Local constant-state
nonzero overlap has a conservative nine-grain bound, but actual CPU may be
**higher**: the doubled delay retains more future centers for the current
linear queue scan, and both trackers plus the STFT continue to run. This is a
support/coloration alternative, not a demonstrated CPU improvement. Fixed
latency and grain-snapshotted response can audibly slow automation.

No installation, merge, commit, push, runtime mutation, reference inspection or
historical artifact deletion was performed.
