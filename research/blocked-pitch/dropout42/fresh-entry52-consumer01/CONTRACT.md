# Fresh-entry52: isolate the old-generation contribution at re-entry

This default-off source-only ablation derives **only** from SDK-oldglobal
natural50 engine `bcf60804...`, with unchanged tracker `244125e1...`. It is not
combined with Capture50, Source51, a target clock, attack smoothing, gain limits,
confirmation or a different selector. Source51's natural quality result does
not authorize combining it with this diagnostic. No C++ preprocessing,
compilation, rendering/audio decoding, reference hosting, device action,
production/default change or preview modification is part of this task.

## Question and exact change

Natural50's stored generations remain valid when render eligibility/model
validity is revoked. On successful re-entry capture, the baseline blends the
new model from the previous stored generation, which can predate the closed
run. This ablation asks only whether that old side contributes to the entry
prediction/gain excursion.

At the very beginning of `captureCycle`, before any attempted construction or
mutation, enabled code stores one **local** boolean:

```cpp
const bool freshEntry52=!cycleValid_;
```

Only at successful capture commit, enabled code changes the previous index:

```cpp
previous_=freshEntry52?next:current_;current_=next;blendPosition_=0;
```

If the capture entered without a valid cycle, previous and current both refer
to the newly accepted generation. Otherwise the baseline previous/current
relationship is unchanged. The local predicate follows cycle validity,
including initial/reset, gate/unvoiced and age-invalidated entries; it is not
an added acoustic onset detector. A failed capture discards the local value
without a new persistent state or new failure policy.

Macro0 retains the literal original commit in its branch. The ordinary new
slot selection, tentative invalidation, source/target arrays and offsets,
capture geometry, successful id/clock/validity updates, target construction,
blend length/position rules, global source/output carriers, detector/gate,
controls, 1 ms voicing law and existing model-gain law remain unchanged.
Existing source/target read expressions and counts are also unchanged; on a
fresh successful capture they now read the same new generation through both
indices. There is no extra interpolation, FFT, source/target build or delay.
Those changed references and their dependent model/gain/audio values are
observations, not protected equality claims for the enabled role.

## Guarded source role

`VOXSHIFT_TEST_FRESH_ENTRY52` defaults to 0 and accepts only 0/1. Macro1
requires runtime3/backend6, explicit realtime test access, APPLIED48 views,
ordinary periodic tables/ordinary generation reads and no hybrid worker.
Enabled Capture50 or Source51 compile roles are explicitly rejected. All
natural request values remain hard-disabled; APPLIED48 exposes existing
snapshots only, never synthetic guidance.

`prepare52.py` binds frozen source identities, prepares a new engine/tracker
and unified patch, and verifies exact reversal of only the guard block,
capture-local boolean and successful-commit branch. It runs no consumer code.
No header/default in production or existing experiment is edited.

## Existing243 observer and later bridges

`observer/observer52.cpp` derives from the hard-off natural243 observer
`0086f1e6...`. Its only change is one metadata field,
`fresh_entry52_compile_enabled`. Every field name/expression and the complete
243 order stay literal. Hard request false, target0 and parser arm0 remain.
There are no new observation columns or table reads. The future runner must
explicitly supply macro52 in **all** roles, including 0 for the unchanged
natural50 header, so the metadata always identifies the compile role.

The minimum separately reviewed runtime proposal has three roles:

| Role | Header | Fresh-entry52 macro | Capture50 / Source51 |
| --- | --- | ---: | --- |
| SDK-oldglobal baseline | Existing natural50 | 0 | 0 / 0 |
| Disabled bridge | Fresh-entry52 derivative | 0 | 0 / 0 |
| Enabled ablation | Fresh-entry52 derivative | 1 | 0 / 0 |

Before any interpretation, disabled full PCM/common243 trace must be exact to
baseline; baseline original97/full PCM must bridge sealed actual-SDK/natural50
evidence; TRACE0/1 PCM must be exact within each role. Whole-trace disabled
request/status/synthetic/publication checks remain mandatory. Keep the two
complete existing natural fixtures, accepted Float controls, FP/source closure,
44.1 kHz / 128 frames, chronological zero tail/framing, both phase flags false
and the confirmed-only 110 Hz gate. Do not fit gain/delay or waive failures.

The runner owns a frozen field budget: detector/effective evidence, gates,
global clocks, accepted new-generation construction and capture attempts must
remain protected where their existing definitions are independent of the old
index. Previous-generation metadata, blend read values, source-support ages,
correlation/reference, gain and dependent audio can change. Do not demand
baseline equality for an observation that intentionally follows `previous_`.
There is no new quality threshold or listening pass in this source contract.

## Limits

This tests an entry-specific contribution. The old-side blend is shorter than
a millisecond in the retained examples; it begins after admission and cannot
explain the earlier 78–262 ms technical admission gaps. Later retained peaks
already use post-entry generation pairs. An improvement here would not prove
a fix for all peaks, voice tracking, acquisition, monitoring latency, callback
misses or production quality. Preserve those failures and distinctions.

Private audio stays on this Mac and is untouched by this preparation. The
active audition is explicitly retained. Any later run needs its own reviewed
recipe/provenance, retains concise failures/results and removes only its owned
scratch after analysis. No install/restart, main push or deployment is included.
