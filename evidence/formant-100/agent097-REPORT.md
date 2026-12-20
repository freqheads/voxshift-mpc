# Development harmonic/phase finalist selection

All 80 candidates completed all 18 cases (1,440 renders). 80 meet the natural-voice development improvement gate.

Primary ordering: mean across the 12 nonzero cases, two channels and H1..H8 of complex squared error divided by the input peak amplitude squared. Lower is better. Raw and single-neutral-delay phase results are retained. The six neutral cases are separate.

Analysis projects the same absolute recording frames [48000,96000) at 48 kHz. Calibration uses d = lC - lR and Ck exp(+i 2 pi k f d / 48000). No per-case alignment or gain fit. Existing neutral impulse WAV hashes and peaks were independently checked for every candidate; reference bundle hashes match the phase archive.

| Fixed rank | Candidate | Nonzero fixed error | Nonzero raw error | Neutral fixed error | Natural-voice mean change dB |
|---:|---|---:|---:|---:|---:|
| 1 | B088 | 0.0200372087 | 0.0200372087 | 4.49043139e-05 | -4.993486 |
| 2 | B087 | 0.0200486206 | 0.0200486206 | 5.93659434e-05 | -4.494453 |
| 3 | B085 | 0.0203893139 | 0.0203893139 | 5.93659406e-05 | -4.008883 |
| 4 | B086 | 0.020425796 | 0.020425796 | 4.49043093e-05 | -4.493849 |
| 5 | B083 | 0.0207455329 | 0.0207455329 | 5.93659434e-05 | -4.379639 |
| 6 | B084 | 0.0207638535 | 0.0207638535 | 4.49043139e-05 | -4.877862 |
| 7 | B081 | 0.021270208 | 0.021270208 | 5.93659406e-05 | -3.883836 |
| 8 | B082 | 0.0213609237 | 0.0213609237 | 4.49043093e-05 | -4.368728 |
| 9 | A069 | 0.0272456555 | 0.123639896 | 0.0130537313 | -1.814829 |
| 10 | A070 | 0.0272534808 | 0.123661759 | 0.0130537313 | -1.873997 |
| 11 | A073 | 0.0279331434 | 0.110340784 | 0.0130537313 | -1.431614 |
| 12 | A074 | 0.0279380399 | 0.110357527 | 0.0130537313 | -1.499600 |

Recommend **B087** for the third finalist, after excluding B088 (previous mean-score finalist) and B086 (provisional worst-regression finalist). If those selections change, select the first remaining candidate in the complete fixed-delay ranking.

The primary harmonic winner is B088. The raw harmonic winner is B088.

This is development evidence only. No private validation, new vendor capture, source-model changes, listening verdict or sonic-identity claim. Reports retain raw errors, neutral results, full complex components, manifests, binary/source hashes and all 80 outcomes.

Files: ranking.json (complete board), ranking.csv (compact table), references.json (validated archive provenance), plan.json (frozen objective/policy), verification.json (calibration/hash/error checks), and per-candidate summary.json files.
