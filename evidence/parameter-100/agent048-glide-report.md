# Agent048: actual Quantize glide observations

The retained Mode1/Pitch0 QGLIDE shows all six native note plateaus, MIDI55
through60. The unchanged family policy resolves68/96 native windows after the
single neutral-delay compensation. Reference coverage is10/96, so a complete
reference contour or native/reference transition-lag comparison is unresolved.
No quantization-law defect is established and no source change is proposed.

This audit uses only the root-verified26-output Agent045 dataset, capture-report
SHA `22a61914087b05dd5cb607eb69e16b2b4d7600904a71acc89a6062d56e451af2`.
QGLIDE is the original two-second, phase-continuous harmonic E fixture:400 notes
held5ms each, MIDI55+5j/399 inclusive. Controls and levels are unchanged. No
capture, plugin load, build, install, held-out access or engine/runtime edit.

## Coverage and plateaus

All96 prospective4096-frame windows and960-frame hops are retained. Source
windows start at12000+960j, j0..95. Raw output views add no offset; fixed views
add the one measured neutral delay, native2048/reference2419 samples. Reported
latencies are2048/2417. No window, normalization, alignment or fit was optimized.

| Observation | YIN voiced | One supported family | Multiple families | No voiced periodicity | Insufficient/off-grid |
| --- | ---: | ---: | ---: | ---: | ---: |
| Source | 96 | 80 | 16 | 0 | 0 |
| Native raw | 85 | 69 | 9 | 11 | 7 |
| Reference raw | 87 | 11 | 72 | 9 | 4 |
| Native fixed | 87 | 68 | 11 | 9 | 8 |
| Reference fixed | 86 | 10 | 75 | 10 | 1 |

Family ambiguity is distinct from unvoiced output. Every YIN period and every
candidate harmonic grid is retained. For example, some windows support both a
near-fundamental grid and a lower submultiple; the policy leaves them unresolved.
Even the changing source has16 such frames. These observations do not establish
audio dropouts or a perceived-pitch failure.

The following labels are nearest integers of independently resolved output
MIDI. Their narrow within-label ranges describe native plateaus. They are not
new acceptance screens; transition and unresolved windows remain in coverage.

| Native fixed label | Resolved windows | Observed MIDI range | Median cents above label | Maximum absolute cents to label |
| --- | ---: | --- | ---: | ---: |
| 55 | 7 | 55.02152–55.04110 | 3.584 | 4.110 |
| 56 | 14 | 56.03065–56.04411 | 3.546 | 4.411 |
| 57 | 13 | 57.03077–57.04873 | 3.601 | 4.873 |
| 58 | 15 | 58.00853–58.03795 | 2.769 | 3.795 |
| 59 | 15 | 59.02797–59.04220 | 3.694 | 4.220 |
| 60 | 4 | 60.04321–60.04749 | 4.571 | 4.749 |

Reference fixed resolves only labels56 and58, five windows each; their maximum
absolute deviations from those descriptive labels are2.235 and1.643cents.
Reference raw resolves labels55/56/58/60 in2/5/3/1 windows. No target was used to
choose among the other reference alternatives.

## Transition coverage and detector limits

Native fixed has an observed lower and later upper label for all five adjacent
transitions, separated by3–5 unresolved windows, with no later return to the
lower label among resolved windows. Reference fixed has no fully observed
adjacent transition; raw reference has only55→56, with13 intervening unresolved
windows. Missing reference labels cannot be replaced by nominal targets.

After independent source/output decisions, a separate fixture witness places
nominal round(input) changes at body0.2/0.6/1.0/1.4/1.8s. The table gives the
native fixed observation envelope relative to each witness boundary, from the
last lower-label window start through the first upper-label window stop.

| Label change | Envelope relative to nominal boundary, ms | Intervening unresolved windows |
| --- | --- | ---: |
| 55→56 | −80 to+105.33 | 4 |
| 56→57 | −60 to+105.33 | 3 |
| 57→58 | −60 to+105.33 | 3 |
| 58→59 | −100 to+105.33 | 5 |
| 59→60 | −80 to+105.33 | 4 |

These are broad observation envelopes, **not measured physical switching times
or isolated internal detector lags**. Each window spans85.333ms and centers
advance20ms. Internal tracker decisions, processing response, and the offline
observer's own window dependence cannot be separated here. Source observation
envelopes themselves span105.33ms for four boundaries and225.33ms for57→58.
Reference fixed coverage prevents a bounded ranking of native/reference lag.

There are76 windows containing only one nominal round(input) note and20
spanning a nominal note change. Within the76, native fixed has62 matching
descriptive labels,14 unresolved and zero disagreements; reference fixed has10
matching,66 unresolved and zero disagreements. Raw native has51 matching/25
unresolved; raw reference9/67. Mixed windows receive no20cent or other stationary
pass. These witnesses do not reveal either processor's internal tracked note.
The previously verified source law round(input)+Pitch remains unchanged.

## Native/reference differences and reproduction

Only9 fixed windows jointly resolve; all nine note labels agree. Native minus
reference is median+2.541cents, p95 absolute5.970, maximum absolute6.254. Raw has10
joint windows, all agreeing labels, median+3.252cents and maximum6.493. The87
fixed/86 raw windows lacking a pair remain unresolved; the small resolved-only
deltas do not establish full-contour fidelity or sonic equivalence.

`agent048-glide-method.json` declares the metrics before QGLIDE audio
interpretation. `agent048_glide.py` verifies the exact report, plan, source
dependencies, controls and referenced QGLIDE/calibration hashes, then composes
the unchanged core observation and family helpers. The compact fields of a
fresh full DSP Lab YIN result must exactly equal each core observation. Every
family decision occurs before known-input witnesses are attached. Reproduce
with the pinned interpreter and fresh output names:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent048_glide.py --output /private/tmp/agent048-reproduced-scalars.json --private-output /private/tmp/agent048-reproduced-curves.json.gz
```

`agent048-glide-scalars.json` is the public scalar whitelist. All480 full YIN
curves and family-grid records stay in the original local capture directory's
`agent048-full-glide-diagnostics.json.gz` (19,747,960bytes), SHA
`fc538639b1075dc71932324d38a81202964f3cde554fe2a31b468b2ef0657ce8`.
No listening, perceived-pitch, complete fidelity or hardware verdict follows.
