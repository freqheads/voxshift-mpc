# P100 Drive small-signal diagnostic — prospective supplement

Declared and approved by root before any target audio for this diagnostic.
This supplements the adopted core D220 ladder; it does not alter core cases,
criteria, fixture bytes or any historical experiment. No plugins have been
hosted by agent029. The helper's analytic fixtures are not native/reference DSP.

The fixed source is `P100-SS220-v1`: 48 kHz stereo float32, a phase-continuous
220 Hz sine with phase zero at body start, four one-second peak-level plateaus
at -72, -60, -48 and -36 dBFS. At each internal boundary, connect amplitudes
with a forward 240-frame (5 ms), endpoint-excluded linear ramp. There is no
additional fade. Prepend 12000 zero frames (250 ms) and append 48000 zero frames
(one second). Total length is 252000 frames/5.25 seconds.

Drive is the only varied control: 0, 5, 10, 25, 50, 75, 100 percent in VoxShift,
mapped to 0, .5, 1, 2.5, 5, 7.5, 10 in Little AlterBoy. Output0, Pitch0,
Formant0, Link off, Transpose, Mix100 and Bypass off remain explicit. Use fresh
process/instance per Drive value, not per plateau. Preserve the ascending level
history. This adds seven native and seven reference physical captures, about
27 MiB of outputs, plus one shared approximately 1.9 MiB input WAV. All are
selected diagnostic recordings and must remain retained, including failures.
Acquisition uses agent004's approved framework and normal licensed API only.

At each processor, add its independently measured neutral impulse delay once
to these source-time windows; do not fit an offset per case:

| Input peak, dBFS | Linear peak | Linear RMS | Source-time frames |
| ---: | ---: | ---: | --- |
| -72 | 0.000251188643 | 0.000177617193 | 40800..60000 |
| -60 | 0.001000000000 | 0.000707106781 | 88800..108000 |
| -48 | 0.003981071706 | 0.002815042799 | 136800..156000 |
| -36 | 0.015848931925 | 0.011206887238 | 184800..204000 |

Each window contains exactly 88 cycles/400 ms, well after its level transition.
Report channelwise raw RMS/DC/peak, H1..H8 amplitudes, H1 and RMS gain relative
to the designed input, H2..H8 THD proxy and the core protocol's absolute band
power descriptor. Use existing DSP Lab primitives. Keep raw outputs and all
levels; no normalization, fitted gain/delay, waveform correction, activity
selection, input replacement or strongest-partial-as-fundamental inference.

Known-excitation H1 is a transfer-response projection, not an F0 estimator.
Below the core protocol's -80 dBFS harmonic floor, its gain/THD inference is
inconclusive. The THD proxy excludes nonharmonic energy and harmonics above H8;
finite-window leakage/shared projection floor remain explicit. Shared STFT
band estimates retain boundary padding, and do not prove alias suppression.
Compare native/reference gain against the core 1.5 dB level budget, while
reporting the difference between the two lowest-level gain estimates as a
convergence observation, without inventing a new acceptance threshold.

The companion module predicts only the settled OWN-source infinitesimal gain.
No claim about reference code, native execution, perceptual identity, memory
effects, startup or nonlinear finite-amplitude accuracy follows from that
derivation. Full startup/tail/reset and control smoothing remain in retained
recordings, with actual acquisition and interpretation deferred until the
core framework is authorized.
