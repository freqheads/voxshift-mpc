# VoxShift signal behavior: measured interpretation

The retained synthetic signals show the intended isolated Pitch and Formant
behavior. A strongest partial or first YIN minimum should not be equated with
the signal's fundamental. These measurements assess VoxShift's own controls;
reference waveform identity is not their acceptance condition.

With Pitch0, all three research models hold the excitation near125,250 or500Hz
while Formant changes. Across the five Formant settings, the measured ranges
are approximately0.000025,0.000189 and0.001734Hz respectively. For the dense
125Hz input, inferred envelope movements are−12.13,−6.23,−0.05,+5.72,+12.14st
for requested−12,−6,0,+6,+12st. Confidence failures remain visible. The sparse
500Hz/+6 fit is unreliable and cannot support a reverse-formant claim.

Pitch-only measurements follow the commanded frequency ratios in all45rows;
the largest first-YIN error magnitude is about0.369cents. Some sparse envelope
fits remain inconclusive, so this is not a blanket spectral-quality verdict.

The nine research Pitch−6/Formant+6 cases contain the expected lower harmonic
family even though first-threshold YIN selects roughly twice that frequency.
For the250Hz example, the lower candidate is176.7759Hz, its first partial is
about−53.12dBFS, and odd-harmonic power is about12.63dB below even-harmonic
power. Its normalized difference is0.01393 versus0.10713 for the shorter
period. Independent odd FFT lines corroborate the lower series. The stronger
even subseries creates half-period ambiguity; the complete signal is not a
pure octave-up series. Historical first-YIN flags remain unchanged.

The installed250Hz/Pitch+12/Formant−12 example similarly has500Hz and1000Hz
lines at−42.31 and−41.12dBFS, with a stronger1500Hz third partial at−28.75dBFS.
Correlation is0.999784 at the96-sample(500Hz) period versus0.855731 at the
32-sample(1500Hz) period. This supports a500Hz harmonic family under a strong
third harmonic. The primary smooth-envelope descriptor is inconclusive because
it used the first1501.95Hz candidate and only five harmonics. Matched dense and
isolated cases provide clearer envelope evidence; sparse endpoints remain
explicitly uncertain.

Fundamental family, strongest partial, dominant shorter-period structure and
perceived pitch are different observations. No listener verdict, new pass
tolerance or historical gate override is inferred. Fourier residuals are
unfitted finite-window descriptors affected by candidate-frequency error.
All225research outputs and the six installed cases were analyzed from existing
captures; no plugin was hosted or rerendered. Source checks preserved232research
WAVs,75installed outputs and5058frozen source/runtime records. No audio, source
paths/hashes, private fresh identities or blind-session maps are exported here.
