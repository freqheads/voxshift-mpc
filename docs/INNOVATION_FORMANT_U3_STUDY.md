# Frozen innovation-formant U3 study

U3 **fails qualification**. Removing the diagnosed population fitting bias is
insufficient for the actual adaptive component. The qualified noise source
passes both center gates at ratio 0.5, but ratio 2 fails both gates under both
compiler arithmetic policies. Raw output peaks exceed unity substantially.
The original voice source remains unqualified and its replay/audio failures
remain counted. No component, engine integration or production change follows.

## Prospective design and preserved controls

The [U3 policy](../tests/fixtures/innovation-u3-policy.json) adds exactly one
profile, `u3-w512-d0-r9995`. It retains U2's W512, order 24, hop 64, replay 1024,
fade 64, symmetric Hann, analysis-only 80 Hz/10 kHz sections, full-band audible
input and maximum filter magnitude 64. Only the model design changes:
`relative_diagonal_load=0` and `reflection_limit=0.9995`. These are design
parameters; no acceptance threshold changes.

Agent021's separately declared held-population 2x2 found that either U2's
load 0.001 or limit 0.98 independently loses F3. Only d0/L0.9995 recovers all
three peaks in that control. That held response motivates this single trial;
it does not establish adaptive quality or finite-replay settling.

The U3 freeze was written before any U3 compiled rendering. All original
U1/U2 policies, component-header bytes, reports, source Float bytes, source
gain, RNG order, source qualification, Welch 16384 observation, 50 Hz dB
smoothing, >=1 dB prominence, +/-5 semitone search and 1 semitone literal and
independently selected warp gates remain unchanged. Missing peaks still fail.
U1 and U2 are actual compiled preservation controls in the same run.

Before editing, Agent024 archived the current U2 adapter, probe, test, component
header, policies, docs and evidence at
`/private/tmp/voxshift-rolling100-024/historical-u2`, with exact hashes in
`historical-u2-manifest.json`. The archived adapter's computed source hashes
match the historical frozen U2 declaration. The maintained adapter's default
remains the two-profile U2 study; `--policy` explicitly selects U3. Historical
freezes should be replayed with their archived source rather than rewritten
to accept a changed adapter hash.

## Actual results

Both builds use the immutable, non-editable DSP Lab pin
`e6f2cd33f65ef3605825783325dd7b4bb6aed670` in
`/private/tmp/voxshift-realtime-r3-pin-env`. The production compiler recipe and
alternate `-ffp-contract=off` build are recorded with binary hashes. Rendered
audio stays in memory; no audio is retained or normalized. The 48 kHz stereo
fixture contains the original noise/voice channels for 96,000 frames followed
by 48,000 zero frames. Its Float SHA256 is
`1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab`.

| Arithmetic | Ratio | Noise selected peaks Hz | Noise literal / warp | Raw noise / voice peak |
|---|---:|---|---|---|
| production | 0.5 | 407.227 / 785.156 / 1576.172 | pass / pass | 4.986 / 54.434 |
| production | 1 | 805.664 / 1567.383 / 3102.539 | pass / pass | 0.176 / 0.027 |
| production | 2 | 1602.539 / 2449.219 / 6726.563 | fail / fail | 10.290 / 62.593 |
| contract off | 0.5 | 410.156 / 788.086 / 1570.313 | pass / pass | 10.718 / 50.788 |
| contract off | 1 | 805.664 / 1567.383 / 3102.539 | pass / pass | 0.176 / 0.027 |
| contract off | 2 | 1611.328 / 3562.500 / 5739.258 | fail / fail | 11.924 / 63.831 |

At ratio 2, production noise literal errors are
`[-0.0849,-4.2977,+1.1793]` semitones; independent warp errors are
`[-0.0370,-4.1178,+1.8685]`. Contract-off errors are
`[+0.0098,+2.1891,-1.5688]` and `[+0.0577,+2.3690,-0.8795]` respectively.
The same frozen observer selected every peak; these selections are not proof
that each output peak represents the intended source formant. The differing
arithmetic outcomes and large raw peaks are retained without fitting or a new
fixed-gain gate.

| Arithmetic | Ratio | Noise replay / audio failures | Voice replay / audio failures | Voice raw fallback samples |
|---|---:|---|---|---:|
| production | 0.5 | 0 / 0 | 90 / 1 | 567 |
| production | 1 | 0 / 0 | 82 / 0 | 0 |
| production | 2 | 0 / 0 | 69 / 7 | 671 |
| contract off | 0.5 | 0 / 0 | 109 / 2 | 562 |
| contract off | 1 | 0 / 0 | 97 / 2 | 0 |
| contract off | 2 | 0 / 0 | 86 / 11 | 971 |

Each transformed noise row has 511 initial raw fallback samples and 730 quiet
model rejections; voice rows have the same 730 quiet rejections plus the listed
replay rejections. Raw fallback transformation samples remain failures to
transform. Exact neutral routing can conceal shadow-model failures in the
audible neutral output; those failures remain in the report. All full terminal
counters, candidate peaks, output hashes, rejected/accepted models and voice
peak failures are retained. Last 2048-frame output-tail peaks are zero for all
six U3 renders.

All independent fixed-source held-oracle cases pass; maximum sample absolute
error across the complete run is `1.6435565616812475e-9` against the unchanged
`1e-6` limit. Every neutral render is Float-byte exact. Lifecycle and sample
adapter safety probes pass in both arithmetic builds, including partition
patterns 1/37/128/511 and rates 8/44.1/48/96/192 kHz, no processing C++
allocations, reset, sanitation and deliberate fault recovery. Those probes do
not replace the failed full-fixture safety checks.

U1 and U2 retain every old waveform hash, raw peak, channel metric and terminal
counter exactly. The historical U2 report passes all 6 evidence checks. U3
passes 4 checks and fails 2 strict checks: aggregate functional qualification and
zero ordinary render failures. The tests retain those failures. The aggregate
U3 functional result is false, and qualified-noise all-ratio literal/warp
results are both false. The unqualified voice rows never support a voiced
transformation claim, but remain part of safety accounting.

## Records and reproduction

- [Prospective freeze](../evidence/rolling100/innovation-u3-freeze.json).
- [Compact evidence](../evidence/rolling100/innovation-u3.json), including all
  U3 rows, counters, provenance, tests and hashes of the raw full report and
  Agent021's causal diagnosis.
- Full 18-row raw report:
  `/private/tmp/voxshift-rolling100-024/run/summary.json`.
- Historical source preservation and actual test return codes:
  `/private/tmp/voxshift-rolling100-024/preservation-check.json` and
  `/private/tmp/voxshift-rolling100-024/validation-tests.json`.

From this worktree, use fresh directories for an intentional reproduction:

```sh
/private/tmp/voxshift-realtime-r3-pin-env/bin/python \
  comparison/innovation_formant_study.py prepare \
  --policy tests/fixtures/innovation-u3-policy.json --output /private/tmp/NEW-U3-FREEZE
/private/tmp/voxshift-realtime-r3-pin-env/bin/python \
  comparison/innovation_formant_study.py run \
  --freeze /private/tmp/NEW-U3-FREEZE/freeze.json --output /private/tmp/NEW-U3-RUN
/private/tmp/voxshift-realtime-r3-pin-env/bin/python \
  tests/test_innovation_formant_policy.py --report /private/tmp/NEW-U3-RUN/summary.json -v
```

The last command returns nonzero for this retained U3 failure. Omitting
`prepare --policy` keeps the historical U2 profile selection. Do not reuse or
change an existing frozen output directory.

This is one standalone component study. No additional candidate, retuning,
private-vocal input, engine/header/default edit, native/VST3 host claim, CPU
timing, hardware, listening, network/install, commit or promotion occurred.
The component still reports zero explicit output queue; model support, state
settling and transformed-feature response latency are separate unresolved
questions. A generally qualified unvoiced component is still outstanding.
