# Agent 100 independent final promotion assessment

**Research-only; do not promote any F200 finalist. Retain B088 as the research incumbent.** All three frozen finalists fail the predeclared fresh engineering rule; no post-validation replacement or threshold change is justified. This does not qualify B088 for release. Fresh report `completed:true` was observed before this assessment.

Independent reconstruction used all 168 completed candidate rows (56 each), raw and fixed-offset component subtraction, primary/secondary means, medians and worst cases. All reconstructed values agreed within 1e-10 dB. Frozen source and own-executable hashes match. No audio was rerendered or normalized, no protected implementation was inspected, and no source/model was edited.

| Finalist | Fixed natural-shifted dR vs B088 | dS vs B088 | Mixed vs B088 | dR vs original | dS vs original | Eligible |
|---|---:|---:|---:|---:|---:|---|
| C069 | -0.074780877 | -0.277340699 | -0.176060788 | -4.305949215 | -1.111241522 | No |
| C057 | -0.094444974 | -0.238012835 | -0.166228904 | -4.325613312 | -1.071913658 | No |
| C053 | -0.321014035 | 0.324113736 | 0.001549851 | -4.552182373 | -0.509787087 | No |

Primary uses exactly 36 natural nonzero cases, equal six voices and equal six settings/directions. Neutral and synthetic results have zero primary weight. The mixed dB objective is descriptive research evidence, not perceptual distance. C069 and C057 improve both primary means against both comparators, but each exceeds the +1 dB case bound against both. C053 also worsens mean spectral error against B088. Descriptive mixed order is C069, C057, C053 against both comparators; eligible order is empty. It is not a new winner selection.

| Finalist | Worst dR / dS vs B088 | Worst dR / dS vs original |
|---|---:|---:|
| C069 | 4.652352 / 1.181217 | 5.459208 / 0.820441 |
| C057 | 1.344631 / 1.322611 | 3.234431 / 1.020689 |
| C053 | 1.164994 / 2.946716 | 2.910413 / 2.177495 |

All individual >+1 dB failure rows, raw/fixed groups, directions, counts and neutral/synthetic summaries are retained in report.json. Raw and fixed primary results coincide against B088, whose neutral impulse offset matches the finalists; original uses its separately measured impulse offset and therefore differs. Raw original results also fail the case criterion. No per-case time/gain/polarity fitting was used.

## Source, development and provenance

All three sources retain pre-placement quadratic wet coloration, integer peak epochs, cubic interpolation and triangle grains. C069 has phase 1.25/support 1/gain exponent 0; C057 phase 1/support 1/gain 0; C053 phase 1/support .75/gain 0. Direct own-source differences versus B088 and each other agree with this declared local search; the causal guard changes with phase/support. ReferenceWet.h and VoxShift.cpp hashes match across finalists and B088. This is a bounded 84-variant local search, not proof of an optimal architecture.

Agent095 independently covers all 84 development outcomes, 12 improving nonanchors and 35,450 checks with no failures. Development mean winner C069 improves mixed mean by -0.229177396 dB yet has +3.747767234 dB worst shifted component; C057 minimax is -0.155825658 mixed and +1.239239018 worst; harmonic selection deduplicates C057/C069 and supplies C053 (-0.087751312 primary mixed). Development is not fresh validation and these original choices remain frozen.

Initial099 found manifest linkage, control mapping/readback, output ownership, immutability and partial-report weaknesses. Root fixed them before freeze; 099 independently rechecked the revised adapter and all eight validation tests passed before private outputs. The frozen adapter is the one hashed here. Earlier failed anchor bootstrap remains a recorded failure; later zero-delta C059 anchors are separate successes.

Comparator executable hashes were frozen before private access. Fresh096 captures both original and B088 against the same fresh licensed-reference campaign, 56 cases and one neutral calibration each; pre/post protection and archives verify, and successful cases were not rerun. Historical B088 source hashes and prior frozen manifest are linked in 096 historical-comparator-provenance.json and before-verification.json. The original historical source identity is retained, but its exact build source snapshot is unavailable; current harness identity does not prove original executable/source equivalence. See report.json evidence hashes and linked096 provenance.

## Exact-finalist functional evidence and remaining release gaps

088 verifies all three exact finalist executables: 18 archived neutral WAVs and 30 fresh inactive-grain branch outputs are byte-identical to B088, including startup. Native ABI, preset routes, cross-instance/legacy state, finite valid controls, dry/bypass within the inherited 1e-6 tolerance, static/scheduled block invariance and frame accounting are covered across all three by 088–093. This supports bounded compatibility at 48 kHz, not sonic identity.

Strict invalid-control safety fails for all three, B088 and original: NaN survives control readback, with Output/Drive/Mix NaN producing nonfinite audio. This is inherited, not repaired or waived by passing finite-input renders. Silent-channel baseline-subtracted leakage is zero in 090 fixtures, while opposite-channel signals can influence left output; no universal channel-independence acceptance was declared.

091 records delayed -3→0 Formant transition steps 0.123010993/0.100668252/0.096039817 for C069/C057/C053 versus B088 0.095356733 and original 0.028755581 later-window maximum. The +256-frame transition is included. Fresh silence peaks at 0.00615476025 in finalists/B088 versus zero in original; scheduled residual silence and low-level floor persist. 093 confirms finite hot renders but records level dependence and DC: max channel means about .00207914/.00203597/.0122670 versus B088 .00119607 and original .0000888731. C053 has the largest DC observation. These measurements have no declared audibility acceptance threshold and cannot be called passes for audible transition, silence or DC quality.

Reported latency is 2417 samples (~50.35 ms) in finalists/B088, wet impulse peaks at 2419; original reports/peaks at 2048 (~42.67 ms). 092 desktop adapter-inclusive CPU is about 1.009–1.048 times B088 and 1.209–1.425 times original in tested settings. This is not a real-time budget, MPC deadline result or hardware qualification. 44.1/96 kHz are explicitly unqualified exploratory observations.

098 predeclares four 48-trial ABX sessions, one per finalist plus B088 baseline; preparation supplies no human results. Startup, level and delay can expose processor identity, and full processors rather than an isolated transform are compared. No listening acceptance, indistinguishability or equivalence conclusion is available. State/ABI measurements do not substitute for target-host integration or MPC testing.

Reserved inputs have six distinct unused numbered source families/four categories, but one locally discoverable dry-vocal library and unverified singer identities; no six-singer, independent-library, population or statistical-equivalence claim follows. No confidence interval or p-value was invented.

Promoting a finalist is unsupported first because all fail the frozen engineering criterion, and independently because strict invalid-control safety, human listening acceptance and target MPC evidence are incomplete. Keep current installed/released behavior unchanged. Any further tuning uses these now-observed inputs as development data and requires newly reserved inputs for a new independent validation.

Artifacts: report.json contains independent scalars, all violating rows and raw evidence SHA-256 identities; assess.py records the reproducible scalar reconstruction.
