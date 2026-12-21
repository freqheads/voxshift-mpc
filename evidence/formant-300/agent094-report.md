# Synthetic levels, onsets and tails

Completed 144 signal renders and 12 matched-zero renders at 48 kHz / block128 in 19.21s. All rendered samples finite, exact binary/source/control-manifest/adapter/script hashes unchanged before and after. Native compiled P001/P002 and source-built B088/original used the existing candidate host and DSP Lab.

Each fresh instance received 250ms silence, one second stereo 18-harmonic cosine signal at137/149Hz, and two seconds silence. Hard and10ms fade edges; levels −90/−60/−30/−12/0/+6dB relative to unit peak; Formant−12/0/+12; Pitch0/Drive0/Mix100/Link off/Transpose/Output0/Bypass off. A shared synthetic base waveform was divided once by its peak before known input multipliers; outputs remain unnormalized and unaligned. No private input, vendor code, tuning, source/model edits, installation or listening was involved.

Finite output is the bounded functional gate. Overs, DC, startup steps, nonlinear scaling and tails are descriptive; no sonic acceptance threshold is implied. The +6dB source intentionally exceeds unit peak.

| Binary | Max raw peak | Samples abs>1 | Max onset step | Max late raw peak | Max late corrected peak |
|---|---:|---:|---:|---:|---:|
| P001 | 4.39042902 | 24760 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| P002 | 4.39042902 | 24654 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |
| original | 3.62049866 | 29406 | 3.80193335 | 0 | 0 |
| B088 | 4.39042902 | 25050 | 3.13806236 | 2.58593423e-06 | 8.07525225e-07 |

Late means final250ms. Corrected means a separately rendered matched zero signal was subtracted; raw results remain retained. All P001/P002/B088 matched-zero renders peak0.00615476025 and end at RMS1.77838505e−6. Original zero renders are exactly zero. This inherited floor dominates very quiet raw observations; it is not a finalist-only change.

Scaling uses the known input multiplier only: c(level)−10^((level+30)/20)c(−30), c=y−matched_zero. No fitted gain or delay. The−30dB comparison is identically zero by construction.

| Binary | Corrected relative error range at−90dB | at−60dB | at0dB | at+6dB |
|---|---:|---:|---:|---:|
| P001 | 0.00372069–0.815381 | 0.00360664–0.00499923 | 0.114052–0.158009 | 0.231271–0.320395 |
| P002 | 0.00372069–1.11143 | 0.00360664–0.0049984 | 0.114052–0.157974 | 0.231271–0.320325 |
| original | 1.06277e-07–0.0843207 | 1.04579e-07–0.000135755 | 1.0417e-07–4.4405e-06 | 1.04774e-07–5.41488e-06 |
| B088 | 0.00372069–0.621378 | 0.00360664–0.00500124 | 0.114052–0.158074 | 0.231271–0.320527 |

Both finalists retain B088 high-level dependence and low-level floor. Fullscale overs and onset discontinuities remain substantial on this deliberately hard/hot synthetic family. These observations do not establish audible acceptability or reference parity. Full per-case raw/corrected statistics, six fixed tail windows, known-multiplier errors, and hashes remain in JSON.

Limits: one synthetic stereo family, one native sample rate/block, fresh-instance fixed controls, no CPU/MPC hardware/real vocal/listening qualification. Reported latency labels the onset-step window; it never shifts output samples.
