# Agent038: Drive alias-evidence audit

Aliasing remains unqualified. No capture, PCM read, render or test performed.
Latest matrices have178 production+178 grain outputs at48kHz/128, with no
isolated alias measure.036 actual-native findings supersede035 predictions.

Production v/(1+|v|) is C1, not C2, at v=0; biased-origin crossing can produce
slowly decaying harmonics. Below crossing it is smooth but nonpolynomial.
C035-r2 tanh is smooth but not bandlimited; stronger level-dependent slope can
increase harmonics. Smoothness alone cannot rank alias rejection. Both shapers
run at base cadence without oversampling. Two blends weight nonlinear terms by
d^2 (production) or d (r2). The downstream10Hz blocker cannot undo folding.
Harmonic n*f folds to |((n*f+Fs/2) mod Fs)-Fs/2|. At220Hz the first above-
Nyquist order is19 at8kHz,101 at44.1kHz,110 at48kHz. Bias permits even/odd orders.

036 establishes44 actual outputs,26 matched Drive rows and accurate settled
220Hz law predictions. H1..H8 end at1760Hz; H9..H32 end at7040Hz at48kHz.
These selected projections cannot isolate high-order folds, which may land on
harmonics or elsewhere. Band powers/highband fractions, H125 and natural
spectra mix source content, desired harmonics, leakage and possible folding;
none is alias energy. Sample headroom also cannot bound alias rejection.

Smallest prospective screen: coherent own-law9kHz sine, Drive0/100, original
-30/-6dBFS peak levels,48/96kHz. Settle controls/blocker; retain raw gains,
peaks, startup/tails. At48kHz H3 folds27kHz to21kHz; H5 folds45kHz to3kHz.
Compare with converged high-rate own-law oracle using declared lowpass/
decimation and matched blocker/order/delay; check8x versus16x convergence.
Use only declared delay, no gain/polarity fit. Report residual dBFS and
residual/H1 separately; oracle/filter error must be below the claimed bound.
Proposed gate requiring adoption BEFORE data: residual<=-80dBFS AND<=-60dBc
when H1 is measurable, otherwise inconclusive. This screens one tone at two
levels/rates; native/natural/all-rate acceptance remains separate. Reuse DSP
Lab mechanisms. Preserve levels/neutral transparency; no compensating pad.

SHA256 bindings (repository-relative links):
- [VoiceEngine.h](../../plugins/VoxShift/src/VoiceEngine.h) `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- [parameter100_drive_taper.py](../../comparison/parameter100_drive_taper.py) `04490eadb0eb432bace6155ca64c7cd8f63463ff10d4a3de1584fa7a66559d83`
- [agent036-c035-validation.json](../../evidence/parameter-100/agent036-c035-validation.json) `541217b245899900165487bfb8be44fb1d4295428836095043f1da0c12179bcb`
- [PARAMETER100_RESULTS.md](../../docs/PARAMETER100_RESULTS.md) `2f7fca1c14f187d4841909be98e611da7afa8bdb5f7709ee67835a42cc5e4c01`
- [PARAMETER100_NATIVE_API.md](../../docs/PARAMETER100_NATIVE_API.md) `f16307153baf79f48ba81c491faaa300d6117af7f736187d82295ca2f33f2c92`
