# Agent085: later frozen-finalist native two-control matrix

Status: declared before implementation/build/candidate audio. Analysis and plan
only. This is an independent functional diagnostic for later coordinator-frozen
finalists, not reference-fidelity scoring, a listening verdict or permission to
open new F500 reserved material. Changes to this protocol require a dated
amendment before its first candidate capture. Failed rows remain in the report.

## Shared execution policy

Use the exact consumer DSP Lab pin and its existing signals/metrics,
`audio_workspace`, `render_float32`, provenance and finite float32 readers.
Use the common native VoxShift host/thin adapter; do not copy ABI, subprocess,
transport or temporary-file machinery. Reuse the coordinator's common event
adapter for automation/reset if available; request a narrowly specified shared
extension if its capability is absent. No Python waveform model substitutes for
the actual compiled finalist. No private binary inspection is needed.

Record candidate/declaration/source/build/binary hashes, DSP Lab identity,
complete input hashes, settings and independent readback, event positions,
sample rate, blocks, frame count, fresh/reset/reused lifecycle, reported latency,
neutral measured latency and telemetry identity. Render 48 kHz, block 128 unless
a row explicitly changes block size. All eight physical controls are explicit:
Output=0 dB, Pitch and Formant as below, Link=0, Transpose, Drive=0, Mix=100%,
Bypass=0. No gain, polarity, per-case delay fitting, normalization, silent
retry, frame deletion or post-result case exclusion. Use 250 ms leading silence,
1 s trailing silence. Keep full startup/tail finite and level reports; measure
the named steady region separately. Preserve scalar/provenance records and only
coordinator-authorized listening audio through the shared disposal policy.

## Static controls: 75 principal rows per finalist

Cartesian Pitch {-12,-6,0,+6,+12} st by Formant {-12,-6,0,+6,+12} st (25 cells),
each on stationary periodic diagnostic inputs at f0 {125,250,500} Hz. Each body
is 3 s; evaluate 0.75-2.75 s relative to body onset, and retain acquisition/release
separately. Input amplitude is fixed at -18 dBFS RMS before capture and is never
renormalized per output. Record actual resulting peak and RMS.

The local profile composes DSP Lab `time_axis`, `tone`, fades and stereo
assembly into a harmonic-rich vowel-like periodic waveform with a known smooth
magnitude envelope and fixed harmonic phases. At sr=48000, define

```
E(v) = .03*exp(-v/9000)
     + exp(-.5*((v-800)/180)^2)
     + .7*exp(-.5*((v-1600)/240)^2)
     + .5*exp(-.5*((v-3200)/360)^2)
K = floor(.45*sr/f0)
b(t) = sum(k=1..K, E(k*f0)*cos(2*pi*k*f0*t))
gain = 10^(-18/20) / sqrt(.5*sum(k=1..K, E(k*f0)^2))
```

Apply the fixed gain and 10 ms linear onset/offset fades to the body. All
harmonic phases are zero in the cosine convention; express each cosine using
the shared tone primitive with its quarter-cycle time offset. Identical L/R
is the static policy. The -18 dBFS RMS target refers to the unfaded periodic
body, so fade duration cannot alter per-input normalization. Keep this exact
formula and the generated input hash in the fixture manifest. This fixture
is synthetic, not natural speech. The two lower
f0 inputs are the principal envelope probes; 500 Hz provides pitch/voicing and
sparse-harmonic coverage.

Predeclared measurements and desired functional gates:

- Independent broad-range audio F0 estimate plus expected-line harmonic energy
  report; report alternate/subharmonic candidates and low-confidence cases.
  Mean steady pitch error should be <=20 cents from P*f0. A low-confidence or
  octave-ambiguous estimate is a failure of that row's audio pitch gate, not an
  excluded row. Read synthesis-crossing frequency independently; it cannot
  replace the audio result.
- At each fixed Pitch, changing Formant should move measured F0 by <=10 cents
  across the five cells. Record each raw F0 and pairwise range. This directly
  tests that Formant does not change excitation rate.
- Estimate spectral-envelope displacement on 125/250 Hz rows by comparing
  measured harmonic magnitudes at their actual output frequencies to the
  declared smooth input envelope over 200-8000 Hz. Retain raw harmonic levels,
  the input-envelope samples and fit residuals. Search [-18,+18] st on a 0.01 st
  grid, including every output harmonic in this frequency band. Clamp measured
  amplitudes only at the declared -100 dBFS analysis floor. For each candidate
  shift s, compare adjacent-harmonic dB differences to those of
  20*log10(E(v/2^(s/12))) and minimize their unweighted mean squared difference.
  This estimates spectral shape without a fitted gain; raw levels are retained.
  Require >=12 measured harmonics, shape-difference RMS <=6 dB, and the range of
  shifts with loss <=minimum+0.25 dB^2 no wider than 1 st for a confident result.
  Report the entire objective curve and every confidence failure. No manual
  peak choice or fitted audio gain is allowed.
  The desired displacement is Formant within 1 st, and changing Pitch at a
  fixed Formant should change inferred envelope displacement by <=1 st.
  These are functional quality gates, not evidence of reference matching.
- Report envelope-model confidence and spectral residual rather than forcing
  a formant estimate from sparse harmonics. Failure/ambiguity remains visible.
  The 500 Hz rows have no envelope pass claim.
- Retain peak/RMS/DC, expected-harmonic and off-grid energy, minimum/maximum
  overlap sum, unsupported-window fraction and zero-read fraction. The
  P=-12/F=+12 corner is mandatory, including any F>2P grain gaps. No level or
  gap threshold is retuned from these results.
- Require exact input/output frame counts, finite output, unchanged source-time
  cursor increment 1 sample/sample, correct parameter readbacks, valid anchors,
  no future or stale accepted reads, and no live-mark overwrite. Report actual
  TD-PSOLA contribution/readiness. A row with only fallback audio cannot pass
  the claim that its voiced controls exercised TD-PSOLA.

The envelope estimator is plugin-specific analysis composed from common DSP
Lab harmonic metrics, not a new host or generic comparison implementation.
The generic F0 operation, if unavailable in common tools, belongs in DSP Lab
rather than a copied private analyzer. Its proposed policy is full-rate YIN
on the named steady window: lags ceil(sr/2200)..floor(sr/30), cumulative mean
normalized squared difference, the first descending local minimum below 0.15,
bounded quadratic refinement +/-0.5 sample, and an RMS floor of 1e-6. Retain all
other below-threshold local minima and the difference curve. No crossing/target
frequency may constrain its lag search. If this common operation is unavailable,
the F0 family is blocked until it is available; a Python DSP model is no substitute.

The approved agent002 preflight has stricter pitch gates (5 cents target error,
2 cents spread). These independent later diagnostics do not relax or replace
those required gates.

## Timing, voicing, automation and state diagnostics

The following are mandatory named diagnostics in addition to the 75 rows.

| Family | Fixed recipe/control coverage | Required evidence |
|---|---|---|
| Pitch isolation | F=0, Pitch 0->+12->-12->0; 250 Hz body, changes every 0.75 s | P changes only synthesis phase velocity; no S phase reset; local source T and cursor unchanged; steady F0 and envelope |
| Formant isolation | Pitch=0, F 0->+12->-12->0, same body/events | Source/synthesis clock frequency unchanged; H1 rate stable; local F/read changes |
| Simultaneous corners | (Pst,Fst) (0,0)->(+12,-12)->(-12,+12)->(0,0) | Exact event readback, finite transient, mark/anchor bounds, overlap gaps, no rewritten past marks |
| Slow->fast ring stress | 65 Hz periodic source for 1 s then 1000 Hz for 1 s; Pitch -12->+12 coincident with transition; F=-12 throughout | No active synthesis mark lost; actual maximum count and oldest/newest supported timestamps; observer rejection/acquisition |
| Silence and aperiodic fallback | 0.5 s silence / 1 s 250 Hz / 0.5 s deterministic noise / 1 s voiced / 0.5 s silence; cells (0,+12),(+12,0),(-12,+12) | Raw YIN, energy gate, observed/effective voicing, hold, phase seed flag, marks, readiness, blend, output onset/release; no invented phase observations |
| Gap/history | Identical periodic suffix preceded by distinct voiced histories and gaps {0,0.017,0.043,0.101,0.257} s; Pitch=0,F=+6 | Native H1/H2/H3 phase contrasts; test H1 invariance and (h-1) pattern; A/S equality at P=1; no absolute reseed |
| Independent channels | L=125/R=500 Hz; one-sided silence; one-sided noise; mirrored cases at (0,+6),(+12,0),(-12,+12) | Per-channel tracker/clock/anchor state and each audio F0; no cross-channel state contamination |
| Reset and blocks | Replay the simultaneous-corner history after native reset; repeat static (+12,-12),(-12,+12) at blocks 1,32,127,128,511 | Exact reset replay and chunk invariance under identical sample event positions; valid phase interpolation/first-seed stencils |
| Unsupported rate disclosure | Neutral and (+12,-12),(-12,+12) at 96 kHz | Source-bound eligibility/readiness/fallback telemetry; finite output; no full-range TD-PSOLA support claim if guard disables it |

Phase/history tolerances must be frozen against numerical repeatability before
finalist results are seen. Report raw contrasts even if amplitudes are too small
for a stable phase measurement. This phase board must use no target-derived
phase, delay or gain fit. It is separate from the static pitch/envelope gates.

Diagnostics that require private observer telemetry use an instrumented build
whose source transformation is declared and whose release-audio equivalence is
verified on the static matrix. The normal compiled build supplies the primary
audio evidence. If common tooling or telemetry is unavailable, mark the family
blocked rather than replacing it with a Python simulation or claiming coverage.
