# Agent035: common Drive taper and compression candidate

C035-r2 is built as a standalone source candidate. It is unselected and has
never been hosted. Production/C043, the frozen baseline, all other control
laws, plugin entry, state/presets and manifest remain unchanged.

The actual fourteen-output SS220 supplement changes the source hypothesis:
reference small-signal Drive gain is approximately17.2*d dB relative to
Drive0. Its neutral H1 gain remains approximately-2.708dB; preserving Drive0
means that offset must stay a separate decision. The earlier C035-r1
rational/tanh exploration and source-only build are retained, including all
seven bounded model variants. No earlier result is overwritten or promoted.

C035-r2 uses the common source law t=sqrt(d), G=10^(17.2*d/20),
r=1+(G-1)/d, c=1+4.5*d^2.5, b=-0.12*t, k=c*r*cosh(b)^2, followed by
(tanh(k*x+b)-tanh(b))/c inside the two original blends retapered to t.
The existing10Hz blocker and10ms control smoothing remain. At d=0 the original
saturate input is returned and the outer blend is zero. With a unity blocker,
the infinitesimal derivative is1-d+d*r=G. The analytic predictions retain the
actual discrete blocker response.

Only two common compression constants were estimated from42 nonzero-Drive H1
increment scalars:24 SS220 points plus18 D220 points. Estimates4.484/2.537 were
rounded to4.5/2.5. The17.2dB law comes from actual SS220; sqrt blend and negative
bias are fixed choices. Extra bounded fits allowing blend power and rational/
tanh fraction are retained as sensitivity results. No input-specific law,
waveform fit, delay/gain/polarity alignment, natural-input replacement,
heldout read, vendor implementation inspection or bit-exact goal is used.

| H1 Drive-increment RMS error | Actual baseline | C035-r1 prediction | C035-r2 prediction |
| --- | ---: | ---: | ---: |
| SS220,24 nonzero-Drive points |1.592dB|1.142dB|0.094dB|
| D220,18 nonzero-Drive points |2.561dB|0.887dB|0.588dB|

These are relative Drive descriptors, not a fidelity verdict. Absolute D220 H1
error changes only from2.659 to2.576dB RMS, because neutral gain remains
unchanged. Several lower-Drive absolute errors worsen. Every control and input
level remains visible below; errors are prediction minus reference, ordered
-30/-18/-6dBFS input peak.

| Drive | Predicted H1 gain(dB) | Absolute H1 error(dB) | Absolute RMS error(dB,left) |
| ---: | --- | --- | --- |
|0|0.00/0.00/0.00|+2.71/+2.71/+2.74|+2.71/+2.71/+2.73|
|5|0.85/0.81/0.44|+2.66/+2.62/+2.41|+2.66/+2.62/+2.40|
|10|1.71/1.63/0.87|+2.72/+2.63/+2.23|+2.72/+2.63/+2.22|
|25|4.28/4.01/1.88|+2.68/+2.37/+1.79|+2.68/+2.37/+1.77|
|50|8.49/7.18/1.49|+2.59/+1.85/+3.20|+2.59/+1.85/+2.91|
|75|12.30/7.59/-1.48|+2.19/+1.58/+4.08|+2.19/+1.50/+3.86|
|100|14.57/5.14/-6.72|+2.00/+2.74/+2.93|+2.00/+2.69/+3.26|

At Drive100 the high-input H1 output/input slope becomes0.012, compared with
reference-0.0046 and actual baseline0.185. This addresses compression through
the shaper and control law rather than a fixed output pad. At low input,
Drive100 H3 is predicted-20.45dBc versus reference-21.69dBc; at middle input,
-10.66 versus-10.67dBc; at high input,-9.61 versus-11.42dBc. These are model
observations and include residual error.

The even-harmonic deficit persists. At Drive100, H2 is predicted
-26.91/-32.85/-44.56dBc versus reference-24.83/-23.68/-22.17dBc. At Drive50,
low-input H3 excess reduces from actual native-29.87dBc to predicted-47.74dBc,
while reference remains-88.82dBc. Low-input H2 also weakens. Full H2..H8 levels,
absolute/ratio errors, unilateral union masks, raw weak projections, RMS and
all D220 compression intervals remain in the scalar report. Phase is not
adjudicated for this unrendered candidate; negative bias is the discrete source
orientation hypothesis from agent031.

The analytic original-source model reproduces all49 existing native SS220+D220
H1 gains within9.71e-7dB, supporting this specific settled sine model. It does
not validate C035-r2 native PCM, ladder startup/tails, other rates/blocks,
natural material, listening, alias products, headroom or CPU. The additional
per-sample transcendental operations need CPU qualification. The existing
complete Drive framework must evaluate the native candidate before selection;
a separate neutral-gain correction may substantially change absolute results.

Both source-only native compilations used the unchanged SDK Builder wrapper,
minimum frozen src+plugin.json, source/framework hashes and compiler argv.
Source verification confirms the exact declared patch and byte-identical entry/
manifest, and confirms production still equals C043. Existing Drive, harmonic
balance and compression tests pass:8+14+12=34. They validate reused descriptor
policy, not native C035-r2 audio. No new hosts/renders or captured PCM reads
were performed; the new data access was fourteen hash-verified SS220 scalar
measurement JSON reads.

Review artifacts:

- `agent035-r2-summary.json`: compact anonymous metrics and all control/level gains.
- `agent035-r2-scalar-tradeoffs.json`: all49 input/control predictions, all H2..H8 tradeoffs and sensitivity fits.
- `agent035-r2-build.json`: complete native/source/compiler derivation proof.
- `agent035-r2-prospective-law.md`: equations frozen before compilation.
- `agent035_r2_analyze.py`: reproducible scalar-only analysis and source-isolation verification.
- `comparison/parameter100_drive_taper.py`: C035-r2 source generator; reuses the frozen r1 synthesis/build adapter in `comparison/parameter100_drive_candidate.py`.

Decision: retain C035-r2 as an exploratory own-source candidate. Do not promote
or claim sonic identity from these source/model/compile results.
