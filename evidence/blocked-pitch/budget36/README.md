# Budget36 retained results

The [main report](../../../docs/ROLLING_BUDGET36.md) describes the outcome:
all 100 investigations and the full pilot completed, but no complete-plugin
version passes zero cost misses plus the declared 20% maximum-cost headroom.
The analysis worker shortens component callbacks while increasing process CPU
and losing pitch-evidence coverage; it is not enabled in the plugin.

| Location | Evidence |
| --- | --- |
| `pilot/pilot-selection36.json` | Frozen selection, 20 validated pairs, exact ARM output hash gates, all five failed timing results |
| `device/archive-manifest.json` | Exact member hashes for complete losslessly archived pilot, worker and read-only inventory records |
| `worker/worker-component-analysis36.json` | All six runs, callback tails, process CPU, evidence ages/expiry, coverage and observation limits |
| `pilot/full-pilot-cpu-exploration36.json` | All 289,430 paced rows grouped by recorded CPU ID, with no masked acceptance pass |
| `inventory/inventory-analysis36.json` | Postmeasurement topology, governors and verified MPC task scheduling snapshot |
| `shared/` | Shared suite, setup failure, browser follow-up, wheel/sdist/CMake, fresh Git-pin installation and maintained compile checks |
| `consumer-exact/`, `grid-quality/`, `integration/` | Exact tracker/native preservation, first changed-grid failure and actual SDK/VST3/state coverage |
| `history/` | Premeasurement review/binding changes and initial sandbox-denied connection with zero device commands/captures |
| `root-retention-map.json` | Original-to-repository file identities and retention scope |

The `.tar.gz` files hold only original text metadata, JSONL and small logs/PID
records. Every member was read back and matched its original SHA-256. Individual
records retain their original paths and expired grants. The archive manifest
maps those records without changing their bytes. No audio, sample arrays,
private recording fingerprints or generic DSP headers are included.

Root source changed to the tested resolver only after the worker measurement
finished. The worker analysis binds the matching frozen SDK34 source and records
that later mutation; it does not claim the worker compiled the new resolver.
The shared first-line comment correction likewise preserves both historical
and current hashes without asserting unchanged mutable source.

See [the source recipes](../../../research/blocked-pitch/budget36/README.md).
