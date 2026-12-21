# Agent034: Drive amplitude/polarity transient baseline

All34 authorized outputs are retained:12 C011-tracker,12 normally licensed LAB,
and10 fresh calibration/silence outputs. Zero unavailable states, retries or
sonic samples at/above unit full scale. All187 archive files independently
match the complete inventory; each output was independently reread and checked.
The unchanged core used fresh instances at48kHz/128frames. Neutral delays are
LAB2419 and C0112048 frames, applied once per processor.

Four stereo same-polarity impulses at frame12000 in156000frames use amplitudes
±0.25 and±0.001 at Drive0/50/100. No natural inputs or candidate C035 renders
were added. These are amplitude-dependent nonlinear transient observations.

Channel0 polarity-odd energy centroids, milliseconds:

| Drive | Amplitude | LAB | C011 |
| ---: | ---: | ---: | ---: |
|0|0.25|0.02064|approximately0|
|50|0.25|0.02807|0.001626|
|100|0.25|0.43358|0.005212|
|0|0.001|0.02202|approximately0|
|50|0.001|0.02011|0.003110|
|100|0.001|0.02056|0.005212|

At0.001, LAB raw centroids are59.66..79.68ms; the even components contain
startup/DC. Raw low-amplitude recovery is therefore confounded. At0.25/Drive100,
the odd component still differs substantially. Fresh-instance odd/even algebra
does not isolate physical kernels or prove all startup effects cancel.

All original audio, signed odd/even descriptors and complete stereo10ms
envelopes remain local under the aggregate digest in the JSON. No fitted delay,
gain, decay constant,20Hz filter, recovery pass threshold or waveform-parity
score was introduced. This archive supports separately authorized C035-r2
evaluation; it does not explain that candidate's sine-offset recovery by itself.

Reproduce using the pinned interpreter and the exact hashed baseline:
`agent034_analyze.py --baseline RUN/report.json --baseline-sha SHA --output NEW_LOCAL_JSON --summary NEW_LOCAL_SUMMARY`,
then `agent034_report.py`. Full paths and SHAs are bound by `agent034-report.json`.
