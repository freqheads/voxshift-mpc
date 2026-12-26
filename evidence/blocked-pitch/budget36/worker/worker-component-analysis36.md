The completed six-run ARM analysis-component comparison retained all JSONL rows. All six runs have 2,068 startup-inclusive callbacks at 44.1 kHz / 128 frames; CPU placement was uncontrolled. This excludes synthesis and input filters and establishes no whole-plugin speedup or sound claim.

| Run | Mode | Callback max / p99 (µs) | Cost / completion / arrival misses | Arrival late max (µs) | Whole-process CPU (s) |
|---|---|---:|---:|---:|---:|
| 01-sync-6 | sync | 3026.411 / 887.368 | 2 / 3 / 0 | 314.577 | 1.039656 |
| 02-async-6 | async | 21.584 / 4.667 | 0 / 0 / 0 | 236.221 | 1.450545 |
| 03-async-6 | async | 50.168 / 4.667 | 0 / 0 / 0 | 240.037 | 1.511655 |
| 04-sync-6 | sync | 3180.415 / 3023.164 | 47 / 115 / 0 | 491.896 | 1.368165 |
| 05-sync-6 | sync | 3181.289 / 2907.401 | 22 / 42 / 0 | 604.932 | 1.146114 |
| 06-async-6 | async | 28.001 / 4.959 | 0 / 0 / 0 | 316.453 | 1.472974 |

| Run | Input/output drops | Observed jobs | Selected / confirmed / provisional | Tone selected / 1,378 | Selected age p99/max (samples) | Stale/progress/crossing expiry |
|---|---:|---:|---:|---:|---:|---:|
| 01-sync-6 | 0/0 | 2068/2068 | 1370/1361/1368 | 1369 | 28.00/374 | 0/0/0 |
| 02-async-6 | 0/0 | 2068/2068 | 1359/1355/711 | 1357 | 156.00/374 | 6/6/651 |
| 03-async-6 | 0/0 | 2068/2068 | 1330/1326/698 | 1328 | 156.00/374 | 35/35/635 |
| 04-sync-6 | 0/0 | 2068/2068 | 1370/1361/1368 | 1369 | 28.00/374 | 0/0/0 |
| 05-sync-6 | 0/0 | 2068/2068 | 1370/1361/1368 | 1369 | 28.00/374 | 0/0/0 |
| 06-async-6 | 0/0 | 2068/2068 | 1360/1356/711 | 1358 | 156.00/374 | 5/5/652 |

| Mode (3 runs / 6,204 rows) | Callback max/pooled p99 (µs) | Cost/completion/arrival misses | Total CPU (s) | Selected/confirmed/provisional | Tone selected / 4,134 |
|---|---:|---:|---:|---:|---:|
| sync | 3181.289/2939.404 | 71/160/0 | 3.553934 | 4110/4083/4104 | 4107 |
| async | 50.168/4.958 | 0/0/0 | 4.435174 | 4049/4037/2120 | 4043 |

Cost misses use the exact 2.902494331 ms budget; completion misses are completion-minus-deadline≥0; arrival misses are lateness≥ceil period of 2.902495 ms. p99 uses linear interpolation. All jobs/cumulative costs and suspended final drains are complete. Sync worker queue counters are 0 because it calls the processor directly; its observed cumulative job count remains 2,068 per run. Input/output drops and processor errors are 0.

The actual ARM --check passed 360 exact worker snapshots plus epoch/order/future/malformed/stale/starvation/reset/expiry and worker RNE/restore checks. Reported callback C++ new/delete and latest-response job new/delete/FP failures are 0 in all runs. Earlier responses from multiple-response callback drains and final control-drain responses lack accumulated flags; JSON records exact omitted counts. Callback caller FP and arbitrary malloc/free are not instrumented.

Coverage means result availability, not independent voiced/pitch accuracy. Each run contains 689 callbacks at 220 Hz, 689 at 110.5 Hz and 690 zero-input callbacks. JSON includes all per-phase packet/selected/confirmed/provisional coverage and selected-age/progress-lag distributions. Confirmed-expiry counts are 0; stale/progress/crossing expiries remain visible above. Selected age combines confirmed and provisional evidence: the 157-sample cap applies to confirmed evidence, while provisional evidence uses its candidate period; a selected maximum of 374 samples therefore does not itself contradict the confirmed limit.

Async callback tails are shorter in this component, while whole-process CPU and freshness/coverage must be considered separately. It consumes before submitting the current 128-frame job, so returned evidence lags at least 128 samples. One-period provisional expiry consequently rejects periods shorter than 128 samples (F0 above 344.53125 Hz); those frequencies were not tested here. This remains a source-derived high-F0 blocker.

Source and binary identities match the worker plan. Root applied current workspace tracker `9d73…` only after worker completion (integration receipt1798242638.9706519; worker ended1798242538.07791). Historical worker origin remains the frozen SDK34 tracker `0505…`, not the new consumer resolver. Original plan/raw evidence are unchanged; source mapping/diff is retained in JSON.

Whole-process CPU includes worker start/stop and suspended drain; row CPU intervals can include worker overlap. Core placement/affinity was uncontrolled, with no per-row core IDs or separate governor/thermal/scheduler controls. No complete-plugin deadline, xrun, audio latency, listening or promotion result follows.

Source anchors: worker36.cpp:58–60,193–231,298–305,471–554,565–596.
Structured report: /private/tmp/voxshift-budget36/worker-component-analysis36.json
Worker source SHA256: e83bc0aff8d2669e9086f55532556a415cba68c649b3563ea51bd76cb83f5304
Summary SHA256: 0f3780ce09ea606d4b71f3c7152be9daa2678d9a9266db0c45970b10e72e0485
