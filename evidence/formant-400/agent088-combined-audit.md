# Agent 088: combined R/S and phase audit

Status: complete_combined_development_audit_and_finalist_recommendation. Audit errors: 0; scalar/export/projection mismatches: 0.

Verified all 26 new S configurations (4,004 cases), four exact reused parent controls, source/generator/native-preflight freeze, unchanged R/S aggregation policy and all 24,024 S scalar CSV rows. Combined development has 106 measured configurations, 66 eligible by the declared mixed-mean rule (50 R + 16 S). The 73,920 R scalar CSV rows and exact full R audit remain unchanged.

All 15 frozen phase boards have ten cases and all 16 reliable contrasts. Existing DSP Lab harmonic projections were independently recomputed from archived audio; all scores reproduce. No render, retry, private F400 access or source change was performed.

| Recommended finalist | Selection slot | Primary mixed dB | Residual mean dB | Spectral mean dB | Worst shifted component dB | Phase score rad |
|---|---|---:|---:|---:|---:|---:|
| S003 | lowest_primary | -0.398342601314 | -0.625973417376 | -0.170711785252 | 3.378284086333 | 1.732136263452 |
| S007 | least_worst_shifted_component | -0.081788369004 | -0.048732813090 | -0.114843924918 | 1.709641542216 | 1.732135657681 |
| R067 | lowest_phase_within_declared_subset | -0.050359604138 | -0.256601324251 | 0.155882115974 | 4.532360530806 | 1.378958454680 |

The three source/native binary identities are distinct. R067 is the first ID in the exact lowest phase-score tie with R068, R069 and S021 under the frozen phase ordering. Phase support applies only to the declared subset.

All three recommended finalists retain development individual component regressions above +1 dB against B088; the complete original/B088/P001 guard details remain in the JSON and scalar CSVs. Fresh qualification is a separate unchanged gate and has not been performed by this audit.

The compact R report is 399,170 bytes; its original full JSON remains `/private/tmp/voxshift-f400-agent088/full-R-audit.json`, SHA256 `f33dcde0ad5e3849bbec0849572ce997873bc8340ce770b485c95a2368163be7`. The full S reconstruction remains `/private/tmp/voxshift-f400-agent088/full-S-audit.json`, SHA256 `5c88edd65c58f4ff6b242d1a99ccf09dc691ebd1842d25faa2f9b2515a9a55ae`. Compact packaging removed only duplicate representation; every scalar case and metric remains in checked CSVs.

The initial audit reader flagged the added `retained_case_root` metadata on 616 reused-control rows. Its report, source version and structured log are preserved locally and linked in the JSON. The final proof verifies all 616 exact retained paths, hashes the retained input/candidate/reference audio and capture manifests, and confirms strict equality of every remaining parent-row field. No capture or result changed.
