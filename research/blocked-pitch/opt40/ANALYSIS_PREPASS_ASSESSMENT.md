# Same-callback analysis prepass: source-only assessment

This is a source assessment, not an implementation, measurement or benefit claim. The original `NEXT_ANALYSIS_PREPASS.md` remains unchanged. A restricted common synchronous renderer can separate its input analysis from rendering without adding an output queue, provided that each renderer step consumes only its matching source-sample row. Exact compiled preservation remains unestablished.

## Supported first trial

Use an explicit research opt-in, default off, with all of the following fixed before processing:

- Common `RealtimeEngine`: `VOXSHIFT_STUDIO_RENDERER=0`, `VOXSHIFT_GUIDED_STEREO_RENDERER=0`, `VOXSHIFT_HYBRID_ANALYSIS_WORKER=0`, runtime profile3 and pitch backend6. Bind the existing complete zero-final composition; retain `VOXSHIFT_RESEARCH_NEGATIVE_DIFFERENCE_REPAIR=0`.
- The existing factory rolling settings, including `adaptivePitchAnalysis=true` and `analysisReference=stableEnergyChannel`. This is not initially a legacy-tracker or alternate-reference integration.
- Exactly128 frames, an exclusively owned prepared instance, no external guidance, `analysisOnly=false`, and the existing stable RNE/SDK denormal context. No concurrent/reentrant engine reset, prepare, settings change or in-flight engine observer query. Ordinary atomic control changes retain their existing next-callback snapshot behavior.
- Initially qualify distinct stereo buffers and ordinary corresponding-channel in-place buffers. Copy both current callback inputs to owned staging before any output write, using the existing missing-channel/zero fallback and sanitizer. Other block sizes, unqualified alias layouts or unsupported configurations select the entire literal sequential callback before any analysis advances. Never run part of a prepass and then replay those samples through the literal path.

Do not change Studio, guided/external, hybrid, `analyze()` or direct `tick()` callers as an incidental consequence. The new callback path must not persist rows into a later callback or borrow mutable input/model storage. Prepare bounded row storage outside processing; a fixed128-row array needs no callback allocation. A generic reusable buffer mechanism belongs in DSP Lab; the VoxShift evidence projection and process topology remain local.

## Actual boundary and dependencies

| Current source | Dependency and required treatment |
| --- | --- |
| `LowLatencyVoiceEngine.h:1335–1343` | Sanitization is per channel: nonfinite float becomes0, otherwise convert to double and clamp to ±8. Analysis depends on those sanitized samples, prepared filter coefficients/history, reference-selection history and tracker state; no model/gain/output feedback into this prefix was found. Stage the exact sanitized double pair once. |
| `LowLatencyVoiceEngine.h:518–530` | `stableFilteredAnalysis()` is not a pure value helper. It advances four channel filter sections and `VoiceAnalysisReference`, then writes live `analysisReferenceChannel`, `analysisReferenceSwitches` and `analysisReferenceInvalidFrames`. Return/stage this three-field projection instead of publishing future rows into the renderer's live observation. |
| `LowLatencyVoiceEngine.h:1343–1371` | Adaptive selection depends on prepared allow-provisional policy, confirmed/provisional evidence and full-range ready/update flags. `estimate.updated` also depends on the previous `adaptiveEvidenceAvailable_`, `adaptiveEvidenceSource_` and `adaptiveEvidenceSample_`. Keep those three publication keys at the per-sample consumer boundary. |
| `LowLatencyVoiceEngine.h:1407–1420` | The external-guidance branch directly reads the current tracker result's confirmed availability/frequency and required-history horizon. An end-of-prepass tracker would be future state for early rendered rows. Exclude this branch; extending it requires explicit row projections, not live getters. |
| `LowLatencyVoiceEngine.h:1445–1523` | Pitch publication counters, confidence/voicing, model/source-phase invalidation, pitch smoothing, `lastAdaptivePitchUpdate_`, render gates, all six control smoothers, P/F ratios and source-phase accumulation depend on renderer history and `clock_`. They remain sequential in the consumer. |
| `LowLatencyVoiceEngine.h:1528–1534` | Certified raw-history writes and `cachedSource_.pushAfterWrite()` stay at the original current-sample position. Preloading the model histories with the callback would change sinc ages/support and expose future samples. Owned input staging is separate from these histories. |
| `LowLatencyVoiceEngine.h:1536–1548` | Carrier phase, canonical capture attempts and `lastGuidance_` stay in the consumer. In particular, `lastGuidance_.observation` is copied before the current model/capture updates, and some general observer fields still contain their previous-sample values there. Do not replace it with a full observation snapshot made during prepass. |
| `LowLatencyVoiceEngine.h:1550–1652` | Capture/retune/FFT, generation blends, model gain, output/DC/drive/mix, stems, model counters/ages and the final `clock_` increment remain in their existing order. No tracker/filter getter was found in this continuation outside the excluded guidance branch. |
| `VoxShift.cpp:668–721` | Capture `controls()` once, apply forced bypass once, then stage analysis inside the existing `AudioScope`. Retain the original per-sample render/write/meter/publication loop. Rendering the whole block first and metering afterwards would move host notifications relative to source samples. Common rolling has no immediate-output/adaptive-Studio route. |
| `framework/mpc_plugin.h:582–624` | SDK denormal scope, lazy prepare, pending state reset, transport fetch and output alias protection already precede `process()`. The prepass belongs inside the existing process boundary after these steps; do not move resets or fetch controls/transport again. |

The input analysis producer does not need `Controls`: current analysis uses prepared settings only. The consumer must use the one accepted callback control snapshot even if UI atomics change during the callback. Bypass/dry/quiet input must still advance the existing analysis and renderer state; no new bypass skip is justified.

## Minimal detached row and API shape

A useful first boundary is `makeLocalAnalysisRow(left,right)` followed by `consumeLocalAnalysisRow(row,outLeft,outRight,controls)`. These names describe a proposed private boundary, not an existing API. The first function advances only analysis filters/reference/tracker state. The second publishes the row and performs the unchanged renderer continuation. Direct `tick()` remains immediate analysis-then-consumption; the callback opt-in first makes128 rows and then consumes them in source order.

The row needs:

1. The sanitized double L/R pair. It is also the owned in-place input copy; rendering must not reread overwritten host buffers.
2. The literal adaptive `RollingYinResult` projection: ready/voiced/frequency/confidence as currently assigned; retain the other currently defaulted fields exactly. Do not fill period/RMS/sample clocks from a different tracker result simply because they are available. Derive `updated` in the consumer.
3. Selected evidence identity: selected availability (already `estimate.voiced`), source (already the pitch-source projection), selected `evidenceSample`, and the raw adaptive `fullRange.updated` flag. These are sufficient for the existing update predicate.
4. The exact pitch observer projection written at lines1356–1369: source/provisional flags, ambiguity and lower-fundamental flags, evidence age/oldest/newest ages, YIN confidence, crossing consistency/waveform agreement, provisional/confirmed availability, conflict and confirmed-despite-conflict flags. Do not stage the whole `RealtimeObservation`.
5. The three reference-observer values from `stableFilteredAnalysis()`.

A batch header can bind originating engine `clock_`, `resetEpoch_` and count; it does not replace detector/evidence clocks. Use original integer/enum/bool/double types, with no quantization or inferred timestamps. There is no need to store full crossing candidate arrays or complete lag curves for rendering this restricted path.

At consumption, increment `observation_.samples` once and publish the row's analysis/reference fields. Derive the literal predicate:

```cpp
updated = selectedAvailable != adaptiveEvidenceAvailable_
       || selectedSource != adaptiveEvidenceSource_
       || selectedEvidenceSample != adaptiveEvidenceSample_
       || (!selectedAvailable && fullRangeUpdated);
```

Then update those three keys at their original per-sample point. Increment `pitchConflictOverrides` only when this `updated` and the row's confirmed-despite-conflict flag are true. Leave `pitchUpdates`, `lastAdaptivePitchUpdate_`, all renderer state and `clock_` in the continuation. Absolute future engine counter snapshots would overwrite legitimate render-side work.

## Invalids, clocks and observers

- Raw NaN/Inf is sanitized to0; it is not an engine reset. Filtered values above the adaptive tracker's ±16 domain reset that tracker only. Reference invalid containment has its own ±64 filtered-domain rule, increments its own source clock, breaks a pending switch, and preserves energy/selection. Preserve these existing distinctions; do not discard the callback or synthesize a full-engine reset.
- Engine `clock_`/guidance sampleIndex is0-based, while `observation_.samples` and reference sourceSamples are1-based. Detector clocks can restart independently after invalid analysis; engine `clock_` continues. Keep every recorded evidence number literally, rather than adding a callback offset or forcing detector clocks to match engine time.
- Engine reset clears both analysis and rendering state and advances `resetEpoch_`; it must invalidate any staged count. The SDK already applies pending state reset at callback entry. Do not introduce a new mid-block reset point or reuse pre-reset rows.
- `observation()`, stems, render route, capture schedule and guidance can match each consumed source sample if publication stays at the original point. `lastLocalPitchEvidence()` directly returns the underlying tracker (`LowLatencyVoiceEngine.h:1306`); during a prepassed block it would expose the block-final tracker state. The guided composition also calls `common_.analyze()` and obtains current-sample guidance before each lane tick (`GuidedStereoRealtimeEngine.h:20–23`). These are concrete reasons to exclude guided/external processing initially.
- A minimal row cannot simultaneously preserve complete tracker/curve state after each renderer substep: the one tracker has already advanced. Keep the new block API atomic under the existing serialized/suspended observer contract, and leave direct `tick()` semantics unchanged. Qualification can record the complete tracker/curve stream during producer advancement and the renderer/stem/observer stream during consumption, comparing both by original source index. If acceptance instead requires querying the full tracker after every render substep, extra full-result/curve snapshots or a different design are required; do not claim that stronger contract from this row.

## Blockers and qualification before any throughput claim

`RealtimeEngine::analyze()` is unsuitable as the producer. It invokes `tick(...,analysisOnly=true)` and advances pitch/control/carrier/source-phase/canonical-attempt clocks, observations and `clock_`, skipping only raw-history/model/render work (`LowLatencyVoiceEngine.h:1327–1331,1445–1548`). Calling it for the block and then calling ordinary `tick()` would double-advance those states.

Two refactor requirements are mandatory: detach the stable-reference observer writes, and keep the publication-key/counter/render continuation at consumption time. Full observation snapshots, live tracker getters in the render pass, early model-history writes, altered meter order, or partial-prepass fallback would each violate existing semantics.

Reordering FP work also changes errno/exception/trap timing and compiler context. The renderer does not explicitly read errno/FP-status in this path, but that is not a promise to replay their per-sample side effects. Require the same stable RNE/denormal policy and an explicit side-effect contract. Exact source-level independence is insufficient evidence of compiled equality.

Before considering CPU measurements, require complete source-indexed tracker/curve and engine/stem/observer/guidance comparisons, actual-native parameter/reset/state and supported alias tests, and all original17+20 complete-output gates under the production arithmetic context. In-place support needs an explicit witness beyond automation01's distinct-buffer probe. Only a separately frozen complete-callback plan can determine whether added row writes/reads and changed locality help or hurt. This assessment makes no size, speed, deadline, acquisition-history or latency improvement claim.

## Source fingerprints at assessment

Line references above identify the exact source versions below; no source, frozen recipe or earlier evidence was edited.

| Source | SHA256 |
| --- | --- |
| `plugins/VoxShift/src/LowLatencyVoiceEngine.h` | `6ef23a6b535f6d5eac7f401ab6f5f06292bea0ae5aa0281970396744119e3860` |
| `plugins/VoxShift/src/VoxShift.cpp` | `af2f2e8532998957e83175b517bc284248302623021a10c615c112904e3ea779` |
| `plugins/VoxShift/src/VoxShiftRenderer.h` | `ac467f921214a0fe57414529b230c9e234fe537c6fb76d382d5b10ee5f56a01b` |
| `plugins/VoxShift/src/VoiceAnalysisReference.h` | `d1b75a7060bb8aea00e400711b677968791e0133ed6bf6dca497135ab615eed4` |
| `plugins/VoxShift/src/AdaptiveVoiceTracker.h` | `a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf` |
| `plugins/VoxShift/src/GuidedStereoRealtimeEngine.h` | `f8930510c1b776ef73cfa6e2c1f47b15b9dee766832357b4d8a9a81fb9ff8dd5` |
| `framework/mpc_plugin.h` | `5d23a58bcb2b3b0641747835a7081c7891f8d159b07e78cd6db259fc074933fe` |
| `research/blocked-pitch/opt40/NEXT_ANALYSIS_PREPASS.md` | `ce0db7fe32f063ae88c63ee34faf37ffca409e830d987dcc06f94d78fea966a7` |
| `evidence/blocked-pitch/budget36/pilot/build36-zero-final-aligned-final-nominal-final.json` | `943c4dcb664e46d20b6a3065ec6c2c713b2909507ce1d0716ab98043a6896405` |
