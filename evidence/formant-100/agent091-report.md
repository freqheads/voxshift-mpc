# Agent091 stereo/routing audit

Completed 180 actual-binary renders: 4 binaries × 5 Formant settings × 9 stimuli. All outputs finite; no samples exceeded ±1. Every silent channel matched its separately captured zero-input baseline exactly (zero residual after subtraction). Identical stereo cancelled exactly in L−R for every tested setting.

The three B binaries emit a matched dual-mono zero-input startup signal with peak 0.0061547603. This is not counted as routing leakage. Antiphase L+R residuals below are after subtracting this baseline independently from both channels. Antiphase cancellation residual can reflect polarity asymmetry/nonlinearity; it does not establish cross-channel leakage.

Changing right input with left fixed changes left output at nonzero Formant settings for all four binaries, including original. Observed signal-dependent coupling therefore also exists in the supplied default binary. This matrix does not identify an internal mechanism or establish a vendor-reference requirement. No vendor captures were made. Formant zero had exactly zero observed left dependence on right in this matrix.

| Binary | Formant | Raw output peak | Silent-channel residual peak | Antiphase sum peak | Max left difference from varying right |
|---|---:|---:|---:|---:|---:|
| original | -12 | 0.328348696 | 0 | 1.12131238e-06 | 0.0276192613 |
| original | -3 | 0.322153687 | 0 | 4.94497363e-06 | 0.00636520982 |
| original | 0 | 0.339539319 | 0 | 0 | 0 |
| original | 3 | 0.330963582 | 0 | 5.09782694e-06 | 0.00791579485 |
| original | 12 | 0.319470853 | 0 | 4.39258292e-06 | 0.0316210091 |
| B082-v2 | -12 | 0.224921256 | 0 | 0.091246484 | 0.00278441608 |
| B082-v2 | -3 | 0.219169483 | 0 | 0.0714521808 | 0.000636950135 |
| B082-v2 | 0 | 0.21286872 | 0 | 0.0101268575 | 0 |
| B082-v2 | 3 | 0.220868692 | 0 | 0.124797605 | 0.000621326268 |
| B082-v2 | 12 | 0.239221752 | 0 | 0.238958872 | 0.00249356776 |
| B084 | -12 | 0.18047066 | 0 | 0.101083007 | 0.00564902695 |
| B084 | -3 | 0.19607918 | 0 | 0.0752905991 | 0.002806223 |
| B084 | 0 | 0.212868735 | 0 | 0.0101268724 | 0 |
| B084 | 3 | 0.242281973 | 0 | 0.117127893 | 0.00470893923 |
| B084 | 12 | 0.261291772 | 0 | 0.234824163 | 0.00489098625 |
| B086 | -12 | 0.224921256 | 0 | 0.0754440853 | 0.00278441608 |
| B086 | -3 | 0.219169483 | 0 | 0.0653603065 | 0.000636950135 |
| B086 | 0 | 0.21286872 | 0 | 0.0101268575 | 0 |
| B086 | 3 | 0.220868692 | 0 | 0.114575346 | 0.000621326268 |
| B086 | 12 | 0.238657221 | 0 | 0.241188682 | 0.00249356776 |

Exact settings: 48,000 Hz, block 128, program 0, Output 0 dB, Pitch 0, Formant −12/−3/0/+3/+12, Link 0, Mode 0, Drive 0, Mix 100%, Bypass 0. Each render uses a fresh instance through comparison.candidate_host.render with the documented double-open lifecycle; all controls read back. No latency compensation, gain fit, alignment, or normalization.

Each 96,000-frame input has 12,000 leading zero frames, 72,000 active frames, and 12,000 trailing zero frames. Active signals have 480-frame linear endpoint fades. Left tones: 233/701 Hz at amplitudes .16/.06. Right tones: 419/997 Hz at .16/.06. Noise standard deviation .075, deterministic seed 910091. Stimuli: zero, left-only, right-only, identical, antiphase, independent tones, independent noise, fixed-left/right-noise, fixed-left/half-right-tones. Left-dependence compares the five fixed-left variants against left-only. All metrics include startup and tail; all output hashes, per-render settings/readbacks, baseline-subtracted RMS/peaks, raw overs, and input hashes are in report.json.

Binary SHA-256:

- original: `eadb738914aed5615521c0cbed55b4fa37dde3699e3309a9470c5170f410d28e` (`/private/tmp/voxshift-formant-lab/.sdk-tools/formant-models/original.dylib`)
- B082-v2: `f6692171621bd934221478e20761916c5901d460cd1a56ff3c2eed9993e5d146` (`/private/tmp/voxshift-f100-candidates/B082-v2/project/build/native/voxshift.dylib`)
- B084: `22e7b58f9b7afac487e054910e48d43e2b48f3185b3469cc0521f28401861737` (`/private/tmp/voxshift-f100-candidates/B084/project/build/native/voxshift.dylib`)
- B086: `89cd56490798b8b990c652a067c21057d7008a18f53cf538f2493410ab637d9f` (`/private/tmp/voxshift-f100-candidates/B086/project/build/native/voxshift.dylib`)

Harness revision: `f48aca0c515091522730b85f4d06d6f3fd2d231d`; pinned DSP Lab revision: `ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634`. DSP Lab audio_workspace and provenance APIs were used. Only scalar reports and experiment script are retained. No identity, fidelity, promotion, or universal stereo-independence claim is made.
