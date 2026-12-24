# Splice-02 frozen relative pitch observations

The nine existing actual-native splice-02 captures leave natural-vocal pitch
acceptance unqualified. Only 34 of 260 source channel windows qualified under
the frozen source criteria. Across the nine Pitch/Formant settings, 110 of
306 comparisons with qualified sources had confident, unambiguous output
observations within 25 cents of observed source pitch times Pitch; 196 were
output-inconclusive. No comparable observation exceeded 25 cents. This is a
relative pitch consistency diagnostic, with limited coverage and incomplete
source-observer calibration. Natural source and target F0 remain unproven.

The [scalar evidence](../evidence/rolling100/vocal-features073-splice02.json)
is an unchanged copy of the generated scalar report. Original and output audio,
private names/paths, audio hashes, raw levels, dense curves and all alternative
estimates remain local on the Mac.

## Prospective policy and native bindings

The unchanged [worker071 adapter](../comparison/rolling100_vocal_features.py)
and [policy](../tests/fixtures/rolling100-vocal-features-policy.json) were used.
The input-only preparation completed before any output WAV was read. It wrote
the source window bounds before source decoding, then froze source observations
and rich observer calibration before analysis. No observer policy, dependency,
fixture, exclusion or threshold was tuned after the results.

Complete 120 ms windows start at source frame zero with 60 ms hops, separately
on channels 0 and 1. Source YIN searches 65–1000 Hz; output YIN searches
32–2200 Hz without being supplied the expected pitch. Both use threshold 0.15,
raw RMS floor 1e−6 and required confidence 0.98. Source qualification requires
the full window and both equal half windows to be voiced, confident and mutually
within 25 cents, with no competitive noninteger-period alternative under the
frozen rule. All excluded source observations and output alternatives remain
in the local reports. Confidence measures periodicity, not calibrated F0 or
octave certainty.

The nine complete stereo WAVs were bound to the original actual-native capture:
library, engine source, copied profile, eight controls and readback, native rate,
frame count, block128, observer2 and zero declared output queue/offset. The
installed DSP Lab pin was verified as
`c9708385e89e8054c9dfe0c6010d3214826f5036`.
Source window `[a,b)` observes output `[100 ms preroll+a,100 ms preroll+b)`;
the original one-second zero tail is retained. There is no delay, gain, phase
or polarity fitting, normalization, resampling or channel mixing. Declared
zero alignment does not measure transformed-feature latency.

After analysis, the adapter, policy and native-adapter hashes still matched the
input freeze. Input, calibration, native freeze/ready, capture summary, library,
profile, controls and transport bindings were revalidated, as were all nine
complete output payloads and local window-report hashes. No rendering, native
build, installation, core/default/host change or pin update was performed.

## Source eligibility and coverage

The source contains 347,016 frames at 44.1 kHz, or 7.868844 seconds. There are
130 complete windows per channel, 260 channel windows in total. Their support
union is 7.86 seconds per channel (99.89% of the source); the last 390 frames
(8.844 ms) have no complete analysis window and remain uncovered.

Full-window YIN reported voiced periodicity in 148/260 channel windows and
confidence at least 0.98 in 64/260. Full/half stationarity and ambiguity checks
left 34/260 qualified (13.08%), comprising 17 windows per channel. Their
overlapping support union is 1.62 seconds per channel, 20.59% of the source.
The other 226 source channel windows remain inconclusive in every output case.
Reason flags overlap: 206 have an unvoiced or low-confidence full/half estimate,
20 exceed the stationarity criterion, and 16 have a competitive noninteger
alternative in a full or half estimate.

## Nine Pitch/Formant observations

Each row below has 34 source-qualified channel windows. Each also retains the
same 226 additional source-inconclusive windows. Comparable output observations
are voiced, confidence at least 0.98, and free of competitive noninteger
alternatives. The relative criterion compares observed output frequency with
observed full-window source frequency times `2**(Pitch/12)`.

| Pitch st | Formant st | Comparable within ±25 cents | Comparable outside ±25 cents | Output low confidence | Output unvoiced | Output ambiguous |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 30 | 0 | 4 | 0 | 0 |
| −12 | 0 | 6 | 0 | 26 | 2 | 0 |
| −12 | +12 | 2 | 0 | 18 | 14 | 0 |
| 0 | −12 | 0 | 0 | 24 | 10 | 0 |
| 0 | 0 | 34 | 0 | 0 | 0 | 0 |
| 0 | +12 | 14 | 0 | 20 | 0 | 0 |
| +12 | −12 | 0 | 0 | 20 | 14 | 0 |
| +12 | 0 | 0 | 0 | 24 | 10 | 0 |
| +12 | +12 | 24 | 0 | 10 | 0 | 0 |

All 110 comparable observations meet the relative criterion, with maximum
absolute relative error 11.826 cents. They cover 35.95% of the 306
source-qualified comparisons and 4.70% of all 2,340 case/channel windows.
The remaining source-qualified comparisons comprise 146 low-confidence and
50 unvoiced output observations; all are inconclusive. Another 2,034
case/channel windows have inconclusive sources. Three settings have no
comparable outputs. A lack of comparable outside-criterion observations cannot
establish pitch acceptance when this much source/output evidence is
inconclusive, and output voicing alone cannot identify a cause.

The overlapping windows and two channels are correlated. Their counts are not
independent samples, statistical confidence bounds or exact failure times.
Support unions describe observation support, not audible failure duration.

## Observer calibration and limits

At the native 44.1 kHz rate, 18/20 known-period rich source controls qualified
correctly; 180/180 independently constructed rich ideal Pitch/Formant controls
met the 25-cent criterion, with maximum absolute error 2.413 cents. All four
deliberate ±50-cent/±1200-cent controls were detected. These are synthetic
observer controls, not additional DSP renders.

Both phase variants of the rich 1000 Hz source selected approximately
500.043 Hz and were rejected by the competitive-alternative source rule.
`all_known_period_controls_pass` remains false. This upper-bound source
weakness was retained without changing the range, calibration or criteria.
Ideal-target success does not make the natural source observer a pitch oracle.

These observations qualify neither source/target F0 truth nor Formant accuracy,
listening/fidelity, feature latency, hardware, CPU deadlines, independent stereo,
installed plugins or production defaults. The existing independent-tone stereo
failure is not resolved by this diagnostic; the isolated stereo candidate is
not included in these captures. The original 72 native signal/host checks are
separate functional evidence and do not establish sonic acceptance.
