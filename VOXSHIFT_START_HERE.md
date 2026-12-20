# VoxShift MPC plugin

This archive contains working source and native test evidence for FreqHeads
VoxShift, an experimental vocal pitch/formant effect inspired by Little AlterBoy.
Build it to create `plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`, containing
ARM32 and ARM64 libraries, presets and the branded skin. Follow `INSTALL.txt`
inside that installer. It has not been sound-matched to Little AlterBoy or tested
on MPC hardware.

Version 0.2.0 implements the concept-art skin with live controls, output meters
and preset navigation. See `docs/CONCEPT_SKIN.md` for details and previews.

Start with `plugins/VoxShift/README.md` for controls, CPU/latency, builds,
installation after building, and a reference-comparison workflow.

```sh
python3 -m pip install -r requirements-build.txt
python3 BUILD_VOXSHIFT.py
```

The default command builds both ARM architectures and runs validation/tests
before producing an installer ZIP. An ARM compiler or working Zig download is
required. `--native` runs host verification with a local GCC/Clang compiler.

`evidence/` contains the native host report, functional audio measurements and
a generated MPC screen preview from this delivery. The GitHub Actions workflow
is provided for a reproducible build, but has not been executed remotely.

See `docs/DSP_LAB.md` for automatic comparisons with the installed Little
AlterBoy VST3, additional vocal inputs, provenance and local A/B listening.
