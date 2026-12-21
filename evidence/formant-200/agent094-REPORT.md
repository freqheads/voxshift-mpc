# Development harmonic/phase finalist selection

All 84 candidates completed all 18 cases (1,512 renders). 12 meet the nonanchor natural-shifted development improvement gate.

Primary ordering: mean across the 12 nonzero cases, two channels and H1..H8 of complex squared error divided by the input peak amplitude squared. Lower is better. Raw and single-neutral-delay phase results are retained. The six neutral cases are separate.

Analysis projects the same absolute recording frames [48000,96000) at 48 kHz. Calibration uses d = lC - lR and Ck exp(+i 2 pi k f d / 48000). No per-case alignment or gain fit. Existing neutral impulse WAV hashes and peaks were independently checked for every candidate; reference bundle hashes match the phase archive.

| Fixed rank | Candidate | Eligible | Nonzero fixed error | Nonzero raw error | Neutral fixed error | Natural-shifted mean change dB |
|---:|---|---|---:|---:|---:|---:|
| 1 | C057 | True | 0.0193698286 | 0.0193698286 | 4.49043139e-05 | -0.155826 |
| 2 | C056 | False | 0.0197316134 | 0.0197316134 | 4.49043093e-05 | 0.573248 |
| 3 | C059 | False | 0.0200372087 | 0.0200372087 | 4.49043139e-05 | 0.000000 |
| 4 | C053 | True | 0.0201333947 | 0.0201333947 | 4.49043139e-05 | -0.087751 |
| 5 | C058 | False | 0.020425796 | 0.020425796 | 4.49043093e-05 | 0.681435 |
| 6 | C052 | False | 0.0207401152 | 0.0207401152 | 4.49043093e-05 | 0.624035 |
| 7 | C055 | False | 0.0211867797 | 0.0211867797 | 4.49043139e-05 | 0.044933 |
| 8 | C071 | True | 0.0215899522 | 0.0215899522 | 4.49043139e-05 | -0.054521 |
| 9 | C070 | False | 0.02181145 | 0.02181145 | 4.49043093e-05 | 0.617948 |
| 10 | C065 | True | 0.0218489849 | 0.0218489849 | 4.49043139e-05 | -0.175362 |
| 11 | C054 | False | 0.0218719551 | 0.0218719551 | 4.49043093e-05 | 0.741324 |
| 12 | C069 | True | 0.0219464787 | 0.0219464787 | 4.49043139e-05 | -0.229177 |

Recommend **C053** for the third finalist, after excluding C069 (mean-score finalist) and C057 (worst-regression finalist). If those selections change, select the first remaining eligible candidate in the complete fixed-delay ranking.

The overall primary harmonic winner is C057. The raw harmonic winner is C057.

This is development evidence only. No private validation, new vendor capture, source-model changes, listening verdict or sonic-identity claim. Reports retain raw errors, neutral results, full complex components, manifests, binary/source hashes and all 84 outcomes.

Eligibility uses the original primary score: equal weighting of four natural probes and six nonzero formants, candidate-minus-B088 mixed residual/spectral metric. Anchors remain on both full boards but cannot be additional finalists. Eligible-only boards are also retained.

Files: ranking.json (complete board), ranking.csv (compact table), references.json (validated archive provenance), plan.json (frozen objective/policy), verification.json (calibration/hash/error checks), and per-candidate summary.json files.
