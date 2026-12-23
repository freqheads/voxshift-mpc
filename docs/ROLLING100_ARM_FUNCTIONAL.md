# Rolling renderer ARM functional study

The frozen natural-envelope candidate executes successfully on the MPC's ARM64
CPU at the usual audio rates. A retained 8 kHz source-tracking failure prevents
claiming that the entire declared cohort passes. This study does not install a
plugin, exercise the MPC audio host, measure CPU performance or establish
physical monitoring latency.

## Exact candidate and hardware

The study freezes Agent063's engine source
`39a30e2285d9ccdb1139c0a2e1738f6843b549a0cecd024c3895222e5a91f5a9`
with published noneditable DSP Lab
`c9708385e89e8054c9dfe0c6010d3214826f5036` (`1.2.0.dev12`). Settings use source
origins, the natural log-envelope profile, stable-YIN conflict preference,
adaptive cycle sizes, 1 ms capture attempts and 350 µs model-gain smoothing.
The complete copied setup is checked inside the executing program.

Zig 0.13.0 builds ARM32 `arm-linux-gnueabihf.2.31`/Cortex-A17 and ARM64
`aarch64-linux-gnu.2.31`/Cortex-A55 executables using the SDK's release arithmetic
and explicit `-O2`. These are standalone engine programs, not plugin libraries.
The actual MPC runs ARM64 AZ04 5.0.18 and kernel
`6.18.65-imb-2026-11-23-rt9`, with four Cortex-A55 and four Cortex-A76 cores.
Its existing ARM32 loader is absent, so ARM32 is **cross-built only**.

The existing SDK SSH transport requires the user's existing host key in this
adapter. Only the two ARM64 executables enter an owned temporary directory.
They generate their synthetic input on the device and return the resulting
arrays over SSH. They use `nice 19`; no affinity, governor, service, audio-device
or app setting changes. The binaries and empty temporary directory are removed
after the completed captures. No recordings or rendered vocals are transferred.

## Results and limits

| Check | Mac and actual MPC ARM64 result |
| --- | --- |
| Static pitch/formant grid | All nine settings at source 65, 110 and 220 Hz; 27 captures |
| Independent output pitch | All 30 calibrated checks pass, including Robot, Quantize and linked controls |
| Identifiable formant centers | 26 pass; one ideal-calibrated case is inconclusive; no failures |
| Engine-reported output queue | Zero in every capture; separate from transformed response and physical latency |
| Neutral, Mix 0, Bypass, reset, anti-phase and one-sided controls | All declared checks pass |
| Ordinary model/history/filter failure counters | Zero in all 40 signal captures |
| Source tracking at 44.1/48/96/192 kHz | Declared checks pass |
| Source tracking at 8 kHz | Fails: a true 220 Hz source is tracked at about 73.3594 Hz for all 2,400 inspected warm samples |
| Frozen integration mechanisms | All 80 capture/size/stereo/fault/reset cases pass; exercised allocation hooks report zero allocations/deallocations in the instrumented capture, target and reset paths |

Outside 48 kHz, the signal cohort contains one 220 Hz/Pitch +12/Formant −12
case per rate. The separate 80-case mechanism probe uses controlled source
pitch and does not qualify tracking throughout its rate/setting matrix. The
control checks operate on the C++ engine, not the MPC's buttons or editor.

The 8 kHz failure appears on both Mac and MPC. The original failure and nonzero
probe return code remain recorded. A separate post-run observation of the same
retained signal finds the manual +12 output around 440.954 Hz, within 25 cents
of 440 Hz. Thus the incorrect internal subharmonic does not alone demonstrate
an octave error in that manual output. It still prevents qualifying source-note
tracking and note-dependent behavior at that rate. No rate or threshold was
removed to make the result pass.

Every generated input stream is byte-identical between Mac and MPC. Thirty-nine
of the 40 complete input/output streams also match exactly. The remaining
110 Hz/Pitch −12/Formant +12 stream differs in one output float by
`5.820766091346741e-11`. This is an observed cohort comparison, not a general
cross-platform identity claim. No gain, delay, phase or polarity was fitted.

Raw output levels, startup, fades and tails remain in the results; the maximum
peak is 4.59784 FS. No limiter or normalization conceals peaks. Twenty-one provenance, reporting and negative
binding checks pass, while the overall source-tracking failure remains failed.
Static synthetic success does not qualify changing-note tracking, vocals,
listening, whole-callback allocation freedom or a universal sub-5 ms response.

## Reproduce or integrate the harness

Use fresh directories and the immutable pinned interpreter. The frozen source
and canonical settings must be supplied explicitly:

```sh
python comparison/rolling100_arm_functional.py prepare \
  --source /absolute/frozen063/source \
  --policy tests/fixtures/rolling100-natural-grid-policy.json \
  --contract-probe /absolute/frozen063/rolling100_063_natural_capture_probe.cpp \
  --output /private/tmp/NEW-ARM-FREEZE
python comparison/rolling100_arm_functional.py build \
  --freeze /private/tmp/NEW-ARM-FREEZE/freeze.json \
  --zig /absolute/python-with-ziglang-0.13.0 \
  --output /private/tmp/NEW-ARM-BUILD
python comparison/rolling100_arm_functional.py mac \
  --build /private/tmp/NEW-ARM-BUILD/build.json \
  --output /private/tmp/NEW-ARM-MAC
python comparison/rolling100_arm_functional.py device \
  --build /private/tmp/NEW-ARM-BUILD/build.json \
  --host 192.168.1.20 --output /private/tmp/NEW-ARM-MPC
```

`prepare` archives exact source, SDK helpers, imported comparison adapters,
probe generation and policy before compilation or captures. The settings code
uses the native adapter's strict whitelist. `build` checks all frozen hashes
and records every compiler command and binary digest. `mac` and `device` retain
all raw synthetic streams and per-case outcomes. Their successful CLI completion
means the cohort completed; inspect the JSON status and individual gates before
using the result as a qualification check.

The standalone signal executable accepts rate in 8,000–192,000 Hz, source pitch
in 65–1,000 Hz, finite Pitch/Formant within ±12 semitones, a positive caller
partition size and an in-place flag. It emits interleaved little-endian float32
rows `inputL,inputR,outputL,outputR` and a detached JSON diagnostic on stderr.
All startup and tail frames remain present. This is a versioned research
transport, not an installed-plugin ABI.

The device command is restricted to this explicitly authorized MPC address. It
rejects changed binary/source bindings before transfer. Another target requires
a new authorized, prospectively declared study. The existing SDK handles SSH;
DSP Lab owns package discovery, provenance, pitch and spectral measurements.
VoxShift owns fixture composition, control semantics and acceptance policy.

Compact evidence is [arm-functional064.json](../evidence/rolling100/arm-functional064.json).
Exact local sources, binaries, captures, tool inventory, failed 8 kHz rows and
verification records are under `/private/tmp/voxshift-rolling100-064`. The
installed plugin and production default are unchanged.
