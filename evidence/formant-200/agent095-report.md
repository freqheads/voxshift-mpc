# Agent 095 independent selection audit

Complete: **84/84 outcomes C004–C087**, **12 eligible nonanchors**, **35,450 checks, 0 failures**.

Primary independently reconstructed from the 24 natural shifted rows: four natural probes equally weighted, each with all six nonzero settings; both residual RMS dBFS and spectral magnitude RMSE dB retained. No neutral or synthetic row enters the primary. All 36 shifted rows and both component deltas enter the protocol minmax selection.

| Role | Candidate | Primary mixed vs B088 | Residual mean | Spectral mean | Maximum shifted component delta |
|---|---|---:|---:|---:|---:|
| Mean winner | C069 | -0.229177396293689 | -0.239285343406205 | -0.219069449181173 | 3.747767233510253 |
| All-shifted minmax winner | C057 | -0.155825657559038 | -0.123517027009293 | -0.188134288108784 | 1.239239018109515 |

Natural-only minmax independently also chooses C057, +1.239239018109515 dB. C069 worst case is user-03/formant-m3 residual, +3.747767233510253 dB. C057 worst case is user-03/formant-m12 residual, +1.239239018109515 dB. These are development tradeoffs; reserved validation criteria are not used to filter development finalists.

Eligibility follows the adopted development rule: nonanchor and strictly negative natural shifted primary mixed mean vs B088. C058 (B086) and C059 (B088) are controls and excluded. Twelve models qualify; eligibility does not imply both component means improve. The later reserved criteria require both component means and the separate +1 dB case bounds against both comparators.

Exact ties use deterministic IDs for minmax; primary ordering uses the declared 1e-9 tolerance followed by natural worst regression, synthetic shifted mean, then ID. Winners have no numerical ties.

All 42 rows per candidate were linked to the archived original and B088 scalar summaries. Both raw and fixed-offset component deltas were independently recomputed from the underlying study metrics, then compared with all supplied aggregates and scores. Natural/synthetic, shifted/neutral/all, raw/fixed-offset, and original/B088 remain separate in report.json and all-row-deltas.csv.

Independently verified all candidate source snapshots and generated source identities, executables, build identities, candidate manifests, model provenance, study summaries, framework, adapters, generator, builder, historical summary/manifest hashes, and DSP Lab pin. DSP Lab pin: ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634. Neutral deltas remain separate; pre-placement models have exact zero deltas, while post-placement models show small numerical deltas (up to 2.320437421543531e-6 dB), not primary improvements.

The preserved adapter bootstrap failure remains at /private/tmp/voxshift-f200-adapter-anchor-001/failure.json, candidate C059, error `'list' object has no attribute 'read'`. It is an earlier failed attempt, not an omitted final outcome. Its hash and content are retained in report.json. The separate /private/tmp/voxshift-f200-agent059/audit.json contains 537 passing checks and confirms C059 matches the historical B088 scalar metrics; this audit separately verified all its raw/fixed residual and spectral deltas are zero.

Agent 094 was informed to exclude the two selected IDs when choosing the third harmonic/phase model.

No new private F200 manifest, audio, or output was accessed. No renders, tuning, source changes, or commits were performed. This is scalar development reference-fidelity evidence; no listening, sonic identity, equivalence, hardware, or promotion verdict is made.

Files: report.json (full outcomes/checks/grouped metrics and identities), rankings.json / rankings.csv (complete rankings), all-row-deltas.csv (14,112 component-pair rows), audit.py and finish.py (independent reconstruction).

## Full primary ranking of eligible candidates

| Rank | Candidate | Primary mixed dB | All-shifted maximum dB |
|---:|---|---:|---:|
| 1 | C069 | -0.229177396293689 | 3.747767233510253 |
| 2 | C065 | -0.175361875652310 | 4.135756295345722 |
| 3 | C057 | -0.155825657559038 | 1.239239018109515 |
| 4 | C073 | -0.138037512467597 | 3.845044855331793 |
| 5 | C081 | -0.134452877704639 | 6.493011106274899 |
| 6 | C045 | -0.099859225723550 | 3.577198389645773 |
| 7 | C053 | -0.087751312395734 | 2.038832582778104 |
| 8 | C077 | -0.077060397279396 | 6.802480808233831 |
| 9 | C061 | -0.060479305243018 | 2.194167651827410 |
| 10 | C071 | -0.054521041241351 | 3.531678081666257 |
| 11 | C085 | -0.035741117305622 | 6.455986995907445 |
| 12 | C067 | -0.019860187510770 | 4.052475222805604 |
