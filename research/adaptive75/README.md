# Harmonic proposal verification

The [completed report](../../evidence/adaptive75/REPORT.md) and
[all-case scalar summary](../../evidence/adaptive75/summary.json) record the
924-capture screen. The candidate reduces false lower-pitch choices, but
transition and availability gates still fail. It remains research-only and
disabled; no installed plugin or shipping default was changed.

The guard verifies the final harmonic proposal against actual filtered-analysis
samples and restores the earliest eligible selection when evidence is
insufficient. The source plan and hypothesis retain their pre-execution
creation status and immutable input hashes; they are not current qualification
claims.

Read the [prospective hypothesis](HYPOTHESIS.md) and [API contract](API.md).
The immutable74 baseline, its [failed screen](../../evidence/adaptive74/REPORT.md)
and all earlier failures remain unchanged. The new guard may veto original71
proposals; preserving known-wrong winner outputs is not an acceptance objective.

Unique source and its baseline-relative patch are:

- src/AdaptiveVoiceTracker.h
- AdaptiveVoiceTracker.h.patch
- source-plan.json

Shared delay/interpolation/scoring mechanisms belong in DSP Lab. The execution
plan must bind the immutable published source supplying
dsp_lab/runtime_period_residual.hpp and prove the complete include inventory.
This experiment declares an explicit composition of64 unchanged runtime58
headers, the historical parabolic helper from316 and the new residual header,
with three fresh installations and per-header origins;
the composition is not presented as a published whole-tree commit.
No sibling-source fallback or production dependency upgrade is introduced.

The mechanically derived metadata probe preserves all227 original observation
fields and complete curves and adds a separate local proposal JSONL file.
Source-generation controls run without a compiler or DSP:

    .sdk-tools/continuity50-env/bin/python -I -B research/adaptive75/test_observer75.py -v

`audit75.py` checks every recorded proposal against the full tracker clocks,
decisions, support observations and counters. Its six authored accounting
tests cover accepted/refused/vetoed routes, missing and duplicate records,
mixed-case nonproposal mutations, unavailable scores and no-proposal geometry:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive75/test_audit75.py -v
```

`qualify75.py` exposes separate `prepare` and `execute` phases. Preparation
generates no tracker capture or executable. Execution requires the exact
independently reviewed plan hash and fresh output paths:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive75/qualify75.py prepare \
  --cohort full --shared-install .sdk-tools/adaptive75-shared-install.json \
  --output evidence/adaptive75/new-plan
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive75/qualify75.py execute \
  --plan evidence/adaptive75/new-plan/plan.json \
  --reviewed-plan-sha EXACT_REVIEWED_PLAN_SHA256 \
  --output evidence/adaptive75/new-run
```

The installation manifest is a local setup record with `base`, `parabolic`
and `extension` entries. Each declares the fresh package's `toolchain()` and
`cpp.get_include()` results; the latter two also identify their header path,
SHA-256 and byte size. The adapter requires the exact 58/316 origins and a
published immutable residual-helper commit, then verifies the complete
historical inventory and additive composition. See the
[origin correction](../../evidence/adaptive75/HEADER_ORIGINS.md).

Reproduction also requires the matching local historical scalar archives
identified by the plan. They are not bundled into Git. Prepare a fresh plan
after checking out matching source; completed runs remove their duplicate
source/header exports. No separate 17-signal screen ran: its designed cases
were included in the full 154-signal screen under both FP policies.

The three roles bridge literal71 to its sealed observations, guard OFF to74,
and guard ON to both references. All five streams retain their per-frame
accuracy and response masks. Absolute pure-null failures, truth-active gaps,
unavailability, cold prefix, body/tail behavior and every failure remain
visible. Quality failures continue through the fixed cohort; hard protocol
failures preserve an incomplete result. DSP Lab owns temporary runtime
workspaces, and the whole execution is bounded to 1,200 seconds.

After completion, `summarize75.py` publishes finite scalar counts, bounded
failure indices and provenance, excluding full traces, curves and JSONL:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive75/summarize75.py
```

This guard adds no output queue or independently extended readiness. It cannot
make an original71/74 proposal arrive earlier. No tracker-only source or result
establishes complete-engine sound, natural-vocal continuity, callbacks under
concurrent project load, hardware loading, monitoring latency or zero misses.
