# Current29 cold-stage diagnostic: prospective plan

**Decision: stage02 is source-compatible with current29; authorize only a new isolated binding, not an unmodified replay of its old driver.** Its Session/ABI2, six hooks, owner release, probe and paired-output gates can remain unchanged. No profiler implementation or DSP change is needed. This document is preparation only: no source staging, generation/import, build, capture, device/network/Git action or pin change occurred.

## Exact reuse/preimages

Root: `/private/tmp/voxshift-rolling-twosum29`. Reuse `research/cold-stage-profiling/stage02` and its completed public lifecycle/artifact reviews. Independently read hashes establish:

| Reused material | SHA256 |
| --- | --- |
| Current `LowLatencyVoiceEngine.h`, identical to stage02 plain preimage | `771515d79927050b668d94818c59777fbb9e596b559961c8e60b4c9315f2cc90` |
| Current `VoxShift.cpp`, identical to stage02 plain preimage | `fb6bcaa1684e6c576197c3e26675cc5869de1b5a501b2052f36e094cdee31dc9` |
| Stage02 reverse instrumentation patch | `b13221fa1d2767c2e869986741f9390c646b910905128c510040422ab61f7998` |
| Stage02 POD ABI / instrumented probe | `60df194acafbf70ce6ce6305ce35a7ef9776bc4fefe6ddb556ed05a53cb68600` / `657bda07ba92822632aa05e308d0c850a372763a2aed08375cdb1ffee6d7bb2d` |
| Stage02's plain probe, retained at `research/twosum-pitch/recipes/alternative_telemetry_probe.cpp` | `1e812c80cc56c9891d12c355d6b0d3121f84693f5f57297a5cdd696aad133f21` |
| `runtime_profile.hpp`, identical in stage02 published27 binding and installed29 | `98930cba8b6442f8414cd3d3466c42e280b0ba014966de4dddaef2856ec5f658` |

The two source14 bindings differ only in `VoxShiftRuntimePolicy.h` and `VoxShiftRenderer.h`. Preserve current29 versions in **both** partners: hashes `c0e8726ea41e154b5ed1af83ecef7b51ab0895746be41f34a387e8d4afac738f` and `3f10a782c0d01f7a95fe3f3982601e72a858d7f3192b5fb9ad2672400597306a`. Do not restore the old selector guards.

Use published `a565afbbbfeeaeebe193451c12f1a19dc6deb69a`, its exact59-header manifest, and all27 definitions in `research/twosum-pitch/recipes/composition-definitions29-full.json`: selector4/startup1, common/profile3, existing full composition. Neither rejected28 FFT flag is present. Current SDK builder/framework/export-map hashes also match stage02's bound inputs; freeze their actual paths/dependencies afresh.

## Two fixed cases, one composition

Both cases are44100Hz,128 frames/callback, **128 callbacks =16384 stereo frames**, from cold prepare with no extra preroll, shortened tracker history or altered capture policy:

| Original20 case | P/F semitones | Full original source SHA256 |
| --- | --- | --- |
| `rich-800-p-12` — reported current miss | -12 / +12 | `6b40798ec387655170fd3edcefbb64449445ddb5cf6d481d391adb343897f34f` |
| `rich-110.5-p+12` — former cold stress | +12 / -12 | `fd91bd08c9a957cb74a0594004ded5ae83deb0d5b049a87a185d03a2da5ca7d8` |

Other controls stay original: Mode0, Drive0, Mix100, Bypass0, Link0, Output0 with actual accepted Float readback. Reuse stage02's **generate complete original source → verify full digest → take first16384 frames** rule. Its exact generator is maintained at `research/fft-pitch-runs/recipes/compare_fft_pitch27.py`, SHA256 `480b319a3c50bcde906f2c5a565736788c8b0b61b9fa55b9036fe83d4ebd0a71`. Use that retained source/cases logic and `original20-inputs-controls29.json`; no old absolute worker root or recording is needed. Freeze each new prefix hash before capture; none was generated here.

## Authorized-later staging/build scope

1. Create a fresh study root, e.g. `/private/tmp/voxshift-cold-stage29`; leave maintained stage02/current29 and all old results untouched. Copy current14 into plain/instrumented fixture views. Reapply **only the inverse of the exact stage02 reverse patch** to the instrumented view, requiring zero fuzzy matches. Reversing it must recover all current14 bytes. Only engine hook insertions and the `VoxShift.cpp` drain export differ; retain ABI2/symbol `voxshiftColdStage02Drain` and exact probe bytes.
2. Thin recipe changes only: new root/pin/manifests; one `current29` composition; two case-specific plans; prefix/actual-source bindings; fresh native prerequisite; optional launch-affinity field/validation. Update old hard-coded full26/fft27 names and four-partner assumptions honestly. Prefer two existing-format case views/plans sharing one immutable library/probe build, rather than a new profiler/coordinator. No source/pin substitution in archived plans.
3. Reuse stage02 `build_cold_stage02.py` / `build_probe_cold_stage02.py` mechanics: exact SDK `run_mpc_build`, fresh per-role caches/dependency files, native system compiler and ARM64 Zig Cortex-A55 production O2 recipe, unchanged contraction/FZ/approximation settings. Build one matched plain/instrumented pair for native and ARM; rebuild both existing probes against published29. Plain retains production exports; instrumented adds only the existing diagnostic export. Record actual compiler/flags/dependencies and all binary hashes. No VST3/package/install work.
4. Before a device plan, require fresh native exit0 and both per-case output/ABI/lifecycle gates. Freeze exact native validator argv/stdout/stderr/exit and JSON pass, then bind those receipts into each device plan as stage02 does. Old02 successes cannot satisfy new29 admission. Native proof establishes identity/lifetime, not Linux core0 behavior.

## Safe optional core0 condition

Predeclare device launch mode as either unchanged/unbound or **per-process core0**. For the latter, wrap **both** child commands in the same resolved `taskset -c 0 PROBE LIB ...` prefix, using the existing remote adapter/stdin/stdout transport. No `-p`, existing PID changes, system affinity, priorities, governor, services or other processes. Do not add a clock or setter in the callback.

Freeze taskset path/version (and hash where available), argv, mode and allowed/online CPU evidence in the new plan. If CPU0 is unavailable/disallowed or taskset fails, stop that mode and retain failure; never silently run unbound with a pinned label. Reuse both probes' existing `sched_getcpu()` endpoints and require every pinned callback to report0/0; unknown/nonzero endpoints cannot establish core0. macOS native remains explicitly unbound. No new scheduling behavior is applied to production.

One fixed serial plain/instrumented capture per case/mode is the minimal study; freeze order before execution. Any extra unbound control or repeated paired order must be declared before running, not selected after seeing a favorable row. The taskset arm is a **new conditional diagnostic**, not a replacement/retry that erases the original unpinned miss. CPU endpoints0/0 in that failure did not prove scheduler cause; affinity cannot reproduce original load/frequency/cache/page-fault conditions.

## Gates, owner lifetime and cleanup

Keep stage02's exact `Session<6,1,4096>` ownership: first valid post-prepare/pre-audio snapshot allocates once; hooks borrow; post-callback drain occurs after outer timing/core sampling; release(nullptr,0) deletes while DSO is loaded and must acknowledge1; terminal POD must show allocations1/releases1/live0/errors0 and unchanged stage data; no audio after release; exceptional guard remains armed until acknowledged. Require complete process exit0 even if stdout/metadata look complete.

For **each case**, compare all131072 returned audio bytes at offset0, finite samples, accepted controls,13 IDs/7 programs, rate/block/count, zero latency, outside-callback FP witnesses,128 snapshots, zero dropped/invalid records, monotone valid stage fields, base-stage calls128×callback count, exact release/terminal lifecycle, and validator exit0 **and** JSON pass. Keep requested-control tolerance and every existing stage02 threshold unchanged. Cost reading needs separate root admission only after all relevant gates pass.

Keep the six original inclusive boundaries: entire tick, analysis/pitch/eligibility, cache push, capture cycle, target tune and tentative source prefill. Preserve early-return coverage, nested overlap, fallback boundaries and original arithmetic. All counters/costs are diagnostic with clock/enqueue/nesting overhead: **no nested/overhead subtraction, corrected production CPU, speedup or deadline admission**. Draining outside the timer still perturbs inter-callback cache state. Prefix-only child buffer allocation also differs from the original full-run process, so an absent miss does not disprove it.

Reuse DSP Lab `audio_workspace` and stage02's exact owned remote-file list plus empty-directory removal. Use a fresh `/tmp/voxshift-cold-stage29.XXXXXX` payload root; derive its actual file list rather than retaining the old “six binaries” description. Retain source/build/plan/log/exit/control/output-hash/lifecycle evidence and every failure. Never delete old roots or inspect failed01 costs; no broad cleanup or system crash-policy change. This proposal authorizes none of those future actions by itself.
