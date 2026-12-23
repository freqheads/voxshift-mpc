# U6 bandwidth-conditioning study

Bandwidth expansion alone does **not** fix the remaining cutoff amplification.
The 50 Hz candidate retains the original qualified-noise center gates, but the
ratio-2 voiced peak falls only from 4.12380 to 4.00395. Stronger conditioning
loses identifiable formant peaks while retaining large amplification. No
candidate is promoted or integrated into the renderer.

The preceding [cutoff diagnosis](ROLLING100_F2_CUTOFF.md) established that the
U5 early peaks faithfully follow a stable, high-gain transfer. This study changes
that transfer explicitly, rather than changing precision, replay, fixture level
or output limiting. All original U1–U5 results remain intact.

## Prospective design and shared dependency

The [policy](../tests/fixtures/innovation-u6-policy.json) declares one zero-Hz
identity control and fixed additional bandwidths of 50, 100 and 200 Hz. They
retain U5's Burg fit, order 24, W512 symmetric Hann, hop 64, replay 1024,
crossfade 64, reflection limit 0.9995, raw-window eligibility and existing
energy/magnitude rejection thresholds. The source is the original 48 kHz stereo
noise/110 Hz synthetic voice fixture: 96,000 active frames and 48,000 zero-tail
frames, with unchanged samples, gain, RNG ordering and source qualification.

The exact source, adapter, probe, policies, historical evidence and shared-header
hashes were archived in `/private/tmp/voxshift-rolling100-055/freeze001` before
any compilation or candidate capture. There was no result-driven retuning.
The first sandboxed package installation could not resolve GitHub; an approved
network retry installed the exact published commit before the freeze.

All study builds use noneditable DSP Lab **1.2.0.dev11** at
`d533560456ee45ed2e0fec42f0d69d6f63b47753`, installed fresh in
`/private/tmp/voxshift-rolling100-conditioning-pin-env`. Its preceding 30
headers match the earlier installed dev10 package byte for byte. The generic
operation is maintained in DSP Lab's optional
`<dsp_lab/runtime_lpc_conditioning.hpp>` header, with its
[API reference](https://github.com/freqheads/dsp-lab/blob/d533560456ee45ed2e0fec42f0d69d6f63b47753/docs/api/lpc-conditioning.md).

For `gamma = exp(-π * addedBandwidthHz / sampleRate)`, the shared
`expandLpcBandwidth(model, gamma, model)` scales each active coefficient by
`gamma^k`. In exact arithmetic this contracts pole radii without changing their
angles. It does not guarantee rounded-polynomial stability, measured resonance
centers, output amplitude or time-varying behavior. The plugin applies it after
fitting and before replay/publication; numerator and denominator use the same
altered model. It adds no output queue, audio bandpass, normalization or limiter.

## Component API

`VOXSHIFT_INNOVATION_BANDWIDTH_CONDITIONING` defaults to **0**. Its zero path
does not include the new header or add fields to the established settings and
observations. The earlier runtime pin remains sufficient for that path. The
study enables this macro plus the existing Burg and raw-activity macros.

With the new macro enabled:

- Setup-only `InnovationFormantSettings::addedBandwidthHz` is copied by
  `prepare`; its default is zero. It must be finite, nonnegative and yield a
  nonzero radius scale at the valid sample rate. Invalid setup throws before
  changing state. Zero bypasses conditioning and preserves the fitted model.
- `conditionedModels` counts successful nonzero-bandwidth operations before
  replay; `conditioningFailures` counts rejected operations. Failure rejects
  the trial while retaining the held audible model. These counters do not
  classify sonic quality or guarantee successful publication.
- `addedBandwidthHz` and `bandwidthPoleRadiusScale` report the prepared mapping.
  Reset retains it and clears counters; caller mutation of the original
  settings object has no effect.
- Burg reflections, initial fit error and the model's `predictionError` remain
  **original fit diagnostics**. They are not recomputed residual estimates for
  the altered polynomial. `observedResidualMse` uses the actual conditioned
  inverse path. No diagnostic is used for implicit gain normalization.

The helper has fixed storage and no allocation; the component still allocates
history only in `prepare`. No processing-time C++ allocation/deallocation is
observed in the existing lifecycle tests, including their positive hook control.
These hooks do not intercept every C-library allocator. This is detached
component work; no native or concurrent settings API is added to VoxShift.

## Actual results

All values below are unfitted raw production-recipe results. Contraction-off
results retain the same conclusion and are recorded separately in the evidence.
Above-unity output is descriptive; this study does not invent a unity acceptance
threshold or remove amplified samples.

| Extra bandwidth | Ratio-2 noise peak | Ratio-2 voice peak | Qualified-noise literal and warp centers |
| --- | ---: | ---: | --- |
| 0 Hz | 1.094794 | 4.123796 | Pass |
| 50 Hz | 1.062766 | 4.003949 | Pass |
| 100 Hz | 1.029710 | 3.886532 | Fail; missing upper peak |
| 200 Hz | 0.964184 | 3.659045 | Fail; missing peaks |

The 100 Hz ratio-2 candidate loses the selected third noise peak; 200 Hz also
loses the ratio-0.5 first peak. Missing identifiable peaks remain failures under
the original search, prominence and one-semitone rules. The original voiced
source remains unqualified, so none of its rows establishes voiced formant
accuracy. Every voiced row stays in runtime, peak and outcome accounting.

Actual active-bank coefficient snapshots at frames 95,936/96,000 and the early
cutoff reproduce their plain-render audio and terminal counters exactly. Dense
evaluations of `A(q)/A(D)` still find roughly 70–76 dB voiced gains around
9.5–9.7 kHz after conditioning; noise witnesses are around 6 kHz. These are
frequency-local double-precision diagnostics, not certified continuous maxima
or high-precision stability proofs. They show that mild radial damping leaves
the large high-frequency transfer gains largely intact. More damping is not a
supported next step when it already removes identifiable formants.

All four U6 profiles pass the unchanged lifecycle, multi-rate/partition safety,
neutral Float identity and held-source oracle contracts under both compiler
recipes. All ordinary replay/audio/conditioning failures are zero. U1–U5 output
hashes, original terminal statistics and metrics are exact. Macro-enabled zero
bandwidth also reproduces U5 audio and old statistics exactly. The original
aggregate functional outcome remains false because it still includes failed
historical controls.

Independent checks verify 160 actual bank mappings, original fit metadata,
copied settings, five-rate radius mappings, reset behavior and rejection of
four invalid setups. Injecting a nonfinite scale rejects new trials while
holding the current model; restoring it recovers. All 18 verification predicates
and four U6 evidence tests pass. Passing evidence-integrity checks does not turn
the failed spectral/transient outcomes into production acceptance.

## Reproduction and retained records

Use fresh directories and the immutable study environment:

```sh
/private/tmp/voxshift-rolling100-conditioning-pin-env/bin/python \
  comparison/innovation_formant_study.py prepare \
  --policy tests/fixtures/innovation-u6-policy.json --output /private/tmp/NEW-U6-FREEZE
/private/tmp/voxshift-rolling100-conditioning-pin-env/bin/python \
  comparison/innovation_formant_study.py run \
  --freeze /private/tmp/NEW-U6-FREEZE/freeze.json --output /private/tmp/NEW-U6-RUN
```

The adapter keeps the older default U2 command and historical pin semantics.
Original historical freezes require their archived exact sources; their hashes
are not rewritten to accept this new source. A separate default-macro compile,
settings/analyzer readback and lifecycle run against the historical e6 package
pass. The held-source oracle retains its original known polynomial to validate
the shared filters; actual conditioning is checked separately on fitted banks.

- [Source/settings freeze](../evidence/rolling100/innovation-u6-freeze.json)
- [Compact outcomes and verification](../evidence/rolling100/innovation-u6.json)
- Full report: `/private/tmp/voxshift-rolling100-055/run001/summary.json`
- Exact source archive: `/private/tmp/voxshift-rolling100-055/freeze001/sources`
- Independent verification: `/private/tmp/voxshift-rolling100-055/verification.json`

No audio is retained by the study. There is no engine/native/VST3 integration,
natural-vocal, listening, CPU, hardware or transformed-response timing claim.
The consumer dependency pin, production default and installed plugin are
unchanged. The remaining transfer-design problem requires a different bounded
study; this fixed experiment is complete.
