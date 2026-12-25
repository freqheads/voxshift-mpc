# Experimental FFT pitch callback study

The FFT pitch candidate failed the complete callback gate at 44.1 kHz / 128
frames (2.902494331 ms). It completed two of the twenty frozen cases, six
alternating AB/BA pairs per case, then stopped after the 110.5 Hz upshift.
Eighteen cases remain untimed. No default, installation or production
qualification follows from this run.

| Case | Candidate mean | Candidate p99 | Candidate maximum | Candidate misses | Reference misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| 220 Hz, Pitch -12 | 1.860827 ms | 2.164295 ms | 2.276817 ms | 0 | 6 |
| 110.5 Hz, Pitch +12 | 2.078388 ms | 2.387832 ms | 8.285034 ms | 3 | 2 |

These are all-callback wall distributions, including 242 cold/warmup and 2048
measured callbacks per process. All three candidate misses are cold: pair0
callback11, 8.056945 ms wall / 7.798875 ms process CPU; pair4 callback11,
8.285034 / 8.287417 ms; pair4 callback12, 7.868231 / 7.850208 ms. CPU endpoints
were 0→6, 0→0 and 0→0 respectively. These endpoints do not establish a
scheduling cause. Measured-only cohorts have zero misses on both sides; that
does not erase cold failures. The 110.5 Hz candidate also exceeds the 2 ms
mean target, and its warmup p99 exceeds 2.4 ms. It costs more than the reference
in steady processing, so the successful first case is not an overall CPU win.

All 60 fresh native preflights and all 60 fresh actual-MPC preflights passed:
20 unchanged unfitted scalar/local/complete-band/quiet-HF/applicable harmonic
checks, 12 independent output-pitch gates per platform, complete own output/
control/FP metadata, calibration controls and exact old17→new-reference
bridges. The alternate candidate is not required to be bit-exact to the old
reference. All 24 timed records retain their own preflight output/control
identity. The independent raw audit passed 2630 checks with zero mismatches
across 54960 timed and 137400 untimed rows.

The trial changes only the prior full26 composition's pitch backend2→3 and
batched startup1→0. Double input/history, window704, last interpolation lag679,
required history1383, FFT2048 and 29-sample estimate cadence remain explicit at
44.1 kHz. It retains the original 80 Hz–10 kHz detector filters, 65–1000 Hz
search, confirmed110 Hz render gate, full audible bandwidth and zero output
queue. Shared pin: `000e7576c145216fbe9337f85f4b565112726754` (dev27).
The curve remains an uncertified diagnostic opt-in; passing finite output
checks is not a mathematical approximation certificate.

Both SDK targets built. The actual-engine fixture passed 5078198 checks per
variant, with no processing allocation/free; all three compile-guard methods
passed. A separate owner lifecycle probe passed 46 checks per contraction mode,
including failed setup preserving prior state and allocation-free tested hot
paths. Shared package tests, installed headers/examples and API docs are bound
separately. A source-only plan command timed out before any render or plan
write; that attempt is retained. No successful audio/timing case was retried.

Raw timing/metadata reports remain locally hash-indexed. Generated synthetic
audio and exact owned remote binaries/metadata/directory were cleaned by the
existing harness. Private vocal validation was not run for this rejected
candidate; no private recordings were transferred. Retain the unchanged vocal
recipe as unexecuted source, without opening its manifest. Zero queued audio,
pitch acquisition, transformed response, callback compute and physical
monitoring delay are separate. These SDK timings do not count installed MPC
app/audio-device underruns and are not a worst-case execution-time proof.

[Per-case and pair distributions](per-case-callbacks.json) ·
[all misses](all-misses.json) · [neighboring rows](miss-excerpts.json) ·
[independent audit](audit/audit-result.json) ·
[native quality](native/quality-scalar-summary.json) ·
[MPC quality](device/quality-scalar-summary.json) ·
[source recipes](../../research/fft-pitch-runs/README.md) ·
[API and consumer policy](../../docs/FFT_PITCH_BACKEND.md).
