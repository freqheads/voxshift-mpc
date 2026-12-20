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
python3 -m pip install -r requirements-voxshift.txt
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

Native verification passes 20 host checks and 25 audio checks, including a fresh
macOS verification after source recovery. ARM binaries have not been built. MPC hardware compatibility,
performance and a sound match to Little AlterBoy remain unverified. This project
does not contain an MPC installer until the ARM build succeeds.

Little AlterBoy is installed on the owner's Mac for future comparison renders.
The source includes a render matrix and comparison tool; no reference captures
have been made yet. MPC insert effects do not receive MIDI.

VoxShift source is MIT. Included SDK code is MIT with its attribution preserved;
preview fonts are SIL OFL. See root `LICENSE`, `SDK_REVISION.txt`, and the plugin's
`LICENSE`. FreqHeads branding and concept artwork are project assets, not part
of the SDK; see `BRANDING.md`.

Source recovery and current verification are documented in
[the recovery record](docs/RECOVERY.md).

