# Independent device29 artifact audit

The candidate fails the callback deadline gate and receives no CPU admission. The actual process exited 0 with the descriptive stopped status and confirmed cleanup. The independent audit verifies all retained evidence without rerunning a capture or accessing the device.

The decisive row is `rich-800-p-12`, pair 4, callback index 11 (ordinal 12, warmup, frames 1408…1535). The deadline is `128/44100 = 2.902494331` ms.

| Observation | Wall ms | Process-CPU ms | CPU endpoints |
|---|---:|---:|---|
| Candidate miss | 3.921559 | 3.914750 | 0→0 |
| Paired reference, same index | 1.035152 | 1.035708 | 7→7 |

The candidate row exceeds the wall deadline by 1.019065 ms and the process-CPU deadline by 1.012256 ms. Wall minus process CPU is 6.809 µs. These observations do not identify a scheduler, core, frequency or DSP cause. The candidate's following row observes 0→6 endpoints; equal endpoints at the missed row cannot exclude movement away and back. [Miss support](/private/tmp/voxshift-twosum29-device-independent-review/miss-support.json) retains ±2 neighbors and paired same-index neighborhoods for every reference and candidate miss.

The last complete case has these candidate wall statistics:

| Cohort | Mean ms | Linear p99 ms | Max ms | Misses ≥ deadline |
|---|---:|---:|---:|---:|
| All callbacks including cold | 0.912072 | 1.035735 | 3.921559 | 1 |
| Warmup | 0.916959 | 1.840024 | 3.921559 | 1 |
| Measured | 0.911495 | 1.033401 | 1.114487 | 0 |

Measured-only headroom does not remove the retained cold miss. The first 13 complete cases pass every absolute cohort gate; only 10 of all 14 complete cases pass every comparative cohort gate. Earlier warmup p99 comparisons fail for `recovery110.5-p+12`, `recovery220-p-12` and `rich-109.5-p+12`. The last case also fails cold/warmup deadline-count and maximum comparisons, plus warmup p99. The prospective stop correctly follows all six pairs of the first case that fails its stop rule. Every global absolute/comparative/count success flag is false. Six cases remain untimed; no positive device-admission file exists.

Independent checks cover:

- All 292 fresh JSON files and their exact finalized process closure; 14 complete cases × 6 alternating pairs × 2 roles × 2290 callbacks = **384,720 timed rows**. Every cold/warmup/measured row is used. All 7,535 reported statistics and gates match exact independent NumPy mean/sum/linear-p99/max/miss reductions and direct paired statistics, with zero mismatches or acceptance tolerance.
- All 60 original-order preflights and **137,400 untimed rows**; four observer controls, 12 stereo pitch gates, all 20 unchanged scalar/local/complete-band/quiet-HF/applicable-harmonic quality cases, eight numeric and 20 spectral calibrations, and 20 exact old17/shared17→fresh original17/shared29 output/control bridges. Timed OWN output/control/format/clock/FP identities equal their own preflights.
- All **seven miss rows**: one candidate wall+CPU miss and six reference wall misses, five also exceeding the CPU deadline. They remain in [deadline-misses.csv](/private/tmp/voxshift-twosum29-device-independent-review/deadline-misses.csv). All 384,720 CPU endpoint pairs are retained; 53 pairs have different observed endpoints. No reference miss cancels the candidate's absolute zero-miss requirement.
- Frozen source manifest `dcef16630e5004f08fe46206024fe3a43be2bfead7d95b73ee8713a998240e56`, published shared29 pin `a565afbbbfeeaeebe193451c12f1a19dc6deb69a`, 59 installed headers, actual source14/COMMON5 and source14/full27 selector4/startup1 target bindings, ARM probe/libraries and separate old17 bridge. The completed actual ARM selector2/4 witness verifies compiled1/2, storage/update/startup1, observed layout equality, finite model output, zero C++ RT allocations and cleanup before the callback plan.
- The CLOSED device window and its three recorded fresh DEVICE-FREE acknowledgements. This was **device exclusivity only**; Mac builds/renders were allowed. Input is buffered before the callback loop, and output/metadata serialization follows it. There is no quiet-Mac or cross-window speedup claim.

Detailed evidence: [device-audit.json](/private/tmp/voxshift-twosum29-device-independent-review/device-audit.json), SHA256 `3fa7a9dde00920328b642f7b177b206212e319a10896665812417f301dc4fb84`. [Candidate headroom CSV](/private/tmp/voxshift-twosum29-device-independent-review/candidate-headroom.csv) contains every completed case and cohort. The finalized source-process SHA256 is `198cd6a1bd6093b213631d0f001f5a4eeeca1a97b58edb28920873941abf1c47`; summary SHA256 is `4e93e7469b7cd8e7cd94f4376a78f41b9909edefd19c242d11f3090000ab4f41`.

No campaign module, validator, admission command, rerender, build or device action was executed by the reviewer. Full audio had already been discarded by owned cleanup; this audit checks retained fresh metrics and digests. CPU endpoints and outside-callback FP snapshots have their documented limits. This SDK fixture does not establish installed-app underruns, scheduling cause, automation/state/natural-material/listening acceptance or physical monitoring delay. Previous shared28 failures retain their outcomes. No production/default, merge, install, restart, release or deployment admission follows.
