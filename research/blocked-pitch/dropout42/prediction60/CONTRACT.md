# Output-only innovation-predictor diagnostics

This is an isolated diagnostic on exact maintained engine input SHA-256
`2cd820ee369c8d115713b16988a8322a5d155863c72ef41aa3136df90ecb4b3e`.
It is not a fix, production source model or release candidate. No earlier
source-clock, generation, phase or target-power proposal is combined with it.

`VOXSHIFT_TEST_INNOVATION_PREDICTOR` selects exactly:

| Value | Innovation prediction before existing overrides |
| --- | --- |
| `0`, default | Original literal `W * g * inModel` |
| `1` | `W * g * input[channel]` |
| `2` | `W * input[channel]` |

Only the binding of `predicted` changes. Both original source reads and their
blend into `inModel` execute unchanged. Correlation/reference smoothers and
model gain continue to use that actual table prediction. The periodic term
remains literal `W * g * outModel`, followed by the existing separate Float
narrowing. Tracker, voicing, source/target construction, phase, generation
selection, capture/retune, gain laws, Drive/Mix/Output/Bypass and safety/identity
overrides are unchanged.

The nonzero diagnostics require explicit test access and the known common
rolling profile3/backend6/paired1/heap1/no-hybrid composition with ordinary
tables/reads. The executor must additionally bind all original 32 definitions,
the exact runtime/tools, rate/block, controls and inputs. A baseline role uses
the unchanged maintained header with explicit macro0. No fourth vocal role is
needed merely to compile the derivative's default branch.

The source expression for macro0 is literal inside its preprocessor branch;
no diagnostic state is added to the engine. No output queue, lookahead, runtime
allocation, quality parameter, automatic policy or dependency-pin change is
introduced.

## Observation

The source-derived observer keeps the original 169 trace columns in order and
adds a separate `.prediction60` sidecar. Every traced frame writes five native
Float64 values:

`frame, original_predicted_l, used_predicted_l, original_predicted_r, used_predicted_r`

These predictions are explicitly read-only **pre-override reconstructions**
from the observed W, gain, original source read and sanitized current input.
They are not shadow engine state or post-identity effective predictions. The
same helper reconstructs the role-specific periodic/innovation pair, applies
the original finite/64 guard and mode0 identity override, and compares the
separately narrowed Float stems to the actual engine. Source/target reads remain
independently observable. Metadata records the actual compile selector and five
sidecar columns. Bypass metadata reports the actual initial value.

For the fixed natural cohort, only six old169 fields may differ between roles:
innovation L/R, wet L/R and final output L/R. Every periodic sample, source and
target table byte, actual gain/statistic, read, coverage mask and state/clock
must remain exact. Safety counters remain zero and the role-aware reread proof
must pass. Macro0 complete PCM/common169 and metadata with only the two new
keys removed must bridge the retained exact baseline within its FP policy.
TRACE0 and TRACE1 complete PCM must agree within each role.

## Fixed functional controls before interpretation

The separately reviewed executor will declare all captures in advance. Its
primary cohort is original04/06 full natural transport at 44.1 kHz, 128 frames,
Deep House Pitch/Formant controls, Drive0, Mix100, Transpose, Link/Bypass off,
phasefalse/false and production FP; three roles times two clips times TRACE0/1
is twelve captures and six builds. Private vocal data stays on the Mac.

The same frozen binaries also exercise identity Pitch/Formant, Mix0 and Bypass
contracts. The identity guard must override either predictor to raw audio.
Mix0 and fully bypassed output must retain the existing final-chain behavior;
changing hidden innovation does not authorize changing dry output. Metadata
and checks must reflect actual Float controls rather than rounded displays.

Controlled stationary and fixed 5 Hz amplitude-modulated 220 Hz harmonic
fixtures preserve known source frequency and full declared transport. The
prospective measurement interval is [0.6,1.8) seconds: six AM cycles, 264 input
cycles and 132 octave-down target cycles. Compare periodic/innovation energies,
their signed cross term, wet energy and separate-Float narrowing residual over
the complete interval, with no gain/phase/delay fitting or selected support.
These diagnostic controls are distinct from the twelve vocal captures and
must be counted explicitly in the final execution plan and grant.

The actual executor/plan hash requires independent review before any compile
or capture. DSP Lab owns Float transport, workspaces, process bounds and
provenance through existing thin VoxShift adapters. Retain completed hashes,
metadata, scalar failures and all unrun ordinals before cleanup. Preserve
original files, frozen failures and listening sessions; do not inspect keys.

## Interpretation limits

Current-input prediction can absorb consonants/noise while voiced and can
change the residual balance even though pitch/model state is exact. A smoother
or quieter result is not a shippable algorithm. If pulses decrease with exact
periodic/gain trajectories, residual prediction/interaction is implicated; a
working causal residual estimator remains separate work. If pulses remain,
periodic generation/voicing/handoff requires further isolation.

These observations do not measure callback deadlines or hardware behavior.
No compilation, render, integration, installation, restart or public release
is authorized by this source contract itself.
