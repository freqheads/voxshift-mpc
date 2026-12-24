# Source-origin rolling profiles

The source-origin profiles improve the retained synthetic pitch and leakage
failures. They are **not production qualified**. No engine default or installed
plugin changed in this study.

## Controlled comparison

Both profiles retain Agent050's exact seven input fixtures, all nine independent
Pitch/Formant combinations from −12, 0 and +12 semitones, explicit controls,
48 kHz rate, block128, analysis windows and acceptance gates. All57,600 frames
per capture remain present, including silence, fades and tails. There is no
output normalization, fitted gain, delay, phase or polarity, or limiter.

The first profile disables `stabilizeTargetPhase` and
`scaleSourcePhaseResiduals`, retaining the narrow `vocal180Hz2F0` envelope.
The second also selects `r4SignificantLines`. All other setup fields retain the
combined candidate settings: 1 ms capture attempts, 350 µs gain smoothing,
first-estimate initialization, unvoiced invalidation, adaptive/provisional pitch,
stable channel selection and adaptive source-cycle transforms. These phase
changes use the source-cycle origins and add no model history.

Both policies and exact source/probe copies were frozen before either profile's
captures. The actual engine SHA is
`35b1834148c4a2e87a3d44b5e06a2a6619b1d2f12fd301c99280a4bfab34e76d`:
the released adaptive engine plus a const settings getter. Installed noneditable
DSP Lab `efad9cf9ab572b5a75f5a61f5e653a7e1c720c61` supplies shared capture,
scratch, signal and metric mechanisms. The original Agent050 adapter, policy,
probe, documentation and evidence were archived before the adapter extension;
the latter five remain unchanged.

## Results

Each profile completed63 actual standalone engine captures. The four declared
model/history/filter failure counters remain zero; all seven neutral captures
equal their input Float samples exactly. The reported output queue is zero.

| Profile | Pitch windows pass / fail / inconclusive | Formant cases pass / fail / unqualified | Leakage cases pass / fail |
| --- | --- | --- | --- |
| Agent050 C1 residual, narrow envelope | 81 / 9 / 36 | 25 / 10 / 1 | 9 / 3 |
| Source origins, narrow envelope | 90 / 0 / 36 | 30 / 5 / 1 | 12 / 0 |
| Source origins, significant-line envelope | 90 / 0 / 36 | 34 / 1 / 1 | 12 / 0 |

The largest calibrated output-pitch error in either new profile is
0.150714 cents against the unchanged25-cent gate. The nine previous
amplitude-modulated pitch failures all pass. Octave-up AM source-exclusive
odd-harmonic leakage is −34.70/−43.39/−46.65 dBr with the narrow envelope and
−33.17/−42.86/−46.65 dBr with significant lines, across Formant −12/0/+12.
All pass the unchanged−30 dBr gate.

The36 dynamic pitch windows remain inconclusive in each profile because their
raw vibrato/glide source fails the unchanged stationary YIN observer. They are
not successes or output failures. This result does not establish instantaneous
F0, short jitter, pitch-acquisition speed or transformed-feature response. The
historical anchored phase-gate failures remain unchanged; their C1 scalar is
not a replacement for the independently selected final-output observations.

The remaining significant-line formant failure is steady220 Hz with Pitch−12
and Formant+12. Output peaks are1724.1051/3108.1679/6549.7309 Hz against literal
1600/3200/6400 Hz, errors+1.293310/−0.504089/+0.400365 semitones. All three
centers qualify under the same ideal calibration:1602.4276/3199.3035/6398.7720
Hz, errors+0.026247/−0.003769/−0.003322 semitones. The first output center
fails the unchanged one-semitone gate. The independently selected output F0
over the formant support is110.000109 Hz. This supports investigating coarse
source-envelope interpolation; it does not prove a particular interpolation
fix or justify discarding the row.

Raw levels remain material: maximum absolute output is4.472036 for the narrow
profile and4.581964 for significant lines, both in steady65/Pitch−12/Formant+12.
Those values are retained without limiting or normalization. Finite output and
zero declared failure counters do not establish level safety or acceptable
sound.

## Reproduce and extend

The adapter now accepts an explicit versioned policy:

```sh
python comparison/rolling100_candidate_grid.py prepare \
  --policy tests/fixtures/rolling100-source-origins-r4-grid-policy.json \
  --output /private/tmp/NEW-SOURCE-ORIGINS-FREEZE
python comparison/rolling100_candidate_grid.py run \
  --freeze /private/tmp/NEW-SOURCE-ORIGINS-FREEZE/freeze.json \
  --output /private/tmp/NEW-SOURCE-ORIGINS-RUN
```

Use the immutable interpreter above and fresh directories. The matching narrow
policy is `rolling100-source-origins-narrow-grid-policy.json`.
`prepare(folder: Path, policy_path: Path | None = None)` accepts repository
policies. Explicit v2 profiles declare `engine_source_sha256` and may change only
the two Boolean phase fields and the selected narrow/significant-line envelope
relative to050's setup. Field names, enum spellings and generated C++ anchors
remain source controlled. Invalid profiles or source mismatches raise
`ValueError`; existing output directories are errors.

Omitting `--policy` retains the original050 policy, expected source SHA and
probe bytes. That historical command still requires its declared source; it
does not silently select a newer profile. The original050 policy/freezes/results
are not rewritten. Explicit v2 freezes additionally archive adapter dependencies
and hash the generated setup probe. Rendering checks live dependencies before
and after build/captures, and verifies the frozen source, probe and adapters.
The detached innovation header is outside this voiced engine's include closure
and excluded from new-profile live dependency checks, allowing its independent
experiment to proceed. Its frozen copy remains hash-bound.

Full local artifacts are `/private/tmp/voxshift-rolling100-056`, including both
prospective freezes, compiler/binary hashes, all scalar case reports and
nonaudio observation traces. The `frozen-files/comparison` directory in each
freeze contains its exact adapter and imports for later reproduction. Synthetic
audio was disposable DSP Lab scratch and is not retained.

An archive verification after both runs found an omitted import-only module,
`parameter100_pitch_family.py`. Its code was not called by this metric path,
and its bytes exactly match Git commit50a19cb. Each archive now includes that
unchanged module and a separately logged post-run reproduction supplement;
the prospective freeze, measured adapter and results remain untouched. Future
explicit-profile freezes include the module in their dependency manifest. This
archive-only adapter update means the completed runs use their archived adapter,
rather than silently accepting a different live runner hash.

[Compact evidence](../evidence/rolling100/source-origins-grid056.json) retains
all126 cases, raw levels/hashes, selected pitch/formant observations,
calibrations and21 verification checks. Native/VST3 wrappers, other rates,
alternate arithmetic, complete observer-v2 coverage, natural vocals, CPU,
listening, physical MPC and sustained sub5ms transformed response remain
separate qualification work. No production promotion follows this study.
