# DSP Lab tools for VoxShift

[FreqHeads DSP Lab](https://github.com/freqheads/dsp-lab) supplies shared runtime
headers and development tools. Ordinary MPC and VST3 users install the built
plugin; they do not need Python or DSP Lab on the audio device.

## Install the pinned tools

From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-build.txt -r requirements-dsp-lab.txt
python -m dsp_lab --version
python -c 'from dsp_lab.provenance import toolchain; print(toolchain())'
```

Windows activation is `.venv\Scripts\Activate.ps1`. Use this same interpreter
for experiments, native checks and CMake's `Python3_EXECUTABLE`.

The authoritative full pin is in
[`requirements-dsp-lab.txt`](../requirements-dsp-lab.txt); the
[build requirements](../requirements-build.txt) must select that same commit.
Build dependencies select image support;
development requirements add analysis and plugin hosting. The full commit,
not only the development-version string, identifies the installed code.

The current pin is `58b0d3df78611089b80d910fad3a3295360c69d2`
(`1.2.0.dev36`). It supplies heap-staged preparation for the adaptive engine's
interpolation coefficient banks and source-cache setup, so constructing a
Live-capable instance does not put those setup temporaries on a small device stack. This is
a setup mechanism, not a claim of smaller callback cost or instantaneous pitch
acquisition. Both engines are prepared outside audio; selecting Live resets
the incoming prepared owner without allocating.

The preceding Opt40 pin `a78841f89c93baeea496ae19b5ce8a5354c995ee`
replaced four paired-FFT mirror-index remainders with equivalent power-of-two
masks. Its recorded fresh-install64-header, four-native-integration and three
Studio-formant exact comparisons remain in [Opt40](ROLLING_OPT40.md). Those
historical checks do not substitute for qualification of the new pin or the
runtime engine switch. The optional agreement cache remains disabled.

The current pin also passes the same-platform Studio preservation comparison
for all three formant profiles under production and disabled contraction,
matching 4,320,040 output bytes per profile and FP policy. This establishes the tested Studio
arithmetic preservation, not adaptive sound, routing, device loading or callback
performance.

The preceding `3ef60db` pin added optional actual-thread observation and worker-only profiling metadata
for the [installed callback diagnostic](ROLLING_HOST38.md). Ordinary defaults
are unchanged. The current pin retains the acceleration of the optional
[blocked rolling pitch tracker](BLOCKED_PITCH_BACKEND.md) when its complete
history contains exact zeros. The default estimate schedule stays unchanged.
Two optional estimate grids change publication timing and need separate sound
and response qualification. An optional
[bounded worker API](https://github.com/freqheads/dsp-lab/blob/58b0d3df78611089b80d910fad3a3295360c69d2/docs/api/bounded-worker.md)
provides nonblocking callback transport; it does not enable threaded VoxShift
processing or promise a deadline. The blocked tracker's grouped accumulation
still requires its own numerical qualification. This pin
retains the [four-lag replay](INTERLEAVED_PITCH_REPLAY.md) backend, existing
deferred SoA TwoSum policies and their type identities. The
ordinary plugin default remains Studio. The rejected prepared FFT additions
from dev28 are absent from this pin. Their immutable source and failed
qualification results remain in the [research record](../evidence/render-fft-runs/REPORT.md).

The current pin includes the optional bounded natural spline used by the
[experimental source-line envelope](ROLLING100_NATURAL_ENVELOPE.md). Generic
fitting/evaluation remains shared; source-knot selection, gap filling, carrier
gates and target spectral mapping remain VoxShift policy. The selected runtime
also removes a redundant integer remainder from fractional-delay reads without
changing their interpolation arithmetic. This is a kernel preservation change,
not a whole-plugin CPU acceptance claim. Earlier experiment
pins and archived environments retain their original code and results.

When deliberately changing between same-version development commits in an
existing environment, pip can retain the earlier installation. After installing
the required dependencies, force reinstall the selected package if necessary:

```sh
python -m pip install --force-reinstall --no-deps -r requirements-dsp-lab.txt
python -c 'from dsp_lab.provenance import toolchain; print(toolchain())'
```

Verify `source_commit` before running a pinned check. Do not upgrade an archived
experiment's environment in place to make a newer command work.

## What belongs where

Use DSP Lab for **all custom reusable infrastructure**: parameterized signals,
plugin hosting support, process transport, audio/file I/O, metrics, temporary
workspaces, case scheduling, hashes, provenance, browser lifecycle/interactions,
CPU timing/statistics and reusable validation/report mechanisms. Common DSP
kernels with explicit numeric policies also belong there.

VoxShift retains sound-specific composition and tuning, parameters, factory
programs, format adapters, artwork, named fixture recipes and acceptance policy.
The bundled MPC SDK and JUCE remain the compiler/format interfaces. A new
reusable mechanism belongs upstream in DSP Lab, followed by a published full
pin and consumer verification, rather than a local generic replacement.

## Runtime headers

The SDK build and VST3 CMake configuration locate shared headers through the
installed package. For a direct C++ integration:

```sh
python -m dsp_lab cpp --include-dir
```

The resulting directory contains the FFT, smoothing, drive, filter and delay
headers used by the engine. See [runtime integration](RUNTIME_DSP.md), the
[engine API](api/engine.md) and the shared
[runtime reference](https://github.com/freqheads/dsp-lab/blob/58b0d3df78611089b80d910fad3a3295360c69d2/docs/RUNTIME_DSP.md).
Compiled plugins embed this code and have no Python package dependency at run time.

## Validate audio and adapters

Use the SDK host or VoxShift's native adapter for the MPC-format library.
Use the shared plugin loader for a VST3 bundle. The native development library
is not a VST3 bundle, and a VST3 host does not load it as one.

The [validation API guide](api/validation.md) documents native float32 rendering,
source-preservation checks, browser checks and CPU tools. The shared
[API reference](https://github.com/freqheads/dsp-lab/blob/8a2b8359943843c3a99485769f4d340724faedc1/docs/API.md)
and [usage guide](https://github.com/freqheads/dsp-lab/blob/8a2b8359943843c3a99485769f4d340724faedc1/docs/USAGE.md)
describe generic hosting, I/O and measurement calls.

Define the objective before measuring: functional behavior, exact-output
preservation, listening, UI behavior and device performance are separate claims.
Record controls and readback, format, source/binary/input identities, stereo
policy, rate/block pattern, reset/warmup/tails and latency treatment. Keep
unfitted output comparisons; a fitted exploratory result must be identified
separately. A waveform metric is not a universal listening threshold.

## Preview the MPC interface

Browser transport belongs to DSP Lab; VoxShift owns its checks and selectors:

```sh
python mpc-skin/scripts/preview_concept.py
python -m dsp_lab browser-check \
  plugins/VoxShift/build/concept-preview/index.html \
  --checks comparison/check_skin_preview.mjs \
  --output measurements/ui-check-001
```

This needs Node.js 22 or later and an installed Chrome/Chromium. Choose a fresh
output directory. A browser preview checks its own renderer and interactions;
it does not replace actual MPC touch/display verification. See the shared
[browser API](https://github.com/freqheads/dsp-lab/blob/8a2b8359943843c3a99485769f4d340724faedc1/docs/api/browser.md).

## Keep generated audio local

Use `dsp_lab.workspace.audio_workspace()` or the shared case-run helpers for
disposable output. Retain durable scalar reports outside the disposable
workspace, with source and input hashes. Preserve failure diagnostics and do
not delete caller-owned input recordings. Keep private audio and dense sample
arrays out of Git:

```sh
python -m dsp_lab check-no-audio --repo .
```

Historical acquisition records live in the [research archive](../research/README.md).
They retain their original revisions and are not instructions for the current
plugin. To improve the shared tools, follow DSP Lab's
[contributor guide](https://github.com/freqheads/dsp-lab/blob/8a2b8359943843c3a99485769f4d340724faedc1/docs/DEVELOPING.md),
run its affected tests and distribution build, then verify the actual consumer
before updating the pin. Never infer real host/device success from a test double.

Return to [development](DEVELOPMENT.md) or [all documentation](README.md).
