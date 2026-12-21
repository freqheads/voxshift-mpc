# P100 pitch-family evidence

The complete baseline supports input-pitch preservation across all 18 isolated
Formant H125/H250 settings in both processors, including Formant +12. The
separate C006-r2 observer outputs exhibit a different result: Pitch -12 retains
the input family, and Formant +12 doubles it on both synthetic inputs. These
are different implementations and must not be pooled.

The policy in [the helper](../../comparison/parameter100_pitch_family.py)
retains every existing YIN candidate. DSP Lab harmonic projections supply raw
odd/even energy and prominent harmonic-index gcd; existing retained spectral
peaks supply frequency-grid residuals. An intended-frequency projection is a
separate witness and never influences family selection. Missing/subfloor
fundamentals, multiple primitive grids, off-grid energy and sparse evidence stay
unresolved. [The API](../../docs/PARAMETER100_PITCH_FAMILY_API.md) records every
prospective floor, threshold and limitation. Eleven generated mathematical
calibration tests pass; no policy was adjusted after reading actual audio.

The baseline analysis covers all nine Pitch and Formant values at H125/H250:
36 logical rows and 68 unique retained outputs, with 136 output/measurement
hashes independently rechecked. Source windows are [36000, 96000] with one
independently measured neutral delay added per processor: native 2048 frames,
reference 2419 frames. The complete parent report SHA256 is
`b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3`.

Native resolves 32/36 rows; reference resolves 36/36. Every resolved native
fundamental is within 0.100 cents of intended frequency. The largest resolved
native/reference difference is 2.463 cents. All 18 Formant rows resolve with
native deviation below 0.024 cents from the input frequency. These descriptive
stationary pitch observations do not establish spectral/formant fidelity.

Four native Pitch rows remain unresolved, without substituting intended pitch:

| Row | Evidence | Interpretation |
| --- | --- | --- |
| H250, Pitch -12 | 125 Hz primitive grid; H1 below adopted floors | Missing/subfloor fundamental |
| H250, Pitch -9 | 148.651 Hz primitive grid; H1 below floors | Missing/subfloor fundamental |
| H125, Pitch -6 | 88.388 Hz primitive grid; H1 below floors | Missing/subfloor fundamental |
| H125, Pitch +12 | 250 Hz present-H1 grid and 125 Hz missing-H1 grid; lower-grid odd/even energy -38.56 dB | Multiple supported primitive families |

The first three have strong odd-family energy on the intended grid. Their
unresolved status is not evidence of an octave error. The fourth exposes weak
subharmonic structure that first YIN alone would hide. Every candidate and
frequency-grid residual remains in
[the baseline scalar evidence](agent012-baseline-pitch-family.json).

The secondary diagnostic reads four existing, authorized C006-r2 query outputs
only after checking their pair, feature and output hashes. Their fixed observer
window uses its declared 2048-frame constant delay, separately from baseline
neutral impulse calibration. Query/export-off equality was already established
by the complete agent016 study; no plugin was hosted again.

| C006-r2 setting | Intended Hz | Supported observed Hz | Intended-grid index gcd | Strongest odd harmonic relative to strongest intended-grid harmonic |
| --- | ---: | ---: | ---: | ---: |
| H125, Pitch -12, Formant 0 | 62.5 | 125.0004 | 2 | -106.32 dB |
| H250, Pitch -12, Formant 0 | 125 | 250.0035 | 2 | -112.10 dB |
| H125, Pitch 0, Formant +12 | 125 | 250.0092 | 2 | -97.63 dB |
| H250, Pitch 0, Formant +12 | 250 | 500.0741 | 2 | -99.53 dB |

All four support the higher primitive family with prominent H1. Intended grids
match the retained peaks only as nonprimitive submultiple grids, with no
qualified odd harmonics. This supports the reported C006-r2 functional
regressions using family evidence rather than strongest-partial/first-YIN
selection. [Secondary scalar evidence](agent012-c006-secondary-pitch-family.json)
retains all alternatives; it contains no reference scoring or listening claim.

The final baseline production pass and secondary diagnostic guarded helper,
analysis, core-feature and protocol source hashes before and after. A prior
baseline analysis was repeated only after adding invalid scalar-input rejection
to the helper; valid stereo math and all prospective policy values stayed
unchanged. There were zero new plugin loads, renders, binary reads, installations
or DSP edits in this task. No private recording identities or hashes are exported.

Final helper SHA256:
`fc12136ff1ce0c5e7dbeb3e623b669e3c7060b9dab3c2594678217c1b6ba5f1d`.
