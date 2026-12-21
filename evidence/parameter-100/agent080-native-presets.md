# Agent 080: factory preset/audio routes

**Pass: 14 retained native captures; all seven factory/manual audio pairs are
exactly equal.** This verifies C011 preset routing and audio-state consistency;
it does not establish Little AlterBoy fidelity, listening acceptance or MPC
hardware behavior. No DSP, UI, runtime, factory name/index or state ID changed.

Each factory route selected parameter 10 at its original index/6. Its companion
explicitly selected baseline program 0 and set all eight controls in the frozen
static setter order. Both used fresh existing concept-test loader instances,
then the same final suspend/rate/block/prepare/resume lifecycle before any audio.
That reset phase, tracking, delays, smoothing and meters using final controls;
both also consumed the pending program reset on first processing. No warmup,
normalization or fitted alignment/gain/polarity was applied.

Input was the unchanged public H125 profile: two-second body, -18dBFS RMS before
the declared 10 ms edge fade, 250 ms preroll, one-second tail, 48 kHz/stereo/128-frame
blocks. Each pair matched over all 156000 stereo frames, including startup and
tail: maximum absolute difference 0; differing samples 0. Every capture was finite,
nonzero, unclipped, and read back identically through two WAV readers.

| Index / original name | Output peak | Headroom dB |
| --- | ---: | ---: |
|0 Neutral|0.898867|0.926091|
|1 Deep House|0.296991|10.545139|
|2 High Double|0.465925|6.633671|
|3 Dark Formant|0.731476|2.716002|
|4 Hard Tune|0.558183|5.064466|
|5 Robot C5|0.571574|4.858548|
|6 Linked Tape|0.204070|13.804415|

All requested eight normalized readbacks were exact before and after audio.
Maximum physical readback deviation was 9.5367431640625e-7, within the original
1e-4 physical/1e-6 normalized tolerances. Each pair's eight normalized values and
serialized sonic/meter plain values agreed exactly. Full chunks matched for
Neutral. For indices 1–6, only the expected `preset` value and extra program
identity differed: factory index versus manual baseline 0. All original eleven
state IDs, seven names, program selectors and stereo ABI metadata passed.
Robot C5 remains the compatibility name at index 5; C011's target is MIDI 60.

V1 plan and driver remain unexecuted and unchanged. Before any native load, root
approved V2 to replace an extra predicted plain-float exactness assertion with
the original requested-control tolerances. Exact paired observed state/audio
checks remained. No case was retried; all 14 outputs and every full before/after
state, signed readback delta vector, config and evidence record remain in
`/private/tmp/voxshift-p100-runs/agent080-presets-001` (under 19 MB).

The executed plan was `agent080-prospective-plan-v2.json`, SHA256
`0a3de3118734177d66d7ec6b345c8eeb150ee1dbba261d595e8034be716868e7`.
The exact V2 recipe is `agent080_preset_routes_v2.py`, composing the retained V1
recipe and existing concept loader/process/chunk, SDK chunk parser, frozen H125
fixture and DSP Lab provenance/audio readers. It accepts
`execute EXACT_PLAN_SHA ROOT_AUTHORIZATION_JSON` and refuses an existing report.
Runtime/build/source/input hashes and all 3478 runtime guards were checked before
hosting. Every retained case/config/input/output evidence hash was reverified.

Machine-readable results and retained-report records are in
`agent080-native-presets.json`. Its original formatted serialization is preserved
locally; public serialization was compacted without changing measured values.
