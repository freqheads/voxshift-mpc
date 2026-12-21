# F400 agent 092: native transitions, reset and history

Predeclared functional objective, before original/B088 preflight or finalist
execution: observe actual VoxShift instances at 48,000 Hz / 128 frames.
The protocol and production processor are not changed. No vendor process,
reference audio, private F400 manifest, reserved inputs or tuning is involved.

All eight physical controls are explicit: Output 0 dB, Pitch 0, Link off,
Transpose, Drive 0%, Mix 100%, bypass off; only Formant varies. Native ABI,
lifecycle, process and chunk operations reuse the existing plugin-owned
`mpc-skin/tests/test_concept_ui.py` helpers. DSP Lab supplies child-process
float32 transport, signals, RMS/dB, workspaces, provenance and JSON. Audio stays
in memory. No gain, phase, polarity, delay fitting, compensation, normalization,
discarded warmup, silent trimming, replaced failures or unrecorded retries.

Finite outputs, deterministic byte-exact named fresh replays, binary/helper/
source identity stability, explicit control readback within 1e-6 normalized,
and valid state control/program/chunk restoration are functional expectations.
Mains-off/on and chunk-restore output equality against fresh reset paths are
predeclared reset expectations, based on the readable own SDK's reset calls.
Every mismatch/failure remains visible and fails its applicable expectation.
An expected replay is a named second acquisition, never a failure replacement.
No numeric sound-quality, jump, onset, release, tail or re-acquisition acceptance
threshold is asserted. Levels and jumps are descriptive; silence is not forced
to zero and observed startup behavior is retained.

1. **Live formant changes:** one uninterrupted instance receives
   `0,-12,+12,0,-3,+3,0,+12,-12,0,+3,-3,0` at 16,384-frame boundaries.
   Deterministic stereo input sums eight harmonics at 181 Hz (left) and
   233 Hz (right), each harmonic having amplitude 0.12/k and 0.10/k,
   respectively. Timestamps start at zero; no envelope or phase fitting.
   Capture a second named fresh replay of the complete recipe.
2. **Silence and re-acquisition:** each of -12,-3,0,+3,+12 receives four
   identical 24,576-frame active bursts, separated by 6,144-, 49,152- and
   196,608-frame silence gaps, then 49,152 trailing silent frames. Each burst
   restarts the same deterministic waveform. Capture a named fresh replay.
3. **Mains-off/on:** at each of the five formants, compare a fresh controlled
   and mains-reset instance with an instance that first processes 49,152
   active frames, then mains off/on, then the same 49,152-frame active probe
   and 49,152-frame silent tail. No state restoration or parameter change is
   inserted in the aged path's reset. Capture an explicit aged-path replay.
4. **Edited preset state:** select program 3, explicitly set isolated-formant
   controls at -3, reset, process 49,152 active frames, and save its chunk.
   The saved chunk contains controls, preset metadata and meter values, not
   an audio-history continuation. In that same instance, change to program 5,
   set all isolated controls at +12, process another 49,152 active frames,
   then restore the saved chunk. Check immediate control/program/all-parameter
   and chunk byte restoration before processing. Compare the ensuing fixed
   active probe/tail against (a) a fresh instance loaded with that exact
   chunk and (b) fresh explicit program-3 controls followed by mains off/on.
   Also retain the ordinary continuation after the saved prefix with no
   restore, as a descriptive history contrast. Capture the complete state
   recipe twice in separate fresh workers for deterministic replay.

Report full-output stats, first nonzero frame, the first 2,048 frames,
startup regions of 4,096 frames, last 4,096 frames, boundary sample steps and
the maximum adjacent step in a +/-128-frame boundary neighborhood. Retain
silent-gap first/last 4,096-frame stats and 4,096-frame re-acquisition stats.
The reported plugin delay is recorded, with no output compensation. State
comparisons use explicit offset zero and no fitting.

Only the original and B088 known-source comparator binaries may be exercised
at preflight. Finalist execution remains pending until root supplies the exact
sealed identities on a resume of this same agent. Resume is not another agent.
All writes remain under `/private/tmp/voxshift-f400-agent092`.
