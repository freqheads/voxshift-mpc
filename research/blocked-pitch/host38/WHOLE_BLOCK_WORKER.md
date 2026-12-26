# Whole-block worker feasibility

Source review only: no implementation, timing result or promotion is claimed.
The installed-callback observation remains the next diagnostic step.

A complete synchronous rolling engine could produce its original sample stream
with a fixed 128-sample playout delay, **2.902494 ms at 44.1 kHz**, if every job
is ready at the next callback. Unlike Hybrid37's delayed analysis adoption,
this would keep analysis, source/model history and rendering together in their
original sample order. The extra delay fits the user's relaxed under-5-ms
algorithmic-delay objective; it does not reduce CPU work or guarantee a deadline.

Use the existing DSP Lab `BoundedWorker<Request,Response,Processor,1,1>` with
owned stereo buffers, explicit one-job credit and sequence/source/configuration
identities. Capacity one alone does not enforce the intended playout schedule.
Copy incoming audio before overwriting in-place buffers with the preceding
result. Return only the exact expected result; preserve both channels, dry/wet,
bypass, initial zero block and final pending output.

The existing SDK delegate cannot simply run on the worker. Capture accepted
`vox::Controls` at the original callback boundary, including the coherent Link
image and legacy offset. Capture host transport, reset and MIDI events in order.
Give the worker exclusive engine, smoother, route and meter-accumulation state;
publish host notifications and meter events on their appropriate host side.
Soft resets belong before the corresponding input job, while the preceding
already-due output still plays. Configuration/episode changes need explicit
drain/invalidation rules. Prepare/start/join/discard/destruction require
quiescent callbacks. Lazy preparation cannot create or join a thread.

Establish the original rounding, exception and denormal policy on the worker;
the callback's FP guard does not transfer automatically. Report engine latency
plus 128 samples. This proposal applies to the zero-queue rolling engine and
does not remove Studio's existing 2,048-sample delay.

A missing, stale, wrong-sequence or dropped response is a visible failed run.
Do not wait in the real-time callback, repeat audio, deepen the queue or conceal
a synchronous fallback. Shared output-queue overflow can drop a result after
advancing DSP state, so ordinary continuation would break continuity.

Qualification needs exact delayed-output/control/reset/FP comparisons plus
cold-inclusive callback, worker and whole-process CPU, queue failures and actual
submission-to-playout slack. A nominal 128-frame period does not prove that the
host provides that much wall time between callbacks. Bursts and freewheeling
offline rendering need a separately supported policy; unpaced exact-render
tests cannot be represented as real-time worker-delivery acceptance. Keep
scheduler/affinity changes outside this proposal and retain every failed case.
