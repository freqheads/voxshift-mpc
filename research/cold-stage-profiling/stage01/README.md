# Cold-stage01 diagnostic source fixture

**Prepared source only. Root review and the other chat's quiet-window END are required before builds or runs.** No source generator, C++ compiler, plugin, capture, timing, device/network action or private input was invoked. This study uses installed noneditable DSP Lab dev27, immutable pin `000e7576c145216fbe9337f85f4b565112726754`; it creates no shared28 version or maintained source change.

The coordinator reports that FFT27 completed two cases before failing: 220-down had zero misses/max 2.276817 ms; 110.5-up had three cold misses/max 8.285034 ms, with zero measured-cohort misses and 18 cases untimed. Those reports motivate diagnosis. They are not remeasured or independently audited here, and all original27 recipes, evidence and failures remain untouched. This first 128-callback prefix is diagnostic coverage, not an admission cohort or favorable retry.

## Frozen source and compositions

`source/uninstrumented/src` is a byte-identical copy of all 14 current consumer files. `source/instrumented/src` adds marked hooks only to `LowLatencyVoiceEngine.h` and appends one C export to `VoxShift.cpp`. No engine member, source policy, parameter ID or saved-state field is added. Removing the marked insertions, or applying `reverse-instrumentation-cold-stage01.patch` to the instrumented source directory, reconstructs original 14 bytes. That is source preservation, not compiled-output proof.

Both compositions retain all 27 ordered flags, production SDK O2, Cortex-A55 target/ISA, existing contraction policy and SDK FZ scope:

- `composition-full26-cold-stage01.json`: backend 2/startup 1 and all prior full26 flags, using shared27 whose old 55 header hashes equal dev26.
- `composition-fft27-cold-stage01.json`: backend 3/startup 0 and all full27 flags, unchanged FFT policy and uncertified status.

Each instrumented composition has its own fresh exact **uninstrumented partner** built from the same14 source snapshot and definition map. There is no assumption that full26 and FFT27 output bytes match one another. No old17 bridge or previous quality result is bypassed or replaced by this diagnostic.

## Six nested contexts

The fixture owns one namespace-global inline `dsp_lab::profile::Session<6,1,4096>` and uses its existing `AudioScope` with the default `ThreadClock`. Each scope uses frame count1 to activate the per-sample span. We export only cumulative calls, wall/thread-CPU nanoseconds and valid-sample counts; these are **not 128-frame callback budget statistics**. There is no callback allocation, drain, stats, Session::configure, Session::service, Session::finish, file or report operation added by this fixture. Clock reads may enter the OS and are diagnostic overhead.

| Context | Coverage and overlap |
| --- | --- |
| Entire tick | Full `RealtimeEngine::tick`, including every child and its clock/enqueue overhead. Outer plugin wrapper/SDK work is outside it. |
| Analysis/pitch/observation | Estimate declaration through analysis, tracker, observations, local/external guidance, pitch publication and render eligibility; ends before control smoothing. |
| Cache push | Existing `!analysisOnly` guard plus `pushAfterWrite`; excludes raw-history writes. |
| Capture cycle | Whole function and early returns, including source prefill and nested target tuning. |
| Tune target | Whole function and early returns, including packed delegation. It can occur inside capture and during subsequent retuning. |
| Source prefill | Tentative shared/cache/session reads, source writes and whole-session validation inside capture; ends before the source forward FFT. Per-channel legacy fallback reads stay in capture outside this child. |

Do not sum these inclusive contexts or subtract them as an exact exclusive-time decomposition. A parent's clock span includes child clock/queue overhead. A scope's own final enqueue lies after its end timestamp. The outer existing callback timer includes all instrumentation. Post-callback drain/statistics also affect inter-callback scheduling/cache conditions. Neither instrumented outer rows nor inner stage sums provide production CPU admission or an overhead-corrected timing result. CPU endpoints alone do not establish a migration/scheduling cause.

## Export, probe and build review

The added `voxshiftColdStage01Drain(Snapshot*,bytes)` is a fixture C export with a size/version-bound POD ABI in `cold_stage01_abi.hpp`. The host must call it only after `processReplacing` returns and serialize against all plugin calls. It drains the shared queue, then copies existing `stats(Role::audioCallback,context)` totals and dropped/invalid counts. The fixture is for one loaded plugin instance and one callback producer per process; its global session is not a multi-instance profiler. No reset/reinitialization is attempted while loaded.

`alternative_telemetry_probe_cold_stage01.cpp` is the existing probe with only POD allocation, `dlsym`, initial/post-callback observation and metadata additions. Its original SDK lifecycle, 13 native parameters/identity, eight control setters/readbacks, fixed 44100/128 contract, audio transport and callback timer remain. Stage rows are preallocated before plugin load. Every drain occurs after the existing callback timer and CPU endpoint sampling have ended. All JSON/file/stdout work stays after processing.

ARM's production export map hides every non-`VSTPluginMain` symbol. The small owned SDK views reuse unmodified builder/signing/presets/framework/host sources through explicit links. The uninstrumented view retains the exact original map; only the instrumented map adds the diagnostic export. SDK/maintained files are never edited. This is an export adaptation to the existing builder, not a new host. Actual compiler logs/dependencies must confirm the source/ABI/profile closure and exact production O2/A55/FP options.

After review and quiet END, `build_cold_stage01.py` is the future four-partner native/ARM build recipe using `dsp_lab.cpp.run_mpc_build`. All projects, SDK tool directories, logs, Zig caches and dependencies are owned here. `build_probe_cold_stage01.py` retains the old probe compiler/target recipe and produces native/ARM diagnostic probes. No new generic compiler or remote host is introduced. Use the existing unmodified alternative probe for uninstrumented partners; use the new probe for instrumented partners. No build recipe was executed during preparation.

## Prospective execution and mandatory identity gate

`diagnostic-plan-cold-stage01.json` fixes **rich-110.5-p+12, 44100 Hz, 128 frames,first 128 callbacks / 16384 frames** before any output. `case_cold_stage01.selected_input()` delegates to the existing plugin-owned original 20 recipe: validate its source hash, original 20 controls and the chosen complete generated input hash, then consume the original stream's prefix. It does not change detector history/window/cadence or manufacture preroll. Neither that helper nor its imported recipe was executed here. No recording manifest/audio is needed.

Root's existing SDK host/verified remote transport remains the execution controller. Bind the four built libraries, original/new probes, frozen input, exact controls, target/compiler/source/header hashes and the active root-owned window before any process. Capture each exact partner through the same existing probe argument order, including all 13 native IDs/control setup. Save full returned synthetic prefix outputs only in an owned DSP Lab audio workspace until comparison; retain scalar identities/raw metadata, then close scratch.

Before interpreting any stage cost, run the future `validate_cold_stage01.py` on each composition's two exact owned synthetic outputs and metadata. It requires complete byte identity without fitting; finite expected-length output; exact partner/requested controls using the existing 1e-7 readback tolerance; same rate/block/frame/zero-queue contract; RNE/caller-FPCR checks; all 128 snapshots; zero dropped/invalid records; valid monotonic clocks/calls; and expected tick/analysis/cache counts. Failed identity or clock/queue gates are retained failures, not grounds to modify controls or retry a favorable prefix. No costs are qualified until this gate passes. Root still owns source/compiler/binary binding review; the validator is not a replacement for it.

No FFT raw-work export/getter was added. Coarse six-stage evidence is the complete scope. `source-binding-cold-stage01.json`, `source-review-cold-stage01.json` and `preparation-manifest-cold-stage01.json` retain source/header hashes, reverse checks and all pending actions. Keep the full failed27 evidence and the full original 20 acceptance/response/vocal/listening requirements; this diagnostic supplies no production readiness, pitch/formant quality, hardware underrun count or physical-delay claim.
