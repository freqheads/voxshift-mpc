# Agent032: actual C033 Drive validation and higher harmonics

C033 provides the predicted discrete H2 orientation correction. Recommend
retaining it as a measured candidate for the coordinator's selection, with the
H125 and natural-material tradeoffs below. These observations do not establish
an overall reference-fidelity improvement, listening acceptance or sonic
identity. No new phase pass budget was introduced.

This analysis uses the root-verified completed baseline (338 outputs) and actual
C033 run (44 retained outputs, 40 logical rows, zero unavailable states). The
26 matched Drive comparisons cover H125/D220 at 0/5/10/25/50/75/100 and every
anonymous natural anchor D001..D004 at 0/50/100. All three D220 levels remain
separate. Physical controls and existing comparisons are checked; no output
gain, delay, frequency, polarity or phase fit is performed. No new hosts,
renders, heldout reads, production/shared DSP changes or installations occur.

The phase observation uses the existing rectangular DSP Lab projection and
harmonic-relative phase convention. Qualification uses existing core Hann
magnitudes: H1 at least -80 dBFS, Hn at least -80 dBFS and -40 dBc in both
processors. All raw weak phases remain local, with inconclusive qualification.

| Drive / input peak | Baseline H2 minus LAB | C033 H2 minus LAB |
| --- | ---: | ---: |
| 50 / -30 dBFS | +177.821 deg | -2.179 deg |
| 75 / -30 dBFS | +169.863 deg | -10.137 deg |
| 75 / -18 dBFS | +177.538 deg | -2.462 deg |
| 100 / -30 dBFS | +160.672 deg | -19.328 deg |
| 100 / -18 dBFS | +166.609 deg | -13.391 deg |

All five jointly prominent H2 absolute differences decrease by 141.3..175.6
degrees. The nine jointly prominent H3 observations change by at most
0.00000336 degrees from baseline, consistent with preservation of odd
harmonics. Their remaining LAB differences are about -1.09..-5.79 degrees.
No weak H2 phase is converted into a qualified result.

Across every D220 Drive/level, C033 versus baseline changes prominent H1..H8
magnitudes by at most 0.00000151 dB, H1 gain by 0.000000060 dB, RMS gain by
0.000000040 dB and H1 output/input slope by 0.0000000059. These are measured
small differences, with no new equality tolerance. Known magnitude/compression
gaps persist: at Drive100, native-minus-LAB RMS is +1.364/+4.643/+7.244 dB
for -30/-18/-6 dBFS inputs. High-level H1 slope is 0.18484 versus -0.00463
for LAB. At high input H2 is -41.29 dBc versus -22.17 dBc, while low-input
H2 is -24.57 versus -24.83 dBc. At Drive50 low input, H3 remains -29.87 dBc
versus -88.82 dBc. The roughly 2.7 dB neutral gain discrepancy remains separate.

The added diagnostic measures H9..H32 (1980..7040 Hz) through DSP Lab
`harmonic_levels` on the same raw and fixed-neutral-time Hann regions and
channel zero. H1..H8 reproduce the existing retained measurements exactly.
The -240 dBFS projection floor stays in raw energy sums; the same -80 dBFS
and -40 dBc prominence floors apply. All pairwise union and unilateral masks
remain visible, including weak/no-prominent statuses in the full local report.

At Drive100 and -18 dBFS input, H9..H32 grouped energy is -24.42 dBc for LAB
and -31.11 dBc for C033; LAB has prominent H9..H13 while C033 has H9/H11.
At -6 dBFS it is -23.54 versus -21.00 dBc. LAB's prominent higher harmonics
are H10/H11/H12/H13/H14/H15/H17; C033's are
H9/H11/H13/H15/H17/H19/H21/H23. These unilateral harmonics remain in the
union. C033 changes baseline prominent H9..H32 magnitudes by less than
0.00000088 dB. The bias change leaves these higher-harmonic magnitude gaps open.

The harmonic sums exclude DC, energy above H32, and nonharmonic energy.
Existing unfitted raw/fixed bands, stereo RMS and whole-record peak/DC remain
retained. They preserve the broad output scope without claiming an exact
nonharmonic decomposition or total THD+N from truncated Hann projections.

All natural anchors retain full-record stereo RMS/peak/DC for LAB, baseline
and C033, and both raw/fixed existing feature comparisons. Selected
fixed-neutral-time shape-only errors illustrate the mixed outcome:

| Anchor | Drive50 baseline → C033 | Drive100 baseline → C033 |
| --- | ---: | ---: |
| D001 | 1.850 → 1.747 dB | 1.551 → 1.492 dB |
| D002 | 3.947 → 3.899 dB | 1.797 → 1.969 dB |
| D003 | 3.256 → 3.475 dB | 1.182 → 1.151 dB |
| D004 | 1.982 → 1.996 dB | 1.711 → 1.595 dB |

Natural whole-record RMS changes versus baseline are at most 0.00683 dB.
At Drive100, C033 whole-record RMS excess over LAB remains +5.51..+6.92 dB.
Absolute band errors and level errors are separate from shape-only errors in
the scalar report. Quiet D002 remains included: jointly selected pitch-period
coverage is 3/96 at Drive0 and Drive50, and 2/96 at Drive100, for baseline and
C033. Its pitch numbers are unadjudicated observations.

H125 shows material-dependent effects despite the sine result: its shape error
improves at Drive25 (12.23 → 9.29 dB), but worsens at Drive50
(7.26 → 8.78), Drive75 (4.02 → 5.52), and Drive100 (2.71 → 4.49 dB).
At Drive100 its whole-record RMS decreases by 0.155 dB from baseline while
fixed-window native-minus-LAB RMS remains +4.573 dB. Do not equate sine
odd/even preservation with invariance on asymmetric, multiharmonic material.

All 20 own-native functional sentinel pairs with physical Drive0 have identical
raw WAV bytes: 17 captured sonic/silence outputs and three calibrations. This
includes other-control sentinels actually captured at Drive0. The audible
bypass calibration uses Drive25 and is excluded from that equality claim.
No LAB bitidentity requirement or Drive>0 equality demand was applied.

Reproduce with the pinned interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent032_analyze.py
```

`agent032-c033-validation.json` contains compact anonymous scalar tables with
explicit column/processor/comparison legends and nine significant digits;
small energies retain their exponents. Full-precision raw/fixed measurements,
H1..H32 curves, components, masks, natural per-frame alternatives and retained
output identities remain local in
`/private/tmp/voxshift-p100-runs/C033-drive-001/agent032-full-analysis.json`
and the unchanged source runs. The reproducer verifies both supplied report
identities, the adopted policy, retained measurement identities, all matched
comparison results, core H1..H8 reproduction and Drive0 byte sentinels.
