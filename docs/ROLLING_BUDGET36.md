# Adaptive pitch and CPU follow-up

All 100 investigators completed. This follow-up integrates two exact-output
resolver optimizations and the published DSP Lab exact-zero tracker shortcut.
It also tests optional estimate schedules and a separate analysis worker.
**None of the five complete-plugin candidates passes the declared MPC callback
gate.** Studio remains the ordinary build default.

The [investigator ledger](../research/blocked-pitch/budget36/swarm/README.md)
retains all 100 distinct identities and sealed reports. Source investigations,
component checks, complete output preservation and device timing are separate
evidence.

## Complete MPC pilot

The target is 44.1 kHz with 128 frames: **2.902494331 ms per callback**. The
predeclared selection requires zero observed callback-cost misses and a maximum
cost no greater than 80% of that period, **2.321995465 ms**. Every startup,
continuous-audio, silence and re-entry callback counts.

The frozen pilot covers two source frequencies, 220 and 110.5 Hz, at opposite
Pitch/Formant extremes. Each has a continuous 20-second case and a
2-second sound / 60-second silence / 2-second sound case. Each version runs its
own unpaced oracle and paced capture. All 20 pairs pass complete output,
accepted controls and caller floating-point checks: 40 captures and 289,430
paced callbacks, 57,886 per version.

| Version | Callback-cost misses | Maximum cost |
| --- | ---: | ---: |
| SDK34 baseline | 573 | 6.694196 ms |
| Complete-history exact-zero shortcut | 261 | 6.476622 ms |
| Fixed rounded estimate interval | 147 | 5.671308 ms |
| Nominal requests published at block boundaries | 234 | 6.422077 ms |
| Exact-zero plus consumer resolver optimizations | 345 | 6.589209 ms |

The selection result is **no winner**. Counts from this sequential pilot are
descriptive; unequal CPU placement prevents attributing their differences to
the algorithms. They are standalone SDK process measurements, not measured
underruns in the MPC application's audio engine.

The two exact-output candidates also match the baseline's complete ARM output
hashes in all four cases. The initial sandbox denied SSH before any device
command or capture. That setup failure is retained; the same frozen plan then
ran with network permission. No measured capture was retried.

## Changes and sound qualification

The shared tracker skips lag work only when every sample in its complete
physical history is exactly zero. It preserves sample storage, readiness,
estimate clocks and the ordinary all-ones silent normalized curve. Tiny
nonzero samples and filter tails do not become thresholded silence.
The final [shared preservation probe](https://github.com/freqheads/dsp-lab/blob/8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec/docs/validation/budget36/zero-equivalence/README.md)
passes 1,751,502,632 numerical/curve comparisons across five rates, all eight
transition phases and both FZ modes. Paired NaNs compare as invalid values;
the check does not claim NaN payload identity.

The local resolver preserves its confidence subtraction while rejecting a
curve early when no trough can qualify. A sliding three-value read removes
redundant normalized-curve queries. Both compiler modes match complete tracker
field/curve streams, and all 17 complete native cases match SDK34 byte for
byte. The published ARM binary matches the previously tested exact candidate.

The optional estimate grids change publication clocks. Their initial pitch
checks do not establish sound preservation. In the unchanged numerical and
spectral cohort, the first six cases match exactly; case seven,
`rich-110.5-p-12`, passes spectral/harmonic checks but fails waveform limits:
left NRMS 0.939772 and peak residual 0.523719 FS. The study stops there; the
remaining thirteen cases are unrun. No gain, phase, timing or polarity fitting
is applied. This failure does not establish an audible defect, but it prevents
preservation approval under the declared policy.

## Threading boundary

Virion's inspected whole-DSP worker queues 256 frames, about 5.805 ms at this
rate. Even a 128-frame output queue adds about 2.902 ms. That mechanism does
not meet VoxShift's preferred added-delay goal.

The separate prototype instead transfers owned, filtered mono analysis blocks
to a worker and returns detached pitch results. It has no audio output queue.
It is an **analysis-component experiment**, not an integrated plugin renderer:
its timings exclude analysis filters, model construction, synthesis and the
rest of the plugin callback.

DSP Lab's [bounded worker API](https://github.com/freqheads/dsp-lab/blob/8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec/docs/api/bounded-worker.md)
owns fixed-capacity SPSC transport. VoxShift owns reset epochs, source sample
coordinates, discontinuities, evidence expiry and fallback. Start, stop and
join require suspended callbacks; SDK lazy preparation/reset inside processing
cannot create or join the worker.

The prototype rejects future, old-epoch, reordered and stale results. It bounds
source-progress lag to 128 samples and confirmed-result age to 157 samples.
Provisional crossing evidence expires after one candidate period. With the
current block delivery policy, crossings above about 344.5 Hz can expire before
use; the component's 220/110.5-Hz/silence input does not qualify the voice band.
A short callback with missing pitch evidence is not a quality pass.

The actual ARM semantic check and all six predeclared synchronous/asynchronous
component runs complete: three six-second runs per mode, 6,204 callback rows
per mode, with every startup callback retained.

| Component observation | Synchronous | Asynchronous |
| --- | ---: | ---: |
| Maximum callback cost | 3.181289 ms | 0.050168 ms |
| Callback cost p99 | 2.939404 ms | 0.004958 ms |
| Callback-cost misses | 71 | 0 |
| Completion deadline misses | 160 | 0 |
| Total process CPU across three runs | 3.553934 s | 4.435174 s |
| Selected pitch on tone callbacks | 99.347% | 97.799% |
| Selected evidence age p99 | 28 samples | 156 samples |

All jobs complete, with zero queue drops or processor errors. The asynchronous
path nevertheless records 46 stale/progress expiries and 1,938 crossing
expiries. Provisional availability falls from 4,104 to 2,120 callback rows.
The prototype therefore reduces callback work while losing useful evidence;
it does not pass production quality admission. CPU placement is uncontrolled,
so these numbers do not establish a causal whole-plugin speedup. Process CPU
includes worker overlap and lifecycle work, not callback-thread CPU alone.

Observed FP/allocation flags are clear, but 14 asynchronous responses are not
covered by the accumulated flags because only the last drained response is
recorded. Complete job-cost totals have separate checks. The semantic ARM check
and source ownership rules do not turn this partial observation into an
every-job allocation or FP trace.

A further prototype should keep fast crossing evidence local and offload the
heavier analysis, then qualify detached evidence age, full-band coverage and the
complete rendered signal before evaluating the full callback budget again.

## CPU placement

Across all 289,430 paced rows, all 1,560 callback-cost misses start on recorded
CPU IDs 0–3. The 137,692 callbacks starting on 4–7 have no cost misses, but still
include 830 arrival and 1,107 completion deadline misses. This grouping is
exploratory and is not an alternative admission pass. Misses also occur without
an endpoint CPU change, so migration alone does not explain them.

A separate read-only snapshot confirms a heterogeneous CPU layout: IDs 0–3
have part `0xd05` and capacity 397; IDs 4–7 have part `0xd0b` and capacity 1024.
The postmeasurement governors report `performance`. Several audio-named MPC
tasks use real-time scheduling and individual CPUs 4–7, while the inventory
shell has ordinary scheduling and access to 0–7. Names do not prove which task
invokes VoxShift. These snapshots establish neither historical per-callback
frequency nor a causal speedup, and no affinity or governor setting was changed.

The next scheduling comparison needs the same declared placement and workload
for both versions, followed by actual-host callback qualification. Hardcoding
this device's core IDs into the plugin would not establish portable scheduling.

## Shared dependency and format checks

Both requirements pin DSP Lab
[`8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec`](https://github.com/freqheads/dsp-lab/commit/8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec),
version `1.2.0.dev36`. The shared suite passes 270 tests with four skips; the
separate seven-test browser run covers the Node skip, leaving three optional
external-resource cases. Wheel/sdist contents, all 63 installed headers, four
focused CMake tests and a fresh installation from the published Git pin pass.
The earlier missing-dependency setup failure remains retained. Hosted CI then
found a stale generated API version field. The final pin corrects that field
and retains the shared qualification records. A second hosted failure exposed
a control-test loop that slept once per payload. Bounded batching now keeps
all 2,048 ordering checks and the same five-second watchdog while exercising
coalesced polling. Runtime/package source is
byte-identical to the measured `7c0f17a` runtime; original build and capture
records keep their actual compiled pin. A fresh installation verifies this
documentation and test-harness successor separately.
The corrected suite passes all 270 tests with only three external-resource
skips. The pinned commit's [hosted matrix](https://github.com/freqheads/dsp-lab/actions/runs/51870747229)
also passes on Linux/Python 3.9, Linux/Python 3.13 and macOS/Python 3.13.
Completed validation receipts are published in the shared
[draft review](https://github.com/freqheads/dsp-lab/pull/27).

The exact consumer builds for native macOS, ARM64 and VST3. Actual compiler
commands and dependency files bind all 28 requested definitions and the
published headers. The unchanged adapter suite passes; six actual-host methods
and 27 static native/VST3 comparisons pass after correcting the macOS GUI
execution environment. Its first app-registration abort is retained separately.
The thirteen native parameters, seven programs and existing format/state
contracts retain their coverage; metadata counts alone are not the ABI proof.

The complete device window ended with owned processes stopped, temporary
directories removed and SDK connections closed. Private recordings remain on
the Mac. This follow-up does not install a plugin or restart the MPC app.

See [blocked pitch analysis](BLOCKED_PITCH_BACKEND.md),
[DSP Lab integration](DSP_LAB.md), [validation](VALIDATION.md) and the
[retained evidence](../evidence/blocked-pitch/budget36/README.md).
