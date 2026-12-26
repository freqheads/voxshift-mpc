# Full20-cell pilot CPU-ID exploration

All **289,430** paced callbacks from20 completed cells are included. This extends the34,455-row primary-continuous subset; raw files and the original failed timing gate remain unchanged. CPU partitions provide no masked pass, and root’s final selection remains **NO_WINNER**.

| Recorded grouping | callbacks | wall cost misses | process-CPU cost misses | arrival misses | completion misses |
|---|---:|---:|---:|---:|---:|
| All rows | 289,430 | 1,560 | 1,439 | 1,383 | 3,737 |
| before IDs0–3 | 151,738 | 1,560 | 1,439 | 553 | 2,630 |
| before IDs4–7 | 137,692 | 0 | 0 | 830 | 1,107 |
| other/unavailable | 0 | 0 | 0 | 0 | 0 |
| same before/after ID | 288,556 | 1,218 | 1,104 | 1,157 | 3,195 |
| different before/after IDs | 874 | 342 | 335 | 226 | 542 |

| Role, all four cases | callbacks | wall / CPU cost misses | arrival / completion misses | before IDs0–3 callbacks |
|---|---:|---:|---:|---:|
| baseline34 | 57,886 | 573 / 456 | 218 / 1662 | 2,060 |
| zero-final | 57,886 | 261 / 260 | 321 / 541 | 37,401 |
| aligned-final | 57,886 | 147 / 146 | 134 / 268 | 38,329 |
| nominal-final | 57,886 | 234 / 233 | 248 / 474 | 37,535 |
| consumer-exact | 57,886 | 345 / 344 | 462 / 792 | 36,413 |

Wall and process-CPU cost misses use the unchanged exact128/44100-second budget; arrival/completion values are the original cadence flags. Every per-cell, per-role, per-case, CPU-ID and endpoint-relation denominator reconciles to the all-row totals. Exact raw identities and detailed counts are in `full-pilot-cpu-exploration36.json`.

The counts describe association only. Before/after CPU queries do not continuously trace residency; equal endpoints can hide migration. Serial case/role order, unequal placement exposure, source work, temperature and clock histories confound causal attribution. Whole-process CPU is not callback-thread CPU. Fresh postmeasurement parts/capacities/governors and MPC taskNames do not reconstruct past callback frequencies or identify VoxShift’s native callback thread.

No miss was discounted,masked,reclassified or frequency-normalized, and no case/gate was changed. A future matched process-local diagnostic placement study and a separate supported native-host callback/scheduler qualification remain proposals requiring fresh coordination and authorization. No new device/test/rerun was performed.
