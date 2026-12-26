# Primary continuous20 CPU-ID exploration (source/read-only)

All 34,455 callbacks from five completed paced roles remain included and untouched. Across them, all 514 wall-cost misses and 510 process-CPU cost misses begin with recorded CPU IDs 0–3 (709 callbacks). The other 33,746 callbacks begin with IDs 4–7 and have zero operation-cost misses, but still have 275 arrival and 376 completion deadline misses. This is an observed association, not a timing pass or a claim about core type/frequency.

| Role | callbacks starting IDs 0–3 | wall / CPU cost misses | same-endpoint wall misses | changed-endpoint wall misses |
|---|---:|---:|---:|---:|
| baseline34 | 188 | 135 / 134 | 85 | 50 |
| zero-final | 217 | 165 / 164 | 115 | 50 |
| aligned-final | 142 | 100 / 99 | 82 | 18 |
| nominal-final | 15 | 5 / 5 | 3 | 2 |
| consumer-exact | 147 | 109 / 108 | 74 | 35 |

Nominal’s five miss indices are 11–13 and 1859–1860. Callback 13 records 0→4 at 4.000 ms, followed by callback 14 at 1.002 ms on 4→4; callback 1860 records 0→6 at 3.929 ms, followed by callback 1861 at 1.021 ms on 6→6. All roles first miss at callback 11 (scheduled about 31.927 ms), so startup work matters. Later misses remain. In total, 359/514 wall misses have equal recorded endpoints, so endpoint migration alone cannot explain them.

Nominal has only 15 callbacks beginning on IDs 0–3, versus 142–217 in the other roles. That scheduling exposure difference strongly confounds raw role comparisons. Endpoint IDs do not provide residency, type, frequency, governor or thermal evidence; same endpoints permit intervening migration. Whole-process CPU is not callback-thread CPU. Exact raw source paths, byte sizes and SHA-256 identities, all denominators/pairs/windows, original miss indices and nominal raw neighborhoods are in the JSON report.

Proposed follow-up is source-only and requires root review plus a fresh device window after the current END. First perform a bounded read-only SDK VerifiedRemote inventory of online/allowed CPU IDs, topology, actual cpufreq policy membership/governor/frequency and thermal snapshots. Identify the actual MPC PID/starttime and, only if reliable source/SDK mapping exists, audio-thread policy/allowed masks through procfs; thread names alone remain inconclusive. No signals, ptrace, affinity or scheduler writes to MPC.

Then compare unchanged baseline34, consumer-exact and nominal-final diagnostic children on predeclared numeric IDs 0 and 4 only if both are online/allowed. Otherwise defer instead of choosing replacements from timing. Proposed fixed six-cell order: baseline/0, consumer/4, nominal/0, baseline/4, consumer/0, nominal/4. Each gets its original own-CPU oracle followed by the original 20-second paced fixture, all 6,891 rows and unchanged output/FP/deadline gates. Existing taskset may pin only the exact-owned diagnostic child before cadence, with a separately reviewed guard proving its mask. Propose an eight-minute inclusive bound with incomplete evidence retained and no retry; one observation per pair is exploratory and needs separately frozen replication before promotion.

Governor inventory is read-only. A governor is a policy-level setting, not process-local; no governor modification, production affinity/default change, install or restart is proposed. This work made no device call, new test or rerun.

Historical retained evidence now supports a heterogeneous-core hypothesis: [device34 raw inventory](/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/device34/summary.json) (`$.device.cpu`, SHA-256 `f2668709bdb0dd58901513805e12f82b3187e2489cf01e546a9280207aa6d1b5`) comes from the run dated **2026-12-25 18:08:25–18:22:19 UTC**; the CPU read has no separate timestamp. It records implementer `0x41`, parts `0xd05` on IDs 0–3 and `0xd0b` on IDs 4–7. The [earlier ARM functional report](/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/rolling100/arm-functional064.json) (SHA-256 `fbed2c16721912779cc65cb7f7b053f172421dbd01cd8ef2b22487619a2d139a`, `$.device.cpu_cores` and `$.device.cpu_families_by_part`) records the same raw fields and labels them Cortex-A55/Cortex-A76. That report has no embedded acquisition date; its file mtime **2026-12-24 01:21:48 UTC** is file provenance only, not a claimed capture date.

These are historical records, not a fresh inventory of current topology, frequency/governor, allowed masks or actual MPC audio-thread scheduling. They strengthen the placement hypothesis without proving causality; the separately coordinated matched-placement and read-only inventory proposal remains prospective, with no admission change.
