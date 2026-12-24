# Source-only envelope interpolation counterfactual

Natural cubic interpolation of the measured source log envelope repairs the
remaining static formant-center failure in this bounded identification study.
It is a candidate mechanism, not an implemented renderer or production result.
The experiment does not process innovation, adapt a source model, exercise a
wrapper or measure latency, CPU, natural vocals or listening quality.

## Measured source and unchanged observations

The actual frozen source-origin R4 engine from Agent056 supplies one complex
source spectrum at frame 24,000 for each original steady 65, 110 and 220 Hz
fixture. All source samples, setup and Float bytes remain unchanged. A read-only
test accessor reproduces all three original neutral outputs, stems and sparse
observations exactly. The underlying engine and its captured cycle sizes are
unchanged; the common coefficient scale is 2,048 at every size.

Each counterfactual holds that one measured spectrum and renders only its
periodic target. It retains source phases and the captured source origin, with
a declared zero oscillator origin. The existing law is
`C′h = Ch / E(h) × E(hP/F)`. Source lines below the original −60 dB significance
floor remain excluded. No known generating envelope, target formant, fitted
gain, alignment, polarity or limiter enters envelope identification.

Three policies were declared and frozen before compilation, captures or
candidate interpolation:

- Existing linear interpolation between significant source log magnitudes.
- A quadratic through the nearest source knot and its two neighbors, with
  lower-knot tie breaking and centered coordinates.
- A natural cubic spline through the same log-magnitude knots.

All retain constant endpoint continuation outside source support. SciPy owns
the interpolation implementations; this study adds no plugin-local runtime
interpolation kernel. These policies interpolate the original source line
values; they do not average those values as the earlier broad-envelope profiles
did.
The significant spans happen to be contiguous here: harmonics 1–332, 1–196
and 1–98 respectively. This does not establish that an arbitrary voice has no
gaps in its significant harmonics. A shared uniform-grid implementation must
state how it handles those gaps and retain the same endpoint policy before
claiming equivalence to this counterfactual.

The 27 rows per policy use all nine Pitch/Formant combinations from −12, 0 and
+12 semitones. The original independent YIN and harmonic-peak observer operate
over frames `[19200,40800)`. Formant identification and the one-semitone gate
retain Agent056's source-only ideal calibration. The observer selects its own
output F0 and spectral peaks; it receives no expected output pitch or target
formant bands. One coarse-harmonic row remains unqualified.

| Held-spectrum policy | Qualified formant rows passing | F1 in the formerly failing row | Maximum raw periodic peak |
| --- | ---: | ---: | ---: |
| Linear | 25/26 | 1724.141 Hz, +1.294 st | 4.58205 FS |
| Local quadratic | 26/26 | 1588.306 Hz, −0.127 st | 4.59796 FS |
| Natural cubic | 26/26 | 1593.008 Hz, −0.076 st | 4.59804 FS |

That row is steady 220 Hz, Pitch −12 and Formant +12; its requested F1 is
1,600 Hz. All 27 held-signal pitch checks pass for each policy. Linear held
formant classifications agree with all 27 actual Agent056 static rows; selected
centers differ by at most 0.675 Hz. This supports the interpolation diagnosis
while preserving the distinction between a held periodic counterfactual and
the actual complete output.

## Continuity and remaining risks

The nearest-three quadratic is not a suitable immediate runtime choice. Its
stencil changes at source-knot midpoints, creating log-envelope value jumps up
to 2.449 dB in the 220 Hz source. A separate source-only continuity declaration
was written before examining those midpoint transitions. Linear and natural
cubic values agree across their corresponding Float64 neighbors within about
`6e-14` dB in these sources. This is a mathematical diagnostic, not listening
acceptance or a universal numerical bound.

Natural cubic interpolation overshoots the largest measured source envelope
knot by up to 1.120 dB in the declared dense queries. The independent observer
detects at most three prominent resonances below 8 kHz in these 81 rows; that
does not prove the absence of extra components elsewhere. Raw periodic peaks
still exceed unity. No normalization conceals them.

A production experiment should put the reusable natural-spline solve and
segment evaluation in DSP Lab, with caller-owned bounded storage and explicit
finite-input, allocation and failure contracts. VoxShift should retain knot
selection, source significance, endpoint policy and the target law. The next
gate is the actual renderer across the complete grid, amplitude modulation,
automation and transitions, followed by native, CPU/device, vocal and listening
qualification. This study cannot authorize changing the default.

## Reproduce and inspect

Use the noneditable DSP Lab efad environment and fresh output paths:

```sh
python comparison/rolling100_subbin_envelope.py \
  --candidate-freeze /absolute/056-r4-freeze/freeze.json \
  --candidate-report /absolute/056-r4-run/summary.json \
  --output /absolute/NEW-SUBBIN-STUDY
```

The freeze must contain its exact `source/` headers and original frozen probe.
The command requires engine `35b18341…`, source origins and R4 envelope,
published DSP Lab `efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`, unchanged
fixture hashes, and a stream report bound to that freeze. It rejects an existing
destination, edited archive/probe, incompatible setup or stream mismatch.
Compiler and capture failures stop execution. DSP Lab owns temporary audio
cleanup; no rendered audio survives the workspace.

The first run used SciPy's subsequently deprecated `lagrange` entry point and
retains its warning and original freeze. A new prospective run replaced only
that quadratic backend with `KroghInterpolator`; all 81 Float audio hashes,
selected centers and classifications remained identical. The final maintained
run additionally verifies every source/probe/report binding before creating
output. Its successful numerical path again reproduces all 81 hashes.

The compact [evidence](../evidence/rolling100/subbin-envelope057.json) retains
every row, source-snapshot identities, interpolation diagnostics, raw levels
and hashes. Full complex snapshots and per-bin observations remain in the
hash-bound local report.
Full frozen sources and reports are local at
`/private/tmp/voxshift-rolling100-057`. No live engine source, production default,
dependency pin or device installation changed.
