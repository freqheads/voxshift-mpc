# Agent004: isolated-control measurement harness

The harness is tested and its final execution plan is frozen for coordinator authorization. It measures intended control behavior and reference features; it makes no bit-exact or sonic-equivalence claim.

- Focused harness suite: **18/18 passed**.
- Repository suite: **121 tests, 113 passed, 8 skipped**. The skipped checks require native artifacts absent from the fresh worktree.
- Final plan: **173 native + 155 reference sonic + 10 impulse/silence = 338 outputs**. The **22 preset/meter/state outputs** belong to a separate driver.
- Planned audio: **438,571,392 bytes (0.408 GiB)**. New capture jobs share cumulative budget accounting, with the protocol's 1 GiB free-space reserve and 3 GiB persistent new-capture budget.
- Agent004 performed **zero actual plugin loads, captures, builds, installs, commits, merges or pushes**.

The full plan remains local because it binds private development inputs. Its SHA-256 is `8e1f36793a78a7abd33cf4f00e5cc59407b7bf49ef15116d1a3231c5557faba1`. All four primary development sources retain equal input status. Source, binary, runtime, reference and input identities are checked before execution; a bound-source change requires a new plan.

The implementation composes published DSP Lab signals/metrics, host transport, finite WAV reading, archive validation, provenance and owned workspaces. VoxShift retains its case matrix, mappings, fixture recipes, feature equations, comparison policy and native ABI semantics. See [the API guide](../../docs/PARAMETER100_API.md) for planning, baseline/candidate commands, authorization records and failure behavior.

The optional native setter order unlinks first, sets controls, links last and reads everything before audio. Coupled unavailable states remain explicit, with no render or restoration. The legacy default order stays compatible. The optional imported-render observer runs after stop/suspend and before close, returns detached finite JSON and adds no calls when absent. Host-double tests exercise these actual ctypes branches, including closure after invalid observer output.

Baseline audio is retained. Broad candidate audio is disposable only after archive checks, a second WAV read and exact feature recomputation; persistent metadata is written before cleanup. Failures are unrankable, with accessible stdout/files preserved and same-filesystem workspace preservation. Existing DSP Lab transport does not expose rejected zero-exit malformed stdout or in-process crash buffers, so those bytes cannot be claimed retained. Hard termination can prevent cleanup.

The fixed neutral impulse offset is measured once per processor; raw and delay-view observations remain separate. Shape offset profiling and mix endpoint fitting are descriptive diagnostics and never modify audio. Full-body natural spectral measurements and framewise pitch ambiguity/missing coverage remain visible. The shape equations used by the prior 729-case ideal-grid calibration are unchanged; the separate [source-equivalence proof](agent004-calibration-source-equivalence.json) records the exact whole-file reconstruction.

The machine-readable [report](agent004-report.json) binds final source and local test-log hashes. The next step is coordinator authorization of the exact frozen plan for first baseline capture. No target behavior has yet been established by this agent's host-double tests or plan generation.
