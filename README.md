# VoxShift

**VoxShift by FreqHeads is a vocal transformer for MPC standalone and VST3.**
Change a vocal's pitch and character independently, build octave doubles, snap a
line to chromatic notes, or turn a melody into a fixed robotic voice.

VoxShift brings these tools into one hands-on effect so you can shape a vocal
while making a track, without leaving your MPC or assembling a chain of effects.
Pitch, Formant, Drive and Mix stay in reach, with presets for quick starting points.

![VoxShift MPC interface](mpc-skin/previews/voxshift-mix-full-mpc.png)

*Current MPC interface preview, rendered from the plugin's artwork and bindings.
The VST3 provides a desktop editor with the same sound controls.*

![VoxShift VST3 desktop editor](docs/images/voxshift-vst3.png)

*VST3 editor with Linked Tape selected, captured from the actual desktop editor.*

## Shape your voice

- **Pitch:** transpose up or down an octave.
- **Formant:** make the voice darker or brighter independently of its melody.
- **Transpose, Quantize and Robot:** follow the performance, snap to chromatic
  notes, or hold a fixed target pitch.
- **Link:** move Pitch and Formant together while retaining their relative offset.
- **Drive, Mix and Output:** add saturation, blend a double and set the final level.
- **Seven factory presets:** start clean, go deep, add a high double, or try a
  tighter or more robotic treatment.

Start with a clean, single vocal. The [user guide](docs/USER_GUIDE.md) explains
what each control does, how Link works, and some useful starting settings.

## Choose your format

| Format | Use it in | Get started |
| --- | --- | --- |
| MPC standalone | Compatible MPC hardware with External Plugin Support; ARM32 and ARM64 builds | [Install on MPC](docs/INSTALL.md#mpc-standalone) |
| VST3 | A VST3-compatible desktop DAW; initial builds target macOS | [Install VST3](docs/INSTALL.md#vst3) |
| MPC desktop | MPC software with External Plugin Support | [MPC desktop setup](docs/INSTALL.md#mpc-desktop) |

VoxShift is currently available as a source build. Follow the [build guide](docs/BUILD.md)
to create the MPC package or VST3 bundle. The two formats share the processing
engine; the MPC touchscreen skin and desktop editor are format-specific.

## Quick start

1. Add VoxShift as an insert on a dry vocal track, before reverb or delay.
2. Choose **Neutral**, leave Output at **0 dB**, and start playback.
3. Try Pitch at **−12 st** for a low double, or move Formant for a different
   character without changing the requested pitch.
4. Lower Mix to blend with the original, then adjust Output to leave headroom.

All modes report **2,048 samples of latency**, about **42.7 ms at 48 kHz**.
This can be noticeable when monitoring a live microphone. Quantize is chromatic;
there is no key/scale selector or MIDI melody input.

## Guides

- [All documentation](docs/README.md)
- [User guide: controls, presets and examples](docs/USER_GUIDE.md)
- [Install, update and troubleshoot](docs/INSTALL.md)
- [Build from source](docs/BUILD.md)
- [Develop VoxShift](docs/DEVELOPMENT.md)
- [Contribute](CONTRIBUTING.md)
- [API guides](docs/API.md)
- [Validation and platform status](docs/VALIDATION.md)

[Source license](LICENSE) · [Artwork and branding](BRANDING.md)
