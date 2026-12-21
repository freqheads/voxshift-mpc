# Independent frozen-finalist validation protocol (proposed before outputs)

Objective: measure whether each new frozen finalist improves isolated, nonzero Formant fidelity to the licensed reference on reserved natural vocals relative to BOTH current B088 and the released original. This is reference-fidelity evidence, not a listening-equivalence or hardware-qualification claim.

Before opening the private manifest, freeze at most three finalist source and executable SHA-256 values, both comparator source/binary hashes, reference identity, DSP Lab pin, and this protocol hash. Do not retune, replace a failed finalist, select settings, add/drop inputs, or change thresholds after any reserved output is seen. Any later optimization makes all these inputs development data and requires new reserved data.

Capture all eight inputs at Formant -12, -6, -3, 0, +3, +6, +12 semitones; Pitch 0, Drive 0, Mix 100%, Link off, Transpose mode, Output 0 dB, bypass off. Use 48 kHz, block 128, fresh instances, 250 ms silence preroll, one-second tail, no discarded warmup. Use identical prepared float32 stereo inputs with no output normalization. Verify settings/readbacks, full output lengths/finiteness and frozen hashes. Preserve failures. Capture comparators against the same licensed-reference campaign rather than substituting earlier data.

Retain raw, unfitted metrics. Separately compute the declared fixed-offset view using each processor's single independently measured neutral impulse offset relative to reference. Never fit gain, polarity, per-case time or phase. Preserve reported latency and measured impulse peak separately. Primary ranking uses the fixed-offset view; publish raw results and discrepancies alongside it.

For every case and each comparator separately, compute dR = candidate residual RMS dBFS minus comparator residual RMS dBFS and dS = candidate spectral magnitude RMSE dB minus comparator spectral magnitude RMSE dB. Lower is better. The mixed case score is (dR + dS)/2; this is a mixed dB research objective, not a perceptual distance.

PRIMARY SET: only the six natural-vocal inputs at the six NONZERO Formant values. First average the three negative and three positive settings within each voice with equal direction weight, then average voices equally. Report dR and dS separately in addition to the mixed mean. The primary objective has 100% of ranking weight: no neutral or synthetic result enters it.

Predeclared eligibility: both primary mean dR and primary mean dS must improve (<0) against B088 AND the released original; no natural shifted case may regress by more than +1.0 dB in either dR or dS against either comparator. Report all failures, worst cases, medians, per-voice/per-direction means and counts improved. If no candidate qualifies, retain B088 as the research incumbent; do not relax eligibility. These are conservative engineering selection rules, not universal fidelity thresholds or a release decision.

Rank eligible candidates by primary mixed mean against B088. Exact numerical ties within 1e-9 dB are broken first by the smaller worst natural-shifted regression against B088, then by synthetic-shifted mixed mean against B088, then by frozen candidate ID. Also publish rankings against the original to expose any dependence on comparator.

SECONDARY SETS (kept separate, never averaged into primary): the two seeded diagnostics at nonzero shifts; six natural voices at neutral; two diagnostics at neutral. Within each group use equal input and Formant weights. Publish all-formant means only as explicitly secondary descriptive statistics. A single neutral improvement cannot qualify or elevate a candidate. Synthetic regressions remain visible diagnostic warnings and cannot offset vocal regressions.

No statistical or listening equivalence claim follows from six stems. Any uncertainty interval resamples whole vocal stems, not individual Formant rows, and is exploratory because signer identity and library independence are unverified. Listening, invalid-control handling, state/ABI, routing, automation and MPC hardware qualification remain separate evidence. Do not install a plugin as a consequence of this ranking alone.
