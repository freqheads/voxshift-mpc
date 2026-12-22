# P100: all controls, native measurements and working buttons

P100 compares intended control behavior and Little AlterBoy similarity without
requiring bit-identical reference audio. The current production-source changes
fix the Robot target and the tracker's 65 Hz search boundary. The skin changes
make Transpose, Quantize, Robot, both preset arrows and the preset menu respond
to a press. New TD-PSOLA and Drive implementations remain research candidates.

The adopted [protocol](../../evidence/parameter-100/PROTOCOL.md) fixes controls,
signals, timing, metrics, screening budgets and retention before capture.
[The registry](../../evidence/parameter-100/agents.json) records actual agent
launches: all 100 unique agents completed. The final capture ledger contains
1,255 physical outputs (1,012 native and 243 reference), including all 22
original auxiliaries. Planned roles are not counted as completed work. The
[selection review](../../evidence/parameter-100/agent085-selection.md) records the
decision before the two subsequent complete native matrices described below.

## Production changes and controls

Robot now targets MIDI 60, approximately 261.63 Hz, plus the Pitch setting.
The previous target was MIDI 72, an octave above the measured reference target.
Quantize rounds the detected input note before adding Pitch. Transpose keeps its
continuous offset. The original control IDs, parameter order and saved-state
layout are preserved. The historical factory name `Robot C5` remains at preset
index 5 for compatibility; its Pitch setting is zero and its corrected target
is MIDI 60. Its −3 setting is Output trim in dB.

The tracker now includes the lag at the 65 Hz threshold crossing and its
parabolic neighbor. The previous integer search stopped before that crossing.
This repairs a specific search defect, rather than qualifying every source or
every frequency between 65 and 1000 Hz. Production still uses a shared tracker
fed by the stereo average: opposite-polarity channels can cancel, and independently
pitched left/right Robot tracking is not established by the Transpose test.

Formant remains `2^(semitones/12)`: 0.5× at −12, 1× at zero and 2× at +12.
Link adds nominal Pitch to Formant, while the displayed Formant value stays an
additional offset. Mix retains its measured linear law, Output remains the
post-mix dB gain, and Bypass selects latency-aligned dry audio while overriding Output.
An overall neutral pad or reference-like startup noise was not added.

The [skin verification](../../evidence/parameter-100/agent081-ui-review.json)
checks the complete button faces/captions, all seven preset choices, arrow wrap
and a single-press menu. Eight actual Chrome checks and nine native/asset checks
pass; the old pre-concept-binary comparison is unavailable in this worktree.
Seven retained factory/manual preset audio pairs match exactly after equivalent
control/reset preparation. Actual installed MPC touch interaction is a separate
check and has not been performed for these changes.

All 22 originally planned auxiliary outputs have now been captured: 14 preset,
four meter and four state outputs. Both new state pairs reproduce full native
state, saved chunks and 156,000 stereo frames exactly; the legacy 0.1 fixture
restores too. The original meter campaign preserves its initial snapshot-loss
failure and the observed 158 notifications versus its declared 157-count screen;
that screen was not changed to declare a pass. Valid preset/state restoration
does not establish rejection of malformed state or seamless live switching.
The source-only [state boundary review](../../evidence/parameter-100/agent082-state-boundary-audit.md)
also records preexisting framework limits: nonfinite native controls are not
universally rejected, and a rejected truncated restore can partially change
state. Python adapter validation is separate from native safety; no malformed
state or nonfinite native-control qualification is claimed here.

## Full native development matrices

The original baseline contains 338 physical outputs from the actual native
plugin and the normally licensed installed Little AlterBoy VST3. Each new full
native run has 173 unique sonic outputs, four impulse contexts and silence:
178 outputs, zero unavailable states and no successful retries. The 196 logical
sonic rows retain aliases where captures share the same control vector.
This is the declared isolation matrix and fixed sentinels, rather than every
parameter combination. Preset, meter and state checks are counted separately.

Both new runs use the exact baseline inputs, including all four development
vocal excerpts at their original levels. They run at 48 kHz with 128-frame
callbacks, 250 ms leading silence and a one-second tail. Comparisons use the
original single neutral delay per processor, unchanged bands/windows and union
masks. No per-case delay, gain or polarity fitting is introduced. Reference
captures are hash-verified and reused without loading the reference again.
The held-out collection remains closed.

The C011 production build has 166 matching output-WAV hashes among its 174
sonic-and-silence files. All eight changed files are Robot cases. This includes
four natural inputs, H125, CSTEP and the two +7 Pitch contexts. All four impulse
contexts complete too. The broad successful audio was independently read twice,
its features recomputed, and then disposed under the predeclared policy. Those
matching digests attest acquisition-time file equality; the disposed candidate
audio is not represented as a currently retained listening archive.

[Production descriptors](../../evidence/parameter-100/production-full-matrix-descriptors.json)
and [grain descriptors](../../evidence/parameter-100/grain-full-matrix-descriptors.json)
retain every logical case, absolute levels, peaks, exceedances and changes.
The following medians are descriptive aggregates over the declared windows and
channels. They are not a whole-plugin score or a perceptual acceptance test.

| Control family | Production shape error, dB | TD-PSOLA shape error, dB | Production absolute level error, dB | TD-PSOLA absolute level error, dB |
| --- | ---: | ---: | ---: | ---: |
| Pitch | 6.259 | 4.012 | 3.503 | 2.371 |
| Formant | 5.367 | 4.271 | 3.695 | 2.535 |
| Drive | 3.866 | 3.688 | 1.975 | 1.975 |
| Mix | 2.800 | 1.654 | 1.182 | 0.709 |
| Link | 5.464 | 3.273 | 3.660 | 2.371 |
| Modes | 5.289 | 3.124 | 3.583 | 2.650 |
| Bypass | 1.626 | 0.934 | 0.410 | 0.028 |

Output has no reference counterpart and receives zero reference weight. Its
separate analytic gain checks pass all 282 measurable channel/scope observations,
with maximum gain error about 0.000002424 dB. Bypass is judged against its own
aligned input as well as reference descriptors: a reference-relative spectral
difference alone does not imply a failure of the dry path.

Per-case regressions remain material. H250 at Formant +3 worsens shape error
from 2.547 to 3.793 dB even though its level improves. The quiet D002 excerpt
at Formant −12 worsens absolute band error by 2.347 dB. Only eight of 26 grain
Formant shape windows meet the original 3 dB screen, and only two of 52 channel
level observations meet ±1.5 dB. The family medians do not erase those results.

## TD-PSOLA: implementation and remaining differences

C010-r5 uses separate analysis and synthesis clocks, a unit-rate delayed
source-time cursor, immutable pulse births, support `T/F`, read coordinate
`a + F*(t-s)` and constant pulse amplitude. The actual compiled query/export-off
siblings produce equal audio in all 14 retained static pairs. Its scheduler
implements Transpose, Quantize and Robot, and Link within the qualified formant
ratio range. Combined linked ±24-semitone formant extremes deliberately select
the aligned legacy engine instead of pretending the grain path covers them.

The fixed-gain study explains why constant amplitude is the preferred
continuation. The previous `F/P` amplitude adds a predictable level swing;
`sqrt(F/P)` reduces it but still tilts levels. At the five matched isolated
H250 states, constant amplitude narrows steady reference-relative RMS errors
to about +2.03…+2.37 dB. It preserves pulse amplitude rather than asserting a
universal overlap-energy normalization. The retained H250 neutral diagnostic
remains close to its fixed-delay source without adding input-independent noise;
that observation does not establish transparent neutral behavior on all inputs.

The [retained static mode results](../../evidence/parameter-100/agent061-report.md)
resolve 22 of 23 declared windows within the original 20-cent pitch budget;
one linked +24 fallback fundamental stays unresolved. Quantize's maximum
resolved target error is 0.410 cent, Robot's is 1.787 cents, and linked ±12
cases use real grains. Two Quantize plateaus still differ from the reference
by approximately 97 cents, showing a remaining near-boundary mismatch. The
observations do not distinguish a fixed threshold offset from hysteresis or
other tracking effects. RH65 Robot peaks reach 1.194 in
floating output. Above-unit samples are headroom observations, not evidence
that floating audio has been hard clipped.

The full matrix improves several descriptor families, but reference level and
shape differences remain above the original screening budgets in many cases.
All-rate native execution, rapid automation, unvoiced transitions, aliasing,
CPU, MPC hardware and listening acceptance remain separate requirements.
The analytic geometry proof does not qualify arbitrarily rapid generation
toggles. This candidate is compiled and testable; it has not replaced the
production engine or the installed MPC plugin.

## Drive and preservation decisions

C033 improves even-harmonic phase orientation but worsens some spectral cases.
C035-r2 improves the relative Drive taper and compression; its 44 actual native
development outputs retain absolute-level and harmonic tradeoffs. Fourteen of
18 absolute H1 errors worsen despite the improved relative gain law. The
even-harmonic deficit and recovery uncertainty remain. These candidates stay
experimental. Correct Mix, Bypass, Output and neutral laws are preserved.

No measurement here claims sonic identity. Sparse harmonic grids can give a
narrow envelope-fit minimum on the wrong pitch family; unresolved fundamentals
and quiet-source floors remain visible. Natural excerpts and raw/fixed-time
features are retained in the original acquisition records. Listening preparation
alone is not a listening verdict.

## Build and reproduce

Use the pinned DSP Lab interpreter/dependencies described in
[DSP_LAB.md](DSP_LAB.md). [PARAMETER100_API.md](PARAMETER100_API.md) documents
the public case matrix, source/runtime guards, once-only capture, failures,
retention, control order and descriptors. The domain API guides cover Mode,
Pitch family, Mix, Output, Drive balance/bias and pulse support. Normal released
plugin use does not require DSP Lab.

For current production source, the standard build remains:

```sh
python BUILD_VOXSHIFT.py --native
python -m unittest discover -s tests -v
python -m unittest discover -s mpc-skin/tests -v
```

No new installation, main merge or push is part of P100. Use the documented
desktop/full build and installation commands when deploying an approved build.
Native tests do not qualify ARM execution or an actual MPC UI session.

The final local main suite runs 168 tests: 163 pass and five older optional-model
checks skip because their complete three-binary cohort is absent. The skin suite
runs ten: nine pass and the unavailable pre-concept-binary comparison skips.
Existing C011 verification adds 25 actual native audio checks; the eight Chrome
checks retain their original provenance. The
[test record](../../evidence/parameter-100/final-test-verification.json) distinguishes
newly executed suites, retained checks and each full-matrix binary.

To regenerate an anonymous full-matrix descriptor report from the completed
local acquisition records, select a new output filename:

```sh
python -B evidence/parameter-100/summarize_full_matrices.py \
  --baseline /private/tmp/voxshift-p100-runs/baseline-001/report.json \
  --candidate /private/tmp/voxshift-p100-runs/grain-full-matrix-001/report.json \
  --protocol evidence/parameter-100/protocol-v2.json \
  --output /private/tmp/voxshift-p100-grain-descriptors-new.json
```

This analysis checks result/persistent metadata hashes and never renders or
claims to recover disposed audio. It preserves every row and leaves Output-only
comparisons explicitly analytic. Baseline reference files and the recorded local
build/runtime remain necessary for new capture work. Historical F100/F200/F300
generators now default to the original source snapshot under
`evidence/formant-100/sources/released-parent`, pinned to `a6bdc5f`, so production
fixes cannot change B086/B088 anchor hashes. An explicit `--frozen-project`
remains available; historical byte checks still reject a different parent.

Two whitespace flags are intentionally preserved in frozen research artifacts:
`agent023-source-diff.patch` and `agent027_publish.py` under
`evidence/parameter-100`. Their original bytes are bound by acquisition-time
hashes. They do not change the plugin's behavior; a whole-change
`git diff --check` reports these historical lines.

A separately authorized cleanup subsequently removed 71,922 older candidate
WAV payloads from six F100/F200/F300/F400 scratch roots, retaining source,
metrics and manifests. The cleanup coordinator confirmed that all P100 runs,
models, environments, private inputs, F500/direct-verification evidence and
canonical/fresh-finalist validation roots were untouched. Historical acquisition
reports are not rewritten to imply those older broad candidate WAVs still exist.
The separate cleanup's scalar log has SHA-256
`b397824a2542d1b237171ba7c34a10510950288cd05f5984c54f2ba0f0a938ad`.
