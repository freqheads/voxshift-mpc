# Natural51 final source bridge: five roles and natural243 observer

This contract and `source-plan02.json` supersede only the observer proposal
in the retained draft `CONTRACT.md` / `source-plan.json`. All five source roles
remain required. Neither engine overlay, tracker or engine patch changes.
This is source-only preparation; no C++ preprocessing, compilation, rendering,
audio decoding/reference hosting or device action is authorized or performed
by this task. The runner owner must freeze a separately reviewed executable
plan before any new runtime result.

## Exact source inputs and roles

The natural baseline remains `bcf60804...`: original handoff48 `0955f566...`
minus exactly the two refined-selector comment/assignment lines shown in the
draft contract. New Capture50 engine `e8383e2c...` is frozen Capture50
`fd29e0e2...` minus those same lines; new Source51 engine `a0b02b9f...` is
frozen Source51 `3a44f5c2...` minus those same lines. Both trackers remain
`244125e1...`. Their unchanged setup default selects old-global in every role.

| Final runner role | Header overlay | Capture50 macro | Source51 macro |
| --- | --- | ---: | ---: |
| SDK baseline | Existing natural50 | 0 | 0 |
| Capture50 disabled | New capture50 | 0 | 0 |
| Capture50 on | New capture50 | 1 | 0 |
| Source51 disabled | New source51 | 1 | 0 |
| Source51 on | New source51 | 1 | 1 |

Both feature defaults remain 0; enabled values are explicitly supplied only
for the corresponding compile role. The original test-access/runtime/backend/
hybrid/storage/read-mode guards are preserved. Source51 requires Capture50
enabled. Representation, fallback/acceptance, capture observations, generation
clock lifecycle, all global clocks, target construction/target reader phases,
control smoothing and gain laws are literally unchanged from each respective
frozen input beyond the two selector lines. Exact textual preservation is not
runtime or listening acceptance.

## Minimal natural243 observer derivative

`observer/natural51.cpp` derives from unchanged final Source51 observer
`576a1daa...` using exactly four text substitutions:

1. Write `request.enabled=false` unconditionally.
2. Write the disabled request's inert `targetHz=0.` unconditionally.
3. Hard-require runtime arm 0 before input is read; nonzero arms fail.
4. Add metadata `natural51_readonly:true` and
   `synthetic_guidance_allowed:false`.

There are no other source changes, additional observations or helper calls.
All **243** field lines retain the original names, expressions and order.
The original common196 expressions/order also remain literal to natural50's
197 observer; its final `n50_output_gain` field is not appended or required
here. The observer's existing Capture50/Source51 stage views remain available
or explicitly unavailable according to their original compile-role semantics.
No new normalized-curve observation is introduced.

`VOXSHIFT_TEST_APPLIED_PITCH48=1` is required only for the existing natural
snapshots and already-computed source/target reads. Ordinary serialized tick
keeps its default null external guidance and `analysisOnly=false`. The request
hook still records source clock/reset epoch/rate, but must never supply target
frequency, confirmation, model state, history, a gate override or a synthetic
publication. The runner must assert request-disabled/inactive/status-none,
no synthetic/first/last/changed guidance, zero target and natural publication
semantics across the **whole trace**, before analyzing body or suffix.

## Required bridges and frozen comparison meaning

The runner must keep 44.1 kHz / 128 frames, the complete two existing natural
inputs plus their established chronological zero tail/framing, exact accepted
Float controls, original FP policy and source/support closure, both phase flags
false and confirmed-only 110 Hz gate. Baseline complete PCM and original97
full-stream fields must bridge to the sealed natural50 / actual-SDK evidence.
Require Capture50-disabled PCM/common fields exact to baseline,
Source51-disabled PCM/common fields exact to Capture50-on and TRACE0/1 PCM
exact in all five roles. Enabled-role changed audio is not an equality pass.

The single runner owns frozen field-budget definitions, the planned 109
baseline-versus-Capture50-on protected fields, 232 common plus eight stored
energy guards for Source51-disabled versus Capture50-on, and 212 protected
plus eight energy guards for Source51-on versus Capture50-on. Keep dependency
checks and failed guards visible; do not fit gain/delay, substitute favorable
audio or silently narrow a guard. Stage/gain/source-read changes are observed
separately from invariant detector/gate/global/target/capture dependencies.

## Compact existing-field publication retention

Retain existing243 publication rows where `full_range_updated==1` from reset
through the first body model entry, plus that entry and its predecessor.
Preserve exact frame/publication clocks. Only the needed existing common
fields need be serialized; roughly 1,500 publication rows across the two
clips should narrow readiness/energy/curve-confidence/stability/gate causes
without a new observer. Keep first/last indices and rejected runs. Preserve
NaNs and distinguish raw estimates, chosen curve, provisional selection and
confirmed audible eligibility. The existing global-minimum/RMS/readiness
fields do not uniquely diagnose every numerical early-return branch.

Other chronology should be compact counts, entries and fixed baseline
entry/peak same-frame contexts. It must not retain a duplicate full243 sparse
dump when a small declared projection suffices. Full traces/audio/binaries
remain owned scratch and are cleaned after exact guards and concise evidence.
The active user audition is explicitly retained and untouched.

These remain source-active-window to technical-entry observations. They do not
establish pitched acoustic onset, first correct transformed voice, natural F0
truth, callback cost/misses, hardware or monitoring latency. Both natural clips
remain listening failures; no additional timestamp query, production/default
change, main push, install/restart, private-audio transfer or device action is
included.
