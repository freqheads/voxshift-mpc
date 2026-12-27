# Whole-block worker: bounded candidate assessment

Source-only assessment. No implementation, build, timing, network, device action or release change was performed. The original `host38/WHOLE_BLOCK_WORKER.md` is unchanged. Root reports the combined Opt40 ARM screen remained failed (332 / 3,449 cost misses, maximum 6.663287 ms), with exact output. That report does not identify engine-only CPU time, worker wake cost, topology or scheduler delay; this assessment makes no such attribution.

## Decision boundary

A persistent worker can exclusively own and execute the existing serial rolling DSP, keeping analysis, model history, capture, controls and rendering together in the original source-sample order. A callback can enqueue current input and play the previous complete result without waiting. This is a concrete architecture candidate, not evidence that zero misses are achievable. It moves the engine's execution/scheduling boundary; it neither reduces its arithmetic nor creates processor capacity.

At 44.1 kHz, exactly 128 queued frames add **2.902494331ms**. The zero-queue rolling engine plus this queue is within the user's current under 5 ms added-algorithmic-delay limit. Two full blocks,256 frames, add **5.804988662ms** and are outside that setting. Do not deepen the queue after a miss. Reported plugin delay, source-response history, callback execution and physical monitoring delay remain separate. Studio's existing2048-frame queue is excluded.

The fixed128 callback delivers an entire output buffer atomically. Each whole128-frame result must therefore be ready for the next callback's declared receive point. A fractional nominal playout offset below256 frames does not automatically grant a second whole callback of compute time for an indivisible 128-frame job. Any different chunking/partial-delivery design requires its own explicit plan.

## Supported first candidate

- Common synchronous rolling only: Studio=0, guided=0, hybrid=0; runtime profile3 / backend6; exact bound rolling settings/flags and accepted controls. No external guidance, asynchronous pitch adoption, callback rescue or analysis-only mode.
- Exactly 44.1 kHz and 128 frames throughout an active episode. Fixed startup prefill128 frames, fixed playout offset 128, fixed capacity-one input and output queues, explicit one-job credit. Unsupported rate/block/lifecycle does not silently switch to direct rendering while the worker owns live state.
- One nonreentrant callback producer/consumer and one persistent worker owning one complete engine. A dedicated thread is not an exclusive/reserved CPU. No arbitrary affinity or priority promotion is part of acceptance.
- Normal real-time operation contains no callback allocation, thread creation/join, retry/wait loop, condition-variable/futex wake or engine rendering. Initialization/readiness and teardown waits belong only in a quiescent control lifecycle. Missing output remains a failed run even if containment returns quickly.

## Existing shared mechanism and its limits

Use the published DSP Lab `rt::BoundedWorker<Request,Response,Processor,1,1>` and its unchanged `rt::SpscQueue`, rather than a plugin-local worker loop or queue. The inspected installed pin is `a78841f89c93baeea496ae19b5ce8a5354c995ee`.

The processor is owned by value and is callable only by the worker; requests/responses are trivially copyable bounded values. `trySubmit`/`tryReceive` each make one attempt and one fixed-size copy, with no callback wait or wake syscall. The active request retains its input slot until processing returns. Response publication happens after that input is consumed. Thus receiving the expected response before submitting the next job establishes the intended one-job credit; capacity one alone is insufficient.

The generic worker polls: its default idle interval is 100 microseconds; zero yields instead. Neither has a guaranteed wake time. Do not infer 100 microseconds wake latency, select a polling policy by assumption, or hide its competing CPU cost. The API has no affinity/priority policy or native-thread handle accessor.

After processing it attempts publication once; an output-full result is dropped after DSP has already advanced. A processor returning false publishes nothing. Both are fatal continuity failures for this candidate. Independent relaxed counters are diagnostics, not an atomic delivery transaction or a deadline clock.

Reuse DSP Lab's existing pacing, native transport, profiling/thread-clock and actual-thread observation mechanisms for any later experiment. Keep source sequence, reset/configuration identity, audio age, latency and MPC host semantics in the VoxShift adapter.

## Concrete request, response and callback protocol

A request owns stereo input arrays of128 floats and the actual accepted `vox::Controls` value. Do not send pointers to host buffers or ask the worker to reread UI atomics. Bind transport episode/configuration IDs, monotonically ordered input sequence and absolute source-frame start, frame count/rate, ordered pending reset actions and their own captured control values. Preserve current forced-bypass and coherent Link/legacy-offset mapping before submission. Current VoxShift rolling ignores MIDI/transport for DSP; retain that behavior and capture relevant host metadata rather than inventing worker-side host calls.

A response owns all 256 output floats, identical identity fields, explicit completion/validity status and detached source-indexed diagnostics/meter events. Zero-valued PCM is valid delivery; never infer availability from signal level. Use initialized value records and field-wise diagnostic serialization, not a hash of unspecified struct padding.

For each callback:

1. Enter the existing outer callback admission/SDK scope. Let the supported SDK lifecycle apply its pending reset and capture the accepted control snapshot at the original boundary. Copy both inputs before overwriting any in-place output.
2. On the first audio callback only, prefill the declared 128 zero frames and submit sequence 0. This setup latency is predeclared, not a fabricated delivery miss; retain the callback's complete cost/arrival/completion row.
3. Thereafter attempt one receive for exactly sequence n−1 in the same transport episode. Reject empty, stale, future, wrong-config, wrong-size, nonfinite or errored output. Do not scan until a convenient response appears.
4. After releasing that valid response, submit exactly the current input job n. A full/stopped submission is also a visible failure. Copy the matched previous output and replay its detached meter notifications at the documented playout offsets.
5. After any delivery/submission/processor/drop failure, latch the run invalid and stop normal job admission. A declared bounded silence-containment path can protect the host, but all its missing frames count as failures. No repeated PCM, variable delay, hidden direct fallback or synchronous double-render is an accepted recovery. Resume requires a quiescent new episode.

No response from job n can be played as job n−1. Every expected source sample, including quiet samples, must be accounted. A fixed final drain callback is needed in functional capture recipes to return the last pending block; preserve it rather than trimming tails. Intentional host suspension with no further playout needs an explicit pending-tail disposition, separate from a real-time delivery miss.

## Engine ownership, setup and FP

Do not call the existing AEffect/SDK delegate on the worker. It owns host buffers, parameters, transport, notifications and lifecycle. Move only the source-ordered engine and required output-derived accumulation into a worker-owned processor.

`BoundedWorker` takes/moves its processor by value and exposes no mutable accessor. Use stable-address engine ownership (for example an owned unique_ptr inside the processor), not a prepared engine subsequently copied/moved: the prepared engine's cache retains its original `Histories` pointer array and checks `sameOwners()` (`runtime_cached_chebyshev_history.hpp:199–225,465–466`). No callback/control code may mutate the engine while the worker runs.

A bounded explicit `Init` command can establish the worker's FP context, construct/prepare the engine and execute the exact setup/reset sequence while callbacks are still closed. Catch initialization failures and publish an explicit ready/error acknowledgement. The control side waits outside the callback, consumes that acknowledgement, and only then admits audio. Initialization must not render hidden audio/preroll to warm or omit the first real job.

The SDK callback's `ScopedDenormalsOff` does not configure a new thread. Establish/verify the same RNE/denormal, contraction and libm-value policy for engine construction/preparation and complete worker jobs. Retain worker and callback FP-control checks separately. If a persistent worker-thread FP/affinity scope requires restoration, execute its cleanup on that live worker before stopping/joining; do not let a controller-thread destructor restore a departed worker's context.

Thread relocation also relocates thread-local errno, FP exception flags and trap delivery. Exact audio/engine-value parity and restored FP controls do not establish callback-side exception/errno parity. If that stronger side-effect contract is required, it is a blocker rather than a hidden promise of this candidate.

## Required MPC adapter changes

| Boundary | Required change |
| --- | --- |
| `VoxShift::prepare/reset` | They can be reached lazily or from SDK pending state load. They must not start/join a thread or mutate a running worker engine. Collect exact configuration/reset actions, with controls captured when each reset is requested. Preserve the actual prepare/reset count: SDK `internalResume()` may call both prepare and reset; current engine prepare and wrapper prepare also reset. Do not guess one reset is equivalent if resetEpoch/observers differ. |
| Native dispatcher and callback entry | Like the existing hybrid admission pattern, distinguish suspended lifecycle, ready callback ownership and unsupported lazy/config changes before entering ordinary SDK processing. `effMainsChanged`, sample-rate/block-size changes and close must quiesce both queue roles. Start/Init/readiness belongs to resume/setup; missing explicit setup is an observed failure, not a lazy callback start. |
| Soft reset/restore/program actions | Append ordered reset semantics to the corresponding input job without touching worker state from the callback. A reset-control snapshot can differ from the later process-control snapshot, so carry both. Do not quietly coalesce reset count/order or overflow a bounded action record. Play the already-due previous output even when the current input job resets. |
| Identity | Separate transport episode/configuration identity from DSP resetEpoch. A soft reset must not cause a correct prior-block response to be rejected merely because it belongs to the previous DSP reset epoch. Engine-local clock can restart while absolute input sequence/source position continues. |
| Latency | Publish 128 plus underlying engine latency consistently in AEffect.initialDelay, PluginInfo, `setLatency`, applied/published latency bookkeeping and relevant native queries. Current rolling prepare claims 0, so changing only one field is insufficient. Notify host latency changes only in the supported quiescent host path. Delay dry/bypass and both wet channels equally. |
| Meters and observer/state access | Worker owns source-timed meter accumulation if exact delayed serial meter/clip history is required. Marshal bounded value/events to the callback; never call host notifications or mutable parameter setters from the worker. Do not expose a mutable engine or read live observer internals cross-thread. Tag snapshots by completed source sequence. |
| Save/restore compatibility | Retain the 13 parameter IDs/order, 7 programs, Link offset mapping and existing saved-state format. The SDK serializes telemetry parameters too; wall-time meter/state bytes can lag with delayed audio. Define and test source-aligned telemetry versus immediate accepted-control serialization explicitly—format compatibility alone is not a proof of identical dynamic state bytes. No queued pointers/thread objects belong in project state. |
| Stop/reconfigure/destruction | Close admission and wait for callbacks to quiesce before stop/join/discard/destruction. Drain/record any final expected audio or explicitly classify pending tail discard. Stop does not cancel an active processor, queues/counters survive restart, and discard does not reset processor state. Construct a new episode/processor where reset semantics require it. |
| Unsupported/offline operation | A rapid unpaced host cannot be treated as a valid delivery test of this pipeline. Use explicit functional control-side synchronization outside callbacks, or a separately selected offline mode before starting the episode. Do not imitate Virion's silent runtime synchronous fallback and then label it the worker candidate. |

For normal shutdown, a control-side `Shutdown` command/ack can complete worker-owned cleanup before `requestStop/join`. This uses the existing transport, with no callback wait. Its queue credit, final pending audio and timeout/error path must be explicit. A stop/join can still block if processing never returns; no source-level API gives a hard shutdown-time guarantee.

## Big-core placement and the Virion pattern

A persistent thread can execute on a permitted big core, but placement must be established and read back, not inferred from an A55 compile target, CPU number, process ID, frequency or nominal sleep duration. The installed VoxShift pin has actual-thread observation but no placement header. A separate local DSP Lab checkout contains `DedicatedCpuPlan`, allowed-mask/capacity/MIDR discovery and `ScopedThreadCpuAffinity`; its publication/pin status was not checked here. Reuse a qualified published shared API if a separately authorized placement variant is needed; do not copy it into VoxShift. Its lease must be restored while the target thread is live.

Do not reserve an otherwise idle core or pin every plugin instance to the same guessed big core. Affinity is not exclusivity, deadline scheduling or additional capacity. No priority change is proposed. First audit the real callback/worker masks, topology, policy and competing jobs; preserve ambiguous/unsupported observations as unknown. A pinned variant needs its own prospective whole-project comparison and authorization.

The inspected Virion pattern contributes explicit quiescent resume/start/stop, accepted request snapshots, source frame tags, deferred reset/patch application, a worker denormal scope and real missing/dropped-frame counters (`Virion.cpp:469–518,3421–3468,3648–3743,3874–3943`). It is not an acceptance policy to transplant. Its documented128-frame adaptive configuration starts two blocks behind (256 frames), permits waiting up to two periods, retains/discards expired audio and can rescue work on the callback. Those behaviors violate this candidate's fixed 128 / under 5 ms/no-wait/no-hidden-loss contract. Its own handoff leaves zero misses open.

## Full-project acceptance and unknowns

The user requires other tracks/effects concurrently on the same processor. A dedicated worker can make VoxShift's SDK callback cheap while starving another audio job or publishing no usable output. Neither result meets zero-miss acceptance. Bind the representative project/timeline, track/effect settings and shared CPU/core policy before timing; do not substitute an isolated unloaded-core run or quietly reserve capacity. The exact fixture is pending user/root coordination and does not block this source assessment.

Retain the existing callback predicates: cost at or above 2.902494331 ms is a miss, and the declared 20-percent headroom gate requires maximum cost at or below 2.321995465 ms. Independently bind the worker's readiness/slack acceptance before measurement; it includes wake, queueing, compute and publication, not compute alone. Meeting either callback predicate with missing output is still a failure. Init/Shutdown transport messages must be accounted separately from audio-frame delivery, without hiding their lifecycle cost.

A prospective full-project comparison must retain:

- Complete callback wall/thread CPU, arrival and completion deadline rows, including startup/reset/quiet/re-entry.
- Submission, worker pickup, compute completion, publication and expected receive/playout timestamps, with actual ready slack. Measure wake/queue wait separately from compute; then measure the complete chain. Nominal128/rate does not establish the available wall-time gap.
- Worker actual TID/CPU/mask/policy/priority observations and complete worker thread CPU; whole-process CPU and available system/project load observations. A thread can finish late because of compute or scheduling; neither may be discarded.
- Every expected/delivered/missing/stale/wrong-identity/dropped/nonfinite frame and queue/processor/lifecycle failure. All quiet PCM still counts as delivery. Preserve cold/failing cases and containment rows.
- Observable effects on competing tracks/effects: their delivery/deadline/xrun evidence and agreed listening/capture checks. Do not claim whole-project zero failures when the host exposes only this plugin's counters; identify any missing observability.

The isolated Opt40 callback maximum is not an isolated worker-service-time bound. A worker must still complete the same serial arithmetic in its actual available time. If full job readiness under concurrent project load exceeds one period, relocating it behind a fixed one-block queue does not solve the target; a second full block is not permitted by the present latency limit. Faster callback returns cannot override a missing-output failure.

## Comparison with same-callback analysis prepass

| Candidate | Preserves/changes | Main unknown |
| --- | --- | --- |
| Same-callback analysis prepass | No new output queue; same callback executes all DSP. Requires detached per-sample pitch/reference projection and careful observer publication, while retaining literal renderer/history/meter order. Can fall back to literal processing before any analysis advances. | Whether changed locality/compiler context improves the complete callback; callback scheduling/capacity remains shared with existing jobs. |
| Whole-block serial worker | Keeps analysis+render algorithm together and source-ordered, adds exactly 128 output frames, changes owner/lifecycle/latency/telemetry adapter. Current callback copies/queues/plays; worker must supply every next result. Live fallback cannot borrow the worker engine. | Whether actual wake+queue+compute+publication fits every next receive under representative competing load, and whether placement harms other jobs. |

The worker is the more direct way to decouple engine CPU execution from the SDK callback's thread. It is also a larger adapter/state/latency change. Neither source assessment is a zero-miss result. Choose the next bounded prototype only after the profile audit clarifies actual execution and scheduling, and judge it against complete delivery and whole-project acceptance rather than an incremental isolated percentage.

## Inspected source identities

The following local snapshots were read and hashed; no source was edited. DSP Lab's installed source pin was verified as `a78841f89c93baeea496ae19b5ce8a5354c995ee`. The Virion/placement paths identify observed patterns, not an assertion of current installed binaries or published placement availability.

| Label | Local path | SHA256 |
| --- | --- | --- |
| VoxShift existing proposal | `/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/research/blocked-pitch/host38/WHOLE_BLOCK_WORKER.md` | `5967854afde48bd2b290e4d29debd444488bc2f47fad257522df73de688e03bc` |
| VoxShift renderer | `/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/plugins/VoxShift/src/LowLatencyVoiceEngine.h` | `6ef23a6b535f6d5eac7f401ab6f5f06292bea0ae5aa0281970396744119e3860` |
| VoxShift native adapter | `/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/plugins/VoxShift/src/VoxShift.cpp` | `af2f2e8532998957e83175b517bc284248302623021a10c615c112904e3ea779` |
| VoxShift renderer selection | `/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/plugins/VoxShift/src/VoxShiftRenderer.h` | `ac467f921214a0fe57414529b230c9e234fe537c6fb76d382d5b10ee5f56a01b` |
| SDK lifecycle/state/host boundary | `/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/framework/mpc_plugin.h` | `5d23a58bcb2b3b0641747835a7081c7891f8d159b07e78cd6db259fc074933fe` |
| DSP Lab BoundedWorker | `/private/tmp/voxshift-opt40-fresh-pin-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/rt_bounded_worker.hpp` | `23b105a1defd6ef4e692eb45425a17631ab913ff3aac48b385e8cbcac8805b5f` |
| DSP Lab SPSC queue | `/private/tmp/voxshift-opt40-fresh-pin-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/rt_spsc_queue.hpp` | `122cfddaa6a6bb87eaa6a6fdba75d2f706473da03f29d7c4fd83beb1dad8c70a` |
| DSP Lab thread observation | `/private/tmp/voxshift-opt40-fresh-pin-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/runtime_thread_observation.hpp` | `7b6d8e45299c4763459a7582e8999c98b43e71c6e08b01f18a36bb805e1ab503` |
| DSP Lab bounded-worker guide | `/private/tmp/voxshift-opt40-mirror/docs/api/bounded-worker.md` | `acd8ce4a95f28f7d4169148a3bcf724a8ad507c81eb15d9c0ce91eff8abd9128` |
| Observed Virion adapter pattern | `/Users/cnolet/Documents/ChatGPT/Virion Plugin/virion-accepted-osc3-main/mpc/Virion/src/Virion.cpp` | `68d6dfd8ceed6b4dcebe44204f6627592a3859fad3554babfb4df2e217fb2842` |
| Observed Virion handoff | `/Users/cnolet/Documents/ChatGPT/Virion Plugin/virion-accepted-osc3-main/docs/research/mpc-engine-thread-optimization-handoff.md` | `546094fe890fea29e140e2c837e98de5dfdf727ebd9e4bbbaf9adae2d3387d39` |
| Separate local DSP Lab placement API | `/Users/cnolet/Documents/ChatGPT/Virion Plugin/dsp-lab-thread-placement/src/dsp_lab/include/dsp_lab/runtime_thread_placement.hpp` | `490b59694a59ede11aff8b196a6f8402a4ad519c3b43d6361270b2c2727dfd5c` |
| DSP Lab prepared-history identity | `/private/tmp/voxshift-opt40-fresh-pin-env/lib/python3.13/site-packages/dsp_lab/include/dsp_lab/runtime_cached_chebyshev_history.hpp` | `de781ebbf01276c17cc9dba731071fbc2e1b38f9d956624f9f8dec858ef74f73` |
