# Actual MPC callback timing: rolling profiles

The first completed hardware smoke test found a CPU deadline failure in the
earlier shared-pitch rolling profile. A separately frozen follow-up also found
a deadline failure in the guided stereo composition. Both block production
promotion.

The actual ARM64 SDK plugin callback ran on the MPC at 48 kHz with 128 frames,
with two alternating Studio/rolling pairs and 1,024 timed callbacks per run.
The callback deadline was 2.667 ms. Each timed run reproduced its own complete
untimed input/output hashes, settings, control readback, observer and levels.

| Measurement | Studio | Rolling063 |
| --- | ---: | ---: |
| Average callback wall time across the two runs | 0.286 ms | 6.286 ms |
| Largest observed callback | 0.717 ms | 9.280 ms |
| Observed deadline exceedances / 2,048 callbacks | 0 | 1,425 |
| Declared plugin delay | 2,048 samples | 0 samples |

The test used the frozen harmonic110 synthetic workload, Pitch +7, Formant
−3, Drive 0%, Mix 100%, Output 0 dB and Bypass off. Timed callbacks executed on
Cortex-A76 cores 4 or 7 without observed migration. Scheduling, CPU policy,
the MPC application and its project were left unchanged. Normal preemption
and timer overhead remain in the results; no outliers were discarded.

Two earlier smoke attempts failed before transferring or loading test plugins:
the first snapshot omitted an SDK Python dependency, and the second requested
GNU `ps` options unsupported by the MPC's BusyBox. Both failures remain local.
The corrected metadata command uses plain `ps`. A conservative binary-reuse
gate then rejected changed generator provenance, so a fresh complete native
and ARM64 build was used rather than bypassing the gate.

Only temporary synthetic test binaries were sent to the MPC. Synthetic audio
was generated and hashed there; scalar results returned to the Mac. All test
binaries and payloads were removed after successful execution. Private vocals
were neither read nor transferred by this study.

[Scalar evidence and source/binary bindings](../evidence/rolling100/cpu-smoke-root003.json)
retain every pair and callback summary. Raw callback arrays remain in
`/private/tmp/voxshift-rolling100-mpc-cpu-smoke003`. The exact protocol and
limitations are in [the CPU guide](ROLLING100_CPU_DEADLINE.md).

These are standalone SDK-host callback measurements, not measurements inside
the MPC audio application. They establish neither physical monitoring latency
nor transformed-feature response time. Zero fixed output buffering alone does
not establish that a processor can meet an audio callback deadline.

## Guided stereo follow-up

A second prospective one-cell study measured the integrated guided077
composition at the same rate, callback size, synthetic workload and controls.
Its explicit observer v3 preserved the aggregate, analysis reference and both
render-lane snapshots, including settings and frame/rate/reset clocks. Every
timed run again matched its own complete untimed preflight exactly.

| Measurement | Studio063 | Guided077 |
| --- | ---: | ---: |
| Average callback wall time across the two runs | 0.287 ms | 14.688 ms |
| Largest observed callback | 0.715 ms | 20.216 ms |
| Observed deadline exceedances / 2,048 callbacks | 0 | 2,048 |

All measured callbacks ran on Cortex-A76 core 4 with no observed migration.
The temporary test binaries and synthetic payloads were removed. The larger
ten-workload and full matrices remain prepared, not executed; repeating this
known-failing profile across them would not resolve the CPU blocker.

[Guided scalar evidence](../evidence/rolling100/cpu-guided-smoke-root001.json)
contains the frozen source, build, plan and driver hashes. Raw callback arrays
remain at `/private/tmp/voxshift-rolling100-mpc-guided-cpu-smoke001`.

The user's subsequent request prioritizes one phase-safe analysis feed for
stereo recordings of the same voice. The earlier shared profile already used
one pitch analysis; simply averaging L+R can cancel opposite-phase material.
Independent notes in the two channels are a separate capability. Removing
duplicate rendering work and unnecessary analysis is under investigation;
neither CPU improvement nor a replacement production default is claimed here.

## Common tracker with the shared wrap improvement

The next source-bound study used the current common-tracker composition and
published DSP Lab dev13. At 48 kHz with 128 frames, the harmonic110 workload
averaged 6.151 ms per callback; 1,424 of 2,048 callbacks exceeded the 2.667 ms
deadline, with an 8.823 ms maximum. Its paired Studio reference averaged
0.287 ms. All timed output, control and observer values matched each variant's
own complete untimed preflight.

Two new diagnostic workloads then measured the same binaries:

| Common-tracker workload | Average callback | Largest callback | Deadline exceedances / 2,048 |
| --- | ---: | ---: | ---: |
| Silence | 2.134 ms | 2.660 ms | 0 |
| Harmonic800 | 3.008 ms | 3.630 ms | 1,528 |

The inputs exercise different tracker and model behavior, so these differences
do not isolate a component. Comparison with the earlier dev12 smoke is a
separate study and must not be reported as a paired percentage improvement.
All temporary payloads were removed. The prepared ten-workload matrix remains
unexecuted because these results already establish a deadline blocker.

[Common-tracker evidence](../evidence/rolling100/cpu-common-wrap-root001.json)
binds both plans and all raw results. A separate
[qualitative Mac stack profile](ROLLING100_CPU_PROFILE093.md) identifies history
resampling and rolling pitch tracking as the main optimization targets; its
sample percentages are not MPC timing measurements.

## Checked history and tracker-prefix follow-up

The published dev14 revision uses the checked integral-history cursor and
tracker-prefix cleanup, preserving the same plugin source and natural profile.
At 48 kHz/128 frames, harmonic110 averages **4.127 ms** per callback; Studio
averages 0.287 ms. The rolling maximum is 5.649 ms and 1,424 of 2,048 callbacks
exceed the 2.667 ms deadline. Both timed rolling runs execute on Cortex-A76
core 4 without observed migration. Their full outputs, controls and terminal
observer values match their own untimed preflight exactly.

[Dev14 scalar evidence](../evidence/rolling100/cpu-common-history-root001.json)
binds the source, package, build, plan and raw arrays. Owned test payloads were
removed after execution. The larger matrix remains unexecuted because this
representative low-note workload still establishes a deadline blocker. Earlier
revision timings are separate studies; no paired percentage attribution is
claimed. No default or installed plugin was changed.
