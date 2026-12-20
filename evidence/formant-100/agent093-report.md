# Agent093 native rate/block/resource observations

All four tested candidate binaries passed the bounded 48 kHz functional checks. This is not a fidelity, listening, serialized-state, real-time, or MPC performance qualification.

At 48 kHz, blocks 32/128/512 returned sample-equal float32 arrays for every tested setting. Every candidate neutral impulse reported 2,417 samples and peaked at frame 2,419 for all three blocks. Original reported and peaked at 2,048. All fresh-instance repeats were sample-equal and all outputs finite.

Settings (all controls explicit): Output=0 dB, Pitch=0, Link=0 throughout; six combinations: neutral (Formant=0, Mode=0, Drive=0, Mix=100, Bypass=0), Formant=-12, Formant=+12, Robot/Drive=100/Mix=50 (Mode=2), dry (Mix=0), bypass (Bypass=1). Variants inherit remaining neutral values. Program=0; controls checked against normalized readback. No automation, pitch shifts, state save/restore or long-run stress was exercised.

At 44.1 and 96 kHz, the same six settings were tested at block 128 only. They produced finite audio with valid control readback and identical fresh-instance repeats. Candidate neutral impulse reported 2,417 and peaked at 2,419 samples at both rates; original reported/peaked at 2,048. These fixed sample counts are exploratory observations, not evidence of rate-correct physical behavior or fidelity. Both rates remain outside the qualified domain. No coefficients or time constants were rescaled.

Timing: Apple M2 Pro (12 cores, 32 GB), macOS 26.7.3 build 25G342, Python 3.13. Per binary/setting: one discarded warm render, then three sequential renders of one second of audio at 48 kHz/block128. Fresh instances each time. The CPU clock covers the complete existing adapter call, including loading, parameter setup, buffer copies, DSP, snapshots, provenance/hashing and unloading. Shared desktop/concurrent activity, no affinity/frequency control; no native process callback isolation or real-time deadline measurement.

| Binary | neutral CPU ratio | Formant +12 CPU ratio | Robot/Drive/Mix CPU ratio |
| --- | ---: | ---: | ---: |
| original | 1.000 | 1.000 | 1.000 |
| B082-v2 | 1.217 | 1.383 | 1.354 |
| B084 | 1.202 | 1.423 | 1.295 |
| B086 | 1.273 | 1.963 | 1.301 |
| B088 | 1.216 | 1.359 | 1.241 |

Ratios are median process CPU seconds relative to original under each identical setting. Candidate medians ranged 0.0347–0.0599 CPU seconds per one-second render, versus original 0.0280–0.0312. B086 Formant +12 repeats were 0.0466/0.0639/0.0599 seconds; treat the elevated ratio as an unresolved performance observation, not a stable ranking or failure. No quantitative resource budget was supplied, so no resource pass is assigned.

Inputs: native-rate deterministic stereo two-tone, 0.25 seconds, no preroll/tail/normalization/latency compensation; one-second timing input repeats this signal four times. Impulse is identical stereo unit impulse at sample zero with 8,192 total frames. Diagnostic scope is short and does not assess real speech or quality.

Evidence: `report.json` contains binary/input hashes, complete settings/readbacks/UI snapshots, all repetitions and timing rows, DSP Lab provenance, and consumer revision/dirty-tree caveat. Disposable audio used DSP Lab workspace policy; arrays remained in memory. Only this agent’s temporary directory was written; no new reference capture, binary/source edits, private validation or repository benchmark infrastructure.
