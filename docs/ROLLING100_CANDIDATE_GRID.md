# Combined rolling-candidate synthetic grid

The combined candidate is **not production qualified**. All 63 actual-engine
captures retain zero output-queue samples and pass the four declared ordinary
model/history/filter counter checks. All seven neutral captures are exactly
equal to their input Float samples. Independent output-pitch, formant-center
and residual-source leakage failures remain.

## Candidate and source freeze

Agent050 froze the released Agent046 engine
`1ef014b253a57a70aea909fbbb4cb44fb7e4b9c946358e100396bf61f7e7b269`
before building or rendering. The exact seven fixtures from
`comparison/rolling100_development.py` remain unchanged: 57,600 stereo frames
at 48 kHz, including initial silence, fade, body and tail. Their hashes also
match the earlier development freeze002. Every fixture runs all nine Cartesian
Pitch/Formant combinations from −12, 0 and +12 semitones. Transpose mode,
Drive 0, Mix 100%, unity Gain, Link off and Bypass off are explicit.

The setup profile uses 1 ms capture attempts, 350 µs model-gain smoothing,
one-period legacy window minimum, first-estimate initialization and unvoiced
invalidation. It enables adaptive analysis with provisional pitch evidence,
stable channel selection, target-phase stabilization with source residual
scaling, the `vocal180Hz2F0` envelope and adaptive source-cycle transforms.
The internal Formant range remains 24 semitones for existing coupled targets.
These settings are experimental, not a production recommendation.

The standalone C++ adapter calls the actual `RealtimeEngine::tick` under the
production `-O2` visibility/section recipe, 48 kHz and caller block 128. It uses
installed, noneditable DSP Lab
`efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`. This run does not exercise the native
wrapper, VST3 or physical MPC. There is no alternate-contraction comparison in
this study.

## Signal observations

The shared independent `dsp_lab.pitch.yin_f0` searches 25–2,200 Hz at threshold
0.15, with a linear RMS floor of `1e-6`. It receives no expected pitch. Windows
are frames `[19200,26880)` and `[33600,41280)` (160 ms each). Raw source and
ideal target sine calibration use the same observer before captures. An output
window receives the unchanged 25-cent verdict only when both calibrations are
voiced and within 25 cents of their same-support mean frequency. Every output
failure and every unqualified window remains recorded.

| Source | Pitch pass / fail / inconclusive windows | Formant pass / fail / unqualified cases |
| --- | --- | --- |
| Steady 65 Hz | 18 / 0 / 0 | 9 / 0 / 0 |
| Steady 110 Hz | 18 / 0 / 0 | 9 / 0 / 0 |
| Steady 220 Hz | 18 / 0 / 0 | 3 / 5 / 1 |
| Amplitude-modulated 110 Hz | 9 / 9 / 0 | 4 / 5 / 0 |
| Vibrato 110 Hz | 0 / 0 / 18 | Not assessed |
| Glide 110→220 Hz | 0 / 0 / 18 | Not assessed |
| Material change at 110 Hz | 18 / 0 / 0 | Not assessed |

The vibrato and glide source windows themselves fail the stationary YIN
observer, so the 36 windows are inconclusive. They are not counted as output
successes or output failures. This observer cannot qualify instantaneous F0,
short jitter or sub-5 ms transformed response.

All nine pitch failures occur with amplitude modulation: the first sub-octave
window is unvoiced at each Formant setting; octave-up windows are unvoiced or
select approximately the original 110 Hz. The existing sparse engine traces
still track 109.9957–110.0084 Hz in these supports, with model Gain between
0.8326 and 1.1995 and voiced/model-valid flags set. The observation therefore
does not support blaming a gross tracker octave error alone.

Formants reuse the existing independent harmonic-amplitude peak selector and
its source-only ideal-envelope calibration. Literal target centers are
800/1,600/3,200 Hz times the Formant ratio; identifiable centers retain the
one-semitone gate. The selector uses output-observed F0, not the requested
target. Ten cases fail. Failing steady-220 cases still track approximately
220.003 Hz with Gain near unity. Missing output peaks remain failures when the
ideal calibration qualified. One coarse-harmonic ideal case is unqualified.

Octave-up source-exclusive odd-harmonic power retains the original −30 dBr
gate and first-72-source-harmonic support. Nine steady cases pass. All three
amplitude-modulated cases fail at −18.20, −16.59 and −14.80 dBr for Formant
−12, 0 and +12. This is a bounded leakage metric, not a full-band integral.

Full raw peaks, startup and tail levels are retained without gain, phase,
polarity or delay fitting. No limiter or output normalization was added. The
largest output peak is 4.59071 in vibrato Pitch −12 / Formant +12. Finite output
and zero original failure counters do not establish level safety or acceptable
sound. The probe does not export the newer residual-phase failure counters.

## Reproduction and artifacts

Use fresh output directories and the published-pin interpreter:

```sh
/private/tmp/voxshift-rolling100-pin-env/bin/python \
  comparison/rolling100_candidate_grid.py prepare --output /private/tmp/NEW-GRID-FREEZE
/private/tmp/voxshift-rolling100-pin-env/bin/python \
  comparison/rolling100_candidate_grid.py run \
  --freeze /private/tmp/NEW-GRID-FREEZE/freeze.json --output /private/tmp/NEW-GRID-RUN
```

`prepare` requires this declared engine SHA, freezes exact source and input
hashes, and performs source-only observer calibration. `run` validates those
hashes before and after compilation and captures, rejects an existing output
directory, and preserves raw output/stem hashes plus sparse nonaudio traces.
DSP Lab owns sample transport, disposable audio storage, measurements and
provenance. Captured synthetic audio is not retained after this study.

- [Policy](../tests/fixtures/rolling100-candidate-grid-policy.json)
- [Prospective source/input/calibration freeze](../evidence/rolling100/candidate-grid-freeze.json)
- [Compact results and verification](../evidence/rolling100/candidate-grid.json)
- Full local report: `/private/tmp/voxshift-rolling100-050/run001/summary.json`

Fourteen independent provenance/cohort checks pass; those checks do not change
the failed quality verdicts. This study performs no private-vocal capture,
listening, CPU timing, hardware operation, installation or default promotion.
