# Using VoxShift

VoxShift changes the pitch, character and texture of a vocal. Use it on a dry,
single-note vocal before spacious effects. A clear vocal gives Transpose,
Quantize and Robot the best chance of following the intended note.

[Install VoxShift](INSTALL.md) · [Documentation](README.md)

## Start clean

Select **Neutral**. Pitch and Formant start at 0 st, Drive at 0%, Mix at 100%,
and Output at 0 dB. Link and Bypass are off. In this setting the sound passes
through with the plugin's fixed latency.

Play a representative phrase, then change one control at a time. Match the
output level when comparing a processed sound with Bypass.

## Controls

| Control | Range | What it does |
| --- | --- | --- |
| Pitch | −12 to +12 semitones | Moves the requested pitch down or up. In Quantize and Robot, it offsets that mode's target. |
| Formant | −12 to +12 semitones | Moves the vocal's spectral character independently of Pitch. Negative is darker; positive is brighter. Its ratio is 0.5× at −12, 1× at 0 and 2× at +12. |
| Link | Off / On | Moves Pitch and Formant together by the same semitone change, preserving their relative offset. |
| Mode | Transpose / Quantize / Robot | Chooses how the target pitch follows the performance. |
| Drive | 0–100% | Adds asymmetric saturation and harmonic edge. |
| Mix | 0–100% | Blends the processed voice with an internally aligned dry signal. |
| Output | −24 to +12 dB | Sets the final level after the blend. |
| Bypass | Off / On | Smoothly selects the aligned dry signal, including bypassing Output trim. |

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

Turn Link on to couple the two visible knobs. Switching Link on leaves their
current positions unchanged. Moving either Pitch or Formant then moves the other
by the same number of semitones, keeping the difference between them.

For example, start at Pitch −5 st and Formant +2 st, then enable Link. Moving
Pitch to −7 st moves Formant to 0 st. Moving Formant to +4 st then moves Pitch
to −3 st. The pair stops together when either control reaches −12 or +12;
disable Link to reposition the knobs independently.

Linked movement changes the formant target once. It does not apply an extra
copy of the Pitch shift, and automatic Quantize/Robot correction does not move
the manual controls. Preset and project recall restore the saved pair rather
than treating each restored value as a new knob gesture.

When updating an older project, saved static linked settings retain their sound.
Previously recorded automation with Link on may need to be re-recorded for the
new linked movement. See [update and rollback](INSTALL.md#update-or-roll-back).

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
| 5 | Preset |

The MPC's bank controls expose these assignments on models with fewer physical
knobs. VST3 uses its desktop editor and host automation instead of MPC Q-Links.

## Meters and level

The left and right meters show the final stereo output. White markers hold
recent peaks; red cells at the 0 dBFS boundary indicate an output sample reached
or exceeded full scale. Lower Output if the signal clips. Drive adds harmonics
but is not a limiter, and strong settings can add high-frequency aliasing.

## Latency and input limits

All modes, Mix settings and Bypass retain **2,048 samples of latency**:

| Sample rate | Delay |
| --- | ---: |
| 44.1 kHz | 46.44 ms |
| 48 kHz | 42.67 ms |
| 96 kHz | 21.33 ms |

The dry signal inside Mix is aligned to the processed path. Host compensation
on other tracks or parallel buses is the host's responsibility. The delay can
be noticeable when singing through the plugin live.

Pitch tracking is intended for monophonic material, approximately 65–1,000 Hz.
Chords, very low notes, breathy material, reverb and opposite-phase stereo can
produce uncertain targets. Use a clean vocal and move reverb/delay after VoxShift.
There is no MIDI melody input, key selector, oversampling switch or automatic limiter.

For setup issues, see [troubleshooting](INSTALL.md#troubleshooting).
