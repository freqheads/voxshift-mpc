# Agent100 independent promotion review

Recommendation: **research only; no promotion of a finalist to released DSP or installed MPC.** The completed frozen pass shows useful scalar progress and retained regressions. Sonic identity is not established. No human listening results are available.

## Frozen fresh evidence

096 completed all 126 cases: B088/B086/B087 each 6 inputs x 7 formants, 48 kHz/block 128. Four dry vocal stems and two synthetic inputs receive equal natural/synthetic class weight; four stems do not establish four singers. Exact sources/binaries were frozen before the pass. Each finalist uses one neutral impulse calibration, with offset 0; the original baseline offset is -371. No per-case fit or post-result selection is authorized. Raw and fixed views remain available.

| Finalist | Fixed mixed-dB change, all / shifted | Shifted SNR mean improvement | Worst shifted SNR change | Worst shifted spectral change |
| --- | ---: | ---: | ---: | ---: |
| B088 | -6.145825 / -4.264957 | +3.991494 dB | -0.631994 dB | +0.863125 dB |
| B086 | -5.443227 / -3.445260 | +3.916880 dB | -0.767298 dB | +0.935789 dB |
| B087 | -5.648240 / -4.172408 | +3.992905 dB | -0.636973 dB | +0.853341 dB |

The mixed score averages residual RMS dBFS and spectral RMSE dB deltas; it is descriptive, not a perceptual distance. All-case means include stronger neutral improvements. Separate shifted means also improve, but every finalist has3/36 shifted SNR/residual regressions; spectral regressions occur in 8/36 (B088), 13/36 (B086), 7/36 (B087). Worst residual regressions are +0.625628/+0.760933/+0.630607 dB. Envelope and absolute-level regressions also remain. Candidate shifted fixed SNR means are still approximately -0.91 to -0.99 dB. Neither improvement nor any of these absolute metrics alone establishes an audible pass/fail.

## Promotion gaps

1. **Perceptual evidence:** no listener trials or acceptance results exist. 098 prepares full raw processor discrimination sessions, including startup, coloration and delay cues. Those sessions do not isolate incremental formant transformation. Four planned repeats per case are counterbalancing, not evidence of statistical power or equivalence.
2. **Shifted behavior:** development and fresh regressions remain. B088 has a larger event-adjacent step after Formant returns to zero in 092; immediate-boundary-only checks would miss it. Startup peak ~0.00615, bounded silence residues, polarity asymmetry and level-dependent scaling need product decisions and further targeted work. No click/audibility threshold was supplied.
3. **Control safety and exact coverage:** isolated NaN Output/Drive/Mix cause nonfinite audio in tested older B variants and default. This is inherited; it is not a demonstrated new finalist-specific defect. Finite-control renders passing does not satisfy invalid-control safety. 089 only exercised B082-v2/B084/default; 091 adds B086; 092/093 include B086/B088; 094 covers B086/B088. B087 lacks most targeted functional coverage. No finalist passed every audit.
4. **Rates, latency and target resources:** qualified scope is bounded 48 kHz native testing. Exploratory finite 44.1/96 kHz output does not establish rate-correct behavior. B reported latency 2417 samples and neutral wet impulse 2419 differ from default 2048; extra reported delay is 369 samples/7.688 ms at 48 kHz. Desktop adapter-inclusive timing and short renders do not establish real-time deadlines, memory limits, or MPC performance. No target hardware/resource budget was supplied.

## Selection and provenance

099 independently reconstructs B088 mean selection and B086 worst-individual-regression selection across all 80 declared outcomes. 097 supplies the separate development harmonic/phase criterion for B087. All previous recordings are development; historical nested heldout labels confer no fresh status. Frozen source/binary hashes and 096 execution linkage support separation of selection from validation. The historical adapter byte snapshot remains unavailable although its hash is retained; exact reproducibility has that limit. 096 preserved one interrupted initialization before any successful case render; it reports no completed-case rerun. These facts support auditability, not an unrestricted claim of unbiased perceptual equivalence.

Root reports the default-preservation, generator-reproduction and repository tests pass. I did not independently rerun them; they support compatibility/reproducibility, not listening acceptance or MPC qualification. Documentation now explicitly distinguishes exact-binary audit coverage.

A future promotion proposal needs predeclared product acceptance criteria, actual blinded listening results under a suitable analysis, exact-finalist safety/transition/routing/state coverage, supported-rate and latency qualification, and real-time resource measurements on MPC. Preserve these frozen results; any new model tuning requires a new development identity and newly reserved validation inputs.

Review scope: scalar reports, protocol, provenance and documentation only. No model changes, tuning, audio listening, protected implementation inspection, or commits. Full structured evidence and hashes are in report.json.
