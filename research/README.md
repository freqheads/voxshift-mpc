# VoxShift development archive

This archive preserves the technical history behind VoxShift's DSP, interface
and validation tools. The reports describe their recorded source revisions and
measurement conditions. They are background for contributors, rather than
installation or operating instructions for the current plugin.

For current behavior, start with the [documentation index](../docs/README.md)
and [validation overview](../docs/VALIDATION.md).

Reviewed summaries are published with the source. Full local capture ledgers,
frozen experiment copies and rollback packages can be referenced by historical
recipes without being distributed. See [research evidence](../docs/RESEARCH_EVIDENCE.md)
for the content-free archive catalog and reproduction requirements.

## Archived reports

| Topic | Report and reproduction notes |
| --- | --- |
| Measured pitch, formant and output behavior | [Signal measurements](legacy-docs/SIGNAL_BEHAVIOR.md) |
| MPC artwork, controls and image reuse | [Skin implementation history](legacy-docs/CONCEPT_SKIN.md) |
| Callback CPU improvements | [Efficiency study](legacy-docs/CPU_EFFICIENCY20.md) |
| Adaptive harmonic selection | [Experiment and API](adaptive71/README.md) · [Measured results and limits](../evidence/adaptive71/REPORT.md) |
| Low-note model eligibility | [Experiment and API](adaptive72/README.md) · [Measured results and limits](../evidence/adaptive72/REPORT.md) |
| Harmonic rejection and confirmation gaps | [Diagnostic API](adaptive73/README.md) · [Observed causes and limits](../evidence/adaptive73/REPORT.md) |
| Refined harmonic-score extension | [Experiment and API](adaptive74/README.md) · [Rejection screen and retained failures](../evidence/adaptive74/REPORT.md) |
| Verification of harmonic proposals | [Experiment and API](adaptive75/README.md) · [Accuracy gains and transition limits](../evidence/adaptive75/REPORT.md) |
| Residual verification and mixed history | [Diagnostic and API](adaptive76/README.md) · [Exact replay and counterexamples](../evidence/adaptive76/REPORT.md) |
| Nested residual rescue | [Rejected source candidate](adaptive77/STATUS.md) · [Prospective API](adaptive77/API.md) |
| Recent-quarter rescue conjunction | [Rejected fixed hypothesis](adaptive78/STATUS.md) |
| Studio Live continuity comparison | [Recipe and APIs](reference76/README.md) · [Measured differences and limits](../evidence/reference76/REPORT.md) |
| Early formant work | [Study overview](legacy-docs/FORMANT_STUDY.md) |
| First formant study | [Results](legacy-docs/FORMANT100_RESULTS.md) · [API](legacy-docs/FORMANT100_API.md) |
| Second formant study | [Results](legacy-docs/FORMANT200_RESULTS.md) · [API](legacy-docs/FORMANT200_API.md) |
| Third formant study | [Results](legacy-docs/FORMANT300_RESULTS.md) · [API](legacy-docs/FORMANT300_API.md) |
| Fourth formant study | [Results](legacy-docs/FORMANT400_RESULTS.md) · [API](legacy-docs/FORMANT400_API.md) · [Capture contract](legacy-docs/FORMANT400_CAPTURE_API.md) |
| Fifth formant study | [Results](legacy-docs/FORMANT500_RESULTS.md) · [API](legacy-docs/FORMANT500_API.md) · [Model definitions](legacy-docs/FORMANT500_MODELS.md) · [Functional checks](legacy-docs/FORMANT500_FUNCTIONAL_API.md) |
| Parameter and mode behavior | [Results](legacy-docs/PARAMETER100_RESULTS.md) · [API](legacy-docs/PARAMETER100_API.md) |
| Original runtime integration | [Runtime guide snapshot](legacy-docs/RUNTIME_DSP.md) |
| Original tooling setup | [Tooling guide snapshot](legacy-docs/DSP_LAB.md) · [Integration record](legacy-docs/PUBLICATION_INTEGRATION.md) |
| Source recovery | [Recovery record](legacy-docs/RECOVERY.md) |

The [evidence directory](../evidence/) retains source identifiers, scalar
measurements and validation receipts. Large test recordings stay local and are
not distributed with the plugin.

The [migration record](migration.json) records each page's original location and
hash. Page prose, code examples, measurements and recorded source identifiers
are retained; relative Markdown links were rebased for their new location.
Historical commands use their original recorded environments and may describe
older layouts. Follow the current [build](../docs/BUILD.md) and
[development](../docs/DEVELOPMENT.md) guides for new work.
