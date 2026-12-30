# Observe the unchanged harmonic verifier

The [completed diagnostic](../../evidence/adaptive76/REPORT.md) reconstructs
Adaptive75 without changing any tracker choices. All exact controls pass,
but retained counterexamples reject automatic63-pair and youngest-eight rescue
proposals. Neither the production plugin nor its installed version changes.
No renderer, reference plugin, private recording, hardware timing or listening
comparison ran here. The fixed prospective protocol follows below; its exact
executed README remains in the local plan archive.

Adaptive75 repairs many false lower-pitch selections but still vetoes some
correct weak-fundamental proposals and disrupts confirmation. The question is
whether those vetoes reflect sparse sampling, period-fit error or history that
contains different source segments. Additional offline evidence can distinguish
those explanations without changing a threshold or extending acquisition.

The prospective subset contains31 existing fixtures:12 weak-to-absent cases,
four harmonic-dominance cases, eight genuine octave-change cases, and seven
named weak/pure-tone/noise/silence controls. Both existing FP policies run.
There are62 unchanged tracker captures,62 offline replay executions and four
builds, including both replay builds. All48,488 archived proposals are examined.

The original75 source and probe are copied unchanged. Every complete227-field
trace, complete curve payload, guard JSONL payload and metadata dictionary must
match its archived75 ON role. The offline C++ adapter then reconstructs the
original scores from `analysis_selected` using DSP Lab's existing history,
16-tap/256-phase sinc reader and residual scorer. It independently reconstructs
the original earliest eligible lag and literal fitted period. Exact original
controls must pass before alternative evidence is interpreted.

Each proposal has seven offline comparisons:

- The original32 reference ages.
- A nested63-age grid containing all original ages and31 integer midpoints.
- Every integer reference age from8 through `W-9`, without changing support.
- The original32 grid at long-period offsets−0.5,−0.25,+0.25,+0.5 samples,
  with the short period coupled by the original integer family.

The four chronological eight-pair groups reuse original reads. No extra
waveform is generated. Offset0 reuses the original result. The period offsets
have an explicit physical-domain refusal; they are not clamped to a boundary.
Unsupported/unwritten coordinates and unavailable numerical scores stay
visible. Original32, nested63 and contiguous comparisons retain75's literal
period-domain behavior; no additional original-period restriction is inserted.

Every comparison records raw reference energy and energy per reference pair.
The descriptive analogous keep predicate uses `E > pairs*1e-10` to preserve the
existing1e-5 RMS meaning. A separate field records the literal unchanged
`E >32*1e-10` sum predicate. They are deliberately distinguished for grids
larger than32. The residual floor1e-6 and factor4 remain fixed; no alternative
result affects an actual tracker choice or constitutes an accepted policy.

Prepare and review the plan before executing:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive76/test_diagnose76.py -v
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive76/diagnose76.py prepare \
  --shared-install .sdk-tools/adaptive75-shared-install.json \
  --output evidence/adaptive76/diagnostic-plan01
```

Execution requires the exact independently reviewed SHA and a fresh result path:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive76/diagnose76.py execute \
  --plan evidence/adaptive76/diagnostic-plan01/plan.json \
  --reviewed-plan-sha EXACT_REVIEWED_PLAN_SHA256 \
  --output evidence/adaptive76/diagnostic-run01
```

The900-second whole-run limit includes builds, captures, replay, scalar
analysis and cleanup. The fixed offline ceiling is2,158,621,824 successful sinc
tap accumulations; refusals can reduce actual work. This is an operation count,
not CPU timing or an acceptable callback budget. Cases run serially in DSP Lab
workspaces. Each case removes its dense traces, curves, JSONL, query transport
and replay arrays after retaining scalar summaries and at most eight bounded
witnesses. Source/support/header exports and binaries are disposable; preserve
the source, manifest, scalar failures and cleanup receipts before removing them.

This diagnostic can motivate a separate default-off candidate. The original
154-fixture/two-FP gates remain mandatory, followed by complete-engine sound,
vocal/listening, format/loading and concurrent hardware deadline qualification.
No newly defined descriptive count replaces any failed75 acceptance gate.

See [API.md](API.md) for transport, units, controls and failure behavior.
