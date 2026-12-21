# Agent088 native dirty-state reset replay

Declared before this agent's first capture. This is an own-native functional
reset gate, not a Little AlterBoy fidelity or listening comparison. No F500
reserved material is read. DSP Lab owns subprocess float32 transport, finite
audio readback, hashing/reports and disposable audio; the existing VoxShift
candidate adapter owns its native ABI, controls and ordinary startup/cleanup.

Use unchanged, source-verified v2 native T005/T084 binaries, whose complete source
trees and plugin manifests equal the frozen v3 projects. Rate 48 kHz, block 128,
Transpose, Link off, Mix100, Drive0, Output0, Bypass off. Test all four combinations
of Pitch{-12,+12} and Formant{-12,+12}. Each has one fresh baseline plus three
distinct dirty-state resets and one deliberately unreset negative control:
40 new native captures, 32 reset/baseline captures and eight negative controls.

The replay input is three seconds, with stereo harmonic signals at distinct
250/375 Hz fundamentals, 250 ms leading silence, a 257 ms midstream silent gap,
and 500 ms trailing silence. Peak amplitudes are fixed in the reproducer; no
normalization, gain, alignment, fades or startup trimming. The dirty prefix is
1.75 s, with independent stereo 123/277 Hz then 611/83 Hz harmonic signals and a
257 ms gap. Dirty controls are the opposite Pitch/Formant extremes, followed by
restoration of the replay controls. All settings are explicit/read back.

For a focused adapter test, insert one own-plugin ABI hook after the existing
adapter's startProcess and before its ordinary output loop. The original host
function is otherwise retained byte-for-byte as Python source, with a mutable
announced-rate cell in its host callback for the explicit rate-change test; the
source transformation and original/new hashes are recorded. The hook processes the
dirty prefix on the same native instance and performs one declared action:

- Mains cycle: stopProcess, mains-off, restore controls, mains-on, startProcess.
- Active state load: save the initial target state, process dirty audio, load
  that exact chunk while active; the next process call performs the SDK's
  pending reset. Verify all original eight target controls after load.
- Active sample-rate change: restore controls, set 44.1 kHz, process 128 silent
  frames to trigger lazy prepare, then set 48 kHz. The ordinary replay's first
  process call triggers prepare/reset at 48 kHz.
- Negative control: restore controls and continue with no reset.

Mains-cycle, state-load and sample-rate-change outputs must be byte-identical
to that target's fresh output on BOTH channels, finite stereo float32, with the
same frame count. No-reset outputs must differ from the fresh output, showing
that the dirty prefix/automation changes observable state. The negative control
is a sensitivity check rather than a reset failure.

Capture once per declared row, no automatic retry. Preserve partial workspace
on error; successful audio is disposable only after independent DSP Lab WAV
readback and equality/hash verification. Keep configs, exact host manifests,
binary/source/provenance identities, per-channel differences, output hashes,
script and this declaration. Source review distinguishes suspend (no operation)
from resume (always reset), state load (pending reset), and sample-rate change
(prepare clears engine state). Do not infer post-guard stencil safety from
agent085's two unused diagnostic counters.
