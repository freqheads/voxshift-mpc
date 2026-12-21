# P100 Formant envelope audit

The retained baseline supports the intended Formant shift direction throughout
the nine-state H125/H250 grid. It also retains substantial level and spectral
differences from Little AlterBoy (LAB). The existing agent012 family report
supports input-f0 preservation in both processors for all 18 rows; this audit
does not rerun its estimator.

| Formant st | H125 native / LAB fitted st | H250 native / LAB fitted st |
| ---: | ---: | ---: |
| -12 | -12.00 / -11.65 | -11.90 / -11.95 |
| -9 | -9.10 / -8.70 | -9.40 / -8.90 |
| -6 | -5.90 / -5.65 | -5.70 / -5.85 |
| -3 | -2.85 / -2.70 | -2.60 / -2.90 |
| 0 | 0.00 / 0.20 | 0.00 / 0.10 |
| 3 | 2.95 / 3.10 | 2.85 / 3.00 |
| 6 | 6.05 / 6.00 | 6.15 / 6.00 |
| 9 | 9.10 / 8.90 | 9.25 / 9.00 |
| 12 | 12.00 / 11.90 | 11.95 / 11.95 |

At -12, the expected envelope-frequency ratio is 0.5: fitted native ratios
are 0.5000/0.5029 (H125/H250), and LAB ratios are 0.5102/0.5014. At +12,
the expected ratio is 2: native gives 2.0000/1.9942 and LAB 1.9885/1.9942.
Maximum intended-shift error is 0.40 st native and 0.35 st LAB; the maximum
native/LAB shift difference is 0.50 st. All 16 nonzero states have the expected
fitted sign in both processors. These are synthetic-envelope descriptors.

The unchanged calibrated equation compares harmonic dB levels with
`20 log10 E(f / 2^(s/12))`, profiling one common dB offset. Its 0.05-st search
spacing and +0.25-dB² near-minimum widths are descriptive. Actual widths are
0.20–0.45 st, each in one connected interval, with no search-boundary optimum.
Narrow minima coexist with LAB H125 model residuals up to 8.97 dB: they do
not establish model accuracy, physical resolution or perceptual similarity.
Native model residuals span 0.002–2.916 dB. The prior 729-case ideal-grid
calibration recovered exact shifts with no active input floor; its sparse-grid
widths reach 2.45 st. The source-equivalence proof and shape function digest
were checked. Exact calibration grids include 8 kHz; slightly higher measured
fundamental grids omit that endpoint, leaving 62/31 fitted harmonics here.

Using the declared reference/native active-band union, fixed-time synthetic
absolute band RMS differences span 2.98–11.17 dB; the separately labeled
shape-only residual spans 2.06–11.17 dB. Native minus LAB window RMS spans
-4.10 to +7.80 dB. At +12 it is +7.80 dB H125 and +6.74 dB H250. H125 +12
also has +23.23 dB in 12.70–16 kHz and +19.56 dB in 10.08–12.70 kHz.
H125 -9 and +3 include LAB excess near 39–79 Hz, outside the 200–8000 Hz
harmonic-envelope diagnostic. The union comparison covers 31.25–16000 Hz,
so a close fitted envelope shift cannot explain its complete error vector.

No fitted harmonic cell crosses the -100 dBFS shape floor. The broader union
does: H125 +3 has eight native channel/band cells below it; natural anchor 3
has two at -12 and eight at +12. Those differences use the declared floor,
and the underlying subfloor magnitudes remain unresolved. All raw and fixed
descriptors remain available; fitted shift is unchanged between these views.

Four anonymous natural anchors have endpoint captures only. Absolute union
errors span 3.92–12.78 dB and shape-only errors 2.13–11.73 dB. At +12,
native exceeds LAB by 6.06–7.09 dB across channels. At -12, anchor 2 is
5.79–5.99 dB higher, while the other anchors are 1.68–2.14 dB lower.
Anchor 3 has the largest residuals at both endpoints. There is no calibrated
synthetic-E shift fit for these nonstationary natural sources; their shift
ratio, direction, width and fundamental-family resolution remain unavailable.

Improvement priority: preserve the working shift law and input-f0 behavior;
address state-dependent level transfer and upper-band behavior, then the
remaining spectral distribution, with anchor 3 and the anchor-2 level
exception kept visible. Improving the synthetic E fit alone would not resolve
the measured LAB differences. No listening or identity conclusion follows.

Reproduce with the pinned interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent017_formant_envelope.py --output /private/tmp/agent017-reproduced.json
```

The compact JSON binds the complete 338-output baseline digest, public summary,
calibration/proof, family evidence and 52 hash-checked measurement files. Full
loss curves remain in existing measurements referenced by the local baseline.
This audit reads no audio, inputs, manifests, binaries or heldout material;
it makes no renders, host loads, per-case audio fits or DSP/runtime changes.
