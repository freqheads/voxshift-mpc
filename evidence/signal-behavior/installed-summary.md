# Actual installed VoxShift signal measurements

The installed plugin shows the expected isolated Pitch behavior and near-target isolated Formant envelope movement on these synthetic probes. This is a functional signal measurement, without any Little Altar Boy comparison or requirement for bit-exact sound. Combined-setting descriptor ambiguity and output-level findings remain visible.

The actual VoxShift 0.2.0 macOS-arm64 VST2 matches the installation receipt and differs from the uninstalled F500 TD-PSOLA research binaries. The once-only campaign completed 76 captures: 75 two-knob rows and one neutral impulse. All 80 input/output WAVs remain local, with immediate byte-exact rereads and final finite/stereo rereads. All eight controls, program 0, 48 kHz/block 128, fresh instances and uncompensated timing were verified. No plugin was installed or changed.

With Pitch 0, all 15 selected fundamental estimates remain within 0.094 cents of the input. The 125 Hz envelope fits at Formant -12/-6/0/+6/+12 are -11.98/-5.90/0/+6.09/+11.98 semitones; the 250 Hz fits are -11.83/-5.68/0/+6.12/+11.78. The 125 Hz/+12 confidence flag is false because the near-optimal width is 1.14 semitones; its fitted displacement is retained rather than called a signal failure. With Formant 0, all 15 selected pitch estimates follow the requested ratio within 0.365 cents.

Neutral reported latency and independently measured impulse peak delay both equal 2048 samples per channel. All 75 static outputs retain 204000 frames/4.25 seconds. Maximum raw peak is 1.579824, with 4472 samples at or above unit full scale across both channels, in three isolated-Formant settings. These floating exceedances are not proof of hard clipping. Maximum absolute full-record DC is 2.183e-6. Original levels are retained.

The inherited first-minimum YIN flag passes 74/75 rows. Input 250/Pitch +12/Formant -12 selects 1501.955 Hz against a 500 Hz target, while retaining a 500.026 Hz alternative with confidence 0.999784. Selection alone does not establish a physical pitch error. The inherited envelope flag passes 19/50 rows; failed confidence/fit flags remain descriptors requiring calibrated interpretation, not a blanket working verdict. Full curves and every alternative remain local.

## Formant knob in isolation — Pitch 0

| Input F0, Hz | Pitch, st | Formant, st | Expected F0, Hz | Selected F0, Hz | Error, cents | Envelope shift, st | Envelope confidence |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 125 | +0 | -12 | 125.000 | 125.000 | +0.0059 | -11.98 | True |
| 125 | +0 | -6 | 125.000 | 125.000 | +0.0058 | -5.90 | True |
| 125 | +0 | +0 | 125.000 | 125.000 | +0.0058 | +0.00 | True |
| 125 | +0 | +6 | 125.000 | 125.000 | +0.0057 | +6.09 | True |
| 125 | +0 | +12 | 125.000 | 125.000 | +0.0056 | +11.98 | False |
| 250 | +0 | -12 | 250.000 | 250.003 | +0.0234 | -11.83 | True |
| 250 | +0 | -6 | 250.000 | 250.003 | +0.0233 | -5.68 | True |
| 250 | +0 | +0 | 250.000 | 250.003 | +0.0231 | +0.00 | True |
| 250 | +0 | +6 | 250.000 | 250.003 | +0.0227 | +6.12 | True |
| 250 | +0 | +12 | 250.000 | 250.003 | +0.0223 | +11.78 | True |
| 500 | +0 | -12 | 500.000 | 500.027 | +0.0936 | not estimated | — |
| 500 | +0 | -6 | 500.000 | 500.027 | +0.0936 | not estimated | — |
| 500 | +0 | +0 | 500.000 | 500.027 | +0.0925 | not estimated | — |
| 500 | +0 | +6 | 500.000 | 500.026 | +0.0916 | not estimated | — |
| 500 | +0 | +12 | 500.000 | 500.026 | +0.0888 | not estimated | — |

## Pitch knob in isolation — Formant 0

| Input F0, Hz | Pitch, st | Formant, st | Expected F0, Hz | Selected F0, Hz | Error, cents | Envelope shift, st | Envelope confidence |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 125 | -12 | +0 | 62.500 | 62.500 | +0.0015 | +0.02 | False |
| 125 | -6 | +0 | 88.388 | 88.389 | +0.0059 | +0.00 | False |
| 125 | +0 | +0 | 125.000 | 125.000 | +0.0058 | +0.00 | True |
| 125 | +6 | +0 | 176.777 | 176.776 | -0.0026 | -0.67 | False |
| 125 | +12 | +0 | 250.000 | 250.003 | +0.0234 | -0.04 | True |
| 250 | -12 | +0 | 125.000 | 125.000 | +0.0058 | +0.28 | False |
| 250 | -6 | +0 | 176.777 | 176.777 | -0.0016 | +11.74 | False |
| 250 | +0 | +0 | 250.000 | 250.003 | +0.0231 | +0.00 | True |
| 250 | +6 | +0 | 353.553 | 353.550 | -0.0151 | -0.98 | False |
| 250 | +12 | +0 | 500.000 | 500.026 | +0.0916 | -0.16 | True |
| 500 | -12 | +0 | 250.000 | 250.003 | +0.0233 | not estimated | — |
| 500 | -6 | +0 | 353.553 | 353.553 | -0.0033 | not estimated | — |
| 500 | +0 | +0 | 500.000 | 500.027 | +0.0925 | not estimated | — |
| 500 | +6 | +0 | 707.107 | 707.142 | +0.0871 | not estimated | — |
| 500 | +12 | +0 | 1000.000 | 1000.210 | +0.3643 | not estimated | — |

The [public scalar JSON](installed-summary.json) retains all 75 rows, every inherited flag, candidate period/frequency, peak/RMS/DC, full-scale sample counts and duration/latency observations. Complete harmonic arrays, YIN/envelope curves, WAVs/configs/manifests and failure-ready artifacts remain in `/private/tmp/voxshift-installed-signal-001`. No audio, private source recording or vendor binary enters Git.

## Adapter API and reproduction

`installed_capture.py plan --plan NEW_PLAN --output NEW_CAPTURE_ROOT` records the installed bundle/binary, installation receipt, exact V3 runtime, input samples and adapter/host/measurement identities without hosting. Destinations must be fresh absolute paths. The plan binds the complete 75-row public native75 profile plus impulse and explicit control expectations.

`installed_capture.py execute --plan PLAN --plan-sha SHA --authorization ROOT_AUTHORIZATION` requires the exact reviewed authorization and unmodified packaged V3 interpreter. It delegates normal VST2 rendering to the existing candidate host through DSP Lab, validates every readback, and applies unmodified `native75.measure_audio`. Existing paths raise `FileExistsError`; identity, length, finite-data or manifest mismatches raise `ValueError`; native/subprocess failures stop without retry. All existing partial files remain owned by the capture root; inaccessible native-crash buffers cannot be claimed retained.

`summarize_installed.py` consumes only this bound completed local report and creates new scalar summaries without hosting or audio reads. DSP Lab owns transport/audio/provenance/measurement mechanisms; these adapters own VoxShift controls, profiles and interpretation. Reproduction is a newly declared campaign with new paths, never a replay or overwrite of this one.

The inherited numerical gates are preserved for comparison and do not define a universal functional requirement. No complete envelope-preservation, automation, natural-vocal, listening, resource-budget, hardware or release verdict follows from these stationary probes. Public changes remain staged, without commit, push, merge or installation.
