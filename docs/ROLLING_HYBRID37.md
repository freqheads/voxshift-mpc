# Local crossings with asynchronous full-range pitch analysis

Hybrid37 is an optional complete-renderer experiment. It keeps crossings,
analysis filters, source/carrier clocks, model capture, synthesis and audible
stereo processing on the callback, and moves full-range BlockedYIN analysis to
a bounded worker. It adds no audio output queue. Studio remains the ordinary
build default, and the synchronous rolling composition remains available with
`VOXSHIFT_HYBRID_ANALYSIS_WORKER=0`.

**The asynchronous renderer fails the unchanged full-output quality gate and
remains unqualified.** No complete-plugin CPU measurement has been made for
Hybrid37. Budget36's five complete-plugin candidates also failed their callback
gate; those failures remain unchanged. See [budget36](ROLLING_BUDGET36.md).

The [frozen native plan](../research/blocked-pitch/hybrid37/plan.json) was written
before candidate output. It fixes the objective, original twenty quality cases
and input hashes, inherited numerical/spectral limits, startup policy, coverage,
lifecycle and deterministic replay requirements. Actual compiler, source,
shared-header, binary and input identities must be added in a separate immutable
execution manifest before capture. Results belong in a separate receipt; the
plan must not be edited after inspecting output.

## Measured native findings

The first Mac complete-engine run passed nine synthetic lifecycle/control smoke
cases. With the worker disabled, complete PCM matched frozen synchronous source
`bdb7539` byte for byte; stem and observer checksums agreed. Each actual
asynchronous output also reproduced exactly in its own in-memory delivery
replay, including per-frame stem and explicit observer-field comparisons.
These are functional and ownership checks, not sound or deadline acceptance.

The original twenty-case quality run stopped at required case seven,
`rich-110.5-p-12`: 44.1 kHz, 128-frame partitions, Pitch −12, Formant +12,
Transpose, Drive 0%, Mix 100%, Output 0 dB, Link/Bypass off, and all 293,120
frames including startup. The first six below-threshold render-release cases
were exact; they do not establish transformed-output quality. Thirteen cases
remain unrun under that plan.

| Case-seven observation | Synchronous | First asynchronous run |
| --- | ---: | ---: |
| First confirmed/modelled frame, one-based | 1,412 | 1,537 |
| Confirmed/modelled samples | 291,709 | 290,499 |
| Maximum selected-evidence age | 28 samples | 156 samples |
| Left full-output NRMS against synchronous | — | 1.416258 |
| Left peak residual | — | 0.401020 FS |

The 1,210 lost confirmed/modelled samples equal 125 startup samples plus 1,085
progress-expired samples. The asynchronous run recorded eight stale responses
and eight event gaps, with zero observed input/output queue drops, processor
errors or worker FP failures. Both numerical and spectral gates failed; these
zero error counters do not qualify evidence coverage. The
[first-candidate verdict](../evidence/blocked-pitch/hybrid37/first-candidate-verdict.json)
and [retained results](../evidence/blocked-pitch/hybrid37/local-check02/result.json)
preserve this failure.

A separate [source-time diagnostic](../evidence/blocked-pitch/hybrid37/source-time01/result.json)
ran the same complete case under identical production denormal scopes and
scoped round-to-nearest, with caller FP control restored. A test-only,
same-source-sample YIN oracle reproduced all 293,120 synchronous PCM frames
exactly; stem, observer and phase checksums agreed. It starts no worker and
provides no asynchronous performance evidence.

The actual paced asynchronous path still failed that diagnostic: first model
frame 1,537, 3,401 progress-expired samples, 25 stale responses/event gaps,
left NRMS 1.414660 and peak residual 0.401020 FS. Its own replay was exact and
queue/processor/observed-worker-FP error counters were zero. The changing
expiry counts describe separate schedules, not repeatable performance or a
relative CPU result. Matching the same-sample oracle isolates source-time
publication/adoption as a cause in this case; it does not qualify every input.

Correcting carrier phase after a late response cannot repair the 125 onset
samples already emitted. Widening expiry, hiding those samples or fitting
phase/delay would not satisfy the frozen gate. The thread experiment therefore
stays optional and failed. Exact synchronous hot-path optimization is a
separate next candidate, requiring its own complete-output and callback checks.
No recordings, hardware, installed-host scheduling, CPU headroom or listening
acceptance were measured here.

Accepted delivery payloads in these first runs existed only in memory through
their exact own-replay checks. Retained scalar receipts cannot independently
recreate those schedules. A later transcript export must be bound to its own
source/binary and must not be attributed retroactively to these captures.
The updated probe writes actual asynchronous accepted responses to
`METADATA.deliveries.jsonl` after stop and in-memory replay. Its fieldwise
schema preserves binary64 bits, source coordinates and active estimate events;
it contains no audio. The controller must retain the transcript hash together
with the exact source, shared headers, compiler/flags, executable, inputs and
controls in the run manifest. Sync and test-oracle runs do not export a
delivery transcript.

## Optional research builds

Use an isolated checkout or separately named artifacts: the native script
replaces its ordinary build output. Install the pinned build requirements into
the interpreter used by the build; see [build setup](BUILD.md) and
[DSP Lab setup](DSP_LAB.md).

```sh
python BUILD_VOXSHIFT.py --native --renderer rolling \
  --runtime-profile paired-session --hybrid-analysis-worker
```

To inspect the request without building, append `--print-build-policy`.
For VST3, use a fresh directory and the existing local JUCE 8.0.12 checkout:

```sh
cmake -S desktop -B desktop/build-hybrid37 \
  -DJUCE_DIR="$PWD/../JUCE" \
  -DPython3_EXECUTABLE="$PWD/.venv/bin/python" \
  -DCMAKE_BUILD_TYPE=Release \
  -DVOXSHIFT_STUDIO_RENDERER=OFF \
  -DVOXSHIFT_GUIDED_STEREO_RENDERER=OFF \
  -DVOXSHIFT_RUNTIME_POLICY=paired-session \
  -DVOXSHIFT_HYBRID_ANALYSIS_WORKER=ON
cmake --build desktop/build-hybrid37 --config Release \
  --target VoxShift_VST3 VoxShiftAdapterTests --parallel 2
ctest --test-dir desktop/build-hybrid37 -C Release --output-on-failure
```

These entry points select the optional common rolling profile3/BlockedYIN6
worker composition. They do not reproduce every extra experimental definition
in the measured budget36/Hybrid37 manifests automatically; use those manifests
when reproducing a named capture. Requested-settings receipts are not proof of
the actual compiled macros, included headers or backend. Keep actual compiler
and dependency evidence. Neither command installs a plugin or changes the
ordinary Studio default; successful builds would not clear the retained signal
failure.

## Ownership and lifecycle

The callback keeps chronological fast crossing evidence local, so high notes
do not lose the early path merely because a full-block result is old. An
analysis worker receives owned filtered samples and publishes detached
full-range results with source coordinates, configuration identity and reset
epoch. The callback consumes a bounded number of responses without waiting,
rejects stale or incompatible evidence, and preserves source-relative ages.
Actual queue capacities, expiry limits, errors and drops must be reported from
the implemented candidate; preparation alone supplies no coverage guarantee.

Prepare storage and start the worker while processing is suspended. Stop and
join while suspended, before destruction or replacement. Callback-reachable
SDK prepare/reset cannot create or join threads. Reset invalidates pending
results through monotonic epochs; it cannot make old evidence current. Worker
creation failure must be reported honestly and must not silently run expensive
synchronous analysis from the optional callback path.

No worker may borrow mutable raw histories, FFT scratch, crossing results or
live curve pointers. The audible model generations remain callback-owned.
Moving their current two-slot storage to another thread would need a distinct
ownership/publication design and a new model-age quality assessment.

The optional engine exposes `startPitchAnalysisWorker() -> bool`,
`stopPitchAnalysisWorker()`, `pitchAnalysisWorkerReady()` and a detached
`pitchAnalysisWorkerObservation()`. Observe final counters before stop: stop
performs a logical reset. Serialize lifecycle and snapshot queries with
processing. These methods add no parameter or saved-state field.

At the actual outer callback end, call `endPitchAnalysisBlock()`. It submits any
owned partial request with its real count/source begin; it adds no padding,
source-clock advance or audio queue. Full 128-sample requests retain their
sample-boundary submission. Submission is attempted once and drops remain
visible. A 128-frame callback containing reset can still end with a partial
request. Test replay and same-sample oracle modes do not submit worker jobs.

The native adapter owns start/stop around suspended `effMainsChanged`, and
stops before close or supported configuration replacement. VST3 owns them in
`prepareToPlay`/`releaseResources` and suspended destruction. The outer callback
claims the adapter's single callback role before SDK lazy preparation or
deferred reset. Unsupported overlap, missing resume or changed configuration
is rejected and recorded. Failure containment returns sanitized current-input
dry audio; it is an unqualified lifecycle failure and does not establish the
requested effect or a deadline pass.

Hybrid native builds expose read-only `effVendorSpecific` diagnostics with
`index=MPC_FOURCC('V','x','P','w')`:

| `value` | Result |
| --- | --- |
| 0 | API version, currently 1 |
| 1 | Published worker readiness, 0 or 1 |
| 2 | `PitchAnalysisLifecycleStatus` numeric value |
| 3 | Lifetime violation publications, saturated at `INT_MAX` |

Status values, in order from 0, are `notStarted`, `ready`, `suspended`,
`callbackActive`, `lifecycleActive`, `notPrepared`, `missingResume`,
`configurationChanged`, `unsupportedConfiguration`, `workerStartFailed`,
`workerStopFailed`, `workerUnavailable`, `prepareInsideCallback` and
`concurrentCallback`. A later successful setup/stop may update status, but it
does not clear the `VxPw` value-3 violation count. Readiness alone cannot hide
earlier failed callbacks. The lifetime counter is diagnostic, not a count of
unique incidents, and is absent from ordinary non-hybrid builds.

## Full-engine correctness and quality

The probe must evaluate actual complete `RealtimeEngine` float32 stereo output
and stems. A shorter tracker callback, zero latency field, selected internal F0
or successful compilation cannot replace complete output and independent
quality checks.

There are two distinct exact comparisons:

- New source with the hybrid flag off must reproduce the frozen synchronous
  source's complete PCM, stems and detached observer fields exactly.
- Each actual asynchronous run must reproduce exactly when its accepted owned
  responses are replayed into a fresh complete engine at the same source
  sample, with identical controls, epoch/reset events and current crossings.

An unpaced asynchronous run is schedule dependent and is not an exact oracle
for another paced run. Capture every accepted response and adoption sample in
preallocated storage, fail on transcript overflow, then replay without a live
worker. Reject live pointers and retain intermediate result events. This tests
own-run determinism and ownership; it does not prove that the asynchronously
changed output preserves sound.

Separately compare the asynchronous output with the synchronous baseline using
the unchanged unfitted numerical, quiet-band, local spectral, harmonic,
independent pitch/formant, coherent stereo and response gates in the frozen
plan. Use offset zero and raw levels. No delay, gain, phase or polarity fitting,
normalization, narrowed fixtures or candidate-selected masks are permitted.
Reference-only masks and metric calibration precede candidate output. Missing
baseline-valid pitch windows and newly unavailable evidence remain failures.
Inherited weak-fundamental and calibration limits remain visible; inconclusive
pitch/formant observations are not passes.

The planned full functional cohort is 44.1 kHz with 128 frames and includes
callback zero. It covers the full 65–1000 Hz analysis range, the 110 Hz rendering
threshold, high-note acquisition above 344.5 Hz, source changes, common-source
stereo and channel switches, all three modes, automation, Link, dry/bypass
re-entry, exact zero, quiet tails, nonfinite containment, resets, delayed
responses and interleaved instances. Partitions 1/37/128/511 and additional
rates supply separate lifecycle witnesses. Private vocal recordings and renders
stay on this Mac; device stimuli must remain synthetic.

`tests/hybrid_engine_probe.cpp` accepts a `-paced` scenario suffix to wait on
DSP Lab's absolute callback cadence outside engine ticks. Its `-oracle` suffix
instead selects the deterministic test-only same-sample stage: no worker,
thread delivery, transcript capture or own replay occurs. These modes are
separate. The oracle validates composition against synchronous PCM; it cannot
demonstrate worker throughput or represent a shipping rendering mode.

## Synchronous prepared-input device diagnostic

The separate Prepared37 experiment compares two synchronous complete SDK
binaries, with no analysis worker. Both use the same current effective source,
shared-header composition and A55 compiler recipe; the active difference is
`prepare(y)` versus `prepareWithPreparedInputs(y)`. All five synthetic cases,
both roles and their own-oracle/paced pairs pass the required complete unfitted
output/control/FP comparisons before performance scoring. This does not change
the asynchronous quality failure above.

| Paced role | Cold-inclusive callbacks | Wall-cost misses | Maximum wall cost |
| --- | ---: | ---: | ---: |
| reference37 | 64,777 | 218 | 6.420928 ms |
| prepared37 | 64,777 | 530 | 6.239799 ms |

**Both roles fail.** Whole-process CPU also exceeds the period in 215 reference
and 503 prepared wall-miss rows. All wall-cost misses start on observed CPUs
0–3; many have equal entry/exit CPU IDs. Neither grouping establishes interior
residency, actual installed-app callback identity or an alternative pass.
Unequal placement prevents a causal speedup claim, even though descriptive
matching-index groups show lower prepared process CPU. Whole-process CPU is
not callback-thread CPU.

The [retained diagnostic](../evidence/blocked-pitch/hybrid37/prepared-device37/README.md)
and [attribution](../evidence/blocked-pitch/hybrid37/prepared-device37/REPORT.md)
keep every failed case and its limitations. All 259,108 raw scalar timing rows
from twenty metadata streams survive losslessly in a verified archive with
per-member hashes and source mappings. Only completed duplicate capture and
analysis scratch plus the disposable probe binary were removed. Private
cross-chat release records remain outside public evidence, under ignored
measurements; shared worktrees, builds and environments were not removed.
This standalone diagnostic does not qualify the installed MPC host, listening,
physical delay or production defaults.

## Complete callback admission

The fixed 128-frame callback at 44.1 kHz has a period of **2.902494331 ms**.
Admission requires zero observed callback-cost misses and maximum cost no
greater than **2.321995465 ms**, leaving 20% observed maximum headroom. Every
startup, silence, re-entry, reset and automation callback counts. Missing or
invalid rows fail admission. Component measurements and average cost cannot
establish this gate.

Use DSP Lab's existing clocks, absolute callback cadence, provenance, transport,
metrics and workspaces. Keep callback wall cost, callback-thread CPU, worker CPU,
whole-process CPU, arrival/completion deadlines, evidence age, model age and
signal response separate. The old process-CPU clock includes worker execution;
it cannot be relabeled callback-thread CPU. Inner stage diagnostics perturb
execution and require separate uninstrumented complete-callback qualification.

Budget36's misses all began on CPUs 0–3, but filtering those rows would hide the
declared failures. Audio-named real-time host threads on CPUs 4–7 do not prove
which thread executes VoxShift. Record the actual callback TID and scheduling
exposure, keep all observations, and compare identical declared policies.
Standalone SDK timings remain distinct from the installed MPC application's
scheduler and underruns. No affinity, priority, installation, restart or default
promotion is implied by this experiment.

Retain failure witnesses, raw scalar timing rows, source/build/input hashes and
replay transcripts needed for the claim. Clean owned generated PCM, binaries,
compiler caches and disposable copies after each completed case using DSP Lab
workspaces; preserve active work, maintained fixtures and other owners' files.
