# Agent088 native dirty-state reset replay

**PASS: 40/40 declared captures.** The native dirty-state reset gate found no
blocking defect. All 24 reset/replay outputs equal their eight fresh baselines
byte-for-byte on both channels, including startup, the gap and the tail. Eight
deliberately unreset negative controls differ on both channels, confirming that
the dirty prefix and opposite knob settings create observable persistent state.
This is own-native functional evidence, with no Little AlterBoy, fidelity,
listening, hardware or release claim.

| Method | Captures | Result |
|---|---:|---|
| Fresh baseline | 8 | Finite, stereo float32, 144000 frames |
| Dirty + mains-off/on | 8 | Both channels byte-exact to fresh |
| Dirty + active exact state load | 8 | Both channels byte-exact to fresh |
| Dirty + active 48→44.1→48 kHz prepare | 8 | Both channels byte-exact to fresh |
| Dirty + no reset | 8 | Both channels differ from fresh, as required |

The matrix is T005/T084 × Pitch{-12,+12} × Formant{-12,+12}. Link is off,
Mode Transpose, Drive0, Mix100, Output0 and Bypass off. Every replay is at
48 kHz/block128; the rate-change method additionally processes 128 silent
frames at 44.1 kHz on the dirty instance before returning to 48 kHz. The replay
contains distinct left/right harmonic signals, a 250 ms preroll, a 257 ms gap
and 500 ms tail. There is no fitted delay, phase, gain, normalization or trimming.

The unreset controls changed between 143881 and 144000 of 144000 samples per
channel. Their per-channel maximum absolute differences from fresh span
0.1551119015–0.3373460025. No reset comparison uses an approximate threshold:
all reset captures also have identical complete raw float32 array SHA-256 hashes
to fresh after independent WAV readback. The live reproducer initially applies
`np.array_equal`, which by itself does not distinguish signed zeros. The separate
`agent088-byte-hash-readback.json` checks all 40 retained raw-array digest pairs;
all 32 baseline/reset digests match and all eight unreset digests differ. Thus
the byte-identity claim also covers zero sign representations. This scalar
supplement changes no capture/result and rerenders no audio.

Source review confirms the practical normal-host semantics:

- `Plugin::internalSuspend()` is empty; suspension alone does not reset DSP.
- Every `internalResume()` calls `reset()`, preparing first when needed.
- State load marks a reset pending; the next `internalProcess()` performs it.
- Setting sample rate clears `prepared_`; the next process prepares/resets.
- VoxShift's reset clears the inherited audio/synthesis rings and trackers,
  then `resetF500()` clears analysis epochs, phase histories/clocks, observer
  state, seed and retained-event state. It initializes knob smoothing from
  the current physical controls.

The focused native test reuses the existing `candidate_host.render` implementation
through an exact, recorded source transformation. A test-only hook processes a
dirty prefix before the ordinary output loop on the same native instance. The
host callback has a mutable rate cell for the explicit rate-change test. Plugin
source and binaries are unchanged. DSP Lab supplies subprocess float32 transport,
finite stereo readback, hashing, reports and owned audio workspace cleanup.

The exact v2 compiled binaries are used only after full source-tree agreement
with frozen v3 is checked; v3 model validation and binary hashes are rechecked
after all captures. All original eight controls are read back after the reset
action. Forty retained host manifests were independently rehashed/read back
after completion. There was one successful run, no timeout, retry, failed row,
private reservation access or vendor inspection. Agent085's two unused counters
are not used in this test or interpreted as accepted-stencil safety evidence.

Reproduce from this research checkout with the pinned DSP Lab interpreter:

```sh
/private/tmp/voxshift-formant-env/bin/python \
  evidence/formant-500/agent088-reset-reproducer.py \
  --output /absolute/new/agent088-reset-run
```

The output directory must be new. The private `--worker CONFIG` mode implements
only this experiment's explicit own-plugin ABI schedule and is invoked through
DSP Lab's existing float32 transport. Configs/host manifests and the scalar
report remain local; successful audio is disposed only after exact comparisons
and independent finite WAV readback. Disposed audio is unavailable for later
rehash/listening; retained hashes identify the now-disposed captures. On error,
the complete owned audio workspace is retained under `failed-audio-workspace`.

- Scalar report: `agent088-reset-report.json`, SHA-256
  `3a2691acba8689439ee721c180c6c7e2e2cac43b65cd90f6b26adbb4d0f23d4c`.
- Predeclaration: `agent088-reset-declaration.md`, SHA-256
  `9f8751e9e14613cddda78aac20b8a8598518d15179d75dc46cf29d782267c58a`.
- Reproducer: `agent088-reset-reproducer.py`, SHA-256
  `22ff8235a0d84504da83ed7f594ed24e8bcf28da6a146790294a1bb902ec1b35`.
- Independent raw-byte digest supplement: `agent088-byte-hash-readback.json`,
  SHA-256 `67aec211e5e1242d618c9412370c6b494cf810ccd76e8c649f5560f34d5dbbdd`.

Local full report/configs/manifests:
`/private/tmp/voxshift-f500-agent088-reset-v1/`. The retained JSON embeds every
host manifest and its digest, settings, source/binary identities, per-channel
comparison and output digest. This reset scope does not replace separate
rate/resource, automation-continuity, invalid-control, reference-fidelity or
fresh-validation gates.
