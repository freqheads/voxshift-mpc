# Evidence aggregate cache: local performance observation

This recipe compares `VOXSHIFT_RESEARCH_EVIDENCE_AGGREGATE_CACHE=0` and `1`
using the same source and full32 optimized rolling policy. DSP Lab owns clocks,
absolute callback pacing, process execution, paired statistics, provenance and
temporary workspaces. VoxShift owns the fixed stimuli, renderer controls,
validation gates and interpretation.

The completed [plan04](../../../../evidence/blocked-pitch/dropout42/metadata-cache67-performance-plan04/plan.json)
is explicitly **exploratory shared-host evidence**. Other user-authorized local
plugin work continued without a coordinated quiet window or controlled load.
Read the [summary](../../../../evidence/blocked-pitch/dropout42/metadata-cache67-performance-run03/summary.json)
and [complete raw result](../../../../evidence/blocked-pitch/dropout42/metadata-cache67-performance-run03/result.json)
with that limitation. No hardware or installed MPC project was involved.

## Workload and checks

Eight fixed cells combine tracker-only or complete stereo `RealtimeEngine`,
cold or warm state, and stable220-Hz or changing-pitch/harmonic/noise input.
Every measured callback has128frames at44,100Hz. Cold means freshly prepared
internal analysis state with the first callback included; warm adds256
chronological, unmeasured prelude callbacks and performs no intervening reset.
Preparation and allocation remain outside measurement.

Each capture measures256callbacks. Three serial alternating A/B or B/A pairs
per cell produce48captures /12,288callbacks. The entire timed stage finished
in46.54seconds. Before timing, both actual binaries rendered all eight cells
without clocks or pacing; complete measured-output hashes had to match.
Every timed output then had to reproduce its cell's fixed untimed hash.

Tracker cells require positive measured selected and confirmed evidence counts.
Engine cells require positive measured model updates, actual wet/raw output
differences and zero model/filter/history failures. All these gates passed.
Process-startup OS floating-point state is used, with round-to-nearest checked
before and after; denormal modes are neither enforced nor observed. This is
not a production floating-point-policy qualification.

All raw callback wall/process-CPU costs, release lateness and scheduled-finish
lateness survive, including every first callback and outlier. P99 uses the
declared `numpy.quantile(method='higher')` policy. Paired total wall time
includes pacing waits and must not be interpreted as processing throughput.
Read-only process-basename and CPU-counter snapshots provide context only.
No priority, affinity, system setting, audio device or installed file changed.

## Observed results

Positive percentages below mean lower candidate process CPU. They are median
descriptive paired ratios under an uncontrolled host, not causal speedups.

| Context | Cold stable | Cold changing | Warm stable | Warm changing |
| --- | ---: | ---: | ---: | ---: |
| Tracker | −2.60% | +1.63% | +10.03% | +5.94% |
| Complete engine | +9.80% | +1.52% | −0.89% | −1.63% |

Reference/candidate wall execution-cost misses were7/12; process-CPU cost misses
were0/0; scheduled-finish misses were124/172; arrival-deadline misses were43/91.
These quantities describe synthetic standalone host scheduling and are not
installed-plugin audio-dropout counts. The result is mixed and confounded. It
does not establish a zero-miss solution, a CPU improvement on MPC or permission
to promote the optional cache. Output hashes remain exact in every capture.

## Lifecycle and earlier prepared attempts

`recipe.py prepare --output <fresh-plan-directory>` binds source, compiler,
runtime58 headers, tools316 clocks, stimuli and prospective limits without
compilation or timing. Root reviews its hash before `execute`. The executor
builds both binaries and validates untimed oracles inside a shared workspace,
then emits `ready.json` and waits for an exact root admission token. For the
current shared-host scope, that token must explicitly declare
`local_mac_quiet:false` and
`host_context:"concurrent_uncontrolled_local_work"`, plus matching plan/ready
hashes and completed correctness. It never infers approval from elapsed time.

The first prepared execution was stopped before timing for stronger nonvacuity
and floating-point-scope checks. The second prepared execution passed all those
checks but was stopped when quiet-window coordination was cancelled. Both
attempts retain their sources, exact untimed outcomes and closure receipts;
neither had a root START token or any timed capture. The shared-host study is
the first and only executed48-capture timing cohort; no favorable rerun,
substitution or outlier deletion occurred.

All three exact-owned workspaces are physically absent. Binaries, generated
inputs, raw output arrays and build copies were removed by DSP Lab's shared
workspace cleanup. Maintained recipes, plans, scalar metadata, hashes and raw
timing rows remain. No extra timing or device operation is planned here.
