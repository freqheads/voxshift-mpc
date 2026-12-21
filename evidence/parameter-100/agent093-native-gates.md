# Agent 093: retained native gates audit

Read-only evidence/source audit; no tests, builds, hosts, renders or PCM reads.
Used frozen Python `-B` for SHA-256 and JSON comparison only.

1. `agent011-production-functional.json` contains exactly 25 passing checks;
   its checks equal the original SDK `build/verification/report.json` checks.
   All 17 checked bindings match: build record, verification script, original
   report, C011 binary, plugin manifest, builder, model provenance, two source
   files, four framework headers and four final-suite/build logs. Both current
   production source files equal the C011 build snapshots. This verifies recorded
   identity, not independent reconstruction of compilation.
2. The 25 checks use SDK 16-bit WAV input/export and decoded integer samples.
   Their zero errors do not establish a floating-point null. Coverage: six checks
   at each of 44.1/48/96 kHz (neutral 2048-sample delay, up/down, Formant pitch
   preservation, Robot MIDI60, dry), then Quantize, Formant direction, 32/512-frame
   equivalence, stereo shift, Drive harmonics, Bypass and silence. These are
   functional gates, not reference fidelity, exhaustive automation or alias tests.
3. `verify_audio.py:132` explicitly renders Bypass On with Pitch +12 and Output
   -12; the retained aligned-dry maximum error is 0. Absence of this combination
   from the fresh 178-output matrix is therefore not absence from all P100
   measurements. Source behavior and this settled legacy check do not qualify
   arbitrary bypass transitions or malformed controls.
4. Final logs confirm main 168 = 163 pass + 5 skip and skin 10 = 9 pass + 1 skip.
   Their native integration libraries are distinct from the exact C011 matrix
   binary binding. Eight Chrome checks retain prior provenance (`agent081`);
   neither the final suites nor this audit reran them. Fresh 178-output runs and
   float32 captured-mode evidence (`agent043-corrected-mode-verification.json`)
   are separate evidence, not 25 additional float32 gates. The final catalog
   records 1,255 physical outputs; this audit does not verify that entire archive.
5. Initial unsupported `--output` was rejected before render; successful audio
   cases were not retried. Separately, final suite reproduction fixed a missing
   SDK host and frozen historical F100/F200/F300 anchors. These are preserved
   setup/test-source corrections, not evidence of concealed render retries.
   No ARM/MPC hardware, installation, listening or invalid-state qualification
   follows from these results.

SHA-256, in order: functional record; final test record; C011 binary:
```
7beb657786b444c7deccc8a39ab2d1591183f93344cd3c49a1cb918fd89d4504
ded22dd9584d1bb5b783f0d89ae39d1ed304f5d01a17df62e5437d75b4eeccc6
adfe5b1fc3c09027dde6115e9957209a8436a7ab6889d1c50e01e6965fb8b1ec
```
