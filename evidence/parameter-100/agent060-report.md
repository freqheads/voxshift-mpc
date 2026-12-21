C010-r5-modes-link is compiled privately and unpromoted. It derives from frozen
C010-r4-uncompensated; LegacyEngine, entry, manifest, ABI3 (all fields,800bytes),
source interpolation, S=T/F, A=1, q=a+F(t-s), D/history and final processing remain
unchanged. Only mode-ratio/cache/eligibility logic and explanatory comments differ.
Query/off siblings share exact sources; only observer export differs. Their actual
audio equivalence remains unmeasured.

Each channel now schedules Transpose, Quantize nearest-note-then-Pitch, or Robot
MIDI60+Pitch from its own tracker. Quantize logarithm/exponent recompute only on
actual channel tracker-frequency changes; full reset clears cache. Qualified
Mode/Link changes preserve both phases and existing grains. Link keeps the
existing smoothed nominal Pitch contribution to Formant; effective F outside
[.5,2] explicitly selects the aligned old STFT without clamping. Linked isolated
Pitch+/-12 with Formant0 is inside; linked combined+/-24 is outside. Extending F
to[.25,4] would require wider future-center lookahead and is not implemented.

Maximum synthesis frequency2264.464921Hz gives increment.283059 at8k. Every real
rate8..192k retains causal margin>=443samples and required history<=14598<32768.
Persistent-generation grain bound rises to660<1024; the unchanged arbitrary rapid
forced generation-toggle capacity limit remains. These are analytic/source
bounds, independently crosschecked at184001 integer rates, not native audio
qualification. Source/reset/output preservation and SDK compilation pass.

The prospective static pilot specifies14 cases/28 query-off outputs using only
existing public baseline/Q045/Robot051 input bodies. It includes independent
Quantize boundary, Robot source-frequency/pitch, isolated Link endpoints, explicit
Link fallback extremes, neutral impulse and silence. Root must resolve/verify
archive bindings and authorize execution. Automation continuity, all-rate native
audio, reference fidelity, aliasing, CPU, listening and hardware remain untested.
No Engine tick, plugin hosting, PCM/audio/reference/held-out access, production
edit, installation or commit occurred in this work.
