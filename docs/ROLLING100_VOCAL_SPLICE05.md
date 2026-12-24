# Splice-05 frozen relative pitch diagnostic

Splice-05 leaves natural-vocal pitch acceptance unqualified. The fixed policy
qualified 64 of 468 source channel windows. Across nine existing actual-native
Pitch/Formant captures, 172 of 576 source-qualified comparisons were confident,
unambiguous and within the relative 25-cent criterion; 404 were inconclusive.
No comparable observation was outside the criterion. Natural source and target
F0, sound quality, listening and production acceptance remain unproven.

The unchanged [adapter](../comparison/rolling100_vocal_features.py) and
[policy](../tests/fixtures/rolling100-vocal-features-policy.json) used the pinned
DSP Lab commit `c9708385e89e8054c9dfe0c6010d3214826f5036`. The
[shared diagnostic guide](ROLLING100_VOCAL_FEATURES.md) defines the observer
and capture bindings. The [scalar evidence](../evidence/rolling100/vocal-features078-splice05.json)
is an exact copy of the completed generated scalar report. Private originals,
complete native WAVs, names, paths, audio hashes, raw levels and dense curves
remain local on the Mac. Only splice-05 was analyzed; reserved clips were
untouched. No new rendering was performed.

## Frozen observation and coverage

Input-only preparation froze the complete source metadata, window bounds,
policy, source observations and rich calibration before any output WAV was
read. Complete 120 ms windows start at source frame zero with 60 ms hops on
each channel. Source YIN searches 65–1000 Hz, while output YIN independently
searches the broad 32–2200 Hz range. Both retain threshold 0.15, raw RMS floor
1e−6 and minimum confidence 0.98. The expected pitch is never supplied to YIN.

Source qualification requires voiced, confident full-window and two equal
half-window estimates, pairwise agreement within 25 cents, and no competitive
noninteger-period alternatives. Alternatives remain observations and never
replace the first selected YIN minimum. A natural source estimate is not
ground-truth F0. Output observations compare against that source observation
times `2**(Pitch/12)` using the unchanged relative ±25-cent criterion.

The 44.1 kHz source contains 622,588 frames (14.117642 seconds), yielding 234
windows per channel and 778 uncovered trailing frames (17.642 ms). Full-window
YIN was voiced in 254/468 channel windows and met the confidence requirement
in 82/468. After full/half stationarity and ambiguity checks, 64/468 qualified
(13.675%): 32 on each channel. Their overlapping support union is 2.58 seconds
per channel, or 18.275% of the source. The other 404 source channel windows
remain inconclusive in every setting. Source reason flags report 400 windows
with an unvoiced or low-confidence full/half estimate and four nonstationary
windows; no source window retained a competitive noninteger alternative.

Every source interval observes its corresponding output interval after the
fixed 100 ms preroll with zero additional offset. Bindings retain complete
stereo payloads, the one-second tail, block128, observer2, all original controls
and readback, copied profile, native binary and zero declared reported/engine
queue. No narrow expected-frequency search, fitted delay, gain, phase or
polarity, normalization, resampling or channel mixing was used. This declared
correspondence does not measure transformed-feature latency.

## Nine native Pitch/Formant observations

Each row below contains the 64 source-qualified channel windows. A further
404 source-inconclusive windows remain in every setting. Output unvoiced,
low-confidence and competitive-alternative outcomes are inconclusive.

| Pitch st | Formant st | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 24 | 0 | 40 | 0 | 0 |
| −12 | 0 | 14 | 0 | 50 | 0 | 0 |
| −12 | +12 | 6 | 0 | 48 | 10 | 0 |
| 0 | −12 | 0 | 0 | 42 | 22 | 0 |
| 0 | 0 | 64 | 0 | 0 | 0 | 0 |
| 0 | +12 | 30 | 0 | 34 | 0 | 0 |
| +12 | −12 | 0 | 0 | 8 | 56 | 0 |
| +12 | 0 | 0 | 0 | 38 | 26 | 0 |
| +12 | +12 | 34 | 0 | 30 | 0 | 0 |

The 172 comparable observations are 29.861% of source-qualified comparisons
and 4.084% of all 4,212 case/channel windows. Their maximum absolute relative
error is 5.420 cents. Three settings have no comparable output windows. The
remaining observations comprise 290 low-confidence outputs, 114 unvoiced
outputs and 3,636 source-inconclusive comparisons: 4,040 inconclusive results
overall. The outside-criterion support union is zero on both channels in every
setting. Sparse eligibility and output coverage leave pitch acceptance
unqualified.

The outcome columns use the adapter's fixed precedence. Separately retained
competitive alternatives appear in 72 output channel windows: 66 at
Pitch 0/Formant −12, two at +12/−12 and four at +12/0. Of those, 34 have qualified
sources (28, two and four respectively) and are already counted as low
confidence; the other 38 have inconclusive sources. Thus zero distinct
competitive-alternative outcomes does not mean all candidate curves were
unambiguous. All candidates and dense curves remain in the private traces.

Overlapping windows and the two channels are correlated observations, not
independent trials or confidence bounds. Support unions describe observation
support, never audible failure duration. Output periodicity and inconclusive
voicing do not establish their causes or natural-vocal fidelity.

## Calibration and verification limits

At this native rate, 18/20 known-period rich source controls qualified correctly,
180/180 rich ideal Pitch/Formant targets met the known-period 25-cent criterion,
and all four deliberate ±50/±1200-cent errors were detected. The maximum
absolute rich ideal error was 2.413 cents. Both rich 1000 Hz source phase
variants selected approximately 500.043 Hz and were rejected by the fixed
competitive-alternative rule. Those two misses remain preserved, and
`all_known_period_controls_pass` remains false. Successful synthetic ideal and
deliberate-error controls do not establish a natural-vocal F0 oracle.

Preparation and analysis each completed on their first attempt. The first
additional post-analysis verification completed all nine WAV/payload and trace
checks, then rejected an adapter dependency mismatch. The coordinator
confirmed that parallel guided-API work had briefly edited the existing native
adapter after this analysis completed, then restored its exact frozen bytes.
The failure record was preserved. A second complete post-analysis verification
passed all nine complete WAV and payload identities, lengths, rates, native
binary/profile, controls/readback, native observation/configuration, block128,
100 ms preroll, one-second tail, zero queue/offset, adapter/policy, input-freeze
and pinned-runtime bindings. No analysis result was regenerated or tuned, and
no frozen artifact was overwritten during recovery.

The original 72-case cohort's passing signal/host checks are capture evidence.
These WAVs retain the earlier frozen core; the separate guided077 correction
is excluded. That core has an independently identified stereo defect being
addressed separately. This diagnostic does not qualify independent stereo,
Formant accuracy, natural F0 truth, listening, feature latency, CPU deadlines,
hardware, installed plugins or production defaults. No DSP, core, native,
host, pin or default edits were made for this diagnostic.
