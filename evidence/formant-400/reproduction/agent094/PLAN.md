# F400 agent094 predeclared native levels, onsets, gaps, and tails

Prepared before final candidate binaries or outputs. This work is confined to
`/private/tmp/voxshift-f400-agent094`; production, comparison/framework scripts,
installed plugins, reserved material, and the licensed vendor plugin are untouched.

The question is whether actual native processors complete the declared synthetic
level/onset/burst/gap/reacquisition/tail cases with finite stereo samples and
repeat exactly from a fresh process and instance. These are functional checks.
Peak, clipping counts, envelope, startup, and tail length remain descriptive;
no perceptual, fidelity, audibility, or release threshold is invented.

The exact recipe and hashes are in `PREDECLARATION.json`. Rate is 48,000 Hz,
block is 128, and formants are -12, -3, 0, +3, +12 semitones. All original eight
controls are explicit: Pitch/Drive/Output zero, Mix 100%, Link/Bypass off, and
Transpose mode. Existing `comparison/candidate_host.py` owns native ctypes ABI,
control mapping/readback, double-open startup, program zero, and mains-on.
DSP Lab owns float32 subprocess transport, seeded noise, time/tone/fade/stereo
primitives, RMS/dB metrics, JSON and hashing/provenance.

Each processor gets ten source recipes at five formants, twice independently:
100 actual captures. Seven voiced-level sources use -90, -72, -54, -36, -18,
-6, -1 dB fixed multipliers on fixed weighted harmonics, with 256 ms leading
silence, 768 ms active audio, and 2.048 s trailing silence. No output/input is
scaled using measured peak/RMS. The voiced-gap and seeded noise-burst-gap sources
contain four identical bursts separated by 1,024, 12,288, and 49,152 silent frames,
then a 98,304-frame silent tail. Voiced fundamental is 173 Hz; ten harmonic
phase draws use seed 400094; noise uses seed 400095. Silence has the longest
source length and is rendered at every formant, twice.

Every input/output float32 stream is preserved locally, including repetitions.
No normalization, fitting, audio subtraction, latency compensation, warmup
discard, trimming, hidden retries, replacements, or exclusions occur. Raw
zero-input startup remains visible for original/B088 and finalists. Stimulus and
silence output are reported in identical clock windows with their individual
absolute peak/RMS values and scalar differences. A scalar difference is never
used to alter recorded audio or to determine a release verdict.

Descriptive reports include per-channel peak/RMS/DC, count above 1, count at the
PCM16 full-scale boundary, first/last exact nonzero sample, adjacent steps,
10 ms RMS/peak bins, onset/active/offset windows, and final-tail windows. Last
10 ms RMS bin above numeric -60/-90/-120 dBFS floors is recorded with right
censoring; these are measurement labels, not pass/fail thresholds. Host-reported
latency is retained; no inferred time alignment is applied.

Hard checks, fixed before rendering: complete planned captures; finite stereo
float32 output and unchanged frame count through DSP Lab transport; checked
physical controls through the existing adapter (normalized tolerance 1e-6);
byte and sample-array identity of every independent fresh repetition; and
unchanged prepared inputs/script/adapter/plan/manifests/binary/source identities.
Missing or failed captures fail the functional gate and remain reported.

Comparator-only preflight may use the known-source original and B088 binaries.
Exact final identities are supplied later by root. The final invocation must
use a new directory and manifest containing each processor's absolute binary
path, exact SHA-256 and optional exact source hashes. Prepare/checkpoint first;
resume the same agent094 only after root supplies the final exact binaries.
