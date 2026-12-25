# Cold-stage02: explicit diagnostic owner lifetime

Source-only harness repair. Root review is required before any build, source generation, plan or capture. Shared DSP Lab remains published27 `000e7576c145216fbe9337f85f4b565112726754`. No production DSP, maintained file, cold-stage01 artifact or failed01 evidence is changed.

The coordinator reports child exit139 after131072 audio bytes and complete metadata from the failed01 instrumented device process. The old probe called `mpcClose` before writing that metadata. This supports investigating late teardown, but does not establish the cause. The original inline global `Session` contains nontrivial C++ state, including filesystem/string members. Correct DSO lifetime handling should normally destroy such state safely; no stack trace or source review here proves that global destruction caused the failure. No failed01 stage costs were opened or interpreted. This fix removes the global diagnostic-owner destructor and makes its lifetime explicit, without claiming a confirmed diagnosis.

## Lifecycle change

All namespace globals are now a raw `Session*`, integer counters, literal names and a fully trivial POD snapshot. No global `Session` object or smart-pointer destructor remains. The six original scopes only change from object access to pointer access; their boundaries, inclusive overlap and original DSP expressions/branches remain unchanged. Engine shape is unchanged.

The fresh symbol is `voxshiftColdStage02Drain`, with **ABI version2** and a fully trivial snapshot type:

1. The first valid snapshot request after prepare and before audio performs one `new(std::nothrow) Session`. Allocation failure returns0. All128 callback snapshots observe exactly one successful owner allocation, zero releases/errors/failures and a live owner.
2. Audio scopes borrow the pointer. The callback does no owner allocation/deletion, drain, stats, service or I/O.
3. After the final callback/readback, the host sends `drain(nullptr,0)`. The export requires one live allocation and no previous release, sets the pointer null, deletes the owner while the DSO is loaded, increments releases, then returns1. The host requires that acknowledgement before `mpcClose`.
4. A final valid POD request returns the cached final stage snapshot with actual lifecycle counters: allocations1, releases1, live0, failures/errors0 and terminal-read1. This branch cannot allocate, drain, read or dereference a Session. There is no audio call after release. A small local host guard attempts release during exceptional unwinding while the library is still loaded; it is disarmed by successful explicit release.

The terminal snapshot is lifetime evidence, not an additional timed interval. A full process exit0 remains required; complete stdout/metadata from an exit-failed process is never sufficient.

## Preserved scope and source

The two compositions remain prior full26/backend2/startup1 and FFT27/backend3/startup0, each with all27 original flags, published27 headers, production O2/A55/contraction/FZ semantics, and its own exact uninstrumented partner. The selected input remains the original frozen20 recipe's rich110.5-up prefix:44100Hz/128 frames/128 callbacks, without shortened algorithm history or new preroll. This is a fresh02 diagnostic fixture, not a replacement or favorable retry of any01 process and not a deadline/quality admission cohort.

`source/uninstrumented/src` copies the current14 maintained files exactly; they also equal the prior01 original14 closure. Instrumented source differs only in the two fixture files. `reverse-instrumentation-cold-stage02.patch` reconstructs original14; a separate normalized lifecycle diff shows the small semantic change relative to01. `history/` preserves exact pre-fix01 execution/validation/probe/ABI source bytes for review, not execution. No old build/run directories, audio or diagnostic cost arrays are copied.

The fresh SDK views reuse the existing unmodified source links. Plain keeps the exact production export map; instrumented changes only the allowed diagnostic symbol to02. Existing `run_mpc_build`, original probe27 for plain libraries, DSP Lab rendering/workspaces and the existing verified SDK remote adapter remain the mechanisms. No new shared version, host, clock, queue or transport is introduced.

## Stronger execution evidence

`execute_cold_stage02.py` now requires **validator exit0 AND JSON gate pass**. It retains and binds each validator's argv/stdout/stderr/exit code, validator source identity and exact gate receipt. Its four native partner processes must each exit0. A device plan requires the matching fresh02 native schema, matching complete cohort, both passing JSON gates and both successful bound validator command receipts. Those native receipts/capture identities are frozen into the device plan and rechecked at run time. An01 summary cannot satisfy this prerequisite. Fresh02 binaries, probes, plans, output paths and root window names are mandatory.

`validate_cold_stage02.py` retains all original output/control/FP/clock/queue gates and additionally requires fresh ABI/schema2, live-once owner snapshots, acknowledged release before close and a terminal snapshot with exactly one allocation/release and unchanged final stage data. It does not interpret stage costs. Native output identity remains mandatory before a separate device plan. No first01 successful process or failed process is silently reused as02 evidence.

Future root-owned commands are in `EXECUTION.md`. Preparation uses only source parsing, hashes and in-memory reversal/AST comparisons. No C++ compiler, recipe import, build, generated input, capture, device/network operation or private audio/manifest access was performed by the preparer. Actual native/ARM process exit, lifecycle acknowledgement, partner output identity and zero-drop clock evidence remain pending root review and execution.
