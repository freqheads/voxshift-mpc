# P100 Link: retained static states and actual features

The frozen baseline realizes every requested Link state and exhibits the intended
stationary linked envelope direction. This establishes the control law in the
tested static contexts; substantial spectral and level gaps remain against the
reference. No DSP change is warranted from setter-order suspicion alone.

The source-only [independent audit](agent064-link-semantics.md) confirms
`P=2^(Pitch/12)` and `F=2^((Formant+Link*Pitch)/12)` in the frozen native engine.
Native stored Pitch, Formant and Link controls do not mutate one another. The
current source's separate Robot target correction does not change Link. These
measurements describe the original frozen baseline build, not new C043 captures.

The complete baseline report SHA256 is
`b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3`.
This audit independently rechecked 280 retained artifact hashes for 28 logical
Link rows: all six -7/0/+7 × off/on states on H125/H250, plus sixteen anonymous
development rows at ±7. Every final native and reference readback matches the
requested state. The largest native numeric round-trip error is 0.000000716
physical units; reference final values match exactly. Both host traces use:

`Link=0 → Mode → Pitch → Formant → Drive → Mix → Output → Bypass → Link=requested → read_all`.

Thus reference Pitch was set while unlinked, Formant was explicitly restored to
zero, and the requested Link state was applied last. The final reference
readback remains Pitch=±7, Formant=0, Link=off/on. These retained records establish
the available final state; they do not characterize linked knob gestures or
reveal reference setter internals. Output has no reference counterpart and is
omitted by the reference host as declared.

The existing calibrated shape descriptor gives the following fitted envelope
shifts in semitones. Its common level offset is explicitly profiled; captured
audio, absolute levels and raw bands remain unchanged.

| Pitch | Link | Expected shift | Native H125 | Native H250 | Reference H125 | Reference H250 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -7 | 0 | 0 | 0.00 | -0.85 | 0.25 | 0.10 |
| -7 | 1 | -7 | -6.85 | -6.50 | -6.65 | -6.85 |
| 0 | 0 | 0 | 0.00 | 0.00 | 0.20 | 0.10 |
| 0 | 1 | 0 | 0.00 | 0.00 | 0.20 | 0.10 |
| +7 | 0 | 0 | -0.45 | -0.60 | 0.25 | 0.15 |
| +7 | 1 | +7 | 7.30 | 6.95 | 6.95 | 6.95 |

The native expected-shift residual spans -0.85…+0.50 st, versus -0.05…+0.35 st
for the reference. Model fit RMS spans 0.002…8.783 dB native and 1.603…7.970 dB
reference, so these minima are descriptive and are not physical-shift pass flags.
For example H250/-7 changes its native fitted shift by -5.65 st when Link is
enabled; the poor off/on analytic-envelope fits remain visible rather than being
used to infer a different Link formula. No alternative semantic law is selected
by whichever metric is lowest.

The existing generated-calibrated pitch-family helper resolves 10/12 native and
12/12 reference synthetic rows. Resolved native frequencies are within 0.104
cents of intended `input_f0 * 2^(Pitch/12)`; resolved reference frequencies are
within 1.439 cents. Two native cases remain unresolved:

- H250/Pitch -7/Link off has a supported 166.8538 Hz primitive grid with a
  subfloor/weak H1. Odd-family energy is present; this is not an octave-error claim.
- H125/Pitch +7/Link off supports a present-H1 187.2924 Hz family and a
  missing-H1 62.4293 Hz primitive family. Both survive the declared policy.

Link on/off leaves resolved native pitch nearly unchanged (largest supported
pair difference 0.011 cents); unresolved pairs stay unresolved. Reference
on/off resolved differences reach 1.177 cents. All YIN alternatives, harmonic
grids, raw harmonic projections, retained-peak residuals and separate intended
grid witnesses are preserved in the [JSON evidence](agent059-link-order.json).
The intended grid never selects an observed family.

Stationary native/reference gaps remain material. Across the twelve synthetic
rows, fixed-neutral-time absolute band RMS error spans 2.980…11.154 dB, shape-only
RMS error 2.055…7.801 dB, and native-minus-reference window RMS level -9.714…+2.787
dB. Anonymous development rows span 2.124…10.501 dB shape error and
-11.916…-0.159 dB level difference. Quiet D002 remains included. These individual
raw levels and band errors are retained; there is no pooled sonic-success score.

Both H125 and H250 neutral Link on/off WAVs are byte-identical within each
processor. All nonzero-Pitch Link pairs differ. Each pair verifies the same
input identity; repeated logical aliases, including neutral and the shared +7
unlinked anchor, are reported rather than counted as independent replication.
The observation windows use the baseline's independently measured neutral
delays: native 2048 frames, reference 2419; reference's reported latency 2417 is
kept separate.

Reproduction:
`/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent059_link_order.py`.
The script reuses the existing shape, pitch-family and feature helpers, verifies
source/policy hashes before and after, recomputes shape fits and comparisons, and
reads only 24 retained synthetic outputs for pitch-family projections. No new
hosts, renders, binary inspection, natural-input reads, private manifests,
installations, commits, runtime changes or DSP edits occurred. No listening or
sonic-identity verdict is claimed.
