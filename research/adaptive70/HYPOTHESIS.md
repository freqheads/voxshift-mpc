# Harmonic distinctiveness hypothesis

This is a separately versioned, default-off source proposal on the maintained
adaptive tracker `6caeaece5e89748e851f4841f8a81d5ae9444ec901de90939d476cc74475be5e`.
It does not combine the unqualified adaptive69 boundary policy. No compilation,
capture, listening, CPU timing, private audio, device action or production edit
has occurred for adaptive70.

The baseline68 weak-110-Hz/strong-H4 witness at frame 1382 selects lag 100
(440.054 Hz), although lag 401 has a much smaller CMNDF center:

| Candidate | Integer center | Three-point fitted minimum |
| --- | --- | --- |
| Lag 100 | 0.0003044879623377932 | 0.00021408346220352546 |
| Lag 401 | 0.000016612517188908737 | negative; shared fit must refuse it |

Both pass the existing absolute `0.01` near-global allowance; the earliest wins.
The corresponding steady weak-F0 case has 52,696 selected frames beyond 35
cents, while the pure-H4/physical-440-Hz null has zero. The held-110/H4-dominance
case first moves from the correct 110-Hz selection to approximately 440 Hz at
frame 21,508 without a truth-note change. This is a current-curve distinction
problem, not evidence that a lower confidence threshold is needed.

## One bounded correction to test

`VOXSHIFT_RESEARCH_YIN_HARMONIC_DISTINCTIVENESS` defaults to `0` and accepts only
`0` or `1`. OFF retains the original selector literally. ON runs a second
bounded scan only after the original selector has chosen an eligible trough.

1. Obtain the short winner's fitted minimum with the existing DSP Lab
   `experimental::refineParabolicMinimum3Point(a,b,c,-.5,.5)`. Require a
   successful finite, strictly positive fit whose fitted period exactly equals
   the original selected period. A refused, negative, zero, nonfinite or
   physically clipped fit leaves the original result unchanged.
2. Consider only later integer troughs that already pass the original finite,
   near-global and integer-confidence rules. A candidate's original refined
   period must be within the existing 35-cent stability tolerance of an integer
   multiple 2 through 8 of the original short period.
3. Replace the short winner only when its valid fitted residual is strictly
   greater than **four times the later candidate's nonnegative raw center**.
   Keep the earliest qualifying later candidate, the original confidence
   expression `clamp(1-b,0,1)`, and the original subsequent stability/admission.

The factor **4** is one prospective engineering choice (a fourfold score
reduction), not a probability, derived safety bound or proven threshold. Do not
tune it after captures. The later raw center is used conservatively; a refused
negative later fit is never converted into an optimistic zero. On the one
retained weak witness, the proposed inequality is
`0.0002140834622 > 4 * 0.00001661251719`. This arithmetic witness is not a
replayed case or proof that the pure-440 null passes.

The shared helper already exists in the baseline's immutable runtime58 header
inventory (`dsp_lab/runtime_parabolic_minimum.hpp`). It owns generic fitting,
numeric guards and refusal semantics. The added VoxShift function owns only
the harmonic-family/relative-score policy and retains the old period arithmetic.
No new shared mechanism, input history, raw detector, estimate cadence, filter,
spectral transform, queue or renewable previous-frequency anchor is introduced.
The raw YIN result, full normalized curve, global minimum and count of original
eligible troughs retain their meanings. The chosen lag and downstream
confirmation, source model and PCM can change and need separate observation.

## Why this differs from retained failures

Refined-ranking47 retains the absolute `0.01` score gap. It fixes certain rich
harmonic grid effects, but its weak-fundamental model still selects the strong
overtone. This hypothesis adds a relative comparison only within an existing
eligible integer-multiple family. It does not establish that all earlier
refined-ranking regressions or natural-vocal pulsing are resolved.

Confidence-release85 is rejected: the retained global matrix added zero correct,
2,175 wrong and 244 silent-source confirmations. No lower entry/release gate or
old-frequency retention is used here. Period-shape54 also retains invalid new
routes on weak-F0 controls (199/100 frames for weak220 at its two phases, and
62/262 for weak80). This proposal adds no independent correlation admission and
does not bypass legacy confirmation.

Existing model spectra and C1 observations describe a model already captured
using a selected period. At a 440-Hz model they cannot independently observe a
110-Hz subharmonic. Feeding that model back as F0 proof would be circular.
The tracker currently exposes no independent subharmonic spectral observation;
none is invented by this source proposal.

## Required future controls and stop conditions

Root review of exact source and prospective recipe hashes is required before
any execution. Use DSP Lab for source/build provenance, signals, host transport,
workspaces and metrics. Future controls must include:

- Exact original-to-omitted/OFF complete tracker/curve and PCM preservation,
  plus invalid-switch rejection, under production and disabled contraction.
- Pure 440/1,000-Hz nulls across declared phases/rates, weak110/H4,
  strong-F0/H4, missing-H2/H3, held-H4-dominance, true octave up/down changes,
  glides/vibrato, AM, noise/silence, reset/reacquisition and near-tied scores.
  Preserve all twenty baseline68 cases and all cold/body/tail outcomes.
- Boundary policy seams at factor-4 equality and either side, integer multiples
  2/8 and outside, 35-cent equality, negative/nonfinite/refused fits, exact-zero
  raw centers and physical clipping. These are arithmetic-policy checks, not F0
  truth or listening evidence.
- All new wrong/subharmonic selections, lost correct selections, unavailable
  pitch, false voicing, confirmation withdrawals and full-output differences.
  A pure-440-to-110 error, noise/silent admission or prolonged real octave change
  blocks promotion. Preserve failures; do not fit gain/time or discard cases.

Arbitrarily weak fundamentals cannot be robustly distinguished from an absent
fundamental under finite precision and noise. A diagnostic pair should reduce
the 110-Hz component of the same dominant-440 signal to zero, with fixed declared
noise, phases and Float32 transport. The absent component's physical truth is
440 Hz, not an unobserved 110 Hz. Also retain the true110-to-pure440 transition:
an old 110-Hz anchor must not survive simply because pure440 is periodic at
four times its shortest period. This candidate has no temporal anchor, but its
finite-window score can still fail that control.

The new scan adds work at each actual YIN publication; no callback-efficiency,
zero-miss, transformed-response, pulse repair or production-readiness benefit is
claimed. No new research attribution is made. The underlying YIN reference is
de Cheveigné and Kawahara (2002), DOI
[10.1121/1.1458024](https://doi.org/10.1121/1.1458024); the proposed relative
policy is local engineering, not attributed to that paper.

Retained evidence: `evidence/adaptive68/baseline-run01/{summary,result}.json`,
`research/blocked-pitch/dropout42/parabolic-ranking47/MATH_ASSESSMENT.md`,
`evidence/blocked-pitch/dropout42/confidence-tracker05-run01/README.md`, and
`evidence/blocked-pitch/dropout42/period-shape-tracker54-run01/`.
