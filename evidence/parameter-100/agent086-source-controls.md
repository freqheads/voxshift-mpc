# P100 source and control audit

Current `VoiceEngine.h` is exactly the base header plus two declared executable changes and their comments: the 65 Hz tracker search uses ceil+1, and Robot targets MIDI 60 before the existing Pitch offset. `VoxShift.cpp` is byte-identical to the base. IDs, order, ranges, programs, state, and the other control equations remain unchanged.

The C011 compiled source matches the current header/entry byte-for-byte. Its binary, manifest, all source and framework records hash-verify. The existing functional report binds the same build and records all 25 checks passed; this audit did not repeat audio or tests.

The factory program/choice name **Robot C5** is deliberately retained for compatibility at index 5, as already documented by agent080. Its values use Output=-3 dB and Pitch=0; the actual current Robot anchor is therefore MIDI 60 (C4). The compatibility name is not the actual target-note specification. This audit edits no production source.

The tracker endpoint fix is not a complete experimental-grain qualification. Unresolved mode-family rows, reference spectral/level gaps, native CPU/rates/automation, listening and MPC touch behavior remain separate acceptance questions.
