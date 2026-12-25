# Startup24 frozen research recipes

This source-only archive preserves the executed simple24 and full24 startup
experiments. Both failed the declared absolute cold callback gate. It contains
no promotion or readiness claim.

The immutable shared DSP Lab pin is `279796c2c4cf8f6195e7198a7105fdbc92a2ae02`
(`1.2.0.dev24`). Shared mechanisms remain supplied by that package; header hashes
are bound in the build receipts and source map, without a plugin-local fallback.
Pin24 macOS CI failed in `tests/test_adaptive_runtime.py`. The coordinator
diagnosed mixed hardcoded Command Line Tools libc++ and Xcode 26.6 SDK headers,
rather than a startup-kernel failure. A locally passing harness correction
remains unpublished dev25 source and still needs fresh CI. The recorded local
runs do not certify that CI.

[Evidence and scope](../../evidence/rolling-startup/REPORT.md),
[commands](../../evidence/rolling-startup/commands.json),
[frozen project map](tested-source/binding.json), and
[reference-to-candidate patch](tested-source/reference-to-candidate.patch)
describe the actual artifacts. Simple and full used the same 14 source files
per role, verified against all four build snapshots; their definitions differ.
The patch reconstructs the exact candidate from the archived reference in
memory. The manifests hash every archive file other than themselves.

`recipes/` contains the unchanged executed build, functional, callback and
quality drivers, telemetry probe, routing probe and compile definitions.
Their historical absolute paths are deliberately preserved. Preparation
receipts with “unexecuted” or “pending” statuses describe their original stage;
the later bound build/run/audit receipts establish what actually ran.

`quality-source/` retains only the ten named AST function texts consumed by
the quality adapter plus the unchanged safe policy. Entire historical worker
modules, top-level code and private cohorts are not copied or executed. Its
binding records original file/function hashes and source lines. Reproduction
requires staging those fragments at the source paths expected by the frozen
adapter, or an explicitly versioned relocation with new provenance; the
archived driver must not silently be edited and represented as the old run.

`sdk-source-binding.json` binds the existing SDK/host source dependencies.
Obtain them from the original repository and verify these exact hashes when
rebuilding; this archive does not bundle SDK builds or environments. Outer
shell invocations are reconstructed from plans and argument parsers and are
explicitly labeled. Compiler and device-process argv are retained exactly in
logs/receipts and the compact identity index. Use fresh paths for any future
authorized run; the original output paths are immutable history.

Original 80 Hz high-pass / 10 kHz low-pass detection, 65–1000 Hz search,
confirmed estimated 110 Hz rendering gate, all 13 source controls and zero
audio output queue remain the design. These are source/fixture facts, not a
claim that 20 static synthetic diagnostics cover every control transition,
independent formant behavior, listening, or complete low-delay acceptance.
Callback execution time and added algorithmic delay are separate quantities.

No audio, binaries, caches, environments or private payloads are archived.
All raw JSON evidence and transient builds remain local. The exact owned
build/cache directories are listed as cleanup candidates only; this task
performs no deletion, build, render, timing, device, network or Git operation.
