# Agent054 Robot Formant 0 envelope audit

The actual 15 steady-pair Robot study yields envelope diagnostics for 10/15 native and 14/15 reference states in each timing view. Six processor states remain unresolved; none receives an envelope grid or fit.

DSP Lab projects harmonic levels only at Agent051/052’s adjudicated observed fundamentals. The unchanged calibrated `parameter100_features.shape_fit` searches the existing E-model with one diagnostic common dB offset. Expected shift 0 is examined only after fitting. No pitch estimator, target-grid selection, rescue fitting, new hosting or rendering occurs.

| Processor | Resolved/15 | Fitted shift range (st) | Model residual RMS range (dB) | Near-minimum width range (st) |
|---|---:|---:|---:|---:|
| native | 10 | -7.150..2.950 | 6.337..13.317 | 0.250..0.800 |
| reference | 14 | -0.400..1.400 | 2.024..13.453 | 0.250..0.400 |

Fixed-neutral view below: each fit is shift st / residual dB / near-minimum width st. “Unresolved” preserves the independent family decision.

| Source Hz | Pitch st | Native fit | Reference fit |
|---:|---:|---|---|
| 65 | -12 | Unresolved | -0.40 / 3.37 / 0.25 |
| 110 | -12 | +0.15 / 8.71 / 0.30 | +0.05 / 5.56 / 0.30 |
| 220 | -12 | +0.30 / 6.34 / 0.30 | +0.15 / 2.77 / 0.35 |
| 440 | -12 | +0.95 / 12.03 / 0.40 | +0.20 / 2.37 / 0.35 |
| 880 | -12 | -7.15 / 8.39 / 0.80 | +0.55 / 9.22 / 0.35 |
| 65 | +0 | Unresolved | -0.35 / 3.69 / 0.25 |
| 110 | +0 | -0.05 / 8.35 / 0.25 | +0.05 / 5.81 / 0.30 |
| 220 | +0 | +0.65 / 9.25 / 0.35 | +0.05 / 2.52 / 0.30 |
| 440 | +0 | +0.35 / 7.05 / 0.25 | +0.20 / 2.56 / 0.35 |
| 880 | +0 | +2.95 / 13.32 / 0.45 | +0.75 / 9.22 / 0.40 |
| 65 | +12 | Unresolved | Unresolved |
| 110 | +12 | Unresolved | +1.40 / 13.45 / 0.40 |
| 220 | +12 | Unresolved | +0.15 / 2.02 / 0.30 |
| 440 | +12 | +1.75 / 9.16 / 0.30 | +0.50 / 2.11 / 0.30 |
| 880 | +12 | +2.85 / 9.14 / 0.35 | +0.45 / 9.10 / 0.25 |

These shifts describe how the E-model fits the retained harmonic magnitudes; they are not calibrated physical formant measurements. Reference model residuals are often poor, so a shifted or narrow minimum does not establish a Formant-control defect. The exact-model calibration does not turn model mismatch into accuracy confidence.

Raw-versus-fixed fitted-shift differences reach 0.15 st. Both views remain in the JSON. Full output RMS/DC/peaks, full-body and steady RMS/DC/peaks, diagnostic offsets, floor counts, every raw harmonic level and complete loss curves are retained. No audio level, gain, delay or polarity is fitted or changed.

Unresolved native cases are 65 Hz at all three Pitch values and 110/220 Hz at +12; unresolved reference is 65 Hz/+12. All alternatives stay bound to the original full family evidence. Natural material is outside this role.

Capture report SHA256: `b42752b49b0ec2ffcd3a4b8f5d801d5cae309c75c365fa3153cc7c07d331b659`. All 5 synthetic input files and 30 output captures’ output/manifest/host/config/measurement files were checked before PCM access; 60 compact/full family observations agree. Frozen source/build/runtime and neutral calibration records were also checked. Aggregate checked-file digest: `b1fa19f526f5722e0d99780941bbbf81e4fd99d7549ce3e21d226693c3ebcb6c`.

Local full curves: `/private/tmp/voxshift-p100-runs/agent054-full-envelope-curves.json`; SHA256: `218f63031b039fe5ea105bce89d1b22f1fa6632d9ea8178234fe1902f2af3b38`. Compact JSON: `agent054-robot-envelope.json`. Reproduce with the pinned interpreter and `evidence/parameter-100/agent054_robot_envelope.py --output <fresh-json> --markdown <fresh-md> --curves <fresh-local-json>`. All outputs refuse overwrite. No listening, identity, natural-material, hardware or universal source-invariance verdict is made.

The public JSON uses named column lists for compact scalar rows. Exact full observations SHA256: `e2d52f55ec8aba4e44c2a4f87eb4e94970fea5c52508bc7cdf9e70ecf6a7a285`; retained locally at `/private/tmp/voxshift-p100-runs/agent054-full-observations.json`. The public whitelist preserves all 30 captures and 60 timing views, including all unresolved states.
