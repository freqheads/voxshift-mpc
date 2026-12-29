# Remaining continuity: source review and next diagnostic

This review reads source and retained scalar reports only. It performs no new
decode, render, listening-key access or waveform reconstruction. Current
target-level-session feedback reports that both versions still pulse in both
cases. That is a sufficient reason to hold automatic power-policy selection;
it does not identify a single remaining cause.

## Established source relationships

The maintained `LowLatencyVoiceEngine.h` input SHA-256 is
`2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e`.
Its ordinary path first blends raw source reads into `s` and target reads into
`t`. The unchanged correlation/reference smoothers estimate model gain `g`
from current input `x` and `s`; voiced weight is `w`. The audible components are
computed as:

```cpp
predicted = w * g * s;
periodic = w * g * t;
innovation = x - predicted;
periodicOut = float(periodic);
innovationOut = float(innovation);
wet = periodicOut + innovationOut;
```

The independent Float narrowing matters. The conceptual double identity
`x + w*g*(t-s)` is not a replacement sample-exact implementation. Drive/DC,
Mix, gain and Bypass follow the component sum.

At source-model capture, the existing start/phase geometry samples approximately
the previous input cycle. Correct carrier frequency alone cannot make a
previous-cycle model predict every current harmonic envelope, transient or
unvoiced component. This is a source-model limit, not an observed callback
execution failure.

The retained historical amplitude decomposition
`evidence/blocked-pitch/dropout42/amplitude54-retained01/result.json`
(SHA-256 `3f8de94a40d736866b6ebda255abafc31bef1e73525c7667591224b9c4aff239`)
shows positive periodic and innovation terms adding at one selected peak.
Its broad context cross term is near zero, so broad RMS alone can conceal a
short constructive peak. Those numeric samples belong to the historical
baseline identified in that receipt, not to a new capture of the current
maintained engine. Target/source table-power inequality is also not an
automatic defect: formant mapping changes supported harmonic weights.

The retrospective source-projection experiment remains invalid, with
`interpretation_blocked=true` and its original support guard failure retained.
The later causal future-prediction check passed its own support/PCM guards,
but its training-selected shift/gain regressed on a held-out channel. It does
not justify a runtime shift search, lookahead or gain calibrator. See
`evidence/blocked-pitch/dropout42/source-future55-analysis01/FINDINGS.md`.

## Why the old current-source oracle is not a direct current candidate

`research/blocked-pitch/dropout42/source-oracle54-consumer01` is source-only and
unexecuted. It derives from the separate Capture50+Source51 proposal, not from
the current maintained input. Its one-line substitution `inModel = x` occurs
before both model-gain smoothers and innovation. Correlation and reference then
receive the same `x*x`, making their gain tend to one. The intervention therefore
changes both source prediction and gain history. It cannot isolate residual
prediction alone, and its complete-source assumption can remove fricative/noise
content while voiced. It is a diagnostic, not a production source model.

## Narrow next ablation

The first new source proposal should use the exact current maintained engine
with target-power selection OFF, phasefalse/false and the original complete
common-rolling definition set. Keep all tracker/capture/target/gain/voicing
calculations literal. After the original gain calculation, change only the
input to the innovation predictor in an explicitly guarded diagnostic role:

```cpp
const double predictorInput = diagnostic ? input[channel] : inModel;
const double predicted = voicedWeight_ * state.modelGain * predictorInput;
```

`inModel` remains the actual source-table prediction for gain adaptation and
raw-source observations. The target/periodic expression remains literal.
Protect source/target table bytes, reads, phases, capture/retune/entry clocks,
tracking, `w`, correlation/reference and `g` exactly against the OFF role.
Only innovation and dependent wet/output quantities may change.

The observer must distinguish the original source read from the predictor
actually used; an old reread-stem assertion that assumes the original predictor
would fail intentionally. Do not relabel its old check as passing. Add an
explicit role-aware recurrence witness using the original Float narrowing,
and retain raw original source reads independently. A default-OFF bridge must
remain exact across all original output and observer fields.

Use existing DSP Lab capture and listening-page mechanisms, plus the existing
VoxShift actual-Float controls and full original04/06 transport. Before any
natural audition, use a separately reviewed stationary periodic null and a
fixed changing-envelope/noisy known-F0 witness to verify the intervention and
its loss-of-residual limitation. Use both original FP policies; retain all
levels/peaks, finite/safety/coverage outcomes and unqualified cases. No threshold,
support, alignment, normalization or loudness fit should be selected from the
new result.

Interpretation must remain conditional:

- If output-only predictor substitution reduces pulses while the target and
  gain trajectories are exact, source-prediction/residual interaction is
  implicated. It still does not establish a usable residual estimator.
- If it still pulses, inspect the unchanged periodic component and generation
  handoff next. An output-only periodic/innovation stem audition can separate
  those paths while keeping the internal state trajectory unchanged.
- If the old total-input oracle is later ported as a separate role and behaves
  differently, that contrast identifies a contribution from gain adaptation
  or its interaction with prediction. Keep it separate from the narrower role.

Do not revive the earlier unconditional fresh-entry generation substitution:
it changed still-audible partial-release transitions and retained regressions.
Any later handoff policy needs a controlled fixed-phase/known-partial witness,
actual source/target continuity observations and natural listening; a lower
peak or shorter model history is insufficient.

This document authorizes no compilation, render, integration, install or
restart. Root owns the next source/execution plan and coordination.
