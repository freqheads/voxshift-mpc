# Opt40 standalone ARM screen: all roles fail callback admission

The device screen completed successfully in **61.5 seconds**, including all
24 captures, exact own/cross-role output/control/FP checks and remote cleanup.
Every role failed the unchanged callback and 20% headroom gates.

| Role | Cost misses / 3,449 paced callbacks | Headroom breaches | Maximum callback cost |
| --- | ---: | ---: | ---: |
| Baseline | 314 | 360 | 6.641411 ms |
| Agreement cache | 412 | 512 | 6.843541 ms |
| Cache + paired-FFT mirror | 332 | 401 | 6.663287 ms |

The exact callback period is `128/44100` seconds (2.902494331 ms). A cost at or
above the period is a miss; the allowed maximum is 80% of the period
(2.321995465 ms). Cadence arrival/completion misses are recorded separately.
There is one paced observation per role/case and CPU placement differs.
**No causal speedup or gains claim follows from these comparisons.**

The four synthetic rich-source cases use the unchanged practical35 generator:
220 Hz P-12/F+12, 110.5 Hz P+12/F-12, 65 Hz P-12/F+12, and 110.5 Hz
P+12/F-12 with 0.5 seconds sound / 1.3 seconds zero / 0.7 seconds sound.
Each segment rounds up to whole 128-frame callbacks at 44.1 kHz. Each role has
an ARM-own unpaced oracle and a paced capture for every case. All **20,694 raw
callback rows**, including all 10,347 paced rows, every CPU endpoint/migration,
cold start, quiet interval and reentry remain retained. No rows or CPUs were
filtered, no clocks fitted, and no capture retried. Mac output was not the ARM
oracle. This standalone result does not accept the installed app, full workload,
sound/listening or physical monitoring latency.

No plugin was installed, no app restarted, and no MPC transport, scheduler,
priority, affinity, governor or user asset changed. The root announced END to
the contacted owners. The original controller's final `active` tag is a stale
annotation preserved in its exact summary; finalized/closed/owned-directory
cleanup fields establish that the completed process is gone.

## Retained evidence

- [screening-summary.json](screening-summary.json) retains concise findings,
  complete CPU counts, every miss/max and the failed gates.
- [screening-evaluation.json](screening-evaluation.json) and
  [wrapper-run.json](wrapper-run.json) retain signal/FP and bounded completion
  results. The release and public coordination receipts remain alongside them.
- [screening-payload.tar.gz](screening-payload.tar.gz) losslessly retains all
  24 raw metadata streams, capture entries, stderr/PID records, controller
  summary/state, tested source, library/source/header identities, build and ELF
  records, exact controller derivation/diff, grant and policy history.
- [retention.json](retention.json) maps original paths to archive members and
  records every byte count/hash. All 177 members were independently extracted
  and hash-verified before duplicate cleanup; all 20,694 rows were rechecked.

Archive member prefixes are `captures/<original filename>`,
`controller-state/<filename>` and `evidence/<original path relative to this
directory>`. The original preparation README and setup failure remain in the
archive history. Payloads contain source/scalars only, with no audio, arrays or
plugin/executable binaries. The independent `audit01` directory is excluded
from this cleanup and remains under its audit owner's control.

The root release transparently used two actual owner ACKs plus verified UI
idle/empty-turn metadata and an explicit fresh root readiness decision; the UI
ACK was not claimed. The immutable original controller is retained. The
executed derived artifact differs by exactly the one authorized readiness
predicate; transport, process, time, guard, DSP and measurement bytes remain
unchanged. Strict three-actual-ACK compatibility and the alternate admission
passed 12 offline tests / 56 controls before execution.

## Cleanup and retained active artifacts

[cleanup.json](cleanup.json) records removal of the verified duplicate capture
scratch and archived loose files. Remote cleanup had already passed in the
completed controller. Environments, Git stores, original failure evidence,
release/rollback packages and the independent audit are untouched.

The four ARM binaries listed in
[arm-active-artifacts.json](arm-active-artifacts.json) remain **ACTIVE for the
next separately planned diagnostic**, at root's explicit request. Their small
provenance envelope and single-use marker remain beside them. No next run is
authorized or inferred by this retention step.

The separate prepared native 48-capture benchmark was **never STARTed or run**.
Root explicitly retired it. Its 3,532,288 bytes of synthetic inputs and eight
native harness artifacts were hash-verified and removed (4,979,072 bytes total).
Its unchanged plan, replay recipes and qualified source/receipts/archive remain
preserved; see [native-benchmark-retirement.json](native-benchmark-retirement.json).
