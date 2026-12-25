# Four-lag replay qualification

The full native and MPC signal cohorts pass. The declared MPC callback screen
stops after its second complete case because one cold callback exceeds the
deadline. **Rolling remains opt-in; this study grants no production CPU
admission.** Eighteen cases remain untimed.

The runtime is DSP Lab `8a2b8359943843c3a99485769f4d340724faedc1`
(`1.2.0.dev30`), consumer source14 anchored at `e7f8923`, with the recorded
full27 composition. The timing partners differ only by pitch backend4/5.
Original17 COMMON5 is the separate numerical reference.

All timings below include cold callbacks, six alternating AB/BA pairs per case,
242 warmup plus2,048 measured callbacks per process,44.1kHz and fixed128frames.
The deadline is2.902494331ms. No callbacks, failures or successful runs were
excluded or retried; no scheduler, governor or affinity setting was changed.

| Case | Partner | Mean ms | p99 ms | Maximum ms | Misses |
| --- | --- | ---: | ---: | ---: | ---: |
|220Hz, Pitch−12/Formant+12|baseline4|1.075|1.222|4.719|4|
|220Hz, Pitch−12/Formant+12|candidate5|1.031|1.182|1.287|0|
|110.5Hz, Pitch+12/Formant−12|baseline4|1.304|1.469|2.020|0|
|110.5Hz, Pitch+12/Formant−12|candidate5|1.263|1.429|2.984|1|

The miss is pair0/callback11, starting at frame1408: wall2.98412ms and thread
CPU2.965667ms. Endpoint CPU IDs were0/4; these observations do not identify a
cause. All six pairs finished before the prospective stop. Post-warmup zero
misses do not erase the cold failure. These are standalone SDK observations,
not installed-MPC application underrun counters or a worst-case upper bound.

Both targets pass80 untimed captures,12 stereo pitch checks,20 original17
reference bridges and20 current4/candidate5 complete-output byte comparisons.
Native checks retain a maximum output-pitch error of0.242366cents against25.
Original numerical/local/spectral/quiet-HF/harmonic policies and calibrations
remain unchanged. Actual native and ARM member witnesses pass production/off
contraction, layout, output and allocation checks. Probe FP snapshots observe
caller RNE/restoration outside callbacks; they do not observe every internal
FP instruction or FPSR event.

The local54 vocal-preservation cases pass their existing numerical/spectral
policy and108 own replay pairs across216 actual host observations. The
[sanitized aggregate](vocal-preservation-summary.json) contains no recording
identity, input hash, private path, per-case measurement or audio. This is
preservation evidence, not natural pitch/formant ground truth or listening.

The actual rolling VST3/native format integration also passes:200 compiled
adapter audio cohorts,8,624 linked gestures,8,192 exact callbacks,4,276 editor
gestures, and all six actual host methods with27 static cases. The initial
sandboxed host aborted inside macOS application registration when opening the
editor. Its records are preserved under `compatibility/aborted-sandbox-attempt`.
The unchanged host passed with desktop access; no test assertion or product
code changed. The historical helper's stale five-test false return is retained
and is not counted as a successful command; the explicit six-method wrapper is
the acceptance result.

The80Hz–10kHz detector baseline is retained. The earlier requested70Hz–15kHz
trial increased observed misses and remains [unpromoted](../../pitch-analysis-band/REPORT.md).
These analysis filters do not filter the audible output.

`retention-index.json` maps exact retained bytes and names the compact quality
derivatives. All24 timed child records retain every raw callback row; their
statistics were independently recomputed exactly during retention. Untimed
child metadata, complete gate summaries and named whole/worst-cell/harmonic
results are retained without duplicating dense window grids. Original dense
JSON remains local while active acceptance bindings require it. Generated
audio was removed. Private vocal evidence remains local. Compiler caches,
objects and other disposable build files are not included here; the VST3
finalizer records81,226,402bytes removed. Qualified uninstalled binaries remain
local as active comparison inputs.

The [frozen adapters](../../../research/interleaved-pitch/qualification30/) keep
their original paths as historical provenance. They require the recorded
artifacts and SDK; copying them alone does not authorize or reproduce a new
capture. Zero queued samples, pitch acquisition, transformed response, callback
execution and physical monitoring delay remain separate quantities.
