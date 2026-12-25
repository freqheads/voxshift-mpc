# Detector-band callback comparison

This is a fresh, plugin-specific source-only draft. No compiler, plugin, timing or network operation was executed by this worker. Root owns matching current-wrapper builds, source-specific quality qualification, quiet-window coordination and all execution.

The executable fixture derives from the maintained `tests/rolling110_native_probe.cpp`. Its DSP Lab `measure_batch(callback,0,1)` and actual SDK `processReplacing` loop are unchanged. `probe-extension.patch` records only the absolute host include, static physical-control arguments/validation and accurate extended-fixture schema. `probe-source.json` binds its source. No old research wrapper generator is used, so current minimum-render110 policy remains in the supplied libraries.

Probe invocation, with physical units:

```
PROBE LIB 44100 128 METADATA PITCH FORMANT TIMED DRIVE MODE MIX BYPASS LINK OUTPUT
```

P/F are semitones; Drive/Mix are percent; Mode is0/1/2; Bypass/Link are0/1; Output isdB. The exact native Float mapping remains the original fixture's mapping. Control setters, stdin/planar preparation, metadata and float32 output transport stay outside callback clocks. Every callback and timer overhead stays included; no subtraction or filtering occurs.

`compare_pitch_band.py plan` accepts `--baseline`, `--candidate`, `--probe`, `--build-receipt`, `--quality-receipt`, `--root`, `--output`, `--sdk-snapshot`, and `--remote-adapter`. Root's SDK snapshot must contain the five real SDK Python files under `sdk/scripts`; existing `comparison/rolling100_arm_functional.py::remote_class()` verifies that closure and supplies the known-host-checked SDK Remote. The immutable DSP Lab interpreter must select `a9406cb434876ba8ab3d977e418b573e49b562d4` without editable install. Separate native/device plans bind the appropriate prebuilt binaries and probe. A plan command generates only in-memory procedural diagnostics and provenance; it does not load a plugin or connect.

Root execution command shape:

```
PYTHON compare_pitch_band.py run --plan DEVICE_PLAN.json --target device --quiet-window WINDOW --output FRESH_RESULT_DIRECTORY
```

The adapter connects through existing SDK VerifiedRemote only. It transfers its three explicitly bound temporary binaries, sends only newly generated synthetic float32 stdin, returns synthetic output transiently for finite/digest/untimed pitch checks, and retains scalar JSON. DSP Lab owns local scratch scopes. Exact owned remote paths are registered before upload and removed in `finally`, including partial-upload failures. There is no install, service restart, project, priority, affinity or governor change.

## Predeclared finite cohort

All20 cases use44.1kHz/128frames,242 warmup plus2,048 measured callbacks, six fresh-process AB/BA pairs. Arrays are created before process timing. Stereo recipes are bounded below1FS and never read files or private material.

- Twelve rich harmonic cases:65/90/109.5/110.5/220/800Hz, each Pitch/Formant(-12,+12) and(+12,-12), Transpose, fully wet. Both109.5Hz cases include12kHz and15kHz energy.
-110.5Hz plus12/15kHz, Quantize, Drive100%;220Hz plus12/15kHz, Robot, Drive100%.
- Two silence/recovery cases, at110.5Hz and220Hz, with opposite P/F extremes, leading/middle/final silence and a recovery impulse.
- Rich220Hz with independently seeded stereo noise;12–20kHz sweep plus15kHz tone in Robot/Drive100%; opposite-polarity220Hz in Quantize/Drive100%; one-sided110.5Hz with transients in Robot/Drive100%.

All four target-frequency calibrations(110/400/440/1600Hz) use independent analytic sines, DSP Lab `yin_f0`, the final0.5s,20–3000Hz search,.15 threshold,1e-6 RMS floor and25cent bound. Both channels must pass. All40 plugin untimed preflights then run before any timing. The eight baseline/candidate rich220/800Hz P±12 outputs must pass that same unfitted pitch observer against their analytic target before timing. Boundary/HF behavior remains descriptive and may expose changed eligibility; those cases are never hidden or relabeled as quality passes. Every timed full output digest and final accepted controls must equal its own untimed preflight exactly.

## Reporting policy

Every case separately reports all callbacks including cold, warmup and measured rows. All raw rows/outliers remain. No retries or post-hoc case removal are implemented.

`deadline_count_no_increase_observed` requires the candidate's deadline count to be no greater than the reference for every case/cohort. `comparative_no_increase_observed` additionally requires candidate p99 and maximum wall time to be no greater. Raw paired summaries and each pair's distributions remain visible. These strict descriptive comparisons have no newly invented tolerance or statistical equivalence claim.

Absolute admission remains separate: zero candidate observations at/above128/44100seconds, maximum strictly below that deadline, mean<=2ms andp99<=2.4ms. Failure of any case/cohort remains a failure. Finite back-to-back actual SDK callback observations do not count MPC application's audio-device underruns, prove behavior in loaded projects, or establish a worst-case bound. This20-case static-control fixture does not exercise61 workloads, live automation, presets, Link event semantics, process migration counters, complete suspended state/diagnostics, listening acceptance or physical monitoring delay. Root's separately source-bound functional receipt covers its stated scope only.
