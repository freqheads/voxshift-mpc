# VoxShift

**VoxShift by FreqHeads is a vocal pitch and formant effect for MPC standalone and VST3.**

Make a vocal deeper, brighter, tighter or stranger. Build a low double, lift a
phrase into a high octave, or reshape a voice's character while keeping its
melody. Switch to Quantize for chromatic hard-tune effects or Robot for a fixed
electronic tone. Add warmth and grit with Drive, then blend the transformed voice
with the original for doubles and harmonies.

VoxShift makes vocal transformation part of writing a track, on your MPC or in
your DAW. Shape Pitch and Formant independently, or link them for matching shifts;
move from a subtle supporting layer to a vocal that defines the hook.

![VoxShift MPC preview](mpc-skin/previews/voxshift-mix-full-mpc.png)

![VoxShift VST3](docs/images/voxshift-vst3.png)

## Shape your voice

- **Pitch:** transpose up or down an octave.
- **Formant:** make the voice darker or brighter independently of its melody.
- **Transpose, Quantize and Robot:** follow the performance, snap to chromatic
  notes, or hold a fixed target pitch.
- **Link:** snap Formant to Pitch, then move both at the same value.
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
to create the MPC package or VST3 bundle.

VST3 supports mono and stereo tracks. A mono bus uses one processing lane;
stereo buses preserve their left and right channels. The MPC build uses the
SDK's stereo insert layout. See [audio routing](docs/USER_GUIDE.md#audio-routing).

## Quick start

1. Add VoxShift as an insert on a dry vocal track, before reverb or delay.
2. Choose **Neutral**, leave Output at **0 dB**, and start playback.
3. Try Pitch at **−12 st** for a low double, or move Formant for a different
   character without changing the requested pitch.
4. Lower Mix to blend with the original, then adjust Output to leave headroom.

Normal builds start with **Live off**, using the fixed **Studio** engine and its
**2,048-sample** delay, about **42.7 ms at 48 kHz**. Turn **Live on** in MPC or
VST3 to use the adaptive rolling engine with **zero fixed output buffering**,
including when Pitch or Formant is shifted or Quantize/Robot is selected.
Choose the mode before playback: changing engines during sound resets the
incoming engine and can interrupt an attack or click. The switch is saved with
the project; older projects without it open with Live off.
See [latency and input limits](docs/USER_GUIDE.md#latency-and-input-limits) before
using shifts for live monitoring. Quantize is chromatic; there is no key/scale
selector or MIDI melody input.

Zero fixed buffering does not mean instantaneous pitch acquisition or zero
monitoring delay. Adaptive sound quality and callback headroom retain separate
qualification limits. Developers can also build rolling-only variants; see
[renderer build choices](docs/BUILD.md#experimental-rolling-builds).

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
