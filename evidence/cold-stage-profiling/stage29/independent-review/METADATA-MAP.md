# Retained cold-stage29 metadata and statistics map

Source-only preparation. Read costs only after root admits the finalized phase: four child exits 0, both validator exits 0 and JSON passes, exact partner outputs/controls/contract, complete ABI2/lifecycle records and successful cleanup. Device additionally requires its planned taskset identity and every partner callback's 0/0 endpoint evidence. Native establishes identity/lifetime; it supports no comparative Mac CPU claim.

Each retained `CASE-ROLE-capture.json` binds input/output hashes, output bytes, actual argv, library/probe identities and `metadata`. Both roles retain `metadata.callbacks[0…127] = [wall_seconds, process_cpu_seconds, cpu_before, cpu_after]`, duplicated `cpu_boundaries`, accepted controls, format/latency and outside-callback FP observations. These outer timings measure SDK `processReplacing`; they exclude the post-callback stage drain and include their usual timer overhead.

Only instrumented metadata has `cold_stage02`: `initial`, 128 `after_each_callback` snapshots, `release_ack`, `released_before_mpc_close`, terminal `released`, `stage_names` and `stage_columns`. Each snapshot's `stages[stage_index]` has:

| Column | Retained meaning | Safe later use |
|---:|---|---|
| 0 | Cumulative calls (`Statistics.samples`) | Difference successive snapshots for calls in that callback |
| 1 | Cumulative wall nanoseconds | Integer difference, then divide by 1e6 for ms |
| 2 | Cumulative **thread** CPU nanoseconds | Integer difference, then divide by 1e6 for ms; distinct from outer process CPU |
| 3 | Cumulative valid wall samples | Must equal calls under existing gate |
| 4 | Cumulative valid CPU samples | Must equal calls under existing gate |

Use `initial` as the predecessor of callback 0 and the preceding callback snapshot thereafter. This obtains each callback's accumulated stage intervals; it does not subtract nested stages or instrumentation overhead. A stage with zero new calls has no per-call average. Terminal `released` must preserve the last stage data and records allocation 1/release 1/live 0/errors 0; it is not a 129th callback.

| Index | Stage | Inclusive boundary |
|---:|---|---|
| 0 | `entire_tick` | Whole engine tick; nested stages included; excludes outer plugin/SDK work |
| 1 | `analysis_pitch_observation` | Estimate/evidence, pitch update and eligibility through before control smoothing |
| 2 | `cache_push` | Guard and `pushAfterWrite`; excludes raw history writes |
| 3 | `capture_cycle` | Whole function and early returns; includes tentative prefill and tune child |
| 4 | `tune_target` | Whole function, including packed delegation; may nest inside capture or occur during retune |
| 5 | `source_prefill` | Tentative shared/cache/session prefill and validation before source FFT; fallback reads remain outside this child and inside capture |

Stages 0/1/2 accumulate 128 calls per callback. Other stages are event-driven. Preserve counts alongside costs. Shared `ThreadClock` uses `CLOCK_MONOTONIC` and `CLOCK_THREAD_CPUTIME_ID`; outer probe process CPU uses `CLOCK_PROCESS_CPUTIME_ID`. Clock/enqueue/nesting effects and post-timer drain cache effects remain part of the diagnostic context. Neither sums of nested stages nor outer-minus-stage differences are corrected production CPU.

Existing APIs, without adding infrastructure:

- `dsp_lab::profile::Session::stats(Role::audioCallback, context)`: already supplies the cumulative fields exported by the frozen ABI; `drain()`, `droppedRecords()` and `invalidRecords()` already supply record evidence. No new runtime calls are needed.
- `dsp_lab.benchmark.validate_sample`: can validate finite positive wall/nonnegative CPU timing records with explicit iteration counts and retained scope metadata. It performs no deadline or quality admission.
- `dsp_lab.benchmark.summarize_pairs`: retains raw records and reports min/median/max/MAD from explicit normalization. Its ratio fields must not be presented as production speedup for plain versus instrumented code; the present fixed diagnostic has only one pair per case. No need to invoke it to read six stage columns.
- Direct existing NumPy `mean`, `percentile(..., method='linear')`, `max`, and standard-library `statistics.median` can summarize declared retained callback supports after admission. Keep all 128 cold rows and call counts; do not fit, filter or invent repeat statistics.
- `dsp_lab.profiling.read_profile_zip` handles schema-1 exported runtime-profile ZIPs. The current ABI2 capture JSON is a different envelope; it should remain in its existing form.

All mechanisms above were inspected as source only. No module import, data reduction, recipe, build, capture or device action was executed for this map. A separate root cost decision remains required; the old unpinned miss and no-CPU-admission status remain unchanged.
