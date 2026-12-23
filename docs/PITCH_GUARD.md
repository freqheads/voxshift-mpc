# Automatic pitch-correction guard experiment

This development experiment investigates unwanted correction during uncertain
vocal pitch changes in Quantize and Robot. **Profile 0 remains the default.**
Profiles 1 and 2 are candidates requiring synthetic, complete-plugin, CPU and
natural-vocal qualification. A confident estimate, a completed capture or finite
output alone is not acceptance.

This study is paused in favor of the separate
[streaming renderer](REALTIME_RENDERER.md), which changes actual audio buffering.
Guard candidate D remains unqualified because its glide coverage fails the
unchanged 90% gate. Ordinary test discovery skips this explicit research study;
run `python tests/test_pitch_correction_guard.py` (or set
`VOXSHIFT_RUN_GUARD_STUDY=1`) to execute it and retain that failure. The skip is
not a passing qualification or a change to the frozen acceptance thresholds.

The latest measured guard candidate remains unqualified: moderate-glide trust
coverage is 74.39%, below the unchanged 90% gate. The guard preserves the
2,048-sample STFT audio path; it does not deliver the separate low-latency audio
renderer objective. Default profile 0 remains active, and the failed synthetic
candidates are retained in the [experiment evidence](../evidence/pitch-guard/README.md).

The guard modifies only the automatic mode correction. Manual Pitch and
Formant, Link, Drive, Mix, Bypass, the 13 parameter IDs, saved-state schema,
meters and native latency policies retain their existing interfaces. The
original tracker continues to provide the envelope-blur frequency. Exact
manual-path output is an independent gate. The audible signal remains full-band;
analysis filters never replace the output or become an audio bypass route.

## Compile-time profiles

| Define | Meaning |
| --- | --- |
| `VOXSHIFT_PITCH_GUARD_PROFILE=0` | Legacy correction and tracker; default. New guard analysis/state/work is compiled out. |
| `VOXSHIFT_PITCH_GUARD_PROFILE=1` | Separate rolling estimator with light logarithmic pitch smoothing; no trust/novelty policy. This is the guard-disabled control. |
| `VOXSHIFT_PITCH_GUARD_PROFILE=2` | Full early-advisory, pending/trusted-pitch and hysteresis candidate. |
| `VOXSHIFT_PITCH_GUARD_VOICE_BAND=1` | Default optional analysis-only 80 Hz high-pass and 10 kHz low-pass biquads. These are rolloffs, not ideal brick-wall boundaries. |
| `VOXSHIFT_PITCH_GUARD_VOICE_BAND=0` | Omit only those two optional biquads. Downsampling still uses its mandatory anti-alias FIR. |

These are developer build choices, not additional plugin parameters or an
installed quality menu. Existing experimental formant builds also inherit
profile 0 unless the guard profile is explicitly selected. Promotion must
preserve the meaning and source identities of historical research fixtures.

Use the immutable DSP Lab dependency from the requirements files:
`e6f2cd33f65ef3605825783325dd7b4bb6aed670`. The shared
[rolling YIN API](https://github.com/freqheads/dsp-lab/blob/e6f2cd33f65ef3605825783325dd7b4bb6aed670/docs/api/rolling-pitch.md)
owns incremental differences, numerical policy and prepared storage. Shared
FIR, biquad, fractional-history and smoothing blocks supply the mechanisms;
VoxShift owns band/decimation choices, thresholds, note laws and acceptance.
No development environment or DSP Lab runtime is needed by an ordinary user
installing a compiled plugin.

The [native qualification adapter](../comparison/pitch_guard_vocals.py) builds a
fresh source snapshot with explicit definitions and records source, library,
compiler and DSP Lab identities. For example, from the repository root with
the pinned tools installed:

```sh
python comparison/pitch_guard_vocals.py build \
  --profile 2 --voice-band 1 \
  --output measurements/pitch-guard/build-p2-band1
```

The output folder must be new. This builds a local development library; it does
not install a plugin or write to an MPC. Keep production floating-point flags.

## Analysis, trust and audio timing

Both candidates receive the existing conditioned stereo mono sum. Optional
voice shaping uses source-rate shared biquads. Downsampling is independent:
the source-to-analysis stride is `clamp(floor(sampleRate/22050),1,8)`, producing
22.05/24 kHz at the common 44.1/48/88.2/96/176.4/192 kHz source rates. Other
supported rates retain their available analysis bandwidth. A downsampled path
uses a shared phase-zero FIR with `128*stride+1` plugin-designed Blackman taps,
bounded to 1,025 taps. Voice-band-off builds use the same anti-alias stage.

The rolling estimator searches 65–1000 Hz with 256 comparison pairs, a strict
CMND threshold of 0.15, silence RMS threshold `1e-5` and estimate cadence 16
analysis samples. A fundamental can be below an analysis rolloff or absent
from the spectrum while its harmonics remain. Do not equate the 80 Hz cutoff
or the 10 kHz upper rolloff with the pitch search range.

Profile 1 smooths valid estimates in MIDI/log-frequency coordinates with a
2 ms time constant. Profile 2 maintains a separate trusted pitch and a pending
candidate: stable updates retain trust at confidence at least 0.88 with no
innovation above 0.75 semitones; acquiring/reacquiring requires confidence at
least 0.93 and three consecutive estimates within 0.25 semitones. Initial
acquisition or a candidate more than 0.75 semitones from the established pitch
also requires at least 5 ms of continuous pending persistence in source-sample
time. Brief uncertainty on a nearby established pitch can resume through the
three-estimate gate. Estimate count alone cannot validate a new pitch family
because adjacent rolling updates share most of their evidence window. The
persistence requirement adds control-response time; it does not add an audible
sample buffer. These are
fixed candidate settings, not universal vocal-quality thresholds. Confidence
means periodicity, not probability that the selected pitch family is correct.

The early advisory compares the current analysis-side waveform with a predicted
previous cycle using shared fractional history. A past-only logarithmic pitch
slope, bounded to 48 semitones/s and smoothed over 10 ms, accounts for gradual
modulation at that cycle's midpoint; the advisory forecast is limited to one
semitone from the last trusted pitch. This
forecast affects only the advisory comparison, never the audible pitch target.
The estimator's shorter comparison window and the advisory predictor are
candidate design choices requiring the same stationary/glide acceptance gates.
The advisory tracks normalized residual
and reference energies with a 0.5 ms time constant, plus a fast/slow energy
change cue. An energy crest alone does not invalidate a well-repeating vocal
cycle: the energy-rise cue also requires waveform mismatch. Novelty uses
separate enter/release levels; an alert or large pitch innovation invalidates
current trust and starts a 4 ms minimum reacquisition hold. A new stable pending
pitch can qualify after that hold. Advisory state does not reset audio, clear
overlap/add, change latency, select dry output or notify the host.

Trust weight falls with a 0.5 ms time constant and rises with a 3 ms constant.
Quantize uses the accepted note with 0.6-semitone target hysteresis; Robot uses
MIDI 60. The automatic correction is
`(targetMidi - appliedMidi) * appliedWeight`, then the existing manual Pitch
offset and overall shift bounds apply. Uncertainty therefore reduces automatic
correction; it does not guarantee a fixed Robot pitch while F0 is unknown.
False alerts can temporarily leave a note less corrected, and missed alerts
can retain a wrong correction. Smooth control weights do not prove click-free
audio; the output waveform and listening need independent checks.

The engine stores **analysis decisions**, not an additional audible output
buffer. The newest-W YIN statistic compares two windows separated by its
selected period. Their pair midpoint is approximately
`(W-1)/2 + period/2` analysis samples behind the analysis endpoint, before known
FIR/delivery age. The implementation gives each observation that explicit
source-time coordinate and smooths the coordinate with the pitch. Each STFT
frame selects the newest pitch snapshot whose modeled evidence center is no
later than its own center, `N/2 = 1024` source samples before the endpoint.
The early-advisory weight comes from the actual center-time decision rather
than a newer alert. The recording and evidence clocks can therefore differ.

This removes a redundant fixed `N/2` history lookup on top of the estimator's
existing age. It is not a fitted delay or proof of perfect acoustic alignment:
nonstationary windows contain multiple times, confidence/acquisition can delay
acceptance, and optional biquad phase remains frequency-dependent. The FIR's
known analysis delay and modeled applied evidence age are separately exposed.

The existing FFT size 2,048, hop 256 and shifted-path latency remain unchanged:
about 42.67 ms at 48 kHz, before host buffers and converters. An advisory can
be causal without adding audio buffering, but that does not establish sub-1 ms
detection, correct pitch identification or audible processing. The neutral
Transpose direct-path policy also remains separate.

## Diagnostics

```cpp
static constexpr int vox::Engine::pitchCorrectionProfile() noexcept;
vox::PitchCorrectionDiagnostics
vox::Engine::pitchCorrectionDiagnostics() const noexcept;
```

Readback returns a detached value without allocation, locks, logging or host
callbacks. It does not synchronize threads. Serialize it with `tick`, reset
and prepare, or hand a copied snapshot to the editor using an appropriate
existing synchronization mechanism. Do not read the live engine concurrently.

| Fields | Units and meaning |
| --- | --- |
| `profile` | Selected compile profile, 0/1/2. |
| `analysisStride`, `estimateCadence`, `windowSamples` | Source-to-analysis integer stride; analysis samples between estimates; comparison pairs per lag. |
| `analysisRate` | Actual analysis sample rate in Hz. |
| `analysisFilterDelaySamples` | Known FIR group delay plus phase-zero delivery age, in **source** samples; excludes frequency-dependent voice-biquad phase and estimator acquisition. Zero without downsampling. |
| `inputSamples`, `analysisSamples` | One-based consumed source/analysis counts since reset; zero before consumption. Source input is already finite-conditioned by the engine. |
| `estimateUpdates` | Number of completed rolling-estimator estimates, not proof of correct pitch. |
| `noveltyEvents`, `innovationEvents`, `acceptedPitches` | Counts of latched early advisories, large stable-pitch innovations and accepted/reaccepted pending pitches. These are observations, not error labels. |
| `observedHz`, `confidence` | Latest estimator frequency in Hz and dimensionless periodicity score. Use `trackerReady`/`trackerVoiced`. |
| `trustedHz`, `pendingHz` | Last accepted and current pending frequencies in Hz. Trusted Hz can remain stale while `trusted=false`; pending Hz is zero without a current candidate. |
| `noveltyRatio` | Dimensionless normalized period-residual evidence; not a probability. |
| `guardWeight` | Current source-time trust envelope, nominally 0–1. It can describe a newer time than the applied frame. |
| `frameLookbackSamples`, `frameDecisionSample` | Actual selected pitch-snapshot lookback and its **one-based source recording clock** for the last automatic frame. That recording can be newer than the frame center while its modeled pitch evidence is older. Zero stamp means no snapshot was available. |
| `frameCenterLookbackSamples`, `frameWeightDecisionSample` | Requested STFT-center lookback and source clock of the center-time advisory weight. The latter is zero in profile 1. |
| `observedEvidenceSample`, `trustedEvidenceSample` | Last valid observation's comparison-pair midpoint and the timestamp weighted with accepted/log-smoothed pitch, in fractional source-sample coordinates since reset. These are models, not measured signal delays. |
| `appliedEvidenceSample`, `controlAgeSamples` | Selected modeled pitch-evidence center and its age relative to the current frame endpoint, in source samples. Nonzero applied evidence must not postdate the requested STFT center. |
| `appliedHz`, `appliedMidi` | Smoothed analysis pitch selected for that frame, before the manual Pitch offset. This is not measured output F0. |
| `targetMidi` | Selected Quantize note or Robot's 60, in MIDI semitones. |
| `appliedWeight` | Trust/voicing envelope stored in the selected frame decision; use this for the correction law, not current `guardWeight`. |
| `targetCorrectionSt`, `appliedCorrectionSt` | Automatic correction before and after the applied weight, in semitones; excludes manual Pitch and final overall shift bounds. |
| `trackerReady`, `trackerVoiced` | Valid estimator history and latest periodicity decision; readiness does not imply voice or unambiguous F0. |
| `trusted`, `unstable`, `frameTrusted` | Current trust, its inverse, and joint trust in the selected pitch and center-time weight decisions. |
| `voiceBandEnabled` | Configured optional voice-band flag. In legacy profile 0 it is configuration metadata only: the new filters are not active. |
| `correctionAvailable` | A candidate automatic-frame calculation has occurred since reset. It can be true with zero correction and an unavailable/untrusted pitch. |

Current estimator fields and last-frame fields intentionally have different
clocks. Automatic-frame fields retain their last values while Transpose is
selected; inspect the frame stamp and current mode. In profile 0, readback
contains the original tracker Hz/voiced result and `correctionAvailable=false`;
the candidate clocks and trust fields are inactive. Existing `trackedHz()` and
`voiced()` always refer to the original envelope tracker in every profile.

## Lifecycle, ownership and qualification

Construct the large engine during setup. In profiles 1/2, `prepare` allocates
the FIR, rolling-estimator and fractional-history buffers and designs bounded
coefficients. It can propagate allocation/configuration errors. `reset` clears
analysis filters, histories, decisions, clocks, trust and pending state while
retaining prepared storage. No guard state is serialized as a new parameter or
extra saved-state field. Tick, reset and diagnostics allocate/deallocate no
memory, perform no I/O and create no threads. Invalid-input conditioning stays
with the engine; analysis never writes into its audible input/output arrays.

Profiles 1/2 keep the sidechain warm even in Transpose so later mode changes do
not start with cold analysis. This has an added CPU cost despite unchanged
manual audio. Omitting the optional voice biquads removes those sections only;
the rolling estimator, anti-alias FIR and original STFT/tracker remain. CPU
savings must be measured on identified binaries, not inferred from a cutoff.

Qualification has separate scopes:

- [Frozen synthetic policy](../tests/fixtures/pitch-correction-guard-policy.json)
  and the [compiled Engine probe](../tests/pitch_correction_guard_probe.cpp)
  cover actual correction laws, event clocks, finite output, original/manual
  byte preservation, rates, callback partitions, resets and resource controls.
  Preserve failed and inconclusive cases; a short excursion without an observed
  estimator/pending excursion cannot establish rejection.
- [Natural-vocal adapter](../comparison/pitch_guard_vocals.py) and its
  [frozen policy](../tests/fixtures/pitch-guard-natural-policy.json) use fresh
  actual native-plugin processes with complete local clips, native rate/stereo,
  100 ms silent preroll, a 1 s tail, block 128 and explicit FixedStudio latency.
  Manual modes require exact complete bytes across variants. Automatic-mode
  waveform/dropout/adjacent-change witnesses do not provide ground-truth F0 or
  a listening verdict. Keep recordings and audition output local and out of Git.
- [CPU adapter](../comparison/pitch_guard_cpu.py) compares whole-plugin Mac
  native processing, with separate paired cohorts for profile-2 overhead and
  optional voice-band-off cost. Its `plan` command freezes matched builds and
  settings; `measure --plan ... --output ...` runs only in a coordinated quiet
  window. Each variant must match its **own** untimed audio/state preflight;
  automatic variants are intentionally allowed to differ. These timings are
  neither sonic acceptance nor MPC hardware/deadline qualification.

Do not tune on held-out vocals or promote profile 2 merely because one scope
passes. Keep the source policy frozen for a cohort, retain source/binary/input
identities, and qualify the final complete consumer before changing defaults.

Return to the [engine API](api/engine.md) or [development guide](DEVELOPMENT.md).
