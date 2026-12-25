# Deferred SoA TwoSum: callback target remains open

The candidate failed the declared complete callback gate. Fourteen cases
completed all six AB/BA pairs; one cold callback in `rich-800-p-12` took
**3.921559 ms wall / 3.914750 ms process CPU**, against **2.902494 ms** at
44.1 kHz/128 frames. It was pair4, zero-based callback11, in warmup, with
CPU endpoints0→0. The prospective stop then left six cases untimed. No row
was excluded or retried. The admission validator refused this incomplete run.

All native and MPC preflights passed: 60 per target, 20 unchanged unfitted
numerical/spectral/quiet-HF/applicable-harmonic cases,12 stereo pitch gates,
calibrations and20 exact old17-to-fresh29 reference bridges. Native maximum
synthetic pitch error was0.242365 cents. Candidate/reference equality in8/20
preflight cases is descriptive. The separate [54-case vocal preservation run](vocal-preservation-summary.json)
also passed on this Mac; all own replays matched and generated audio was
removed. Private inputs and per-case vocal evidence remain local.

Independent device audit checked all292 JSONs,384,720 timed and137,400
untimed callback rows, and7,535 reported statistics/gates with zero mismatches.
Candidate retained1 wall/1 CPU miss; reference retained6 wall/5 CPU misses.
All seven miss rows have ±2 neighbors and same-index opposite-side support.
Thirteen cases pass all absolute cohorts; ten pass all comparative cohorts.
Global complete-cohort/headroom/comparison/count flags remain false.

The paired reference at the candidate miss index used1.035152 ms wall /
1.035708 ms CPU with endpoints7→7; the candidate's next row observes0→6.
These outside-clock endpoints do not establish migration timing, clock rate,
scheduling or the cause of the outlier. No causal or cross-window speedup
claim follows. This was a coordinated **device-only** window: Mac work could
continue, all synthetic input was buffered before the MPC callback loop, and
output/metadata serialization followed it. All three device holds were
released and exact owned remote payloads were removed.

Separate final-source compatibility, guard/lifecycle/allocation checks and
ordinary Studio native/VST3 checks pass their declared scopes. The actual
[current rolling VST3](compatibility/rolling-vst3-receipt.json) also passes its
full adapter and six-method host scope, including 35 exact complete
native/export/mono comparisons and zero declared queue; its historical helper
count refusal is retained separately from the six-method validation gate. Five maintained
compile tests cover selector4 traits and invalid public-renderer compositions.
The actual MPC member witness reports requested4/compiled2/separate/deferred8/
startup8 with zero C++ processing allocations and old2/new4 layout equality.
These results do not override the failed callback gate.

Studio remains the default. Broader current-path event/response/state checks,
listening and physical monitoring latency remain separate. No installation,
restart, production/default promotion or installed-app underrun result is
claimed. Zero output queue, pitch/model acquisition and callback compute are
distinct measures.

[Scalar result](summary.json) · [full target summary](device/summary.json) ·
[independent audit](device-review/device-audit.json) ·
[all misses](device-review/deadline-misses.csv) ·
[miss support](device-review/miss-support.json) ·
[source recipes](../../research/twosum-pitch/README.md) ·
[complete local metadata index](local-retained-records.json).
