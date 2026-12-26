# Prepared37 offline callback attribution

Both roles fail the unchanged finite gate. Every callback remains counted; these are descriptive groups, not alternative admission passes.

| Paced role | Rows | Wall misses | Also process-CPU misses | Wall-only misses | Miss CPU median / p99 / max (ms) |
| --- | ---: | ---: | ---: | ---: | --- |
| reference37 | 64777 | 218 | 215 | 3 | 4.349625 / 6.341119 / 6.376125 |
| prepared37 | 64777 | 530 | 503 | 27 | 3.293208 / 6.020951 / 6.125292 |

Most wall-cost misses also exceed the budget in measured whole-process CPU. They are not explained solely by wall-only scheduling delay. Process CPU is not callback-thread CPU.

| Case | Reference wall / CPU misses | Prepared wall / CPU misses | Reference miss CPU median / p99 / max (ms) | Prepared miss CPU median / p99 / max (ms) |
| --- | ---: | ---: | --- | --- |
| primary-continuous20 | 56 / 55 | 157 / 156 | 4.992749 / 5.687034 / 5.701792 | 4.817167 / 5.324970 / 5.362583 |
| primary-silence60 | 48 / 48 | 22 / 22 | 4.998583 / 5.509258 / 5.563543 | 4.562250 / 5.065981 / 5.081416 |
| secondary-continuous20 | 9 / 9 | 80 / 79 | 5.559459 / 6.302636 / 6.341416 | 5.363604 / 6.093724 / 6.125292 |
| secondary-silence60 | 37 / 37 | 33 / 33 | 5.634125 / 6.372345 / 6.376125 | 5.427042 / 5.995255 / 6.064042 |
| supplementary-65-continuous20 | 68 / 66 | 238 / 213 | 3.038437 / 3.447022 / 3.464999 | 2.991187 / 3.280958 / 3.374874 |

| Cohort | Rows per role | Reference wall / CPU misses | Prepared wall / CPU misses |
| --- | ---: | ---: | ---: |
| Original four | 57886 | 150 / 149 | 292 / 290 |
| 65 Hz supplement | 6891 | 68 / 66 | 238 / 213 |
| Starts after one second in each case | 63052 | 171 / 168 | 491 / 465 |

| Source phase | Rows per role | Reference wall / CPU misses | Prepared wall / CPU misses |
| --- | ---: | ---: | ---: |
| startup_first1s | 1725 | 47 / 47 | 39 / 38 |
| continuous_after1s | 19638 | 101 / 98 | 453 / 427 |
| initial_sound_after1s | 690 | 4 / 4 | 7 / 7 |
| source_zero_first1s | 690 | 0 / 0 | 1 / 1 |
| source_zero_after1s | 40654 | 0 / 0 | 0 / 0 |
| reentry_first1s | 690 | 45 / 45 | 27 / 27 |
| reentry_after1s | 690 | 21 / 21 | 3 / 3 |

| Recorded CPU start | Reference rows; wall / CPU misses | Prepared rows; wall / CPU misses |
| --- | ---: | ---: |
| 0 | 9526; 120 / 117 | 11295; 323 / 304 |
| 1 | 12783; 56 / 56 | 11745; 135 / 128 |
| 2 | 9713; 34 / 34 | 10459; 45 / 45 |
| 3 | 4766; 8 / 8 | 4599; 27 / 26 |
| 4 | 4640; 0 / 0 | 5204; 0 / 0 |
| 5 | 3912; 0 / 0 | 4376; 0 / 0 |
| 6 | 9923; 0 / 0 | 8894; 0 / 0 |
| 7 | 9514; 0 / 0 | 8205; 0 / 0 |

| CPU endpoint relation | Reference rows; wall / CPU misses | Prepared rows; wall / CPU misses |
| --- | ---: | ---: |
| same_recorded_CPU | 64697; 177 / 175 | 64585; 453 / 428 |
| different_recorded_CPU | 80; 41 / 40 | 192; 77 / 75 |

These partitions retain all startup and source-zero callbacks. Source-zero labels describe input support, not a claim that filter/history state is zero. Starts after one second are an additional view only.

| Continuous case | Same-index matching stable CPU endpoints | Prepared CPU greater / lower | Median prepared−reference process CPU (ms) |
| --- | ---: | ---: | ---: |
| primary-continuous20 | 1786 | 0 / 1786 | -0.129208 |
| secondary-continuous20 | 1716 | 0 / 1716 | -0.130667 |
| supplementary-65-continuous20 | 2142 | 0 / 2142 | -0.116667 |

These matching-index observations argue against the prepared-input scratch/address change itself being slower in the continuous cases. They do not establish a causal speedup: runs were serial with one order, frequencies and intervening migrations were not measured, and endpoint equality is incomplete placement evidence.

The complete callback remains too expensive on many recorded 0–3 starts. More active callbacks starting there gave the prepared run more opportunities to miss; that is a placement confound, not permission to omit them. A small exact cursor/address improvement may reduce work but this run supplies no evidence it can bring 6 ms tails under 2.322 ms.

No new device/build/render/timing/audio operation was performed. Raw source rows are untouched and must remain in the root lossless archive. The recipe validates the inherited full-row/control/FP contracts and uses source-bound DSP Lab timing validation/descriptive summaries, plus the inherited linear-percentile convention.

The matching-index evidence is mostly from recorded starts 4–7. Matching stable 0–3 endpoints occur at only 0 / 12 / 9 callback indices in the 220 / 110.5 / 65 Hz continuous cases. The matched data therefore do not establish a controlled A55 improvement. The unmatched after-one-second A55 populations differ substantially, and their medians cannot isolate the kernel.

| Continuous case | Reference 0–3 starts, all frames | Prepared 0–3 starts, all frames |
| --- | ---: | ---: |
| primary-continuous20 | 76 | 197 |
| secondary-continuous20 | 23 | 106 |
| supplementary-65-continuous20 | 102 | 929 |

Miss-row median wall minus whole-process CPU is only 0.008606 ms for reference and 0.0063775 ms for prepared. Wall-only misses remain real failures, but they are a small part of this run. CPU exposure and per-core throughput are distinct from off-CPU scheduling gaps. No per-callback frequency or full placement trace was recorded.

The next cursor variant is a bounded exact-output experiment; it has not earned full-plugin headroom. A whole-render worker would introduce a separate signal-delay contract: a conservative 128-sample output queue adds 2.902494 ms at this rate, above the previously discussed sub-2-ms fallback. Its delay and signal quality would need explicit acceptance; this failed study cannot qualify that architecture. Actual installed-host callback scheduling remains separate from this standalone process.
