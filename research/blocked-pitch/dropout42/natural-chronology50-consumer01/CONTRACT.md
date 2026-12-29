# Natural50 diagnostic source contract

This is a source-only diagnostic, not a processing candidate, latency result or
permission to compile/render. The user reports a late, sudden lower-voice entry
with an excessively loud short attack. Both complete natural clips are failing
examples; Case 2's preference over the reference is not an acceptance result.

The isolated engine is handoff48's `0955f566...` copy with exactly the two
refined-selector opt-in lines removed. Its tracker selection is therefore the
original API-old-global selection, not refined-global. `AdaptiveVoiceTracker.h`
is unchanged. Every original API-old-global engine line remains literal and in
order; only handoff48's existing diagnostic hook/cache additions remain.
Production headers, frozen47/48/49 sources and the active preview are unchanged.

The natural observer requires `VOXSHIFT_TEST_APPLIED_PITCH48=1` solely to expose
the local/arbitrated/effective natural result snapshots and the already-latched
old/new source/target reads. It rejects every nonzero runtime arm, writes
`request.enabled=false` unconditionally, and writes a disabled target of zero.
It never supplies source-frequency guidance, confirmation, a gate decision,
history, phase, model state or a new publication cadence. Ordinary `tick()` uses
its default null external pointer and `analysisOnly=false`. Macro0 observer48
would expose the 46 common private fields but leave its other 53 fields,
including actual reader values, unavailable; it is not the desired trace role.

The observer's first 196 columns retain observer48's names/order/expressions.
Only `n50_output_gain=e.gain_` is appended, giving 197 columns. The private
99-field snapshot is copied unchanged into a 100-field snapshot before that
single scalar copy. This separates the output-control gain's startup smoothing
from the model's correlation/reference gain. No FFT, table reader, interpolation,
resampling, waveform analysis or metric call is added by the observer.

Natural publication fields and source clocks must retain their meanings:
`h48_effective_updated`, `h48_effective_sample` and
`h48_effective_samples_seen` describe the unchanged selected natural estimate;
the actual post-tick carrier remains `source_hz` / `h48_actual_hz`. Synthetic
publication markers must stay false/zero. Request-off is not a forced-pitch
experiment. Estimate age is not audio latency or true voice-onset latency.

Before interpretation, the separately reviewed runner must establish complete
Float32 output equality to the prior actual SDK Drive0 captures, plus exact
TRACE0/1 output equality. The concrete natural50 runner must also run an
unmodified original97-column trace and require exact full-transport equality
of all 97 original fields before interpreting chronology. Use the same complete source, chronological one-second zero tail,
framing, accepted Float controls, 44.1 kHz / 128 frames, FP policy and frozen
16-source/65-header/support closure. Keep both phase flags false and the
confirmed-only 110 Hz gate. Do not change those policies to make the diagnostic
pass. A representation candidate is a separate source role, never substituted
for this baseline.

The next analysis is onset/re-entry chronology, not a new RMS pulsing detector.
It must distinguish acquisition, confirmation/provisional evidence, current
confirmed evidence below 110 Hz, history/capture wait, model entry, one-ms
voicing release/attack and 350-us model-gain response. A small global below-gate
frame count may still explain an important audible attack. Raw source/current
input, source-model reads, target-model reads and the actual mixed stems must
stay separate. First nonzero periodic/correction samples are technical markers,
not proof of the first correct lower-pitched sample. Zero queued output samples
do not establish zero transformed-response delay.

No audio, native build, reference-host load, private answer-key access or device
action has been performed by this source task. The persistent comparison at
`measurements/listening/reference48-recovery50/session/` must remain intact.
