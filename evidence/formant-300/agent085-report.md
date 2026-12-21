# Agent 085: bounded normal-I/O onset/clock discriminant

All 16 predeclared pairs completed once with the installed, normally licensed Little AlterBoy VST3 5.5.4.18982 and the newly built B088 control. The fractional-onset matched-carrier test strongly favors an absolute-phase-dependent steady response over a simple onset-anchored shift-covariant response. The full-period controls also expose persistent onset/history dependence, so neither a pure global clock nor a pure onset clock explains this board exactly. This does not identify the vendor algorithm.

## Acquisition and preserved evidence

48 kHz, block 128; fresh process/instance per processor per case; explicit Pitch0, Drive0, Mix100, Linkoff, Transpose, Output0, Bypassoff and Formant±3. All readbacks verified. Candidate Output readback is 0.000000715 dB, the adapter's float mapping. Both reported latency2417 frames. No new impulse was needed because projections use the absolute recording timeline without delay compensation; agent001's existing normal-I/O neutral impulse calibration2419 remains contextual and is not subtracted.

Stereo 250 Hz at -30 dBFS peak; local source phases0/pi2; leading quiet onsets12000,12192,12384,12048 frames (relative shifts0,192,384,48 =0,1,2,.25 periods). Each full recording has192000 frames, each voiced segment96000 frames, with384-frame inclusive linear endpoint ramps. Fixed steady region48000:96000 contains250 exact cycles. Both-channel absolute H1..H8 complex projections, strength-gated phases, raw full-record reference/candidate metrics, steady metrics, source diagnostics and all manifests/audio survive locally.

`probe-config.json` predeclares hypotheses, cases and provenance. `probe.py` owns this plugin-specific experiment and reuses existing run.capture_pair/candidate_host plus DSP Lab archive, harmonic and waveform APIs. Exact hash+controls scanning of old39/reuse-check and agent001 nearzero found no reusable cases. Every completed reference was subsequently checked by DSP Lab's archive validator against current bundle/input/output hashes, controls/readbacks and timing. Every candidate input/output/binary hash and settings/readback were also checked. Successful captures were preserved during analysis-only updates.

B088 binary SHA256: `078780f61411ebdf1cf4345fed50d8c7c848615f6c8769b54b9ed6284f1b6ac4`. Full source hashes, compiler definitions and build provenance are embedded in `report.json` and `probe-config.json`; original build record is `/private/tmp/voxshift-f300-comparators/B088/build-provenance.json`. Vendor bundle hashes match the metadata-only agent086 context. No protected binary/code inspection, licensing analysis or DRM work occurred.

## Predeclared discriminants

For harmonic h and source delay d, the simple onset-clock prediction is `Y_h(d)=Y_h(0)*exp(-i*h*2*pi*250*d/48000)`. Its known source-shift correction is therefore `Y_h(d)*exp(+i*h*2*pi*250*d/48000)`. These rotations are fixed by the source recipe; no phase, delay, gain or polarity is fitted.

The p90/onset12048 source has the same eventual absolute-time carrier as p0/onset12000. Their steady input waveform residual is -303.657 dBFS RMS (tiny floating-point synthesis differences at nominal zeros). A memoryless settled global-clock hypothesis predicts equal absolute output harmonics for those cases. The onset-clock hypothesis instead predicts the shifted p90 baseline. Integer-period onset delays192/384 leave the eventual carrier unchanged and predict invariance under both idealized clocks. Failure there implicates additional onset/acquisition/history state rather than selecting one pure clock.

Reference complex prediction errors below are dB relative to each actual harmonic, channel0; channel1 gives the same observations. H1..H3 are above the declared phase floor for every reference case.

| Reference prediction | F | H1 | H2 | H3 |
|---|---:|---:|---:|---:|
| Global, matched absolute carrier | -3 | -79.98 | -48.75 | -43.59 |
| Global, matched absolute carrier | +3 | -82.07 | -49.69 | -42.96 |
| Onset covariance, phase0, delay48 | -3 | -41.27 | +3.35 | +5.92 |
| Onset covariance, phase0, delay48 | +3 | -43.25 | +2.70 | +6.09 |
| Either ideal clock, phase0, delay192 | -3 | -73.06 | -32.33 | -27.19 |
| Either ideal clock, phase0, delay192 | +3 | -74.13 | -33.08 | -26.47 |
| Either ideal clock, phase0, delay384 | -3 | -44.26 | -1.67 | +2.70 |
| Either ideal clock, phase0, delay384 | +3 | -45.21 | -2.64 | +3.37 |

The phase90 controls confirm the full-period effect: at384 frames, reference H2 relative errors are -2.30/-2.09 dB and H3 +2.95/+2.94 dB (F-3/+3). This is not a phase0-only peculiarity.

After the known source-shift correction, phase0/delay48 H2 phase differences are1.6702/1.5198 rad and H3 differences3.0055/-3.0154 rad (F-3/+3). These are broadly compatible with an absolute-phase-dependent clock response, rather than onset covariance's zero difference. But delay384 still produces H2 phase differences0.8485/0.7524 rad and H3 differences1.4909/1.6648 rad despite two whole input periods. The actual clock state may therefore include acquisition/history offsets. These observations do not locate or specify such a state mechanism.

## Waveform and stationarity checks

Matched absolute-carrier steady reference waveform residuals are -102.807/-96.540 dBFS RMS (SNR67.918/59.297 dB, F-3/+3). Their full-record residuals are -77.073/-79.541 dBFS RMS and include the distinct onsets/startup/tails. For phase0 delayed384, the fixed known-shift steady residuals instead rise to -59.797/-50.057 dBFS RMS (SNR24.908/12.813 dB). Raw full metrics and full known-shift metrics remain separate in `report.json`; no startup exclusion is hidden.

Five consecutive exact50-cycle subwindows show maximum reference relative drift across all16 cases of -97.63 dB at H1, -87.66 dB at H2, and -76.99 dB at H3. The large onset384 discrepancies persist across the measured steady region; they are not artifacts of noninteger projection windows or slow drift in that region.

B088 is a useful strongly source-shift-covariant control: for delay48 its H1 errors range-114.16..-107.39 dB relative and H2-105.98..-94.48 dB; full-period covariance errors are smaller still. Its matched-absolute-carrier steady residual is about-174 dBFS RMS. It does not reproduce the reference's persistent full-period onset dependence.

## Numerical limits and classification

Reference float32 half-ULP RMS diagnostics range-184.95..-182.49 dBFS; candidate-183.60..-182.94 dBFS; input approximately-180.59 dBFS. These are numerical quantization diagnostics, not a measured host noise/repeatability floor. Steady input H3/H5/H7 projection residues are approximately-199/-198/-195 dBFS; even-harmonic residues are below-325 dBFS. Thus the reference onset effects are far above input projection/float32 floors. No new exact repeat was acquired in this bounded16-case matrix; old39's deterministic repeats are historical context only.

Phases are interpreted only at ≥-80 dBFS and within60 dB of the strongest harmonic. H1..H3 qualify at F-3; H1..H4 qualify at F+3. We retain all raw H1..H8 complex values but null weak phase fields. Generic waveform metrics have their own -240 dB floor; explicit additional input-residual diagnostics avoid confusing that floor with an actual residual. Scalar helper logs use a declared -400 dB floor.

Classification: reject exact simple onset shift covariance on this board; reject exact onset-independent global steady invariance on the full-period controls; retain an absolute-phase-dependent clock core with onset/acquisition/history-conditioned state as a research hypothesis. The paired fractional-onset result is strong conditional evidence for the absolute-phase behavior, not proof of a literal global integrated clock. Pure P/M or weak quadratic phase interpolation alone does not specify the additional state. No source/model changes, tuning, new private F300 material, commits or agent spawns were made.
