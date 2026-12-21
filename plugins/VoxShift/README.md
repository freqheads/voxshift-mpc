# FreqHeads VoxShift 0.2.0

An experimental vocal pitch and formant effect for MPC standalone, inspired by
the documented controls of Soundtoys Little AlterBoy. This is an original DSP
implementation with its own identity and UI. Its sound has not been matched to
Little AlterBoy. The build produces a standalone installer with ARM32 and ARM64
binaries and a functional branded skin. MPC hardware testing remains outstanding.

![VoxShift 0.2.0 installed concept-art skin, rendered by the SDK](../../mpc-skin/previews/voxshift-0.2.0-installed-mpc.png)

The preview above is rendered from the installed skin files using actual Deep
House preset values. It is an SDK render rather than an in-app screenshot.

## What it does

Use it on a single clean vocal before reverb, delay or chorus. It changes melody
and vocal character independently, snaps singing to chromatic notes, holds a
robotic pitch, and adds asymmetric soft saturation. Dry/wet blending creates
octave doubles or harmony layers useful in house production.

| Control | Range | Behavior |
| --- | --- | --- |
| Output | -24 to +12 dB | Gain after the wet/dry blend. Start at 0 dB and reduce to leave headroom. |
| Pitch | -12 to +12 semitones | Continuous transpose; in Robot mode, offset from MIDI60 (middle C, 261.63 Hz). |
| Formant | -12 to +12 semitones | Moves the vocal spectral envelope independently of fundamental pitch: 0.5× at −12, 1× at zero and 2× at +12. |
| Link | Off/On | Adds the pitch setting to the formant shift, for sample-speed-like character. The Formant knob remains an additional offset; its displayed value does not move with Pitch. |
| Mode | Transpose / Quantize / Robot | Transpose follows the input; Quantize targets the nearest chromatic note plus Pitch; Robot targets MIDI60 plus Pitch. |
| Drive | 0–100% | Original asymmetric soft saturation with DC filtering. This is an approximation, not Soundtoys' Decapitator model. |
| Mix | 0–100% wet | Blends processed audio with a latency-aligned dry path. |
| Bypass | Off/On | Smoothly selects aligned dry audio, bypassing Output as well. Latency remains. |

The VOICE page recreates the concept panel using its original artwork and live
chrome knobs, violet/cyan arcs, numeric displays, Link/Bypass lights, three mode
buttons, output fader and stereo peak meters. The preset arrows step through all
seven programs, wrapping at each end. Press the preset name once for its menu.
The top Q-Link row controls Pitch, Formant, Drive and Mix; the next row controls
Output, Link, Mode and Bypass. Original audio parameter IDs and saved projects
remain compatible. Meters reflect the actual stereo output, with a 250 ms release.

Seven built-in programs: Neutral, Deep House, High Double, Dark Formant, Hard
Tune, Robot C5 and Linked Tape. The names describe starting points, not matched
commercial presets. Program changes reset the DSP and may interrupt audio briefly.

## CPU and latency

The engine uses a 2048-sample STFT with a 256-sample hop, spectral-envelope
compensation, phase locking and a decimated YIN pitch tracker. It processes two
audio channels separately with one shared tracker from their mono sum.

All modes have 2048 samples of reported latency: 46.44 ms at 44.1 kHz, 42.67 ms
at 48 kHz, and 21.33 ms at 96 kHz. The internal dry path has the same delay.
Confirm host delay compensation on the actual MPC before using parallel buses.
This latency can be noticeable while singing live.

FFT size and hop remain fixed, so changing Pitch, Formant, Mode or Drive does
not select a higher CPU quality tier. There is no oversampling setting. Drive
uses a cheap non-oversampled nonlinearity and can alias at strong settings.
Initial native host-simulator timing was about 4% of the test computer's core;
that is not an MPC CPU estimate. ARM performance and headroom remain unmeasured.

There are no allocations, locks, file operations or logging in the audio callback.
Prepare/reset allocate no dynamic DSP memory; all DSP buffers are fixed arrays.

## Current limits and fidelity status

- The native plugin passes functional tests, and both ARM targets compile and
  pass package validation. Actual MPC hardware behavior remains untested.
- Automated comparisons now capture the installed Little AlterBoy VST3 and the
  actual VoxShift native library. They show substantial differences, not parity.
  No real MPC test has been performed.
  Phase behavior, transients, formant accuracy, distortion and overall tone will differ.
- Monophonic vocals are the intended input. Chords, reverb tails, breathy singing,
  noisy sources or opposite-phase stereo can confuse the shared pitch tracker.
- Tracker target range is approximately 65–1000 Hz; very low notes take longer to
  settle. Unvoiced frames fall back to the requested transpose rather than forcing
  noisy consonants to a detected pitch. This behavior is not reference-matched.
- Quantize is chromatic, with no scale/key selector. Robot zero is MIDI note60
  (middle C, using A4 = MIDI69). Licensed reference measurements establish this
  target and the Quantize order: round the detected note, then add Pitch.
  The historical factory preset name “Robot C5” is retained.
- Link adds the pitch knob's offset to Formant; automatic Quantize/Robot correction
  is not also added. This interaction needs comparison with the reference.
- MPC insert effects receive no MIDI, so MIDI melody control is not implemented.
- There is no limiter. Use Output to maintain headroom, particularly when blending
  signals. Extreme input is bounded for DSP stability; ordinary audio is unaffected.
- The MPC external effect format supports standalone hardware and MPC desktop.
  There is no VST3/AU desktop product.

## Build and verify

The source archive includes the required MIT MPC SDK snapshot. In its root:

```sh
python3 -m pip install -r requirements-build.txt
python3 BUILD_VOXSHIFT.py
```

The pinned build requirements install Zig 0.13.0. The build compiles
native, ARM32 and ARM64 libraries, validates the package, runs host tests and
audio measurements, previews the UI, then creates:

`plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`

On macOS it uses Apple's system compiler and SDK headers for the native plugin
and host simulator, with Zig cross-compiling the ARM targets. No install into
your DAW or MPC happens during the build.

Do not rename a source ZIP to that installer name. If cross compilation fails,
there is no usable standalone package. The GitHub workflow in
`.github/workflows/voxshift.yml` provides the same checks on Ubuntu when this
source is placed in a repository; it has not been run during this delivery.

For native functional checks using an installed C++ compiler:

```sh
python3 BUILD_VOXSHIFT.py --native
```

This command deliberately produces no MPC ARM installer. It uses NumPy for audio
checks and Pillow for the preview. On Windows use the full Zig build; the native
fallback expects an available GCC/Clang-style compiler.

The test report covers neutral reconstruction after delay, octave shifts,
fundamental preservation under formant movement, robot target, chromatic snapping,
formant direction, dry alignment, and identical rendering with 32/512-frame blocks.
These are functional checks, not fidelity measurements against Soundtoys.

## Installing in MPC desktop on this computer

From the source root, after installing the build requirements into `.venv`:

```sh
.venv/bin/python BUILD_VOXSHIFT.py --desktop
.venv/bin/python scripts/mpc_local.py install plugins/VoxShift
```

The desktop option builds this computer's platform alongside both ARM targets.
On macOS it creates a locally signed VST2 bundle without requiring a Developer ID
certificate. Install the whole built folder with `mpc_local.py`, so the plugin
manifest, binary and `Plugin Skins` stay together. Installing only the bare VST
into a general DAW folder does not provide the MPC concept skin.

The destination is `~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift`.
Use MPC desktop **3.10.2 or later**, then restart or choose Tools → Rescan
'External' Plugins. Find VoxShift under External Plugins as an insert effect.
The installer updates only VoxShift; it does not upgrade MPC itself or change
an open project. The shareable ZIP still contains the standalone ARM build,
since this local Mac signature is not a notarized distribution signature.

## Installing on standalone MPC after a successful ARM build

1. Extract the generated MPC installer ZIP.
2. Copy its entire `FreqHeads - VST - VoxShift` folder into `VST2 Plugins` at the
   root of an MPC drive. Keep the VST and Plugin Skins subfolders intact.
3. Use MPC OS 3.10.1 or later. Enable Preferences → Enhancements (Beta) → Enable
   Enhancements and External Plugin Support. Menu wording may differ on 3.11.
4. Rescan/restart as required, add VoxShift as an external insert effect, then
   check audio, every control, save/reload, and CPU headroom on a disposable project.

ARM64 is the target for your MPC XL and Live III. The SDK also builds ARM32 for
older MPCs. Hardware compatibility is a target until tested on the device.

The effect also defines an MPC Sample Knob FX mapping: Pitch / Formant / Mix;
hold SHIFT for Mode / Drive / Output. The SDK requires Sample firmware 1.4.0+
with MIDI Config → Dev Enhancements (Beta) → Custom Plug-In Support. Install
through its microSD card in SD Card Access mode after an ARM build. Sample support
is also untested; its six knobs do not expose Link or Bypass.

## Comparing with Little AlterBoy

For automatic captures of both installed plugins, use the
[DSP Lab harness](../../docs/DSP_LAB.md). It records actual binaries, physical
controls/readback, unfitted metrics and impulse-measured timing, and includes a
local A/B listening page. The manual workflow below uses a separate legacy
comparator with fitted alignment/gain.

Use the same dry mono vocal, sample rate and export length for both processors.
Export signed 16-bit PCM WAVs without dither for the included measurement tool.
Keep any safety gain identical and disable all other inserts. Export a neutral
pass first, then the following matrix with Drive=0 and Mix=100 unless stated:

| Case | Pitch | Formant | Link | Mode | Other |
| --- | --- | --- | --- | --- | --- |
| Neutral | 0 | 0 | Off | Transpose | |
| Octave up | +12 | 0 | Off | Transpose | |
| Octave down | -12 | 0 | Off | Transpose | |
| Dark | 0 | -3 | Off | Transpose | |
| Bright | 0 | +3 | Off | Transpose | |
| Linked | -5 | 0 | On | Transpose | See Link display difference above |
| Quantize | 0 | 0 | Off | Quantize | Use bends and slides |
| Robot | 0 | 0 | Off | Robot | MIDI60 target |
| Drive sweep | 0 | 0 | Off | Transpose | Separate 0%, 25%, 50%, 100% exports |
| Double | +12 | 0 | Off | Transpose | Mix=50% |

The included host simulator can render the candidate from a vocal WAV, e.g. on Linux:

```sh
.sdk-tools/host_sim plugins/VoxShift/build/native/voxshift.so render \
  --input dry-vocal.wav --seconds 12 --sr 44100 --set Pitch=-12 \
  --set Formant=-3 --out candidate.wav
python3 plugins/VoxShift/scripts/compare_reference.py \
  reference.wav candidate.wav --output comparison.json
```

Set the render duration and sample rate to match the actual source. On macOS use
the native `.dylib` path. Delay/gain fitting and spectral measurements help identify
differences but cannot establish a perceptual match. Compare sustained vowels,
consonants, vibrato, slides and held notes by ear as well.

## Credits and license

VoxShift DSP and project files: MIT, FreqHeads, 2026. MPC Plugin SDK framework,
tools and UI kit: MIT, inMusic Software and SDK contributors; see the root LICENSE.
Bundled preview fonts retain their SIL Open Font License files in `mpc-skin/fonts`.
The SDK revision is recorded in `SDK_REVISION.txt`.

Reference behavior: https://www.soundtoys.com/wp-content/uploads/Little-AlterBoy-Manual.pdf

Soundtoys and Little AlterBoy are trademarks of their owners. VoxShift has no
affiliation with or endorsement from Soundtoys. No proprietary code, installer,
activation mechanism or Soundtoys artwork is included.

