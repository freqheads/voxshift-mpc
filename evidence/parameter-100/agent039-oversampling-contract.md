# Agent039: conditional oversampling boundary

Recommendation: defer implementation until agent038's own-law alias screen has
an adopted gate and actual results; if it fails, add one fixed-factor FIR rate
pair to DSP Lab and compose Drive locally. No render, PCM, build, test or pin
change. Existing spectra neither isolate alias energy nor select a factor/filter.

The runtime reference has no oversampler; `rationalDrive` is not antialiased.
Consumer docs/requirements retain pin
`63643e8aa908042e96864ad5cbc1815e4a34211c`; the installed skill's newer runtime
reference does not establish this pin's API. No shared-runtime draft upgrade.

Small proposed contract, only after the gate establishes need:

- `FirOversampler<T,L,Nu,Nd>`: fixed storage; off-audio
  `prepare(upCoefficients,downCoefficients)`, `reset()`,
  `process(input,shape)->T`, `latencySamples()`. T is float/double; L is the
  measured integer factor. No allocation, locks, exceptions or filter design
  during processing.
- Each base sample expands at phase zero followed by L-1 zeros; causal up-FIR
  runs, `shape` is invoked exactly L times chronologically, then down-FIR.
  Decimation retains phase zero. Coefficients run newest-first; up DC sum L,
  down DC sum 1. Freeze coefficient hashes, passband ripple/edge, stopband
  edge/attenuation and base rates; no silent redesign.
- Require symmetric odd FIR lengths and integer base delay
  D=(Nu+Nd-2)/(2L); reject nonintegral configurations before rendering. Reset
  zeros both histories and phase; prepare/rate change resets while stopped.
  Channels own histories; callbacks cannot change cadence.
- T also selects coefficient/state/accumulator precision. Preserve production
  contraction/operation order; no hidden fast math, clipping, normalization,
  denormal flush or NaN repair. Finite inputs/coefficients are preconditions;
  the consumer owns containment and its existing denormal environment.

VoxShift owns the shaper, bias/gain/blends, mapping and control interpolation:
advance the current 10 ms smoother once per base stereo frame and explicitly
hold it across L substeps initially. Keep the 10 Hz blocker at base rate after
decimation. Keep histories advancing through Drive0/bypass. Extra D requires
aligned dry/neutral/bypass paths and host reporting; 2048 latency and neutral
transparency cannot be assumed. Any changed interpolation/latency is a new
candidate requiring alias, transition and native qualification at raw levels.

SHA256 source bindings:

- VoiceEngine.h: `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- agent038-alias-audit.md: `01a6f2ee12a36cafa77d1544804193a7986422c9b91b469adb08cd86a78f28f4`
- docs/DSP_LAB.md: `f0925f252351fc1a40171a64a93eb242e3a65d96bdbbf3b5ac4e63e93bd51c49`
- requirements-dsp-lab.txt: `e2cb3244fa00dc3eb1669dba17b6d2e26498d5993033f22eb7ffb5f141ab0d16`
- installed skill docs/RUNTIME_DSP.md: `256280bc5e30af9c11afac30ed96ee625c79e8dab3b8eb10ef0631c973d52bc0`
