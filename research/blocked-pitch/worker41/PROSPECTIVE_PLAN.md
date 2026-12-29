# Worker41 offline component plan

Status: prospective source/component work. Root approved native functional
correctness after reviewing the concrete plan/source; no CPU, callback deadline,
publication-slack, device, integration or release acceptance is authorized by
this plan. The first prototype remains unplaced.

## Objective and fixed contract

Exercise one persistent DSP Lab `BoundedWorker<Request, Response, Processor, 1,
1>` around a fresh complete VoxShift SDK instance in a standalone test host.
The worker exclusively constructs, prepares, calls, resets and closes that
instance. This is a component ownership/PCM experiment, not a production
wrapper implementation. A production adapter must retain the SDK/host boundary
on its supported owner and marshal only engine work and detached diagnostics.

Use 44,100 Hz and whole 128-frame stereo jobs only. Source output is shifted
by exactly 128 frames: first 128 frames are declared zeros, then every serial
output frame, including the final block returned by one explicit drain receive.
This queue adds 128 / 44,100 = 2.902494331 ms; it is not a sub-2-ms result.
The underlying synchronous rolling library must declare zero queue delay,
UID `0x467a6852`, 2 inputs/2 outputs, 13 parameters and seven programs.

The original serial SDK reference finishes and closes before worker startup,
because the existing host helper contains mutable global `g`. While the worker
SDK is live, no controller operation touches `g`, the instance or its buffers.

## Concrete interfaces

The prototype owns these VoxShift-specific records; generic queue, lifecycle,
clock and scheduling behavior stays in DSP Lab.

```cpp
enum class Command : std::uint32_t { init, audio, shutdown };
enum class ActionKind : std::uint32_t { set_parameter, set_program };
struct Action {
    ActionKind kind{};
    std::uint32_t index{};
    float normalized{};
};
struct Identity {
    std::uint64_t episode{}, configuration{}, job{}, source_frame{};
    // Declared ordered SDK-reset action generation, not an observed engine epoch.
    std::uint64_t reset_action_generation{};
};
struct Request {
    Command command{};
    Identity id{};
    std::uint32_t frames{}, action_count{};
    std::array<Action, 16> actions{};
    std::array<std::array<float, 128>, 2> input{};
    bool in_place{};
};
struct Response {
    Command command{};
    Identity id{};
    std::uint32_t frames{}, status{};
    std::array<float, 13> accepted_parameters{};
    std::array<std::array<float, 128>, 2> output{};
    // Explicit shared ThreadClock samples: processor entry and return only.
    dsp_lab::profile::Stamp processor_begin{}, processor_end{};
    // FP control state and actual thread observation are detached value fields.
};
struct Processor {
    // Allocated before transport construction, never moved after prepare.
    std::unique_ptr<WorkerState> state;
    bool operator()(const Request&, Response&) noexcept;
};
```

The controller supplies the library path in immutable heap-owned WorkerState
before moving the unprepared Processor into BoundedWorker. Request/Response
must be trivially copyable and nothrow default constructible. Initialize every
record and serialize/hash explicit fields or complete audio, not struct padding.
No raw host-buffer or mutable UI-state pointer crosses the transport.

Init performs the existing helper's complete load/program/control/prepare
sequence on the worker and returns explicit ABI/latency/FP readiness. No hidden
audio preroll. Init/Shutdown are control messages with no audio-frame identity;
they use the same queues only while audio callback actors are suspended.
Shutdown closes and releases the SDK instance on its worker before stop/join.
Processor errors are explicit errored responses where possible; an unexpected
exception is caught by the noexcept callable and must fail the run.

Audio applies each action in its original recorded order, then processes owned
input buffers and returns owned output/readbacks. A program reset action uses
the original setter/program sequence rather than blindly reapplying all eight
controls. The reset generation belongs to the current job; it never invalidates
the identity of previous due playout. Actual internal resetEpoch is unavailable
through this SDK boundary and will be reported as unknown.

## One-credit callback protocol

The heap-owned harness has one request, response and temporary stereo buffer,
preallocated per-callback diagnostic records, a monotonically increasing job ID,
and at most one in-flight audio credit.

1. Callback zero copies all input before any alias overwrite, returns exactly
   128 zero frames, submits job zero once and retains its full row.
2. Callback n first attempts one receive for expected job n-1, with exact
   episode/configuration/source coordinates and the stored expected reset
   generation. Empty, wrong/stale/future identity, wrong size, errored or
   nonfinite response latches failure. Do not scan or retry in the callback.
3. Only after valid previous delivery, submit current job once. Full/stopped
   input also latches failure. Never admit a second in-flight job, rescue on
   the callback, deepen a queue, repeat old PCM or discard a failure to pass.
4. The final declared drain callback receives the last audio block without
   submitting hidden zero audio. Count every expected and delivered frame.
5. Failed delivery stops normal admission. Declared containment zeros remain
   failed/missing frames. Suspended teardown explicitly receives or records
   the last outstanding response before Shutdown; no discarded tail passes.

For the native functional oracle only, a plainly named **outside-callback**
readiness phase may wait/receive the next response into a staging value before
the next simulated callback. This makes no timing claim and is never reported
as an RT receive-at-deadline test. The callback consumes that one staged value
with the same identity and one-credit checks. A separate fresh negative
episode holds a known audio request at a test-only processor gate. After
control-side confirmation of gate entry, one simulated callback receive must
observe empty and record failed delivery. Release and cleanup happen outside
callbacks. An unpaced race alone is not a deterministic negative control.
Any later paced mode needs separate prospective approval and exact
receive-at-declared-point gating, without this oracle synchronization.

## Prospective native functional coverage

Reuse the four frozen Opt40 synthetic cases and exact source generation from
`research/blocked-pitch/opt40/bench40.py` / the existing practical35 fixture:

| Case | F0 | Pitch | Formant | Nominal structure |
| --- | ---: | ---: | ---: | --- |
| rich220-down12-up12 | 220 | -12 | +12 | 2.5 s |
| rich110.5-up12-down12 | 110.5 | +12 | -12 | 2.5 s |
| rich65-down12-up12 | 65 | -12 | +12 | 2.5 s |
| rich110.5-quiet-reentry | 110.5 | +12 | -12 | 0.5 s voice / 1.3 s zero / 0.7 s voice |

Initial physical controls are Output=0 dB, the row's Pitch/Formant, Link=off,
Mode=0, Drive=0, Mix=100, Bypass=off. Record all eight accepted normalized
values plus all thirteen source-aligned postprocess values for every job.

First run each case with separate and in-place SDK input/output. Compare all
serial output bits to worker output after removing only the **declared first
128 zeros**, and include the explicit final 128-frame drain. No gain, phase,
delay fitting, quiet/cold/re-entry exclusions or partial-frame trimming.
Then add a bounded component replay over one case: Link on, formant setter,
Link off; pitch/formant/drive/mix/bypass changes; program reset followed by
ordered restored controls; reset immediately before a due previous output.
Freeze the replay before execution and compare the same serial/worker source
order, accepted controls and returned meter/diagnostic parameters. Unsupported
state-load/reset semantics stay a declared coverage limit rather than a pass.

This alias coverage is the worker-owned SDK job-buffer boundary. Requests are
preconstructed; producer-host in-place input copying is not exercised. Positive
diagnostic vectors are reserved before callbacks, but failure paths can throw
and allocate. There is no all-path allocation or real-time adapter claim.
Accepted-command pending/consumed state covers Init, Audio and Shutdown. A
response includes an SDK-owner-closed acknowledgement. Teardown waits only for
an accepted outstanding command, then requests worker-side close when needed.
Partial library loads close their native handle even when no AEffect exists.
An unresolved owner fails the disposable host process after retaining primary
and secondary errors; no controller-side SDK destruction or successful cleanup
is claimed in that failure.

Retain every per-job row, including cold/quiet/re-entry, initial prefill and
drain. Include sequence/episode/configuration/reset-generation, frames,
accepted parameters, processor status, finite checks, callback and worker FP
control observations, and shared transport final counters. Missing/stale/full/
dropped/processor-error counters must all be zero for positive functional runs.
Raw `emptyReceives` includes explicitly labelled outside-RT oracle polling;
those polls are retained and are not callback delivery misses.
Negative controls must demonstrate forced unpublished-output and identity rejection.

## Measurement boundary and later work

The first component runs score no CPU/deadline result. Existing shared
ThreadClock samples, if emitted, remain labelled processor start/end and
instrumentation diagnostics. BoundedWorker publishes after processor return;
**publication timestamp and publication-to-receive slack are UNKNOWN**.
Processor-end must never be relabelled publication or used as readiness proof.
No local event queue, clock, observer or placement API will fill this gap.
Upstream generic publication instrumentation can be evaluated separately.

Any later timing plan must use DSP Lab CallbackCadence and clocks, include
main callback wall/thread CPU, worker wake/queue/compute/publication readiness,
whole-process CPU, every output/failure and competing-track behavior. Root
reports the user's acceptance fixture is the currently loaded MPC project;
the native component is not that fixture and authorizes no device action.

The component recipe will use DSP Lab source/include discovery, provenance,
native transport and disposable audio workspace APIs. Preserve concise source,
plans, full scalar rows, hashes, build argv and failures; delete only owned
generated audio/binaries/objects after durable evidence is written. No
production source, requirements pin, defaults, device, network or publication
operation is part of this worker's implementation task.

The maintained probe includes its host helper by repository-relative path.
The recipe copies it unchanged into the matching research path of an immutable
SDK export, and compiles that copy. Actual compiler dependency files must prove
the host/framework dependencies and their hashes belong to the exported SDK,
and shared dependencies belong to the selected published include. Live-root
support fallback fails preflight/validation; the original host hash and all
qualified framework/scripts files are frozen before any build.
