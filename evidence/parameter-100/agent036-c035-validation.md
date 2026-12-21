# Agent036: actual C035-r2 Drive validation and recovery

Retain C035-r2 as an exploratory candidate; do not promote it. Actual native
audio confirms the declared common Drive law and improves relative taper,
high-level compression and all eight natural-anchor shape comparisons. The
unchanged neutral offset, several absolute-level regressions, high-input even
harmonic deficit and shorter recovery prevent a general fidelity verdict.

The root-verified baseline has338 retained outputs; C035-r2 has44 outputs,
40 logical rows and zero unavailable states. The26 matched Drive rows cover
all seven D220 settings0/5/10/25/50/75/100, each at-30/-18/-6dBFS input peak,
seven H125 settings and four anonymous natural anchors at retained0/50/100.
No natural results exist at the other four Drive positions. All physical
controls and existing raw/fixed feature comparisons reproduce. The20 own-native
physical-Drive0 WAV sentinels remain equal to the frozen native baseline.
This functional sentinel imposes no LAB bitidentity target.

The existing analytic settled220Hz model agrees with actual C035-r2 across
all21 D220 Drive/level cases: maximum H1 error0.00000144dB, stereo RMS
error0.00000146dB, existing-prominence-union H2..H8 magnitude error0.00000830dB
and jointly prominent H2/H3 relative-phase error0.0000466degrees. Weak raw
projections stay local. This validates the settled source-law prediction;
it does not validate analytic prediction of startup, recovery or natural audio.

Across the18 nonzero D220 cases, H1 Drive-increment RMS error falls from
2.561 to0.588dB. Across all21 cases, absolute H1 RMS error changes only
2.668→2.597dB and left-channel absolute RMS error2.591→2.576dB. Absolute H1
improves in4/18 nonzero cases;14 worsen. The approximately2.7dB neutral
difference is preserved and separately visible. At Drive100, the high-input
H1 output/input slope improves from0.18484 to0.01154 versus LAB-0.00463.
This is a change in compression, not a fixed output pad.

Harmonic tradeoffs remain. At Drive100, H2 is-26.91/-32.85/-44.56dBc versus
LAB-24.83/-23.68/-22.17dBc. The high-input even-harmonic deficit worsens.
At Drive50/-30dBFS, H3 excess decreases from-29.87 to-47.74dBc, while LAB
remains-88.82dBc; H2 becomes weak at-41.51dBc versus LAB-31.91dBc.
At Drive100/-18dBFS, H3 improves from-14.38 to-10.66dBc versus LAB-10.67dBc.
All H2..H8 union/unilateral gaps and higher H9..H32 masks remain visible.
At Drive100, qualified H2 relative-phase differences are-19.33/-13.39degrees
at low/middle input, while H3 remains about-5degrees. No weak high-input H2
phase or new phase tolerance becomes a pass.

Natural fixed-neutral-time shape RMS errors, baseline→C035-r2 in dB:

| Anchor | Drive50 | Drive100 |
| --- | ---: | ---: |
| D001 |1.850→0.741|1.551→1.159|
| D002 |3.947→2.304|1.797→1.060|
| D003 |3.256→1.535|1.182→0.949|
| D004 |1.982→1.224|1.711→1.061|

These existing shape diagnostics profile one band-level offset; the unfitted
levels remain separate. At Drive50, natural absolute RMS differences worsen
for every anchor, reaching1.83..3.74dB across channels. At Drive100 they
improve to2.86..3.24dB, with residual error. All26 rows, startup and tails
included, have zero samples at/above unit full scale. Maximum sample peak rises
from0.89887 to0.91244 (minimum headroom0.926→0.796dB); this is no true-peak,
alias or CPU qualification.

Recovery uses the unchanged source: forward5ms amplitude ramps begin at
source frames60000 and108000, with onset12000 and offset156000, at48kHz/128.
One baseline neutral offset is added once: LAB2419 frames and both native
processors2048. Every recorded sample remains in a fixed10ms source-time
timeline locally, including negative-time startup and the complete tail.
Landmarks use trailing10ms RMS/H1..H8 observations ending10/25/50/100/250ms
after each declared event; original final400ms plateaus stay unchanged.
No per-case alignment, gain fit, adaptive window, exclusion or pass limit is
introduced.

At Drive100, offset-recovery channel0 RMS in dBFS is:

| After source offset | LAB | Baseline | C035-r2 |
| ---: | ---: | ---: | ---: |
|10ms|-19.86|-27.86|-43.99|
|25ms|-36.09|-36.05|-52.17|
|50ms|-43.66|-49.69|-65.82|
|100ms|-54.70|-76.98|-93.11|
|250ms|-62.81|-158.84|-174.97|

The candidate's quieter, faster recovery increases the reference tail gap.
Across all seven Drive settings and both ramps, the25ms RMS observations sit
0.029..0.098dB below the final plateau for C035-r2; LAB is0.046..0.155dB
below. These are observations, not fitted settling times. A10ms window has
only2.2cycles: envelope changes and phase weighting contaminate transient
harmonic estimates. Fixed neutral timing cannot remove frequency/group-delay
differences. Retained pre-onset LAB RMS spans-49.15..-64.51dBFS across Drive,
while C035-r2 is below-177.9dBFS; startup/noise provenance and timing therefore
limit attribution of early distortion or an attack constant. No control
automation, descending-level hysteresis or listening claim is made.

Reproduce with the pinned interpreter:
`/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent036_analyze.py`.
The compact JSON preserves absolute levels and labeled Drive-relative gains;
full precision, raw/fixed observations, weak phases and complete curves stay
at the local path recorded there. Existing Drive8, balance14 and compression12
tests pass (34 total). No new hosts/renders, heldout reads, source/core/runtime
changes, installation or promotion occurred.
