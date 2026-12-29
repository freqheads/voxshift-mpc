# Two-clip natural onset and re-entry chronology

This is the proposed first diagnostic pass, not a renderer change. Use complete
Splice 04 and 06 at Drive 0. The user's late/loud short-attack report applies to
both; there is no need to ask for another timestamp or preference before this
pass. No reference capture or preview regeneration is needed.

## Transport and source gates

Keep the exact full inputs used by SDK48: 716,160 and 1,327,104 frames including
the original body, one chronological second of zeros and 128-frame framing.
There is no leading preroll, crop, normalization, fitted alignment, gain or
phase. Controls remain Pitch -12, Formant -3, Transpose, Link off, Drive 0,
Mix 100, Bypass off, Output -3, using the retained accepted Float32 coordinates.

Compile the diagnostic natural header/197-column observer as TRACE0 and TRACE1,
with requests locked off. Require both whole outputs to equal the actual SDK48
Drive0 decoded PCM hashes before interpreting any trace. TRACE0/1 must be exact.
Keep all 32 production flags, frozen shared65 headers, the unchanged tracker and
all other source/support inventories. No runtime mutation of the active page or
original recordings is permitted. Dense traces/audio/builds are case-owned
scratch and are removed after compact evidence.

The baseline must be API-old-global. Handoff48's unedited `0955...` header still
contains the refined selector; it is not an interchangeable natural baseline.

## Clocks and states to retain

Use existing actual sample clocks, not callback counts or guessed delays:

- current source frame, selected-estimate sample and samplesSeen, publication
  flag, last adaptive update, actual smoothed source Hz and current evidence Hz;
- effective ready/voiced, natural confirmed/provisional, cached pitchVoiced,
  explicit renderConfirmed/renderEligible, modelValid/renderActive and weight;
- current/previous generation id, capture/target sample, period, start, N,
  source Hz, source/target offsets, blend position/length and actual read weight;
- actual cached old/new source/target and mixed in/out model reads, per-channel
  correlation/reference/modelGain, filtered output gain, dry, periodic,
  innovation, wet and final stems.

The reader flags and generation-valid flags govern availability. NaN sentinels
stay unavailable. Synthetic request/status/publication values must show off.

## Entry classification and waiting exposures

Retain an event row for **every** model-valid false-to-true transition and every
render-eligible/render-active re-entry, de-duplicating coincident frame anchors.
Keep body and appended-zero-tail events separate. For each preceding closed
run, retain the counts/runs and last/first clocks of these distinct states:

1. effective analysis not ready;
2. ready but unvoiced, or cached published pitchVoiced still false;
3. voiced but confirmation unavailable or provisional;
4. current fully confirmed finite evidence below the inclusive 110 Hz gate;
5. other invalid/out-of-range evidence;
6. eligible evidence with no valid captured model;
7. a valid model contributing through the existing voicedWeight ramp.

Preserve component masks as well as a source-order first-failing-condition
partition. Report when states overlap; do not sum overlapping exposures as
unique time. Explicitly record the earliest current-confirmed-but-below-gate
sample and the latest such run before each entry, rather than dismissing it
because its total duration is small. Compare confirmation-ready-to-entry and
gate-open-to-first-capture clocks separately. Capture/history readiness is not
the same as having a useful voiced cycle in history.

Record technical first-nonzero dry, periodic and `wet-dry` correction samples
separately. They do not establish first correct pitch. Retain the existing
10-ms/-45-dBFS source-active context only as an analysis support with explicit
start/stop bounds, not a sample-accurate vocal-onset or sub-5-ms latency verdict.
Do not invent a natural F0 ground truth.

## Amplitude chronology, with no phase/RMS shortcut

For every entry retain sample-coincident boundary rows at n-1, n, n+1, n+16,
n+32, n+64 and n+128, clipped to the original full input. These resolve the
short gain/weight attack without keeping reconstructable dense vocal traces.
Record all modelGain clamp-entry/exit intervals using the implementation's
existing exact endpoints 0 and 4. Record the original reference-update branch
`reference > 1e-12` explicitly; do not divide by an unavailable/small denominator
or add an epsilon to improve the result. Current input versus actual inModel,
old/new target reads and modelGain must be available at the same sample.

For compact per-entry context, use a fixed 50-ms lead/25-ms follow, with raw
min/max/first/last state summaries and source/periodic/innovation/wet/final
linear energy and peak summaries. Overlapping event contexts are correlated.
Keep the current raw-input support and the accepted generation's nominal
historical [start,start+period) source support separate; integer support bounds
must be explicit and must not be called the exact interpolated table RMS.

Retain three deeper selection families per clip: the first **model entry** after
the first existing source-active support; per channel, the **technical event**
with the largest positive modelGain rise from its n-1 value within the first
128 event samples; and per channel, the **technical event** with the largest
final absolute peak within the first 1,103 event samples. The latter two families
explicitly consider every retained model/gate/active entry, gain-zero return,
gain-clip entry and reference-update re-entry, including events while the model
stays active. They are named `largest_technical_event_gain_rise` and
`largest_technical_event_post_peak` in the result. Use the first tied maximum,
retain tie counts, and take the union across channels. A missing n-1 value stays
unavailable. A selected maximum may lie in the zero suffix; its partition stays
explicit and is not interpreted as a musical onset.
Keep all event summaries so these descriptive selections cannot hide other
entries. At each selected context preserve aligned, per-role states and actual
peak-coincident rows. These are debugging contexts, not automatically audible
artifact labels or earliest-cause proofs.

At 44.1 kHz the fixed context lead is 2,205 samples and the positive-rounded
25-ms follow is 1,103 samples. Keep the exact sample counts/actual durations in
the report rather than claiming an exactly 25-ms discrete follow.

Short-window RMS changes alone are not AM/pulsing evidence. Keep raw periodic
and innovation energies plus their signed cross term separate; their changing
addition/cancellation may describe a spike/dip. Respect the Float32 stem
narrowing when comparing an energy identity, and retain any narrowing residual.
Do not sum overlapping harmonic families or normalize away output level.

## Representation-candidate comparison

A later candidate may change captured-cycle geometry and dependent model/gain
history while leaving natural tracking, control smoothing, source clocks,
analysis-reference selection and the explicit gate policy invariant. Freeze
that exact field budget before running it. Locate the first changed accepted
capture representation, then the first changed source/target model reads,
reference/correlation/modelGain, voiced contribution and output at actual source
indices. Compare on the union of either role's predeclared entry contexts, not
nearest-time matching or independently selected favorable windows.

Do not require modelGain/source reads to stay exact for a representation change;
that would reject the dependency under investigation. Conversely, do not relax
tracking/control/gate fields simply because the new audio is different. A new
valid capture or changed eligibility caused by altered history requirements
must be reported explicitly. No listening, CPU, whole-plugin, MPC or production
acceptance follows from this diagnostic alone.
