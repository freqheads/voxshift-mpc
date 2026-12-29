# Released-entry53: replace the old side only after full release

This is a **new semantic policy** for an isolated source-only ablation on
SDK-oldglobal natural50 engine `bcf60804...`. It preserves Fresh-entry52's
source and failed result; it does not exclude the short-gap failures from the
next comparison. It is not combined with Capture50, Source51 or Fresh-entry52.
No preprocessing, compiler, renderer, audio decoding/reference host, device
action, production/default change or preview edit is performed by this task.

## Motivation and smallest policy change

Fresh-entry52 discarded the old-generation contribution whenever capture
entered with `cycleValid_==false`. Its completed comparison retained short-gap
entry-peak regressions at Splice04 frame 464,889 and Splice06 frame 838,119:
each closed interval lasted 29 samples (0.658 ms), with prior voicing weight
about 0.518, so the previous model was still audibly releasing. Those failures
remain part of the evidence and the required cohort. Their attribution is a
hypothesis for this intervention, not established by relabeling the results.

Released-entry53 changes the capture-local decision to require the existing
**exact full-release endpoint**, sampled before capture mutates anything and
before that tick's voicing-weight smoothing:

```cpp
const bool releasedEntry53=!cycleValid_&&voicedWeight_==0.;
```

Only at successful capture commit does enabled code choose:

```cpp
previous_=releasedEntry53?next:current_;current_=next;blendPosition_=0;
```

Thus a fully released invalid cycle aliases both reads to the newly accepted
generation. A partially audible release, or an ordinary valid-cycle capture,
retains the baseline previous/current blend. Initial startup is also covered
by the predicate; it already aliases a newly accepted first generation in
the baseline. Failed capture discards the local boolean without new state or
a new failure policy.

Zero is the endpoint the existing gated voicing smoother already produces.
There is no added epsilon, level threshold, time threshold, user parameter,
signal-energy test, onset detector or new smoothing law. No earlier sample is
reclassified or removed from the cohort. An exact zero here is algorithm
state, not proof of acoustic silence in the source.

## Literal preservation and guards

The SDK baseline/tracker remain `bcf60804...` / `244125e1...`. The engine has
only three edit sites relative to that baseline: a feature-guard block, one
capture-local predicate and the successful-commit previous-index choice.
Compared mechanically with Fresh-entry52, only the predicate, feature identity
and an explicit noncombination guard differ. No persistent state is added.

`VOXSHIFT_TEST_RELEASED_ENTRY53` defaults to 0 and accepts only 0/1. Macro1
requires runtime3/backend6, explicit realtime test access/APPLIED48 views,
ordinary periodic storage/generation reads and no hybrid. Enabled Capture50,
Source51 and Fresh-entry52 compile flags are rejected. Macro0 retains the
literal original successful-commit expression.

Slot selection, tentative validity, source/target arrays and construction,
geometry/offsets, successful capture ids/validity/clocks, global source/output
carriers, detector/confirmation/gates, control laws, blend length/position,
voicing attack/release and model-gain law remain literal. Existing read
expressions/counts are unchanged. When aliases are selected, previous-index
metadata and dependent model reads/gain/audio can change; they are outcomes.
There is no extra interpolation, transform, table build or output queue.

## Observer and future comparison

`observer/observer53.cpp` derives from hard-off natural243 `0086f1e6...`, with
only metadata `released_entry53_compile_enabled` added. All243 field names,
expressions and order remain exact. Hard request false, target0 and parser
arm0 remain; there are no new observations/table reads or Fresh52 metadata.
The separately reviewed runner must explicitly supply macro53 in every role:

| Role | Header | Released-entry53 | Capture50 / Source51 / Fresh52 |
| --- | --- | ---: | --- |
| SDK-oldglobal baseline | Existing natural50 | 0 | 0 / 0 / 0 |
| Disabled bridge | Released-entry53 | 0 | 0 / 0 / 0 |
| Enabled policy | Released-entry53 | 1 | 0 / 0 / 0 |

The original exact macro0-to-SDK full PCM/common243 bridge, sealed SDK
original97/full PCM bridge, per-role TRACE0/1 PCM and whole-trace natural
request/publication guards remain mandatory. Preserve the same complete two
clips, rate/block/Float controls/FP/support closure, chronological zero tail,
both phase flags false and confirmed-only 110 Hz gate. The runner owns its
explicit dependency/field budget and must not fit gain/delay or waive failures.

Retain all entries, particularly the failed short-gap examples 464,889/838,119
and the fully released long-gap examples 17,796/68,575/274,533. Distinguish
prior weight exactly zero from prior weight positive using the existing
fields, while reporting the complete cohort. This is a policy intervention,
not a favorable exclusion. Enabled output requires fresh measurement; source
review establishes no quality or listening pass.

## Remaining limits and ownership

The previous entry-blend horizon is below a millisecond in these examples and
starts after admission. This policy cannot by itself explain the earlier
78–262 ms technical admission gaps or later peaks formed by post-entry
generations. It does not claim a fix for general tracking, all artifacts,
physical latency, callback misses, concurrent-project load or production use.
Do not combine attack, gain, threshold or clock changes into this ablation.

`prepare53.py` verifies frozen sources and the failed52 result identity,
prepares fresh outputs/patches and proves exact textual reversal without
running DSP. Preserve all52 files, current listening audio and unique evidence.
Private audio stays on this Mac. Any later run has its own reviewed plan,
retains concise failures/provenance and cleans only owned scratch. No install,
restart, main push or deployment is included.
