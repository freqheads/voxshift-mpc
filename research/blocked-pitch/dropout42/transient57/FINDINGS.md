# Current-source transient observations

This is a descriptive diagnosis of the clean released-entry correction, not an
AM correction, sound-quality acceptance or production promotion. The observer
does not mutate the DSP. It extends the existing clean56 observer with a
separate per-birth scalar stream, while leaving its original 169 trace fields
and exact current-model table stream unchanged.

The prospective plan is
`evidence/blocked-pitch/dropout42/transient57-plan01/plan.json`, SHA-256
`d85b3e1a3c23d1297e732ae3157563a6262685033accdf0590899395b417cbd2`.
Execution completed once, exit 0, in 48.69 seconds under a 180-second outer
bound. The existing DSP Lab workspace removed every disposable binary, decoded
sample, PCM render, dense trace and table/sidecar dump. Scalar results are at
`evidence/blocked-pitch/dropout42/transient57-run01/`.

The complete original 04 and 06 clips, their original tails and controls were
replayed at 44.1 kHz / 128 frames. Source remains baseline `ac695370…` versus
the integrated fixed `2cd820ee…`, runtime `58b0d3df…`, tools `3160e600…`, the
existing 32 rolling/heap flags and 70 Hz–15 kHz analysis-only filters. Both
TRACE0/TRACE1 complete PCM hashes, protected-state hashes, accepted-birth masks,
literal model-table hashes and safety counters match the completed current56
run in all four case/role combinations. All actual read witnesses still
reconstruct the Float periodic/innovation stems exactly.

## What the larger peaks contain

The 06 left-channel anchor at frame 674232 is 166 samples (3.764 ms) after the
fully released entry at 674066. The current target table was captured at 674198;
the old-table blend has already finished at the peak.

| Measurement | Source table | Target table |
| --- | ---: | ---: |
| Absolute peak | 0.723588 | 1.247714 |
| RMS | 0.298173 | 0.411857 |
| Peak / RMS | 2.42674 | 3.02948 |
| Last-quarter / first-quarter RMS | 1.30257 | 1.53640 |

At the output peak, the target read is 1.242870, the model gain is 1.159821 and
the voiced weight is 0.977333. The periodic contribution is 1.408832, innovation
is 0.020397 and wet is 1.429229. The target-table peak is already 1.724 times the
captured source-table peak before the current gain multiplier. This event is
therefore not explained by a gain of four or by an unfinished old-table blend.
These measurements do not establish that the intended formant transformation's
amplitude change is itself erroneous.

The largest 04 entry-window peak is at frame 18112, 258 samples (5.850 ms) after
entry 17854. Its current table was born at 18074, blend is one and gain is
0.925943. Source peak/RMS is 0.733424/0.310495; target peak/RMS is
1.082076/0.418134. The captured source's last-quarter / first-quarter RMS is
4.49492. Its target table already contains the large peak with gain below one.

The new windows cover the first 882 samples (20 ms) after every model entry.
For each clip, 372 of 420 channel windows have their largest wet sample after
the original first 128 samples. These are overlapping descriptive windows,
not failures, callback misses, independent events or new acceptance gates.

## Coefficient units and limits

The source coefficient stream reads the literal persistent source spectrum.
The executed observer retains its sum divided by active `N²` and its maximum
magnitude divided by `N`. `CycleTransformPolicy` uses a common 2048-point
forward scale, so `analyze57.py` explicitly converts those scalars by
`(N/2048)²` and `N/2048`. The executed source/data remain unchanged. At the 06
anchor, the corrected retained-coefficient mean-square is 0.0888996 versus
source-table mean-square 0.0889074; omitted Nyquist/out-of-band bins and Float
narrowing remain distinct, without an equality claim.

The actual pre-inverse target coefficients are unavailable to a post-tick
observer: their scratch has been overwritten by the inverse transform. They
are explicitly marked unavailable. No target DFT, guessed coefficients or
future audio is substituted.

Absolute-value slope, quarter RMS and endpoint jumps combine envelope shape,
waveform structure and period error. They cannot independently identify AM
contamination. The supported next causal control would isolate within-cycle
amplitude handling on a known-envelope stationary/AM fixture while keeping
this clean source, tracker, gain, phase, controls and original vocal validation
frozen. A known-envelope division remains an identification oracle only.
This run does not justify a gain clamp, slower attack, normalization, added
history or the rejected physical-phase55 algorithm.

## Reproduction

Preparation reads source and retained scalar metadata, not audio:

```sh
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/transient57/transient57.py prepare \
  --output evidence/blocked-pitch/dropout42/NEW-transient57-plan
```

After reviewing the resulting plan and recording its exact SHA-256, execute
with a fresh result directory and the same 180-second external process bound:

```sh
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/transient57/transient57.py execute \
  --plan evidence/blocked-pitch/dropout42/NEW-transient57-plan/plan.json \
  --reviewed-plan-sha FULL_REVIEWED_SHA256 \
  --output evidence/blocked-pitch/dropout42/NEW-transient57-run
```

`analyze57.py` consumes only the retained result JSON and writes the descriptive
entry-window/table factors. No browser, reference plugin, listening key, MPC,
installation, product build or CPU timing was used.
