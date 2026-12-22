# Source recovery and verification

Recovered on 2026-12-20 from the owner's `voxshift-mpc-source-0.1.0.zip` and
the later changes recorded in the [original chat](https://chatgpt.com/c/6b27e43c-8d3c-832e-b0be-a30e519f1ca0).
The archive SHA256 is
`ae1981d8cf34ba86e341395fbfa98b3aa95fc49fe393be3d3b89d47a22bc4ad5`.

The archive's DSP, plugin implementation, SDK snapshot and comparison tools are
preserved. Restored later work includes the build wrapper, branded skin generator,
parameter metadata, reserved header row, workflow and project documentation.
The concept artwork was saved by the owner from the original chat. The functional
skin uses the owner's existing Focus project logo because the archive predates
the original chat's logo asset. See `BRANDING.md` for attribution.

Fresh macOS native verification passed all 20 host checks and 25 audio checks.
Skin preview generation reported zero problems. Current audio measurements are
in `evidence/macos-native/audio-checks.json`; the current skin screenshot is
`mpc-skin/previews/voxshift-current-mpc.png`. Other files in `evidence/` retain the
original cloud run's historical results, including its ARM toolchain limitation.

The local Apple compiler needed its SDK C++ headers explicitly selected:

```sh
env CPATH="$(xcrun --show-sdk-path)/usr/include/c++/v1" \
  .venv/bin/python BUILD_VOXSHIFT.py --native
```

ARM compilation, MPC hardware validation and Little AlterBoy reference matching
remain unverified. The repository includes the existing full-build CI workflow;
successful native checks alone do not produce an MPC installer.
