# Blocked rolling pitch analysis

This development candidate reduces repeated work in the common rolling
renderer’s pitch tracker. It groups eight consecutive samples’ difference
terms before updating compensated totals. It keeps the current analysis
window, lag range, estimate clocks and stereo analysis policy. It adds no
audio output queue and does not shorten pitch acquisition.

The ordinary build still selects Studio. This candidate needs complete
signal, format, callback, response and listening qualification before default
promotion. Successful compilation or a zero latency field is insufficient.

## Selection and shared API

`VOXSHIFT_RESEARCH_PITCH_BACKEND=6` selects:

```cpp
using PitchTracker =
    dsp_lab::runtime::experimental::BlockedRollingYin8;
```

The original shared implementation was published in DSP Lab commit
[`f3918c06f135b2a4a621f492a584627b6115c55f`](https://github.com/freqheads/dsp-lab/commit/f3918c06f135b2a4a621f492a584627b6115c55f)
(`1.2.0.dev32`). Its [API reference](https://github.com/freqheads/dsp-lab/blob/f3918c06f135b2a4a621f492a584627b6115c55f/docs/api/blocked-yin.md)
documents that study's configuration, units, storage, error handling, reset,
moves and floating-point assumptions. The current requirements instead pin
[`8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec`](https://github.com/freqheads/dsp-lab/commit/8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec)
(`1.2.0.dev36`), adding an exact-zero history shortcut and explicitly optional
estimate grids. Its [current API](https://github.com/freqheads/dsp-lab/blob/8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec/docs/api/blocked-yin.md)
retains the original `prepare(config)` schedule. Historical results below keep
their original pin; they do not automatically qualify changed grids.

The VoxShift selector number is local policy. It is not a new shared
`RollingYinBackend` enum value. Existing tracker aliases retain their identities.
The blocked class exposes `blockSize == 8`,
`preservesAccumulatorSequence == false`, and `compiledLaneCount()` rather than
the older backend/replay/pending traits. AArch64 uses four lanes; other targets
use its scalar implementation and need separate performance measurements.

Use the complete retained candidate composition. It requires common rolling,
runtime profile 3, paired real transforms, cached read sessions and startup 1.
The tested composition also enables crossing-result snapshots. Studio and
guided rolling cannot select this backend. There is no runtime quality menu,
new host parameter or saved-state field.

After the ordinary [build setup](BUILD.md), this native-only developer command
uses the [complete compiled composition](../research/blocked-pitch/qualification34/composition.json)
through DSP Lab’s existing SDK builder:

```sh
python - <<'PY'
from pathlib import Path
import json
from dsp_lab.cpp import run_mpc_build
from dsp_lab.provenance import toolchain

root = Path.cwd()
assert toolchain()['source_commit'] == '8ab2dd68f2c4a01ec5f209355d6c2ea31759b7ec'
definitions = json.loads((root / 'research/blocked-pitch/qualification34/composition.json').read_text())
result = run_mpc_build(root, [str(root / 'plugins/VoxShift'), '--target', 'native',
    '--toolchain', 'gcc', '--no-presets', '--no-ui'],
    extra_flags=[f'-D{name}={value}' for name, value in definitions.items()])
raise SystemExit(result or 0)
PY
```

This creates a local verification library. Follow the separate
[installation guide](INSTALL.md) for deployment; the command does not qualify
callback headroom or sound.

Preparation allocates the tracker’s private histories outside processing.
Chronological pushes, queries and reset use that retained storage. Callers
must serialize preparation, processing, reset, moves and destruction; the
tracker does not create processing threads. VoxShift retains its existing
analysis conditioning, confidence decisions, control mapping and audible DSP.
The analysis band remains 80 Hz–10 kHz. The earlier
[70 Hz–15 kHz detector-only trial](../evidence/pitch-analysis-band/REPORT.md)
failed its callback gate and remains rejected; neither band filters the audible
output.

## Numerical and timing contract

Every eight accepted samples, the shared tracker forms incoming and outgoing
positive block sums and applies two compensated updates per lag. Queries
between block boundaries reconstruct the surviving oldest tail and newest
head from retained samples. An estimate therefore uses the newest configured
window rather than waiting for the next block boundary.

Grouping changes floating-point rounding. This is deliberately a bounded
numerical candidate, not an exact accumulator refactor. Complete output,
quiet cancellation, high-frequency response, pitch estimates, controls,
automation, stereo, silence and reset still need their existing checks.
Cross-role bit equality is descriptive. Each role’s own replay and timed
output-to-preflight identity remain exact requirements.

At 44.1 kHz the tested tracker uses a 704-sample window, lags 45–678 and 1,383
required history samples. It publishes at readiness and then every 29 samples.
VoxShift’s existing confirmation policy still requires two stable estimates.
The eight-sample update grouping changes neither history nor confirmation.
Zero queued audio, first pitch acquisition, transformed response, callback
execution and physical monitoring delay are different measurements.

The MPC callback target is 128 frames at 44.1 kHz:
`128 / 44100 = 2.902494331 ms`. Every cold, warmup and measured callback counts.
The earlier snapshot candidate’s two cold deadline misses remain failures;
this candidate must earn a new source-bound result without retrying that study.

## Completed scope

The [completed qualification bundle](../evidence/blocked-pitch/qualification34/README.md)
retains source and artifact identities, scalar results, failed setup attempts
and the independently reviewed format recovery. It is separate from callback
and response acceptance.

The initial directed tracker and bounded complete-engine studies pass their
declared numerical gates under production and disabled contraction. These
used an explicit experimental overlay and do not substitute for the final
published-package SDK qualification.

The published candidate built for native macOS and MPC ARM64. Metadata retains
thirteen parameters and seven programs. Twelve source-bound native/A55
member witnesses compiled. The first actual native study ran ten processes:
baseline and candidate twice each under both arithmetic settings, plus one
forced-allocation control per setting. It passed actual-member type, clocks,
listed state, reset/storage, finite output, exact own replay/raw dry and the
unchanged numerical limits. Ordinary processing/reset made no observed C++
allocation or free calls; the positive controls detected their allocations.

An independent retained-artifact audit passed 1,199 checks across 135 inputs.
It did not rerender deleted streams. The first driver launch had a Python
syntax error before imports or DSP execution; that source-preparation failure
is retained separately from the successful actual study.

The full native signal cohort has since passed: 80 captures over 20 cases,
12 independent stereo pitch checks, unchanged numerical/spectral limits and
all 20 historical reference bridges. The baseline-to-candidate streams pass
their numerical gates in all cases; 18 happen to be byte-identical. An
independent audit passed 5,478 checks, including all 183,200 untimed callback
rows and the actual source, library, controls, FP and cleanup bindings.

The consumer compile guards pass nine checks. The established Studio
preservation suite also retains exact output in all three formant profiles
under both production and disabled contraction: six comparisons of 4,320,040
bytes per variant. These checks qualify the tested dependency integration;
they are separate from rolling CPU or sound acceptance.

The same ten-process member study also passes on the actual MPC ARM64 target.
It verifies the active four-lane tracker, state, clocks, reset/storage, allocation
controls, unchanged numerical limits, exact own replay/raw dry and all six
transferred binary hashes. Owned remote and local scratch were removed.

Local VST3 validation passes the compiled adapter cohort and all six host
methods, including state, programs, Link, mono negotiation and visible editor
feedback. It retains 35 complete native/VST3 waveform comparisons, 8,192 exact
callbacks and 4,276 editor gestures. The first GUI attempt was blocked by the
macOS sandbox; its unchanged worker passes with desktop access. Both contexts
are retained, with identical source and binaries.

Local vocal preservation also passes: six development clips at nine settings
produce 54 comparisons and 108 exact own-replay pairs. All unchanged numerical
and spectral gates pass; the largest sample difference from the prior rolling
build is `1.1920928955078125e-7` FS. This compares two rolling builds and does
not establish natural pitch/formant ground truth or listening acceptance.

Private recordings and generated vocal renders stay on the Mac. Device tests
use generated synthetic inputs only; no installation or MPC restart is part
of qualification.

## MPC callback result: rejected for promotion

The [stopped-cohort report](../evidence/blocked-pitch/device34/README.md)
retains all 27,480 timed callback rows, six paired runs, source identities,
untimed cases and verified cleanup.

All 80 fresh MPC signal preflights pass their declared numerical, spectral,
historical-bridge and 12 stereo-pitch checks. The first timing case, a 220 Hz
source with Pitch −12 and Formant +12, then completes all six alternating
baseline/candidate pairs before triggering the prospective stop rule.

| Wall time, including startup | Prior snapshot build | Blocked tracker |
| --- | ---: | ---: |
| Mean | 1.048202 ms | 1.192825 ms |
| p99 | 1.190609 ms | 1.354529 ms |
| Maximum | 1.901998 ms | 5.430950 ms |
| Deadline misses | 0 / 13,740 | 5 / 13,740 |

All five candidate misses occur in warmup callbacks 11–15 of the sixth pair.
They also exceed the budget on the process-CPU clock. All five have recorded
entry/exit CPU IDs `0/0`; callback 16 observes `0/4`. These endpoints do not
establish an operation, clock-rate or scheduling cause. The measured section
has zero misses in 12,288 callbacks, but its p99 and maximum also regress
against the paired baseline. The other 19 cases remain untimed. No retry or
complete-cohort CPU admission follows from the process exiting successfully.

The earlier [65 Hz one-miss result](ROLLING_LATENCY_ROUND2.md#next-measured-callback-comparison)
used another candidate and timed only the 2,048 callbacks **after** each run's
242 warmup callbacks. Its one miss in 12,288 measured callbacks does not supply
startup timings. That dev22 run's maximum was 2.907132 ms, 4.638 microseconds
above the deadline. The later dev23 exp2-cache run also retained one measured
65 Hz miss, with a 2.917333 ms maximum. The Blocked34 run's five misses are all in startup
on the new 220 Hz test. These counts describe different workloads,
implementations and timing scopes; they are not a progression from one to five
on the same test. The current paired result is nevertheless a regression
against its own baseline, so the blocked tracker is not promoted.

## Native response diagnostic

A later [practical lifecycle diagnostic](ROLLING_PRACTICAL35.md) separately
completes 15 paced SDK scenarios per build. Its continuous-processing misses
show that the later paced result cannot be treated as startup-only. The prior
prospective rejection and all its untimed cases above remain unchanged.

The [response records](../evidence/blocked-pitch/response34/README.md) preserve
all case/window verdicts, calibration failures, actual process exits and
cleanup, with [archived source recipes](../research/blocked-pitch/response34/README.md).

The production-contraction response study completes 90 synthetic cases and
540 captures. All 360 own-replay comparisons preserve complete output, ten
stems and node traces exactly across 128/1/37/511-sample tick groupings. Paired
prefixes remain exact, ordinary failure counters stay zero, and generated
audio scratch is removed. Disabled-contraction response and the separate
routing action have not run in this study.

The known-octave tag observer calibrates independently at each rate: 97 of
105 windows qualify at 44.1 kHz and 97 of 105 at 48 kHz. All 16 unqualified
windows retain null candidate verdicts. The following ranges use each cold
case's earliest sustained-confirmation endpoint across its calibrated windows;
they are descriptive best-window observations, not an amplitude/phase or
arbitrary-formant settling metric.

| Cold-onset tagged cases | Confirmed cases | Confirmation range |
| --- | ---: | ---: |
| 44.1 kHz | 5 / 6 | 10.884–28.844 ms |
| 48 kHz | 6 / 6 | 11.250–30.250 ms |

The remaining 44.1 kHz cold case is unconfirmed within the declared scan.
Every tagged pair has an immediate first output difference; that observation
does not demonstrate immediate transformation. Raw output peaks reach
4.663147 FS without normalization. This study does not establish universal
sub-5-ms transformation, independent output fundamental, arbitrary formant
settling, physical monitoring delay or listening acceptance.

The blocked tracker remains opt-in research. Studio remains the ordinary
default. Listening and unvoiced-Formant behavior also remain unresolved for
production promotion.

The subsequent [Opt40 synchronous optimization](ROLLING_OPT40.md) evaluates
agreement-value memoization and paired-FFT mirror indexing with independently
bound output and deadline gates. Its preservation passes do not supersede any
of the failed historical timing or response results above.
