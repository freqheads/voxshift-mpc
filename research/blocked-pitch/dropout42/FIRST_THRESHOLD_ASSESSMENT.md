# First-threshold42 consumer ablation

This source-only patch adds exactly one setup assignment in
`RealtimeEngine::prepare`, immediately after `adaptive.sampleRate=rate_`:

```cpp
adaptive.yinSelection=VoiceYinSelection::firstThreshold;
```

Patch: `first-threshold42.patch`, SHA-256
`016b0a2a0756acb19c2a227ce440f46ef855c7ee7a2272778fffdfc99e13f8bc`
(681 bytes). The target is `plugins/VoxShift/src/LowLatencyVoiceEngine.h` in an
isolated copy of the exact frozen trace-plan01 SDK source. Baseline SHA-256:
`46bc0ba5c7a9d46fdaaf63d6046179c9fbfaea471509806a8efbfe1f44b2546f`
(103,141 bytes). A text-only single replacement produces expected candidate
SHA-256 `7ebe931af0900527343e12ff1fd24ed3b631a51f3ead0737341c13e1e7e0b92e`
(103,210 bytes); no live header was modified or candidate built.

The frozen `AdaptiveVoiceTracker.h:59` defaults to
`earliestNearGlobalMinimum`. Its `selectFullCurve()` at lines 329–376 first
copies the backend's complete first-threshold result, then the explicit
firstThreshold branch returns that result. The default instead searches the
full curve and selects the earliest trough within 0.01 CMNDF of the global
minimum and meeting the existing 0.90 confidence policy. This ablation changes
which estimate feeds the established confirmation logic. A raw first-threshold
candidate can have confidence above roughly 0.85 from CMNDF threshold 0.15;
the adaptive confirmation path still requires 0.90 and two stable estimates.
A first candidate below 0.90 can therefore withhold confirmation even if a
later trough would qualify under the default full-curve policy.

The one-line assignment preserves the 32 frozen flags, 65–1000 Hz search,
one-low-note-period floor, W704 at 44.1 kHz, 0.90 confirmation cutoff,
two-estimate stability, crossing precedence, render threshold, gain time,
reset behavior and all other settings. It adds no hysteresis.

Known retained limits matter to interpretation. The frozen tracker settings
document phase-dependent false early troughs when a window is shorter than a
low-note period; the existing W704 floor remains. The maintained
`docs/ROLLING100_CROSSING_CONFLICT.md` records a separate crossing-precedence
failure at 65/110 Hz, and a weak-fundamental counterexample with 5,517 wrong
selected frames surviving that separate correction. Those historical results
are not tests of this new first-threshold ablation. The patch needs its own
complete diagnostic qualification; no listening, hardware, causal repair or
shipping acceptance follows from this source assessment.

Only this patch and assessment were created. No phase, build, rendering,
experiment, device query, installation or restart occurred.
