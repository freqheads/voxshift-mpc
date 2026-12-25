# Current29 cold-stage source handoff

Prepared source only. No recipe import, input array, build, capture, device
command, network or Git action was executed by this preparer. Root separately
provided `root-readonly-device-utilities29.json`; it is prospective utility
evidence, not a child capture or affinity change.

This reuses maintained stage02 exactly for `Session<6,1,4096>`, all six hooks,
ABI2, `voxshiftColdStage02Drain`, explicit owner allocation/release/terminal
read, instrumented probe, plain probe and original paired-output gates. Only
new isolated fixture copies are instrumented. The inverse maintained patch
applied with fuzz0; both changed results match the reviewed stage02 hashes.
Current29 RuntimePolicy and Renderer are preserved in both partners. No new
profiler, clock, queue or transport was introduced.

The source binds published DSP Lab `a565afbbbfeeaeebe193451c12f1a19dc6deb69a`,
all 59 headers, current14 and all 27 full-composition definitions, selector4 /
startup1. The old qualified29 plain libraries/probes match source/artifact
receipts, but their historical compiler-byte/PATH identity is incomplete.
Root chose **both fresh partners and probes** under the same explicitly frozen
current compiler/SDK/flags. Existing29 artifacts are provenance only; this
source claims neither fresh reuse nor historical compiler identity.

The initial `eecc6351…a319` source-only freeze is preserved under
`history/source-only-eecc6351/`. The revised binding checks the actual native
C++ symlink, running Python, resolved ziglang module/executable and xcrun PATH
selection, and records effective PATH in fresh build/probe receipts.

Two original20 cases, in fixed order, each use the complete original source
digest before taking 16,384 frames (128 callbacks of 128 frames at 44.1 kHz):

1. `rich-800-p-12`, Formant +12: the reported failed case.
2. `rich-110.5-p+12`, Formant -12: the former cold stress.

There is no new preroll or shortened algorithm history. Prefix hashes are
generated and frozen only by a later root-reviewed `plan` command; none exist
yet. Each phase contains four fresh processes, one plain/instrumented pair per
case. Native is unbound. Device mode is **only** `/usr/bin/taskset -c 0` on
both new children, never an existing PID. Its exact tool hash, online CPUs and
inherited permission are rechecked before any payload, with no fallback.
Both device probes must report 0/0 at every callback boundary. No priority,
governor, service, system affinity or unrelated process changes are made.

## Later root-owned commands

These commands require root's source/build/execution review and its actual
serial windows. Window labels are identifiers, not authorization. Nothing in
this handoff executes them automatically.

```sh
export PYTHONDONTWRITEBYTECODE=1
STAGE29_PY=/private/tmp/voxshift-twosum29-published-env/bin/python
STAGE29_ROOT=/private/tmp/voxshift-cold-stage29
"$STAGE29_PY" "$STAGE29_ROOT/build_cold_stage29.py"
"$STAGE29_PY" "$STAGE29_ROOT/build_probe_cold_stage29.py"
"$STAGE29_PY" "$STAGE29_ROOT/execute_cold_stage29.py" plan --target native \
  --quiet-window ROOT_NATIVE_WINDOW --output "$STAGE29_ROOT/plan-native29.json"
"$STAGE29_PY" "$STAGE29_ROOT/run_native_cold_stage29.py" \
  --plan "$STAGE29_ROOT/plan-native29.json" --quiet-window ROOT_NATIVE_WINDOW \
  --output "$STAGE29_ROOT/native-run29"
"$STAGE29_PY" "$STAGE29_ROOT/execute_cold_stage29.py" plan --target device \
  --native-summary "$STAGE29_ROOT/native-run29/summary.json" \
  --native-process "$STAGE29_ROOT/process-native-cold-stage29.json" \
  --quiet-window ROOT_DEVICE_WINDOW --output "$STAGE29_ROOT/plan-device29.json"
"$STAGE29_PY" "$STAGE29_ROOT/execute_cold_stage29.py" run \
  --plan "$STAGE29_ROOT/plan-device29.json" --quiet-window ROOT_DEVICE_WINDOW \
  --output "$STAGE29_ROOT/device-run29"
```

The device plan refuses to exist without both new native per-case identities,
all four child exits0, both validator exits0 and both JSON passes bound to the
same exact cohort/source/prefixes. Runtime rechecks that proof. Existing02 or
earlier29 captures cannot satisfy this prerequisite. A failed child remains a
failure even with complete output/metadata; no favorable retry is automatic.
The thin native runner uses existing DSP Lab `run_case` and finalizes its
actual coordinator argv/returncode receipt only after process exit and owned
workspace cleanup. Device planning also requires the summary's finalized end,
exact successful cleanup and that matching exit0 receipt. A still-running
native summary cannot satisfy the prerequisite.

Gates retain complete finite paired audio equality (131,072 bytes/case), actual
controls, 13 IDs/seven programs, rate/block/count/zero queue, FP witnesses,
zero dropped/invalid records, original cumulative clock/call rules, one live
owner and one acknowledged release before close, and terminal POD without
owner access. The only new runtime gate is both-partner core0 endpoint evidence
for device. Cost interpretation still needs separate root admission.
The separately supplied taskset version receipt binds util-linux 2.39.3; device
execution rechecks that exact version alongside the existing path/hash/CPU
permission checks. No additional utility or device scope is introduced.

All stage costs remain inclusive/nested with clock/enqueue overhead. No nested
or overhead subtraction, production CPU, deadline admission or causal claim
follows. Taskset and prefix-only allocation/cache conditions differ from the
original unpinned full run; this is a new diagnostic, never its replacement.
Session thread CPU and outer process CPU also have different scopes.

SDK views link only the bound unchanged scripts/framework. Fresh role caches
and outputs stay here; the existing bound SDK dump helper is copied into owned
SDK caches only during the future build. Native/ARM diagnostic libraries and
both probes will be built fresh, using production O2/A55/contraction/FZ rules.
Plain exports stay original; instrumented adds only the existing stage02
diagnostic symbol. The hooks/probe perform no audio-thread allocation, deletion,
drain/stats or I/O beyond the original stage02 queue/clock instrumentation.

DSP Lab owns temporary audio. The existing remote adapter removes only the
four exact owned payload binaries/metadata and empty unique directory. Keep
plans, source/build hashes, command exits, identity/lifecycle receipts and all
failures. No old root, failed01 data, environment or maintained file is changed.
`baseline-stage02/` is unmodified historical recipe provenance, not an entry
point for the new study.
