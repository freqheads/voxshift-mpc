# Agent075: Output contract preparation

No target captures or target audio reads were performed. The baseline remains
owned by the root driver. The helper is ready for a verified-baseline followup.

Own-source audit establishes Output = `10 ** (dB / 20)`, physical range −24 to
+12 dB. `VoxShift.cpp` maps dB to `Controls.gain`; `VoiceEngine.h` initializes
and smooths linear gain, then multiplies the dry/wet result after Drive. The
Bypass crossfade follows Output, so fully bypassed audio skips trim. Static
P100 Output captures use Bypass=0 and explicitly initialized controls. No source
change is proposed from this audit.

The adopted six values are −24, −12, −6, 0, +6, +12 dB. They correspond to ideal
amplitude multipliers about 0.06310, 0.25119, 0.50119, 1, 1.99526, 3.98107.
Output has no Little AlterBoy counterpart; this is a functional check.

`parameter100_output.py` interprets existing core RMS records and optionally
measures residual against the exact declared gain using shared DSP Lab RMS/dB
primitives. It has no file/host/process lifecycle. Only the pre-adopted 0.05 dB
RMS gain screen is used. No residual threshold, fitted alignment, best-fit gain
or listening/fidelity pass was added. Silence is inconclusive. Inversion and
one-sample delay examples demonstrate why RMS agreement is insufficient.

Nine analytic tests pass: all six gains; channel ownership and headroom; known
polarity and delay errors; wrong gain, clipping and channel swap; silence and
zero output; explicit windows; existing-record interpretation without mutation;
invalid controls/audio/bounds; and mismatched feature records. These are
analytic checks, not native, licensed-reference or hardware evidence.

API contract and example: `docs/PARAMETER100_OUTPUT_API.md`.
