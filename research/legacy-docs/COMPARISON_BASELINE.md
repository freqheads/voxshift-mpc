# Little AlterBoy baseline, 2026-12-20

VoxShift now builds an actual MPC installer with ARM32 and ARM64 shared
libraries, its seven built-in programs and a functional FreqHeads skin.
Native host checks (20), functional audio checks (25), and harness integration
tests (5) pass. Package validation verifies ELF architectures, exports, UID,
dependencies and skin layout. The ARM libraries require at most GLIBC 2.27.
No MPC hardware execution or installation has been performed.

The harness completed **110 paired captures** against the installed, licensed
Little AlterBoy VST3:

| Run | Pairs | Material / settings |
| --- | ---: | --- |
| 48 kHz, 128 frames | 70 | Five synthetic/shared probes × 14 settings |
| 48 kHz, 128 frames | 28 | Two local dry vocal excerpts × 14 settings |
| 44.1 kHz, 32 frames | 3 | Synthetic vowel: neutral, dry, Robot |
| 48 kHz, 512 frames | 3 | Same vowel and settings |
| 96 kHz, 128 frames | 3 | Same vowel and settings |
| 48 kHz, 128 frames, fresh repeat | 3 | Same vowel and settings |

For the neutral/dry/Robot vowel captures, both plugins' full float32 sample
outputs were byte-identical between the two 48 kHz block sizes and between the
fresh 128-frame runs. This qualifies those particular captures, not all controls
or host environments.

Neutral impulse peak delays were:

| Rate | Little AlterBoy | VoxShift |
| --- | ---: | ---: |
| 44.1 kHz | 2,226 samples | 2,048 samples |
| 48 kHz | 2,419 samples | 2,048 samples |
| 96 kHz | 4,812 samples | 2,048 samples |

Each run keeps raw metrics plus metrics using this one fixed relative delay.
The neutral impulse's peak can differ slightly from the reported delay and
from the dry/bypass path. No per-case time/gain/polarity fit is performed.

The vocal tests show substantial differences. Representative channelwise
log-spectrum RMS errors across the two excerpts were:

| Setting | Spectral magnitude error |
| --- | ---: |
| Neutral | 2.57–3.08 dB |
| Octave up | 12.01–12.13 dB |
| Octave down | 61.09–66.73 dB |
| Formant -3 | 2.70–3.26 dB |
| Formant +3 | 4.15–4.74 dB |

No clipping was detected in either plugin on those vocal cases. Fresh wet
Little AlterBoy captures on silence produced a repeatable, decaying startup DC
transient (neutral peak about -44.22 dBFS), while VoxShift stayed silent. Startup,
250 ms preroll and one-second tails remain included rather than being silently
trimmed. These details affect the metrics. This work establishes a baseline and
working measurement path; it does not tune VoxShift to match Little AlterBoy.

The two vocal inputs were the first four seconds of locally installed dry
Vocal Destiny phrases, decoded to float without gain normalization and explicitly
resampled from 44.1 to 48 kHz with `resample_poly(160, 147)`. Their provenance and
audio stay local under `measurements/vocal-inputs/`. No sample-pack audio or
commercial-plugin binary is included in the repository.

Scalar metrics, hashes, physical-control/readback records, calibration and repeat
checks are in [the evidence JSON](../../evidence/little-alterboy-baseline.json).
The installer hash and size are recorded there too. Original complete captures
and listening pages are local:

- `measurements/baseline-48000-128/index.html`
- `measurements/vocals-48000-128/index.html`

See [DSP Lab instructions](DSP_LAB.md) to reproduce or extend the matrix.
