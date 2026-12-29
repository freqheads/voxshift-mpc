# Read-only current render-gate accounting

The existing current04/06 retained records do not identify the reason for
each29-sample eligibility/model-valid withdrawal or the04 gap
[230018,230888),5.215828–5.235556s. They retain entry/exit clocks, coverage
hashes/counts and16-field audio/source/gain contexts, without the direct
confirmed/evidence/eligible fields needed at each lost frame. Context60 already
states this limitation. No below110 or unvoiced cause can be reconstructed
from those summaries, source_hz, modelValid or selected brief audio peaks.

`summarize(trace,index,body_frames,clip_id,rate=44100)` accepts the runner's
already open169-column trace/memmap and exact name-index map. It opens no
audio or files, mutates no input, changes no threshold, creates no cohort and
does not edit the runner. Caller uses DSP Lab-owned transport/storage,
provenance and cleanup as before. No new render is authorized here.

Required predicate columns are original169 indices:

| Column | Index | Role |
| --- | ---: | --- |
|frame|0|Exact source clock|
|render_minimum_hz|43|Actual per-frame configured floor|
|render_evidence_hz|44|Actual evidence used by the render gate|
|render_confirmed|45|Actual combined confirmation predicate|
|render_eligible|46|Actual outcome to reconstruct exactly|
|dry_l,dry_r|87,88|Observed raw full-band source-energy accounting|

Every frame must satisfy the literal source rule:
`floor<=0 OR (render_confirmed AND finite(evidence) AND evidence>=floor AND
evidence<=1000)`. A mismatch raises `GatePredicateMismatch`; its `.details`
contains interpretation_blocked, mismatch count and first direct clock rows.
The caller must retain those details and block interpretation, never silently
adjust a floor, coerce a flag or discard the frame.

There are only five labels: eligible, confirmed_below_floor,
confirmed_above_1000, confirmed_nonfinite, unconfirmed. Unconfirmed remains
unconfirmed. It is not relabelled unvoiced, silence, bad pitch or low frequency.
Raw readiness, selected/confirmed/provisional and publication-age fields are
retained at reason boundaries solely as observable context; they are not a
fabricated internal cause for the combined false predicate.

The helper retains all transport/body counts and durations, reason-clock
intervals, ineligible intervals and recovered/censored boundaries, whole-body
stereo source-energy denominators, per-reason numerator/fractions and missing-
interval source energy. All original body frames count, including quiet ones.
Zero source-energy denominators yield unavailable/null shares. No activity
cutoff, loudness model, gain/phase/delay fit or favorable window selection is
introduced. The two fixed04 windows are included at exact original clocks:
[230018,230888) and[226233,231525), the latter5.13–5.25s at44.1kHz.

`render_active` means voicedWeight>0 and includes the release. Model-valid can
also be false for capture/expiry reasons while eligibility is true; neither
is a substitute for the direct gate predicate. Retained boundary context names
and exact indices are frozen in source-plan.json. Current allow-provisional
analysis does not make provisional evidence render-confirmed.

The analysis detector supports65..1000Hz. The current110Hz renderer floor
deliberately releases pitch/formant correction to unshifted full-band input
for confirmed65..below110Hz evidence. That is a render-contract limitation,
not evidence that pitch detection failed. Drive/Mix/Output can still operate;
it is not a claim that the whole plugin or MPC insert is bypassed. The helper
has no correct-voice, no-dropout, perceptual or CPU acceptance threshold.
