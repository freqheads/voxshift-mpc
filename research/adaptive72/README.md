# Model eligibility near the low-note boundary

This is a separate experiment following the
[Adaptive71 tracker and renderer measurements](../../evidence/adaptive71/REPORT.md).
The [source hypothesis](HYPOTHESIS.md) defines the default-off render-floor
policy. It keeps the 110 Hz entry threshold and requires current confirmed
evidence while using a separate prepared release threshold after entry.

The purpose is to reduce repeated model release and recapture when an accurate
low-note estimate fluctuates around the entry boundary. It does not modify the
tracker, relax confidence, retain a previous pitch, add an output queue or filter
the audible signal. The original Adaptive71 failed transition checks remain
failed and are not replaced by this gate experiment.

## Source API

The isolated [engine header](src/LowLatencyVoiceEngine.h) accepts
`VOXSHIFT_RESEARCH_RENDER_FLOOR_HYSTERESIS=0` or `1`, with `0` as the default.
The first trial restricts ON to synchronous common rolling/profile3/backend6.
Prepare computes the release threshold from the existing 35-cent stability
band. Reset clears eligibility, so cold entry must meet the configured entry
threshold again. Loss of current confirmation also clears eligibility.

The research-only `renderReleasePitchHz() const noexcept` query returns the
prepared release threshold. Read it at a suspended boundary. The existing
`renderRoute().minimumPitchHz` remains the configured **entry** threshold.
Observers must use the release threshold when evaluating continued eligibility
after entry; a confirmed estimate below entry is not automatically a violation.

## Qualification scope

The first engine comparison keeps Adaptive71 tracking ON in every
role and changes only the floor policy. It uses the original twenty inputs,
six weak-to-absent transitions and two genuine 110-to-440 transitions at
44.1 kHz/128 frames. Literal, candidate OFF, candidate ON without observation
and candidate ON with observation run under both FP policies. All output
comparisons remain unfitted.

The producer's legacy earliest-lag comparison can therefore be false in every
role, including floor OFF. It records the existing harmonic rerank. Treating
that marker as a floor-policy failure or as proof of an inert gate would be
incorrect. Upstream tracker evidence must remain unchanged across gate roles.

Current model activity also differs from a retained table or positive release
weight. Report the valid/eligible/voiced active model separately from old-table
release and nonzero periodic samples.

The 28-input comparison includes cold 65 Hz, gaps/silence and ordinary octave
changes. It does not cover an already eligible 110 Hz voice stepping below the
release band or exact entry/release equality and adjacent representable values.
Those are separate required tests, along with reset/reprepare, actual vocal
continuity, plugin-format loading and concurrent-project callback deadlines.
Keeping a model active longer can increase work; fewer withdrawals are not a
CPU or listening acceptance result.

Execution status and retained results are recorded separately from the source
creation plan. The shipping defaults and installed plugin are not changed by
the research sources.

The [completed experimental report](../../evidence/adaptive72/REPORT.md) records
224 captures with all 1,120 inherited protocol/safety checks and 1,232 adapter
checks passing. It retains the remaining model interruptions and unqualified
listening, CPU and release gates. These results do not override Adaptive71's
failed transition checks.

## Runner API

[`engine72.py`](engine72.py) reuses the unchanged Adaptive71 engine executor
with explicit policy hooks in an isolated Python process. It binds both the
executor and adapter identities. It adds the metadata-only
[`observer72.cpp`](observer72.cpp), retaining the original 169 expressions and
audio-processing loop. The producer reports the actual prepared release
threshold; the policy checks do not recompute it in Python or fit a tolerance.

Use the declared DSP Lab tools316 environment and runtime58 inventory described
in the [Adaptive71 runner guide](../adaptive71/README.md):

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive72/engine72.py prepare \
  --output evidence/adaptive72/new-plan
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive72/engine72.py execute \
  --plan evidence/adaptive72/new-plan/plan.json \
  --reviewed-plan-sha REVIEWED_PLAN_SHA256 \
  --output evidence/adaptive72/new-run
```

Both directories must be fresh. Review the prepared plan and use its printed
SHA-256. This experiment additionally requires the matching local Adaptive71
parent plan/result/case ledgers, whose identities are verified before capture.
Those local archives are not distributed as public evidence.

The driver preserves the original 600-second whole-run bound and child-process
limits. DSP Lab owns process transport and temporary workspaces. The adapter
keeps only scalar counts, hashes and bounded frame indices; generated audio,
trace matrices, tables and curves are removed after each case, including on
failure. Follow the report's cleanup/reproduction notes when historical
duplicate source snapshots have been removed.
