# F500 agent091 independent development reconstruction and phase declaration

Final selection is now **T045 (lowest primary), T040 (lowest worst), and T077
(additional mechanistic alternative)**. The pre-diagnostic development report
and phase-plan hashes below remain unchanged. Final status and complete evidence
are in `agent091-selection.json` and `agent091-diagnostic-audit.json`.

All 80 declared non-control configurations T005–T084 passed this independent
retained-evidence audit. The unchanged `formant500.load_catalog` and
`formant500.aggregate` reproduced every aggregate and namespaced row field
exactly from the four retained study summaries versus original, B088 and S003.
Both raw and independently calibrated fixed-neutral-offset views remain intact.

This verifies 16,800 development cases, including 10,560 primary cases, 320
calibrations and 17,120 candidate/reference capture-manifest pairs. The audit
checked 91,779 distinct file identities, the public development/precontrol seals,
all 82 preflight binary/source identities, all 82 declared generated source
projects, the exact 3,449-file executing dependency inventory, compiler frontend,
backend, SDK settings, framework, and each retained native run's snapshot,
binary/build, manifests, readback, scalar rows and retention decision.

The successful broad-search audio was explicitly disposable. **Zero disposed
broad-search audio files were rehashed or remeasured.** This is retained scalar
and provenance reconstruction. The original complete native second-read pass is
consistent with the retained evidence, but cannot be repeated on unavailable
audio. Separately, 214 still-retained historical reference WAV files were
rehashed against the archived capture identities. No candidate or reference
audio was rendered by this agent.

All 80 complete configurations have negative mixed primary means and are
development eligible; 19 improve both primary mean components against B088.
The primary score is the equally weighted mean across 22 natural inputs and six
nonzero formants, of 0.5 times the residual RMS dBFS delta plus spectral magnitude
RMSE dB delta. Natural neutral and synthetic cases retain zero primary weight.

| Selected deterministic role | ID | Primary mixed dB | Mean residual delta dB | Mean spectral delta dB | Worst natural shifted component delta dB across original and B088 |
|---|---|---:|---:|---:|---:|
| Lowest primary | T045 | -0.4836450042239775 | -0.8066763935663877 | -0.16061361488156728 | 5.028220944850883 |
| Lowest worst | T040 | -0.3019108401053572 | -0.7134467415878892 | 0.10962506137717483 | 4.37038958958831 |

These are distinct exact native binaries. T040's positive mean spectral delta
is retained explicitly. The worst criterion is the maximum residual or spectral
component delta among all 132 natural shifted cases across **both** original
and B088 fixed-neutral-offset views. Ranking ties use ascending candidate ID.
Complete scores, comparator means/medians/counts, worst-case ties and rankings
are in `agent091-report.json`; each model also has a bound scalar artifact with
per-input component means/medians in both views and all five direction/subset
groups, and every positive component regression against all three comparators.
The original bound summaries retain all absolute rows, by-suite and by-direction
results and their exact recomputed aggregates.

## Declared diagnostic subset and method

`phase-selection-plan.json` was emitted after all 80 configurations completed
and before any selected-candidate diagnostic rendering. Its SHA-256 is
`e25072e65f9399db2a28c33f95ad31d0c11bd737523cb7d846ca22bc23239214`.
It binds exact summary and binary identities, the existing F500001 board and
all twelve input/reference capture identities.

The lowest-primary eight, in ranking order, are T045, T053, T047, T063, T055,
T061, T077 and T071. The lowest-worst eight are T040, T032, T024, T015, T016,
T007, T008 and T023. Their deduplicated union contains 16 configurations.

The fixed comparison uses baseline, gaps of 1111/2765/4983 frames, and 125/500 Hz
conditioning, each at Formant -3/+3. It retains all twenty H2/H3
condition-minus-baseline phase-contrast errors versus the existing reference.
DSP Lab harmonic projections use 250 Hz, channel 0, frames 144000..240000 and
H1..H8. Each selected harmonic in candidate/reference baseline/condition must
be at least -80 dBFS and within 60 dB of its projection's strongest harmonic.
Any missing or unreliable selected contrast makes that model diagnostically
unrankable. There is no contrast dropping, fitting or imputation.

The mechanistic selection metric is the equally weighted **mean absolute
wrapped-angle error** over all twenty contrasts, preserving F400's existing
meaning. Root clarified this before this declaration and before candidate phase
data: the initial RMSE proposal was superseded. RMSE, maximum error and all
per-contrast errors remain descriptive. Phase has zero primary weight.
Mechanistic ties use primary score, then candidate ID.

At this pre-diagnostic declaration, the third slot was deliberately held for
agent092 diagnostics. It could
select only an additional exact distinct eligible binary in this subset with
both mean components strictly below zero versus B088. T008, T016, T024, T032
and T040 fail that extra condition and cannot occupy this slot. No third is
forced if no valid additional alternative remains. No harmonic-superiority
claim extends beyond this declared subset.

## Final retained-audio audit and selection

Agent091 independently reread, rehashed and projected all 192 retained candidate
diagnostic recordings, twelve existing reference recordings and twelve existing
B088 recordings. All 192 full and coherent-window metric pairs, physical controls,
normalized readbacks, frame counts, input/output/manifest identities, first and
second-read records, calibrations and all 320 mandatory phase contrasts reproduced
exactly. All 320 contrasts are reliable; all sixteen models are rankable.
The root's exact plan/freeze capture authorization and the full 3,449-file runtime
were verified, including a second runtime/source/binary check after the audio
readback. This agent performed no render or new reference/control capture.

T077 has the lowest all-twenty-contrast MAE in the declared subset:
**1.5686737434453395 rad**. Its primary score is -0.45865389699885606 dB;
mean residual and spectral deltas versus B088 are -0.7731875288568175 and
-0.14412026514089465 dB. Its exact binary differs from T045 and T040, so it fills
the additional mechanistic-alternative slot. The primary, worst and mechanistic
winning metrics each have one exact winner; no tie is unresolved. The final
mechanistic ranking uses MAE, then primary score, then ID as declared.

All sixteen candidate phase MAEs exceed the existing B088 MAE of
**1.139033056019121 rad**. Across the complete 320 contrasts, 212 candidate
absolute wrapped errors exceed their existing B088 counterparts. Every contrast
and all 212 positive changes are retained in the independent diagnostic audit.
No phase-improvement threshold versus B088 was predeclared, so none was added
after observing these results. Choosing the lowest eligible subset alternative
does not establish mechanistic superiority, phase fidelity or qualification.

`agent091-selection.json` has status
`finalists_selected_before_reserved_access`, complete summary/build/binary
bindings, eligibility exclusions, all rankings and explicit tie evidence.
Its SHA-256 is
`b2b21d43d64f3508b9b36b6ee08b06d37b0e6961945fb922ea342e1548aeb3a1`.
The independent diagnostic audit SHA-256 is
`cc51805dbeda2d92219ff9d9b2071e5b1e90088f5509291b6a16034c27d7d449`.
Its reproducer is `reproduction/agent091/finalize.py`; the successful complete
readback log is `reproduction/agent091/finalize-attempt001.log`.

The complete final source/binary/runtime/reference/adapter/protocol seal and
independent agent094 public-only attestation still precede all new F500 private
access. No reserved evidence has been read by this agent.

## Artifacts and scope

- `combined-development.json`: all 80 exact retained summary path/hash records;
  SHA-256 `136f2730b9204e0374c717eb3e10e53535bd28f1132bba85cd6a7d8b8d1425d1`.
- `agent091-report.json`: full audit and selection evidence; SHA-256
  `784b1cb6e18b2e8fc831679655800324b58430e4848b1f5f07e361cea541fbdc`.
- `reproduction/agent091/recompute.py`: executable read-only reproducer using
  the frozen `/private/tmp/voxshift-formant-env/bin/python`; run from the F500
  checkout with `--require-complete`.
- `reproduction/agent091/checked-files.json`: complete checked-file inventory.
- `reproduction/agent091/TNNN-groups-regressions.json`: every model's expanded
  per-input scalar groups and complete positive component regressions.
- `reproduction/agent091/recompute-attempt004.log`: successful complete run.
  Three earlier read-only driver failures are preserved and explained in the
  JSON report: human-readable versus final selection-score fields, absent
  non-control flag versus explicit false, and the reference manifest's absent
  frame-count field. These were audit-format assumptions, not experiment
  discrepancies; no capture, measurement or criterion was changed.

No new F500 private manifest, input, individual source identity or output was
opened. No protected vendor implementation was inspected, no new reference
capture or native rerender occurred, and no source/dependency, criteria,
installation, merge or production change was made. Final at-most-three selection,
complete source/binary/runtime/reference/protocol freeze and independent agent094
public-only attestation must all precede new reserved access. Fresh strict
qualification, functional gates, listening and hardware acceptance remain
separate and unchanged.
