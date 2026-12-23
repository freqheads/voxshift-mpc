# Frozen innovation-formant U4 Burg study

U4 **fails qualification**. The single Burg-only candidate passes every
qualified-noise literal and independently selected warp center gate under
both compiler arithmetic policies. It still has replay failures, ordinary
audio failures and large raw output peaks. Passing those spectral observations
does not qualify the adaptive component. No promotion or engine integration
follows.

## One prospective identification change

The [U4 policy](../tests/fixtures/innovation-u4-policy.json) retains U3's W512,
order 24, hop 64, replay 1024, fade 64, symmetric Hann, analysis-only 80 Hz/10 kHz
sections, reflection limit 0.9995 and magnitude 64 rejection. Audible input
remains full-band raw innovation. Only the analyzer changes from shared
autocorrelation/Yule-Walker `analyzeLpc` to shared `analyzeBurgLpc`. Burg has no
diagonal-load argument; the candidate's declared zero load is explicitly
unused. There is no gain/delay fit, output normalization, limiter or new gate.

Agent021's held-population diagnosis motivated U3's load/clipping change, but
U3 failed adaptive qualification. Agent027's fixed-window/order diagnosis did
not support replacing the accurate held inverse/all-pass realization. This
trial therefore changes identification alone. It does not assume Burg solves
state settling, transitions, numerical sensitivity or safety.

Before editing, Agent039 archived all 16 current owned U3 source, policy, doc
and evidence files at `/private/tmp/voxshift-rolling100-039/historical-u3`, with
exact hashes in `historical-u3-manifest.json`. The original U1/U2/U3 policies,
docs and evidence retain their bytes. The exact U4 sources also survive in
`/private/tmp/voxshift-rolling100-039/frozen-u4-source`.

The [prospective freeze](../evidence/rolling100/innovation-u4-freeze.json) was
written before compilation/rendering. There was one initial 10-second Python
startup timeout before any declaration directory, compilation or render; the
same source/policy preparation succeeded with a larger tool allowance. There
was one candidate and no result-driven retuning.

## Shared API and build identity

All final study binaries use installed, published, non-editable DSP Lab
`08e6f0a53e0aeff956e5cfc98a2dee27fa943d75` (`1.2.0.dev10`) from
`/private/tmp/voxshift-rolling100-burg-pin-env`. The explicit U4 policy selects
this runtime; the historical `e6f2cd33f65ef3605825783325dd7b4bb6aed670`
identity and default U2 selection remain in the adapter and old policies.
The 27 runtime headers present in the historical e6 installation match the
new installation byte for byte.

`VOXSHIFT_INNOVATION_BURG_ANALYSIS` defaults to 0. Its 0 path retains the old
header includes and original `analyzeLpc` call. Its 1 path includes the published
`runtime_burg_lpc.hpp`, owns `BurgLpcScratch<512>` inside the component, and calls
the shared fitter with its existing windowed samples and reflection limit.
No generic Burg implementation was copied into VoxShift. The Burg probe build
accepts only the declared U4 profile; control profiles use the default 0 build.
Compiler argv, defines, strategy, binary hashes and analyzer readback are
retained. This ARM64 macOS host has 53-bit, 8-byte `long double`, so that type
does not imply extra significand precision here.

The production `-O2` visibility/section recipe and alternate
`-ffp-contract=off` recipe both compile. A separate actual default 0 compile
against the installed historical e6 package passes settings/analyzer readback
and lifecycle checks. U1/U2/U3 waveforms, raw peaks, channel metrics and terminal
counters match their historical references exactly in the complete new run.
Historical freezes still require their archived sources; they are not
rewritten to accept new source hashes. The maintained `prepare` guard requires
the original header when selecting the historical U2/U3 declarations; use the
pre-U4 source archive for those full historical commands.

## Actual unchanged-fixture observations

Input Float SHA256 remains
`1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab`:
48 kHz stereo, 96000 original source frames plus 48000 zero-tail frames, original
seed 15015, gain 0.00002 and 110 Hz voiced excitation. Noise is source-qualified;
voice remains unqualified. Every voice row remains in quality and safety
accounting.

The original Welch 16384 observation over frames [24000,96000], 50 Hz Gaussian dB
smoothing, ≥1 dB prominence, +/-5-semitone search, missing-peak failure and
1-semitone gates are unchanged. The literal-selected warp errors remain
separate from independently selected warped-target errors. Selected U4 noise
peaks are identical across the two arithmetic policies:

| Ratio | Noise selected peaks Hz | Literal errors semitones | Independent warp errors semitones |
|---:|---|---|---|
| 0.5 | 404.297 / 785.156 / 1564.453 | +0.0727 / +0.0071 / -0.0713 | +0.0607 / -0.0387 / -0.2553 |
| 1 | 805.664 / 1567.383 / 3102.539 | +0.0098 / -0.0253 / -0.2178 | +0.0098 / -0.0253 / -0.2178 |
| 2 | 1584.961 / 3058.594 / 6046.875 | -0.2758 / -0.4511 / -0.6649 | -0.2279 / -0.2712 / +0.0244 |

These selected centers pass both unchanged gates. They do not establish
feature identity, bandwidth/gain fidelity or overall sonic acceptance.

| Arithmetic | Ratio | Raw noise / voice peak | Noise replay / audio failures | Voice replay / audio failures |
|---|---:|---|---|---|
| production | 0.5 | 10.5457 / 25.8590 | 1 / 0 | 0 / 1 |
| production | 1 | 0.1762 / 0.0269 | 2 / 0 | 1 / 0 |
| production | 2 | 1.0948 / 4.1238 | 8 / 0 | 8 / 0 |
| contract off | 0.5 | 3.6240 / 6.0964 | 2 / 0 | 0 / 0 |
| contract off | 1 | 0.1762 / 0.0269 | 3 / 1 | 2 / 0 |
| contract off | 2 | 1.0948 / 4.1238 | 8 / 0 | 8 / 0 |

Each channel/ratio attempts 1513 nonquiet Burg fits, with no fitter failures;
all successful fits together record 13 clipped stages per channel. The maximum
raw reflection is about 0.999955. There are 730 quiet rejections per row.
Terminal last-fit reflections, last initial energy, last clipping, aggregate
clipping and fit counters include fits later rejected during replay. They are
diagnostics, not proof of polynomial or time-varying stability. The terminal
last-fit snapshot is near the quiet tail, not a representative active-source
model. Peak filter candidates exceed 64 and those rejection outcomes remain
counted; the unchanged guard does not constrain every accepted output to unity.

Nonneutral rows retain 511 initial raw fallback samples, except production
voice/ratio0.5 has 548 including recovery. All fallback samples remain failed
transformations. Neutral routing is exact Float bytes, including startup and
tail, while its shadow replay/audio failures remain counted. Every final 2048
output-tail peak is zero. No output audio is retained.

## Functional outcome and records

Lifecycle checks pass in both builds, including allocation hooks with positive
control, reset, sanitation, injected fault recovery, invalid settings/ratios,
detached snapshots, antisymmetry and quiet model hold. The multi-rate sample
adapter keeps finite outputs, caller partition equivalence, neutral automation,
opposite-channel zero, reset and zero processing C++ allocations, but records
6 ordinary audio failures in production and 4 with contraction off. It therefore
fails its unchanged strict gate. Rates remain 8/44.1/48/96/192 kHz and caller
partitions 1/37/128/511.

All held known-source oracle cases pass the unchanged 1e-6 absolute limit; the
maximum across the complete run is 1.64356e-9. This held transfer check does not
test Burg model identification or finite-replay settling.

`functional_passed` retains its original all-profile meaning and remains false,
including the failed U3 controls. Additive `candidate_qualification` also marks
U4 runtime false and final qualified-noise result false despite both center
gates passing. The maintained strict evidence tests return nonzero: 8 tests,
5 assertion/subtest failure records across 3 methods for aggregate qualification,
strict U4 qualification and ordinary safety. Historical U2 evidence passes;
historical U3 evidence retains its failure.

- [Compact evidence](../evidence/rolling100/innovation-u4.json) retains all 6 U4
  spectral rows, raw counters, diagnostics, provenance and test records.
- Full 24-row raw report:
  `/private/tmp/voxshift-rolling100-039/run/summary.json`.
- Preservation and historical macro0 records:
  `/private/tmp/voxshift-rolling100-039/preservation-check.json` and
  `/private/tmp/voxshift-rolling100-039/legacy-e6-default-macro.json`.
- Actual strict test logs/return codes:
  `/private/tmp/voxshift-rolling100-039/validation-tests.json`.

For intentional U4 reproduction, choose fresh directories and the verified
published pin interpreter:

```sh
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  comparison/innovation_formant_study.py prepare \
  --policy tests/fixtures/innovation-u4-policy.json --output /private/tmp/NEW-U4-FREEZE
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  comparison/innovation_formant_study.py run \
  --freeze /private/tmp/NEW-U4-FREEZE/freeze.json --output /private/tmp/NEW-U4-RUN
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  tests/test_innovation_formant_policy.py --report /private/tmp/NEW-U4-RUN/summary.json -v
```

The final command deliberately returns nonzero for the retained failures.
This study makes no engine/native/VST3/MPC hardware, private/natural-vocal,
CPU timing, listening, acquisition/settling or universal sub-5 ms response claim.
No production default, requirements pin, device install, commit or deployment
was changed by this study.
