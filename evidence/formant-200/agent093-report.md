# Bounded synthetic level, onset and tail diagnostics

Completed 180 signal renders and 15 matched-zero renders at 48 kHz / 128 frames in 25.09 s. Frozen C069/C057/C053 and B088/original were loaded through the unchanged candidate host and DSP Lab. All finite-output gates passed. All tracked binary, candidate source, frozen manifest, adapter and audit script hashes matched before/after; all frozen expected hashes verified.

Each fresh instance received 250 ms silence, 1 s deterministic stereo cosine harmonic signal, and 2 s silence. Hard and 10 ms fade edges; levels −90/−60/−30/−12/0/+6 dB relative to unit peak; formants −12/0/+12 semitones; all other controls explicit defaults, full wet. No private validation input was read or generated. No protected vendor code inspection, source/model changes, tuning or promotion.

These are bounded functional diagnostics, with finite output as the pass criterion. Fullscale overs, DC, startup steps, nonlinearity and recovery are measurements without a sonic acceptance threshold. +6 dB input intentionally exceeds unit peak. No listening/reference-fidelity claim is made.

| Binary | Max raw peak | Samples abs>1 (all rows) | Max onset step | Max last 250 ms raw peak | Max last 250 ms zero-subtracted peak |
|---|---:|---:|---:|---:|---:|
| C069 | 4.39042902 | 26223 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| C057 | 4.39042902 | 27379 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| C053 | 4.39042902 | 16042 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| B088 | 4.39042902 | 25050 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| original | 3.62049866 | 29406 | 3.80193335 | 0 | 0 |

Matched-zero behavior is inherited from B088 in all three finalists: every zero render peaks at 0.00615476025 and ends with last-250-ms RMS 1.77838505e−6. The original is exactly zero on silence. At −90 dB, raw active RMS in the three finalists is approximately 4.29e−4 and is dominated by this additive startup/low-level floor; zero subtraction is retained separately and is essential for interpreting scaling. This is not a newly introduced finalist-only floor.

Known-multiplier diagnostic: c(level) = y(level) − matched_zero; compare c(level) with 10^((level+30)/20) × c(−30). This uses the declared input multiplier, no gain/delay fit or output normalization. Raw scaling errors and corrected errors are both preserved. The −30 dB reference row necessarily has zero error.

| Binary | Corrected relative error range at −90 dB | at −60 dB | at 0 dB | at +6 dB |
|---|---:|---:|---:|---:|
| C069 | 0.00372069–2.58966 | 0.0035992–0.00501363 | 0.113912–0.1585 | 0.230379–0.321394 |
| C057 | 0.00372069–1.0852 | 0.00360664–0.00500987 | 0.114052–0.158369 | 0.231271–0.321129 |
| C053 | 0.00372069–1.14068 | 0.00360664–0.00537496 | 0.114052–0.169878 | 0.231271–0.34446 |
| B088 | 0.00372069–0.621378 | 0.00360664–0.00500124 | 0.114052–0.158074 | 0.231271–0.320527 |
| original | 1.06277e-07–0.0843207 | 1.04579e-07–0.000135755 | 1.0417e-07–4.4405e-06 | 1.04774e-07–5.41488e-06 |

The finalists and B088 retain substantial level dependence at high levels after zero subtraction (roughly 0.11–0.17 relative prediction error at 0 dB and 0.23–0.34 at +6 dB for hard onsets); the original is much closer to proportional scaling there. Extreme −90 dB errors include formant-dependent low-level behavior and small predicted denominators; they are diagnostic ratios, not perceptual scores. C069 has the largest −90 dB corrected deviation in this set.

All three finalists share the worst raw peak 4.39042902 and worst late corrected peak 8.07525225e−7 with B088. The original reaches peak 3.62049866 and returns exactly to zero in the final 250 ms. Fullscale sample counts differ by processor and formant; counts across these deliberately hot synthetic cases do not establish a sonic ranking. Per-case raw/corrected DC, RMS, finite status, overs, onset crossings/steps and six tail windows are retained in report.json, together with both-comparator scalar differences.

Whole-record maximum absolute channel mean (DC) is 0.00207914 for C069, 0.00203597 for C057 and 0.0122670 for C053, versus 0.00119607 for B088 and 8.88731e−5 for original. C053 therefore shows a larger DC observation on this signal; the raw per-case means are retained. Maximum onset step is 3.13806 for all finalists/B088 versus 3.80193 for original. These aggregates do not establish acceptable audibility.

Limitations: one deterministic synthetic stereo family, one native rate/block, fixed controls and fresh-instance recovery only; no CPU, hardware, natural-vocal or perceptual qualification. Native plugin rendering stayed unaligned and unnormalized; latency metadata only labels the onset measurement window.
