# Existing vocal fixtures: frozen relative pitch diagnostic

The two preexisting vocal fixtures leave natural-vocal pitch acceptance
unqualified. An independent input-only freeze qualified 28/130 source channel
windows for `existing-vocal-0` and 22/130 for `existing-vocal-1`. Across each
fixture's nine existing actual-native Pitch/Formant captures, respectively
140/252 and 100/198 source-qualified comparisons were confident, unambiguous
and within the relative 25-cent criterion. The remaining source-qualified
comparisons were inconclusive. No comparable observation was outside the
criterion. These are observations relative to source YIN estimates; natural
source and target F0, sound quality and listening acceptance remain unproven.

The unchanged [adapter](../comparison/rolling100_vocal_features.py) and
[policy](../tests/fixtures/rolling100-vocal-features-policy.json) used immutable
DSP Lab pin `c9708385e89e8054c9dfe0c6010d3214826f5036`. The
[diagnostic guide](ROLLING100_VOCAL_FEATURES.md) defines the common observer
policy. The [existing-vocal-0 scalar report](../evidence/rolling100/vocal-features080-existing0.json)
and [existing-vocal-1 scalar report](../evidence/rolling100/vocal-features080-existing1.json)
are exact copies of the completed generated reports. The two fixtures' window
decisions, observations and calibration were frozen separately; neither used
the other's output to select or tune its windows.

## Frozen observation and source coverage

For each fixture, preparation durably froze complete source metadata,
prospective window bounds and the policy before source decoding, then retained
source observations and calibration before any output WAV was read. Complete
120 ms windows start at source frame zero with 60 ms hops, separately on both
channels. Source YIN searches 65–1000 Hz; output YIN independently searches
32–2200 Hz. Both use threshold 0.15, raw RMS floor 1e−6 and required confidence
0.98. No expected output frequency is supplied to the observer.

A source qualifies only when the full-window and both equal half-window
estimates are voiced, meet the confidence requirement, agree pairwise within
25 cents and retain no competitive noninteger-period alternative. Such an
alternative is within 0.02 confidence of the selected minimum and more than
25 cents from an integer period multiple. Integer-period alternatives and all
other candidate observations remain retained; no alternative replaces the
first selected YIN minimum. Confidence measures periodicity and does not
establish octave certainty or a calibrated probability.

Both complete sources contain 192,000 frames at their native 48 kHz rate,
or four seconds. Each has 65 windows per channel, with 1,920 uncovered trailing
frames (40 ms). Full-window YIN was voiced in 68/130 channel windows for
`existing-vocal-0` and 92/130 for `existing-vocal-1`; respectively 50/130 and
60/130 full-window estimates met the confidence requirement. Full/half
qualification reduces those counts as follows.

| Clip ID | Channel | Source-qualified windows / all windows | Qualified support union | Fraction of complete source |
| --- | ---: | ---: | ---: | ---: |
| existing-vocal-0 | 0 | 14 / 65 | 1.20 s | 30% |
| existing-vocal-0 | 1 | 14 / 65 | 1.20 s | 30% |
| existing-vocal-1 | 0 | 11 / 65 | 1.20 s | 30% |
| existing-vocal-1 | 1 | 11 / 65 | 1.20 s | 30% |

Thus 21.538% of source channel windows qualify for `existing-vocal-0` and
16.923% for `existing-vocal-1`. The first fixture retains 102 source-inconclusive
channel windows: 82 with an unvoiced or low-confidence full/half estimate and
20 nonstationary windows. The second retains 108: 80 with an unvoiced or
low-confidence estimate and 28 nonstationary windows. Neither fixture has a
source window with a competitive noninteger alternative. All source-inconclusive
windows remain in every output case and are never counted as output failures.

For qualified sources, the relative criterion is
`1200*log2(output_observed_hz/(source_observed_hz*2**(Pitch/12)))` within
±25 cents. Output unvoiced, low-confidence and competitive-alternative
observations remain inconclusive. A source observation is not ground-truth F0.

Every source interval observes the corresponding output interval after the
fixed 100 ms preroll with zero additional offset. Capture bindings retain the
complete stereo payload, one-second zero tail, native rate, block128,
observer2, all eight controls and actual readback, copied profile, native
binary and zero declared reported/engine queue. No fitting of delay, gain,
phase or polarity, normalization, resampling, cropping or channel mixing was
used. This declared correspondence does not measure transformed-feature
latency.

## Existing-vocal-0 observations

Each row contains the 28 source-qualified channel windows. A further 102
source-inconclusive windows remain in every setting. The last three columns
are distinct output-inconclusive outcomes under the adapter's fixed precedence.

| Pitch st | Formant st | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 26 | 0 | 2 | 0 | 0 |
| −12 | 0 | 14 | 0 | 12 | 2 | 0 |
| −12 | +12 | 4 | 0 | 22 | 2 | 0 |
| 0 | −12 | 16 | 0 | 8 | 4 | 0 |
| 0 | 0 | 28 | 0 | 0 | 0 | 0 |
| 0 | +12 | 18 | 0 | 10 | 0 | 0 |
| +12 | −12 | 0 | 0 | 10 | 18 | 0 |
| +12 | 0 | 8 | 0 | 16 | 4 | 0 |
| +12 | +12 | 26 | 0 | 2 | 0 | 0 |

The 140 comparable observations are 55.556% of the 252 source-qualified
comparisons and 11.966% of all 1,170 case/channel windows. Their maximum
absolute relative error is 11.110 cents. Pitch +12/Formant −12 has no
comparable observations. The remaining 1,030 observations comprise 82
low-confidence outputs, 30 unvoiced outputs and 918 source-inconclusive
comparisons. The outside-criterion support union is zero on each channel
in every setting.

Separately retained competitive alternatives appear in ten output channel
windows: two at −12/−12, six at 0/−12 and two at +12/0. Two of the six at
0/−12 have qualified sources and are already counted as low confidence;
the other eight have inconclusive sources. Zero distinct competitive-alternative
outcomes therefore does not mean all retained candidate curves are unambiguous.

## Existing-vocal-1 observations

Each row contains the 22 source-qualified channel windows. A further 108
source-inconclusive windows remain in every setting.

| Pitch st | Formant st | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 20 | 0 | 2 | 0 | 0 |
| −12 | 0 | 10 | 0 | 12 | 0 | 0 |
| −12 | +12 | 0 | 0 | 20 | 2 | 0 |
| 0 | −12 | 10 | 0 | 12 | 0 | 0 |
| 0 | 0 | 22 | 0 | 0 | 0 | 0 |
| 0 | +12 | 20 | 0 | 2 | 0 | 0 |
| +12 | −12 | 0 | 0 | 6 | 16 | 0 |
| +12 | 0 | 2 | 0 | 20 | 0 | 0 |
| +12 | +12 | 16 | 0 | 6 | 0 | 0 |

The 100 comparable observations are 50.505% of the 198 source-qualified
comparisons and 8.547% of all 1,170 case/channel windows. Their maximum
absolute relative error is 14.405 cents. Pitch −12/Formant +12 and
Pitch +12/Formant −12 have no comparable observations. The remaining 1,070
observations comprise 80 low-confidence outputs, 18 unvoiced outputs and
972 source-inconclusive comparisons. The outside-criterion support union is
zero on each channel in every setting.

Fourteen output channel windows separately retain competitive alternatives:
two at −12/−12 and twelve at 0/−12. Six at 0/−12 have qualified sources and
are already counted as low confidence; the other eight have inconclusive
sources. Every alternative and dense observer curve remains in the private
local artifacts.

## Calibration and verification limits

Each independent freeze calibrated at its actual 48 kHz native rate. It
qualified 20/20 known-period rich source controls, retained 180/180 rich ideal
Pitch/Formant targets within the known-period 25-cent criterion and detected
all four deliberate ±50/±1200-cent errors. The maximum absolute rich ideal
error was 2.339 cents; `all_known_period_controls_pass` is true for each of
these two generated reports.

This rate-specific result does not replace the retained 44.1 kHz calibration
in the [earlier diagnostic](ROLLING100_VOCAL_FEATURES.md): 18/20 rich source
controls qualified, with both 1000 Hz phase variants selecting approximately
500 Hz and being rejected by the unchanged competitive-alternative guard.
Its 180/180 ideal targets and four detected deliberate errors did not repair
those two source-control misses; its `all_known_period_controls_pass` remains
false. No calibration window, threshold, frequency range, phase, fixture or
criterion was adjusted for these analyses. Successful synthetic controls at
either rate do not establish a natural-vocal F0 oracle.

Both preparations and both nine-case analyses completed on their first
attempt, with no retries, rerenders or overwritten failures. A complete
post-analysis check passed all 18 full WAV file/payload identities, lengths,
rates, native library/profile, controls/readback, observation/configuration,
block128, preroll, tail, zero queue/offset, source/input-freeze/summary/trace
identities and adapter/policy hashes. The shared adapter dependencies stayed
unchanged through completion of these checks. They were then released to
the coordinator before this note was written. Generated scalar copies were
verified byte-for-byte; no audio or dense traces entered the repository.

The original 72-case cohort's passing signal/host checks are capture evidence.
These 18 WAVs retain that earlier frozen core and exclude the separate
guided077 correction. No new rendering, DSP/core/native/host changes, pin or
default edits, CPU timing, device actions or installation was performed.
Originals, complete native WAVs, private names/paths, audio hashes, raw levels,
source observations and dense candidate curves remain local on the Mac.
Reserved splice-07/08 were untouched.

Overlapping windows and the two channels are correlated observations, not
independent trials or confidence bounds. Support unions describe observation
support, never audible failure duration. These independently frozen fixture
results do not establish independent stereo, Formant accuracy, natural F0
truth, listening, feature latency, CPU deadlines, hardware, installed-plugin
or production acceptance. Sparse eligible sources and inconclusive output
coverage leave natural-vocal pitch acceptance unqualified.
