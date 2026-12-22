# Second 100-agent formant investigation

No new model meets the predeclared replacement criteria. This round narrows some
average reference-fidelity gaps; it does not establish sonic identity. It studies actual native plugin binaries while leaving the
released DSP default and installed MPC plugin unchanged. B088 is the previous
research incumbent, not the installed/released default.

## Models and development selection

The new opt-in grid varies grain phase factor (seven values), window half-width
scale (three), gain-density exponent (two), and pre/post placement of the fixed
quadratic wet-color model (two): 84 declared configurations. It preserves the
previous triangle taper, cubic interpolation and peak epochs. Both prior model
anchors reproduce their source bytes; C059 reproduces all 42 B088 measurements
and candidate audio hashes exactly. The causal guard was extended for changed
phase/support; 64,764 excursion checks and five native header checks pass.

All previous inputs/results, including the prior reserved set, became development
data. Every candidate completed 42 cases: four vocal and two diagnostic inputs,
seven formants, 48 kHz/block128. The primary score uses only the 24 shifted vocal
cases, equally weighted; neutral and diagnostics cannot improve that score.
The mixed dB score averages changes in residual RMS dBFS and spectral magnitude
RMSE dB relative to B088. It is descriptive, not a perceptual distance.

Twelve non-anchor candidates improve that development mean. Independent selection
and a separate 1,512-render complex harmonic/phase board chose three finalists:

| Frozen model | Phase / support / gain exponent | Selection | Primary change vs B088 | Worst shifted component regression |
| --- | --- | --- | ---: | ---: |
| C069 | 1.25 / 1 / 0, pre-color | Lowest vocal mean | −0.229177 dB | +3.747767 dB |
| C057 | 1 / 1 / 0, pre-color | Smallest worst regression among improvers | −0.155826 dB | +1.239239 dB |
| C053 | 1 / 0.75 / 0, pre-color | Additional harmonic/phase finalist | −0.087751 dB | +2.038833 dB |

The worst column covers both metrics across all 36 shifted development cases,
including diagnostics. All 84 outcomes, absolute metrics, deltas, controls and
source/binary/provenance hashes are retained under `evidence/formant-200/`.
No failed or unchanged result was removed from the declared grid. One adapter
bootstrap failure occurred before hosting and was corrected before the adapter
freeze; every grid worker completed its first attempt. C059's worker independently
audited the already complete anchor instead of rerendering it.

## Exact-finalist functional findings

Every functional audit covers all three exact selected binaries, plus B088 and
the released original where relevant. Neutral audio, inactive-grain branches,
ABI/control order, presets and edited/legacy state restore checks pass. At 48 kHz,
block32/128/512 and variable blocks produce identical tested outputs and fresh
repeats agree. Source/binary hashes remain unchanged. Selected/B088 reported
latency is 2,417 samples, wet impulse peak 2,419, and dry/bypass delay 2,417;
original latency is 2,048. 44.1/96 kHz observations remain unqualified.

Finite-control renders are finite. Direct invalid-control tests reproduce the
inherited NaN Output/Drive/Mix nonfinite-audio defect in the selected models,
B088 and original. Strict invalid-control safety does not pass. This round does
not alter frozen models to conceal that defect.

After Formant −3→0, the measured delayed step is 0.123011 for C069, 0.100668 for
C057 and 0.096040 for C053, versus 0.095357 for B088. Those are absolute sample
steps in the declared synthetic test, not audibility thresholds. Startup/silence
residues, nonlinear scaling and polarity asymmetry remain. C053's bounded-level
probe showed higher whole-record DC than B088. Matched startup subtraction gives
zero silent-channel leakage; shared tracker cross-channel influence remains.
None of these gates establishes reference automation or natural-stereo equivalence.

Desktop adapter-inclusive CPU observations are modestly higher than B088 under
the recorded background load. They do not measure MPC real-time performance or
establish a supported resource budget. No hardware deployment occurred.

## Reproduction and APIs

Use [FORMANT200_API.md](FORMANT200_API.md) for generation, one-candidate development
runs and the frozen validation API/schema. Install the exact
`requirements-dsp-lab.txt` pin into the executing interpreter. DSP Lab supplies
shared hosting, archive validation, metrics, hashes and blind listening; model
equations, controls, fixture policy and acceptance criteria remain local.
All 30 plugin tests pass with actual native model builds. Skin tests have four
passes/four skips because prior builds/generated assets are unavailable in this
isolated research checkout. No skin code changed.

Large audio, generated binaries and the vendor plugin remain local. Historical
archives are required for exact development reruns and are not distributed in
Git. Frozen validation inputs must not be reused for later tuning while retaining
a fresh-validation claim. A new model iteration requires new identities and new
reserved material.

## Frozen reserved validation: no replacement qualifies

Six unused dry-vocal stems and two new seeded diagnostics were reserved before
optimization. They use six different unused source families but one library;
independent singer diversity is unverified. Three exact source/binary identities,
the validation code and the assessment policy were sealed before private access.
One licensed reference/original campaign and B088 archive reuse supplied both
comparators; all three finalists then completed 56 cases each once. There were no
validation failures, successful-case reruns, tuning, replacements or reselection.

Primary values below use only the 36 natural nonzero cases, equal voice/formant
weight, with each processor's one neutral impulse offset fixed across its cases.
Raw metrics, both components, neutral, synthetic, direction and per-voice groups
remain separate in the full reports.

| Frozen model | Mean waveform / spectral change vs B088 | Mixed change vs B088 | Mixed change vs original | Worst natural change vs B088 / original |
| --- | ---: | ---: | ---: | ---: |
| C069 | −0.074781 / −0.277341 dB | −0.176061 dB | −2.708595 dB | +4.652352 / +5.459208 dB |
| C057 | −0.094445 / −0.238013 dB | −0.166229 dB | −2.698763 dB | +1.344631 / +3.234431 dB |
| C053 | −0.321014 / +0.324114 dB | +0.001550 dB | −2.530985 dB | +2.946716 / +2.910413 dB |

No finalist meets the predeclared requirement: both primary component means must
improve against BOTH comparators, with no natural shifted component regression
above +1.0 dB against either. C069/C057 improve both average components but fail
the case bound; C053 also worsens average spectral error versus B088. No threshold
was relaxed. B088 remains the research incumbent; the released original remains
the production default. These are engineering assessment results, not universal
perceptual thresholds or a listening verdict.

Independent audits reconstructed both primary comparator scores from absolute
rows and verified all 280 main case controls/hashes/formats/finiteness/lengths.
Validation-harness ID/readback binding, sealed-input linkage, existing-directory
ownership and failure reporting issues were fixed and tested BEFORE the seal or
new private access. The validation source stayed unchanged through capture.

A provenance limit remains explicit: comparator executable hashes were sealed,
and the B088 source artifacts plus historical original identity were verified
and linked before capture. The original comparator's exact build-source snapshot
is unavailable. Historical metadata is not retroactive sealing or proof of that
source-to-binary relationship; the strict all-comparator frozen-source-artifact
requirement was not fully met. This limits reproducibility claims independently
of the failed fidelity criteria. Frozen candidate sources and binaries are intact.

Four local blind ABX sessions contain 48 counterbalanced trials each: the same
six natural stems at Formant −6/+6, for each finalist and a B088 baseline session.
All 576 opaque audio copies match their source hashes. Private keys are outside
the public sessions. No listener responses exist, and no powered equivalence or
acceptance result follows from session preparation. These compare full raw
processors, including startup, level and phase/timing behavior.

The independent final recommendation is research only. Average progress does
not erase outliers, dynamic-control steps, DC/silence behavior, inherited NaN
handling, unsupported-rate uncertainty or missing MPC real-time qualification.
