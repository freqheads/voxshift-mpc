# Local vocal preservation runner: reviewable preparation

`qualify_vocals25.py` is prepared but has not been imported or executed. No
recording, decode, payload hash, calibration, render, build or network action
was performed by this preparation. Its immutable published DSP Lab pin is
`b4796fbdd031515a6bb59392d12bafedd94d8603`. Root must use the interpreter
installed from that pin and a fresh completed `build25-full.json`.

The declared cohort is exactly development splice-01 through splice-06 in
acquisition order, each at the unchanged public nine Pitch/Formant settings.
This is a separately named54-case freeze, not a claim to run the historical
8-clip/72-case native-v3 protocol. Reserved clips remain unselected.

Prepare after the matching source/build/pin receipts exist:

```sh
/absolute/pin25/bin/python /private/tmp/voxshift-bounded-magnitude25/qualify_vocals25.py prepare --build /private/tmp/voxshift-bounded-magnitude25/build25-full.json --output /private/tmp/voxshift-bounded-magnitude25/vocal-freeze001
```

Preparation reads only source/build/library/acquisition metadata and library
bytes. It never hashes, opens or decodes recording payloads. It verifies the
existing local-copy/copy-before-read acquisition fields, source snapshots,
the exact27 candidate definitions from `composition-definitions25-full.json`
and exact five COMMON reference definitions,110Hz setup source, installed
header closure, package, actual native library hashes and AST-loaded public
grid. Both the build's composition-recipe and source-binding receipt identities
must match their actual files. The source receipt's published pin/package,
all55 shared headers and both14-file source maps must match the installed
headers, original source roots, build snapshots and build receipt. The freeze
binds both recipe identities and rechecks them at capture. No legacy vocal
module imports or hardcoded legacy pin/settings validation executes. The
existing `control_cases()` function, its GRID and the native host defaults are
loaded by named AST nodes only.

After root assigns the serial local render slot:

```sh
/absolute/pin25/bin/python /private/tmp/voxshift-bounded-magnitude25/qualify_vocals25.py capture --freeze /private/tmp/voxshift-bounded-magnitude25/vocal-freeze001/freeze.json --output /private/tmp/voxshift-bounded-magnitude25/local-vocals001
```

The current `alternative_quality25` adapter supplies its unchanged eight scalar
and twenty spectral calibration controls and AST-loaded010/024 numeric and
spectral functions. Calibration precedes any plugin output. All54 reference
contexts and own replay identities are frozen before the first candidate
output. Every library/case gets two fresh existing `candidate_host` processes;
complete output must repeat exactly within each library. DSP Lab owns float32
transport, decode, metrics, atomic reports and disposable audio scratch. No
host or DSP implementation is copied.

Each full stereo source retains44100Hz, original amplitude and channel order.
Transport is4410 exact preroll zero frames, the full source,44100 exact tail
zero frames, then0..127 explicitly recorded alignment zeros so every actual
callback has128frames. No sample is cropped or resampled. There is no fitted
gain/delay/phase/polarity, limiter or normalization. Metrics retain complete
transport, including all startup and tail/alignment frames. Scalar/local,
active-band and quiet/inactive-band gates remain unchanged. Natural designated
harmonics are explicitly N/A because no independent known-F0 grid is available;
synthetic harmonic/pitch checks remain separate, and no natural pitch/formant
or listening claim follows.

The existing host's explicit coupled setter/startup/readback sequence, actual
binary identity, full frame count,44100/128 request, zero declared queue and
absence of compensation/normalization are checked. Current libraries need no
research observer export: source/definition/build receipts bind their setup;
complete suspended engine counters/trace are not claimed by this workflow.
Meter notification telemetry is disabled (`telemetry=False`); requested-state,
control readback and host metadata checks remain enabled. This omits meter
traces without changing the audio qualification controls or quality gates.

All recordings, decoded hashes, dense metrics and host payloads remain in
private local files. Capture establishes a new mode0700 output root and minimal
private summary before importing dependencies, verifying the freeze or
calibrating quality gates. Those stages run inside the same failure guard as
the renders. The requested freeze path remains private; a verified freeze
identity is recorded only after validation. Normal reports use DSP Lab's writer;
stdlib JSON is limited to the atomic bootstrap and failure fallback if that
writer cannot import or write. Output creation failure never writes to an
existing directory. Stdout contains status,
counts and report location only. Reference audio is stored only inside a DSP
Lab audio_workspace and removed on success or exception; there is no retain-
audio option or audio publication/transfer. All numerical failures remain in
the result; dependency, verification, calibration and structural source/input/
host failures stop with a retained private failure report after output creation.
The report distinguishes an audio workspace never entered, confirmed removal,
and unconfirmed cleanup; workspace cleanup always follows DSP Lab's context
exit. Nothing is installed, restarted, timed or pushed.
