# Independent Opt40 raw callback audit

All 24 entry/metadata pairs and 108 input-file identities were independently verified. The audit reads every 20,694 raw rows: 10,347 paced rows used for the declared callback gate and 10,347 separately labelled unpaced own-oracle rows. Recomputed cost/headroom/miss maxima, arrival/completion flags, CPU endpoint counts and migrations match the exported report exactly. Source/grant/wrapper/cleanup receipts are consistent, both uploaded-file hash readbacks match, exact-owned rmdir returned 0, and the wrapper completed inside its root window. No row was excluded from overall admission.

| Role | Paced rows | Cost misses (>=2.902494331 ms) | Headroom breaches (>2.321995465 ms) | Maximum wall ms | Wall misses also process-CPU >=period |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline |3449|314|360|6.641411|304|
| Agreement cache |3449|412|512|6.843541|391|
| Combined cache+mirror |3449|332|401|6.663287|323|

**All three roles fail the unchanged overall callback gate.** The inexpensive settled-zero cohort and the more favorable endpoint cohorts do not replace that result. The unpaced oracle rows additionally contain 5/2/3 cost misses for baseline/cache/combined; they are retained separately and are not substituted for the declared paced result.

## Conditions observed in the combined role

| Source/control case | Cost misses | After the first 100 ms | Maximum wall ms |
| --- | ---: | ---: | ---: |
|220 Hz, pitch-12/formant+12|5/862|0|5.439131|
|110.5 Hz, pitch+12/formant-12|127/862|124|6.663287|
|65 Hz, pitch-12/formant+12|196/862|181|3.699589|
|110.5 Hz, initial voice/zero/re-entry|4/863|0|6.602327|

The remaining cost is therefore not only a startup event. In the steady 110.5-Hz case, callback 489/frame 62592 (~1.419320 seconds into source) costs 6.663287 ms wall and 6.660209 ms whole-process CPU, with numeric endpoints 1→1. In the 65-Hz case the worst row is callback 132/frame 16896 (~0.383129 seconds), 3.699589 ms wall/3.682583ms process CPU, also 1→1. The first miss is callback 11/frame 1408 (~31.927ms) in ten of the twelve paced streams; the other two first miss at callback 18 (~52.245ms). The combined 220-Hz first miss costs 5.099332 ms wall/5.081708ms process CPU at 1→1. These observations identify when cost appears; no YIN/FFT/model stage clocks were recorded, so they do not identify a unique expensive stage.

In the quiet/re-entry case, phase boundaries are exactly frame 22144 (zero starts) and 79488 (voice returns). All roles have zero cost misses in the 103 callback starts after one second of exact zero. Their maximum costs there are 0.791311/0.557972/0.407177ms (baseline/cache/combined). The combined cohort includes 68/103 starts on numeric endpoints 0..3 in that settled-zero region, so the zero workload itself is cheap in these observations. By comparison, baseline/cache have 7/21 misses in the first second of zero and 40/46 during re-entry.

The combined run has no re-entry cost misses, but **all 242 of its re-entry callbacks start on 4..7**, whereas baseline 47/cache 53 start on 0..3. This is a placement/exposure difference, not proof that the candidate improved re-entry. Phase tables and endpoint cross-tabulations in `audit.json` preserve all partitions. The first 100 ms and quiet-after1s windows are disjoint callback-start descriptions only; no partition changes acceptance.

## Numeric CPU endpoint groups and process CPU

All 332 combined cost misses start on numeric endpoints 0..3: 254 have identical begin/end CPU IDs and 78 end on a different CPU. Its 2748 same-endpoint4..7 rows have no deadline misses but still two headroom breaches, maximum 2.352932 ms. Baseline's 2945 such rows have zero deadline misses/two headroom breaches; cache's 2690 have two deadline misses/three headroom breaches. Endpoint samples do not prove residency throughout the call, and this audit has no hardware topology evidence permitting big/little labels.

The two cache same-endpoint4..7 cost misses are both in re-entry: callback 657 on 7→7 costs 2.946196 ms wall versus 1.426834 ms whole-process CPU; callback 762 on 5→5 costs 2.976823 ms wall versus 1.416334 ms CPU. Those are useful counterexamples to an all-cost-is-low-numbered-CPU explanation. Both still count as failures.

For 323/332 combined misses, however, the whole-process CPU observation itself is already above the 2.902494-ms period. The median wall-minus-process-CPU difference among its misses is only 0.007365 ms. This is consistent with substantial computation during most long calls rather than merely arrival lateness, but the CPU clock includes the whole process and is not a callback-thread/stage profile. No timing overhead or wall/CPU difference is subtracted from admission.

## What this supports next

The data supports separating two prospective questions: whether verified topology/controlled whole-callback execution placement can provide sufficient worst-case margin, and how to reduce the active rolling workload when execution can occur on other placements. The observed combined worst process-CPU cost is roughly 2.87 times the 20%-headroom ceiling, so a small isolated integer optimization has not closed that gap. Any worker/placement experiment still needs its full handoff/state/FP/output/delay and inclusive callback qualification; these observations neither prove a worker will fix it nor authorize dropping endpoint0..3/migrating/startup rows. No new architecture or device action is implemented by this audit.

## Evidence and replay

`audit.json` contains every role/case/phase/endpoint cohort, first cost/headroom counterexamples, worst rows and process-CPU comparisons. `all-paced-admission-counterexamples.jsonl` contains all 1273 paced headroom-breach rows, including all 1058 cost misses, with original metadata identity and callback index. `capture-verification.json` binds all 24 captures. Output digest fields and captured controls/FP structures agree across each case's six captures; raw PCM was not retained, so this audit does not claim to recompare waveform bytes after capture.

The initial byte-verified 108-file snapshot and a replay directly from the canonical `../screening-payload.tar.gz` produced identical semantic reports. The canonical archive SHA-256 is `b608482805cde97d8d8bf783c9e6ee630b05ebae0f7caeaed8d19604a684b26e`. `input-manifest.json` preserves original path/size/hash mappings; `archive-reproduction.json` binds the independent replay. The duplicate snapshot is removed after verification. To repeat without changing retained results, copy this audit directory into a fresh owned analysis directory and invoke its `run_audit.py --archive /absolute/path/to/screening-payload.tar.gz` with the recorded NumPy environment. No original scratch directory or live device is needed.

No source, frozen plan, runtime, binary or original capture was changed. No network, device, build, rerender or new CPU timing was performed. All outcome comparisons are descriptive; no causal speedup, installed-app, hardware-audio or listening acceptance is inferred.
