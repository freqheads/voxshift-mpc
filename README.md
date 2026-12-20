# FreqHeads VoxShift

An experimental monophonic vocal transformer for MPC standalone: independent
pitch/formant shifts, linked shifts, Transpose/Quantize/Robot modes, drive,
dry/wet blend, output trim and bypass. Seven built-in programs include Deep House.

## Skin direction

![VoxShift premium skin concept with FreqHeads logo](docs/images/voxshift-skin-concept.png)

This is the visual design concept. It establishes the brushed charcoal panel,
machined controls, violet/cyan lighting, and FreqHeads branding. Its meters and
preset strip are concept artwork, not implemented controls. The current functional
MPC skin uses eight live SDK controls and the original FreqHeads logo, generated
from `plugins/VoxShift/scripts/generate_skin.py`. It does not yet reproduce the
concept's photorealistic controls or metering. The logo is included unchanged;
the MPC scales it at runtime.

![Current functional MPC skin](docs/images/voxshift-current-mpc.png)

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

## Status

The standalone installer now builds with ARM32 and ARM64 binaries:
`plugins/VoxShift/dist/voxshift-0.1.0-mpc.zip`. Extract it and follow `INSTALL.txt`.
The native build passes 20 host checks, 25 audio checks and five harness tests.
MPC hardware performance and compatibility remain untested.

The [DSP Lab 1.0.0 harness](docs/DSP_LAB.md) captures the installed Little AlterBoy and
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

