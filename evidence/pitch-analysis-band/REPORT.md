# Failed70Hz–15kHz detector study

The requested detector-only filter did not achieve zero-miss admission. It remains unpromoted; the user authorized software alternatives. No archive file changes the maintained renderer, detector, defaults, controls, dependency pin or installation.

At44.1kHz/128frames the deadline is2.902494331ms. Twenty synthetic cases each used six fresh-process alternating AB/BA pairs,242 warmup and2,048 measured callbacks per run. Every stored row is retained in the audit; no exclusions, normalization, fitted alignment, overhead subtraction or retry was used.

| Cohort | Reference80Hz/10kHz | Candidate70Hz/15kHz |
| --- | ---: | ---: |
| All callbacks per build |274,800|274,800|
| All wall deadline misses |36|59|
| All process-CPU deadline misses |34|57|
| All wall p99 |1.894425ms|1.911051ms|
| All wall maximum |5.703986ms|6.589799ms|
| Measured-only callbacks per build |245,760|245,760|
| Measured-only wall misses |0|0|
| Measured-only wall p99 |1.887134ms|1.903467ms|
| Measured-only wall maximum |2.160433ms|2.270977ms|

All misses lie within the first242 callbacks, at indices9–48; none is callback0. The independent audit made14,333 checks with zero mismatches across240 timed records,40 untimed preflights and549,600 callback rows. Its OWN checks validate recorded output/control identities; already-discarded audio cannot be rehashed independently.

All20 case/cohort wall and process-CPU statistics, warmup included, remain in [the scalar report](summary.json). The table below displays all-callback wall statistics in milliseconds; the JSON retains original seconds and every declared cohort.

| Case | Misses reference/new | p99 reference/new(ms) | Maximum reference/new(ms) |
| --- | ---: | ---: | ---: |
|rich-65-p-12|0/0|0.883482/0.967776|2.772367/2.695657|
|rich-65-p+12|0/0|0.892994/0.987902|2.695656/2.231894|
|rich-90-p-12|1/0|0.980091/0.904369|2.913246/2.292271|
|rich-90-p+12|0/0|0.986913/1.000444|2.449774/2.089848|
|rich-109.5-p-12|0/1|0.968360/1.669140|2.684573/3.856229|
|rich-109.5-p+12|0/2|0.981371/1.575626|2.784033/4.960509|
|rich-110.5-p-12|1/4|1.901604/1.961803|5.056178/6.370171|
|rich-110.5-p+12|1/5|1.947802/1.806810|5.703986/6.308335|
|rich-220-p-12|4/3|1.501832/1.611501|5.136096/5.127637|
|rich-220-p+12|1/3|1.560345/1.579125|2.947662/5.000758|
|rich-800-p-12|4/7|1.229116/1.326536|4.247947/4.305990|
|rich-800-p+12|0/20|1.311254/1.322744|1.812464/4.168610|
|boundary110.5-hf-quantize-drive100|0/2|1.957313/1.930771|2.733572/3.763475|
|rich220-hf-robot-drive100|0/3|0.906994/2.034137|2.695946/6.589799|
|recovery110.5-p+12|0/0|1.877216/1.925813|2.505775/2.545734|
|recovery220-p-12|9/0|1.636877/1.601001|5.016508/2.257559|
|rich-noise220|0/0|0.994496/0.988193|2.753989/2.672613|
|hf-only12k20k-robot-drive100|6/1|1.608243/1.593916|3.757641/3.785058|
|opposite220-quantize-drive100|9/7|1.576500/1.590970|5.051508/5.130260|
|one-sided110.5-transients-robot-drive100|0/1|1.752088/1.880894|2.635278/5.995658|

The [complete95-row miss index](miss-index.json) includes callback/sample indices, pair order, wall/process-CPU values and exact raw-record hashes. The [raw audit](audit-result.json) and [280-record index](raw-file-index.json) bind the retained local arrays. [Retention details](local-retained-records.json) explicitly preserve those records outside Git.

The original timing probe did not record CPU-boundary IDs or FPCR/rounding snapshots. Only source-level SDK FZ behavior is available: `ScopedDenormalsOff` sets FZbit24 within processing and restores caller FPCR. Later alternative telemetry cannot be applied retroactively.

An [untimed native diagnostic](native-routing-diagnostic.json) for the109.5Hz fixture with12kHz/15kHz additions found no measured eligible frames in the original filter, versus48,416 confirmed/eligible frames and262,144 active-correction frames in the candidate. The candidate estimate was111.097271–111.099840Hz, incorrectly opening the110Hz rendering route for that true109.5Hz source; measured model updates changed from0 to2,642. This supports changed native work, not attribution of any particular ARM wall outlier. Bare-engine physical gain and native rounding/libm context are distinct from the SDK timing run.

The [SDK lifecycle source review](sdk-lifecycle-source-review.json) identifies a separate callback0 redundant reset; no recorded miss occurs there. It does not explain the recorded miss locations. The [initial attempt notes](retained-attempt-notes.json) preserve the superseded1second local-runner timeout and ARM CPU-argument parsing failure without bulk logs. Neither is a scored device timing result.

Actual SDK back-to-back callback observations are distinct from installed MPC audio-device underrun counters, loaded-project qualification, listening acceptance and physical monitoring delay. Both complete streams miss startup deadlines; measured-only zero counts do not erase that failure.

[Exact historical source, recipes and complete11-file proposal patch](../../research/pitch-analysis-band/README.md).
