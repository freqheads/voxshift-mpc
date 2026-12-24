# Splice-04 frozen relative pitch diagnostic

Splice-04 leaves natural-vocal pitch acceptance unqualified. Five of 504 source
channel windows met the fixed source criteria. Across the nine existing native
Pitch/Formant captures, seven of 45 source-qualified comparisons were confident,
unambiguous and within the relative 25-cent criterion; the remaining 38 were
inconclusive. No comparable observation was outside that criterion. These
counts do not establish natural source or target F0, sound quality, listening
or production acceptance.

The unchanged [adapter](../comparison/rolling100_vocal_features.py) and
[policy](../tests/fixtures/rolling100-vocal-features-policy.json) used DSP Lab
commit `c9708385e89e8054c9dfe0c6010d3214826f5036`. The
[shared diagnostic guide](ROLLING100_VOCAL_FEATURES.md) defines the observer,
qualification and capture-binding semantics. The
[scalar report](../evidence/rolling100/vocal-features076-splice04.json) is an
exact copy of the completed generated report. Private originals, native WAVs,
names, paths, audio hashes, raw levels and dense observations remain local on
the Mac. Only splice-04 was analyzed; reserved audio was untouched.

## Frozen observation and coverage

Input-only preparation froze the window bounds, policy, source observations
and rich calibration before any output WAV was read. Complete 120 ms windows
start at source frame zero with 60 ms hops on each channel. Source YIN searches
65–1000 Hz; output YIN independently searches 32–2200 Hz. Both retain threshold
0.15, required confidence 0.98 and raw RMS floor 1e−6. Expected output frequency
is never supplied to the estimator. Source qualification requires the full
window and both equal half-window estimates to meet the confidence criterion,
agree pairwise within 25 cents and have no competitive noninteger-period
alternatives. No alternative replaces the first selected YIN minimum. Natural
source F0 remains an observation, never ground truth.

The 44.1 kHz source contains 672,000 frames (15.238095 seconds), giving 252
windows per channel and 2,562 uncovered trailing frames (58.095 ms). Full-window
YIN was voiced in 211/504 channel windows and met the confidence requirement
in 10/504. After half-window stationarity and ambiguity checks, 5/504 qualified
(0.99%): two on channel 0 and three on channel 1. Their support unions are
0.24 seconds (1.575% of the source) and 0.36 seconds (2.3625%), respectively.
The other 499 source windows remain inconclusive in every setting. Source
reason flags report 495 unvoiced/low-confidence full or half estimates, eight
competitive noninteger alternatives and four nonstationary windows. These
reason flags overlap.

Each source interval observes the corresponding output interval after the
fixed 100 ms preroll with zero additional offset. Captures retain the complete
stereo payload, one-second tail, block128, observer2, zero declared
reported/engine queue and original controls/readback. There is no delay, gain,
phase or polarity fit, normalization, resampling, channel mixing or
expected-frequency tuning. This declared correspondence does not measure
transformed-feature latency.

## Nine native Pitch/Formant observations

Each row contains the five source-qualified channel windows. A further 499
source-inconclusive windows are retained in every setting. Output low-confidence,
unvoiced and competitive-alternative results are inconclusive; they do not
establish fidelity success or failure.

| Pitch st | Formant st | Comparable | Within relative 25 cents | Outside relative 25 cents | Output low confidence | Output unvoiced | Output competitive alternative |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 0 | 0 | 0 | 5 | 0 | 0 |
| −12 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| −12 | +12 | 0 | 0 | 0 | 4 | 1 | 0 |
| 0 | −12 | 0 | 0 | 0 | 4 | 1 | 0 |
| 0 | 0 | 5 | 5 | 0 | 0 | 0 | 0 |
| 0 | +12 | 2 | 2 | 0 | 3 | 0 | 0 |
| +12 | −12 | 0 | 0 | 0 | 0 | 5 | 0 |
| +12 | 0 | 0 | 0 | 0 | 4 | 1 | 0 |
| +12 | +12 | 0 | 0 | 0 | 5 | 0 | 0 |

The seven comparable observations are 15.56% of the 45 source-qualified
comparisons and 0.1543% of all 4,536 analyzed case/channel windows. Their maximum
absolute relative error is 4.062 cents. Seven settings have no comparable
output windows. There are 30 low-confidence and eight unvoiced output results,
plus 4,491 source-inconclusive comparisons: 4,529 inconclusive observations
overall. Sparse source eligibility and output coverage leave pitch acceptance
unqualified. Overlapping windows and the two channels create correlated
observations, not independent trials or confidence bounds. Support unions
describe observation support, never audible failure duration. The outside
criterion support union is zero for both channels in every setting.

## Calibration and verification limits

At the native rate, 18/20 known-period rich source controls qualified correctly,
180/180 rich ideal Pitch/Formant target controls met the known-period 25-cent
criterion, and all four deliberate ±50/±1200-cent errors were detected. The
maximum absolute rich ideal error was 2.413 cents. Both rich 1000 Hz source
phase variants selected approximately 500.043 Hz and were rejected by the
fixed competitive-alternative rule. These two calibration misses remain in the
artifacts, so `all_known_period_controls_pass` remains false. The synthetic
ideal and deliberate-error results do not establish a natural-vocal F0 oracle.

After analysis, the immutable input freeze, adapter, policy, pinned runtime and
dependencies were verified unchanged. All nine complete WAV identities,
decoded payloads, lengths, rates, build/profile, controls/readback, zero queue,
preroll and native observation/configuration bindings passed verification. The
23 existing scalar policy/transport tests and two trace-boundary tests passed;
these tests use synthetic data or host doubles. Preparation and analysis each
completed on their first attempt, with no recovery, rerender or tuning.

The existing 72-case cohort's passing signal/host checks are capture evidence.
The frozen model has an independently identified stereo defect being addressed
separately; that correction is excluded from this diagnostic. This work does
not qualify Formant accuracy, natural source/target F0 truth, listening,
feature latency, independent stereo, CPU deadlines, hardware, installed
plugins or production defaults. No native, core, host, pin or default changes
were made.
