# Component60 causal context

This note uses retained scalar observations. The target-level58 listening
response was that both versions still pulse in both cases. After the scalar
context was sealed, root separately reported actual component60 feedback:
both pulse in Case1 and both pulse in Case2. Gain is therefore not established
as the sole audible cause. No older audition key or historical A/B mapping was
opened.

Longer fixed windows do not support treating a large 128-sample cross term as
the cause of the audible complaint. With the existing source-active descriptor
(RMS at least −45 dBFS), worst baseline wet-energy reduction relative to the
sum of separate periodic/innovation energies is:

| Clip | 10 ms | 20 ms | 50 ms |
| --- | ---: | ---: | ---: |
| 04 | −1.162 dB | −0.956 dB | −0.390 dB |
| 06 | −1.799 dB | −1.035 dB | −0.690 dB |

These are component interference values, not calibrated loudness, dropout or
pulsing scores. The authoritative result retains all windows, including quiet
and undefined rows. The source-active summary does not replace them.

For both natural clips, both current-input predictor diagnostics preserve the
periodic component exactly and increase the pooled 10 ms p99/maximum adjacent
source-relative RMS changes. Their 50 ms results are mixed. Neither is a fix.
The stationary and 5 Hz AM controlled fixtures have stable pitch and complete
model coverage in the declared analysis interval; their between-cycle-cell
wet RMS spans are about 0.000003/0.0217 dB. Within-cycle fidelity is separate.

Gain motion can substantially modulate the shifted component while the full
wet level remains present. Case04, left channel, successive 10 ms windows:

| Window begins | Source RMS | Periodic at Output gain | Derived W·outModel at Output gain | Full wet at Output gain |
| --- | ---: | ---: | ---: | ---: |
| 5.23 s | .078887 | .010153 | .025513 | .054759 |
| 5.24 s | .079067 | .000899 | .017328 | .056022 |

The periodic component drops about 21.1 dB. Omitting only modelGain from the
derived component reduces that drop to about 3.36 dB, but does not eliminate
all motion. Innovation maintains the whole-wet level. This supports separate
investigation of target gain and voicing/table motion; it does not identify
which feature the user hears as chopping.

The exact retained baseline has model-valid coverage of 273,963/672,000 body
frames for04 (40.77%) and 560,860/1,282,909 for06 (43.72%), with210 entry
intervals each. Silence and unvoiced sounds are included, so these are not
error percentages. The original model-gain range reaches both clamp endpoints
0 and4 in each channel.

Corrected chronology: several29–377-sample valid intervals occur around
5.13–5.17s. They are followed by a longer2,059-sample interval around
5.169–5.216s. The later interval relevant to5.24s is230,888–231,149, lasting261
samples (5.2356–5.2415s). Not every nearby interval is short. The exact reason
for each withdrawal needs its eligibility/confidence/phase evidence; scalar
context alone does not identify it.

The proposed directed audition used existing Case04 files, seeking to5.0–5.6s:
the baseline periodic component versus the derived component with modelGain
omitted, both at the same accepted Output gain. Ask whether the same chopping
persists after that one factor is removed. This distinguishes a causal feature
and does not ask for an undirected preference. The subsequent both-pulse result
does not support treating gain removal as the complete fix. Further audition
is held pending actual phase/source-model candidate qualification.
