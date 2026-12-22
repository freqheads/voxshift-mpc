# Third 100-agent isolated-formant investigation

Neither frozen finalist passes the predeclared fresh-validation criteria.
P001 improves average error but has an excessive individual-vocal regression;
P002 regresses against B088 on average. Retain B088 as the research incumbent
and the original released processor in production. The installed MPC plugin
was not changed. Sonic identity with Little AlterBoy has not been established.

The round used 100 distinct agents, scheduled within four available concurrent
slots including the coordinator. Resuming an existing agent did not add to the
count. The [registry](../../evidence/formant-300/agents.json) records their roles.

## Public documentation and binary clues

Soundtoys' manual explicitly cites PurePitch heritage and recommends clean
monophonic vocals. Its Link description resembles changing sample speed.
Product/history pages establish developer lineage, without disclosing DSP
equations. Historical Eventide patents are prior art, not proof of an algorithm
inside Little AlterBoy. Search-engine/archive access was incomplete; this is not
an exhaustive literature search.

The installed VST3 bundle remained byte-identical to the archived reference,
version 5.5.4.18982. Readable labels such as `GrainShift`, `GrainShiftVoice` and
`PitchDetect`, with epoch/window/motif terms, motivate grain and pitch-tracking
experiments. Ordinary exports identify wrappers/factories. These labels do not
identify equations, active paths, or exact use of PSOLA/DART. Protected vendor
implementation was not inspected, decrypted, unpacked or modified.

See [verified references and limitations](LITTLE_ALTERBOY_REFERENCES.md),
[metadata evidence](../../evidence/formant-300/agent086-report.md), and the
[normal-I/O mechanism study](../../evidence/formant-300/agent001-report.md).
The measured fixed-sample phase advance is a descriptive hypothesis confounded
with phase/group delay, not a discovered vendor read pointer.

## Development search

All former F100/F200 reserved recordings became development data: ten natural
inputs plus four diagnostics, 98 cases per configuration. The primary endpoint
weights each natural input and each of six nonzero formants equally (60 cases).
It averages changes in residual RMS dBFS and spectral magnitude RMSE dB against
B088. Lower improves; this mixed score has no perceptual-distance meaning.
Neutral and diagnostic cases have zero primary weight. All raw/fixed-offset
views, component deltas, worst cases and comparator results are retained.

The 100 configurations comprise 80 fractional-clock D models, 16 explicitly
amended affine E models and four explicitly amended peak-clock P models. P000
is the exact B088 source control and reuses verified comparator captures; it is
not an independent improvement. Both amendments preceded reserved-data access
and preserve the complete unsuccessful D/E search.

| Development model | Residual change vs B088 | Spectral change | Mixed change |
|---|---:|---:|---:|
| P001: 8.75-sample read advance | −0.583029 dB | +0.009486 dB | −0.286771 dB |
| P002: 17.5-sample read advance | −0.147143 dB | +0.021413 dB | −0.062865 dB |

Only these two improve the primary mixed score. P001 also minimizes the worst
shifted regression among improvers; P002 is the only remaining eligible
phase-motivated alternative, without demonstrated harmonic superiority. No
third finalist was forced. Both slightly worsen the mean spectral measure and
have natural-case regressions above +1 dB in development. The near-zero blend
is explicit engineering regularization, not measured vendor continuity.

E000's initial run completed all audio but failed aggregation because comparator
map axes were reversed. Analysis-only recovery reused every original capture;
failure evidence and three evaluator snapshots remain. It was not rerendered
or silently omitted. Model construction also fixed unsupported-grain blending
found in synthetic acquisition tests before the declared D grid was frozen.

[Development summary](../../evidence/formant-300/development-results.json),
[all scalar case deltas](../../evidence/formant-300/development-row-deltas.csv), and
[independent selection audit](../../evidence/formant-300/agent088-selection-audit.json)
contain the full search, including regressions.

## Fresh validation

Complete exact candidate source archives/binaries, known-source comparators,
compiler/SDK identities, protocol and 3,440 executed-code dependency files were
sealed before opening reserved contents or audio. Attestation checked 3,462
distinct artifacts before and after execution; all hashes stayed unchanged.
Both new comparator builds reproduced all 196 old development sample arrays
byte-for-byte. That agreement applies only to those fixtures; it supplies no
retroactive exact-source proof for the historical executables.

One fresh licensed reference/original campaign and B088 archive reuse each
covered 56 cases. The two frozen finalists added 112 cases against the same
reference. All cases completed with finite metrics; no capture retries,
post-result retuning, replacement, exclusions, or relaxed criteria occurred.
The six unused natural stems span two collections and five conservative source
families, including one linked pair. They are not six independent singers.

The primary set contains 36 natural nonzero-formant cases at 48 kHz/block128.
Both component means must improve against **each** comparator, and every
natural shifted component regression must be at most +1 dB. This guard is an
engineering criterion, not an audibility threshold. All processing stays
unnormalized; one independently calibrated neutral-impulse offset per processor
is fixed across all cases, with raw results retained and no per-case fitting.

| Finalist | Comparator | Mean residual change | Mean spectral change | Worst residual regression | Qualifies |
|---|---|---:|---:|---:|---|
| P001 | B088 | −0.508549 dB | −0.021688 dB | +3.331109 dB | No |
| P001 | original | −3.681546 dB | −1.531246 dB | +3.689387 dB | No |
| P002 | B088 | +0.203744 dB | +0.006944 dB | +6.146533 dB | No |
| P002 | original | −2.969253 dB | −1.502614 dB | +5.000308 dB | No |

P001's worst B088 residual regression is `user-00/formant-m12`; 18 of 36
natural shifted cases improve residual error and 23 improve spectral error.
The average gain does not offset its failing case guard. Original-comparator
spectral case guards also fail. Full absolute metrics, raw/fixed views,
direction/input groups, medians, counts and failures are in
[fresh-validation.json](../../evidence/formant-300/fresh-validation.json).

## Functional and listening evidence

Exact finalist native builds passed bounded valid-control ABI/preset/state,
neutral/dry/bypass, stereo finite-output, transition/reset and rate/block tests.
Outputs were byte-identical across blocks 32/128/512 at 44.1/48/96 kHz. Reference
fidelity remains measured only at 48 kHz; fixed read advances are not qualified
at other rates. Desktop elapsed timings do not establish an MPC CPU budget.

Strict invalid-control safety **fails** in finalists and comparators: NaN
Output, Drive or Mix produces nonfinite audio. These inherited failures are
preserved, not fixed during the frozen experiment. P001/P002 also retain B088's
zero-input startup peak 0.00615476 and high-level scaling behavior. Reported wet
latency is 2,417 samples, while the neutral impulse peaks at 2,419; the original
reports/peaks at 2,048. Functional evidence does not establish sonic parity.

Two local blind sessions each contain 24 natural-case pairs and 96 trials,
selected before finalist access. DSP Lab prepared unchanged full-capture audio;
all576 opaque copies verified, with private keys outside public sessions.
No listener responses or listening verdict exist. Audio, private keys, vendor
binaries and source recordings remain local; only scalar provenance is checked
in. The [listening report](../../evidence/formant-300/agent097-report.json) records
local page paths. No MPC/hardware acceptance test or installation occurred.

## Reproduction and checks

Use the exact DSP Lab commit in `requirements-dsp-lab.txt` and existing SDK
Builder. [FORMANT300_API.md](FORMANT300_API.md) documents generation,
development evaluation, source/runtime attestation, error handling and the
unchanged shared frozen validator. Local source/capture archives listed in the
seal are prerequisites; this repository intentionally contains no vendor or
vocal audio. Frozen finalist source snapshots are included under
`evidence/formant-300/sources` for review.

All 42 plugin tests passed, including actual native transport/research-model
checks and 12 F300 tests. Skin tests: 4 passed, 4 skipped (generated assets and
previous Mac-build fixture unavailable). No skin change was made. See the
[verification record](../../evidence/formant-300/verification.json) and functional
reports 089–094. The next investigation should target acquisition/history and
case-specific regressions using development data, with new reserved material
required for any subsequently tuned model.
