# Untimed routing/work diagnostic, source preparation only

No compile, fixture generation, render, timing, device call, Git operation or maintained-source edit was performed while preparing these files. The active timing study and its frozen files remain untouched. Execute only after root explicitly closes the quiet window.

The C++ file uses actual `RealtimeEngine`, canonical `rollingSettings()` (requiring its unchanged110Hz gate), public `renderRoute()`, `observation()` and `lastLocalPitchEvidence()`. It contains no tracker or filter implementation and no clocks. The runner uses the frozen `compare_pitch_band.source(case)` without altering a fixture, and verifies the plan's existing generated synthetic digest. It compiles the probe separately against the frozen reference/candidate source directories from build.json, with the same paired-session definitions and immutable dev17 include tree. DSP Lab owns compile/byte-comparison/scratch/provenance.

All/warmup/measured cohorts retain confirmed, eligible, active and below-gate frame counts; selected/confirmed/local/full-range estimate ranges; source-frame indices of first/last eligibility; cumulative and measured-only model/target updates; failure counters; and final route. Range samples are per-frame observations, not independent estimator publications. Compact per-callback rows allow comparison with the already-retained ARM callback index. The full float32 output stream, including warmup, is hashed by DSP Lab and discarded. Generated sample files live only in DSP Lab scratch.

Precise interpretation: source F0 for the failing case remains109.5Hz with the original12kHz/15kHz additions. Eligibility means selected confirmed estimate>=110Hz; it is not proof that the true source F0 is>=110. Carrier/sourceHz is smoothed and is reported separately from selected evidence. Active includes release of a previous correction, so active and eligible need not match. This diagnostic reports bare-engine physical controls; exact0dB gain is1 and may differ by one float ulp from the SDK's normalized-Float0dB mapping. Gain is downstream of analysis; these output hashes are not claimed equal to SDK OWN hashes.

After the quiet window is closed, root may run serially:

```sh
/private/tmp/voxshift-throughput100-final17-pin-env/bin/python /private/tmp/voxshift-pitch-band-cpu/diagnostic/diagnose_pitch_band.py --quiet-window-closed --case rich-109.5-p-12 --case rich-109.5-p+12 --output /private/tmp/voxshift-pitch-band-cpu/diagnostic/native001
```

This is a new untimed diagnostic result, not a rerun or replacement of any frozen timing row. Changed eligibility/model work supports a causal hypothesis for cost differences; it does not by itself explain a particular ARM wall outlier. Native rounding/libm context may differ from ARM; any later ARM diagnostic execution remains root-owned and requires the same frozen recipe/source bindings. No threshold, hysteresis, cadence, fixture or numerical acceptance change is proposed.
