# Offline native SDK qualification

This source-prepared adapter implements the native portion of
[`OFFLINE_QUALIFICATION_COMMANDS.md`](../../../../evidence/analysis-band70-15k-source01/OFFLINE_QUALIFICATION_COMMANDS.md).
Plan01 is retained unexecuted. Plan02/run01 is retained as a failed attempt:
the first Studio build and runtime dependency proof passed, then a stale
13-parameter assertion stopped the run before its host or audio checks.
Plan03/run02 is retained separately: the SDK's normalized-value dump uses six
significant decimal digits, so comparing its parsed values to underlying Float
bits was invalid. Plan04 compares the exact known SDK `%.6g` serialization.
It corrects the qualifier to the existing append-only Live contract and
strictly accepts the maintained actual58 unit-report schema and the completed
current70/15 vocal report. No product parameter was added by this correction.
Plan04/run03 is retained: all three Studio host cells and ordered metadata
passed, but its stale neutral-zero policy failed against current Live-off
Studio. Plan05 uses the source-declared Studio 2048 / rolling 0 neutral delays;
the audio verifier, signal limits and source arithmetic remain unchanged.

The matrix is Studio/a788 and common rolling/58, each with production and
contraction-off arithmetic. All four builds overlay the same two-site entry56
candidate. Studio uses only its ordinary renderer flags; rolling keeps all 32
actual definitions unchanged. Tools316 supplies process/build orchestration,
never a replacement DSP runtime. Runtime `-I` plus automatic-tools `-isystem`
routing and actual compiler dependencies must prove the selected header root.

Each build executes through `--child` and DSP Lab's `run_mpc_build`, bounded to
180 seconds. The parent reuses the existing `Role`/`prove_dependencies` helper,
requires native 14-parameter/seven-program metadata, checks all ordered IDs,
plain ranges/defaults/choices, the unchanged old-13 prefix and seven preset
value lists through the actual SDK description, and runs three actual SDK
host cells: 44.1kHz/128, 48kHz/37 and 48kHz/511. The unmodified functional audio
script runs for each renderer's production artifact. Its original Studio
shifted2048/rolling0 policy and non-required independent-note rolling
observation remain intact. Warnings and all failures are retained.

No extra Studio baseline build is made. Instead, its actual dependency list
must exclude `LowLatencyVoiceEngine.h`; rolling must include it. This proves
the edited header's compile-time renderer boundary, not a separately measured
baseline/candidate Studio audio comparison.

Run only after root review, inside DSP Lab's `audio_workspace()` and
`run_case(..., timeout=720, capture_output=True, text=True)`:

```text
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/production-entry56-native/native56.py execute \
  --plan evidence/blocked-pitch/dropout42/production-entry56-native-plan05/plan.json \
  --reviewed-plan-sha eea4e9909f86f5450da0923358679c38528db55bad02a1a79f6a9a82fa22d853 \
  --accepted-unit-result evidence/reentry56-maintained58-run01/result.json \
  --accepted-vocal-result evidence/blocked-pitch/dropout42/production-entry56-vocals-run02/result.json \
  --output evidence/blocked-pitch/dropout42/production-entry56-native-run04
```

The parent also enforces a 720-second alarm, serial 45-second host checks and
180-second functional-verification limits. Every SDK/project copy, binary,
generated WAV and module/cache directory belongs to DSP Lab scratch and is
removed on success or failure. Retained output contains source/runtime and
artifact hashes, depfiles, bounded logs and scalar reports. No UI generation,
signing, SDK validation, ARM/VST3 build, dependency install, network, Git,
plugin installation, application restart or device action occurs here.

Passing these checks qualifies this native wrapper and named functional
signals. It does not establish zero callback misses, concurrent-project
headroom, transformed-response latency, listening acceptance or MPC safety.

Plan05/run04 completed all four native artifacts and twelve host cells. Every
host cell passed 20 checks with zero warnings or failures. Studio's 28 required
functional checks and rolling's 32 required checks passed. The original rolling
independent-note observation remains false and non-required. All owned build,
audio and cache scratch was removed; failed runs01–03 remain available.

`arm56.py` is a compile-only adapter over this native source/plan contract and
the existing Worker41 dependency helper. It calls maintained `run_mpc_build`
with `--target all` for one production rolling composition, then uses the
frozen SDK's ELF reader to verify ARM32/ARM64 identities and exported entries.
It omits an extra Studio build because the native dependency proof excludes
the edited header for Studio. All 32 rolling definitions, the actual58 runtime
and the existing direct Zig executable stay explicit. No ARM code is executed.

ARM plan01/run01 is retained: the SDK built all three artifacts, then the
strict source-root guard rejected standard-library headers beneath the original
in-checkout Zig installation. Plan02 uses the previously identified,
byte-identical existing Zig installation outside this checkout. The dependency
guard remains unchanged. Available facts from all three targets are retained
before acceptance checks.

```text
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/production-entry56-native/arm56.py execute \
  --plan evidence/blocked-pitch/dropout42/production-entry56-arm-plan02/plan.json \
  --reviewed-plan-sha 9b97a7d0ad0c782b45edaafb7afc242f35d624dc4c40ef66872ad83c3e2a6481 \
  --output evidence/blocked-pitch/dropout42/production-entry56-arm-run02
```

The ARM SDK child is bounded to 540 seconds inside a 600-second outer window.
Its native parameter description is checked against the same exact current
14-parameter contract; it makes no additional native audio claim. Artifact
hashes, actual compiler arguments, depfiles, full dependency proofs and concise
ELF results are retained before all compiler outputs and caches are removed.

ARM plan02/run02 completed successfully. ARM32 is little-endian ELF class 1,
machine 40; ARM64 is little-endian ELF class 2, machine 183. Both are shared
objects with one defined dynamic `VSTPluginMain` export. Actual dependency
proofs for native and both ARM targets retain the current edited header and
only the selected actual58 shared runtime. The native description passed the
14-parameter/seven-program contract. All owned artifacts and caches were
removed. This is compile/ELF evidence only; no ARM binary was executed.
