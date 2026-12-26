# Postmeasurement inventory36 analysis

The fresh read-only inventory completed in **1.046 s** at **2026-12-25T23:49:57.351615+00:00**, with four command exits0, SDK close and owner-window bounds recorded. Exact source paths/hashes and all57 task records are retained in `inventory-analysis36.json`; original text is untouched.

| CPU IDs | raw Arm part | scheduler capacity | cluster | cpufreq policy | postmeasurement current / max | governor |
|---|---|---:|---:|---|---|---|
| 0–3 | `0xd05` | 397 | 0 | policy0: 0–3 | 1800 / 1800 MHz | performance |
| 4–5 | `0xd0b` | 1024 | 1 | policy4: 4–5 | 2400 / 2400 MHz | performance |
| 6–7 | `0xd0b` | 1024 | 2 | policy6: 6–7 | 2400 / 2400 MHz | performance |

All IDs0–7 are online/present/possible, implementer`0x41`, package0, individual thread-sibling masks and core-sibling mask0–7. Retained historical mapping labels d05/d0b Cortex-A55/A76. Capacity is scheduler-relative, not measured throughput. Raw frequency units are kHz; these are postmeasurement values, not historical callback clocks. Thermal snapshots are61.000–61.923°C; no throttling conclusion follows.

The verified `acvs` service MainPID1171992 has executable basename`MPC`, stable PID/starttime/executable across the snapshot, and57 observed tasks: **37 policy0/SCHED_OTHER;20 policy2/SCHED_RR**. RT priorities among those20 are thirteen at10, five at20 and two at1. Allowed masks are0–7 for29 tasks; the other28 have singleton masks (1×9,2×1,3×13,4×1,5×1,6×1,7×2). Main thread is policy0, mask0–7.

The observed names `AudioWorker0`/`1`/`2`/`3` have singleton masks4/5/6/7 and RR rt_priority20. The truncated Name`Audio Processin` has mask7 and RR rt_priority20. These are **labels and scheduler records, not identification of VoxShift’s callback thread**. Every Name/TID/mask/policy/priority is in the JSON. `/proc/.../sched` internal priority,stat priority,nice and user RT priority are retained as separate fields.

The inventory shell is policy0/SCHED_OTHER,nice0,mask0–7. This shows a different observed context from the pinned MPC tasks; it does not retroactively prove exact prior standalone-worker scheduling. Known-host/key checks bind transport/endpoint policy, not callback scheduler behavior. The framework documents audio-thread process calls and no allocation/locking/logging/filesystem inside them (`framework/mpc_plugin.h:11–18`), but the retained record establishes no OS-TID mapping or specific RR/affinity API guarantee for native plugin callbacks.

For a next **separately authorized** fair comparison, freeze counterbalanced repeated diagnostic-child placements on numeric CPUs0 and4, revalidate actual child eligibility, preserve unchanged role binaries/arithmetic, original own-output/FP oracles and every128-frame/44100Hz startup/later row. Leave governors and all native MPC thread settings unchanged. This can test a placement intervention; it cannot explain historical per-callback frequency. Before native-host parity/admission claims, establish a documented or supported callback-to-TID mapping and qualify the complete active VoxShift callback under the actual supported host policy, including delivery/tails/deadlines and audio evidence. No affinity experiment or further device/test action was performed or authorized by this analysis.
