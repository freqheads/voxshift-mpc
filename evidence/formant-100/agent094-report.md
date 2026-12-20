# Agent 094: bounded native level, onset and silence-tail audit

117 fresh-instance renders: default, B086 and B088 × Formant −12/0/+12 × (zero input plus two onset shapes at six levels). 48,000 Hz, block 128; program 0, Pitch 0, Link 0, Mode 0, Drive 0, Mix 100%, Output 0 dB, Bypass 0. All explicit controls read back through the existing candidate_host adapter. No source edits, builds, new vendor captures or fresh validation access.

The deterministic stereo cosine harmonic series uses fundamentals 137/149 Hz, harmonics 1–18 weighted 1/h, one explicit shared peak normalization, then level multipliers −90/−60/−30/−12/0/+6 dB. Hard on/off and 10 ms linear endpoint fades are separate cases. Each input has 0.25 s leading silence,1 s active,2 s tail. Each render starts a fresh instance using the documented double-open lifecycle. No output normalization, gain fit, delay fit or latency compensation. DSP Lab audio_workspace/provenance were reused; audio remains in memory and only scalar evidence is retained.

All 117 outputs were finite and all binary hashes remained unchanged. Floating samples beyond±1 are full-scale overs, not evidence of actual hard clipping. +6 dB inputs intentionally exceed±1. The 0 dB input peaks at 1. No fidelity, listening, universal safety, or promotion conclusion is made.

| Binary | Peak at 0 dB input | >1 samples at 0 dB | Peak at+6 dB input | >1 samples at+6 dB | Zero-input peak | Maximum final 250 ms RMS |
|---|---:|---:|---:|---:|---:|---:|
| default | 1.81454587 | 7053 | 3.62049866 | 22353 | 0 | 0 |
| B086 | 2.10897136 | 2672 | 5.38929892 | 15391 | 0.00615476025 | 2.19174626 e-06 |
| B088 | 1.87770581 | 2319 | 4.39042902 | 22731 | 0.00615476025 | 2.19174628 e-06 |

All−90/−60/−30/−12 dB cases stayed below±1. Default silence was exactly zero. B086/B088 zero-input startup peak was 0.00615476025; its final 250 ms had peak 1.778409 e−6 and RMS 1.778385 e−6. Their signal-case final 250 ms peaks remained≤2.585935 e−6 after the two-second tail. The final-window scalar residual is recorded; a finite tail window does not establish eventual exact silence.

Scaling uses the exact known input multiplier relative to−30 dB, with both raw output and separate matched zero-input-baseline subtraction retained. This subtraction is an exploratory decomposition, not normalization or proof of linearity. Relative prediction error is RMS(y_level−scale*y_−30)/RMS(scale*y_−30), with baseline subtraction applied to both terms in the separately labeled view.

| Binary | Max corrected error at−90 dB | at−60 dB | at−12 dB | at 0 dB | at+6 dB |
|---|---:|---:|---:|---:|---:|
| default | 0.0843207 | 0.0001357547 | 3.838611 e-06 | 4.440501 e-06 | 5.414884 e-06 |
| B086 | 0.5980502 | 0.005677066 | 0.0407046 | 0.1795243 | 0.3640328 |
| B088 | 0.6213776 | 0.005001236 | 0.03584923 | 0.1580741 | 0.3205273 |

The B startup floor dominates the raw low-level RMS: at−90 dB, raw RMS/predicted RMS ranges 314.49–436.34 for B086 and 314.49–430.30 for B088. Baseline subtraction substantially changes that interpretation, but−90 dB remains floor-sensitive. Across−12/0/+6 dB, the Bs show level-dependent deviations from the prescribed linear scaling prediction in this stimulus. Default follows that prediction closely above−90 dB. These numeric measurements do not identify an internal mechanism or perceptual effect.

For 0 dB inputs, the largest onset-window adjacent step across Formant settings was 1.90548(default),1.40215(B086),1.28073(B088) with the hard onset, versus 0.150410/0.217684/0.197448 with the 10 ms fade. The hard input itself begins with a unit step. These are signal/event measurements, not click audibility thresholds. The window spans input onset through reported latency+100 ms. Onset threshold crossings are recorded using max(1 e−7,0.001×input peak) on zero-baseline-subtracted output, and are level/shape-sensitive; they must not be called universal latency measurements.

Reported latency was 2048 samples(default),2417(B086/B088). Results retain raw/pre-onset/tail windows, peak and RMS, adjacent steps, threshold frames, predicted-scaling errors, input/output hashes and every render manifest/readback.

Binary provenance:

- default: `eadb738914aed5615521c0cbed55b4fa37dde3699e3309a9470c5170f410d28e` — `/private/tmp/voxshift-formant-lab/.sdk-tools/formant-models/original.dylib`
- B086: `89cd56490798b8b990c652a067c21057d7008a18f53cf538f2493410ab637d9f` — `/private/tmp/voxshift-f100-candidates/B086/project/build/native/voxshift.dylib`
- B088: `62289ecd24cfd0305e1af509e57edbec700e2afb92cf2eb63187cc267f21e6bf` — `/private/tmp/voxshift-f100-candidates/B088/project/build/native/voxshift.dylib`

Adapter SHA256: `b639e40de64795f88c7ec93b3432dccd1492bf74d3890ea85263aebb91b83829`.
Script SHA256: `51df6f5fef4fb7d8a9cf2d279b9c010a49d604453da8d2d3df48874baf3cc576`.
DSP Lab provenance including installed pin/tool versions is retained in results.json. Existing adapter and stimulus recipe are the scope of this experiment; no protected vendor implementation was inspected.
