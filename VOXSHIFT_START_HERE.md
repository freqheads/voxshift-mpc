# VoxShift source prototype

This archive contains working source and native test evidence for FreqHeads
VoxShift, an experimental vocal pitch/formant effect inspired by Little AlterBoy.
It does not contain MPC ARM binaries and cannot yet be installed on an MPC.
It has not been sound-matched to Little AlterBoy or tested on MPC hardware.

Start with `plugins/VoxShift/README.md` for controls, CPU/latency, builds,
installation after building, and a reference-comparison workflow.

```sh
python3 -m pip install -r requirements-voxshift.txt
python3 BUILD_VOXSHIFT.py
```

The default command builds both ARM architectures and runs validation/tests
before producing an installer ZIP. An ARM compiler or working Zig download is
required. `--native` runs host verification with a local GCC/Clang compiler.

`evidence/` contains the native host report, functional audio measurements and
a generated MPC screen preview from this delivery. The GitHub Actions workflow
is provided for a reproducible build, but has not been executed remotely.
