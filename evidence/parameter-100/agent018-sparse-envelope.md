# Agent 018: sparse harmonic-grid identifiability

Completed scalar/source audit; no new audio, host use, tests, builds or runtime changes. Historical agent 024/027 captures are not current r 5 qualification. The completed 061 r 5 pilot is separate evidence (14 pairs/28 outputs), not reassessed here.

H 1000 neutral supplies only eight exact-grid harmonics in the declared 200–8000 Hz fit:1000,2000,...,8000 Hz. A measured 1000.213 Hz grid would leave seven through 8000 Hz. The three synthetic Gaussian peaks at 800/1600/3200 Hz have widths 180/240/360 Hz;1000 Hz spacing is about 5.56/4.17/2.78 times those widths. No observation directly locates a peak between occupied harmonics. An arbitrary smooth perturbation that vanishes at these eight samples can change intervening peak positions without changing the sampled loss. Identification therefore depends on the assumed fixed envelope family, not sampling alone.

The fit profiles a common dB offset and scans one shift on a 0.05 st grid. Eight cells give at most seven relative amplitudes; fitting shift and offset leaves six nominal residual degrees of freedom under an independent-error model that this evidence does not establish. At the 2000 Hz alternate grid only four cells remain (two nominal residual degrees). More cells at a 500 Hz grid do not establish actual 500 Hz excitation: missing odd partials matter.

| Historical H 1000 neutral diagnostic | Harmonics | Fit shift st | RMS residual dB | Near-min width st |
|---|---:|---:|---:|---:|
|500 Hz alternate grid|16|1.90|31.951448|0.15|
|1000 Hz intended grid|8|0.00|0.000005484|0.30|
|2000 Hz alternate grid|4|0.00|0.000004489|0.20|

Agent 024 and both 027 gain variants agree on these scalar fits;027 reports exact neutral PCM equality between variants and originalr 2, not independently audited audio equality here. The wrong 500 Hz grid has the narrowest minimum despite a 31.95 dB mismatch. The 2000 Hz subset has a slightly smaller residual than the supported 1000 Hz family. Neither minimum width nor smallest residual can choose the fundamental. Existing spectral/family adjudication supports 1000.213 Hz and retains all 33 YIN alternatives; submultiples remain recorded as nonprimitive. Other unresolved families elsewhere must remain unresolved. Intended and observed grids stay separate witnesses.

The 729 ideal-model calibration evaluations recover exact shifts with negligible residual, demonstrating equation/search consistency only. Its 27 output 1000 Hz evaluations (including theoretical sparse stress) span 0.20–2.45 st widths. No input floor activates in calibration. Adding a constant dB level cannot add shape information once offset is profiled. Agent 017 actual H 125/H 250 minima are 0.20–0.45 st wide while LAB model residual reaches 8.97 dB; a sharp minimum can precisely identify the best wrong model. The+0.25 dB² loss threshold has no noise model, coverage calibration or physical-confidence meaning. The 0.05 st grid is numerical spacing, not formant accuracy.

H 1000 measured rows here are neutral only, at 48 kHz; no LAB H 1000 comparison, nonzero H 1000 Formant qualification, continuous-F 0 coverage or natural-source E-envelope calibration follows. Keep raw levels, off-grid/high-band witnesses and neutral residuals alongside fitted shift. Do not select a favorable family, replace quietD 002 or infer listening equivalence. Sparse peaks and floor-sensitive alternative grids remain limitations.

## Digest bindings checked

- `shape-calibration.json` SHA 256 `2300307c2dfd42be77477317456723c508c9520aa8a118f3adbfdb8d8b0434a4`
- `agent017-formant-envelope.json` SHA 256 `5f3874659ec7829d9049bc2aeacc17cc3738c60b62cb327717a959c69e581b83`
- `agent024-compact-report.json` SHA 256 `396d6db1359de1cf1c3d5fb36e91e953373b361cecb31886003d0965a1b2398f`
- `agent027-summary.json` SHA 256 `7a9acab32da037feee1a82959319a3427d6bd936a4d31dc0be2c5017bf8c180f`

14 existing available links match:017 calibration/proof/script, protocol, current feature source and extracted shape function,024 analysis/capture/build reports,027 analysis/capture/publication scripts and 027→024 report. Shape function SHA 256 `2d5eeebfb2c3260c1d1905731ebfe17407234507768a80f879e6253d8d3b0552`. No private manifest, PCM or binary hashes were opened; retained full-report/feature/audio links were not reverified.
