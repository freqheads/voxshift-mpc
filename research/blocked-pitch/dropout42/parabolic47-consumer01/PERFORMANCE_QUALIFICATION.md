# Performance qualification after the ranking correction

This is a prospective gate, not a performance result. The completed component
and native47 runs measured functional behavior and output integrity. Their wall
times and complete output buffers do not establish callback deadlines.

At 44.1 kHz, 128 frames allow **2.902494331 ms** per callback; the existing
20% headroom target is **2.321995465 ms**. Keep the host callback at 128 frames.
Measure complete callback execution, scheduled completion, cold setup, reset,
silence/reentry, parameter changes, and deadline tails separately. Retain every
declared observation and miss. Report CPU placement and scheduling exposure;
unequal placement cannot establish an algorithmic speedup.

Correct processing must accompany a timing pass. In the native220/H20 cases,
the old policy rendered only 638 active-body frames while the corrected policy
rendered all 9,173 confirmed frames. A faster result caused by excluding the
voice from transformation is not an efficiency improvement. Include these
known signals and verify eligibility, model validity, intended transformation
and complete output while measuring. Preserve the old failures and distinguish
the supplementary 22.05 kHz component cases from actual 44.1 kHz MPC tests.

The previous standalone Opt40 screen retained 332 misses in 3,449 callbacks,
with a 6.663287 ms maximum and unequal CPU-placement exposure. Those figures
are historical; native47 does not replace them with a zero-miss result. A fresh
ARM comparison needs frozen source, compiler, header, control and input
identities, including the selected ranking policy. Keep synthetic device inputs
separate from the private vocal recordings, which remain on the Mac.

The user's concurrent MPC project remains an additional acceptance gate. Its
earlier requested loop was bars 30–55 with VoxShift on submixes from 2 onward;
the user subsequently changed projects. Establish the actual loaded workload
and instance count before claiming capacity under other tracks and effects.
Standalone probes and native Mac renders do not establish that capacity.

If a whole-DSP worker is evaluated, account for its queue explicitly. One
128-frame queue adds 2.902494 ms at 44.1 kHz. Keep callback execution, worker
completion, fixed queue delay, evidence age, missing/stale output and total
process CPU separate. A quick callback with unavailable worker output fails.
Use maintained DSP Lab worker, queue, clock and cadence mechanisms; thread
lifecycle must occur in the established suspended roles. Core affinity neither
reserves a core nor creates processing capacity.

No new queue, worker, affinity policy, production-default change or device
installation is established by the ranking studies. The implemented generic
fit is optional; its published source and API are in
[DSP Lab draft PR #33](https://github.com/freqheads/dsp-lab/pull/33).
