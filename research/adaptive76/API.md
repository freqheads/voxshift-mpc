# Adaptive76 diagnostic adapter API

`diagnose76.py` is VoxShift-specific experiment composition. It uses DSP Lab
`audio_workspace`, `run_case`, `provenance.sha256` and `write_json`; its existing
VoxShift dependency adapter verifies compiler dependencies. No generic host,
JSON parser, workspace manager or DSP block is copied into VoxShift.

`prepare --shared-install PATH --output FRESH_PATH` validates the complete75
plan/result and31-fixture subset, reproduces75's exact16-file candidate source,
19-file framework and66-header composition, and writes a finite JSON plan.
It neither compiles nor executes either C++ program. The historical composition
remains64 runtime58 headers, parabolic316 and residualba56, each from a fresh
published installation. Merging the shared PR does not upgrade this experiment.

`execute --plan PATH --reviewed-plan-sha SHA --output FRESH_PATH` checks all bound
sources and the exact plan SHA before any build. It builds the unchanged75
probe and the replay adapter for ordinary and disabled contraction. All31
fixtures run once under each policy, with no favorable retry. Scalar reports
are checkpointed after each build and case. A source/protocol/reconstruction
failure stops with an incomplete result and a failure record. Alternative
score refusals remain ordinary descriptive outcomes.

`replay76 RATE MINLAG MAXLAG WINDOW CAPACITY TRACE CURVES QUERIES OUTPUT`
consumes native-endian local files. This ABI is private to this diagnostic:

| File | Shape and meaning |
| --- | --- |
| TRACE | Original complete `frames ×227` Float64 matrix; column7 is the actual filtered/reference-selected analysis feed |
| CURVES | Original records: three UInt64 clocks followed by `maximumLag+2` Float64 curve values |
| QUERIES | `proposals ×28` Float64 fields, named by Python `QUERY_FIELDS`; all inputs are finite and integral fields are checked |
| OUTPUT | `proposals ×290` Float64 fields:16 prefix, seven22-field score groups, four six-field quarters,32 three-field energy/error contributions |

Native-endian transport is only between the frozen local Python/C++ binaries.
It is not a portable archive format. No truth, source-event time, new pitch
decision or reference-plugin result is sent to replay. Full arrays are scratch.

The replay ring uses `DelayLine<double>(0.)`, the original capacity, and the
shared `WindowedSincReader<double,16,256>`, cutoff1 and linear phase interpolation.
It writes each accepted `analysis_selected` sample before reading:age1=current.
All actual sinc taps must be written and inside the original ring. Neither
reset zeros nor clamped coordinates substitute for evidence. Callback-shaped
128-frame denormal scopes and RNE checks mirror the original probe. The scorer
uses the same ordinary double sums and common `2*referenceEnergy` denominator.
No gain fit, normalized waveform, output queue or additional readiness exists.

Independent earliest reconstruction scans the same complete curve and uses
the literal policy:confidence0.90, minimum-gap0.01, original trough eligibility,
zero displacement when `a-2*b+c <=0`, first-lag lower displacement bound
`min(-0.5,max(-1,rate/1000-first))`, otherwise−0.5, upper displacement0.5,
then physical period clamping to `rate/1000..rate/65`. These are frozen75
settings, not parameters estimated by the diagnostic. It requires exact lag,
period, frequency and confidence equality with the producer's earliest snapshot.

Original32 reconstruction requires bit equality of the five shared score fields,
status, completed pairs, actual requests/successes and tap-age extrema. A mismatch
raises an error before alternatives are emitted; it is never tolerated or fitted.
The existing tracker trace, curve, guard and metadata archive bridge is also exact.

`SCORE_FIELDS` explicitly record raw energy, energy/pairs, both energy predicates,
two separately labelled hypothetical keep decisions, actual read counts,
completed pairs, periods, offsets and support extrema. Shared statuses0..5 are
`usable`, `invalidArguments`, `readFailure`, `nonfiniteSample`, `numericalFailure`,
`zeroReferenceEnergy`; diagnostic status6 means an offset period lies outside
65..1000Hz. Original/nested/contiguous comparisons do not add that restriction.
Failed score fields remain NaN in temporary binary transport and become JSON
null in scalar reports. They never become zero errors or usable evidence.

The analogous RMS predicate is `E > pairs*1e-10`; the separate literal32 sum
predicate is `E >32*1e-10`. Both retain normalized-short floor1e-6 and factor4.
The original32 result applies its literal unchanged code and must reproduce
the actual keep/veto exactly. Alternative predicates are descriptive only.

The Python adapter categorizes each actual proposal against authored current
truth with the unchanged35-cent limit. A false-veto label means the proposed
long period is correct at that source frame and the restored earliest period
is wrong; it does not certify the whole changing history as stationary.
The retained support interval is expressed in source-frame coordinates, and
the recorded authored events inside it are annotations. Analysis filtering has
memory, so event inclusion is not a filtered-stationarity certificate. No
independence assumption or calibrated statistical confidence is claimed.

Bounds are explicit before execution:62 tracker captures,62 replays, four
builds,48,488 proposals; maximum4096 queries and128000 frames per case;
900 seconds overall,90 seconds/build,30 seconds/capture and60 seconds/replay.
The case report retains at most two witnesses in each of four fixed categories
(eight total), each with32 age-contribution rows. The runner closes memory maps
and exits its DSP Lab workspace on success or failure. Partial scalar outcomes,
hashes and errors remain; completed dense scratch is removed.
