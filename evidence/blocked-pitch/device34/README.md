# Device34: stopped after the first timing case

**CPU admission is false.** All 80 untimed device preflights passed, including
twelve stereo output-pitch checks, all twenty unchanged numerical/spectral
gates, the strict original17/COMMON5 bridges and all twenty SDK32-to-SDK34
numeric stream comparisons. The first timing case, `rich-220-p-12`, then
completed all six alternating AB/BA pairs and triggered the original stopping
rule. The remaining nineteen cases were not timed. There was no retry or
complete-cohort admission.

The target is 44.1 kHz with a fixed 128-frame callback: the deadline is
`128/44100 = 2.902494331` ms. This study times the complete `processReplacing`
call from its first callback, with 242 warmup and 2,048 measured callbacks per
process. Cold rows remain in both the full and warmup cohorts. These callback
execution times do not measure recognition, physical monitoring or added
algorithmic delay.

| Cohort | Role | Mean ms | P99 ms | Max ms | Deadline misses |
| --- | --- | ---: | ---: | ---: | ---: |
| Including cold | Baseline | 1.048202 | 1.190609 | 1.901998 | 0 |
| Including cold | Candidate | 1.192825 | 1.354529 | 5.430950 | 5 |
| Warmup | Baseline | 1.026905 | 1.191484 | 1.901998 | 0 |
| Warmup | Candidate | 1.190487 | 1.664405 | 5.430950 | 5 |
| Measured | Baseline | 1.050719 | 1.190064 | 1.281609 | 0 |
| Measured | Candidate | 1.193102 | 1.352486 | 1.453405 | 0 |

All five candidate misses occurred in the sixth pair (index5, candidate then
baseline), callbacks11–15 using zero-based process indices:

| Callback | Wall ms | Process CPU ms | Observed CPU before/after |
| ---: | ---: | ---: | --- |
| 11 | 5.045359 | 5.047583 | 0 / 0 |
| 12 | 5.430950 | 5.433458 | 0 / 0 |
| 13 | 4.961649 | 4.963875 | 0 / 0 |
| 14 | 5.157361 | 5.159875 | 0 / 0 |
| 15 | 4.982940 | 4.984875 | 0 / 0 |

Callback16 observed CPU0→4 and wall1.461574 ms; callback17 observed4→4 and
wall1.150650 ms. The telemetry probe records outside-callback CPU IDs, not
internal operation timings or CPU frequency. These observations do not
establish the cause of the misses. The probe's whole-callback boundary and
the shared block's history/commit/estimate conditions are identified in the
completed handoff. No affinity, governor or scheduler adjustment was used.

The stopping rule finishes all six pairs for the current case, then stops
before the next case if any candidate wall row reaches the deadline, any
cohort p99 exceeds2.4 ms, or its maximum reaches the deadline. Final admission
also requires mean≤2 ms and deadline count/p99/max no worse than baseline in
every cohort across all twenty cases. Here the five warmup misses fail the
absolute gate, and candidate p99/max also regress in the measured cohort.
Zero measured misses do not waive either failure.

The earlier 65-Hz next009/dev22 result in
[round two](../../../docs/ROLLING_LATENCY_ROUND2.md) recorded one miss among
12,288 **measured** callbacks:2.907132 ms wall and2.517082 ms process CPU.
The memo010/dev23 mode1 result also had one measured miss at2.917333 ms.
Those candidates and source/tracker compositions differ from this 220-Hz
SDK34 case. Their older probe timed only callbacks at indices≥242, so their
warmup timings are unavailable. Total miss counts across those windows do
not rank the candidates. This study's direct paired comparison remains
baseline0 versus candidate5 under its declared cold-inclusive policy.

The candidate is SDK34 selector6/snapshot1, using DSP Lab
`f3918c06f135b2a4a621f492a584627b6115c55f` (`1.2.0.dev32`) and actual
`BlockedRollingYin8`. The paired baseline is completed SDK32
selector5/snapshot1, runtime30. Capture tooling is separately bound to
`9907517c53538c7f931437ab9368131868d1fe37` (`1.2.0.dev31`). Setup and
provenance bind the completed Native80 and actual ARM member prerequisites.

All twelve files in [raw-timing](raw-timing/) are byte-exact copies, retaining
all27,480 four-column callback rows, CPU endpoints and duplicate metadata.
Each timed process matches its own role's untimed complete-output/control/FP
identity. Cross-role byte equality is descriptive. All80 preflight origins,
controls, FP snapshots, exits and twelve stereo pitch observations remain in
[untimed child metadata](untimed-child-metadata.json) and the summary. The
183,200 untimed callback rows are represented losslessly by `[0,0,-1,-1]`
templates with counts; separate CPU boundaries use `[-1,-1]` templates.

The [recomputed report](raw-timing-recomputed.json) reproduces all pooled
wall/process-CPU means, linear p99s, maxima, miss counts and original gates
exactly, and lists every miss and untimed case. The actual child/parent exits,
cleanup and source bindings are retained. Both outer and stage exits were0;
all twenty local case workspaces were physically absent after cleanup, and
the exact-owned remote files and empty directory were removed. The original
frozen sources and all176 process evidence hashes matched after completion.

The [retention index](retention-index.json) maps original/exported hashes,
bytes and transforms. Only derived copies compact dense synthetic grids and
supports using the existing qualification34 compactors; scalar/whole/worst
support records, spectral worst cells/harmonics, settings, thresholds,
failures, strict historical bridges and null/missing values remain visible.
Timed files are never compacted. The original acquisition records remain
unchanged locally. The existing qualification34 index is unchanged.

The [publication scan](publication-scan.json) checks the explicit UTF-8 text
allow-list and known identifier/secret patterns. No audio, private material,
binary, environment, SDK/framework/shared header body or actual
authorization/START/claim/coordination record is exported. Local authority
records remain hash-only. The [research archive](../../../research/blocked-pitch/device34/)
contains the historical thin recipes and retention verifier. This result
grants no installed-scheduler, listening, physical-latency, production or
default-promotion acceptance.
