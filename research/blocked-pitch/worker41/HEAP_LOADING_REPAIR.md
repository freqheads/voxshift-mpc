# Heap-staged loading qualification

The current source contains the reviewed 31-line setup-only repair with
`VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP` still defaulting to `0`. Explicit `1`
selects DSP Lab's `prepareHeapStaged` APIs for the sinc reader and cached source
plan. Scratch allocation or projection failure aborts preparation; a failed
instance must be rejected and destroyed. The repair adds no whole-engine
transactional guarantee and changes no processing/reset/control code.

The first supported research selection is common rolling, profile 3, blocked
pitch backend 6, hybrid analysis off, and explicitly defined Studio/Guided
selectors both zero. Existing prepared-float-delta/backend and power-cache
exclusions remain in force. The shared setup pin is
`58b0d3df78611089b80d910fad3a3295360c69d2`; optional placement work is separate.

This removes the known large-stack shared setup calls from the selected consumer
branch. It does not establish the cause of an MPC incident or demonstrate that
the installed application can load or run the candidate. The controlled-stack
consumer test and actual SDK worker lifecycle are separate gates.

## Qualification recipe

`preserve_heap41.py` is a research entrypoint. It requires the explicit
`--setup-selection heap-staged` option and ordinarily creates only a frozen
plan. It has no device, install, restart, pacing or affinity operation. Run it
under the separately recorded a788/NumPy2.5.5/SciPy1.18.1 offline snapshot at
`/private/tmp/voxshift-worker41-loading-tools-env/bin/python`, with isolated
Python options `-I -B`. Its helper is imported by exact sibling path. Early
analysis version/origin and metric smoke checks run before C++ compilation.

Before planning, obtain the independently verified fresh Git installation of
the shared setup pin. Supply its Python interpreter as `--candidate-python`;
the wrapper queries that installation only to bind its source identity and
complete include inventory. It requires exactly the four reviewed setup
headers to differ from a788. Both header trees are copied into owned temporary
workspaces before compilation, and actual dependency files prove selection.

For a new plan, supply fresh `--output`, `--candidate-python`, `--candidate-pin`,
`--compiler`, `--zig-python` and `--setup-selection heap-staged` arguments. Do
not add `--execute`. Review the resulting `plan.json`, then invoke the unchanged
recipe with a second fresh output directory, `--execute`,
`--approved-plan PATH`, and `--approved-plan-sha256 SHA256`. Every frozen input
identity must still match. This explicit execution switch records the reviewed
local experiment; it grants no deployment permission.

The three roles are frozen b27/a788, reviewed patched source with selector 0 on
the new pin, and the same patched source/new pin with selector 1. The wrapper
compares frozen→0 and 0→1 independently, using all 17 original lifecycle/noise
cases and all 20 original static-control cases under production contraction and
contraction-off recipes. It retains 15,743,616 source frames per role per FP
recipe, including all original 242 warmup callbacks in the static cases. PCM
bytes, controls and caller FP must match exactly with zero offset or fitting.
Each comparison edge also receives its own unchanged original quality observer
and calibration, so one report cannot overwrite another.

Before the SDK cohorts, six positive and nineteen negative syntax-only compiler
cases verify the setup selector's scope and inherited exclusions. A negative
case must report its specific intended diagnostic. An unrelated compile error
does not pass the guard.

The eight stdlib-only checks in `test_heap_loading_source41.py` verify exact
patch application, the entire default0 source projection, guarded selection,
failure aborts, unchanged runtime suffix and explicit research CLI behavior.
These source checks do not substitute for C++ compiler or loading tests.

## Reusing the adapter

`heap_bridge41.py` has no entrypoint. Its `Role` records explicit source,
include, flags, pin and support inventories. `bind_role` verifies a previously
prepared role; it does not export or patch source. `build_sdk_role` invokes the
maintained DSP Lab SDK builder, records the actual verbose compiler argv, and
checks actual dependencies against the selected immutable role. The builder's
automatic installed include is explicitly demoted with `-isystem` so a different
role snapshot can be selected; dependency proof is required to confirm this.

`relocate_probe` creates an isolated original observer copy whose only source
change redirects its absolute host include to byte-identical exported SDK
support. It retains both hashes and the one-line diff. `compile_observer`
requires dependencies to stay in the chosen shared snapshot and exported
support. `capture_case` uses DSP Lab's audio transport and validates original
source clocks, metadata, controls, FP and latency. `exact_edge` returns complete
PCM/control comparison flags for the caller to retain before enforcing them.
Callers own DSP Lab workspaces and must release all binaries/audio on success
and failure.

Passing this recipe would establish the declared native preservation cohort
only. In-stream automation/state/Link, consumer allocation-failure handling,
controlled-stack preparation, actual worker lifecycle, ARM execution and
loaded-project deadline acceptance still require their own results. There is
no callback or worker timing claim here.
