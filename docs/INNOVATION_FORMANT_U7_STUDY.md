# Innovation-formant U7: lower Burg orders

Order 6 passes the unchanged qualified-noise center and runtime gates under
both compiler policies. It reduces the witnessed voiced cutoff peak from
4.12380 to 0.30370, but increases the noise cutoff peak from 1.09479 to 1.32560.
It is a candidate for further testing, **not production qualification**. The
original voiced source remains unqualified and no universal gain bound follows.

Orders 8, 10 and 12 also pass the runtime checks but lose the identifiable third
noise resonance at Formant ratio 0.5. All outcomes remain in the report. The
aggregate `functional_passed` still includes failed historical controls and
remains false; each candidate has a separate qualification record.

## One prospective identification change

The [U7 policy](../tests/fixtures/innovation-u7-policy.json) declares orders
6, 8, 10 and 12 before compilation or measurements. Each changes only U5's
order 24. Window 512, hop 64, replay 1,024, crossfade 64, symmetric Hann,
reflection limit 0.9995, unused zero diagonal load, analysis-only 80 Hz/10 kHz
sections, raw-window eligibility and existing rejection magnitude 64 stay the
same. Added bandwidth is zero and the conditioning macro is off for U7.

This follows the separate cutoff diagnosis: a held generating-order-6 control
had much less voiced amplification than the fitted order-24 model, while U6
bandwidth expansion did not solve the problem. The generating polynomial is
never supplied to the candidate fitter. The original held-filter oracle still
uses it as an independent filter-realization check, exactly as before.

All four orders and all U1–U6 controls were completed without selecting another
order, changing levels or tuning thresholds after the results. In particular,
the generating fixture has three pole pairs; success at order 6 on this fixture
does not establish suitability for other voices, envelopes or resonance counts.

The component header is unchanged at
`6891a454742a6e1839c7f3703004a814237007cd0e44f7116f2c536edabda033`.
Only the plugin-specific study adapter and probe accept the declared lower-order
profiles. The existing `InnovationFormantSettings::order` field already supports
these values. The lifecycle negative test now sets `windowSamples == order`,
which is invalid for every tested order; the old fixed invalid window 16 would
have been valid for the new smaller orders. No audio processing arithmetic,
default, main renderer, wrapper, parameter ID or installed plugin changed.

## Actual outputs and unchanged gates

The source remains 48 kHz stereo, two seconds of the original seed-15015 noise
and 110 Hz voiced fixtures plus one second of zeros. Input Float SHA256 remains
`1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab`.
Only the noise channel passes the original source-center qualification.

The original Welch 16,384 observation over frames `[24000,96000)`, 50 Hz
Gaussian dB smoothing, 1 dB prominence, ±5-semitone search and 1-semitone center
gates are unchanged. Literal and independently selected all-pass-warp targets
remain separate. Production and contraction-off builds give the same selected
order-6 centers and raw peaks shown here; their complete Float streams can
differ and both hashes remain recorded.

| Formant ratio | Order-6 noise literal errors, semitones | Independent warp errors, semitones | Raw noise / voice peak |
| ---: | --- | --- | --- |
| 0.5 | −0.0532 / +0.0071 / −0.1362 | −0.0653 / −0.0387 / −0.3202 | 0.183269 / 0.026856 |
| 1 | +0.0098 / −0.0253 / −0.2178 | +0.0098 / −0.0253 / −0.2178 | 0.176194 / 0.026889 |
| 2 | −0.8616 / −0.6010 / −0.5896 | −0.8137 / −0.4211 / +0.0997 | 1.325600 / 0.303700 |

The ratio-2 first-center error is relatively near the unchanged one-semitone
limit. No extra allowance was introduced. Orders 8/10/12 have respective ratio-2
noise/voice peaks 1.13054/1.05940, 1.18439/1.45434 and 1.42320/1.55077; their
missing compressed third peaks remain failures.

Each lower-order candidate has zero ordinary replay/audio failures, exact
neutral Float output including startup/tail, zero terminal last-2,048 tail
peak, and passing lifecycle/allocation/fault/reset/partition checks. The sample
adapter safety checks cover 8/44.1/48/96/192 kHz and caller partitions
1/37/128/511. These are standalone sample adapters, not native or hardware tests.
Original source-model held-oracle errors remain under the unchanged `1e-6`
limit; they do not measure lower-order identification accuracy.

All U1–U6 waveforms, original counters, channel metrics, U6 cutoff records and
actual-bank traces match their preceding evidence exactly. Historical failed
controls remain failed. The two explicitly changed study files and all 20
other archived files are tracked separately, and the component header retains
its exact bytes.

## Headroom and cutoff context

Active-input RMS is 0.038566 noise / 0.006697 voice; raw input peaks are
0.176194 / 0.026889. The following production-build values use no fitted gain,
alignment, output normalization or limiter. Body RMS uses the original spectral
region; cutoff RMS uses the first 128 samples after the source stops.

| Profile / ratio | Body RMS noise / voice | First-128 cutoff RMS noise / voice | Whole-output peak noise / voice |
| --- | --- | --- | --- |
| U5 / 0.5 | 0.031764 / 0.004491 | 0.021841 / 0.002382 | 0.160794 / 0.026856 |
| Order 6 / 0.5 | 0.039200 / 0.008763 | 0.027940 / 0.003850 | 0.183269 / 0.026856 |
| Neutral, either | 0.038427 / 0.006703 | 0 / 0 | 0.176194 / 0.026889 |
| U5 / 2 | 0.067462 / 0.011073 | 0.442496 / 1.011968 | 1.094794 / 4.123796 |
| Order 6 / 2 | 0.072799 / 0.017588 | 0.605326 / 0.094457 | 1.325600 / 0.303700 |

For order 6 at ratio 2, the noise peak is at one-based sample 96,017 and voice
peak at 96,007, after input source sample 96,000. The first noise output above
unity is at 96,005. Voice does not exceed unity in this fixture. These are
descriptive headroom outcomes; no new unity-level acceptance gate was invented.
Order 6 reduces the voiced cutoff event while increasing steady voiced level
and the noise transient. It is not a level-preserving refactor.

Dense double evaluations of actual pre-cutoff order-6 bank transfers still
reach approximately 64.5–66.8 dB on noise and 55.7–57.0 dB on voice. They are
sampled frequency diagnostics susceptible to cancellation, not continuous gain
or stability bounds. All 48 distinct retained lower-order bank polynomials are
Schur-stable independently at 50 and 100 decimal digits. This bounded witness
does not establish time-varying stability or acceptable transient gain.

Complete original-observer noise peak lists are retained, including weak
additional peaks rather than only the three target-selected resonances. Their
absolute spectral levels and prominence remain available for later assessment;
no additional-resonance or listening threshold was invented here.

Exact output RMS was requested after the initial renderer had discarded its
arrays. A separately declared post-run level supplement therefore rerendered
the frozen binaries without modifying any candidate or main report. Every
nonneutral full output and terminal counter record matches its original hash
before its levels are accepted. Neutral levels come directly from the already
verified exact input bytes. All 30 profile/arithmetic/ratio level records,
whole/body/tail RMS, cutoff timestamps and peak lists survive in scalar form.
This supplement is explicitly post-run descriptive analysis, not an original
prospective RMS acceptance claim.

## Reproduction and evidence

Use a fresh directory and the immutable conditioning study environment:

```sh
/private/tmp/voxshift-rolling100-conditioning-pin-env/bin/python \
  comparison/innovation_formant_study.py prepare \
  --policy tests/fixtures/innovation-u7-policy.json --output /private/tmp/NEW-U7-FREEZE
/private/tmp/voxshift-rolling100-conditioning-pin-env/bin/python \
  comparison/innovation_formant_study.py run \
  --freeze /private/tmp/NEW-U7-FREEZE/freeze.json --output /private/tmp/NEW-U7-RUN
```

The declared runtime is published, noneditable DSP Lab
`d533560456ee45ed2e0fec42f0d69d6f63b47753` (`1.2.0.dev11`). All preceding
runtime header identities remain unchanged. No consumer requirements pin was
upgraded. Prior freezes require their archived exact adapters; their source
hashes were not rewritten to accept this extension.

- [Compact evidence](../evidence/rolling100/innovation-u7.json) retains every U7
  row, qualification, build identity, RMS observation and verification outcome.
- [Prospective source freeze](../evidence/rolling100/innovation-u7-freeze.json)
  binds the exact fixture, policies, adapter, probe and shared headers.
- Full 78-row report and local source/binary/verification/level artifacts:
  `/private/tmp/voxshift-rolling100-061`.
- Five opt-in checks: `tests/test_innovation_u7.py --report FULL_SUMMARY
  --verification VERIFICATION_JSON -v`.

Twenty-two independent provenance/order/preservation predicates and all five
evidence tests pass. No engine integration, private recordings, native/VST3/MPC
execution, transformed-feature latency, CPU timing, listening, installation or
production-default qualification was performed.
