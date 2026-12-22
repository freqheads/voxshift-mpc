# FreqHeads VoxShift

An experimental monophonic vocal transformer for MPC standalone: independent
pitch/formant shifts, linked shifts, Transpose/Quantize/Robot modes, drive,
dry/wet blend, output trim and bypass. Seven built-in programs include Deep House.

## Current MPC skin

![VoxShift MPC skin with corrected full-scale Mix ring and selected Quantize face](mpc-skin/previews/voxshift-mix-full-mpc.png)

This SDK render uses the current skin with Mix at 100% and Quantize selected,
showing the corrected ring alignment and filled purple mode face. It is not
a screenshot captured inside MPC. Knob positions and meters follow parameter
values; the original illustration's pointer poses are decorative.

Version 0.2.0 builds the live MPC skin from this artwork: chrome knobs, moving
violet/cyan arcs, numeric displays, Link/Bypass lamps, mode buttons, output fader,
stereo meters with peak hold and working preset arrows. The panel preserves the
concept's original materials and FreqHeads branding. See the
[skin implementation and previews](docs/CONCEPT_SKIN.md).

<details>
<summary>Original concept artwork</summary>

![VoxShift original skin concept with FreqHeads logo](mpc-skin/artwork-input/concept.png)

</details>

## Signal chain

```mermaid
flowchart LR
    I[Stereo input] --> P[Pitch and formant processing]
    P --> D[Drive and DC reduction]
    D --> M[Dry/wet Mix]
    I --> A[Latency-aligned dry signal]
    A --> M
    M --> G[Output gain]
    G --> B[Bypass crossfade]
    A --> B
    B --> O[Stereo output and meters]
```

The processor uses an STFT pitch/formant engine. Transpose, Quantize and Robot
select the pitch behavior; Link makes pitch changes also offset the formant
control. Dry mixing and bypass use the aligned dry signal, matching the engine's
reported 2,048-frame latency.

The [installed-plugin signal measurements](docs/SIGNAL_BEHAVIOR.md) show actual
Pitch and Formant behavior, raw spectra, estimator limits and output-level findings
without requiring a reference-plugin match.

The [all-control P100 work](docs/PARAMETER100_RESULTS.md) fixes mode/preset press
targets, corrects Robot to middle C plus Pitch, and repairs the tracker's 65 Hz
search boundary. Both the production fixes and a new TD-PSOLA candidate complete
the full 178-output native development matrix. TD-PSOLA improves several measured
families but remains experimental; this work has not changed the installed MPC
plugin. See the [measurement API](docs/PARAMETER100_API.md) for reproduction.

The [20-agent CPU campaign](docs/CPU_EFFICIENCY20.md) reduces measured MPC
callback CPU by about 22% for neutral processing and about 4% for shifting in
the primary 48 kHz/128-frame synthetic workload, with exact output in the
declared native and ARM checks. Savings vary with input and mode.

## Build

```sh
python3 -m pip install -r requirements-build.txt
python3 BUILD_VOXSHIFT.py
```

This builds ARM32/ARM64 and native targets, validates, runs audio checks, and
packages a standalone installer. A working Zig download or installed toolchain
is required. For native host checks only with GCC/Clang:

```sh
python3 BUILD_VOXSHIFT.py --native
```

See [the user guide](plugins/VoxShift/README.md) for controls, latency, CPU limits,
installation instructions, and reference comparisons. The full build workflow
is in `.github/workflows/voxshift.yml`.

To build and install into MPC desktop on this computer:

```sh
.venv/bin/python BUILD_VOXSHIFT.py --desktop
.venv/bin/python scripts/mpc_local.py install plugins/VoxShift
```

This installs the local desktop bundle and the same concept-art skin into
`~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift`.
MPC desktop **3.10.2 or later** is required for external plugins. Restart MPC
or choose Tools → Rescan 'External' Plugins after installation. The standalone
installer ZIP remains separate; locally signed desktop builds are installed
directly from the build folder.

## Status

The [isolated formant research](docs/FORMANT_STUDY.md) contains the 20-agent
investigation, optional native prototypes and scalar comparison evidence.
Neither prototype matches LittleAlterBoy, so the default DSP and the working
MPC installation retain the released algorithm. Reusable capture validation
and blind listening preparation live in DSP Lab.

The standalone installer now builds with ARM32 and ARM64 binaries:
`plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`. Extract it and follow `INSTALL.txt`.
The native build passes 20 host checks, 25 audio checks and 16 integration tests.
MPC hardware performance and compatibility remain untested.

The [DSP Lab harness](docs/DSP_LAB.md) captures the installed Little AlterBoy and
the actual VoxShift library with identical inputs, checked controls, binary/input
hashes and explicit timing. Captures show substantial sound differences; VoxShift
has not been tuned to match Little AlterBoy. MPC insert effects do not receive MIDI.
The [110-pair baseline](docs/COMPARISON_BASELINE.md) includes two real vocal
excerpts, multiple sample rates/block sizes and byte-identical repeat checks.

VoxShift source is MIT. Included SDK code is MIT with its attribution preserved;
preview fonts are SIL OFL. See root `LICENSE`, `SDK_REVISION.txt`, and the plugin's
`LICENSE`. FreqHeads branding and concept artwork are project assets, not part
of the SDK; see `BRANDING.md`.

Source recovery and current verification are documented in
[the recovery record](docs/RECOVERY.md).


The isolated-formant research continues in the
[100-agent study](docs/FORMANT100_RESULTS.md), with
[experiment API documentation](docs/FORMANT100_API.md). Experimental models are
opt-in native builds; the released DSP and installed MPC plugin remain unchanged.

The [second 100-agent formant round](docs/FORMANT200_RESULTS.md) evaluates a new
phase/window/gain grid, with [reproduction and API docs](docs/FORMANT200_API.md).
The experimental models remain opt-in; the installed plugin is unchanged.

The [third 100-agent round](docs/FORMANT300_RESULTS.md) includes fresh validation,
[API docs](docs/FORMANT300_API.md), and [Little AlterBoy documentation/binary clues](docs/LITTLE_ALTERBOY_REFERENCES.md).
Neither finalist passes the case-regression guard; the production DSP and MPC
installation remain unchanged.

The [fourth 100-agent round](docs/FORMANT400_RESULTS.md) investigates retained
phase history, tracker behavior and guarded grain activation. Its
[development API](docs/FORMANT400_API.md) and
[sealed capture API](docs/FORMANT400_CAPTURE_API.md) document the shared DSP Lab
workflow and exact native research builds.

The [fifth 100-agent round](docs/FORMANT500_RESULTS.md) tests an actual native
TD-PSOLA engine with separate analysis/synthesis clocks and source-time progression.
No finalist passes fresh qualification; strict functional failures and retention
limits remain explicit. See the [functional and build guide](docs/FORMANT500_FUNCTIONAL_API.md).
That round's research did not replace the released engine. P100 production
corrections and its separate native candidates are described above; their source
and validation status are recorded independently of the historical F500 results.

Developer reference: [shared runtime DSP integration](docs/RUNTIME_DSP.md).
