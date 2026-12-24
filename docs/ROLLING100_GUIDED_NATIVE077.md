# Optional guided stereo native integration (077)

The qualified 072 V3 composition is available as `vox::GuidedStereoRealtimeEngine` and an explicit native research build. The canonical wrapper, Studio default, UI, 13 parameter IDs, state envelopes and seven presets are unchanged. This is bounded functional evidence, not production or listening acceptance.

The core is the unmodified V3 patch (`LowLatencyVoiceEngine.h` SHA256 `0f98563c5576017191911d2df8e0501689dd05a86ff75c09b201d55f95d62207`). The renamed composition retains the original prepare/reset/tick calls, one analysis-only reference, and two mono-duplicated rendering lanes. The reference advances first; the exact current guidance packet is then passed to both lanes. It performs no FFT, generation, target-table work or audio rendering. There is no queued audio.

## Setup and native readback

Use the immutable DSP Lab pin `c9708385e89e8054c9dfe0c6010d3214826f5036` and a fresh output directory:

```sh
/private/tmp/voxshift-rolling100-spline-pin-env/bin/python comparison/realtime_native.py \
  --output /absolute/new/guided-native \
  --settings tests/fixtures/rolling100-guided-native077-settings.json \
  --channel-policy guided --observer-version 3
/private/tmp/voxshift-rolling100-spline-pin-env/bin/python tests/test_guided_realtime_native.py \
  --output /absolute/new/guided-api -v
```

The fixed `channel_policy='guided'` / `observer_version=3` pair selects the fixed C++ class. Other pairings fail before project creation. `shared` remains the generator default. Default generated v1/v2 wrapper bytes and all nonderived metadata match the pre-edit archive exactly; source/generator hashes honestly change. Setup is copied into the actual same `RealtimeSettings` type for all three engines at quiescent prepare. The optional settings file is not a UI control or saved-state field.

`candidate_host` accepts an explicit observer3 configuration. `observe(library,effect,3)` queries only a suspended instance. `validate_observation(value,3)` applies the same pure validation to detached JSON without native access; it returns the input object without changing it. The existing vocal adapter's version validator remains v1/v2 unless a caller explicitly enables guided validation, so it cannot silently downgrade v3 to v1.

Observer v3 identifies `renderer_family='causal-cycle'`, `channel_policy='guided'`, zero queued latency, three engine instances, two audible lanes and C++ object bytes. `aggregate` is the compatibility v2 snapshot. `reference` and both `lanes` each expose a complete v2 observation/settings/C1 snapshot, guidance accept/reject/local-choice counters, current sample/rate/reset epoch/carrier phases, capture packet and capture schedule. The parser requires both lanes and the reference, complete copied settings and matching frame/rate/reset clocks. JSON formatting and queries stay outside the audio callback.

Compatibility v1/v2 scalar projection is intentionally conservative:

| Fields | Projection |
| --- | --- |
| Event/failure counters, table-generation serial totals | Sum all three engines; counts are engine events, not audio frames |
| `samples` | Maximum of the three frame counters |
| Ages, support ages, windows, capture/interval clocks | Maximum |
| `confidence`, table blend weight | Minimum of the two rendering lanes |
| Ready/voiced/model/template validity and phase qualification | Both rendering lanes must qualify |
| Provisional/ambiguous/conflict/recovery indicators | Any of the three engines |
| Per-channel excitation, error, gain and C1 | Left output from lane0's first channel; right output from lane1's first channel |
| Source/carrier ratios, reference-selection fields and remaining phase scalars | Common reference; use v3 per-engine views for guided assertions |

Do not infer independent-channel pitch or complete clock equality from a compatibility scalar. Injected failures in either lane and the reference are covered by the aggregate test. The explicit v3 payload is the whole-composition view.

## Fixed guidance policy

No V3 selection or scheduling policy was tuned here. Common guidance remains selected until local confirmed evidence differs by at least 100 cents, or by more than 2 cents continuously for a full required-history horizon. Provisional local evidence cannot start an independent coherent carrier. The reference publishes an FFT-free, support-aware current-frame capture-attempt event. Busy blends finish and skip the event; successful lanes join a later canonical opportunity. Generation publication stays transactional. A failed generation retains active bytes and successful capture/retune clocks; missing events are not replayed.

Packets bind current sample index, effective rate, synchronized reset epoch and capture cadence. Invalid tested packet shapes use the ordinary local path as a whole. Prepare/reset/settings/input synchronization and serialized access remain caller contracts. This is local composition, not an authenticated transport. Full ownership, packet fields and conditional convergence bounds remain in the frozen 072 `API.md` and `PROTOCOL.md` referenced by the evidence manifest.

## Evidence and limits

The machine-readable handoff is `evidence/rolling100/guided-native077.json`.

* Both FP policies: exact 35 legacy plus 5 natural null streams at 8/44.1/48/96/192kHz, 80 mechanism cases, malformed packet/epoch/rate/clock checks, transactional faults, canonical events, busy/missed recovery and positive-controlled zero C++ callback allocations.
* Final renamed class: 140/140 full output hashes match frozen072 V3 (70 per policy). This retains the original 246 pitch windows / 30 raw relations per policy and its bounded 64 coherent, 24 maximum-P8 near-unison, rejoin and phase evidence; no threshold was relaxed.
* Actual SDK native builds: 93/93 exact standalone comparisons, 31 each for production/off/fast; original independent 220/330 Hz +12/+12 produces 440/660 Hz. Both lanes retain the original072 phase 0.17-cycle first models at 171/138 samples. Mono/same/anti/quarter-phase high notes, neutral/dry/bypass, Quantize/Robot and Link are included. All three engines' checked failures remain zero.
* The existing native control/preset/state/Link/meter suite ran eleven tests: ten passed and one artwork-dependent test skipped. The initial note incorrectly counted the skipped test as an executed pass; worker099 verified the unchanged raw summary and corrected this interpretation. After removing the unused prototype header and extracting the pure Python validator, a fresh clean SDK build retained the exact same generated processor bytes, matched the original full-study output through the actual observer3 worker, and passed four focused 13-ID/preset/state/legacy/Link tests.

The first native study is retained as failed evidence. Its harness forced production gain `1.0000001192092896` onto contraction-off, whose unchanged SDK mapping yields gain 1.0. Actual normalized output/state chunks establish this difference without fitting. It also accidentally used phase 0 for the phase 0.17 first-model fixture. The fresh prospective correction binds the proper per-recipe SDK mapping and original phase. DSP source, guidance policy, thresholds and failed records remain unchanged.

The C++ guided object is 9,411,672 bytes (three 3,137,224-byte engines), plus rate-dependent prepared heap storage; this is not a process-RSS measurement. The composition retains duplicate rendering work. New transformed guided/native audio checks are 48 kHz; null/schedule/API checks span five rates. This task makes no CPU deadline, MPC/device, VST3, private-vocal or listening claim. Raw hard rejoin steps of 0.264094 FS (-12) and 0.096286 FS (+12) remain in072 evidence. No transient-quality threshold or limiter was invented. The separate production-selector work must normalize its wrapper anchors before reuse with this generator; no canonical default switch was made here.
