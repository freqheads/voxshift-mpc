# F500 agent096 fresh capture and validation

All three frozen finalists failed the unchanged fresh qualification. Each improves the mixed mean against B088, but each has a positive mean spectral component and individual natural shifted regressions above +1 dB. The original/default comparisons also exceed the individual guard.

| Finalist | Mean residual change vs B088 (dB) | Mean spectral change vs B088 (dB) | Mixed mean vs B088 (dB) | Qualifies |
| --- | ---: | ---: | ---: | --- |
| T045 | -1.069314 | +0.154070 | -0.457622 | No |
| T040 | -0.807187 | +0.279319 | -0.263934 | No |
| T077 | -0.968867 | +0.178677 | -0.395095 | No |

One normally licensed Little AlterBoy 5.5.4.18982 VST3 campaign supplied all six processors at 48 kHz/block 128. Capture and validation each ran once with the original frozen DSP Lab ca4c8fa5 runtime. All 342 native renders and 57 unique reference renders, including neutral calibrations, completed; every reused reference archive was checked unchanged. All 738 WAV files remain local (342 native outputs, 342 reference copies, plus retained input WAVs).

All 6,656 sealed source/runtime/reference artifacts matched before and after. Every processor received 56 case readbacks plus calibration, with exact raw/fixed metric recomputation, finite float32/length/hash/control/timing checks. Startup, 250 ms preroll and one-second tails remain included. There was no fitting, normalization, exclusion, retry, retuning or reselection. S003 remains secondary and cannot change qualification or ties.

B088 remains the research incumbent; the released original/default remains production. These are numerical reference-fidelity results, with no sonic identity, listening, release or hardware claim. Agent097 was notified only after final validation completed and is independently auditing retained artifacts.

Full local validation: `/private/tmp/voxshift-f500-agent096-validation-report.json`
Full validation SHA-256: `4a50704ac57375b4fb21b213e6ee07a5c8119c3098f73a7bfbec858af37dac40`
Anonymous scalars, all raw/fixed component rows and local provenance pointers: `agent096-execution-status.json`.

Private source identities, individual input hashes, audio, blind keys, vendor binaries and execution-manifest contents remain outside Git. Public changes are to remain staged, without commit or publication.
