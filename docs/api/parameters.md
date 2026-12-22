# Parameters, presets and saved state

This guide describes format adapters. For the engine's normalized working
representation, see [C++ DSP](engine.md). For musical use, see the
[user guide](../USER_GUIDE.md).

## Shared audio controls

These stable string IDs identify the eight audio controls in both adapters:

| MPC index | ID | Display | Physical range / default |
| --- | --- | --- | --- |
| 0 | `output` | Output | −24…+12 dB / 0 dB |
| 1 | `pitch` | Pitch | −12…+12 semitones / 0 |
| 2 | `formant` | Formant | −12…+12 semitones / 0 |
| 3 | `link` | Link | Off/On / Off |
| 4 | `mode` | Mode | Transpose, Quantize, Robot / Transpose |
| 5 | `drive` | Drive | 0…100% / 0% |
| 6 | `mix` | Mix | 0…100% wet / 100% |
| 7 | `bypass` | Bypass | Off/On / Off |

The engine receives Output as linear gain and Drive/Mix as proportions. Mode
values are `0`, `1`, `2` in the order above. The adapters are responsible for
physical/normalized conversion and host notifications. A normalized value of
0.5 does not mean the physical neutral value for every control: Output's 0 dB
is two-thirds of its −24…+12 dB range, while Pitch/Formant zero is the midpoint.

Do not reorder or rename released IDs. Changes to control delivery, smoothing,
rounding or normalization can affect saved sessions and audio automation even
when the displayed values appear unchanged.

## Linked Pitch and Formant

Enabling Link keeps Pitch unchanged and snaps Formant to the exact same
normalized Float. A changed Pitch or Formant gesture then writes the same
accepted value to both controls across the full −12…+12 semitone range. Turning
Link off leaves both positions in place and restores independent editing.

For example, enable Link at Pitch −5/Formant +2: both become −5. Move Formant
to +4 and Pitch also becomes +4. Each linked gesture sets one shared value;
there is no retained visible offset or reduced joint range.

For immediate native setters, a bulk caller can unlink first, set the controls,
then apply Link last. If Link is enabled, the accepted Formant becomes Pitch,
even when the requested snapshot supplied a different Formant. During VST3
processing, use actual delivery boundaries: deliver Link OFF, edit while OFF,
then deliver Link ON. Hosts can coalesce same-callback OFF/ON writes or reorder
parameter queues. Prefer the guarded state/program API for whole-state recall.
The native render adapter exposes its setter policy through `control_order`;
see [validation APIs](validation.md). Test accepted controller and processor
values rather than assuming a setter's request is the final value. The VST3
adapter publishes coupled notifications from its message loop. Native MPC
setters notify the host synchronously on the calling thread; the host must
serialize these calls according to its native parameter contract.

The unchanged engine adds Pitch to a linked Formant offset. New interactive
linked settings use offset zero so Pitch is applied once. Imported legacy
states can retain an exact hidden offset to preserve their saved static sound,
while both visible knobs show Pitch. The first changed linked knob gesture or
actual Link-off transition clears that offset; identical host echoes do not.
Automatic Quantize/Robot correction never moves the manual controls.

## Canonical wrapper methods

[`VoxShift`](../../plugins/VoxShift/src/VoxShift.cpp) exposes these methods for
format adapters; the lower-level engine API remains in [C++ DSP](engine.md):

```cpp
void setVisibleControlState(const std::array<float, 8>& values, float engineOffset);
float linkedEngineOffset() const;
float linkedFormantTarget() const;
void processWithBypass(mpc::ProcessContext& context, bool forceBypass);
```

`setVisibleControlState` applies the eight visible normalized controls in the
table's order without interpreting them as successive linked gestures. Callers
must validate all values as finite and within `0…1`, use the accepted discrete
positions for switches/Mode, and provide a finite `engineOffset` within
`−24…+24` semitones. With Link enabled, visible Formant is normalized to exact
Pitch; a nonzero offset is for legacy static-state compatibility only. With Link
disabled, the retained offset becomes zero. The method defensively bounds the
offset but is not a state-schema
validator. It does not reset engine history, select a program or send host
notifications. The format adapter owns those actions and their delivery order.

`linkedEngineOffset()` returns the retained offset in semitones, or zero while
unlinked. `linkedFormantTarget()` returns Pitch plus that offset while linked,
or the visible Formant value while unlinked. A migrated legacy target can
exceed the visible `−12…+12` range. These getters read current controls rather
than providing a transactional multi-field snapshot.

`processWithBypass` consumes `context.numFrames` chronological float32 frames
using the existing prepared sample rate. Supply nonnegative frame counts,
zero to two input/output channels, valid channel-pointer arrays for present
channels and writable output storage for every requested output frame. Missing
first input becomes silence; a missing second input duplicates the first.
In-place input/output is supported. Prepare the wrapper before processing;
changing `context.sampleRate` alone does not prepare a new rate. The method
advances normal DSP/meter history and retains the 2,048-sample delay. A true
`forceBypass` temporarily selects the smoothed aligned dry path together with
the saved Bypass control; it never changes parameter 7 or latches host bypass.

One audio caller owns processing/history. Serialize all control writers with
one another, and perform bulk restores, prepare/reset and state/lifecycle work
at a boundary serialized against processing. Atomic control publication does
not authorize concurrent bulk writers or concurrent engine lifecycle calls.
Callbacks must use already prepared storage and must not allocate, block or
perform I/O. Publish format-specific host notifications from the appropriate
host/message thread.

## MPC-specific fields and identity

The native MPC wrapper has 13 ordered parameters. The first 11 IDs and indices
are unchanged; the two clip outputs are appended:

| Index | ID | Purpose |
| --- | --- | --- |
| 8 | `meter_left` | Read-only left output telemetry, normalized 0…1 |
| 9 | `meter_right` | Read-only right output telemetry, normalized 0…1 |
| 10 | `preset` | Non-automatable program selector, 0…6 |
| 11 | `clip_left` | Non-automatable left clipping telemetry, Off/On |
| 12 | `clip_right` | Non-automatable right clipping telemetry, Off/On |

Meter values below 1 represent the display's logarithmic output level. The
value 1 is reserved for an actual per-channel post-output sample with
`abs(sample) >= 1` since the previous publication. Values without a clip stop
at 0.999. The corresponding clip output is exactly `1` when that channel had
such a sample during the publication window, otherwise `0`. Left and right
events are independent. These outputs use the same events as the level value's
reserved `1`; they add no audio processing or gain change.

Publication runs at about 30 Hz with a 250 ms level-envelope release. Clip
events clear after publication, so these are current-window flags rather than
latched warnings. Reset clears the level envelopes and pending clip events.
Treat level and clip outputs as plugin-owned telemetry, not editable controls.

The MPC skin drives native vertical image-reveal Sliders from parameters 8/9.
Each channel's clip flag drives a full normal-art cover and then its red clip
image, suppressing a white peak marker during clipping. A native Meter draws
the held peak; a final actionless touch shield covers the meter controls. Normal
fill and peak position are continuous firmware transforms and may reveal a
partial cell. They do not use the historical 25 whole-cell reference states.
Native peak, clipping and touch behavior require hardware qualification; see
[platform status](../VALIDATION.md).

The MPC native identity is manufacturer `FreqHeads`, name `VoxShift`, UID
`FzhR` (`0x467A6852`), two inputs and two outputs. Parameter order, IDs and
accepted state envelopes must remain compatible with existing projects.

## Factory programs

Both adapters expose the same seven starting programs. Values below use the
physical units in the controls table; Bypass is Off in every program.

| Index | Program | Output | Pitch | Formant | Link | Mode | Drive | Mix |
| --- | --- | ---: | ---: | ---: | --- | --- | ---: | ---: |
| 0 | Neutral | 0 | 0 | 0 | Off | Transpose | 0 | 100 |
| 1 | Deep House | −3 | −12 | −3 | Off | Transpose | 15 | 55 |
| 2 | High Double | −3 | +12 | +2 | Off | Transpose | 5 | 35 |
| 3 | Dark Formant | 0 | 0 | −3 | Off | Transpose | 10 | 100 |
| 4 | Hard Tune | −3 | 0 | 0 | Off | Quantize | 35 | 100 |
| 5 | Robot C5 | −3 | 0 | 0 | Off | Robot | 25 | 100 |
| 6 | Linked Tape | −3 | −5 | −5 | On | Transpose | 10 | 100 |

“Robot C5” is the retained program label; Robot's zero-Pitch DSP target is MIDI
note 60, approximately 261.63 Hz. Program recall restores the program's control
values and resets processing history. It is not uninterrupted continuation of
the previous program's sound.

The MPC exposes `preset` as parameter 10. The VST3 adapter exposes programs
through the host program API and editor menu, not an additional audio parameter.
Its meters are editor telemetry rather than VST3 automation parameters.
Program selections and valid state restores publish the accepted controls and
a host Program-change notification on the message thread. Notification does
not recall the factory program again or discard edits made after selection.
The native MPC adapter publishes all eight completed sound controls and Preset
in that order. It does not request a page rebuild for value-only changes: names,
ranges and choice captions are static. A chunk restore publishes the final
edited state, without an intermediate factory-state publication.

## Native MPC state

The bundled SDK saves an `MPCP` state envelope containing version, parameter
count, each stable string ID with its physical and normalized float32 values,
and plugin-specific extra bytes. Current saves use version 2; version 1 states
remain accepted by the SDK. Readers match IDs rather than assuming an arbitrary
foreign parameter layout. Appending clip telemetry does not change the `MPCP`
envelope version or VoxShift's extra-state version. Existing 11-parameter
chunks remain readable by stable ID; newly saved chunks include the two
additional telemetry entries. They are not new sound controls or VST3
automation parameters.

VoxShift's current extra-state version is `3`: a version byte, selected-program
byte and a little-endian float32 legacy linked-engine offset, six bytes total.
The offset must be finite and within −24…+24 semitones. Visible controls stay
in the ordinary parameter entries; linked Formant is restored to exact Pitch.
New interactive linked states have offset zero.

Version `1` extra state and legacy chunks without extra data stored Formant as
an additional linked offset. Version `2` stored that offset explicitly alongside
the then-independent visible coordinates. Both migrate to equal visible knobs
while retaining the exact engine offset for static sound, including old targets
outside the visible range. Version `3` can resave this compatibility offset
without changing sound. It clears on the first changed linked Pitch/Formant
gesture or a real Link-off transition. Repeated identical host delivery retains
it. Imported linked automation may need to be re-recorded for the new gestures.

Restore retains edited controls rather than replacing them with all values from
the selected factory program. DSP history resets at the next serialized audio
lifecycle boundary. Delay rings, phase and tracker history are not serialized.

Use the host's state API or the supplied adapter. Do not infer a fixed byte
length or construct chunks by copying an unrelated plugin's memory layout.
The SDK performs boundary checks, but legacy native loading is not an atomic
validation transaction: malformed data can be rejected after earlier recognized
controls were applied. Use the host/state adapter and serialize lifecycle work
as required rather than assuming rollback for arbitrary malformed bytes.

## VST3 state

The JUCE adapter saves a JUCE binary-XML container with root `VOXSHIFT_VST3`,
attribute `version=3`, program index `0`…`6`, plain-semitone attribute
`linkedOffset` (finite, −24…+24), and one
normalized attribute for each of the eight stable audio control IDs. Versions
`1` and `2` migrate linked Formant to exact Pitch and preserve the legacy static
offset described above. Version `3` rejects unequal linked Pitch/Formant values.
Restore requires finite in-range controls, a valid program index and the
accepted offset schema; versions `2` and `3` require `linkedOffset`.
The full state is validated before applying controls; invalid state is ignored.
The selected program label and edited controls are restored together, then
processing history resets on the next audio callback.

This state is separate from native MPC `MPCP` chunks; the formats do not import
each other's saved bytes. Host sessions preserve controls through the adapter's
state API.

VST3 processing supports matching mono/mono or stereo/stereo bus layouts and
float32 audio, with no MIDI input/output. For mono input, the canonical wrapper duplicates the source into the engine's
two input channels and returns the left result; the core's stereo API is unchanged.
Both formats declare the same 2,048-sample latency, including during Bypass.

The adapter source and [desktop guide](../../desktop/README.md) are the authority
for the current VST3 class, state validation and build identity. Validate real
format behavior after changes to an adapter; core equality alone does not test
a host's program, state or automation calls.

Return to [API guide](../API.md).
