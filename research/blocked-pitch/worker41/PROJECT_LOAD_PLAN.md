# Worker41 concurrent-project qualification draft

Status: prospective plan, not executed and not a performance result. The user
selected **the currently loaded MPC project** as the practical target. The
subsequent workload instruction is **VoxShift on every Submix greater than 1**,
using **bars 30 through 55**. These are requested settings, not observed state:
no insert-slot change, loop/transport operation or project save has been
performed by this experiment. Preserve existing effects and routing; do not
replace an occupied slot to create an instance. The number of available
submixes/slots, existing VoxShift instances, active sequence, playback state
and processor load have not yet been observed or bound.

Subsequent user update: the project has since changed. The bars 30–55/Submix
instruction is a historical requested workload, not the identity of the newly
loaded project. The later audible report concerns one VoxShift instance on
an isolated Splice vocal with Deep House, improving under the plugin's own
Bypass and worsening at Mix100. Its exact source clip is unknown; the user
recalls searching for “vox” in Splice. Offline Dropout42 signal diagnostics
do not establish a current-project deadline or delivery result.

The component plan in `PROSPECTIVE_PLAN.md` qualifies source ordering and PCM
only. Its synchronized native oracle is not this project test. The completed
Opt40 screen did not bind the loaded project's activity and establishes neither
an idle-device baseline nor a controlled concurrent workload.

Later read-only observation: `inventory01` completed two stable-process
snapshots without changing playback or settings. ALSA capture and playback
both report 44.1 kHz / 128-frame periods; their buffer capacities are 256 and
384 frames respectively. Those capacities are not a measured plugin delay or
roundtrip latency. The actual plugin callback partition and callback TID remain
unknown. The device reports Cortex-A55 CPUs0–3 with capacity397 and Cortex-A76
CPUs4–7 with capacity1024, plus existing real-time MPC threads with restricted
masks. Per-thread `schedstat` is unavailable in these snapshots. Transport and
competing-track delivery remain unverified; this is configuration evidence,
not a concurrent-load pass.

## Establish the actual processing boundary first

Read-only inventory may observe the app process/thread scheduling metadata,
allowed CPU masks and CPU topology/capacity, plus ALSA rate/period/buffer metadata.
It must not read process memory, cores or audio, or change scheduling, transport,
project files or installed plugins. A thread name does not identify the plugin
callback, and an ALSA hardware period does not establish the plugin's callback
partition. Preserve those unknowns explicitly.

The proposed worker adds exactly 128 queued frames and is initially supported
only for the separately bound 128-frame component protocol. At 44.1 kHz that
queue is 2.902494331 ms; at 48 kHz it would be 2.666666667 ms. The later ALSA
observation establishes the device's active44.1 kHz stream, but not the plugin
callback partition. A larger host call cannot
silently be treated as separately paced 128-frame calls: requiring an earlier
sub-block's result inside the same host call would introduce a wait or an
underflow. Host partition support, fixed queue, acquisition/model age and
physical monitoring latency require separate verification.

## Workload and candidate bindings

Before a measured window, bind the current project/sequence anonymously or by
a privacy-filtered identity, the active tracks and instruments/effects, relevant
voice counts and VoxShift instances, looping section, controls, rate and actual
processing partition. Use the same project state for all declared contrasts.
User-assisted transport markers must be recorded as observations; silence or
elapsed time is not evidence that Play/Stop occurred.

Keep these roles distinct:

- The synchronous rolling reference.
- The whole-block worker using general scheduling.
- An optional worker restricted to a verified eligible CPU pool, if its shared
  API and restoration/identity checks qualify first.

The pool constrains where the effect's worker can execute. It reserves no CPU
and changes no host callback's mask, priority or governor. Multiple effect
instances must not all select the same first logical CPU by construction.
Record effective masks and actual worker/core exposure for every contrast.
Do not exclude work that ran on a less favorable CPU.

The initial native component uses no placement and scores no performance. No
placement result or actual project run is implied by this draft.

## Required delivery evidence

Keep all startup, sustained sound, voice changes, quiet, re-entry and changing
load observations. Bind durations, repetitions, order, inputs and stop rules
before captures. No post-hoc warmup removal, favorable-core filter, retry,
timer correction, gain/phase fitting or deeper output queue is allowed.

At 44.1 kHz / 128 frames, retain the 2.902494331 ms callback deadline and
2.321995465 ms maximum-cost headroom limit. Compute the corresponding values
from an explicitly selected rate if another rate is qualified; never silently
rewrite the historical 44.1 kHz gate.

A worker result needs all of the following, independently of a short main
callback:

1. Every declared input job and source identity is accepted once, every due
   output arrives at its declared receive point, and every expected audio
   frame is played once. Missing, stale, wrong-epoch, full, errored or dropped
   output fails. No callback wait or synchronous rescue is permitted.
2. Full output matches the declared serial objective after only the fixed
   128-frame queue, including prefix and final drain. Preserve accepted control,
   reset/state order, FP and telemetry ownership checks.
3. Callback wall/thread CPU and arrival/completion timing, worker wake/queue/
   compute/publication readiness and whole-process CPU are retained. Processor
   completion is not publication. If a timing stage is unobservable, report it
   unknown and do not claim that stage's slack has passed.
4. Competing work continues to receive its processing time. A foreground
   standalone probe alone cannot measure delivery deadlines inside the MPC
   project's other tracks. Supported host/device counters and user listening
   observations, if available, must be identified separately. Unknown competing
   delivery is not zero competing misses.

A controlled synthetic competing-effect test may isolate scheduling/contention
mechanisms. It must retain the competing jobs' own deadlines and output, and
remain labelled synthetic rather than substitute for the selected project.
Likewise, no audible clicks reported by a listener is useful listening evidence
but not proof of a numerical zero-xrun counter.

## Execution and promotion

Freeze compiled identities, tool/include routing, supported lifecycle/partition,
metrics and an exact bounded device plan before asking the user to start the
chosen section. Coordinate device use separately from Mac correctness builds.
This draft authorizes no device operation, app restart or plugin installation.

The original failed diagnostic and its restored package remain protected. A
future installation needs a concrete qualified payload and the user's existing
installation authorization; a restart needs fresh saved-project confirmation
under the maintained skill. No component oracle, isolated-core result or cheap
callback return promotes the worker to default.
