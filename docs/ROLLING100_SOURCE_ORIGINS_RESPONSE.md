# Source-origin rolling response study

The source-origin R4 candidate is **not production qualified**. This study
captures 15 paired inputs in the actual standalone engine and preserves all
original feature-recognition thresholds. One case has a first 96-frame
recognition run confirmed below 5 ms, but later tracking errors prevent calling
that settled output. There is no universal sub-5 ms result or new supported
frequency cutoff.

## Frozen profile and comparison

The exact engine is Agent056's source-origin snapshot
`35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d`.
It uses 1 ms capture attempts, 350 µs model-gain smoothing, adaptive pitch
analysis with provisional evidence, stable channel selection and adaptive
source-cycle transforms. Both target-phase flags are false and the envelope is
`r4SignificantLines`. All audio controls remain explicit: Transpose, Drive zero,
Mix 100%, unity Gain, Link off and Bypass off, with declared Pitch/Formant values.

All eight original [Agent051 cases](ROLLING100_FEATURE_RESPONSE.md) remain an
exact prefix. Their original input bytes, event frames and complete observer
calibration curves match Agent051 exactly. Seven additional cases complete
Pitch = Formant = ±12 at 65, 110, 220 and 800 Hz; the existing 110/+12/+12 case
serves both cohorts. At equal P/F, the envelope ratio cancels algebraically for
retained carriers. This removes that remapping confound, while finite-cycle
capture, model Gain, blends, significance and rounding still matter.

Agent051 used the narrow envelope and residual phase correction. This candidate
changes both the phase policy and the envelope, so their comparison does not
isolate phase as the cause of any response change. The separate
[AM diagnosis](ROLLING100_AM_ENVELOPE_DIAGNOSIS.md) supplies the phase-only
evidence for that different question.

Before compilation, projection calibration or capture, the study froze all
15 input pairs, source/probe hashes, copied settings, the explicit policy and
the adapter's complete local import closure. All ten parent source-header
hashes and the generated probe match Agent056's freeze. Installed noneditable
DSP Lab remains `efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`.

## What the measurements establish

The recognizer is unchanged: rectangular 1/2/5/10/20 ms windows, 12-sample scan
spacing, conditioned target/source projection, target amplitude at least .001
and twice the source band, followed by a 96-frame recognition run. Confirmation
is reported at its actual later endpoint, never at its start. Correct, wrong
source-band, zero and exactly 480-sample delayed controls precede all captures.

Seventy of 75 observer combinations calibrate. The five unqualified combinations
are the 1 ms windows for downshift at 65, 110 and 220 Hz, including repeated
source cases. They cannot recognize even the correct ideal control and receive
no candidate verdict. All wrong-source and zero controls remain unrecognized;
delayed controls never recognize before their known delay.

For equal-P/F cases, the earliest calibrated final-output observations are:

| Source Hz | Pitch = Formant | First recognition ms | First 96-frame run confirmed ms |
| ---: | ---: | ---: | ---: |
| 65 | −12 | 6.75 | None through 60 ms |
| 65 | +12 | 2.00 | 20.50 |
| 110 | −12 | 2.75 | 4.75 |
| 110 | +12 | 6.25 | 33.25 |
| 220 | −12 | 5.00 | 8.50 |
| 220 | +12 | 6.00 | 8.00 |
| 800 | −12 | 3.25 | 5.25 |
| 800 | +12 | 2.25 | 5.25 |

These are conditional band-recognition observations, not complete feature
identity, F0, formant, audibility or latency acceptance. A first short run does
not establish continuing recognition or settling across the observation period.
At 800 Hz, the periodic-only stems confirm at 4.5/3.75 ms, earlier than the full
outputs' 5.25 ms. The unshifted innovation and other changed components prevent
substituting periodic-stem success for final-output success.

Of the original eight cases, 110/Pitch−12/Formant0 first confirms at 5.25 ms;
110/Pitch+12/Formant+12 confirms at 33.25 ms; the other six have no confirmed run
through 60 ms. Agent051 had confirmations at 9 ms for 220/Pitch−12/Formant0 and
10.5 ms for 110/Pitch+12/Formant+12, with the other six unconfirmed. These mixed
changes do not demonstrate a general response improvement.

All 30 captures report zero output queue, retain zero values in the four original
model/history/filter failure counters and preserve all 15 paired prefixes
exactly. Output first differences and first differences above .001 both occur
at sample zero in every pair. Those are transport/innovation witnesses, not
evidence of immediately transformed audio. The reused standalone probe does not
export every newer diagnostic, so these counters are not complete coverage.
Raw output peaks remain unaltered; the maximum is 4.66059 FS. No limiter, fitted
gain/alignment or output normalization was used.

## Post-event tracking failure remains

Before the tag, sampled source estimates are close to 65.0001, 110.001, 220.004
and 800.11 Hz. After the tag, selected source estimates reach **760.166 Hz for
the 65 Hz source** and **182.570 Hz for the 110 Hz source**. The generator still
uses harmonics of the same source fundamental. The retained nonuniform state
observations first exceed 25 cents at event+204 and event+574 samples,
respectively, with bad observations still present at event+2862. These are
sampled diagnostic locations, not exact transition boundaries or independently
selected output F0. The 220 and 800 Hz estimates remain close to their source.

This is a separate adaptive-tracking robustness problem. In particular, the
110 Hz downshift's 4.75 ms recognition run precedes later errors and cannot
qualify sustained transformation. Frequency alone also does not order these
recognition results: 110 downshift confirms earlier than 220. Raising the voice
analysis cutoff is not justified by this study.

## Reproduce and inspect

Use fresh directories and the immutable pinned environment:

```sh
python comparison/rolling100_feature_response.py prepare \
  --candidate-freeze /absolute/source-origin-r4-freeze/freeze.json \
  --policy tests/fixtures/rolling100-source-origins-response-policy.json \
  --output /absolute/new-response-freeze
python /absolute/new-response-freeze/adapters/rolling100_feature_response.py run \
  --freeze /absolute/new-response-freeze/freeze.json \
  --output /absolute/new-response-run
```

`prepare(candidate_freeze, output, policy_path=None)` retains Agent051's
original declaration when `policy_path` is omitted. Explicit v2 loading rejects
duplicate keys, a different recognizer/input recipe, changed original case
prefix, altered event draw order, unreviewed added cases or a mismatched copied
candidate profile before creating a destination. Existing destinations fail.
`fixtures`, `band_observation`, `scan` and `calibration` accept an optional policy;
their defaults retain the original arithmetic and input bytes. `run` reads the
frozen policy, verifies source/probe/adapter dependencies and uses DSP Lab for
transport, disposable audio, projection and provenance. Run the archived adapter
to reproduce a freeze after the working implementation evolves.

[Compact evidence](../evidence/rolling100/source-origins-feature-response058.json)
retains every per-window recognition/confirmation, raw level, capture hash,
calibration control, post-event source range and original-eight comparison.
The complete 85 MB report, frozen runnable sources and 15 passing API/reporting
checks are at `/private/tmp/voxshift-rolling100-058`. An initial compact-report
check compared a header-only parent dictionary with an additional copied,
uncompiled `VoxShift.cpp` entry; it failed before writing evidence. The corrected
check verifies all ten parent header hashes and the probe explicitly. No
capture, source or measurement changed.

No private recordings, native/VST3/MPC execution, CPU timing, listening,
installation or production-default change was performed. Studio remains the
production processor.
