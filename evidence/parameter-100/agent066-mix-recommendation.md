# P100 agent066: actual Mix endpoint audit

Preserve the native **linear Mix law**. Its settled coefficients implement the intended behavior. The reference is extremely close to linear and does not support an equal-power replacement. Substantial remaining wet-path level and timing differences must remain visible; changing Mix coefficients would obscure them.

The audit consumed the independently verified 338-output baseline (report SHA-256 `b22d94c7125c40e5c29a0c27cddacdbd9d55210e678f2d77b77b76c08b5ab4e3`). It covers all seven Mix values, 0/10/25/50/75/90/100%, on H125 and H250, and the adopted 0/50/100% captures on anonymous D001–D004. Pitch remains +7; Formant/Drive/Output are zero, Link/Bypass off, Mode Transpose. There were no new renders, plugin loads, installations or production changes.

Every used capture's audio, manifest, host manifest, config and existing measurement hashes were checked, along with source-byte identity, physical controls/readback, fresh-instance policy, uncompensated timing, rate/block, finite stereo float32 and full frame count. Maximum physical readback error was 0.000002385 percentage points (native Mix90 float32 representation); reference controls read back exactly. All 10 existing analytic Mix calibration tests passed.

## Coefficients and residuals

The existing calibrated `parameter100_mix` API produced 104 measurements: both processors, every adopted Mix row, raw and fixed-neutral windows. All 312 global/channel endpoint fits were rank2. Basis conditions range 1.027–1.945 (reference) and 2.139–6.897 (native); no deficient case was discarded.

Native global coefficients differ from `(1-m,m)` by at most 2.57e-8. Reference differences are at most 0.0015712. The fitted reconstruction residuals are approximately −146 to −152dB relative to output, so the observed mixtures are well described by their own unchanged endpoints. Against fixed coefficients, native linear residuals are −140.7 to −152.2dB relative; reference linear residuals are −52.5 to −57.4dB. Equal-power residuals are only −7.6 to −20.1dB relative. These are descriptive baselines, with no invented sonic-fidelity threshold.

Representative reference dry/wet coefficients (H125, fixed neutral):

| Mix | Dry | Wet |
| --- | ---: | ---: |
| 0% | 1.000000000 | 0.000000000 |
| 10% | 0.901571145 | 0.100000002 |
| 25% | 0.749894203 | 0.251188636 |
| 50% | 0.501187198 | 0.501187205 |
| 75% | 0.251188636 | 0.749894202 |
| 90% | 0.100000001 | 0.901571154 |
| 100% | 0.000000000 | 1.000000000 |

These values are consistent with a linear law whose coefficient levels are rounded to 0.1dB; this is an observation, not an assertion about vendor implementation. At50%, the coefficient-only difference is about +0.0206dB, whereas equal-power would raise each coefficient by about3.0103dB. For equal-RMS uncorrelated endpoints, linear50% has a −3.0103dB energy budget and equal-power50% has0dB; coherent equal-polarity endpoints can instead reach +3.0103dB under equal-power. Actual endpoint levels and correlations remain in the evidence.

## Timing and absolute-level gaps

Independent reads reproduced both channels' impulse peak delays:

| Processor | Neutral | Pitch+7 dry | Pitch+7 wet | Wet minus dry |
| --- | ---: | ---: | ---: | ---: |
| Reference | 2419 | 2417 | 2637 | 220 |
| Native | 2048 | 2048 | 2392 | 344 |

The fixed-neutral window adds2419 frames to every reference endpoint/mixture and2048 to every native endpoint/mixture. It leaves native wet peaks126 frames later relative to neutral (2.625ms at48kHz), and a124-frame larger wet-minus-dry peak separation. Pitch-shifted impulse peak timing is descriptive, not universal group delay. None of these endpoint delays was fitted or used to realign individual cases.

Fixed-neutral wet endpoint RMS differences, native minus reference, are −7.856dB (H125), −9.714dB (H250), −0.846/−0.943dB (D001 L/R), −11.916/−12.083dB (D002), −6.945/−6.810dB (D003), and −6.072dB (D004). At50%, mixed RMS differences range from +0.014 to −2.594dB across sources/channels. Preserve these absolute, source-dependent gaps for the wet-engine work; no common compensation is supported here.

The compact JSON retains every global/channel coefficient, rank, condition, fitted residual, both fixed-hypothesis residuals, and raw RMS/DC/peak levels for both views. Its CSV display has nine significant figures; the linked local full report retains lossless API results and private identity records. Reproduce with the pinned interpreter and `evidence/parameter-100/reproduction/agent066_mix_baseline.py`. Natural10/25/75/90% and dynamic automation were not in the adopted capture matrix. This endpoint analysis alone does not establish transient/tail equivalence or listening acceptance.
