# F500 agent002: independent Pitch/Formant TD-PSOLA

Implemented the approved experimental voiced TD-PSOLA path in
`comparison/formant500_models.py`. Transpose/Link-off uses separate persistent
analysis/synthesis clocks: Pitch controls synthesis spacing, Formant controls
within-grain source resampling, and the source cursor advances one sample per
output sample. The source-period/anchor snapshots do not change with Pitch.
Formant is `2^(semitones/12)`, including -12=0.5, 0=1 and +12=2. Quantize, Robot
and Link-on retain the previous STFT path. Production/framework/historical files
are unchanged; `git diff --name-only` is empty.

The 80 T005–T084 configurations vary two full-rate waveform observers, five
relative phase-velocity gains, four frequency time constants and two inactive
clock policies. They preserve phase history without absolute reanchoring. Exact
S003/B088 sources remain separate noneligible controls. No F500 reservation,
vendor implementation, installation or merge was accessed/performed.

The approved declaration preceded generation:
`agent002-proposal.md` SHA-256
`a083e09e67751295b7570ef03ccf60ba4735babde97b613866b5b99344155bad`.
It records the TD-PSOLA law, phase-history validity, confidence/fallback,
1024-synthesis/512-analysis capacities, source bounds, explicit support-hole
corner and inherited zero-extension acquisition behavior.

## Current frozen model interface

- Generator: `comparison/formant500_models.py`, SHA-256
  `e16e288ce70a69e879d49c604b9deaa826f605529d22465a47396fb6edfe1ceb`.
- Current manifest: `/private/tmp/voxshift-f500-models-v3/candidates.json`, SHA-256
  `5a60643cd553a380b33dfa714ea8036db8bcef98fee3543cabbacb11e6c69165`.
- Source/preflight freeze: `agent002-source-preflight-freeze-v3.json`, SHA-256
  `08633ccd14d672022eadb027b6873219bf1885644e0819ade0cfb007cc5b7659`.
- `load_candidate(path,id)` returns module/manifest/row;
  `validate_project(row,manifest)` independently validates the full declared
  source transformation, nonengine parent files and provenance.
- Usage and measured scope: `docs/FORMANT500_MODELS.md`.

## Actual native functional evidence

All work used `/private/tmp/voxshift-formant-env/bin/python` (Python 3.13), with
DSP Lab at `/private/tmp/voxshift-formant-env/lib/python3.13/site-packages/dsp_lab`:
`freqheads-dsp-lab` 1.2.0.dev0, full source pin
`ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634`.

The v2 own-input native audio campaign completed once with no audio failures or
retries: 82 SDK builds, 400 basic captures and 144 two-knob matrix captures across
16 observer/gap/gain/tau extremes. Every one of 240 neutral/dry/bypass arrays
equals S003 bytes. Maximum basic pitch error is 0.00000449 cent; maximum matrix
pitch error is 0.00029205 cent. All cross-Formant pitch spreads pass the declared
2-cent bound, and all 288 formant-envelope peaks pass their predeclared one-output-
harmonic-spacing plus 5% bound. Maximum output peak is 0.41463408 FS. Functional
fixtures, regions and thresholds were sealed before candidate audio.

Complete local report: `/private/tmp/voxshift-f500-native-preflight-v2/report.json`.
Retained complete scalar/hash summary: `agent002-native-audio-preflight.json`.
SDK/DSP Lab supplied build/transport/workspace mechanisms. No reference plugin
was invoked by this preflight. Successful generated arrays were disposable;
manifests, input/output array hashes and scalar results remain retained.

Agent085 independently reports 110/110 compiled native audit checks passing:
30 actual grain-ratio/source-read-slope cells at Pitch -12/0/+12 and Formant
-12/-6/0/+6/+12; 16 ordinary live Pitch-only captures; 16 byte-exact shared-P1
gap comparisons; 48 state/phase-stencil/ring transitions at 8/48/192 kHz. This
uses observational SDK-built copies, not a Python mirror of the source law.
Its retained report separately binds the identical v3 sources. The explicit
1-second automation-settle fixture coverage is being confirmed with agent085.

The five focused model tests pass, including coordinated nonengine-source plus
provenance tampering. The complete F500 integration selection passed 32 tests
before the added fifth model test; the added focused test passes afterward.

## Preserved corrections and limits

Before any candidate audio, independent review found that v1 retained a prior
validated phase snapshot without revalidating that timestamp's retained stencil
at innovation time. V2 stores the timestamp and checks both stencils. V1 projects,
the exact generator snapshot and 64 completed SDK builds remain preserved; its
build-only process was deliberately stopped, with zero v1 audio renders.

After the successful v2 native campaign, a provenance-only hardening added an
independent exact-parent check for every nonengine source file and protocol/
parent metadata. The coordinated-tamper red test and v2 generator are retained.
Every complete `src` tree and `plugin.json` is byte-identical between all 82 v2
and v3 projects, as independently checkable in
`agent002-provenance-v3-source-equivalence.json`. No successful native audio was
rerendered for this metadata correction. The DSP law and thresholds did not change.

These are functional and provenance results, not reference-fidelity, listening,
invalid-control safety, natural-stereo or hardware acceptance. The declared
F>2P support holes, acquisition zero extension, inherited silence/startup and
unsupported-mode/rate limitations remain visible. Agent004/root own controls,
the final development freeze and the 210-case/132-primary evaluation. Agent002
has performed no primary development renders or reserved validation.
