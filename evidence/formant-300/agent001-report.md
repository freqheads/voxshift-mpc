# Agent 001: architecture constraints from normal audio I/O

Objective: identify broad, testable formant architectures, not vendor equations or sonic identity. Existing development captures only were analyzed initially; an explicitly authorized, bounded eight-capture near-neutral experiment was then completed. No new private F300 material, protected code or licensing internals were accessed. No shared source was edited. The reference is Little AlterBoy VST3 5.5.4.18982; DSP Lab and the existing VoxShift reference-worker adapter own hosting/provenance.

## Main finding

A pitch-conditioned clocked linear core plus weak phase-equivariant nonlinear coloration explains the 39-case phase data much better than peak-equivariant resynthesis. Independent output epoch phase alpha and input read phase delta are justified research parameters. The data do not distinguish a global integrated clock from an onset-seeded integrated clock. The existing source-shift cases also change effective input phase, so they cannot isolate clock reset policy.

Let X be the observed complex input H1 and Y_m the output harmonic m. Fitting Y_m=P_m X+M_m conj(X) to phase0/90 predicts the previously unused phase45 as follows (errors relative to the actual harmonic, no gain/delay fitting):

| Formant | H1 | H2 | H3 |
|---|---:|---:|---:|
| -3 | -76.4 dB | -24.2 dB | -24.3 dB |
| +3 | -62.0 dB | -41.9 dB | -26.6 dB |

The simpler direct phase law Y_m(theta)=Y_m(0) exp(i theta) predicts phase45 H2 at -27.8/-32.3 dB error and H3 at -34.1/-30.6 dB (-3/+3). Peak equivariance exp(i m theta) instead gives H2 errors -2.15/-2.35 dB and H3 +2.89/+3.19 dB. The output H2 and H3 therefore mostly rotate with the *input fundamental phase*, not harmonic index. Neutral H2 does follow exp(2i theta), with phase45 error -86.4 dB: coloration and clocked redistribution have distinct signatures.

Adding one e^(2i theta) term to the P/M model and fitting phases0/45/90 predicts the effective -90-degree case (source delayed48 samples) considerably better:

| Formant | H2 P/M only -> plus quadratic | H3 P/M only -> plus quadratic |
|---|---:|---:|
| -3 | -17.7 -> -46.3 dB | -19.2 -> -33.9 dB |
| +3 | -35.8 -> -55.4 dB | -20.1 -> -44.5 dB |

This is development interpolation/extrapolation, not frozen validation. It identifies neither a literal quadratic block nor its position; tracker-state dependence, other weak nonlinear terms and mixtures can have similar signatures. H1 source-shift residual remains -59.5/-47.5 dB relative under that model. There is no exact universal linear operator established.

## Window and motif identifiability

H1..H8 were retained in coefficients.json and phase-laws.json. Reliable simple-law conclusions concentrate on H1..H3 and +3 H4; at -3, H4 is already -87.5 dBFS and H5..H8 are mostly below -100 dBFS. Strong claims from those phase angles violate the existing -80 dBFS phase floor.

The new conditional M/P magnitudes at H2 are -28.4/-34.2 dB (-3/+3), compared with -12.0/-18.4 dB in the old18 archive. The old archive uses -18 dBFS input; the newer board -30 dBFS, a factor3.98 amplitude difference. Onset and measurement protocols also differ. Thus coefficients cannot be pooled as one operating state. Nonlinear contamination is especially material: adding the quadratic phase term reduces the inferred -3 H2 mirrored component from roughly -84 to -99 dBFS.

For a single symmetric real grain window, M/P phases should be harmonic-independent modulo pi, conditional on a fixed linear periodic state. Violations could indicate asymmetry, multiple motifs, read offsets or nonlinear contamination. Here those mirrored components are weak and the linear model is approximate. The data do NOT identify window asymmetry or multiple motifs. Preserve them as fallback hypotheses after testing the independent-clock/read-phase core; do not expand the present grid on that evidence alone.

The earlier 0.25-second subwindow projections cover62.5 input cycles and leak strong harmonics into weak ones. Their apparent H2/H4 drift should not be interpreted as time-varying state. Recomputed five exact50-cycle windows (0.2 seconds each) give H2 maximum relative drift below -90 dB and H3 below -77 dB across the studied phase cases. The one-second phase-law discrepancies are stable, rather than slow settling.

Only alpha+delta is identified by symmetric-window M/P ratio phases; output epoch and read phase require independent dynamical probes to separate. Fixed output latency and downstream filters cancel in M/P; do not use per-case delay or polarity fitting to erase those constraints. A new alpha/delta global/onset clock grid is a useful hypothesis test, not uniquely reconstructed internals.

## Authorized near-neutral capture

Eight fresh instances completed once: neutral impulse plus 250Hz tone at F0, ±.01, ±.1, ±1. Rate48000, block128, Pitch0/Drive0/Mix100/Linkoff/Transpose/Output0/Bypassoff. Tone peak -30dBFS, startup0.25s, two-second voiced section with384-frame inclusive ramps, full four-second outputs retained. Steady projections use frames48000..96000 separately; raw full-record residuals remain in summary.json. Reference impulse delay2419 samples. Per-case manifests retain exact readbacks, complete bundle/input/output hashes, host/tool versions, fresh/reset policy and reported latency. Version metadata is in nearzero/version.json.

Requested ±.01 read back0.0 and were byte-identical to neutral: they do not measure continuity at nonzero ±.01. Both ±.1 and ±1 read back their actual requested values.

| Actual F | H1 phase relative to F0 | H1 gain | steady SNR vs F0 | raw full SNR vs F0 |
|---|---:|---:|---:|---:|
| -.1 | +.54760 rad | +.03339 dB | 5.322 dB | 5.352 dB |
| +.1 | +.45824 rad | -.01692 dB | 6.862 dB | 6.892 dB |
| -1 | +.16695 rad | +.42057 dB | 14.643 dB | 14.672 dB |
| +1 | +.95442 rad | -.53048 dB | .954 dB | .985 dB |

There is sizable phase displacement at the closest actually represented nonzero control .1. This experiment cannot establish the mathematical neutral limit because smaller requested values quantize to zero. A continuous read-phase ramp delta*T*min(1,abs(F)/1 semitone) is defensible engineering regularization; these captures do not establish it as reference behavior. Exact-zero residual entries use a numerical -400dB floor; their huge SNR values are placeholders, not physical estimates. No additional captures are needed for the current model freeze.

## Discriminating future normal-I/O plan

1. Identical long250Hz warmup; transition only input phase to0/45/90/180/270 degrees. Compare complex H1..H4 after a fixed settling interval, with matched abrupt/ramped phase transitions and a phase-unchanged control. Predeclare P/M and quadratic predictions before new acquisition. Polarity reversal separates odd clock response from even coloration.
2. Compare cold onset times separated by non-integral periods but choose source start phase so the eventual absolute-time input waveforms are identical. If late output stays identical, global clock wins; if it retains onset differences, onset/state clock is supported. Existing48-sample shift alone does not provide this separation.
3. Around one common voiced carrier, add/subtract a small quadrature off-harmonic probe at two low amplitudes. Difference matched captures to estimate local periodic direct/mirrored sideband transfer, checking scaling before inferring asymmetric windows or multiple motifs.
4. Keep all full waveforms and one fixed calibration. No per-case alignment, gain or polarity fitting; declared steady integer-cycle projections are explanatory supplements. Use different rates/frequencies only after these narrower hypotheses are discriminated.

The research incumbent and production default remain unchanged. This report provides no perceptual equivalence, supported-rate, automation or hardware qualification claim.
