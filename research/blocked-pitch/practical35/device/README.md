# Practical35 ARM source preparation

This is a thin VoxShift device adapter over the frozen native practical35 plan.
No command in this source preparation has compiled or executed a probe, contacted
the MPC, opened an audio device, installed a plugin, changed a project, or changed
the native plan/probe, shared cadence header, shared transport, SDK32 or SDK34.
The parent owns the one local ARM build, accepted native proof, fresh published
tools binding, separate root device release and coordination/END.

The fifteen cases and both roles are copied by reference from
`/private/tmp/voxshift-practical35-recovery/plan35-f391.json`, SHA-256
`2774419e6d742e56418194e867e606ce331130da6eca67d9a51c1d03ac4981e1`.
Input construction reuses the unchanged native adapter's `source` function and
checks every frozen synthetic digest. SDK32 selector5/runtime30 and SDK34
selector6/runtime32 libraries are used unchanged. Runtime32 remains at
`f3918c06f135b2a4a621f492a584627b6115c55f`.

The shared tools are separately published at
`7d065ec6b8f28619195fbdfe679d56204a999109`, still version `1.2.0.dev32`.
The actual fresh-install receipt and its exact digest are mandatory; version
text alone cannot satisfy the gate. Its installed `hosts.py` and cadence header
must match the reviewed bytes, and all fifteen regenerated fixture digests must
match the old native plan. This driver deliberately does not call the old
native driver's `verify_plan`, whose interpreter gate correctly requires f391.
It verifies the old source/file/library identities explicitly instead.

## ARM oracle and elapsed cells

For every role/case, first run an ARM-own **unpaced output-oracle run WITH
recorded operation clocks**, with `paced=0` and `elapsed_idles=0`. The frozen
probe has no zero-clock/untimed option. This oracle skips elapsed pauses and is
an output/control/FP reference, never elapsed-idle or CPU admission evidence.
Then run its own ARM counterpart with `paced=1, elapsed_idles=1`. Compare complete
float32 output bytes, every control checkpoint and the complete outside-callback
FP record exactly before disposing of the arrays. Mac audio is never the ARM
oracle. All thirty requested cells continue despite timing misses. A crash,
nonfinite/control/FP/output failure, changed binding or exhausted budget aborts
the study as **INCOMPLETE**, without retry, fallback or favorable reduced cohort.

All successful capture metadata retain every twelve-column row. Operation wall
and process-CPU cost remain separate from cadence arrival lateness and absolute
completion misses. The exact cost budget remains `128/44100` seconds; the cadence
uses the declared ceiling 2,902,495 ns. The probe records actual completion,
not wake time plus operation cost. Its explicit elapsed pauses and rebase differ
from continuously processed zero input and from suspend/resume/reset semantics.

The frozen C++ probe buffers rows/audio until normal completion; on an exception
it writes only a failure diagnostic, and a timeout/crash may leave no metadata.
No partial row count can be invented or interpreted as zero misses. The adapter
retains completed-cell files, exact failed-command/exception evidence, available
metadata/stderr and partial stdout byte counts/digests, then stops INCOMPLETE.
Synthetic audio arrays/partial stdout payloads are disposable; their retained
hashes do not recover missing callback rows. The root release explicitly binds
acceptance of this diagnostic limitation. No per-callback I/O was added.

## Existing transport and exact ownership

`comparison/rolling100_arm_functional.py:remote_class` supplies the existing
VerifiedRemote and SDK command builder/lifecycle. The target policy adds key-only
authentication options while retaining strict known-host checking. No passwords,
SSH override, authentication fallback, second transport or shared mechanism copy
is introduced. Shared `hosts.render_float32(timeout=...)` validates binary I/O
over the SDK-built SSH argv; SDK `Remote.run/text/close` handles upload, scalar
metadata, process control and control-socket lifecycle. A successful transport
API return establishes exit0 but does not provide a CompletedProcess; records
state that limit explicitly. The probe's stderr is retained separately on the
device; SSH transport stderr belongs to the root's outer process log.

The remote directory is a freshly generated exact physical
`/tmp/voxshift-practical35.*` path. Only the named probe, two `.so` files and the
small `process_guard35.sh` target policy are uploaded and hashed before/after.
The guard records its exact PID and `/proc` starttime before its cancellation
check, then execs the probe without a child supervisor. This prevents a delayed
shell from starting the probe after cancellation. Cleanup verifies PID/starttime
and either the exact owned probe path or the exact wrapper argv digest before a
bounded TERM/KILL attempt. It never uses process-name, process-group or broad
directory deletion. A cleanup mismatch, inaccessible control channel or remaining
owned process leaves explicit unresolved paths and an INCOMPLETE result. Remote
cleanup and close are attempted in `finally`, with thirty seconds reserved from
the whole-study budget. Scalar/cleanup command timeouts use the remaining budget,
with the final five seconds reserved for SDK close; an exhausted budget leaves
an explicit unresolved cleanup result. This is a bounded attempt with evidence, not a guarantee
that a disconnected device has been cleaned.

The shell requires the declared POSIX tools and readable `/proc` facilities;
the preflight fails closed if unavailable. No process affinity, priority,
governor, scheduler, installed plugin, acvs service or current user project is
changed. Nothing here measures hardware xruns, audible startup, live MPC
Stop/Play, physical monitoring latency or production/default readiness.

## Release and review inputs

The source freeze binds `device35.py`, `process_guard35.sh`, this README and
`source-policy35.json`. The root's distinct device release must bind that freeze,
the native plan, accepted native60 metadata audit, actual tools receipt and exact
ARM build receipt. It must name the target, finite current coordinated window,
one-use scope, frozen-probe limitations and bounded cleanup authority. This
source preparation supplies no approved release or executable device command.

The parent-owned `arm-build35.json` must retain actual argv/args, exit0, exact
binary/source/native-plan/tools identities. The probe must compile from the
unchanged `lifecycle35_probe.cpp`, using the retained A55 Zig production recipe,
with the new installed tools include directory and physical depfile proof.
No ARM build entrypoint or compiler invocation is owned by this adapter.

Review before release: native60 accepted; helper and library bytes unchanged;
actual published tools receipt and expected digest verified; ARM depfile/source
and ELF identities verified; root coordination fresh; exact thirty cells and
thirty ARM-own oracles required; timing misses never stop; hard failures stop;
all completed raw rows/control/FP records and exact cleanup outcomes retained.
