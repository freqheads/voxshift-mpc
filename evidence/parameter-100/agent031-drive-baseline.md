# Agent031: measured Drive harmonic balance and phase

Analyzed the completed root-verified 338-output baseline, using 52 hash-checked
existing measurement JSON records for 26 paired comparisons. Scope is all seven
Drive settings on H125 and D220, plus all four anonymous development anchors at
the three available natural Drive settings, 0/50/100. New phase observations
required exactly 14 hash-checked retained D220 WAV reads, one read per output.
There were no new hosts/renders, heldout reads or production source changes.

The first correction to investigate is the neutral wet gain, separately from
Drive. D220 native H1 gain is 0 dB at all three levels; reference H1 gain is
approximately -2.71 dB. That offset alone does not explain the Drive gap:

| Input peak at Drive100 | Reference H1 gain | Native H1 gain | Native minus reference RMS |
| ---: | ---: | ---: | ---: |
| -30 dBFS | +12.573 dB | +13.933 dB | +1.364 dB |
| -18 dBFS | +2.404 dB | +7.373 dB | +4.643 dB |
| -6 dBFS | -9.651 dB | -2.409 dB | +7.244 dB |

A fixed output pad cannot remove this level dependence. At Drive100, the H1
output/input slope from -18 to -6 dBFS is -0.005 for reference and 0.185 for
native: the reference compresses substantially more strongly. At Drive50 and
the low input level, native H3 is -29.9 dBc while reference H3 is -88.8 dBc;
this is retained as a unilateral excess harmonic, not excluded by an
intersection mask. At Drive100 and high input, native H2 is -41.3 dBc versus
reference -22.2 dBc, despite low-input H2 being close (-24.6 vs -24.8 dBc).
A constant asymmetry scale cannot fix both levels. All H2..H8 levels, union
prominence masks, raw energy sums, lower-floor/inconclusive observations,
compression intervals and channelwise raw levels remain in the JSON report.

Five jointly prominent H2 phase observations show candidate-minus-reference
relative phase differences of 160.7..177.8 degrees. Jointly prominent H3
differences are approximately -1.1..-5.8 degrees. This motivates a small,
discrete own-source candidate: reverse the rational shaper bias sign from
`+0.12*amount` to `-0.12*amount`. On a sine, reversing this bias reverses even
harmonics while preserving odd harmonics; it does not address the measured
compression or harmonic magnitude gaps. This is a hypothesis for a measured
candidate, not an implemented change or proof of reference internals. Arbitrary
output phase, delay, polarity or gain fitting remains inappropriate here.

H125 native-minus-reference RMS differences at Drive0/50/100 are +2.787,
+0.397 and +4.727 dB. Its shape errors do not move monotonically with Drive;
neutral engine coloration is part of that difference. The four natural anchors
show approximately +5.5..+6.9 dB native excess RMS at Drive100, while their
shape-only errors are 1.18..1.80 dB. The quiet D002 input is retained; its
jointly selected pitch-period coverage is only 2/96 frames at Drive100, so this
is not an adjudicated natural-pitch accuracy claim. All unresolved pairwise
observations remain in the numeric report; full per-frame pitch alternatives
remain in the hash-verified original baseline instead of being duplicated.

Prioritize a separately identified neutral gain correction, the measured bias
orientation candidate, then level-dependent shaper/pre-gain/blend/compression
changes. Recheck every Drive setting and all four natural anchors through the
existing framework. No bit-exact waveform objective is required, and these
measurements do not establish listening acceptance or sonic identity.

The phase primitive uses rectangular absolute-time projections; magnitude
qualification uses existing core Hann levels at -80 dBFS and -40 dBc. Phase is
descriptive only when both processors' H1/Hn meet the adopted floors. Weak
harmonic phase is retained but inconclusive. Even/odd sums exclude DC, H1,
harmonics above H8 and nonharmonic energy; unequal near-silence floor sums are
explicitly inconclusive. Neutral delays used are 2048 native and 2419 reference
samples, added once to the predeclared source-time windows.

Full anonymous scalar report: `agent031-drive-baseline.json`.
Reproduction: `agent031_baseline.py` (reads the retained baseline, hosts nothing).
