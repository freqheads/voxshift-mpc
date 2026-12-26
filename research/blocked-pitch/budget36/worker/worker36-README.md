# worker36 standalone analysis-component prototype

This is an isolated, optional **analysis component**, with the actual VoxShift
`AdaptiveVoiceTracker`; it does not modify a plugin, render audio, move synthesis
to a worker, or establish complete-callback timing, audible quality, added audio
latency, or a device deadline result. No performance modes were run by INV066.

The focused native command and its result are recorded in
`worker36-native-check.json`; compiler and check output are in
`worker36-native-build.log` and `worker36-native-check.log`. The command uses the
28 definitions in `build36.json` role `zero`, the isolated DSP Lab include tree,
the actual workspace VoxShift headers, the actual SDK framework header and -O2.
No fast-math, reassociation, or explicit contraction override is added. The
initial missing-standard-include invocation failed before compilation; the final
record uses the same explicit SDK libc++ include as the existing native builds.

Commands (execute performance modes only in the coordinator's qualified window):

```
/private/tmp/voxshift-budget36/worker36-native --check
/private/tmp/voxshift-budget36/worker36-native --sync 10 > sync.jsonl
/private/tmp/voxshift-budget36/worker36-native --async 10 > async.jsonl
```

Both benchmark modes use the same precomputed, already-filtered-domain mono
stream: 0.2-amplitude 220-Hz sine, 110.5-Hz sine, then exact zeros, in callback
thirds. They do not include analysis filters or pretend that these signals are
private/real vocal fixtures. The callback is fixed at 44,100 Hz / 128 samples.
Every startup callback is retained; there is no timing warmup or fitted overhead
subtraction. `CallbackCadence::wait()` is outside each `measure_batch(...,0,1)`.
All output/formatting happens after timing, into preallocated rows.

Ownership and lifecycle:

* Each request owns 128 doubles, zero-based sourceBegin and reset epoch. Each
  response owns a trivial, immutable `AdaptiveVoiceResult`, sourceEnd exclusive,
  source origin, epoch and discontinuity identity. No sample/state pointer crosses
  the queue. The callback never reads the worker's live tracker.
* The bounded worker owns a move-only Processor by value. Because the actual
  tracker is nonmovable, Processor privately and uniquely owns its setup-prepared
  tracker through `unique_ptr`; that pointer never escapes. All tracker history
  is allocated during suspended setup. Actual tick/reset are noexcept APIs.
* Each worker job configures RNE and actual SDK `mpc::ScopedDenormalsOff` inside
  the worker, then restores the calling worker FP control state. Prepare also
  uses that policy. Job clock reads remain inside the reported job wall cost.
* Start, stop, join, discard, construction and destruction are suspended/control
  operations. Neither benchmark callback creates/joins a thread, waits, locks,
  retries submission, allocates storage or drains without a fixed bound.
* Reset epochs must strictly increase for every logical reset or worker restart.
  `Consumer::reset` rejects same/older epochs without erasing ordering. On epoch
  exhaustion, stop/join/discard all retained transport state and construct a new
  stream/consumer identity; never reuse an epoch while any prior incarnation can
  publish or remain queued. Source positions may restart only with a new epoch.
  Start alone does not flush transport queues. `--check` intentionally retains
  an old response across a real worker stop/start and proves epoch rejection.
* Input capacity is 2, output capacity 4, idle polling 100 microseconds. A dropped
  input block makes the next accepted request's sourceBegin noncontiguous:
  Processor resets both actual trackers rather than concatenating the gap.
  Epoch changes also reset. Any reset detected inside tick discards the invalid
  source sample, moves origin to the next source position and publishes a new
  discontinuity serial. Worker discontinuities survive a dropped notification
  through the response's repeated origin/serial metadata.

The consumer checks epoch before other evidence, source future/order, internal
clock mapping, evidence clocks and monotonic origin/discontinuity identity. It
rejects source-progress lag over **128 samples**. Every view rebases available
evidence ages on current source progress, not wall time or the last read packet.
Confirmed YIN expires above **157 source samples** (128 progress + actual
29-sample estimate cadence); provisional crossings expire above their own
candidate period, as in the existing local policy. These are explicit prototype
policies, not established quality acceptance bounds. Selected `updated` is
derived from detached evidence identity, rather than replaying the packet flag.
Held packets become unavailable during starvation; a smaller measured callback
cost with reduced voiced coverage is not a quality win.

JSONL contains raw callback wall, release lateness and completion-minus-deadline
observations for this component; source/result age, selection/confirmation,
submission/drop/stale counters and coverage; received job cost and cumulative
job wall cost. Callback `process_cpu_interval_ns` is **whole-process CPU**, not
callback-thread CPU: async worker overlap can be charged in those intervals.
Summary whole-process CPU also includes worker start/stop and final control drain.
Neither is labeled thread CPU or complete-plugin CPU. Job wall cost is a separate
quantity. The final drain waits only on the suspended control path and submits no
extra analysis input. Output drops can hide a final cumulative response, so
`worker_job_cost_complete` explicitly reports whether observed cumulative jobs
equal transport processed jobs. Per-row job/FP/allocation observations describe
the last received response in that row; they are not a full trace when multiple
responses arrive or are dropped.

`--check` passed 360 field-complete semantic snapshot hashes against synchronous
analysis of the identical stream (including unvoiced/quiet samples), plus
gap/epoch/internal reset equality. Checks include real voiced/provisional
positives, source-clock age advancement, stale/future/order/malformed rejection,
YIN/crossing expiry, starvation, old-epoch same-evidence-index rejection, retained
old responses after restart, and monotonic-reset rejection. It runs actual jobs
under inherited downward rounding and checks in-job RNE plus restored caller FP
control. The C++ allocation hook's deliberate allocation/deallocation positive
control works; worker and synchronous jobs and callback transport/view operations
observed zero C++ new/delete. This hook does not intercept C malloc/free or prove
the absence of every possible platform operation. Correctness rendezvous sleeps
are deliberately CONTROL-only, never the benchmark callback implementation.

Next gates belong to the coordinator: freeze/hash all bound headers, cross-build
ARM, run paced sync/async in a coordinated quiet window, compare coverage/ages as
well as callback tails and process CPU, then design a separate quality-qualified
integration boundary. The current engine's live-tracker guidance is incompatible
with simply plugging this worker into production. Full synthesis/audio behavior,
automation, stereo policies, reset races and device scheduling remain unqualified.
