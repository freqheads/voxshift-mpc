# Frozen native-vocal relative pitch diagnostic

The splice-01 diagnostic is complete and leaves natural-vocal pitch acceptance
unqualified. Only 26 of 598 source channel windows met the fixed source criteria.
Across nine Pitch/Formant settings, 50 of 234 comparisons with qualified source
windows produced confident, unambiguous output estimates within 25 cents of the
observed source frequency times Pitch. The other 184 comparisons were
inconclusive. These observations do not establish ground-truth F0 or sound
quality, and the observer's rich-source calibration is incomplete.

## Frozen observation policy

The [adapter](../comparison/rolling100_vocal_features.py) composes DSP Lab's
`pitch.yin_f0`, signals, audio readers, RMS, provenance and disposable workspace.
It uses the existing VoxShift native adapter for immutable build, controls,
readback, copied profile, host and observer2 validation. There is no new pitch
estimator or host transport. The immutable installed dependency remains
`c9708385e89e8054c9dfe0c6010d3214826f5036`.

The [policy](../tests/fixtures/rolling100-vocal-features-policy.json) fixes 120 ms
complete windows at 60 ms hops, starting at source frame zero, independently on
both channels. Source YIN searches 65–1000 Hz; output YIN searches the broad
32–2200 Hz range. Both use threshold 0.15, raw RMS floor 1e−6 and required
confidence 0.98. Expected output pitch is never supplied to YIN. Confidence is
periodicity, not an octave-certainty guarantee or calibrated probability.

A source window qualifies only when its full-window and two equal half-window
estimates meet those criteria, differ pairwise by at most 25 cents, and have no
competitive noninteger-period alternatives. A competitive alternative is within
0.02 confidence of the selected minimum and more than 25 cents from an integer
period multiple. Ordinary integer-period multiples are retained without
automatically declaring ambiguity. No alternative replaces the first selected
YIN minimum. Every curve, candidate, source exclusion and output result remains
in the private local artifacts. Dynamic or otherwise unqualified source windows
are inconclusive, never output failures.

For qualified sources, the observational ratio criterion is
`1200*log2(output_observed_hz / (source_observed_hz * 2**(Pitch/12)))` within
±25 cents. Output unvoiced, low-confidence or competitive-alternative estimates
remain inconclusive. A confident result outside that range is retained as an
outside-relative-criterion observation, not proof of a natural F0 error.

The complete stereo native WAV is hash-checked against the actual capture's
float32 payload and length. Its rate, library, engine source, profile, all eight
controls/readback, block128, observer2, zero reported/engine queue, 100 ms
preroll and one-second tail are bound to the original actual-native capture.
Each source window `[a,b)` observes output `[preroll+a,preroll+b)`, with the
declared additional offset exactly zero. There is no fitted delay, gain, phase,
polarity or normalization; no resampling, channel mixing or rewritten audio.
This declared alignment does not measure transformed-feature latency.

## Rich observer calibration

At each clip's native rate, preparation constructs known-period rich sources
with 12 harmonics, fixed nontrivial phases and a declared three-peak envelope.
It uses the identical source observer and source qualification rules. All nine
ideal Pitch/Formant combinations independently construct rich target spectra
and use the identical broad output observer. This includes formant-dependent
harmonic weights and Nyquist exclusions, without level normalization. Separate
rich controls inject ±50-cent and ±1200-cent errors. These are observer controls,
not plugin renders or pure target-sine demonstrations.

For splice-01 at 44.1 kHz, 18/20 rich source controls qualified correctly;
180/180 rich ideal target controls met the 25-cent known-period criterion, with
maximum absolute error 2.414 cents; all four deliberate errors were detected.
Both phase variants of the rich 1000 Hz source selected approximately 500 Hz
and were rejected by the frozen competitive-alternative rule. This upper-bound
source limitation is retained. `all_known_period_controls_pass` is false.
No estimator range, threshold, window, phase, fixture, exclusion or acceptance
criterion was changed after any output WAV was read. Successful ideal controls
cannot turn the natural source into a pitch oracle.

## Splice-01 observations

There are 299 windows per channel across the full 18-second source, with no
uncovered trailing frames. Full-window YIN reported periodicity in 326/598
channel windows and confidence at least 0.98 in 58/598. After the independent
half-window stationarity and ambiguity requirements, only 26/598 qualified
(4.35%). Their overlapping support union is 1.32 seconds per channel (7.33% of
the source). The 572 inconclusive source windows remain in every output case.
Source reason flags can overlap: 560 have an unvoiced/low-confidence full or
half estimate, 12 exceed the stationarity criterion, and four have a competitive
noninteger alternative in a full or half estimate.

Counts below include both channels and apply to the 26 source-qualified
channel windows per setting:

| Pitch st | Formant st | Within relative 25 cents | Output low confidence | Output unvoiced | Outside relative 25 cents |
| ---: | ---: | ---: | ---: | ---: | ---: |
| −12 | −12 | 6 | 20 | 0 | 0 |
| −12 | 0 | 4 | 20 | 2 | 0 |
| −12 | +12 | 0 | 8 | 18 | 0 |
| 0 | −12 | 4 | 22 | 0 | 0 |
| 0 | 0 | 24 | 2 | 0 | 0 |
| 0 | +12 | 6 | 20 | 0 | 0 |
| +12 | −12 | 0 | 12 | 14 | 0 |
| +12 | 0 | 0 | 22 | 4 | 0 |
| +12 | +12 | 6 | 20 | 0 | 0 |

The maximum absolute relative error among the 50 comparable observations is
11.283 cents. Fifty observations represent just 0.93% of all 5,382 analyzed
case/channel windows, or 21.37% of the 234 source-qualified comparisons. Three
settings have no comparable output windows. Low coverage prevents a natural
pitch acceptance claim, and inconclusive output voicing cannot identify its
cause. The overlapping windows and the two channels are correlated; counts are
not independent trials or confidence bounds. Support unions are observation
supports, not audible failure durations.

This study does not assess Formant accuracy, listening, source/target F0 truth,
feature latency, hardware, deadline performance, independent stereo, installed
plugins or production defaults. The compact [scalar evidence](../evidence/rolling100/vocal-features071-splice01.json)
contains only clip IDs and scalar observations. Original/output audio, private
names/paths, raw levels, audio hashes and dense curves stay on the Mac.

## Reproduce and reuse the frozen policy

Use the already installed pinned interpreter, the existing native freeze and
its matching coordinator ready flag. Both destinations must be fresh. The
explicit clip ID accepts splice-01 through splice-06 and existing-vocal-0/1;
splice-07/08 are rejected before audio-path access. The original acquisition
manifest is checked as metadata, while only the named permitted original is
resolved, hashed and decoded. No command renders or transfers audio.

```sh
python comparison/rolling100_vocal_features.py prepare \
  --clip-id splice-01 \
  --native-freeze /absolute/native-vocal-freeze/freeze.json \
  --ready-flag /absolute/native-coordinator-ready.json \
  --output /absolute/new-input-freeze
python comparison/rolling100_vocal_features.py analyze \
  --clip-id splice-01 \
  --freeze /absolute/new-input-freeze/freeze.json \
  --capture-summary /absolute/existing-native-vocals/summary.json \
  --output /absolute/new-analysis
```

Preparation writes `input-window-freeze.json` before source decoding, then
records input-only observations and rich calibration before publishing
`freeze.json`. It has no capture-summary argument and reads no output WAV.
Analysis revalidates those hashes, the native bindings and every one of the nine
case manifests before its first output WAV read. It preserves complete local
window reports and an explicit local failure report if analysis aborts. The
separate `scalar-report.json` is the only report intended for possible Git
retention; review it for the requested disclosure scope.

Other permitted development clips must use this unchanged adapter and policy,
each with a fresh input freeze and output directory. Reusing a clip freeze for
another clip, editing its policy/dependencies or overwriting a prior run is
rejected. New observer research requires a separately named prospective policy
and cannot replace these results.

Syntax compilation and 16 boundary/assertion checks passed, including reserved
ID rejection before I/O, rich/quiet source qualification, integer/noninteger
ambiguity handling, support overlap, wrong clip, changed native library/profile,
controls, rate, length, alignment, observation hash and an existing analysis
directory rejected before WAV decoding. The actual analysis validates all nine
existing native payloads. No new native rendering, build or installation was
performed.
