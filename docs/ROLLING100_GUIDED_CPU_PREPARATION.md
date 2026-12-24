# Guided rolling callback study preparation

Worker084 extends the [existing callback protocol](ROLLING100_CPU_DEADLINE.md)
to select the guided stereo renderer explicitly. This is preparation and build
evidence. It contains **no new callback, timing, device or listening result**.
The production selection, installed plugins, controls and shared DSP Lab pin
remain outside this change.

## Objective and preserved boundary

The prepared comparison measures the actual SDK `processReplacing` callback
for Studio063 and guided077, using the same synthetic fixtures, controls,
warmup, complete output hashes, shared clocks and AB/BA pairing as worker070.
It retains raw wall/process-CPU samples, outliers and each renderer's complete
unfitted output identity. The existing shared063 device smoke is separate
evidence; it is not repeated or reinterpreted here.

DSP Lab still owns `benchmark::measure_batch`, paired order/statistics,
hashing/report writes and temporary audio storage. The SDK owns loading,
lifecycle, compilation and SSH. VoxShift owns source composition, this native
observer contract, settings, workloads and acceptance. No new clock, host,
transport, statistics implementation or runtime DSP block is introduced.

The immutable package remains DSP Lab
`c9708385e89e8054c9dfe0c6010d3214826f5036` (`1.2.0.dev12`). All six artifacts
use fresh compilation with the recorded SDK release arithmetic and `-O2`;
this study does not reuse the earlier timing binaries.

## Explicit renderer and observer selection

Rolling variants in the preparation JSON accept `channel_policy`:

```json
[
  {"id":"studio063","kind":"studio","source":"/absolute/frozen063/source"},
  {"id":"guided077","kind":"rolling","channel_policy":"guided",
   "source":"/absolute/frozen077/source",
   "settings":"/absolute/complete-settings077.json"}
]
```

Omitting the field retains the shared renderer with observer2. Explicit
`"shared"` selects that same contract. `"guided"` selects
`GuidedStereoRealtimeEngine` and observer3 together. Studio rejects a rolling
channel policy. The ordinary parameter IDs, presets and saved-state format
are unchanged.

The callback executable accepts the existing arguments followed by optional
`OBSERVER_VERSION`. The driver passes `0` for Studio, `2` for shared rolling
and `3` for guided rolling. Omitting that argument retains the earlier
Studio/shared choice inferred from declared latency. Missing required symbols,
unsupported versions and mismatched Studio/rolling declarations fail. Query3
uses its explicit 81,920-byte maximum; it cannot silently read observer2.
This query runs after suspension and outside all callback clocks.

New raw records use `voxshift-rolling100-callback-probe-v2` and retain the
selected observer version. The complete observer3 dictionary contains:

- The compatibility aggregate, with explicit renderer family and channel
  policy, engine count, render-lane count, engine size and declared latency.
- The FFT-free reference and both audible lanes, each with its full snapshot,
  settings, failure/event counters, guidance packet and capture schedule.
- Matching sample, sample-rate and reset clocks for all three engines.

The CPU adapter reuses `realtime_native.validate_observation` from its frozen
source, then requires every snapshot's settings and processed-frame count to
match the bound workload. It also checks each guided packet's rate. It does
not project a left-only result, drop failures or impose a new sound-quality
threshold. All original dictionaries remain in each raw run and the exact
comparison with that renderer's untimed preflight.

## Local adapter APIs

`observer_version(variant) -> int` selects the probe contract from a variant
dictionary. It returns zero for Studio, two for legacy/shared rolling and
three for guided rolling. An explicit inconsistent version, unknown kind or
unsupported policy raises `ValueError`. The number is a research ABI version,
not an audio parameter.

`validate_run_observer(record, variant, case, adapter) -> None` validates
suspended scalar JSON without native calls, file I/O or mutation. `record`
must use probe schema2 and the selected observer/declared latency. `case`
contains rate in Hz, block in frames, and warmup/iteration counts; their sum
times block must equal the complete processed-frame clock. `adapter` is the
frozen VoxShift native adapter with its public pure validator. Missing or
inconsistent schemas, settings, rates or clocks raise `ValueError`. A valid
record may retain nonzero DSP failure counters: timing consistency does not
make those failures acceptable sound.

## Frozen artifacts and verification

The local artifact root is `/private/tmp/voxshift-rolling100-084`. The source
snapshot was copied before any later canonical selector edits. Its guided
core and wrapper header hashes are respectively:

```text
0f98563c5576017191911d2df8e0501689dd05a86ff75c09b201d55f95d62207
f8930510c1b776ef73cfa6e2c1f47b15b9dee766832357b4d8a9a81fb9ff8dd5
```

The generated guided processor is byte-identical to worker077's final native
processor (`45c580d0c5ad1311a5afe3ffcfb0279279ef84cde6a794afca7c6c07bdd2cc97`).
All eleven Studio source files remain byte-identical to frozen063. The native
adapter includes the public pure validator at
`95e3b684a343efe45d3f0a5d4c7443d3e8656c86793b0aff9fc04abccd92df9a`.

Fresh native and ARM64 SDK libraries for both variants and a callback
executable for each architecture build successfully. Static native symbol
inspection confirms `VSTPluginMain`, observer2 and observer3 in the guided
library; it does not load that library. Thirteen unit tests cover legacy
selection, complete readback, missing right/reference nodes, mismatched and
coherently wrong settings/rates/frame clocks, nonfinite data and retention of
failure counters, alongside the earlier authorization/import/binding gates.
Nine artifact checks validate the three plans, exact sources, six builds,
frozen validator and symbol inspection. Failed earlier smoke attempts and the
successful shared063 timing records remain unchanged.

Three prospective plans are available:

| File | Cases | AB/BA pairs |
| --- | ---: | ---: |
| `smoke-plan001.json` | 48 kHz, 128 frames, harmonic110 only | 2 |
| `ten-workload-plan001.json` | All ten workloads, 48 kHz, 128 frames | 2 |
| `full-plan001.json` | Original 160-cell matrix | 6 |

The first plan is the next proposed execution. The larger plans are separate
options, not authorization to run them. None has a timing result here.
Root's subsequent execution, if undertaken, is a separate study at
`/private/tmp/voxshift-rolling100-mpc-guided-cpu-smoke001`; it does not rewrite
this preparation's zero-execution record.

## Eventual execution

Use the archived driver so later live edits cannot change the prepared study:

```sh
PYTHON=/private/tmp/voxshift-rolling100-spline-pin-env/bin/python
DRIVER=/private/tmp/voxshift-rolling100-084/freeze001/driver.py
"$PYTHON" "$DRIVER" run \
  --plan /private/tmp/voxshift-rolling100-084/smoke-plan001.json \
  --authorization /absolute/fresh-root-authorization.json \
  --target device --host 192.168.1.20 \
  --output /private/tmp/NEW-GUIDED-CPU-SMOKE
```

Root must review the exact final hashes, arrange a new quiet window and issue
a fresh bound authorization before that command. No authorization is created
by this preparation. Synthetic inputs and outputs stay on their execution
machine; private recordings are never read or transferred. The device process
inherits scheduling and makes no application, install, restart, affinity,
governor or project changes. Its BusyBox-compatible activity snapshot uses
plain `ps`; per-callback CPU IDs remain in the timing records.

Zero fixed output buffering does not establish callback deadline headroom,
pitch-acquisition speed, transformed-feature response, physical monitoring
latency or production sound acceptance. Those require their own final-profile
evidence. Compact hashes and preparation status are in
[guided-cpu084.json](../evidence/rolling100/guided-cpu084.json).
