# Agent087 independent native preflight review

The native experimental source and mapping evidence pass this review. Root can
run the separate source-exact S003/B088 controls. The 80-model development grid
remains gated on both complete 210-case byte replays, agent088's in-process
dirty-state reset/replay, and root's complete development source/runtime/build
seal. No concrete DSP defect was found. This review does not establish reference
fidelity, sonic identity, listening acceptance, hardware or release readiness.

The [machine-readable review](agent087-preflight-review.json) retains every
reviewed artifact hash, all 82 generated-project source/manifest identities,
82 native preflight binary hashes, and 18 checked instrumented binaries. Its
SHA-256 is `8cc4a216edf4f75a265d6026baf376b88bc4a0db2991a918d9ed21e4e1c623f8`.

## Independent checks

I loaded and validated all 80 models and two separate controls with the exact
v3 validator; independently compared every complete source tree and plugin
manifest with v2; and rehashed all 82 preflight binaries against their retained
identities. I reconstructed each of the 18 instrumented headers from its exact
parent plus the declared audit instrumentation and compared the complete result.
Both the original 110-case report and separate 30-case settled-automation report
are hash-bound to their unchanged declarations, preparation records, source
copies, builds and scripts. No render, build, vendor inspection or private F500
access was performed by this reviewer.

The 400 basic and 144 combined-control preflight rows retain finite output.
All 544 full native capture manifests have the declared 144,000-frame output,
48 kHz/block 128, fresh-instance reset, no normalization or host latency fitting,
and physical control readbacks within 1e-4. The 240 neutral/dry/bypass comparisons
are byte-exact to the S003 control; all 288 predeclared coarse formant-peak checks
pass. These recorded audio metrics were not recomputed: successful audio has
been disposed and is unavailable for later rehash.

The independent audit has 140 passing rows:

| Case family | Cases | What is established |
|---|---:|---|
| Ordinary Pitch=0 gap comparison | 16 | Instrumented/uninstrumented output samples match exactly |
| Pitch/frequency/gap transitions | 48 | State, clock, mark, source, phase-pair and ring invariants at 8/48/192 kHz |
| Fresh-reset local mapping | 30 | Actual compiled Formant ratio and same-grain source slope across three Pitch settings |
| Ordinary Pitch-only live path | 16 | Nonzero actual grain calls with Formant=0 and Pitch=+12 |
| Settled Formant automation | 30 | Actual local ratio/source slope after more than one second of existing smoothing |

The mapping cells cover T005/T084 × Pitch {-12,0,+12} × Formant
{-12,-6,0,+6,+12}. Fresh-reset ratios are exactly 0.5, 1 and 2 at the
three endpoints/neutral positions. Intermediate ratios are
0.7071067690849304 and 1.4142135381698608. After settled automation the +12
ratio is 1.9999998807907104, within the declared 1e-6 tolerance; -12 and 0 remain
exactly 0.5 and 1. Same-grain two-tick slope error is zero in all 60 mapping
cells. A claim of bit-exact 2.0 after automation would overstate this evidence.

Source review confirms `F=2^(Formant/12)` independently controls within-grain
source resampling/windowing, while `P=2^(Pitch/12)` scales the synthesis clock.
Analysis advances at the observed source frequency. Each mark snapshots its
source epoch, source period and creation-time Pitch ratio; Formant does not use
the synthesis period or an inverse Pitch ratio. The cursor is `t=n-2048` and
advances once per actual output tick. Both control families retain output frame
count; neither changes duration.

At 8 kHz the largest observed analysis/synthesis occupancies are 303/575 against
capacities 512/1024 and conservative bounds 305/577. Meaningful bad-invariant
counter totals are zero. The source's exact causal cubic-read guard and
seeded/retained phase-interpolation guard remain intact. The actual innovation
check validates both historical observation stencils.

## Evidence limits and remaining gate

Two audit counters, `phase_bad_accepted` and `read_bad_accepted`, have no increment
path; their zeros provide no evidence. I raised this and agent085 explicitly
excluded them in the final report. Request eligibility classification and source
guard review remain, but there is no independent post-guard accepted-read trace.

The tiny recorded maximum pitch error (0.0002920463 cent) comes from a peak
search confined to the expected frequency ±2%. It cannot establish unrestricted
F0, octave-confusion rejection or absence of other output components. The
synthetic envelope estimator searches ±30% around an expected formant and permits
one output harmonic spacing plus 5%; it is a coarse predeclared functional check,
not precise envelope or perceptual equivalence.

The mapping fixtures inject a stable source grain for two actual ticks. Their
ratio/source-law evidence is useful, but ordinary activation is a separate claim
covered by the live Pitch-only cases and native audio matrix. The 192 kHz state
rows have zero grain calls because the conservative source bound disables the
grain path; they do not establish high-rate TD-PSOLA audio support. Fidelity
scope remains 48 kHz. The declared `F>2P` triangle-support holes and inherited
zero-extension remain quality limitations, especially Pitch −12/Formant +12.
The supplemental unsupported-call count includes acquisition/release and has no
quality pass threshold.

Fresh initialization and a single seed per instance do not prove dirty-state
reset determinism. The new reset method visibly clears the added phase,
observation, mark and seed state, but agent088's actual in-process reset/replay
is still required before the broad grid. Neither this review nor a source-exact
control substitutes for that native reset evidence.

Key reviewed identities:

| Artifact | SHA-256 |
|---|---|
| `/private/tmp/voxshift-formant-500/comparison/formant500_models.py` | `e16e288ce70a69e879d49c604b9deaa826f605529d22465a47396fb6edfe1ceb` |
| `/private/tmp/voxshift-f500-models-v3/candidates.json` | `5a60643cd553a380b33dfa714ea8036db8bcef98fee3543cabbacb11e6c69165` |
| `/private/tmp/voxshift-formant-500/evidence/formant-500/agent002-native-audio-preflight.json` | `af3c979e18855a67ed38f80d76a187e1421cb41f967653388e5150dac92b5230` |
| `/private/tmp/voxshift-formant-500/evidence/formant-500/agent002-provenance-v3-source-equivalence.json` | `de77b94464c6c173772573fdd404fe881bab874f9579daca80d92d5f8d82b381` |
| `/private/tmp/voxshift-formant-500/evidence/formant-500/agent085-native-audit-report.json` | `fade98d87c632850948aed411e178586ee518d6cb254d1807236138dd601b405` |

Production and installed plugins remain outside this experimental review.

Finalization note: the review binds agent085’s completed retained report, including
all 140 meaningful-check dictionaries and all 16 ordinary baseline binary/manifest
bindings. An initial review serialized during upstream report finalization is
preserved at `/private/tmp/voxshift-f500-agent087-initial-review`; the exact
provenance is in the JSON. No source, build or capture changed.
