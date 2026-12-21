# F400 agent001: normal-I/O acquisition and history constraints

Thirty new capture pairs completed:26 initially predeclared cases plus4 explicit supplementary exact-repeat controls. All controls/readbacks, source/output hashes and reference bundle identities verified through existing adapters and DSP Lab. No retry, source/model change, protected code access or F400 reserved input access occurred.

48kHz/block128, Formant±3, Pitch0, Drive0, full wet, Linkoff, Transpose, Output0, bypassoff. Quiet250Hz stereo tone at−30dBFS peak;250ms preroll,5s active,750ms tail,384-frame endpoint ramps. Common-history changes occur at2.25s after2s voiced warmup. Full raw captures remain local; explanatory steady projections use frames144000..240000 (3–5s), exactly500 cycles, without alignment or normalization.

## Persistent identical-suffix differences

| Earlier history | F | Reference late residual dBFS | Reference H2 phase rad | Reference H3 phase rad | B088 late residual dBFS |
|---|---:|---:|---:|---:|---:|
| 125Hz→250Hz | -3 | -58.671 | 0.877393 | 1.825356 | -143.346 |
| 500Hz→250Hz | -3 | -54.323 | -1.666535 | 2.799459 | -145.715 |
| 20ms gap | -3 | -75.195 | -0.126034 | -0.267288 | -151.945 |
| 40ms gap | -3 | -69.196 | -0.252687 | -0.537893 | -145.406 |
| 80ms gap | -3 | -62.888 | -0.531629 | -1.138587 | -138.245 |
| 160ms gap | -3 | -57.409 | -1.058244 | -2.262242 | -129.779 |
| 125Hz→250Hz | +3 | -48.771 | 0.894450 | 1.851655 | -144.917 |
| 500Hz→250Hz | +3 | -43.871 | -1.742118 | 2.961274 | -147.283 |
| 20ms gap | +3 | -65.036 | -0.131275 | -0.263213 | -153.511 |
| 40ms gap | +3 | -58.971 | -0.264156 | -0.525218 | -146.975 |
| 80ms gap | +3 | -52.509 | -0.560907 | -1.094201 | -139.816 |
| 160ms gap | +3 | -46.869 | -1.123027 | -2.135347 | -131.351 |

Every compared steady input suffix is sample-byte identical to its baseline. Frequency histories use a100ms waveform crossfade into the common250Hz carrier. Gaps omit5/10/20/40 complete input cycles and preserve absolute carrier phase. Reference differences remain essentially constant from2.5s through5s; B088 residuals are roughly−130..−154dBFS after gaps. H1 phase stays within0.009rad, while H2/H3 shift substantially. H3 minus twiceH2 differs by at most0.163rad across these reference conditions. This is broadly consistent with a history-conditioned oscillator phase, not a unique mechanism.

GapH2 phase per second is approximately−6.3..−7.0rad/s; dividing by2π gives a descriptive apparent cycle-offset scale near−1.0..−1.12Hz. This is NOT an identified tracker-frequency bias: dropout entry/exit detector transients and nonlinear mixing remain confounded, and no frequency or audio alignment was fitted.

## Gradual phase change and abrupt polarity

A40ms phaseglide rotates steady H2 almost by twice the input phase, as expected when a pitch-conditioned clock integrates a gradual phase velocity. An abrupt180° polarity reversal instead rotates reference H1 byπ and H2 by2.923/3.008rad (F−3/+3), whereas a peak-reanchored H2 would return to0. B088 follows that peak-reanchored prediction closely. Abrupt90°/270° shifts partly rephase the reference; neither a completely frozen clock nor instantaneous peak reseeding is exact.

This supports testing persistent frequency integration together with tracker dynamics. It does not determine the first-seed phase, and prior cold-onset phase boards remain a constraint on any once-peak-seeded hypothesis. Do not erase the old failed F300 global/onset models or treat a new clock as identified vendor code.

## Repeatability and numerical limits

All40 common-prefix processor comparisons are sample-byte equal before the source change. Four supplemental exact repeats (baseline and160ms gap, F±3) are sample-byte identical for both reference and B088. These controls were explicitly declared after the initial exploratory results and before their own acquisition; they are not hidden retries. Original26 captures/reports were preserved unchanged.

Projections retain H1..H8, but phase interpretation requires≥−80dBFS and within60dB of the strongest harmonic. H1..H3 qualify throughout this board; reference H4 generally qualifies only at+3. Weak harmonics and null phases remain recorded without interpretation. Ten consecutive50-cycle subwindows and full raw waveform comparisons are retained in agent001-report.json. No listener test or natural-vocal equivalence follows from this synthetic diagnostic.

Suggested family: tracker analysis-hop/period-slew/voicing-hold variations crossed with input-peak versus once-seeded persistent clock. Keep complete natural-vocal development and independent fresh validation gates; these probes cannot select a production model.
