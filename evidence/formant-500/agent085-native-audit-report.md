# Agent085: native TD-PSOLA architecture audit

140/140 native audit cases passed: the initial 110 plus 30 separately declared
settled-Formant automation cases. This is own-source functional evidence, not
reference fidelity, listening acceptance, hardware qualification or release
approval. The later frozen-finalist 75-row audio matrix was not run here.

Retained scalar/provenance report: `agent085-native-audit-report.json`, SHA-256
`fade98d87c632850948aed411e178586ee518d6cb254d1807236138dd601b405`.
Full original source/build/capture manifests remain under
`/private/tmp/voxshift-f500-agent085-native-v2` and the supplemental root
`/private/tmp/voxshift-f500-agent085-settled-v1`. The scripts remain at
`/tmp/voxshift-f500-agent085/audit_v2.py` and `audit_v2_settled.py`.
Both reports bind script, declaration, native binary, instrumented/original
source, common host, SDK Builder, framework, compiler and DSP Lab hashes.

## Actual mapping and Pitch independence

Fresh-reset compiled mapping used T005/T084, Pitch {-12,0,+12} by Formant
{-12,-6,0,+6,+12}, 30 cells. Instrumentation captured entry to the actual
grainSample and the actual historySample argument from its unchanged source
expression. A copied stable grain was admitted for two adjacent real ticks;
their actual q difference measured the local resampling slope. The fixture
intentionally includes neutral, whose ordinary grain gate is disabled.

| Formant, st | Requested F | Fresh compiled F | Settled F measurement | Maximum settled error |
|---:|---:|---:|---:|---:|
| -12 | 0.5 | 0.5 exactly | 0.5 | 0 |
| -6 | 0.7071067812 | 0.7071067691 | 0.7071067691 | 1.21e-8 |
| 0 | 1 | 1 exactly | 1 | 0 |
| +6 | 1.4142135624 | 1.4142135382 | 1.4142135382 | 2.42e-8 |
| +12 | 2 | 2 exactly | 1.9999998808 | 1.19e-7 |

The 30 supplemental cells changed Formant through the existing frame smoothing
and measured more than one second after the event. All satisfy the declared
1e-6 settled tolerance. In every fresh and supplemental isolated two-tick
fixture, the actual q slope equaled the F measurement exactly at double
precision, across all three Pitch settings. The actual historySample argument
also matched the separately evaluated unchanged source expression exactly.
This rules out inverse or doubled local scaling in these compiled fixtures.

Measurement detail: entry-hook ratio minima/maxima are actual grainSample
arguments. The per-read fixture F field is reevaluated from the current smoothed
Formant state; the actual q difference independently cross-checks that field.
The fresh captures hold F constant, so entry-hook and fixture F agree throughout.
The supplemental entry range also contains its earlier automation trajectory;
the isolated actual-q slope supplies the settled local-resampling check.

Sixteen separate ordinary voiced captures with nonzero Pitch and Formant=0
exercised the live TD-PSOLA path, with 18,735,074 historySample requests. Thus
pitch-only activation is independently covered without the copied-grain fixture.
These are path/mapping checks; this agent did not add a new audio F0 estimator.
Agent002's separate native preflight owns the actual-audio pitch/envelope matrix.

## Native state, causality and retention

The 16 observer/kappa/tau/inactive-policy extremes ran source-frequency,
Pitch and silence-gap transitions at 8/48/192 kHz. All states remained seeded
once per channel per fresh capture, modulo phases stayed in [0,1), no future
mark, illegal anchor/period, live ring overwrite or clock increment failure
was recorded. Measured maxima stay below both the analytic bounds and capacity.

| Rate | Analysis maximum / bound / capacity | Synthesis maximum / bound / capacity |
|---:|---:|---:|
| 8 kHz | 303 / 305 / 512 | 575 / 577 / 1024 |
| 48 kHz | 89 / 91 / 512 | 148 / 150 / 1024 |
| 192 kHz | 57 / 59 / 512 | 83 / 85 / 1024 |

Across all 140 rows, instrumentation classified 117,094,726 actual
historySample requests, checked both retained seeded phase stencils at 297,336
innovations, and checked 53,294 common P=1 source/synthesis events. Maximum
ordinary same-grain q-slope rounding error was 5.83e-11 sample/sample; the
isolated mapping fixtures were exact. Sixteen unforced P=1 gap captures were
byte-identical to the corresponding uninstrumented v2 native binaries, showing
that ordinary observational hooks did not change their output.

The approved uniform source bound disables grains at 192 kHz. Native clocks,
observer and rings ran there, but actual grain calls were zero. This is an
explicit high-rate fallback result, not full-range TD-PSOLA audio support.

Two declared counters, `phase_bad_accepted` and `read_bad_accepted`, have no
increment path. Their zero values are vacuous and are explicitly excluded from
evidence and meaningful invariant totals. The relevant evidence is the reviewed
unchanged phase/audio guard source, actual request eligibility classification,
both-endpoint innovation checks, and exact observational audio comparison. This
audit does not claim a separately instrumented post-guard accepted-read trace.
Agent087 independently identified this reporting limitation before finalization.

The original 48 transition cases did not count unsupported delayed grain
windows. The 30 new supplemental captures did: 1,100,482 grainSample calls had
no nonzero triangle support, ranging from 6,628 to 131,760 per capture. These
counts include ordinary acquisition/release and intentionally retained
zero-extension behavior. No onset-quality or dropout pass threshold is claimed.
The F>2P corner remains a declared quality limitation, not a hidden support fix.

## Static review, correction and exact v3 binding

The generated native source has the required Pitch-only gate, fixed t=n-2048,
P-scaled synthesis clock, F-only local reads, copied source a/Ta/Pj, common-event
P=1 path, A-before-S event creation, guarded phase history and separate rings.
Transpose/Link-off activates this path; mode/link alternatives explicitly retain
the inherited STFT behavior. Reset/dirty-state verification belongs additionally
to the independent native replay audit; these captures use fresh instances.

Review found one pre-audio v1 declaration mismatch: previous phase was stored
as a scalar without revalidating its old timestamp. Agent002 preserved v1
artifacts and corrected v2 to store the timestamp and call observedPhase on
both endpoints at innovation time. Static review confirmed that correction.
No other candidate DSP defect was identified in this audit.

The provenance-only v3 validator hardening changed no generated DSP. This agent
independently compared all 82 complete v2/v3 source directories plus plugin
manifests byte-for-byte, rather than relying only on agent002's equivalence
record. All matched. Consequently the source-bound v2 native audit applies to
the identical v3 DSP. The retained report records every comparison hash.

One initial instrumentation SDK build was interrupted by an accidental
one-second tool deadline. Its fresh native-v1 root remains preserved; no audio
ran there and no source changed. The completed audit used a new native-v2 root.
The 30 automation cells have their own prior declaration, source copies, build
root and reports; no successful original capture was rerun or replaced.
