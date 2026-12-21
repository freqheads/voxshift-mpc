# C043 Mode behavior: measured correction and limits

C043 corrects the production Robot target from MIDI72 to MIDI60, followed by
the existing Pitch offset. That is the only DSP source change. The original
baseline, P100 v2 protocol, thresholds, ABI, control indices, serialized state,
presets, Transpose and Quantize source are preserved. The isolated build report
is `agent043-build.json`; no installed plugin was replaced.

The verified baseline's reference Robot families are approximately 261 Hz at
Pitch0 and 392 Hz at Pitch+7. The original source instead targeted 523/784 Hz.
Broad spectral spacing and retained YIN alternatives support this octave
mismatch; an isolated first YIN minimum is insufficient. For example, original
native Robot+7 CSTEP plateau2 first YIN is 1569.6 Hz but also retains a 783.9 Hz
alternative and prominent 785/1570/2350/3135 Hz spectral partials. The strict
policy still leaves that baseline fundamental unresolved. No expected note is
substituted into an unresolved result.

The corrected actual native captures show these stationary CSTEP results:

| Mode | Pitch | Declared output MIDI notes | Strict resolved windows | Largest resolved error to declared note |
| --- | ---: | --- | ---: | ---: |
| Transpose | 0 | 56.65,57.35,57.45,57.55,60.2,64.65 | 6/6 | 0.081 cent |
| Transpose | +7 | 63.65,64.35,64.45,64.55,67.2,71.65 | 6/6 | 0.071 cent |
| Quantize | 0 | 57,57,57,58,60,65 | 6/6 | 0.760 cent |
| Quantize | +7 | 64,64,64,65,67,72 | 5/6 | 0.777 cent |
| Robot | 0 | 60 throughout | 3/6 | 0.508 cent |
| Robot | +7 | 67 throughout | 5/6 | 0.760 cent |

Corrected H125 Robot independently resolves 261.6146 Hz at Pitch0 and
391.9963 Hz at +7. Corrected CSTEP Robot resolves 261.5489–261.6318 Hz at
Pitch0 and 391.8235–392.0094 Hz at +7. Where both corrected native and baseline
reference fundamentals resolve, Robot CSTEP differs by at most 2.488 cents.
H125 Robot differs from the reference by +2.586/-2.913 cents respectively.

Retained unresolved CSTEP rows are Quantize+7 plateau1 (missing fundamental),
Robot0 plateaus2/3/5 (missing fundamental), and Robot+7 plateau3 (multiple
primitive candidates, approximately 391.98 and 30.15 Hz). Plateau indices are
zero based. H125 Transpose+7 also retains multiple primitive candidates.
These are limits of the actual retained stationary evidence under the unchanged
strict family policy; they are not silently marked as passed. Native Mode
coverage is 36 resolved fundamentals among 42 diagnostic windows.

All 28 captured non-Robot sentinel WAV pairs were read and compared directly:
4,608,000 stereo frames are sample-for-sample identical to the original native
baseline, maximum absolute difference 0.0. Fixed neutral offsets also match.
The comparison uses complete raw arrays at identical indices, with no fitting,
normalization or exclusions. This includes unchanged Transpose/Quantize output.

Three actual-audio functional tests pass. They independently recompute YIN,
spectral peaks and strict harmonic families from the captured PCM in the
predeclared first CSTEP steady plateau, covering all six Mode/Pitch contexts and
Robot's seven-semitone Pitch response. They use the original 20-cent stationary
screening budget. Three semantic/unresolved-preservation tests also pass.
The full-window evidence above is retained separately from this bounded test.

Evidence: `agent043-baseline-modes.json` (84 baseline windows),
`agent043-corrected-mode-verification.json` (42 corrected windows and aggregate
sentinel checks), `agent043-native-tests.log`, and the prospective
`agent043-robot-target-amendment.md`. Reproduction is documented in
`docs/PARAMETER100_MODES_API.md`. Measurements use existing authorized captures
only; these analysis/test commands render no new audio.

The correction establishes the intended stationary Robot note in resolved
captures and preserves the other modes' samples. It does not establish complete
tracking/transient behavior, listening acceptance or sonic identity. No further
DSP change is recommended from unresolved period alternatives alone.
