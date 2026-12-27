# Synchronous rolling hot-path optimization

Opt40 evaluates two independent changes to the synchronous rolling renderer.
Both preserve complete output in the recorded native cohorts and standalone
ARM screen. **The ARM screen still fails the callback deadline and headroom
gates for every role.** Zero MPC deadline misses have not been established.
Studio remains the ordinary default. The installed MPC package is the restored
version, and this study has not installed a plugin or restarted the app.

## Changes and API contract

The shared `PairedRealFFT` implementation replaces four mirror-index remainders
with masks. Its existing public validation requires power-of-two sizes of at
least two; the loop index is below the selected size. Under those preconditions,
`(n-index)&(n-1)` selects the same index as `(n-index)%n`. No transform arithmetic,
normalization, workspace, aliasing or latency policy changes. The implementation
is published in [DSP Lab draft PR30](https://github.com/freqheads/dsp-lab/pull/30)
at `a78841f89c93baeea496ae19b5ce8a5354c995ee`, stacked on the callback-observation
work in PR28.

The consumer's second change reuses the existing shared
`ExactUnaryCache<double>` for crossing/YIN agreement. It is selected at compile
time in [`AdaptiveVoiceTracker.h`](../plugins/VoxShift/src/AdaptiveVoiceTracker.h):

| Setting | Contract |
| --- | --- |
| `VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=0` | Default; retains the literal agreement calculation. |
| `VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO=1` | Supported first trial only with runtime profile 3 and pitch backend 6; other compositions are compile errors. |
| Cached expression | Only `fabs(1200 * log2(a/b))`, using the original positive guards and the same rounded division result. |
| Ownership | One bounded cache per crossing-candidate slot; capacity derives from the shared result's actual candidate array. No processing allocation or worker. |
| Reset | `prepare()` and `reset()` invalidate every agreement cache. Serialize them with processing. |
| Live decisions | Candidate strength/order, source clocks, expiry, threshold comparison, provisional/confirmed selection and stable-YIN comparisons retain their original cadence. |
| Floating point | One pure expression and stable round-to-nearest (RNE)/denormal context per cache lifetime; reset after context changes. Skipped libm `errno` and exception side effects are not replayed. Fast-math/finite-only assumptions remain rejected. |
| Latency and controls | No output queue, parameter, preset, saved-state or host-latency change. This does not shorten pitch-acquisition history. |

Enable the macro only as part of an explicitly bound research build. The normal
build-selection API does not silently enable it. Held arguments can avoid
repeated logarithms; that operation count alone does not predict complete
callback performance.

## Preservation evidence

The [preservation record](../evidence/blocked-pitch/opt40/preservation01/README.md)
tests mirror-only, cache-only and combined changes independently against the
same baseline. Each passes all seventeen lifecycle/noise and twenty original
static-control cases: **15,743,616 complete stereo frames per role**, including
startup. Complete PCM, accepted controls and caller FP records are exact; all
sixty original20 policy reports across the three variants pass. These captures
are unpaced and their incidental clocks are not CPU admission evidence.

The separate [actual native automation record](../evidence/blocked-pitch/opt40/automation01/README.md)
passes six builds and eighteen runs under production and disabled contraction.
Twelve complete stdout/stderr comparisons are exact. It exercises the existing
native entry probe's seven programs, Link, state/reset, lazy preparation,
suspend/resume and 1/37/128/511-frame partitions. Prepared callbacks have zero
observed C++ allocations/frees and preserve caller FP controls. This probe uses
distinct input/output buffers; its legacy entry uses the original synthetic
delegate. It does not establish arbitrary automation, in-place processing or
ARM execution.

The focused tracker stream checks include every result field and normalized
curve value, cents boundaries, expiry and cache reset under the declared FP
modes. An [additive positive control](../evidence/blocked-pitch/opt40/agreement01/focused03/README.md)
also proves that unseeded chronological tracking populates the agreement cache:
22,826 frames per memo run, zero for the literal baseline. It does not count
cache hits or measure saved logarithms. All eight output streams retain their
previous exact hashes. The shared FFT checks compare complete kernel transcripts and rejection,
alias and reset behavior. Actual Cortex-A55 full-plugin assembly removes five
static paired-FFT integer-division sites. Compilation is not ARM execution or
a measured speedup. The [mirror record](../evidence/blocked-pitch/opt40/mirror01/README.md)
retains the original setup failures and stage-specific conclusions; later
complete-consumer results supplement rather than rewrite those records.

The [fresh-pin integration record](../evidence/blocked-pitch/opt40/fresh-pin01/README.md)
verifies the published Git commit, installed module/include paths and all 64
header hashes in a new environment. All four existing native test methods pass
with the full rolling composition and agreement caching enabled for rolling
rows, and ordinary Studio settings for Studio rows. The existing pre-extraction
Studio oracle also passes all three formant profiles under production and
disabled contraction. Both requirements now select that full shared commit;
historical experiment environments retain their original pins.

## Actual MPC screen and deadline acceptance

At 44.1 kHz and 128 frames, the callback period is **2.902494331 ms**. A callback
cost greater than or equal to that period is a miss. The existing twenty-percent
headroom requirement also demands a maximum cost at or below **2.321995465 ms**.
All startup, quiet, re-entry, low-frequency and CPU-placement rows count. There
is no timing correction, fitted output alignment, normalization or favorable
CPU exclusion.

The [standalone ARM screen](../evidence/blocked-pitch/opt40/device-screen01/README.md)
completed all twenty-four captures in about 61.5 seconds. Every complete output
digest, accepted control and caller FP record matched within and across all
roles. All 10,347 paced callback rows were retained, including startup. The
owned remote process/files were cleaned and the SDK connection closed. No
installed plugin, app, transport or scheduler setting changed.

| Role | Cost misses / paced callbacks | Above headroom limit, including misses | Maximum cost |
| --- | ---: | ---: | ---: |
| Baseline | 314 / 3,449 | 360 | 6.641411 ms |
| Agreement cache | 412 / 3,449 | 512 | 6.843541 ms |
| Cache plus FFT indexing | 332 / 3,449 | 401 | 6.663287 ms |

There is one paced observation per role/case and unequal CPU exposure. These
counts do not establish a causal speedup or regression from either change.
Frequency comparisons are also confounded by placement. No role passes, and
no callbacks are removed to create a passing subset.

The combined role's four cases retain five misses at 220 Hz, 127 at 110.5 Hz,
196 at 65 Hz and four in the 110.5 Hz quiet/re-entry case. The continuous
110.5 Hz and 65 Hz misses extend beyond startup. In that particular quiet case,
all four misses precede the zero-input interval; the 448 quiet callbacks and
242 re-entry callbacks have zero cost misses. This is not an app Stop/Play
observation or a guarantee about every silence/re-entry exposure.

All 332 combined misses start on numeric CPU endpoints 0–3: 254 end on the same
CPU and 78 have different entry/exit CPUs. Whole-process CPU cost also exceeds
the period in 323 of these 332 rows. The 2,748 rows with equal endpoints in 4–7
have zero deadline misses, but their 2.352932 ms maximum still breaches the
headroom limit. Equal endpoints do not prove uninterrupted residency, and
these records alone do not identify CPU topology or a particular hot function.
The cache-only role also has two misses with equal endpoints in 4–7. Placement
is a concrete next investigation, rather than a reason to exclude slow rows.

The [independent audit](../evidence/blocked-pitch/opt40/device-screen01/audit01/README.md)
reproduces every exported scalar from all twenty-four captures and 20,694 raw
rows, then replays from the canonical archive. It retains every admission-breach
counterexample. No topology, residency or per-function cause is inferred.

## Concurrent project load remains unqualified

The user selected the currently loaded MPC project as the practical target.
The standalone screen did not bind or measure that project's active tracks,
instruments, effects, voices or transport state. It therefore establishes
neither an idle-device baseline nor capacity under a defined competing load.
Further qualification must retain that project workload and observe foreground
delivery plus the competing work; it must not claim that affinity reserves CPU
capacity for VoxShift.

The [whole-block worker assessment](../research/blocked-pitch/opt40/WHOLE_BLOCK_WORKER_ASSESSMENT.md)
describes an unimplemented alternative with one serial DSP owner and exactly
128 queued output frames (2.902494 ms at 44.1 kHz). Missing or late worker output
fails even if the main callback returns quickly. It requires separate complete
output, lifecycle, latency and concurrent-load checks. The
[same-callback prepass assessment](../research/blocked-pitch/opt40/ANALYSIS_PREPASS_ASSESSMENT.md)
is another source-only proposal, with no added output queue and no measured
benefit. Neither proposal changes the installed plugin or ordinary defaults.

The [frozen native plan](../evidence/blocked-pitch/opt40/native-bench01/plan.json)
declares four synthetic cases, three contrasts, two AB/BA pairs per contrast
and case, forty-eight captures and 41,388 callbacks. Its 180-second bound and
native platform are specific to that plan. A standalone MPC comparison needs
its own prospective source/binary/transport bindings and device window, as the
separate ARM screen above does. The native plan must not be repurposed after
observing results. Its captures were not run. Mac callback costs
cannot establish MPC or installed-application admission.

The earlier [prepared37 device result](ROLLING_HYBRID37.md) retains 218 reference
and 530 prepared cost misses per 64,777 callbacks per role. Unequal CPU exposure
prevents attributing that difference to the preparation change. Those failures
remain failed. The asynchronous worker's separate sound-gate failure also
remains unresolved. Opt40 optimizes the synchronous path and does not use late
pitch evidence to shorten the callback.

Recipes and their bound environments are indexed in the
[Opt40 research guide](../research/blocked-pitch/opt40/README.md). Private vocals
stay on the Mac; device fixtures are synthetic. Output preservation, callback
compute, transformed response, monitoring delay and listening remain separate
qualification claims.
