# Prospective ideal-shape calibration

Before any P100 target signal capture, evaluate the implemented
`parameter100_features.shape_fit` descriptor on exact analytic envelopes.
This checks the descriptor and its identifiability, not a plugin or perceived
similarity. It does not change the adopted screening budgets.

Use source fundamentals 125/250 Hz from the H fixtures and 500 Hz as a labeled
theoretical sparse-grid stress condition. Cross all nine Pitch and Formant
values -12,-9,-6,-3,0,3,6,9,12: 243 grids. The output harmonic grid is the exact
analytic `source_f0 * 2^(Pitch/12)`, through 8 kHz. Magnitude is
`input_gain * E(f / 2^(Formant/12))`, with the same fixed input-gain equation as
the named source fixture, before any fade. This is not a target-guided estimate
of real output pitch.

Repeat each grid with common level offsets -12/0/+12 dB to check the declared
shape-only offset handling: 729 descriptor evaluations, no audio generated or
loaded. Retain every best shift, fit error, profiled offset, floor interaction
and descriptive +0.25 dB² near-minimum width. Keep complete loss curves locally;
publish compact scalar rows and an aggregate digest. Do not turn width into a
new pass flag or treat exact-model recovery as native DSP evidence.

Hash the implemented descriptor before and after. If source changes during the
calibration, preserve the attempt and do not represent it as bound to one source.
All arrays are synthetic frequency/level descriptors, not recordings. No
vendor plugin, private input or heldout manifest is opened.
