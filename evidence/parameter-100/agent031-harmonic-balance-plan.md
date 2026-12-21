# P100 agent031: prospective Drive harmonic balance and phase

This policy is declared before agent031 reads any native/reference output.
Only generated mathematical signals are authorized for preparation. The root
must supply verified baseline record/audio paths and authorize target analysis
before the same agent resumes. No extra capture is requested: consume the
seven fixed Drive D220 baseline pairs, retaining every original recording.

Use Drive 0, 5, 10, 25, 50, 75 and 100 percent with all other controls at the
adopted neutral setting. Map reference Drive to percent/10. Preserve the
48 kHz, block128, fresh-process, program0, explicit readback, 250 ms preroll
and one-second tail policy. Ascending input levels are -30/-18/-6 dBFS peak;
do not pool the three levels or silently reinterpret the ladder as independent
fresh instances per plateau.

The core records already contain Hann-projection channel-zero H1..H8 peak
levels. Reuse agent030's interpretation/comparison and its union mask, with
agent029's original core interpreter underneath it. Do not repeat RMS, gain,
compression, band or harmonic-level measurement. Add H2-minus-H3 dB and raw
even-versus-odd truncated harmonic mean-square energy: even H2/H4/H6/H8,
odd H3/H5/H7, each peak amplitude squared divided by two. Exclude H1 and DC;
preserve floor contributions and clearly mark weak groups inconclusive. The
unequal group cardinalities imply different floor sums near silence, which
are not a physical even/odd asymmetry. Keep both raw energies and differences,
including energy present in only one processor. These are descriptive truncated
harmonic observations, not total distortion, shaper identification or a new pass.

New phase observations use the existing DSP Lab `harmonic_components` API on
the exact core source-time windows 40800..60000, 88800..108000 and
136800..156000, shifted once by each processor's independently measured neutral
impulse delay. Each window is 19200 samples/400 ms/88 cycles at 220 Hz. No
per-setting delay, gain, polarity, frequency, phase or waveshaper fitting is
allowed. Preserve complex peak H1/H2/H3 as real/imaginary scalars, absolute-time
phases, and wrapped phase(Hn)-n*phase(H1) for H2/H3. Absolute frame zero remains
the phase origin. Linear time delay cancels analytically in relative phase;
the measured delay still selects source-equivalent windows and remains visible.

The phase primitive uses a rectangular window, unlike the existing core Hann
magnitude descriptor. Do not overwrite those levels or require the two
amplitudes to agree on nonstationary/noisy output. Qualification uses the core
levels: H1 must reach -80 dBFS; Hn must reach BOTH -80 dBFS and -40 dBc. Phase
delta is jointly interpretable only if both processors satisfy those conditions
and both complex phases are nonzero. The union mask continues to preserve all
unilateral magnitude energy. Weak/zero phases retain their raw observation and
an inconclusive status; there is no universal phase-error pass threshold.

Calibration uses generated exact harmonics at independently chosen phases,
positive gain, known integer delay, polarity inversion, silence and an analytic
sine polynomial with closed-form H2/H3 magnitudes/phases. Test the floor
boundaries, window mismatch, finite validation and detached output ownership.
These tests establish helper behavior only; they do not establish native
function, reference fidelity or listening acceptance. Vendor access remains
normal licensed API/readable metadata only; this task involves no binary reads,
licensing/protection inspection or cryptographic work.
