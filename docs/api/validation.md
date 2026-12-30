# Validation and rendering tools

These are developer interfaces for checking the actual plugin and its source.
They do not alter an installed plugin. Set up the pinned environment with the
[build guide](../BUILD.md) and [DSP Lab guide](../DSP_LAB.md).

## Native plugin rendering

[`comparison/candidate_host.py`](../../comparison/candidate_host.py) owns the
VoxShift native ABI and physical control mapping. Its `render` function loads
the native MPC-format library, follows the SDK lifecycle and returns float32
audio plus a manifest.

This example assumes the default Studio library and its fixed comparison
policy. Read the returned latency for a selected rolling library rather than
reusing the Studio assertion.

```python
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path("comparison").resolve()))
from candidate_host import DEFAULTS, render

# macOS path; use voxshift.so on Linux or voxshift.dll on Windows.
plugin = Path("plugins/VoxShift/build/native/voxshift.dylib")
source = np.zeros((48000, 2), dtype=np.float32)
source[0] = (0.25, -0.25)
output, manifest = render(
    plugin, source, 48000, 128,
    {**DEFAULTS, "Pitch": 7, "Formant": -3},
)
assert output.shape == source.shape
assert np.isfinite(output).all()
assert manifest["reported_latency_samples"] == 2048
```

Signature:

```python
render(plugin, source, rate, block, controls, *, program=0,
       telemetry=False, control_order=None, observation_callback=None,
       latency_policy='fixed')
```

`source` must be nonempty finite stereo audio shaped `(frames, 2)`; it is
converted to float32 without normalization or resampling. `rate` and `block`
must be positive. Supply all eight controls using the display names from
`DEFAULTS` and their [physical units](parameters.md). `program` selects a factory
program before explicit controls are applied. Return audio retains the input
length; append your intended preroll/tail to the input explicitly. The adapter
does not align output, fit gain, trim reported latency or infer a silent tail.

The manifest identifies actual settings/readbacks, reported latency and
provenance. `telemetry=True` records meter publications. Optional
`control_order` declares the static setter sequence, ending in `read_all`;
`control_actions` validates it before loading the plugin. For a bulk linked
snapshot, use `Link=0` first, set Output/Pitch/Formant/Mode/Drive/Mix/Bypass,
then `Link=requested` and `read_all`. Interactive Pitch/Formant setters can
legitimately move both linked coordinates, so their order matters. Request equal
Pitch/Formant values for a linked snapshot: enabling Link snaps Formant to Pitch,
and the strict native adapter rejects a requested/observed mismatch. Settings that
cannot be represented raise `ControlStateUnavailable`, whose `manifest` retains
the requested/observed state. Invalid input, controls or ABI raise an exception.
`observation_callback`, when provided, is called at the adapter's suspended
observation boundary; it is not a real-time audio callback.

For a library exposing the native latency-policy API, the manifest
also records `latency_policy.before_audio` after accepted controls, mains-on and
`startProcess`, and `latency_policy.after_audio` after the final processing call.
Each detached snapshot contains the accepted policy, adaptive capability,
applied timeline latency and host-reported latency in samples. It also contains
the appended Live parameter's index 13 and normalized 0/1 readback when present.
Older libraries with thirteen parameters report those Live fields as `None`.
Qualification of current adaptive Live processing requires fourteen parameters
and vendor API version 2. Historical version 1 describes neutral-only direct
monitoring, so its shifted recordings do not validate the adaptive engine.

Version 2 snapshots additionally contain `engine_policy` with the value
`fixed_studio_or_adaptive_rolling`, `active_engine_index` (`0` Studio, `1`
rolling) and `active_engine` (`studio` or `rolling`). The selection receipt uses
the corresponding `active_engine_index_at_selection` and
`active_engine_at_selection` names, along with the same `engine_policy` tag.
These fields come from vendor selector 5; they are absent from version 1 receipts.
Before preparation the applied-engine query defaults to Studio; successful
setup selection/reset establishes its requested engine. Use the before/after
audio snapshots to check actual processing, not only the selection receipt.

The thin helper is
`latency_observation(dispatch, get_parameter, parameter_count, reported_samples)`.
Call it only at a serialized host boundary with the instance alive. It reads
the existing VoxShift ABI, sets no parameter and returns owned scalar data.
It raises `ValueError` for an unavailable API, invalid policy/applied-latency
value or nonboolean Live readback. These are metadata observations, not measured
audio onset, callback cost or physical monitoring delay. Libraries without this
API retain their existing `legacy_as_built` observation path.

### Live engine routing checks

[`tests/test_live_engine_switch.py`](../../tests/test_live_engine_switch.py)
runs authored versioned-ABI controls during ordinary test discovery. To compile
and execute its current native wrapper/core comparison, use the published
runtime pin from the requirements and a fresh output directory:

```sh
python tests/test_live_engine_switch.py
python tests/test_live_engine_switch.py --execute --output measurements/live-engine-001
```

The explicit run covers fixed and adaptive selection across rates, channel
layouts, controls, state and block partitions under both FP policies. Its
separate frozen-wrapper comparison retains exact Live-off output. It records
source/shared-header/compiler identities and raw scalar results locally; DSP
Lab owns and removes build/run scratch. Focused flags expose in-place handoffs,
the controlled small-stack SDK load case or preservation alone; see `--help`
before choosing one. Those are declared subsets, not full-suite substitutes.
No recording, installed reference or MPC device is used. Route/oracle and
loading checks do not establish tracking accuracy, audible response or deadlines.

The ABI adapter is a low-level in-process interface. For a test that needs crash
isolation, invoke it through the existing shared process/float32 transport in
DSP Lab rather than building another plugin-host framework. Validate the actual
VST3 through DSP Lab's loader or the desktop host checks; do not relabel a native
render as a VST3 result.

## Experimental streaming renderer

### Rolling model re-entry

Run the opt-in actual-engine regression from an interpreter containing immutable
DSP Lab tools commit `3160e600016fb92effabd4c3dd222598dac817c8`:

```sh
python tests/test_realtime_reentry.py --output measurements/reentry-001
```

The destination must be new. POSIX execution needs a C++17 compiler; `CXX`
selects it. Importing the module, test discovery and `--help` do not compile or
process audio. The runner uses live source, records source/header/compiler and
artifact hashes, and removes its DSP Lab-owned synthetic outputs and binaries.
The default runtime headers are those installed with that tools package. To
qualify a different runtime revision, supply both
`--runtime-include /path/to/include` and `--runtime-source-commit FULL_40_HEX_COMMIT`.
The report separates the immutable tools pin from that explicit runtime identity,
records the complete header inventory and verifies actual compiler dependencies.
An incompatible header set fails without falling back to another installation
or changing the declared heap/backend composition. A tools-header result does
not qualify headers installed on hardware or used by another plugin build.

The 24-case matrix covers 44.1/48 kHz under ordinary and disabled FP contraction.
It checks actual captures at fully released, partial, tiny-positive and
valid-cycle boundaries; actual silence/reacquisition; and sample-exact neutral,
Mix0 and Bypass paths. The existing friend hook arranges labelled internal
boundaries; those cases do not measure pitch acquisition. A separate ungated,
nonadaptive settings case covers the legacy path in the declared rolling
composition. The probe requires zero reported queued samples and finite safe
history, without claiming immediate transformed audio, callback deadlines,
native-wrapper/ARM qualification or listening acceptance.

For the current 110 Hz eligibility policy, `tests/rolling110_gate.py` compiles
the actual engine with the installed DSP Lab pin and compares complete streams
under 1/128 tick grouping. It accepts a fresh `--output` directory, optional
`--runtime-profile {strict,paired-session}` (default `paired-session`),
`--fp-contract {compiler-default,off,fast}` and `--sanitize`. Reports retain
literal estimated-threshold, guided-lane, fallback, lifecycle and allocation
checks. Grouping ticks is not native callback timing.
`tests/rolling110_native.py` instead requires `--plugin`, `--probe` and a fresh
`--output`; its explicit `--control-contract {fused,separate}` controls the
source-derived SDK Output oracle. It uses DSP Lab float32 transport, YIN,
scratch cleanup and provenance; the SDK probe uses shared benchmark clocks
around every actual `processReplacing`. See [build commands, result scope and
API](../ROLLING_110HZ_ROUTING.md). These checks do not install or launch an audio
application, and they use no private recordings.

The [selection API](renderers.md) covers canonical Studio/common/guided builds.
The opt-in [renderer guide](../REALTIME_RENDERER.md) covers generated native/VST3 builds,
source API, static/timing probes and lifecycle qualification. Normal builds
retain Studio. The generated native wrapper uses the same parameter/state/host
adapter and exposes its actual zero-sample queue through standard readback.
Canonical plugin builds do not export the research observer. Generated research
libraries expose their suspended scalar observer through
`realtime_observation: true` in the existing worker JSON. Version 1 is the
historical default; request `realtime_observer_version: 2` for complete shared
settings/diagnostics, or `3` for the explicitly guided composition's aggregate,
reference and both lanes. The explicit version requires the enabled flag and
matching generated ABI. These options never read or format observer data in
the audio callback; missing native symbols are errors, not fallback data.

`comparison/realtime_validation.py prepare` freezes generated inputs and the
selected source before a compiled-engine run. `--latency-samples 0` is the R4
default; `64` describes earlier candidates. Current v2 runs reject mismatched
queue/stem readbacks or unequal pre-event prefixes. Source hashes prevent
using a changed adapter with an old freeze. The retained R4 v1 study predates
this correction and explicitly records its inherited 64-sample policy-label
discrepancy. No unchanged static sound threshold was relaxed.

[`comparison/realtime_vocals.py`](../../comparison/realtime_vocals.py) composes
DSP Lab decoding, process transport, metrics, provenance and audio scratch with
the native adapter. It owns the fixed ten-clip/nine-setting vocal cohort:

```sh
python comparison/realtime_vocals.py prepare \
  --manifest /path/to/verified-local-clip-manifest.json \
  --build measurements/realtime-native-001/build.json \
  --latency-samples 0 --output measurements/realtime-vocal-freeze-001
python comparison/realtime_vocals.py capture \
  --freeze measurements/realtime-vocal-freeze-001/freeze.json \
  --ready-flag /path/to/coordinator-ready.json \
  --output measurements/realtime-vocal-run-001 --retain-audio
```

Both destinations must be new. Before capture, the coordinator's JSON must
contain `ready: true`, matching `engine_source_sha256` and `freeze_sha256`.
Preparation validates all ten source records, binary/source/policy identities
and the native setter/read-all protocol. Captures retain native rates/stereo,
100 ms silence before each complete clip, a 1 s tail, block 128, program zero,
all eight accepted controls, meters and suspended model counters. There is no
resampling, output normalization, fitted gain/delay or host compensation.
`--retain-audio` keeps full raw local WAVs; otherwise the shared disposable
workspace owns the audio lifetime. Never commit or transfer these vocals to MPC.

Reports distinguish signal/host safety from pitch correctness and listening.
`audio_summary(source, output, rate, *, latency_samples=2048)` in the older
`pitch_guard_vocals` adapter retains its historical default; the streaming
adapter passes its frozen 0/64-sample alignment explicitly. This alignment is
a declared dropout-comparison policy, not a fitted latency estimate. Peaks
above full scale remain visible. The independent natural F0 proxy is retained
as evidence with all inconclusive windows; it does not supply a sonic verdict.

## Channel-layout checks

The [mono/stereo verification report](../../evidence/mono/REPORT.md) documents
the focused core/native probes and exported-format routing recipe. It covers
actual single-lane execution, ignored unused input, state and layout reprepare,
meters, dry/Bypass timelines, current control IDs/programs, and exact existing
stereo output under two contraction policies. Known synthetic pitch checks use
DSP Lab's independent estimator with fixed support and no target-guided fit.

`research/mono/run_checks.py prepare --output <fresh-plan-directory>` records
the immutable source/header identities and prospective bounds without running
audio. `execute --plan <plan.json> --reviewed-plan-sha <sha256> --output
<fresh-result-directory>` enforces that plan. Use its declared interpreter and
dependencies with `-I -B`, and an outer process allowance at least as long as
the plan's bound. Preserve failed and interrupted attempts.

`research/mono/build_formats.py --output <fresh-evidence> --bundles
<fresh-uninstalled-bundles>` builds all three VST3 selections and runs compiled
adapter/signature checks. Repeatable `--renderer studio|rolling|guided` selects
affected builds. The exported routing recipe accepts explicit qualification,
bundle and evidence paths and admits only bundles with passing build, CTest and
signature receipts. These are consumer policies composed with DSP Lab's shared
workspace, process, provenance, host, signal and metric APIs; they do not install
anything or operate an audio device.

## Exported VST3 host checks

Build the native library and the VST3 bundle, then run:

```sh
python -m unittest discover -s tests -p test_vst3_host.py -v
```

This uses `dsp_lab.hosts.load_plugin` to load the exported bundle through the
actual host backend, and compares it with `candidate_host.render` using the
actual native library. It covers nine settings across 44.1/48/96 kHz and blocks
37/128/511, asymmetric synthetic input and chronological silence/tails. Further
cases verify mono host negotiation against duplicated-input native left output,
reported/impulse-peak delay, an independent exact fully bypassed
2,048-frame delay, normalized control readbacks, edited raw-state recall in a
new host instance, invalid-state handling and Link behavior. Link checks cover
the enable-time snap from an unequal pair, exact matching values in both
directions, both full-range endpoints, non-grid normalized Floats and independent
editing after unlinking. Link keeps Pitch unchanged when enabled and sets
Formant to Pitch.

The main-thread interaction case sends 90 Pitch and six slower Formant gestures,
with one primary setter before each 128-frame callback and no counterpart setter
or intermediate feedback wait. Every callback is followed by an explicit
main-thread provider dispatcher flush and public state replay into the second
real instance; both replayed coordinates must equal the exact latest requested
Float. The complete chronological fixture and tail are retained. Immediate live
host caches are recorded separately and are not accepted-state evidence.
Compiled editor checks also require both local sliders to update within the same
gesture, before a timer refresh.

Two fresh actual-host instances separately check visible controller publication,
with one changed primary gesture in each direction on the real native editor
loop. Exact factory feedback establishes readiness within the existing separate
ten-second cold-start budget. One actual fixture callback drains the resulting
stable feedback input before the sole changed gesture. That gesture retains the
one-second exact-feedback budget; the entire two-instance editor case retains a
twenty-second watchdog. It uses public `show_editor(close_event)` only, with no
custom event pump, worker state operations or claim of GUI-touch automation.

VST3/native output equality is complete float32 byte equality, with no fitted
gain, delay or polarity. The VST3 parameter bridge retains normalized Float
values; tests use `plugin.parameters[key].raw_value` to avoid display-text
quantization. In this host, the audio keys are `output_db`, `pitch_st`,
`formant_st`, `link`, `mode`, `drive`, `mix` and `bypass`; a separate `program`
field selects host programs before the eight explicit audio setters. Bulk
setup on a fresh instance unlinks first, sets both visible Pitch/Formant
coordinates, then applies the requested Link state last. Linked requests are
recorded separately from their accepted snapshot, where Formant equals Pitch.
The native comparison uses that same accepted state. During processing,
the main-thread test delivers Link OFF through a real processing callback and
explicit `raw_state` dispatcher flush, delivers independent coordinates while OFF
through another such boundary, then delivers Link ON separately. Same-callback
OFF/ON values can coalesce;
use guarded state/program recall rather than assuming an ordered bulk setter
transaction. Interactive moves set only the primary control and observe its
coupled counterpart; they do not write that counterpart to manufacture a pass. The stable
plugin IDs remain those in the [parameter contract](parameters.md).

The edited-state scenario first delivers fresh bulk-setup input through a complete
`reset=False` callback before selecting another factory program. Program,
control, capture and restore calls then stay on the main thread, with actual
callbacks and explicit provider dispatcher flushes between transactions.
A second real instance replays each complete saved state and checks exact
normalized values before further edits. The first instance also publicly restores
its accepted factory state before edited setters, and its accepted unlinked
state before the independent unequal-pair setup. These declared setup restores
synchronize its controller/cache and request a DSP-history reset on the next
callback. A state read alone only flushes pending controller delivery; it does
not refresh stale cache values. The retained first correction exposed this:
Mode 0 still matched the stale cache after a factory change to Mode .5 and was
not delivered as intended. No same-instance state restore or reset is performed
within the 96-gesture burst; its state probes restore only the second instance. Edited controls include Quantize back
to Transpose and non-display-grid Floats. Both saved-state audio renders use the
same public `reset=True` initialization and require complete float32 byte
equality, unchanged controls and saved bytes. This remains a same-host state
replay check, separate from native/export `reset=False` preservation.

Pedalboard 0.9.26 exposes a live readable host cache and a separately deferred
controller-update channel for worker setters. A cache can already match a request
while an older controller copy remains pending; a processing callback alone does
not drain that copy. Reading `raw_state` explicitly flushes that dispatcher and
must happen on the host main/message thread. It is a delivery action, not a
passive snapshot. Plugin feedback via `performEdit` can also populate the next
input queue, which is why the visible case drains stable factory feedback before
its fresh gesture. Production Link cannot distinguish a stale numeric input
from a new legitimate gesture to the same value; its semantics are unchanged.

Public complete-state replay is labelled as such. Pedalboard's outer state wraps
encoded IComponent/IEditController streams, and full restore can apply those
streams sequentially. Restored controller readbacks are not a direct component
state decoder. The exact saved-state audio comparison independently checks the
replayed renderer. Failure JSON retains the small wrapped state bytes in hex,
along with before/after-flush caches and replayed values; it does not scan the
outer byte stream for an unencoded component XML root.

A controlled actual-host comparison at consumer `db261ca` reproduced the retained
CI failure: delayed controller delivery yielded `.875/.875/Link1`; flushing the
independent edit on main before relinking yielded `.75/.75/Link1`. The original
CI record and failed run remain evidence of the provider ordering limitation.
The local reproduction used Python 3.13.5 and Pedalboard 0.9.26; failed CI used
Python 3.12.10. That local result does not qualify the revised test on Python 3.12.

Every run uses a fresh ignored `measurements/vst3-host/` directory containing
source/bundle/native hashes, separate cache/state-replay observations and complete
output hashes. DSP Lab workspaces remove successful transient audio; failed
output and postcondition diagnostics remain local. Main-thread control/state
checks and bounded editor-loop publication are distinct evidence. A functioning
GUI session is required for the latter. No arbitrary concurrent-writer or
automatically serviced headless-controller guarantee is inferred.
Neither the test nor the host compensates latency, normalizes source audio or transfers inputs
to a device. A missing artifact/dependency produces an explicit skip, not a
successful host qualification. Passing this host does not establish arbitrary
DAW, GUI-touch, operating-system or hardware behavior.

## Frozen source preservation

The opt-in pitch guard has separate [qualification instructions](../PITCH_GUARD.md).
Its synthetic policy is frozen in
[`pitch-correction-guard-policy.json`](../../tests/fixtures/pitch-correction-guard-policy.json),
and its natural-vocal policy in
[`pitch-guard-natural-policy.json`](../../tests/fixtures/pitch-guard-natural-policy.json).
The native build/capture adapter is
[`pitch_guard_vocals.py`](../../comparison/pitch_guard_vocals.py).
Natural vocals stay local; the adapter verifies source hashes, preserves their
native rates/stereo/levels, and records complete output identities. Manual-mode
outputs must remain exact across profiles. Automatic differences require
separate functional evidence; no waveform statistic is a listening verdict.

The existing source oracle uses DSP Lab's immutable Git-source comparison API:

```sh
python tests/runtime_reuse.py --component fft --output build/runtime-fft.json
python tests/runtime_reuse.py --output build/runtime-audio.json
python tests/runtime_reuse.py --fp-contract off --output build/runtime-audio-off.json
```

The default frozen source is `ba4fdae87889c9c8f4021a6e4669252de7ecfc8c`.
Fetch that commit first in a shallow clone. Options include `--reference`,
`--compiler`, `--fp-contract {off,on,compiler-default}` and
`--component {audio,fft}`. A mismatch produces a nonzero exit status. Outputs
remain unfitted and are compared byte for byte under the same compiler recipe;
no test audio is retained by this command. Reports include all three production/
research compile profiles. Do not replace their source or thresholds to repair
a new result.

This source oracle exercises procedural rates, automation/reset and tails.
It complements actual-format tests; it does not validate a host's UI event path,
state notifications, device scheduling or listening acceptance.

## SDK host and functional checks

`BUILD_VOXSHIFT.py` runs the SDK's native host and
[`verify_audio.py`](../../plugins/VoxShift/scripts/verify_audio.py), which checks
neutral delay, pitch shifts, formant direction, modes, dry/bypass alignment,
stereo independence, block-size behavior and finite output. It writes reports
under `plugins/VoxShift/build/verification/`.

`--renderer studio`, `rolling` or `rolling-independent` selects the declared
functional contract. Common rolling retains the original independent-note
measurement as a non-required false observation when it fails and adds the
named common-source phase/antiphase/one-sided checks. It does not convert that
old failure into a pass. See [the stereo policy](../ROLLING100_COMMON_TRACKER089.md#stereo-acceptance-policy).

Use `.sdk-tools/host_sim --help` for the built host's native test/render commands.
The library is `.dylib` on macOS, `.so` on Linux and `.dll` on Windows. State,
preset and automation behavior should be tested through each actual adapter,
not inferred from a bare-engine waveform. The [desktop guide](../../desktop/README.md)
lists VST3-specific build and host checks.

## CPU comparison adapter

[`comparison/cpu20.py`](../../comparison/cpu20.py) composes the SDK Builder/host
with DSP Lab's raw timers, paired statistics, hashes and report writers:

| Command | Role |
| --- | --- |
| `build --name NAME` | Build an immutable baseline source snapshot, with explicit optional engine/wrapper/header overrides |
| `runner` | Compile the SDK-host-based measurement/export probe |
| `quality` | Compare complete native raw output and terminal readback across the declared static matrix |
| `measure` | Run serial local native A/B pairs with explicit workload dimensions |

Use each command's `--help` for required paths and options. A build's name and
output folders must be fresh; verification rehashes binaries before using them.
The adapter's baseline is fixed at `a91ca84f73a22747ee849946343e2537c8bb863f`.
It still uses the selected shared headers, so reproducing an older full runtime
also requires that runtime's explicit include directory. A current engine
candidate uses `--engine plugins/VoxShift/src/VoiceEngine.h`.

The probe explicitly selects FixedStudio when the native policy API exists,
before preparing or timing audio. Legacy libraries retain `legacy_as_built`
provenance; their timing is checked rather than relabeled as a selected policy.

`fixed_state_comparison(reference, candidate)` accepts two raw probe readbacks
and returns exact predicates for the eight actual controls, matching workload,
terminal energy/peak and fixed policy/reported/applied timing described below.
Native and MPC timing pairs use this shared plugin-specific gate; elapsed
times and host callback counts may differ. It does not compare complete audio.

`quality_comparison(reference, candidate)` adds complete-output and untimed
requirements. It accepts the two output records
containing `sha256`, `bytes` and raw probe `readback`. It requires exact complete
output bytes, eight actual normalized audio controls, terminal energy/peak,
matching workload dimensions and 2,048 reported samples. Modern libraries must
also read back FixedStudio and 2,048 applied samples. The capture must be untimed
with zero wall/CPU seconds. The returned mapping includes each predicate and
an aggregate `equal`; missing or malformed control/policy snapshots raise
`ValueError`. Rebuild the probe instead of passing an older report that lacks
those observations. The function performs no audio rendering or mutation.

Host callback counts and policy-selection provenance remain in the raw records;
they are not signal-equality requirements. `quality` fails on any signal,
control, workload or timing predicate, a failed child or malformed output, and
preserves partial reports, diagnostics and available failure audio.
`measure` retains raw balanced pair records without fitting or filtering. Keep
warmup and timed durations large enough to pass the 2,048-sample latency and
exercise representative steady-state work. Output export is a separate untimed
run, not I/O inside a measured callback.

[`comparison/cpu20_mpc.py`](../../comparison/cpu20_mpc.py) is the explicit
MPC-device adapter. It uses the SDK Remote transport, temporary libraries,
transferred-binary hashes, exact raw-output smoke checks and serial paired
measurements. Smoke captures use remote `sha256sum` and `wc -c` for actual dump
digest and byte count, then apply `quality_comparison`. Timed pairs apply only
`fixed_state_comparison`; they do not invent complete-output evidence. Both
retain all raw observations and the comparison predicates. The adapter does
not install or restart the MPC app. Choose the device,
core/rate/block, inputs and run duration deliberately. Its default one-core
affinity applies to the temporary probe; future multicore tests need an
appropriate allowed core set.

The current probe repeats two seconds rounded down to whole callbacks. It does
not create a chronological silent tail. Batch average wall/process-CPU cost,
worst-case callback deadlines, multi-instance scheduling and whole-app CPU are
separate quantities. Shared units/order/statistics are documented in the
[DSP Lab benchmark API](https://github.com/freqheads/dsp-lab/blob/fe68bea7b9c898eaf11de59b1262a1dde1ade7dc/docs/api/benchmark.md).
Historical campaign measurements belong to their own archived source versions.

## UI checks

Generate a concept preview and use DSP Lab's browser checker as described in
[DSP Lab setup](../DSP_LAB.md#preview-the-mpc-interface). VoxShift supplies its
local selector/assertion file. For source-asset checks:

```sh
python -m unittest discover -s mpc-skin/tests -v
```

A preview confirms its own renderer, geometry and simulated interactions. Check
actual device controls and actual VST3 editor behavior separately. State what
was tested, including remaining platform/device limits.

Return to [API guide](../API.md).
