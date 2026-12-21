# P100 Link source semantics (agent064)

The frozen native source implements the intended settled Transpose law:
`P = 2^(Pitch/12)` and `F = 2^((Formant + Link*Pitch)/12)`.
`VoiceEngine.h:242–246` smooths Pitch first and then moves effective Formant toward
that linked sum. Reset initializes the same sum at line 326. Internal pitch and
formant bounds are ±36 and ±24 semitones, respectively.

`VoxShift.cpp:16–17` reads separately stored Pitch, Formant and Link controls;
`parameterChanged` at lines 51–57 handles Preset only. Native setters therefore
do not couple the stored Pitch/Formant values through Link.

The protocol order unlinks first, sets Mode/Pitch/Formant/Drive/Mix/Output/Bypass,
applies the requested Link state last, and reads all controls. The native host
checks every final value after the explicit sequence (`candidate_host.py:156–181`).
The reference adapter applies the mapped sequence and checks every final exposed
control (`run.py:66–108`), using 0.05 for numeric controls and exact boolean/enum
comparison. A final state mismatch prevents processing. This adapter source
alone does not prove that any particular capture represented its requested state;
agent059 owns the retained manifest readback and actual feature audit.

Frozen source is `/private/tmp/voxshift-p100-baseline-project/src/VoiceEngine.h`
and `VoxShift.cpp`; current source is under
`/private/tmp/voxshift-parameter-100/plugins/VoxShift/src/`. The frozen hashes
match the build manifest. Direct text comparison confirms that the current entry
is identical and the engine differs only by Robot MIDI 72→60 plus its comment.
Link code is unchanged. The frozen build remains the baseline source identity.

[Machine-readable provenance](agent064-link-semantics.json) records all inspected
own-source paths and SHA-256 identities using the pinned Python and DSP Lab
provenance helper. No plugin loads, audio renders, binary reads, vendor
implementation reads, private-manifest reads, or DSP/host source edits occurred.
This is a source-law audit, with no listening or sonic-equivalence verdict.
