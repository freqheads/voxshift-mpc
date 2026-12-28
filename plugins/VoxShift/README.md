# VoxShift by FreqHeads

VoxShift turns a single vocal into low doubles, bright octave layers, hard-tuned
phrases and robotic hooks. Shift Pitch and Formant independently to change the
melody or the voice's character, or link them for matching shifts. Drive adds
warmth and grit; Mix blends the transformed voice with the original for doubles
and harmonies. Seven presets provide starting points.

## Install this MPC package

1. Copy the complete **FreqHeads - VST - VoxShift** folder into **VST2 Plugins**
   at the root of an MPC drive. Keep all its files and **Plugin Skins** together.
2. Use MPC OS **3.10.1 or later** with **Enable Enhancements** and **External
   Plugin Support** enabled in Preferences.
3. Save your project and rescan or restart if necessary.
4. Add VoxShift from **External Plugins** to an insert slot and choose **Neutral**.

The package's `INSTALL.txt` contains the full folder layout. This MPC package
is separate from the desktop **VoxShift.vst3** bundle.

## Start shaping a vocal

Use a clean single vocal before reverb/delay. Start with Pitch and Formant at
0 st, Mix at 100% and Output at 0 dB. Move Formant for a different character, or
choose Deep House for a low double. Reduce Mix to blend the processed voice.

Enabling Link keeps Pitch in place and snaps Formant to the same value. Moving
either knob then sets both to that value, from −12 to +12 semitones. Disable
Link to move either control independently. Quantize is
chromatic. Robot targets MIDI note 60 plus Pitch. There is no key selector or
MIDI melody input.

With **Live off**, the default, all modes have **2,048 samples of latency** (42.7 ms at 48 kHz), including the
aligned dry and Bypass paths. This can be noticeable for live vocal monitoring.
Turn **Live** on for adaptive neutral monitoring; shifts and tuning keep the delayed path.
The switch is saved with the project. Watch the output meters and lower Output if red clipping cells appear.

## Guides

- [User guide](https://github.com/freqheads/voxshift-mpc/blob/main/docs/USER_GUIDE.md)
- [Installation and troubleshooting](https://github.com/freqheads/voxshift-mpc/blob/main/docs/INSTALL.md)
- [Build from source](https://github.com/freqheads/voxshift-mpc/blob/main/docs/BUILD.md)
- [Developer and API guides](https://github.com/freqheads/voxshift-mpc/blob/main/docs/README.md#build-and-contribute)

Source code is MIT licensed. FreqHeads artwork and branding have separate terms.
See the repository's LICENSE and BRANDING.md. Preview fonts retain their included
font licenses.
