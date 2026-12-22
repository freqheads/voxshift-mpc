# Measured VoxShift signal behavior

The actual installed VoxShift shows the requested isolated Pitch behavior and
near-target Formant envelope movement on the measured synthetic signals.
Changing Formant preserves their fundamental frequency; changing Pitch follows
the requested frequency ratio. These observations come from the installed
plugin's output, without a reference-plugin comparison. Combined-control
deviations, estimator ambiguity and output-level increases remain below.

The measured artifact is **VoxShift 0.2.0 macOS-arm64 VST2**, matching its
installation receipt (binary SHA-256 `576b10d88e23bd293957e17f5d7e194fc1bc8bbd1c4b5a151ae8ef62d8bb4bcb`).
It is the installed production/STFT plugin. The F500 TD-PSOLA finalists are
separate, uninstalled research binaries. This campaign changed no plugin or
installation.

## Formant movement with pitch held constant

The requested mapping is `F=2^(Formant/12)`: -12/0/+12 means an envelope
frequency scale of 0.5×/1×/2×. This changes the broad distribution of harmonic
amplitudes, while retaining harmonic spacing when Pitch is zero.

All 15 Pitch0 rows—125/250/500 Hz inputs and five Formant settings—retain their
input fundamental within 0.094 cents according to the full-range estimator.
At 125/250 Hz the measured envelope descriptor follows the requested movement:

| Formant, semitones | Intended frequency scale | Estimated shift at input 125 Hz | Estimated shift at input 250 Hz |
| ---: | ---: | ---: | ---: |
| -12 | 0.5× | -11.98 st | -11.83 st |
| -6 | 0.7071× | -5.90 st | -5.68 st |
| 0 | 1× | 0.00 st | 0.00 st |
| +6 | 1.4142× | +6.09 st | +6.12 st |
| +12 | 2× | +11.98 st | +11.78 st |

The 125 Hz/+12 estimate's inherited confidence flag is false because its
near-optimal range is 1.14 semitones wide. Its estimate and raw spectrum remain
visible. The original envelope gate does not estimate the 500 Hz input rows;
their wider harmonic spacing limits envelope resolution.

![Actual installed and experimental VoxShift output spectra with Formant -12/0/+12 and Pitch0](../../evidence/signal-behavior/signal-spectra.png)

The upper panels show installed output; the lower panels show the previously
selected experimental T045. At Formant -12 the main envelope features move
toward half their input frequencies; at +12 they move toward double. The plotted
levels are raw; no output normalization was applied. Dots are Hann-windowed
amplitudes projected onto a declared
125 Hz harmonic grid, not independently detected fundamentals. Dashed lines
mark expected feature frequencies, not measured peak locations. The figure
illustrates envelope movement; separate pitch/periodicity analysis supplies
the frequency evidence. [Full scalar data](../../evidence/signal-behavior/spectrum-data.json)
and [SVG](../../evidence/signal-behavior/signal-spectra.svg) accompany it.

## Pitch movement with Formant held constant

Pitch requests `P=2^(Pitch/12)` and output excitation frequency `P*f0`, with
unchanged duration. With Formant0, all 15 selected estimates across the three
input frequencies follow the requested ratio within 0.365 cents. For input 125 Hz:

| Pitch, semitones | Expected frequency, Hz | Measured selected frequency, Hz |
| ---: | ---: | ---: |
| -12 | 62.500000 | 62.500052 |
| -6 | 88.388348 | 88.388647 |
| 0 | 125.000000 | 125.000417 |
| +6 | 176.776695 | 176.776430 |
| +12 | 250.000000 | 250.003375 |

This establishes the measured pitch behavior in those isolated tests. Complete
envelope preservation across Pitch settings requires separate evidence; the
pitch-frequency result alone does not establish it.

## Combined controls and measurement limits

The complete installed matrix contains 75 settings: three input frequencies
times five Pitch values times five Formant values. The unchanged first-minimum
YIN flag passes 74/75. At input 250 Hz/Pitch+12/Formant-12 it selects 1501.955 Hz
against an expected 500 Hz, while retaining a 500.026 Hz alternative with
periodicity confidence 0.999784. Selecting a different harmonic does not by
itself establish a physical pitch error; the complete spectral/periodicity
evidence and all alternatives must be considered.

The independent [six-case spectral supplement](../../evidence/signal-behavior/agent093-installed-signal-content-supplement.json)
finds the strongest actual partial at 1500 Hz (-28.75 dBFS) in that row, with a
measurable 500 Hz partial (-42.31 dBFS). Autocorrelation is 0.999784 at the
96-sample/500 Hz period and 0.855731 at the 32-sample/1500 Hz period. These
observations support a 500 Hz harmonic family with a dominant third harmonic;
the first selected estimate alone does not establish a 1502 Hz fundamental.
They do not supply a perceived-pitch verdict or change the recorded 74/75 flag.
The [installed interpretation](../../evidence/signal-behavior/agent093-installed-signal-interpretation.json)
also preserves the primary envelope estimate as inconclusive: its first
1501.95 Hz candidate supplied only five harmonics to that descriptor.

The inherited envelope confidence flag passes 21/50 and its combined
confidence/displacement flag passes 19/50. Two confidence-passing combined
cases also differ from the requested shift by more than one semitone:
input 250 Hz/Pitch+12 gives -4.97 st at Formant-6 and +7.59 st at Formant+6,
errors of +1.03/+1.59 st. Every other failed or ambiguous row remains in the
[installed scalar report](../../evidence/signal-behavior/installed-summary.json).
These observations limit a claim of complete control independence.

The descriptor itself needs calibration. Feeding its unchanged function exact
analytic envelopes at the requested shifts gives an exact best estimate in
75/75 ideal cases, yet confidence passes only 56/75. In the original 125/250 Hz
50-row scope, **nine ideal rows fail confidence despite the exact known shift**.
Their near-optimal ranges are too wide under the original fixed criterion.
Ten additional 500 Hz rows fail its minimum harmonic count. The amplitude floor
is inactive in every ideal case.

This [pure scalar calibration](../../evidence/signal-behavior/DESCRIPTOR_CALIBRATION.md)
demonstrates that failed confidence can mean insufficient discrimination by
the descriptor. It does not turn an observed native flag into a pass or explain
every native discrepancy. A strongest spectral partial, the underlying
fundamental, the envelope's broad peaks and perceived pitch are separate
observations. Sparse harmonics, fixed coloration and finite-window resolution
limit what any one curve establishes. All earlier F500 criteria and recorded
outcomes remain unchanged.

## Separate observations of the experimental engines

The [analysis of 225 retained research outputs](../../evidence/signal-behavior/agent093-signal-behavior-interpretation.md)
finds requested Pitch-only frequency ratios across all 45 such rows, with a
maximum selected-estimate error of about 0.369 cents. Formant-only cases retain
their excitation frequency while the densely sampled envelope moves near the
requested shift; every confidence limitation remains recorded.

The nine research Pitch-6/Formant+6 cases contain the expected lower harmonic
family and measurable odd-order lines, even though first-minimum YIN selects
about twice that frequency. For example, T045's 125 Hz input has an 88.375 Hz
spectral partial and an odd eleventh partial near 972.25 Hz, supporting the
expected approximately 88.388 Hz family. That spectrum has 0.125 Hz grid sampling
and 0.5 Hz window resolution. Stronger even-order content explains
the shorter-period ambiguity; the complete output is not a pure octave-up
series. This does not override historical flags or determine perceived pitch.
Some sparse 500 Hz envelope fits remain unreliable, including a low-confidence
negative estimate at Formant+6 that cannot establish reversed Formant behavior.

## Duration, levels and retained evidence

The once-only campaign completed 75 static captures plus a neutral impulse.
Every static output is finite stereo float32 with exactly 204000 frames at
48 kHz: 4.25 seconds including 250 ms preroll, a three-second source and a
one-second tail. Reported latency and both measured neutral impulse peak delays
are 2048 samples. Full-record maximum absolute DC is about 2.18e-6. Equal buffer
length alone does not establish the duration of its contents or internal
source-time progression.

A separate [activity measurement](../../evidence/signal-behavior/active-spans.json)
checks actual burst duration. Across all 75 installed rows, the three-second
source produces active spans of 3.01–3.04 seconds at 10 ms resolution, with no
inactive internal windows. The channelwise RMS threshold is the greater of
1e-5 linear amplitude and 1% of steady-region RMS. Relative to the source body
plus reported latency, detected starts are -22.7..-2.7 ms and stops +7.3..+17.3 ms.
Fades, STFT spreading and window quantization affect these descriptive edges;
this is not a strict transient or arbitrary-material duration guarantee.

The 225 experimental research outputs have a different startup observation:
activity appears in the first 10 ms window, before the 250 ms input-body onset.
Their full-record active spans of 3.32–3.42 seconds cannot establish stretched
source duration because startup and tails contribute to those spans. Their
own `ReferenceWet::startup()` adds an input-independent sum of decaying states
and a bias after frame33, downstream of wet processing. This generated startup
signal can mask the source onset in a whole-record activity detector. It is a
research-path artifact, separate from the installed artifact's measured burst
timing. The [predeclared timing method](../../evidence/signal-behavior/timing-plan.md)
preserves the full observations without a tempo-error conclusion.

Output level can rise: the maximum raw peak is 1.579824, with 4472 samples at or
above unit full scale across both channels in three Formant-only settings.
These retained floating values indicate full-scale exceedance; the count does
not determine whether a downstream path hard-clips. Raw peak/RMS/DC, startup
and tail windows remain in every scalar row. Those window peaks include
ordinary delayed signal and are not independent click/noise ratings. No
perceptual artifact threshold has been assigned from them.

All 80 input/output WAVs remain local and passed immediate byte-exact reread
and a final finite/stereo reread. All eight controls, program 0, fresh instances,
48 kHz/block 128, timing and artifact/runtime identities were verified. No
normalization, trimming, fitted gain/delay/polarity or discarded warmup was
used. Measurements used the unchanged V3 runtime; the figure was rendered from
scalar data in a separate plotting environment.

The [capture summary and adapter API](../../evidence/signal-behavior/installed-summary.md)
describe reproducible new-output commands, failure retention and all 75 rows.
The [design](../../evidence/signal-behavior/DESIGN.md) separates the expected
frequency/envelope laws from measurement resolution and processor identity.
The earlier [F500 record](FORMANT500_RESULTS.md) addresses its own reference
fidelity and native gates. This new assessment establishes specific stationary
signal behaviors, with no complete automation, natural-vocal, stereo-independence,
listening, resource-budget or hardware qualification. Public changes remain
staged without commit, publication, dependency pin change, merge or installation.
