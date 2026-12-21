# C035: prospective Drive law before native build

Question: can one common own-source shaper/taper reduce the input-level-dependent
Drive gain/compression gap? Reference scalar evidence is the exact completed
agent031 report (SHA256 `06f3b410f33837733679c831a2cbf1a3b2ebc6b4ca065f54d994edd5cf269934`),
covering seven physical Drive settings and three fixed D220 peaks, -30/-18/-6 dBFS.
No reference audio, heldout material, waveform fit, cross-correlation, fitted
phase/delay, or bit-exact objective is used.

Freeze C035 before compilation: for the existing smoothed Drive fraction d,
t=sqrt(d), k=1+32*d^1.5, c=1+4.2*d^1.9, b=-0.12*t, and
s=(tanh(k*x+b)-tanh(b))/c. Both original inner/outer blends use t:
inner=(1-t)*x+t*s; output=(1-t)*x+t*HP10Hz(inner). The original smoothing and
10 Hz blocker coefficients remain. Drive0 is exact original behavior.

The continuous laws use four rounded coefficients/powers plus the fixed square
root blend. They apply to every control position and input sample; no input
level, recording identity, lookup table, detector or envelope-dependent
compensation is introduced. Negative bias is the separate even-harmonic
orientation hypothesis motivated by agent031, not fitted output phase.

Bounded scalar exploration compares rational, tanh, and one common rational/tanh
blend, with at most six shared parameters: pre-gain scale/power, compensation
scale/power, control blend power, and shaper fraction. It optimizes only the 18
nonzero-Drive H1 increments relative to each reference Drive0 level. This is an
explicit development fit of scalar descriptors, not a waveform fit. Absolute
reference errors, all H2..H8 errors, floors, compression slopes and the unchanged
native neutral offset remain visible. H2..H8 and RMS are not fit objectives.

There is no newly invented fidelity pass. This candidate is exploratory and
cannot be promoted from model/compile evidence. In particular, tanh may improve
compression while leaving high-level H2 weak and worsening absolute lower-Drive
gain unless a separately identified neutral correction is selected. Root's
small-signal supplement and existing complete Drive evaluation are required
before any selection. No new host is authorized by this plan.

Build from the frozen baseline's minimum src+plugin.json through existing SDK
Builder integration; never alter production DSP or the current C043 source.
