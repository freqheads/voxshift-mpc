# Splice-03 frozen relative pitch diagnostic

Splice-03 leaves natural-vocal pitch acceptance unqualified. Ten of 60 source
channel windows met the fixed source criteria. Across the nine existing native
Pitch/Formant captures, 22 of 90 source-qualified comparisons were confident,
unambiguous and within the relative 25-cent criterion; the other 68 were
inconclusive. No comparable observation was outside that criterion. These
counts do not establish natural source or target F0, listening quality or
production acceptance.

The unchanged [adapter](../comparison/rolling100_vocal_features.py) and
[policy](../tests/fixtures/rolling100-vocal-features-policy.json) used DSP Lab
commit `c9708385e89e8054c9dfe0c6010d3214826f5036`. The
[shared diagnostic guide](ROLLING100_VOCAL_FEATURES.md) defines the observer,
qualification and capture-binding semantics. The
[scalar report](../evidence/rolling100/vocal-features074-splice03.json) is an
unchanged copy of the completed generated report. Private originals, native
WAVs, names, paths, audio hashes, raw levels and dense observations remain local
on the Mac. Only splice-03 was analyzed; reserved clips were untouched.

## Frozen observation and coverage

The input-only preparation froze every source window, policy, source
observation and rich calibration before reading any output WAV. Complete
120 ms windows start at source frame zero with 60 ms hops, independently on
both channels. Source YIN searches 65–1000 Hz and output YIN independently
searches 32–2200 Hz; both retain threshold 0.15, confidence requirement 0.98
and the fixed raw-level floor. Expected output frequency is never an estimator
argument. Source qualification also requires full-window and both half-window
estimates to agree pairwise within 25 cents and have no competitive noninteger
period alternatives. All alternatives and exclusions remain in local reports.

The 44.1 kHz source contains 83,713 frames (1.898254 seconds), giving 30 windows
per channel and 1,687 uncovered trailing frames (38.254 ms). Full-window YIN
was voiced in 38/60 channel windows and met the confidence threshold in 16/60.
After half-window stationarity and ambiguity checks, 10/60 qualified (16.67%):
five per channel. Their overlapping support union is 0.54 seconds per channel,
or 28.45% of the source. The other 50 source windows remain inconclusive in
every setting. Source reason flags report 46 unvoiced/low-confidence full or
half estimates and four nonstationary windows; no natural-source competitive
noninteger alternative was flagged. Reason flags can overlap in general.

Each source interval observes the corresponding output interval after the
declared 100 ms preroll, with zero additional offset. Captures retain the
one-second tail, block128, observer2, zero reported/engine queue and the
original controls/readback. There is no fitted delay, gain, phase, polarity,
normalization, resampling, channel mixing or expected-frequency tuning. This
declared correspondence does not measure transformed-feature latency.

## Nine native Pitch/Formant observations

Each row contains the ten source-qualified channel windows. An additional
50 source-inconclusive windows are retained in every setting. Output low
confidence, unvoiced and competitive-alternative results are inconclusive,
never demonstrated fidelity failures or successes.

| Pitch st | Formant st | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 2 | 0 | 8 | 0 | 0 |
| −12 | 0 | 0 | 0 | 10 | 0 | 0 |
| −12 | +12 | 0 | 0 | 2 | 8 | 0 |
| 0 | −12 | 4 | 0 | 6 | 0 | 0 |
| 0 | 0 | 10 | 0 | 0 | 0 | 0 |
| 0 | +12 | 2 | 0 | 8 | 0 | 0 |
| +12 | −12 | 0 | 0 | 2 | 8 | 0 |
| +12 | 0 | 0 | 0 | 10 | 0 | 0 |
| +12 | +12 | 4 | 0 | 6 | 0 | 0 |

The 22 comparable observations are 24.44% of the 90 source-qualified
comparisons and 4.07% of all 540 analyzed case/channel windows. Their maximum
absolute relative error is 12.186 cents. Four settings have no comparable
output windows. There are 52 low-confidence and 16 unvoiced output results,
plus 450 source-inconclusive comparisons: 518 inconclusive observations
overall. Insufficient coverage and uncertain voicing leave pitch acceptance
unqualified. Window overlap and the two channels create correlated
observations, not independent trials or confidence bounds. Support unions
describe observation support, never audible failure duration; the outside
criterion support union is zero in both channels for each setting.

## Calibration and limits

At the native rate, 18/20 known-period rich source controls qualified correctly,
180/180 rich ideal Pitch/Formant target controls met the 25-cent known-period
criterion, and all four deliberate ±50/±1200-cent errors were detected. The
maximum absolute rich ideal error was 2.413 cents. Both rich 1000 Hz source
phase variants selected approximately 500.043 Hz and were rejected by the
frozen competitive-alternative rule. Those source calibration misses are
retained, so `all_known_period_controls_pass` remains false. Ideal synthetic
controls cannot establish a natural-vocal F0 oracle.

The native bindings and all nine complete stereo WAV payloads, file identities,
lengths, rates, build/profile, control readback and observation manifests were
verified after analysis. The adapter, policy, input freeze and dependencies
remain unchanged. The existing 72-case cohort's passing signal/host checks
are capture evidence; this diagnostic checks the nine splice-03 captures and
does not supersede the separate worker070 stereo/deadline evidence.

A one-second command timeout interrupted the first analysis after six settings.
The coordinator authorized one fresh analysis-only recovery of all nine
settings using the same immutable input freeze, adapter, policy and captures.
The partial run and exact local run provenance were preserved; its six scalar
case results are identical to the completed recovery. No audio was rendered
again, and no policy or result was tuned.

This work does not qualify Formant accuracy, natural source/target F0 truth,
listening, feature latency, independent stereo, CPU deadlines, hardware,
installed plugins or production defaults. No native, core, host, pin or default
changes were made.
