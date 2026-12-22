# P100 Mode semantics and actual native verification

`comparison/parameter100_modes.py` attaches a separately declared A440 note
target to an independently measured pitch-family result. It neither measures
audio nor selects a fundamental by its intended target. DSP Lab supplies audio,
YIN and harmonic primitives through the unchanged P100 pitch-family adapter.

`intended_note(source_midi, mode, pitch, robot_note=60)` accepts finite MIDI
notes/semitone offsets and physical Mode index 0/1/2. Transpose adds Pitch to
the source note; Quantize rounds the source chromatically with C++ half-away-
from-zero semantics, then adds Pitch; Robot holds MIDI60, then adds Pitch.
Explicit `robot_note=72` describes only the frozen original native baseline.
Invalid/nonfinite values raise `ValueError`.

`interpret_mode_window(family, source_midi, mode, pitch, robot_note=60)` consumes
the matching unchanged `measure_pitch_family` record. It returns detached
JSON-compatible data with intended note, original YIN alternatives, broad
spectral peaks, every candidate grid's status/gcd/parity and primitive-family
roster. Observed MIDI and cents-to-target exist only when the independent family
is resolved. Missing/ambiguous fundamentals stay null. No input is modified.
The caller owns capture, control/window/provenance matching and retained audio.

Run the verified, existing-audio analysis with the pinned interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent043_analyze.py
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent043_verify_corrected.py
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent043_native_mode_test.py
```

These commands never host or render. They require the exact root-verified local
baseline/C043 capture reports, check retained file hashes, read actual float32
WAVs unchanged and use original fixed source-time windows plus neutral delays.
The native functional test independently recomputes descriptors from PCM in the
first CSTEP plateau at all six Mode/Pitch contexts against the original 20-cent
stationary screening budget. It is bounded verification, not complete tracking
or listening acceptance. The complete plateau analyses retain unresolved rows.

The corrected verification also compares every captured non-Robot sentinel
against baseline at identical raw sample indices without fitting. Public
evidence contains compact scalar descriptors and aggregate sentinel equality;
full harmonic projection diagnostics remain local, and no recording identities
or individual PCM hashes are exported.
