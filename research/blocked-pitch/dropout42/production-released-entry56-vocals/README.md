# Clean entry56 full-vocal qualification

This adapter compares the current clean 70 Hz / 15 kHz engine with the minimal
two-site fully released entry fix. It has no APPLIED48, capture50, source51,
phase54/55 or additional shared phase solver. The existing 31-line heap setup
repair and actual rolling settings remain intact. The production headers are
copied unchanged into isolated builds; only the candidate header is overlaid.

The Python transport/tools pin is `3160e600016fb92effabd4c3dd222598dac817c8`.
The actual DSP runtime is separately frozen at
`58b0d3df78611089b80d910fad3a3295360c69d2`, with all 65 header hashes from
`handoff48-plan03`. The adapter never substitutes the installed tools package's
C++ headers. The plan retains its own current-source and runtime snapshots.

Only the complete original local04/local06 inputs are declared, with their
original accepted normalized and physical Drive0 controls, 44.1 kHz / 128-frame
callbacks, zero suffix and framing. Historical 80 Hz / 10 kHz captures supply
only fixture/control identities; their output does not substitute for this
current-source comparison. Unit checks under both FP policies are separate;
this bounded full-vocal cohort uses production arithmetic.

The thin friend observer retains the original public 97-field observation
names and appends pre-tick state, clean current/previous generation geometry
and read witnesses, giving 169 fields. It reads the existing selected Sinc
policy without mutating engine state. After the tick's final blend-position
increment, `min(1, position/length)` equals the blend weight used for that tick.
The clean current tracker lacks the historical refined-global-minimum member.
That named column is quiet NaN, explicitly marked unavailable in metadata and
checked as unavailable; no integer value substitutes for it. Authorized syntax-only
checks of both updated TRACE1 roles passed without executing audio.

The observer uses that weight and verifies exact reconstructed Float periodic
and innovation stems against the actual engine stems for these nonidentity
controls. TRACE0/1 complete output equality is mandatory for each role.

At every accepted birth, a scratch sidecar records four native uint64 values
(frame, current generation ID, table size, current index), then the literal
current L source/target and R source/target Float tables. Complete sidecar byte
hashes and sizes must match between baseline and fixed engines. Source tables,
target tables, current geometry, tracker/global/capture/model/voicing fields
and the accepted-birth mask are protected. Previous selection, its selected
old-generation/read consequences, gain histories and dependent audio have an
explicit change budget.

Every accepted birth is classified using the exact pre-tick cycle-valid bit
and residual weight. For this no-external-guidance path, an intervening
invalidation makes the tick unvoiced/ineligible and cannot accept a capture;
the residual weight changes only after capture. These pre-tick values therefore
equal the predicate state at an accepted capture's entry. The candidate must
self-pair only when cycle validity is false and the weight is exactly zero.
Every strictly positive residual, with no tolerance or duration threshold,
retains the baseline/pre-current generation. Actual natural minimum positive
weights are reported; the separate unit probe covers an injected 1e-12 case.

All actual model entries and their first 128 samples, complete body/suffix/
transport levels, original fixed contexts and the union of both roles' peak
and entry contexts survive as scalar evidence at identical frames. Gain and
audio differences can propagate after a changed full-release entry; partial
entry output is not falsely required to erase that prior state history.
No gain, phase, polarity, delay fitting, normalization or limiter is used.

The current plan03, prepared for root review, is:

`evidence/blocked-pitch/dropout42/production-entry56-vocals-plan03/plan.json`

SHA-256: `96d881a758999b4c1827387f29d0e518b8d5f1d1edf1ad198761f5d988cd12db`.
Plan01 remains unexecuted. Plan02/run01 retains its failed TRACE1 compile and
exact source copies. Plan03 copies and hash-verifies its probe
inside the DSP Lab workspace before compilation and dependency proof.

Run only after root review, inside DSP Lab's `audio_workspace()` and
`run_case(..., timeout=360, capture_output=True, text=True)`:

```text
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/production-released-entry56-vocals/vocals56.py execute \
  --plan evidence/blocked-pitch/dropout42/production-entry56-vocals-plan03/plan.json \
  --reviewed-plan-sha 96d881a758999b4c1827387f29d0e518b8d5f1d1edf1ad198761f5d988cd12db \
  --output evidence/blocked-pitch/dropout42/production-entry56-vocals-run02
```

Four serial builds have 30-second bounds; eight serial captures have 60-second
bounds. The full outer limit is 360 seconds and core dumps are disabled.
DSP Lab workspaces delete binaries, private audio, full traces, raw table
payloads and temporary context timelines, including failed attempts. Durable
output keeps hashes, settings, commands, failure evidence and scalar results.

A passing cohort establishes these current-source invariants and measured
signals. It does not establish that all pulsing is fixed, provide true-F0
labels, qualify listening or CPU/deadlines, or authorize installation. Native
wrapper, ARM/MPC, concurrent-project and load-crash checks remain separate.
