# Using VoxShift

VoxShift changes the pitch, character and texture of a vocal. Use it on a dry,
single-note vocal before spacious effects. A clear vocal gives Transpose,
Quantize and Robot the best chance of following the intended note.

This guide describes the normal build, with fixed Studio processing when Live
is off and adaptive rolling processing when Live is on. Rolling-only builds
are separate developer choices with remaining CPU and sound-quality limits;
see [build options](BUILD.md#experimental-rolling-builds).

[Install VoxShift](INSTALL.md) · [Documentation](README.md)

## Start clean

Select **Neutral**. Pitch and Formant start at 0 st, Drive at 0%, Mix at 100%,
and Output at 0 dB. Link and Bypass are off. New instances start with **Live off**, using the original delayed engine.
Enable **Live** to select the adaptive engine in either the MPC or VST3 interface.

Play a representative phrase, then change one control at a time. Match the
output level when comparing a processed sound with Bypass.

## Controls

| Control | Range | What it does |
| --- | --- | --- |
| Pitch | −12 to +12 semitones | Moves the requested pitch down or up. In Quantize and Robot, it offsets that mode's target. |
| Formant | −12 to +12 semitones | Moves the vocal's spectral character independently of Pitch. Negative is darker; positive is brighter. Its ratio is 0.5× at −12, 1× at 0 and 2× at +12. |
| Link | Off / On | Snaps Formant to Pitch, then keeps both at the same value when either knob moves. |
| Mode | Transpose / Quantize / Robot | Chooses how the target pitch follows the performance. |
| Drive | 0–100% | Adds asymmetric saturation and harmonic edge. |
| Mix | 0–100% | Blends the processed voice with an internally aligned dry signal. |
| Output | −24 to +12 dB | Sets the final level after the blend. |
| Bypass | Off / On | Smoothly selects the aligned dry signal, including bypassing Output trim. |

## Audio routing

In a VST3 host, choose a mono input/output layout for a mono vocal track.
VoxShift then processes one audio lane. Stereo input/output layouts retain both
channels, including at Mix 0% and in Bypass; VoxShift does not sum them to mono.
The host owns this layout, so there is no extra sound control to save or automate.

A mono recording on a stereo bus still uses the stereo processing path. The
current MPC SDK exposes VoxShift as a two-input, two-output insert, so MPC
retains that stereo path. Pitch detection is intended for a single melodic
voice in either layout; stereo support does not mean polyphonic pitch tracking.

### Transpose

Keeps the singer's pitch movement and applies the Pitch offset. Set Pitch to
−12 or +12 for an octave; smaller changes can create a different vocal register.

### Quantize

Targets the nearest chromatic note, then adds Pitch. It does not select a key
or scale. Slides, vibrato, consonants and noisy material can affect detection.

### Robot

Targets middle C, **MIDI note 60 / approximately 261.63 Hz**, then adds Pitch.
It works best on a clear voiced line. Unvoiced consonants are not forced to a
newly detected note. The factory name **Robot C5** is retained; the target
follows the MIDI note number above regardless of a DAW's octave labels.

### Link

Turn Link on to match Formant to Pitch. Pitch stays in place; Formant snaps to
the same value. Moving either knob then sets both to that value across the full
−12 to +12 semitone range. Turning Link off leaves both positions in place and
lets you edit them independently.

For example, start at Pitch −5 st and Formant +2 st, then enable Link. Both now
read −5 st. Move Formant to +4 st and Pitch also becomes +4 st. Move Pitch to
−12 st and Formant follows to −12 st.

Linked movement changes the formant target once. It does not apply an extra
copy of the Pitch shift, and automatic Quantize/Robot correction does not move
the manual controls. Preset and project recall restore the saved pair rather
than treating each restored value as a new knob gesture.

Older linked project settings retain their saved sound when loaded, with both
knobs showing Pitch. The first changed linked knob movement, or turning Link
off and on, starts the new matching-value behavior. Previously recorded linked
automation may need to be re-recorded. See [update and rollback](INSTALL.md#update-or-roll-back).

## Presets

Preset changes load all eight sound controls, including Output, and reset the
processing history. Choose a starting point before making finer edits.

| Preset | Starting sound |
| --- | --- |
| Neutral | Clean, unshifted signal |
| Deep House | Low-octave blend with darker formants and a little Drive |
| High Double | A bright upper-octave layer blended behind the original |
| Dark Formant | A darker character without requested pitch transposition |
| Hard Tune | Chromatic pitch targeting with added saturation |
| Robot C5 | Fixed-note Robot treatment |
| Linked Tape | A linked downward shift with gentle saturation |

On MPC, the arrows step through presets and wrap at either end. Tap the preset
name to open its menu. On VST3, use the editor's preset selector or the host's
factory-program controls where available. Save your DAW or MPC project to retain edits.

## Useful starting points

- **Low vocal double:** choose Deep House, then adjust Mix to sit behind the lead.
- **Different character, same melody:** leave Pitch at 0 and move Formant by a
  few semitones in Transpose mode.
- **Bright octave layer:** choose High Double and reduce Mix for a lighter texture.
- **Electronic hook:** choose Robot, set Pitch for the desired target note, and
  add Drive gradually.
- **Sample-speed character:** enable Link and move either knob. Disable Link to
  fine-tune Formant independently afterward.

## MPC interface and Q-Links

Drag the four large knobs or Output fader. Numeric fields provide direct value
entry; mode buttons choose Transpose, Quantize or Robot. Link and Bypass show
an illuminated state when active.

| Logical Q-Link controls | Assignment |
| --- | --- |
| 13–16 | Pitch, Formant, Drive, Mix |
| 9–12 | Output, Link, Mode, Bypass |
| 5–6 | Preset, Live |

The MPC's bank controls expose these assignments on models with fewer physical
knobs. VST3 uses its desktop editor and host automation instead of MPC Q-Links.

## Meters and level

The left and right meters show the final output; they match on a mono bus.
White markers hold
recent peaks; red cells at the 0 dBFS boundary indicate an output sample reached
or exceeded full scale. Lower Output if the signal clips. Drive adds harmonics
but is not a limiter, and strong settings can add high-frequency aliasing.

## Latency and input limits

**Live off** is the default on MPC and VST3: all settings use the
original **2,048-sample** delay. The on/off switch is saved with your project,
independently of sound presets. Older projects without a saved Live value open
with Live off.

With **Live on**, the adaptive rolling engine has **zero fixed output buffering**
at every Pitch/Formant setting and in Transpose, Quantize and Robot. Drive,
Mix, Output, Link and Bypass remain available. Mono tracks use one processing
lane; stereo tracks retain both audible channels.

Pitch tracking still needs evidence from the voice. At startup, during uncertain
notes or below its rendering range, the adaptive engine can temporarily use
current full-band audio while correction acquires or releases. Zero buffering
therefore does not promise an immediately correct shifted note or artifact-free
tracking on every vocal.

Choose Live before starting playback when possible. A change takes effect at
the next processing block, resetting the incoming engine. It does not crossfade
between old delayed audio and current audio; switching during a phrase can
click or interrupt an attack. The setting is saved independently of sound presets.
Projects saved by earlier version 4 builds with Live on now select this adaptive
engine, rather than their former neutral-only immediate path.

Live off keeps 2,048 samples in every mode, including dry Mix and Bypass.
The 2,048-sample path has these delays:

| Sample rate | Delay |
| --- | ---: |
| 44.1 kHz | 46.44 ms |
| 48 kHz | 42.67 ms |
| 96 kHz | 21.33 ms |

The dry signal inside Mix follows the selected processing path. Your MPC,
audio interface and host buffers add separate monitoring delay, even when
VoxShift adds none. Host compensation on other tracks or parallel buses is the
host's responsibility; it does not remove physical monitoring delay.

Pitch analysis searches approximately 65–1,000 Hz on monophonic material.
Live's adaptive correction additionally requires confirmed source-pitch evidence
at or above 110 Hz. Lower notes, startup and uncertain evidence release toward
current full-band audio; they do not add an output queue. The 110 Hz value is an
estimated source-pitch gate, not a filter on the audible signal or a limit on
the Pitch knob's target.
Chords, very low notes, breathy material, reverb and opposite-phase stereo can
produce uncertain targets. Use a clean vocal and move reverb/delay after VoxShift.
There is no MIDI melody input, key selector, oversampling switch or automatic limiter.

For setup issues, see [troubleshooting](INSTALL.md#troubleshooting).
