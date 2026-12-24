# Splice-06 frozen relative pitch diagnostic

Splice-06 leaves natural-vocal pitch acceptance unqualified. The fixed policy
qualified 68 of 966 source channel windows. Across nine existing actual-native
Pitch/Formant captures, 176 of 612 source-qualified comparisons were confident,
unambiguous and within the relative 25-cent criterion; 436 were inconclusive.
No comparable observation was outside the criterion. Natural source and target
F0, sound quality, listening and production acceptance remain unproven.

The unchanged [adapter](../comparison/rolling100_vocal_features.py) and
[policy](../tests/fixtures/rolling100-vocal-features-policy.json) used DSP Lab pin
`c9708385e89e8054c9dfe0c6010d3214826f5036`. The
[shared diagnostic guide](ROLLING100_VOCAL_FEATURES.md) defines the observer and
capture bindings. The [scalar evidence](../evidence/rolling100/vocal-features079-splice06.json)
is an exact copy of the completed generated scalar report. Private originals,
complete native WAVs, names, paths, audio hashes, raw levels and dense curves
remain local on the Mac. Only splice-06 was analyzed; reserved clips were
untouched. No new rendering was performed.

## Frozen source observation and coverage

Input-only preparation froze source metadata, prospective window bounds,
policy, source observations and calibration before any output WAV was read.
Complete 120 ms windows start at source frame zero with 60 ms hops on each
channel. Source YIN searches 65–1000 Hz; output YIN independently searches
32–2200 Hz. Both retain threshold 0.15, raw RMS floor 1e−6 and minimum confidence
0.98. No expected-frequency band is supplied to YIN.

Source qualification requires voiced, confident full-window and two equal
half-window observations, pairwise agreement within 25 cents, and no competitive
noninteger-period alternatives. Retained alternatives never replace the selected
YIN minimum. A natural source observation is not ground-truth F0. Output
observations compare against the full-window source observation times
`2**(Pitch/12)` using the unchanged relative ±25-cent criterion.

The 44.1 kHz source contains 1,282,909 frames (29.090907 seconds), yielding 483
windows per channel and 2,245 uncovered trailing frames (50.907 ms). Full-window
YIN was voiced in 414/966 channel windows and met the confidence requirement in
100/966. After full/half stationarity and ambiguity checks, 68/966 qualified
(7.039%): 34 on each channel. Their overlapping support union is 3.0 seconds per
channel, or 10.313% of the source. The remaining 898 source channel windows
stay inconclusive in every setting. Reason flags identify 888 windows with an
unvoiced or low-confidence full/half observation, ten nonstationary windows and
48 windows with competitive noninteger alternatives; these flags can overlap.

Each source interval observes its corresponding output interval after the fixed
100 ms preroll with zero additional offset. Bindings retain complete stereo
payloads, the one-second tail, block128, observer2, original controls/readback,
copied profile, native binary and zero declared reported/engine queue. No fitted
delay, gain, phase or polarity, normalization, resampling or channel mixing was
used. This declared correspondence does not measure transformed-feature latency.

## Nine native Pitch/Formant observations

Each row contains all 68 source-qualified channel windows. A further 898
source-inconclusive windows remain in every setting. Output unvoiced,
low-confidence and competitive-alternative observations are inconclusive.

| Pitch st | Formant st | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 22 | 0 | 46 | 0 | 0 |
| −12 | 0 | 18 | 0 | 48 | 2 | 0 |
| −12 | +12 | 2 | 0 | 52 | 14 | 0 |
| 0 | −12 | 4 | 0 | 56 | 2 | 6 |
| 0 | 0 | 68 | 0 | 0 | 0 | 0 |
| 0 | +12 | 30 | 0 | 38 | 0 | 0 |
| +12 | −12 | 0 | 0 | 0 | 68 | 0 |
| +12 | 0 | 8 | 0 | 54 | 6 | 0 |
| +12 | +12 | 24 | 0 | 44 | 0 | 0 |

The 176 comparable observations are 28.758% of source-qualified comparisons and
2.024% of all 8,694 case/channel windows. Their maximum absolute relative error
is 11.686 cents. Pitch +12/Formant −12 has no comparable output windows. The
436 qualified-source inconclusive results comprise 338 low-confidence outputs,
92 unvoiced outputs and six competitive-alternative outputs. Including 8,082
source-inconclusive comparisons gives 8,518 inconclusive results overall. The
outside-criterion support union is zero on both channels in every setting;
sparse source eligibility and output coverage prevent pitch acceptance.

Outcome columns follow the adapter's fixed precedence. Independently retained
competitive alternatives occur in 307 output channel windows: 68 have qualified
sources, of which 62 are already counted as low confidence and six as competitive
alternatives. The other 239 have inconclusive sources. All candidates and dense
curves remain in the private traces. Overlapping windows and both channels are
correlated observations, not independent trials or confidence bounds. Support
unions describe observation support, never audible failure duration.

## Calibration and binding verification

Known-period rich source controls qualified correctly in 18/20 cases; 180/180
rich ideal Pitch/Formant targets met the 25-cent criterion, and all four
deliberate ±50/±1200-cent errors were detected. Maximum absolute rich ideal error
was 2.413 cents. Both rich 1000 Hz source phase variants selected approximately
500.043 Hz and were rejected by the fixed competitive-alternative rule. These
two misses remain preserved and `all_known_period_controls_pass` remains false.
Successful synthetic controls do not establish a natural-vocal F0 oracle.

Preparation, analysis and the additional post-analysis verification each passed
on their first attempt. All nine complete WAV byte and decoded payload
identities, rates, lengths, trace hashes/scalars, native observations and
configuration bindings passed. Verification also revalidated the original
source, native binary/profile, controls/readback, block128, preroll/tail, zero
queue/offset, input freeze, capture summary, pinned runtime, policy, vocal-feature
adapter and all four original native-adapter source hashes. No frozen artifact
was overwritten and no observation was regenerated or tuned.

These nine files belong to the existing 72-case native development cohort and
retain its earlier frozen core; the separate guided077 correction is excluded.
That core has a separately identified stereo defect. Passing original
signal/host checks does not establish independent stereo. This diagnostic does
not qualify Formant accuracy, natural F0 truth, listening, feature latency, CPU
deadlines, hardware, installed plugins or production defaults. No DSP, core,
native, host, pin or default edits were made.
