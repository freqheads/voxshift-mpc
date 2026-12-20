# Agent 099 independent provenance and selection audit

Confirmed **B088** as weighted-mean finalist and **B086** as worst-individual-regression finalist across all 80 declared development candidates. The latter objective minimizes the maximum signed candidate-minus-baseline delta over every case and both residual RMS dBFS and spectral magnitude RMSE dB; it does not average away one bad metric.

| Candidate | All42 mean | Nonzero36 mean | Natural14 mean | Natural nonzero12 mean | Worst residual delta | Worst spectral delta |
|---|---:|---:|---:|---:|---:|---:|
| B088 | -5.271855 | -3.484305 | -4.993486 | -3.024885 | 0.182584 | 3.161874 |
| B084 | -5.229211 | -3.434554 | -4.877862 | -2.889990 | 0.194548 | 3.661995 |
| B086 | -4.793532 | -2.926262 | -4.493849 | -2.441975 | 0.724483 | 1.025308 |
| B082 | -4.758356 | -2.885223 | -4.368728 | -2.296000 | 0.727583 | 1.176938 |
| A022 | -1.737402 | -2.026969 | -2.004449 | -2.338524 | 1.785761 | 2.137231 |

All values are dB changes, lower is better, with the declared fixed-delay policy. Original class-balanced weights are renormalized for each subset. B088 is best mean in each subset; B086 is best minmax individual delta in each subset. Full raw/fixed-delay rankings of all 80 candidates are in report.json.

B086 worst residual is +0.724483 dB at user-00/formant-m12; its worst spectral delta is +1.025308 dB at focus-v1-stereo/formant-p12. B088 has a larger spectral regression of +3.161874 dB at focus-v1-stereo/formant-m12, despite its better mean. The B088 all-case mean is substantially stronger than its nonzero mean, so neutral wet coloration contributes materially; the separate nonzero and natural rankings preserve its mean win.

Coverage: all A009–A080 and B081–B088 outcomes are represented exactly once (80 candidates, 3360 scalar case rows). A009-retry1 and A010-complete are the successful selected retries. B081-score and B082-v2 supply the repaired metadata versions; v1 B outputs are excluded. A022 is the independent best A parent, consistent with a-grid-selection.json.

Verified 248 frozen source hashes, 80 own candidate binary hashes, 80 manifest hashes, 80 study-summary hashes, 80 baseline scalar-summary hashes, 1520 framework hashes and 80 builder hashes. These all match; summary/build/study binary identities also agree. No audio files or protected commercial-plugin binaries were read.

The historical adapter hash 6467c6b3ef927d76828b700c74355b01442ab56100ec584beb6634561bebe89c differs from the current adapter after root added baseline/input-root portability options. This is recorded source evolution, not a failed candidate hash. The exact old adapter byte snapshot was not recovered; the preserved historical hash and independently reconstructed scalar rankings remain available.

Installed DSP Lab distribution direct_url.json confirms repository https://github.com/freqheads/dsp-lab.git with both requested_revision and commit_id ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634, agreeing with requirements-dsp-lab.txt and all80 capture summaries. This verifies installation provenance; no remote refetch or full installed-source byte audit was performed.

Top-level rows correctly classify all prior material as development. Nested historical study summaries still contain historical heldout labels; those confer no fresh-validation status. Scalar development evidence supplies neither listening acceptance nor a sonic identity verdict. Finalist freeze, fresh validation and listening outcomes are outside this current audit and may still be in progress.

agents.json originally had stale launched summary counters. Root updated these during audit; current snapshot and individual statuses are preserved in report.json. All80 candidate outcomes are accounted for, but the overall100-agent completion claim must wait until remaining agents finish.
