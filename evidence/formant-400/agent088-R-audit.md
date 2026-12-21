# Agent 088: independent frozen R audit

Status: complete_R_audit_pending_S_finalist_selection.

All 80 R declarations have 154 cases and 96 equally weighted natural shifted primary cases. Recomputed candidate-minus-comparator changes and every aggregate from DSP Lab absolute metrics for raw/fixed views and original/B088/P001. Audit errors: 0; scalar/export mismatches: 0.

Development eligibility: 50/80; peak: 15, persistent_first_peak: 35. No R candidate improves both B088 component means. No R candidate passes the +1 dB natural shifted component guard against B088.

| S parent | Clock | Slot | Primary mixed dB | Residual mean dB | Spectral mean dB | Worst shifted component dB |
|---|---|---|---:|---:|---:|---:|
| R009 | peak | primary | -0.105507606653 | -0.519934005254 | 0.308918791949 | 7.752465628310 |
| R008 | peak | least_worst_shifted_component | -0.057633071627 | -0.453228727812 | 0.337962584557 | 7.482214704167 |
| R049 | persistent_first_peak | primary | -0.212953997229 | -0.441119414397 | 0.015211419939 | 4.630768746467 |
| R069 | persistent_first_peak | least_worst_shifted_component | -0.171111194522 | -0.396730419598 | 0.054508030554 | 4.411607304846 |

The six reset-zero initial-phase declarations use R049. Natural-only and all-shifted least-worst definitions select the same four parents. Controls remain separate and ineligible, including the lower mixed score of exact P001. Existing exact B088/P001 replay evidence covers all 154 cases per control.

Every individual scalar, regression and original comparator result is retained in the independently checked 73920 CSV rows; checksums, per-model component summaries and guard counts are in the compact JSON report. Full aggregate slices and every expanded guard violation remain in the exact full local audit. 3923 distinct frozen tracked paths were checked; the original adapter snapshot remains f537821758e12e982ca4689ad09cbdfb3137a6f79eb0af3df5125dd601c8c2c1.

No source changes, rendering, new waveform measurement, protected vendor inspection or F400 private manifest/audio access were performed. Recorded DSP Lab finite-audio validation and archived metrics are reused; this audit does not independently remeasure the audio. Overall finalist selection remains open for the later S/phase results.

Packaging only: the original 35,000,553-byte JSON is preserved at `/private/tmp/voxshift-f400-agent088/full-R-audit.json`, SHA256 `f33dcde0ad5e3849bbec0849572ce997873bc8340ce770b485c95a2368163be7`. The compact report links this identity and all CSV checksums; no case or metric was removed from the retained evidence.
