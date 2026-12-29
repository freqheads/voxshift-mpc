# Short-gap pitch-smoother re-entry candidate

This is an uncompiled, unexecuted source candidate. It addresses a specific
state discontinuity hypothesis, not demonstrated audible interruptions.

The installed engine clears `pitchInitialized_` both when an updated estimate
loses voicing and on every closed render-gate sample. Its next voiced estimate
therefore assigns `hz_` directly when first-estimate initialization is enabled.
The ordinary initialized branch instead uses the existing 2 ms pitch smoother.
Keeping that initialization state briefly could avoid a re-entry snap. It can
also leave a temporary pitch glide after a true note change, so signal quality
and intended new-note behavior remain to be tested.

`RealtimeSettings::pitchSmootherReentryMaxGapMs` is setup only, in milliseconds,
finite and within `[0,5]`. Zero preserves the literal old clear expressions.
Positive values require adaptive analysis, a positive confirmed render gate,
first-estimate initialization and model invalidation on unvoiced analysis.
Unsupported settings are rejected by `prepare()` before copying the settings.
Only the isolated Renderer copy opts in at 5 ms; production files are unchanged.

The engine prepares `max(1,ceil(rate*milliseconds*.001))` once. A saturating
counter records each closed-route source sample, including samples without a
new detector publication. A separate arm bit becomes true only after a prior
eligible, initialized sample. Thus a cold voiced estimate below the render
gate cannot arm retention. Reset clears the counter, arm bit and initialization
as before. Re-entry resets the counter; an expired gap disarms retention.

If `k` samples were closed, the earliest next eligible sample lies `k+1`
source-sample intervals after the prior eligible sample. Retention therefore
requires `k+1 < ceil(rate*milliseconds*.001)`. This is a conservative one-sample
guard: at 44.1 kHz a retained return can be 220 intervals (4.989 ms), and at
48 kHz 239 intervals (4.979 ms); a return at or beyond 5 ms reinitializes. These
are source-clock intervals, not wall-clock pauses or host transport time.

Only `pitchInitialized_` and its bounded bookkeeping survive a short gap.
Detector evidence, confirmation, gate decisions, cycle/canonical invalidation,
the 1 ms correction-release law, model gain, capture flags and phase laws are
unchanged. The existing adaptive publication clock and 2 ms coefficient are
unchanged; elapsed time is not rebased to obtain a favorable smoother result.

Existing contracts requiring preservation include:

- `tests/realtime_voicing_release_probe.cpp`: immediate initialization clear
  with ordinary settings, retained release tables, the sample-wise release
  oracle, long-silence new-note initialization and reset.
- `tests/realtime_settings_probe.cpp`: setup validation/copying, default
  behavior, first-estimate initialization and ordinary re-acquisition.
- `tests/rolling110_gate_probe.cpp`: confirmed current evidence at or above
  the gate, no capture or retune while closed, current-sample dry fallback,
  exact release endpoint and guided-lane routing.

`short_gap46_probe.cpp` adds small friend-based state controls for both clear
sites, cold below-gate input, the strict short/expired boundary, counter
saturation, reset, default zero and unsupported settings. Its injected current
guidance overrides `sourceHz`; it therefore cannot establish a natural pitch
smoother trajectory or audio quality. The existing pipeline's exact SDK/null
guards and two-vocal/synthetic comparison are separate prospective checks.

No test, build, render, device action or production promotion has occurred for
this candidate. Its patch and two candidate headers are the complete source
change; no tracker, filter, gain, confidence or gate threshold is changed.
