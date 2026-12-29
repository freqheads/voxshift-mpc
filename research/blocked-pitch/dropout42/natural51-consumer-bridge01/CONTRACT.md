# Natural51 old-global source bridge

These are source-only overlays for a separately planned natural comparison.
They are not production changes, completed tests or authorization to compile,
render, access audio, install or use a device. Existing capture50/source51
sources, their controlled results and the natural50 baseline remain immutable.

## One exact selector bridge

The established natural50 engine `bcf60804...` is handoff48 `0955f566...`
with precisely this comment and assignment removed:

```cpp
            // Explicit synchronous-only research opt-in; Hybrid still rejects this enum.
            adaptive.yinSelection=VoiceYinSelection::earliestNearRefinedGlobalMinimum;
```

Each new `capture50/src` and `source51/src` engine applies that **same exact
two-line removal** to its frozen original, respectively `fd29e0e2...` and
`3a44f5c2...`. There are no other added, removed or changed bytes in either
engine. Each tracker remains literal `244125e1...`. The unchanged default
`AdaptiveVoiceSettings::yinSelection=earliestNearGlobalMinimum` therefore
selects the original API-old-global policy in all natural roles.

`prepare.py` verifies the four frozen engine identities and tracker/observer
identities, proves the baseline relationship, creates fresh overlay paths,
audits the exact two removed lines/no additions and records hashes/patches
in `source-plan.json`. It performs no C++ preprocessing or execution.

## Feature flags remain compile-role choices

Header defaults stay zero. No source turns on an experiment. The separately
reviewed runner must explicitly select these roles:

| Role | Header overlay | Capture50 macro | Source51 macro |
| --- | --- | ---: | ---: |
| Natural baseline | Existing natural50 | 0 | 0 |
| Capture50 disabled bridge | New capture50 | 0 | 0 |
| Capture50 enabled | New capture50 | 1 | 0 |
| Source51 disabled bridge | New source51 | 1 | 0 |
| Source51 enabled | New source51 | 1 | 1 |

The original feature guards, stage fields and all original configuration
restrictions remain unchanged. Source51 still requires Capture50 enabled.
Each original consumer contract continues to apply, except the explicit
refined selector override has been removed for this natural comparison.

The requested bridges must first establish full-output equality of
Capture50-disabled to natural50, and Source51-disabled to Capture50-enabled.
TRACE0/1 must agree within each role. The natural baseline must still match
the historical actual-SDK Drive0 full PCM and original field prefix under
the frozen source/FP/controls/lifecycle/rate/block/tail policy. Enabled roles
are experiments with potentially different output, not equality claims or
listening passes. No numerical quality thresholds are introduced here.

## Preserved mechanisms and observation

The only edits from the respective frozen inputs remove the two selector
lines. Capture representation, fallback/acceptance logic, source-window
geometry, capture-stage observations, generation-clock birth/reset/advance,
global clocks, target construction/read phase, smoothing and gain laws are
otherwise literally unchanged. This text-level preservation is not runtime
validation. Natural first-entry, model/gate behavior, audio continuity,
transformed response and listening remain subjects of the future runner.

Use existing natural50 observer `ee55c41a...` unchanged for the common
**197-column** natural chronology. `VOXSHIFT_TEST_APPLIED_PITCH48=1` exists
only to expose existing snapshots/read values; runtime arm must stay 0,
`request.enabled=false`, target Hz 0, default null external guidance and
`analysisOnly=false`. Synthetic guidance must not be supplied. Any additional
Capture50/Source51 stage observer belongs to the separately reviewed runner;
it must preserve the common197 names/order/expressions, natural publication
semantics, unavailable states and actual no-extra-read behavior.

## Minimal publication retention proposal; not executed

From the unchanged 197-column observer, retain every row with
`full_range_updated==1` from reset through the first body model entry,
including that entry and its predecessor. Keep the exact source frame and
`full_range_estimate_sample` clocks. This should be roughly 1,500 publication
rows total for the two established clips. Do not add a curve observer now.

Existing columns already separate raw readiness/RMS/voiced/Hz/confidence,
selected voiced/Hz/confidence, selected lag/global minimum/near-trough count,
stability, provisional/confirmed/effective availability, gate eligibility
and analysis-reference switches/invalid frames. Preserve rejected runs and
their first/last publication indices. This narrows weak-curve versus unstable
selection versus render-policy explanations for the early technical gaps.
NaN global minimum cannot uniquely distinguish energy rejection from
numerical rejection without considering RMS/readiness, and this proposal
does not claim to resolve every numerical early-return path.

The first source-active support can include noise/consonants. These data
cannot establish natural F0 truth, first correct shifted voice, acoustic
pitched onset or monitoring latency. Retain all failures and the existing
both-clips listening failure. Do not request another timestamp from the user.

Private audio and the current audition remain on this Mac and untouched by
this source task. No production/default, shared pin, main branch, installed
plugin, device, app or project changes are included. The future runner must
retain concise evidence and clean its own scratch after each case while
preserving the explicitly active listening session.
