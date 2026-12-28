# Latest installed rolling build

The latest MPC trial combines source commit `b27b59324434160e18bab48422ba5090aed27d95`
with the heap-staged setup repair now in `LowLatencyVoiceEngine.h`. The shared
runtime is DSP Lab `58b0d3df78611089b80d910fad3a3295360c69d2`. The exact source,
32 compiler definitions, target identities and installed package hashes are in
the [validation summary](validation/latest-installed-rolling-build.json).

The repair prepares the sinc reader and cached source basis using shared
heap scratch, reducing the largest measured individual ARM setup frame to
20,624 bytes on ARM32 and 20,656 bytes on ARM64. It leaves the processing,
reset and control code unchanged. The original MPC crash location was not
confirmed; the native stack finding is separate evidence.

This is the synchronous rolling trial. It adds no DSP worker queue or CPU
placement change. The installed archive has SHA-256
`3c1b9bed46c9b8b70edf75a433d51787e1de823310d1c771d0947672d6536292`;
all 535 payload files were verified after installation. Only its two ARM
libraries differ from the preceding payload.

The retained native qualification contains 222 captures, 148 exact comparison
edges and 94,461,696 rendered source frames across both floating-point
recipes. Separate loading checks cover 1, 2, 4 and 8 live instances. The
summary binds the original evidence hashes. These checks do not establish
zero callback misses or resolve the reported vocal pulsing.

## Reproduce the DSP libraries

Use a separate development environment for this trial. Ordinary requirements
and `BUILD_VOXSHIFT.py` continue selecting their established shared pin and
Studio default. The setup opt-in itself defaults to zero.

Install DSP Lab at the runtime pin above and Zig 0.13.0 in that environment,
then run from this checkout:

```python
import json
from pathlib import Path
import sys
from dsp_lab.cpp import run_mpc_build
from dsp_lab.provenance import toolchain

recipe = json.loads(Path(
    "docs/validation/latest-installed-rolling-build.json").read_text())
assert toolchain()["source_commit"] == recipe["dsp_lab_runtime_pin"]
raise SystemExit(run_mpc_build(
    Path.cwd(),
    ["plugins/VoxShift", "--target", "all", "--toolchain", "zig",
     "--native-toolchain", "system", "--zig", sys.executable,
     "--no-presets", "--no-ui", "--no-validate"],
    extra_flags=recipe["compiler_definitions"]))
```

This reproduces the DSP build selection, not a byte-identical binary across
compilers or an installer. Skin generation, packaging and verification remain
separate steps in the [build guide](BUILD.md). It neither installs the plugin
nor restarts MPC.

The newer pitch-selection and vocal-continuity experiments remain outside
this build until complete-plugin and device checks qualify them.
