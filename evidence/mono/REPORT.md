# Mono and stereo layout verification

VoxShift now selects its processing channel count during host preparation.
VST3 mono/mono buses run one audible DSP lane; stereo/stereo buses retain
separate channels. Mono consumes left only, ignores an unused right pointer,
and mirrors its result in the core's two output references. It does not infer
mono from correlated samples or sum stereo tracks.

Native MPC registration remains two inputs and two outputs, as required by the
SDK. A mono recording on that stereo insert continues to use stereo processing.
Channel count is setup state, with no new control or saved-state field.

The consolidated [verification receipt](verification.json) binds source,
commands, dependencies, bundles, retained failures and cleanup checks.

## Completed checks

| Scope | Result |
| --- | --- |
| Core/native focused suite | 14 builds and 14 runs; 440 checks, zero failures; 240 native and 120 core cases. |
| Stereo preservation | 80 whole-output comparisons against the frozen Studio/common rolling baseline are byte-exact, under production and disabled contraction. |
| Mono rendering | All 120 core cases match duplicated-input stereo left exactly in this cohort; the prospective rolling numerical bound remains unchanged. Includes ignored right input, actual inactive-lane state/work, cache borrows and layout changes. |
| Known pitch | 18 independently measured synthetic outputs at 220/110/440 Hz; maximum absolute error 0.08472 cents against the unchanged 25-cent gate. |
| VST3 build and adapter | Studio, common rolling and guided bundles built; all three full compiled adapter/editor suites and signature verification passed. Each suite includes 200 exact adapter/native audio cohorts. |
| Exported VST3 host | 63 captures and 252 checks, zero failures, through DSP Lab/Pedalboard. Wet shifted, Mix 0 and Bypass on mono, equal stereo, one-sided, antiphase, unequal and different-tone input. |
| Hybrid wrapper boundary | Actual native hybrid build, SDK metadata and setup/failure-containment mono checks passed; no worker or audio callback started. |

The focused probes retain full timelines, including startup and tails. No gain,
polarity or delay fitting is used. Native tests preserve fourteen parameter IDs,
seven programs, state recall, Link, meters, in-place/null handling and reported
latency. The host routing check observes accepted buffer shapes; compiled tests
and core work/state checks establish internal lane selection separately.

## Guided lifecycle correction

The first focused run exposed a genuine layout-transition defect. Preparing
mono advanced only the common engine's reset epoch. Returning to stereo left
the two rendering lanes one epoch behind, so their existing safety check
rejected current common guidance. A targeted negative control recorded
8,192 rejected packets per lane, while a fresh instance rejected none.

The correction prepares and resets all three retained owners together. Mono
still ticks only the common renderer. Reset epochs remain monotonic, and packet
validation is unchanged. The same targeted probe now has zero rejected packets
and byte-exact fresh-versus-reused output through both layout transitions at
44.1 and 48 kHz. Guided mono makes no allocation or setup-cost reduction claim.

The full focused suite and guided VST3 adapter suite then passed. The latter
also resolves the earlier rapid linked-automation comparison failure caused by
the reused instance's epoch offset.

## Evidence and retained attempts

- [Complete focused result](focused-run03/summary.json), using [plan 03](focused-plan03/plan.json).
- [Studio/common build qualification](formats-run03/result.json) and [corrected guided qualification](formats-run04/result.json).
- [Studio routing](exported-routing01/studio/result.json), [common rolling routing](exported-routing01/rolling/result.json) and [guided routing](exported-routing02/guided/result.json).
- [Pre-fix lifecycle negative control](guided-lifecycle-pre-fix01/result.json) and [post-fix result](guided-lifecycle-post-fix01/result.json).
- [Hybrid wrapper scope](../mono-host/hybrid-adapter-run01/result.json).

Failed attempts remain recorded: the initial guided focused/layout failure;
the first build recipe's `env=None` error; the second build's protected test-API
compile error; and the pre-fix guided adapter failure. An outer 60-second tool
timeout interrupted focused-run02 after 13 runs; its
[interruption receipt](focused-run02/orchestration-interruption.json) records
the incomplete outcome and subsequent exact-owned cleanup. Focused-run03 runs
the entire unchanged fourteen-run plan with the intended outer time allowance.
No threshold, input, case or failure was removed to obtain a pass.

Studio/common bundles from formats-run03 remain qualified: the only bound source
change in formats-run04 is the guided header, which their selection branches
exclude. All three engine selections were retested in focused-run03.

## Reproduction and limits

Thin consumer recipes are [run_checks.py](../../research/mono/run_checks.py),
[build_formats.py](../../research/mono/build_formats.py) and
[exported_routing.py](../../research/mono/exported_routing.py). They use DSP Lab
for compilation/process execution, hosting, signals, metrics, provenance and
owned workspaces. Plans bind the full tools commit and the separately declared
Studio and optimized rolling runtime headers. Existing archived environments
and pins were preserved. Prepare a fresh plan, review its hash and use a fresh
output directory; completed attempts must not be overwritten.

All owned workspaces are absent. Disposable audio, test executables and compiler
scratch were removed. Three uninstalled VST3 bundles remain as reviewable build
deliverables under `measurements/builds/mono-layout`: Studio/common in
`formats-run03`, guided in `formats-run04`. Their hashes are in the receipts.

This is macOS functional and format validation. It establishes no callback
budget, CPU percentage, hardware acceptance or audible pulsing repair. Studio
remains default. No plugin installation, MPC action, restart, commit or push was
performed for this update.
