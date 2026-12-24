# Common renderer native callback hardening

Worker100 tested the canonical common-tracker processor with published DSP Lab
`9f0ef1e3e25f8ff4f285fbb8b0792a1737a77644` (`1.2.0.dev14`). The actual
processor source and SDK `AEffect` factory/dispatch were compiled into a private
test executable. This fills callback allocation and variable-block gaps; it
does not claim allocation interposition in an exported plugin library.

Production compiler settings and `-ffp-contract=off` each passed sixteen rows:
44.1, 48, 96 and 192 kHz crossed with actual callbacks of 1, 37, 128 and 511
frames. Prepared capacity was 511 frames. Each policy processed 112,118 SDK
callbacks and 517,088 generated frames without nonfinite output.

| Check | Result per compiler policy |
| --- | --- |
| C++ `new` / `delete` calls in measured scopes | 0 / 0 |
| Ordinary and aligned hook positive controls | Both detected |
| Stable parameter IDs / factory programs | 13 / 7 |
| Link accepted Float / visible-state round trip | Exact in all rows |
| Neutral / dry / bypass zero-offset maximum error | 0 / 0 / 0 |
| Fresh meter notifications per channel over 80 ms resume | At least 3 |

Allocation scopes cover the first cold callback, subsequent voiced and
automated callbacks, quiescent resets, and sampled interactive setters/program
changes. Both in-place and separate input/output buffers are exercised. State
serialization and restoration occur outside allocation scopes, as quiescent
host operations. Neutral and dry expectations use the accepted Output control
mapping; bypass is compared directly with the raw input. No gain, alignment,
normalization or phase fitting is used.

The hooks reuse the existing lifecycle-probe mechanism, including sized and
aligned overloads, with explicit ordinary/aligned positive controls and
non-inlined allocation boundaries. They count C++ allocation functions, not
the C allocator or unknown library/OS allocation.

## Retained meter-test correction

The first prospective probe stopped at its first 44.1 kHz, one-frame row. Its
new requirement that both wet meters must exceed their residual level after
only 80 ms of resumed input was incorrect. The wrapper publishes about 30 times
per second and has a 250 ms release envelope; a previous wet peak can remain
above the current signal.

A scoped repeat of only that row measured left/right levels of
`0.669193 / 0.617417` during voice, `0.630973 / 0.599609` after silence, and
`0.641121 / 0.589353` after resume. The original direction observations remain
in the corrected results: nine of sixteen rows per policy do not satisfy the
unrequired monotonic-rise assumption. The required contract instead verifies
fresh native meter notifications, finite bounded values, and agreement with
the accepted SDK parameter readback. It does not repeat the separate
[VST3 adapter's three-second meter test](ROLLING100_VST3_COMMON091.md).

An initial diagnostic-only print also accessed the plugin after its close call
and crashed. That probe defect, its corrected scoped repeat, and the original
failed assertion are retained. No product source or acceptance threshold for
audio, allocation, state or direct-path alignment was changed.

## ARM32 build and limits

The unchanged SDK Zig 0.13 recipe also compiled the canonical common renderer
as an ARM EABI5, 32-bit ELF shared library targeting `cortex_a17`. The binary
was not executed; the known MPC environment has no qualified ARM32 loader.
ARM64 device callbacks are a separate coordinator study.

All frozen product and shared headers remained unchanged. This study used
generated harmonic input and wrote no audio files. It provides no callback CPU,
physical monitoring latency, transformed-response, listening, hardware-install
or production-default acceptance.

[Scalar evidence](../evidence/rolling100/native-hardening100.json) retains all
rows and bindings. Full local source, binaries and failed attempts remain under
`/private/tmp/voxshift-rolling100-100`; the corrected frozen cohort is
`study002`.
