# Adaptive captured-cycle transforms

`RealtimeSettings::cycleTransformMode` selects the rolling research engine's
setup-only transform policy. The default, `CycleTransformMode::fixed2048`, retains
the historical 2048-sample cycle and has exact unfitted preservation evidence.
`CycleTransformMode::adaptiveSourceOversampled` prepares the shared DSP Lab FFT
once and chooses a size for each captured generation:

```cpp
vox::RealtimeSettings setup;
setup.cycleTransformMode = vox::CycleTransformMode::adaptiveSourceOversampled;
vox::RealtimeEngine engine; // Prefer owned storage outside the callback stack.
engine.prepare(48000.f, setup);
```

The adaptive size is the next power of two at least `2 * Fs / capturedSourceHz`,
bounded to 64–8192. The engine's source search is 65–1000 Hz and its prepared rates
are 8–192 kHz. Only size selection clamps roundoff at the source-search endpoints;
this adds no audio filter or output queue. Invalid enum values throw during
`prepare`. Setup is serialized with processing. Neither changing caller-owned
settings afterward nor `reset` changes the selected policy.

Each accepted generation retains its own size. Source capture, positive/negative
spectral packing, inverse synthesis, periodic readers and source-support age
observations use that generation's size, including during blends between unequal
sizes. Control retuning validates both channels before publishing either target.
`RealtimeObservation::phaseTableSize` reports the current accepted size, or2048
before one exists. Reset invalidates generations and does not regenerate FFT/sinc
tables or allocate.

Forward coefficients are normalized to the established common2048 scale
(`FFT * 2048/N`). Inverse transforms restore `N/2048` before the shared `1/N`
inverse. This keeps C1, peak/significance and phase-policy metadata comparable
across generations. Fixed mode keeps the original combined fixed FFT boundary
and does not add identity scale arithmetic. `BasicCycleEnvelopePolicy<Capacity>`
provides bounded storage for larger captured source spectra; the existing
`CycleEnvelopePolicy` alias retains its1023-harmonic domain, while the engine's
`ExtendedCycleEnvelopePolicy` supports4095. All carrier/model/Nyquist policies
remain VoxShift composition decisions.

The source and target arrays, temporary spectra and prepared plan are fixed member
storage. No `new`/`delete` is called while capturing, retuning, reading or resetting
in the tested cohort. This revision increases `sizeof(RealtimeEngine)` from
1,014,472 to2,743,032bytes on the tested macOS ARM64 toolchain, including in fixed
mode. Device memory and CPU acceptance remain required before production use.

## Validation and limits

The reproducible actual-engine check is:

```sh
python tests/rolling100_046_adaptive_transform_integration.py \
  --output /absolute/new/evidence \
  --before /absolute/frozen/pre046/headers
```

Use immutable DSP Lab `efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`. The check
freezes headers, probes, settings and gates before building. Both contraction-off
and fast variants pass60 adaptive capture/size/stereo/fault/reset combinations;
zero C++ allocation/deallocation calls are observed with an exercised hook.
The existing five-rate, six-profile complete-engine streams match before/after
exactly in output, stems and49 observations. A separate ASan/UBSan run passes.
The original detached envelope suite also passes against its historical e6 pin.

A controlled192kHz/65Hz fixture includes a78kHz source harmonic. Fixed2048 folds
its cycle spectrum into harmonic848; adaptive8192 retains harmonic1200 and reduces
the folded amplitude from0.0200037 to about6e-10. An actual rolling render at
Pitch=Formant=-12st places that component at39kHz with amplitude0.0200028; the
fixed render has only about2.20e-5 there. The spurious27.56kHz band falls from
0.001533 to about8.79e-10. These raw projections use no gain, delay, phase or
polarity fitting.

That fixture holds the tracker frequency at the known65Hz truth through a
test-only friend. It validates actual capture/FFT/target/render integration;
it does not qualify pitch tracking. Source oversampling does not establish
instantaneous output Nyquist safety when notes or controls move, independently
selected output pitch, formant quality, transformed-feature response, listening
acceptance, hardware CPU or physical monitoring latency. The production default
and installed plugin are unchanged.
