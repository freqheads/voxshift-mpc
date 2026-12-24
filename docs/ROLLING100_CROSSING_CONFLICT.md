# Stable YIN and conflicting crossing evidence

An opt-in precedence policy repairs a reproduced low-note tracking failure.
It does not qualify the rolling renderer for production or guarantee an octave,
instantaneous pitch or a sub-5 ms transformed response. Studio remains default.

## Verified cause

The unchanged source-origin R4 profile from study058 receives a randomly timed
harmonic-amplitude tag; the input fundamental remains constant. At 65 Hz,
full-range YIN remains stable and correct for all 2,880 observed post-event
frames, with confidence around 0.993. A crossing candidate near 840 Hz
nevertheless vetoes that estimate. The renderer falls back to the provisional
candidate and its smoothed source frequency reaches 760.166 Hz. At 110 Hz the
same mechanism reaches 182.570 Hz despite correct, stable YIN. The error
continues between direct conflicts because smoothing retains its earlier state.

This was traced before changing the source, using an unmodified actual engine
and a test-only accessor. No event or true frequency is passed to the renderer.

## Optional policy and API

`RealtimeSettings::preferStableYinOnCrossingConflict` is a setup-only boolean,
default `false`. When adaptive analysis is enabled it forwards to the identically
named `AdaptiveVoiceSettings` field. With the option enabled, two stable
full-range estimates at the existing confidence threshold remain eligible even
when crossing hints disagree. Without such an estimate, the existing provisional
permission and selection rules still apply.

The policy preserves `crossingYinConflict`, all candidates, their scores and
evidence ages. A conflicting preferred estimate explicitly has
`integerMultipleAmbiguity=true` and `lowerFundamentalUnexcluded=true`.
`AdaptiveVoiceResult::confirmedDespiteCrossingConflict` identifies the outcome.
The engine exposes `pitchConfirmedDespiteCrossingConflict` plus
`pitchConflictOverrides`, a count of selected evidence publications under that
condition, rather than a count of audio samples. Reset clears both. These are
conflict outcomes, not assertions that YIN is correct.

The native JSON settings adapter accepts the boolean explicitly and the opt-in
v2 observer includes it in actual prepared settings and exports both new engine
diagnostics. The default generated v1 prepare sequence and v1 export remain
byte-identical. Strict JSON tests reject numeric and string substitutes for the
boolean. See [native settings and observers](ROLLING100_NATIVE_SETTINGS.md).

The change adds no audio history, output queue, worker, allocation, lock or I/O
to processing. Query snapshots only while processing is suspended. It does not
change public parameter IDs, presets, saved state or the installed plugin.

## Actual-engine results

All inputs, thresholds and 15 response cases are identical to058. Only the new
precedence option is enabled in its source-origin R4 profile.

| True fundamental | Old wrong source frames in 60 ms | New wrong source frames | New maximum error | Conflicting frames retained |
| ---: | ---: | ---: | ---: | ---: |
| 65 Hz | 2,676 | 0 | 0.00441 cents | 1,243 |
| 110 Hz | 1,439 | 0 | 0.03282 cents | 264 |
| 220 Hz | 0 | 0 | 0.04537 cents | 0 |
| 800 Hz | 0 | 0 | 0.25871 cents | 0 |

Every preferred conflicting frame retains ambiguity. The new publication counts
are 40 and eight in the 65/110 Hz observation spans. Original model, history,
filter, source-phase failure/fallback and reference-invalid counters remain zero
in these complete per-tick traces. The override counter itself is intentionally
nonzero and is not counted as a failure.

The default option-off engine exactly preserves output, ten stems and 49 prior
observations over five rates and six profiles under both contraction-off and
fast settings. The four complete diagnostic streams also preserve all 29 old
columns exactly. Supported 800/1,000 Hz first models remain at samples 171/138
with the option enabled. The weak-fundamental fixture still has 5,517 wrong
selected frames in both old and new policies. This known counterexample remains
reported; estimator precedence does not solve missing fundamentals.

Thirty actual paired captures retain exact pre-event prefixes and zero original
runtime failures. Independent shared YIN selects the final output, with no
expected-frequency input, in two 100 ms post-event windows per case. Source and
ideal-target calibration qualifies all 30 windows. Twenty-seven output windows
pass the unchanged 25-cent gate; three first windows are unvoiced and remain
failures. The later windows pass. These windows cannot establish instantaneous
pitch, short jitter or response latency.

The unchanged058 calibrated band recognizer still does not establish universal
sub-5 ms transformed output. One equal-P/F 110 Hz downshift case confirms a
96-frame recognized run at 228 samples (4.75 ms); other cases take longer or
have no recognized run within 60 ms. This short-run criterion is not proof of
complete settling or audible feature fidelity. Full window-by-window results,
late recognition coverage, raw peaks and the three pitch failures remain in
the [compact evidence](../evidence/rolling100/crossing-conflict060.json).

## Reproduction and scope

Use the published efad DSP Lab environment and fresh directories. `BEFORE`
must contain the original `35b183…` source headers; `RESPONSE_FREEZE` is the
complete058 freeze with its archived adapters, policies and 15 input bindings.

```sh
python comparison/rolling100_conflict_policy.py prepare \
  --before BEFORE --response-freeze RESPONSE_FREEZE/freeze.json \
  --trace-probe tests/rolling100_060_conflict_trace.cpp --output NEW_FREEZE
python comparison/rolling100_conflict_policy.py run \
  --freeze NEW_FREEZE/freeze.json --output NEW_RUN
```

Preparation archives code, exact inputs bindings, policy and the original
response observer before compilation or captures. The adapter reuses DSP Lab
capture, signals, shared pitch/projection measurements, workspaces and
provenance. Large legacy streams are hashed then removed; source copies,
scalar records, complete local diagnostic traces and raw hashes remain.

The original run is `/private/tmp/voxshift-rolling100-060`: 20 protocol and
preservation checks pass, alongside 19 native settings/host-double boundary
tests. This worker did not build a native library, VST3 or hardware candidate,
decode private vocals, time CPU, obtain listening acceptance, change the
production default or install anything. Native compatibility and complete
sonic/response qualification remain separate gates.
