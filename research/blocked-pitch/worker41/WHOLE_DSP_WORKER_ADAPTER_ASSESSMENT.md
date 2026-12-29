# Source assessment: a whole-DSP worker in the actual adapter

Status: prospective source review only. No implementation, build, measurement,
device change or production selection follows from this document. Keep this
proposal separate from changes to the DSP's signal or pitch-tracking behavior.

A single effect-owned worker could move the serial rolling renderer off the
host callback while adding a fixed 128-frame queue: **2.902494331 ms at 44.1 kHz**.
It would add scheduling and copies, not reduce the renderer's arithmetic or
reserve CPU capacity. It helps only if the worker finishes every source block
before that block's declared playout point under the actual project load.

## Distinguish the observed symptom first

In the current source, `VoxShift::processWithBypass` calls `engine_.tick` for
every sample even when the plugin's Bypass is enabled. The rolling engine
smooths the bypass value and selects dry output at its final mix, after pitch,
model, resampling and drive work. An internal Bypass that removes audible gaps
does not by itself prove CPU deadline misses. A wet-signal discontinuity can
disappear while the expensive processing continues. MPC insert bypass may skip
the plugin entirely; that is a different observation.

The source does not establish which bypass the user selected or classify the
reported gaps. A worker preserving exact output will also preserve a signal
defect already present in the serial output. Diagnose signal discontinuities
and real missing/late delivery separately.

Relevant code: `VoxShift.cpp:666–735`, `LowLatencyVoiceEngine.h:1522,1655`.

## What the completed component establishes

The existing ten-oracle component exclusively owns a fresh complete SDK
instance on its worker. Its output, control order and lifecycle passed with
heap-staged setup. Its controller waits for each response **outside** simulated
callbacks. It is neither a production adapter nor a paced delivery result.

Its `SdkOwner` uses `host_sim`'s mutable global `g`; serial and worker SDK
ownership are deliberately sequential. Do not place that helper, nested dynamic
plugin loading, or its global host state into the shipping plugin. The native
component's `_Exit` treatment for unresolved disposable-child ownership is
also not a production shutdown strategy.

## Minimum ownership split

| Owner | Required responsibility |
| --- | --- |
| Existing MPC/VST3 frontend | All 13 parameter identities, seven programs, accepted UI controls, exact same-value Link behavior/legacy offset, existing saved-state formats and host notifications. |
| Host callback | Copy every current input sample before writing aliased output; take the existing accepted `vox::Controls` snapshot once; capture reset/configuration/source identity; one receive/one submit attempt; validate and play the due response; meter the audio actually delivered. |
| One effect-owned worker | The selected engine, all its histories/model/phase/filter/control smoothing, and any DSP routing state extracted with it; prepare/reset/render/destruction in explicitly serialized lifecycle phases. No UI or host calls. |
| Suspended lifecycle/control role | Construct heap-owned state/transport, start and qualify readiness, configure latency, serialize queue-role transfer, stop/join/cleanup and report failures. Never enter this role from a live callback. |

Simply calling the current `VoxShift::processWithBypass` on another thread is
unsafe: it reads frontend control state, touches `audioLinkedImage_`, uses the
member engine/reset state and calls `publishMeters`, which invokes host
automation notifications. Extract a small plugin-owned render core while
leaving the ordinary serial path available for exact preservation checks.

Transfer the **already accepted** `Controls` value, including the translated
legacy linked offset. Do not repeat normalized→plain conversions on the worker,
replay parameter gestures there, or write old response values back to the UI.
Such write-back could undo a newer fast knob gesture or Link snap. Program/state
changes stay immediate in the frontend and carry a reset-before-this-source-job
generation to the worker. The previous due job retains its previous expected
generation; a new reset cannot retrospectively invalidate that correct output.

The current save formats store parameters/program/legacy offset, not live DSP
history. Preserve that contract rather than making state saving wait for the
worker. Deferred SDK/VST3 resets become ordered worker commands or flags, not
concurrent calls into the worker-owned engine.

## Smallest bounded audio protocol

Start with **one instance, 44.1 kHz, exactly 128 actual plugin frames per call**,
common rolling/profile3/backend6, hybrid analysis worker disabled. This is an
explicit experiment scope, not a restriction silently imposed on supported
VST3 or MPC hosts. Verify the plugin's actual callback partition first: the ALSA
period does not prove it. A 256-frame host call cannot be treated as two
separately paced 128-frame callbacks; its later output would need a result from
input first delivered in that same host call. Variable-block support requires
its own causal packet/delay design and preservation tests.

Use DSP Lab's existing `BoundedWorker<...,1,1>`/SPSC transport with fixed-size,
owned stereo sample arrays and plain value records. Keep an explicit ledger
containing instance/configuration/stream epoch, monotonic job and source frame,
frame count, reset generation and expected due job. No borrowed host buffer,
mutable control pointer, vector or SDK object crosses the queue.

At each supported callback:

1. Copy current inputs and controls into owned request storage **before** writing
   any old output, including cross-channel alias cases.
2. Make one receive attempt for the exact due previous job. Validate identity,
   status, frame count and complete finite output. The first callback emits the
   declared 128-frame prefix; every later due output is scored.
3. With the prior job accounted for, make one submit attempt for the current
   source job. Record every full/stopped submission as failure.
4. Play the validated block and update output meters/clip state from that played
   audio, including the declared prefix and any explicit failure containment.

A missing/stale/wrong/error result is not silence, a new warmup period, a
successful bypass, or a reason to deepen the queue. Never wait, spin, retry or
render the job synchronously as rescue. A minimal first experiment may latch
failure and close further audio admission until a suspended recovery, with a
declared zero or aligned-dry containment policy. It must count every affected
expected frame/job as failed and keep source time honest. Any seamless recovery
policy is an additional feature with its own preserved failures and tests.

Keep the fixed queue in internal and temporary VST3 bypass paths so dry/wet and
control timing stay aligned. Preserve DSP advancement during internal bypass
unless a separately declared signal/CPU change is qualified. Declare
`128 + underlyingEngineLatency` to the host from quiescent setup; never claim
zero queue at neutral controls while this worker is active. Host insert bypass,
which can stop calls entirely, needs separate resume/epoch behavior and host
latency validation.

## Lifecycle and the known loading hazard

Keep the qualified `prepareHeapStaged` selection. Allocate the large core and
transport objects directly on the heap in setup; do not create large automatic
temporaries or copy a full engine through a thread entry frame. The old native
stack-guard failure must remain retained, and native/ARM stack-frame checks and
controlled small-stack actual-SDK loading remain release gates.

The SDK can call `prepare` lazily, and apply a pending state reset, inside
`Plugin::internalProcess` (`framework/mpc_plugin.h:582`). The current VST3 adapter
also applies deferred resets in its audio entry. Consequently, adding worker
creation/start/stop/join to `VoxShift::prepare` or `reset` is not safe.

Establish explicit callback/lifecycle admission before the SDK's lazy path,
as the existing guarded hybrid entry does. Init/ready acknowledgement and
shutdown/drain/join happen only while both queue roles and host callbacks are
quiescent. Callback-time resets are source-ordered flags. Reject unsupported
lazy lifecycle/configuration/concurrent callback cases before mutation, record
sticky failures, and never publish readiness after failed preparation.

Join only outside callbacks, after every accepted command is accounted for.
Do not detach a live thread retaining freed plugin state, cancel active DSP, or
claim successful cleanup when ownership is unresolved. A finite processor and
safe shutdown must be qualified; the component's watchdog does not supply a
production termination guarantee. Explicit worker FP/denormal ownership and
restoration are required; an SDK callback FP guard does not configure a new
thread.

## Scheduling and publication: current API limits

At setup pin `58b0d3df78611089b80d910fad3a3295360c69d2`, `BoundedWorker` provides
one-shot fixed-size callback queue operations and FIFO processing. Its worker
polls with a default 100 µs sleep, or yields at zero. Neither has a guaranteed
wake time. Increasing polling activity may cost competing tracks CPU; a fast
callback return cannot validate that trade-off.

It does not expose a native-thread handle, priority policy, startup/exit hook,
publication observer or deadline semantics. The callable's processor-end stamp
occurs **before** the response copy and SPSC release publication. It cannot be
called publication or readiness slack.

For a timed experiment, add optional generic release-publication trace support
in **DSP Lab**, with the existing default transport preserved. A safe diagnostic
can bracket the actual release with before/after monotonic samples and publish
an immutable identity-keyed trace through a separate bounded channel. Never
write a timestamp into a response slot after publishing it: the callback may
already be copying or releasing that slot. Treat an interval straddling a
deadline as inconclusive; successful acquire/receive at the declared due point
independently proves that particular response was available. Keep processor,
publication interval and consumption clocks distinct.

Trace/log buffers are bounded and prepared on the heap outside callbacks.
Missing clock/trace rows or overflow cannot become passes. Use the shared
profiling/trace mechanisms with their documented actor roles; `Session`'s
worker-side statistics and file service are serialized, not safe for concurrent
DSP-worker/reporter mutation. Keep file/report work off the callback and out of
the critical DSP worker interval, and retain its whole-process cost. Do not
reintroduce an unqualified installed Host38 profiler.

First measure ordinary inherited scheduling. An optional second contrast can
use PR31's published pin
`a9277c1d4c81fc82f339a5fa2758dcaf3e33e3a0`:
`captureThreadCpuMask`, `discoverPerformanceCpuPool`, and
`ScopedThreadCpuAffinity::restrictTo`. The current setup pin and placement pin
are distinct; a combined experiment needs an explicit published combined pin
and preservation/installation proof.

Only the **effect-owned worker** may restrict its own eligible pool, during an
Init command before accepting audio. Keep its lease alive on that worker and
explicitly restore/reset it in Shutdown/error cleanup before thread exit;
restoring from a later destructor after the target thread died violates the
API's lifetime requirement. Never modify a host callback mask, priorities,
governors or other plugins. Read back masks and record actual CPU/migration
exposure. The API intersects inherited eligibility; it cannot manufacture A76
eligibility if the worker inherited only an A55 mask. A reported preferred pool
is relative to eligible CPUs, not proof of a free or reserved fast core.

Use the whole eligible pool rather than every instance selecting the first CPU.
Still cap each effect at one worker and disable nested analysis workers. This
avoids deliberate singleton concentration, **not** oversubscription: N effects
still create N workers competing with the current project's other work. Any
global admission/broker or shared worker pool belongs in DSP Lab and requires
its own design. No arbitrary instance-count or all-core capacity promise is
supported by the current API.

## Minimum implementation order and acceptance

1. Verify actual callback partition; preserve the user-selected project's loop,
   current instance count, source/settings and transport observations.
2. Extract the plugin-owned render core with the serial path unchanged; qualify
   exact native/SDK/VST3 controls, Link, state, meters, lifecycle and alias cases.
3. Extend maintained shared transport diagnostics as needed, then publish and
   freshly verify the explicit shared pin. Keep all generic queues/scheduling/
   tracing infrastructure in DSP Lab.
4. Add the default-off fixed128 production-adapter experiment and finite
   fail-visible admission protocol. Qualify cold/quiet/re-entry, reset/state,
   format/block rejection, worker failure, setup failure, stop/close and
   multiple-instance survival before device use.
5. Run a prospective paced end-to-end screen with all failures retained, then
   qualify the actual loaded project: synchronous, general-worker and separately
   qualified performance-pool contrasts. No favorable-core or warmup removal.

Keep the existing 44.1-kHz/128-frame callback deadline **2.902494331 ms** and
maximum-cost headroom bound **2.321995465 ms**, plus every worker-ready/audio
delivery and competing-track requirement in [PROJECT_LOAD_PLAN.md](PROJECT_LOAD_PLAN.md).
The generic profiler's `> budget` aggregate is not a substitute for this
campaign's `cost >= deadline` miss rule; retain raw rows and apply the declared
consumer gate exactly. Report callback cost, input-to-publication interval,
worker/whole-process CPU, missing/wrong/stale audio, fixed delay and competing
delivery independently.

The minimum next deliverable is a qualified adapter and observable publication
protocol, not another synchronization-only oracle relabeled as performance.
