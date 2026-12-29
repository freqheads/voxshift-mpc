# Adaptive pitch baseline: known source trajectories

The fixed baseline completed four builds and eighty captures: twenty fixtures,
both contraction policies and paired diagnostics OFF/ON. All 280 structural
checks pass, including whole-output PCM identity before interpreting the new
curve observer. This is **not** a pitch-quality pass; inherited errors below
remain visible. No selector, confidence threshold or default changed.

[Plan](../baseline-plan01/plan.json) · [Full results](result.json) · [Scalar summary](summary.json)

## Production-policy body counts

All tonal cases use 52,920 body frames except the declared zero intervals.
Unavailable estimates are separate from wrong estimates. Noise/silence have no
authored F0, so their false-voicing counts replace numerical pitch errors.

| Fixture | Active frames | Selected wrong >35c | Confirmed wrong >35c | Selected unavailable | Confirmed on no-F0 body |
| --- | ---: | ---: | ---: | ---: | ---: |
| sine-65 | 52920 | 58 | 58 | 1411 | 0 |
| sine-110 | 52920 | 0 | 0 | 1073 | 0 |
| sine-220 | 52920 | 0 | 0 | 554 | 0 |
| sine-440 | 52920 | 0 | 0 | 281 | 0 |
| sine-1000 | 52920 | 0 | 0 | 125 | 0 |
| strong-F0-H4-110 | 52920 | 0 | 0 | 1073 | 0 |
| weak-F0-dominant-H4-110 | 52920 | 52696 | 51509 | 224 | 0 |
| missing-H2-H3-110 | 52920 | 0 | 0 | 1411 | 0 |
| pure-H4-physical440 | 52920 | 0 | 0 | 224 | 0 |
| held110-varying-H4-dominance | 52920 | 17531 | 17487 | 1116 | 0 |
| true-octave110-220-110 | 52920 | 391 | 391 | 2449 | 0 |
| true-octave220-440-220 | 52920 | 246 | 246 | 1410 | 0 |
| log-glide110-440 | 52920 | 11742 | 11742 | 1073 | 0 |
| vibrato220-5Hz-35c | 52920 | 0 | 0 | 551 | 0 |
| AM220-23Hz | 52920 | 0 | 0 | 22469 | 0 |
| tone220-noise-burst | 52920 | 174 | 174 | 13633 | 0 |
| noise-only | 0 | 0 | 0 | 0 | 0 |
| silence | 0 | 0 | 0 | 0 | 0 |
| reacquire220-gap660 | 39690 | 0 | 0 | 742 | 127 |
| warm-zero-onset220 | 41895 | 0 | 0 | 554 | 0 |

The summary retains both policies separately, all known-step first-correct,
first 10 ms run, last-bad and final 10 ms run times, tail availability, source
classifications and safety counters. Every model/filter/future/stale-read failure
counter is zero in this cohort.

## Observed mechanisms

For weak110/dominantH4, the first full-range publication has a true-period
lag401 minimum of about0.00001661. Lag100 has value0.00030449 and remains
inside the unchanged absolute0.01 near-global allowance. Both qualify, and
the existing earliest-lag rule selects approximately440Hz. Almost the whole
active body is classified two octaves high. The pure-H4 control is correctly
labeled440Hz and has no numerical pitch errors; choosing an older or lower
period indiscriminately is not justified.

During fixed110Hz harmonic-dominance crossfade the fundamental coefficient
stays nonzero. The first wrong publication again admits lag100 and401; the
lag100 global-gap value is0.00924393, within the actual0.01 gate. The sidecar
reconstructs the original comparisons; it introduces no refined ranking.

The AM220Hz control has no >35-cent selected errors when available, but loses
selected availability for22,469 active frames. At its first withdrawal the
raw estimate is221.79Hz with confidence0.89908. Raw voiced remains true while
the distinct0.90 confidence gate rejects selection. This is a controlled
availability failure on an authored carrier, not evidence to revive the failed
0.85 release policy or to assume natural vocal ground truth.

At the exact110Hz render boundary, pitch can remain within35c while tiny
below110 estimates disable the model:435 such body frames for sine110 and783
for missingH2+H3. This boundary result does not supersede the earlier natural
record showing little below-floor source energy.

Cold220Hz first correct modeled carrier is31.995ms. With a prefilled zero
history before onset it is18.730ms after actual onset. Genuine220-to440 and
440-to220 transitions first regain correct modeled carrier after17.347ms and
19.138ms respectively. These are source/confirmation/model response times,
separate from zero fixed output queue and callback execution deadlines.

## Retention and limits

All41 exact-owned workspaces are physically absent. Generated PCM, dense169
traces, table samples and complete curve JSONL were removed. Source/fixture
hashes, full scalar counts and the prospectively selected first12wrong and
first12withdrawal witnesses remain. No private vocal, device, timer or listening
operation occurred. The source remains the current default-off cache baseline.
