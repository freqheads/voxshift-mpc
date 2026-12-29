# Current-input prediction diagnostic

The completed causal experiment preserves the original periodic signal and
every declared model/tracker/gain/table invariant. The two alternative
prediction expressions produce different residuals and full outputs; they are
diagnostic oracles, not production candidates.

The authoritative completion result is
`evidence/blocked-pitch/dropout42/prediction60-completion-run02/result.json`
(SHA-256 `a00328b3f5edc7377137753be115c67d8ab331669a1cd68d89c521303ef7dd09`).
All 99 checks passed. The completion took 96.02 seconds; this is elapsed
experiment duration, not a callback CPU measurement. All DSP Lab source,
binary, trace, table and intermediate-audio workspaces were removed.

The original attempt stopped after two completed literal-baseline captures
because an optional 20 ms continuity summary called a maintained helper that
only accepts 10/50 ms. That harness error is retained as
`prediction60-run01/result.json`; no oracle had run and it is not a sound
result. Both original captures remain the logical observations. The reviewed
completion added the 25 missing logical captures and one explicitly separate
TRACE1 baseline analysis reproduction, requiring exact prior complete PCM,
metadata and the previously retained sidecar size. No prior table/sidecar
hash was invented. Total accounting is 27 logical observations and 28
physical captures, including the original two and that analysis reproduction.

Required cross-energy measurements retain every fixed 10, 20 and 50 ms body
window, including final partial and quiet/undefined cells. The optional
continuity helper remains at its supported 10/50 ms sizes. On these natural
clips, neither oracle uniformly improves adjacent source-relative RMS changes;
the pooled 10 ms p99/max values are higher for both. These scalar summaries
are not an auditory pulsing detector.

The known stationary 220 Hz and 5 Hz AM controls have model-valid coverage for
the entire [0.6,1.8) interval. Maximum observed source-pitch errors are 0.014
and 0.497 cents respectively. Between the six complete 200 ms cells, baseline
wet RMS spans approximately 0.000003 dB for stationary input and 0.0217 dB for
AM. These observations do not establish within-cycle fidelity or explain the
natural-vocal artifact.

Twelve explicitly requested, labeled diagnosis WAVs and a manifest are
retained locally under `measurements/diagnostics/prediction60-run01/`: full
baseline and both oracle outputs, baseline periodic and innovation components
at the accepted Output gain, and the derived `W*outModel*OutputGain` component
with modelGain omitted. The derived component changes no runtime state and is
not a fourth DSP treatment. Files preserve full body, tail and framing without
gain/phase/delay fitting or peak/RMS normalization. Component rounding means
their offline sum need not bitmatch the final Float output. Keep this audio
local and do not check it into Git.

No listening-key access, reference-plugin processing, device action,
installation, default change or release promotion occurred.

Subsequent actual component60 feedback reported by root was both-pulse in both
cases. This is separate from the earlier target-level58 feedback and does not
require decoding a key. Target-only unity62 remains an unexecuted secondary
diagnostic; phase/source-model investigation is the current priority.
