# Current-predicate and confirmation-gap diagnosis

This is a **diagnostic study of the unchanged Adaptive71 tracker**, not a new
selector, confidence policy or sound-quality pass. It investigates the exact
predicate preventing weak-fundamental recovery at 48 kHz and the remaining
confirmation interruptions in a noisy 44.1 kHz control. Adaptive71/72 failures
and unqualified production, listening and deadline gates remain unchanged.

The completed [42-capture diagnostic report](../../evidence/adaptive73/REPORT.md)
and [reviewed scalar summary](../../evidence/adaptive73/summary.json) record the
observed rejection and confirmation-gap causes. Passing those diagnostic
checks does not qualify a new selector or repair the audible signal.

## Fixed controls

Seven existing Adaptive71 inputs are reused byte-for-byte: the original weak
110 Hz/dominant-fourth case, both 48 kHz weak-110 phase controls, noisy and
noiseless weak-110-to-physical-440 transitions at phase 0.37, and physical/pure
440 Hz nulls at both rates. All use fixed 128-frame partitions and the existing
70 Hz–15 kHz analysis feed. Authored truth is never sent to the tracker.

Under production and disabled contraction, the roles are Adaptive71 OFF,
uninstrumented Adaptive71 ON and passively observed Adaptive71 ON. This makes
six builds and 42 captures. The observer adds no DSP state or policy, and its
extra shared fitting calls do not constitute a CPU measurement.

## Exact observation requirements

`observer73.py` mechanically derives `probe73.cpp` from the unchanged probe71.
All original 227 field expressions and complete curve records remain. The
post-tick observer in `policy73.hpp` reads the actual publication and uses the
same immutable DSP Lab C++ three-point-fit helper with its supported bounds.

Before interpretation, OFF and uninstrumented ON must match their sealed parent
payloads. Observed ON must match uninstrumented ON in every original field and
complete curve byte. Each diagnostic publication is paired by source/estimate
clock; reconstructed original period must exactly equal the measured OFF
period. Predicted chosen lag, period and confidence must exactly equal the
measured uninstrumented ON result. A mismatch is an inconclusive diagnostic
failure, never repaired by a tolerance or fitted alignment.

The observer records independent predicate outcomes and first effective exits
separately. Original integer eligibility differs from Adaptive71's added
nonnegative-center condition. Qualified fitted scores are inapplicable after a
short-fit abstention. A later candidate can satisfy the conjunction after an
earlier candidate already won; that is a hypothetical `would_accept`, not an
actual reached acceptance. Longer-trough fit statuses are diagnostic only and
do not replace Adaptive71's raw-center comparison.

Every confirmation withdrawal is counted by current selection voicing,
confidence and stability conditions, with the source-order effective cause
reported separately. Crossing conflict is recorded but cannot alone veto the
declared stable-YIN preference. Unexpected withdrawals between publications or
with no explained current gate remain visible. At most twelve witnesses per
category retain score triplets and previous/current/next publication context;
those examples do not prove all-gap causation without the complete counts.

Confirmed-gap timing separates the unconfirmed prefix before first availability
from later available-to-unavailable runs. A later run ends at the next available
frame or the transport end. Counts, total duration, maximum duration and right
censoring are explicit. Body and appended-tail projections clip intervals and
distinguish runs starting there from overlapping runs; overlap counts are not
additive. An unconfirmed tail is not an active-body continuity failure, and a
never-acquired case is not a zero-gap quality pass. First availability does not
by itself establish correct pitch. The independent in-memory checks are:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive73/test_gap_accounting73.py -v
```

## Runner API

Use the separate tools316 environment and archived runtime58 inventory from
the Adaptive71 research setup:

```sh
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive73/diagnose73.py prepare \
  --output evidence/adaptive73/new-plan
.sdk-tools/continuity50-env/bin/python -I -B research/adaptive73/diagnose73.py execute \
  --plan evidence/adaptive73/new-plan/plan.json \
  --reviewed-plan-sha REVIEWED_PLAN_SHA256 \
  --output evidence/adaptive73/new-run
```

Both directories must be fresh. Freeze and review the prepared plan before
using its printed SHA-256. Preparation does not compile or capture. Execution
is serial with a 600-second whole-run bound and narrower child limits. DSP Lab
owns transport and temporary source/build/data workspaces. Full traces, curves
and diagnostic JSONL are removed per case and on failure. Only scalar counts,
hashes and bounded diagnostic witnesses survive.

The result can identify a current predicate or retained ambiguity. It does not
authorize a threshold change, an older-frequency anchor, default promotion,
installation, a listening result or zero callback misses. Any later candidate
needs a separately frozen policy and the full acceptance controls.
