# Guarded paired-float experiment (rejected)

Mode 1 passed its frozen synthetic quality gates but increased paired process-CPU
cost by **9.14788036% at 65 Hz** and **6.11294863% at 110 Hz** in complete
44.1-kHz / 128-frame MPC callbacks. The unapplied patch is retained to make the
negative result reviewable. The selected optional rolling composition remains
paired DOUBLE plus ReadSession; Studio remains the default. Mode 2 was built and frozen but never captured or benchmarked;
it has no quality or performance qualification.

`guarded-paired-float.json` contains sanitized scalar results, source identities,
precision guards and complete unfiltered per-cohort summaries. The quality
counts overlap. `cpp-headers-72.json` binds all 40 public C++ headers from DSP Lab
commit `72f66145bdca236a0096b8e9c0cd671e523d6218`. Python-only package changes do
not establish a new C++ context: verify those header hashes when using another
package pin. The patch changes only `CycleTransformPolicy.h`; its base and
result hashes are in the scalar report. It is not applied by a build alias.

## Reproduce the source and compiler recipe

Use a separate disposable checkout of this source revision. Inspect the patch,
confirm the current header matches the report's base SHA256, and run from the
checkout root:

```sh
patch --dry-run -p1 < research/throughput100/guarded-paired-float.patch
patch -p1 < research/throughput100/guarded-paired-float.patch
```

Install the declared immutable DSP Lab pin and the project's ordinary build
requirements into an isolated interpreter. ARM compilation used Zig 0.13.0.
The following uses maintained `dsp_lab.cpp.run_mpc_build`; no parallel compiler
or host framework is needed. Run once per precision value, saving each result
before building the other. Only values 0 and 1 reproduce the measured pair.
The SDK's existing target recipe retains A55 ISA/features and production
floating-point settings. The reviewed cc1 tokens alter scheduling only.

```python
from pathlib import Path
import sys
from dsp_lab.cpp import run_mpc_build

repo = Path.cwd().resolve()
target, precision = sys.argv[1], int(sys.argv[2])
assert target in ("native", "arm64") and precision in (0, 1)
tune = ["-Xclang", "-tune-cpu", "-Xclang", "cortex-a76"]
defines = [
    "VOXSHIFT_STUDIO_RENDERER=0", "VOXSHIFT_GUIDED_STEREO_RENDERER=0",
    "VOXSHIFT_RUNTIME_PROFILE=3", "VOXSHIFT_RESEARCH_PAIRED_REAL_FFT=1",
    "VOXSHIFT_RESEARCH_CACHED_READ_SESSION=1",
    "VOXSHIFT_RESEARCH_BINARY_SOURCE_PRODUCT=0",
    "VOXSHIFT_RESEARCH_CERTIFIED_PERIODIC=0",
    f"VOXSHIFT_RESEARCH_PAIRED_FFT_FLOAT={precision}",
]
arguments = [str(repo / "plugins/VoxShift"), "--target", target,
             "--toolchain", "zig" if target == "arm64" else "gcc"]
if target == "arm64":
    arguments += ["--zig", sys.executable]
run_mpc_build(repo, arguments, optimization="O2",
              extra_flags=["-D" + value for value in defines],
              target_flags={"native": tune, "arm64": tune})
```

This is a build recipe, not a reproduction of the archived device timing run.
Record actual ordered argv, emitted dependencies, macros, source/package and
binary hashes. Both variants must retain identical ISA/features, FP settings,
controls, histories and capture cadence. Include every conversion, guard and
copy in callback measurements. Test-only usage counters are absent from the
measured SDK and the uncounted whole-consumer quality cohort.

## Interpretation and limits

The finite guards reject tiny, nonnormal, very unequal or unsuitable spectra
and transactionally use the unchanged DOUBLE route. Guards do not authorize
changing the input, history depth, FFT-size policy, capture schedule, thresholds
or the common 2048 coefficient scale. Double rolling differences, energies,
model and phase state remain double. Guard scanning, staging and extra memory
are part of this candidate's cost; smaller element types alone did not yield a
whole-callback gain.

Reproduction of quality requires complete unfitted output/stem comparisons,
quiet bands, stereo/one-zero/unequal channels, automation/reset/tails, floating
point modes and metric calibration under the existing frozen acceptance policy.
The public runtime checks exercise the maintained DOUBLE profiles. They do not
recreate the archived full F32 campaign or constitute a float admission gate.
No private material or runtime timing transport is included here.

The 128/44100 callback period is **2.902494331 ms**. Execution cost, zero added
audio queue, pitch acquisition, transformed response and physical monitoring
latency are distinct. Both retained response failures and the selected DOUBLE
candidate's observed 65-Hz deadline misses remain blockers. No default,
installation, host restart, release or production promotion follows from this
experiment.
