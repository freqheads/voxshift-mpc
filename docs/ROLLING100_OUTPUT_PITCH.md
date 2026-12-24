# Independent final-output pitch diagnosis

This study finds unresolved final-waveform pitch problems and an important
observer limitation. It does **not** qualify the rolling renderer for production.
The original source-phase and sample-step failures remain recorded separately.

The [adapter](../comparison/rolling100_output_pitch.py) uses the pinned DSP Lab
`yin_f0` selector. Expected F0 never enters its search. A prospective freeze
fixed 25–2,200 Hz search, threshold 0.15, RMS floor 1e-6, 4,800-frame windows
and 240-frame hops at 48 kHz before any results. All 61 windows per trace remain;
the declared post-startup comparison uses 41 windows beginning at frame 4,800.
There is no gain, phase, polarity or delay fit and no output normalization.

The source cohort is the eight frozen Agent040/044 synthetic traces. Every
trace uses **Formant +5 semitones**, a **5 ms capture deadline**, **150 µs gain
smoothing**, the original significant-line envelope and one-period minimum YIN
window. Adaptive analysis and stable stereo reference from Agent037 are off.
Source-residual phase is on except for the explicitly named old-lock control.
These are older diagnostic settings, not the forthcoming full Pitch/Formant
grid or the newer narrow-envelope, 1 ms/350 µs profile. The additional 32 traces
are root's frozen two-past-cycle-overlap/gain factorial on this same setup.

## Calibration and interpretation

Each exact observation support also measures the raw input and ideal
`0.2*sin(2*pi*P*truth_phase)` through the identical selector. Mean phase increment
over that whole support supplies truth after selection. All 1,640 post-startup
raw/ideal pairs meet the preliminary voiced/25-cent calibration condition.
Eight static controls from 32.5 to 2,000 Hz pass, with maximum error 1.477 cents.
Every ±50-cent and octave error control is detected in every post-startup window.

That preliminary calibration condition is **not an uncertainty certificate**.
The ideal vibrato's same-support mean-frequency bias approaches 17 cents.
Consequently, some known ±20-cent controls exceed the 25-cent comparison
threshold. Near-threshold output results cannot independently decide the
25-cent objective. The 100 Hz, 0.012-cycle phase-modulation control is never
flagged by this 100 ms observation even though its known instantaneous pitch
deviations exceed 25 cents. This observer therefore cannot qualify rapid jitter
or instantaneous pitch. These failures are retained; the observer was not
retuned after seeing them.

`qualified` fields in the raw report mean only the preliminary raw/ideal
condition above. They do not mean production, listening or calibrated pitch
qualification. Output `unvoiced` means YIN found no below-threshold stationary
minimum; it does not prove the absence of an audible pitch. Multiple local
minima remain in the report. Their existence alone does not establish multiple
fundamentals.

## Observations

All rows below have 41 post-startup windows. Counts overlap only through their
100 ms supports; unvoiced and over-25-cent counts are mutually exclusive.

| Original040 trace | Output unvoiced | Selected over 25 cents | Maximum selected absolute error |
| --- | ---: | ---: | ---: |
| Controlled vibrato, P=1 | 0 | 0 | 16.02 cents |
| Controlled vibrato, P=2 | 28 | 13 | 1,204.78 cents |
| Real tracker vibrato, P=1 | 0 | 0 | 16.11 cents |
| Real tracker vibrato, P=2 | 30 | 10 | 1,206.66 cents |
| Old-lock controlled vibrato, P=2 | 28 | 13 | 1,214.70 cents |
| Tracker excursion, P=0.5 | 0 | 0 | 23.16 cents |
| True excursion, P=0.5 | 4 | 7 | 2,401.01 cents |
| Controlled vibrato, P=0.5 | 11 | 14 | 42.33 cents |

The P=2 results retain octave-low selections or lack stationary minima despite
the ideal target being measurable on those same supports. Final-output F0 alone
cannot identify the cause: source residual, gain/envelope changes, other
sidebands and nonstationarity require separate stem/spectral diagnosis.

Root's overlap plus 350 µs profile passes its original sample-step checks but
still has 30 unvoiced and 11 octave-low windows for controlled P=2, and six
unvoiced plus 15 over-threshold windows for real-tracker P=2. It also retains
near-threshold failures in the sub-octave and excursion cases. Smoother steps
do not qualify the full transformed waveform. No profile is selected here.

The [compact evidence](../evidence/rolling100/output-pitch048.json) contains all
40 trace results, controls, identities and analysis-support unions. These unions
describe affected **observation supports**, not exact audible failure durations.
The full report and all raw/ideal/output curves are local at
`/private/tmp/voxshift-rolling100-048/run001`. Ten artifact/calibration checks pass
in `/private/tmp/voxshift-rolling100-048/verification.json`; that verifies the
study records and retained observer blind spots, not plugin quality.

## Study API and reproduction

Use the published noneditable DSP Lab installation pinned to
`efad9cf9ab572b5a75f5a61f5e653a7e1c720c61`. Archived trace files must already be
available locally. Choose new output folders:

```sh
python comparison/rolling100_output_pitch.py prepare \
  --provenance /private/tmp/voxshift-rolling100-044/provenance.json \
  --overlap /private/tmp/voxshift-root-overlap-001/summary.json \
  --output /private/tmp/NEW-PITCH-FREEZE
python comparison/rolling100_output_pitch.py run \
  --freeze /private/tmp/NEW-PITCH-FREEZE/freeze.json \
  --output /private/tmp/NEW-PITCH-RUN
```

`prepare(provenance, output, overlap=None)` validates the original trace hashes,
optionally adds the frozen factorial cohort, and writes policy/source/tool
identities before observing pitch. `run(freeze_path, output)` rejects changed
policy, adapter, reports, traces or dependency identity, then writes calibration,
per-window candidates and scalar results. Both require fresh destinations and
raise errors on identity/cohort mismatches. Frames use half-open bounds; audio
is the original double trace containing Float-narrowed final output. The adapter
does not own or delete input traces and performs no capture or device action.

This 100 ms offline analysis cannot measure sub-5-ms transformed response,
physical monitoring delay, instantaneous pitch or fine transient duration.
Sine sources do not qualify vocal formants. No private material, native wrapper,
hardware, CPU, listening or production qualification was performed.
