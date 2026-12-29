# Target-only generation-clock diagnostic

This source-only study selects the existing `script-sine-phase0` case from the
successful frozen Handoff48 plan03. It asks whether advancing a captured
generation's target carrier with its own captured source frequency changes the
scripted transition response while the source predictor, global clocks,
captures, construction metadata and gain remain exactly unchanged. It makes no
production, listening, natural-voice, reference-plugin, CPU or hardware claim.

The one input remains a 220 Hz synthetic sine at 44.1 kHz: 220500 body frames,
8820 zero-tail frames and 56 transport-framing frames. The host block is128.
Deep House controls and the installed110 render floor /0.35 ms model-gain
smoothing settings come directly from the retained production48 metadata.
The effective-target script is220→110→220 at the unchanged frames66167/132323,
enabled at11025 and disabled at220500. Physical220 input with Pitch−12 still
intends110 output; observed55 content is descriptive, never declared the target.

The three roles are the original frozen seam48, isolated49 with its new macro
disabled, and isolated49 enabled. Each is compiled with TRACE0/1, production FP
only. Both baseline48 captures and both49-disabled captures must reproduce the
retained complete transport PCM SHA-256
`c4ab65bd017c6e56990cd447b362ce5cf15dbe97f29e8d4f7151861c9c38aff8`.
Every role's TRACE modes must also match each other exactly. The49-disabled
common196 trace must match baseline48 exactly. All three roles must match184
protected common fields for every transport frame, with zero tolerance.

The entire12-field change budget is `periodic_l/r`, `wet_l/r`, `output_l/r`,
`h48_read_new_target_l/r`, `h48_read_old_target_l/r`, and
`h48_read_out_model_l/r`. Innovation, both global phases, source reads/inModel,
gain/correlation/reference, capture/N/generation construction metadata and all
tracking fields stay protected. The three49 diagnostic fields append after the
unchanged196-column prefix. Disabled49 per-generation clocks are NaN with an
explicit zero availability flag. Baseline48 has no49 clock fields. External
guidance and analysis-only ticks are forbidden; the frozen observer's only tick
call supplies the ordinary controls and all phase policies remain false.

The four fixed event supports span±4410 frames, half-open, around request-on,
script-down, script-up and controller-off. Script-down/up are the primary
causal contrasts. For each role and channel, the first maximum absolute wet
sample across the entire original229320-frame prefix selects another clipped
±4410 context; exact tie counts are retained. Every generation change in the
union of these contexts selects its preceding/current/following frame. Each
peak also selects±1. Every role is read at exactly the same selected frames,
without nearest-time or generation-ID alignment. Protected fields are stored
once per row after complete exact equality is proven; each role retains its
changed values and explicitly labelled49 diagnostics. These selected contexts
do not establish the earliest cause.

The unchanged frozen48 metric helper supplies fixed55/110/220 Hz complex
projections on the four event supports, with the absolute recording-frame-zero
phase, signed Gram matrix, rank, conditioning and image leakage. Raw residuals
retain DC and omitted components. These finite nonstationary projections do not
establish stationary pitch truth, AM, additive disjoint harmonic energies or
sonic acceptance. No fitting or extra renderer case is allowed.

`prepare` freezes only the source/header/support/probe closure and a concrete
prospective plan. The coordinator must review its exact hash before `execute`.
Execution is serial, core soft limit0, explicit child limits30 seconds, inside
the coordinator's separately enforced120-second outer phase. DSP Lab owns
transport, process execution, workspace cleanup, provenance and projection
mechanisms. The plugin adapter owns only these controls, roles and invariants.
All generated binaries, audio and dense traces are disposable after sparse
scalar observations and failure/provenance receipts are saved. The retained48
source, plans, captures and listening assets remain untouched.

No49 compilation, render, test or acceptance result has been claimed here.
