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

Link couples the visible Pitch and Formant controls in both directions. Enabling
it leaves their positions unchanged and captures their relative offset. Moving
either knob moves both by the same semitone delta. The accepted delta is jointly
limited so neither visible control exceeds −12…+12 semitones; the relationship
is preserved at the boundary. Disabling Link leaves both positions in place and
returns them to independent editing.

For example, starting at Pitch 0/Formant 0 with Link enabled, setting Pitch to
+6 moves Formant to +6. Setting Formant back to +3 then also moves Pitch to +3.
An enabled lamp indicates the coupling state; it does not mean a program recall
or arbitrary ordered series of setters should be interpreted as one gesture.

For immediate native setters or an inactive fresh instance, a bulk caller can
unlink first, set both coordinates and other controls, then apply the requested
Link state last. During VST3 processing, those stages need actual delivery
boundaries: deliver and verify Link OFF, deliver the independent pair while OFF,
then deliver Link ON. A host may coalesce same-callback OFF/ON writes to the final
ON value or reorder parameter queues, so a rapid series of setters is not an
ordered bulk transaction. Prefer the guarded program/state API for whole-state
recall. The immediate native render adapter exposes its setter policy through
`control_order`; see [validation APIs](validation.md). Test host-observed counterpart readbacks after
real automation delivery as well as direct processor getters. VST3 controller
caches can lag canonical values: counterpart/clamp notifications are published
from the message loop, rather than making host calls in audio processing.

The canonical wrapper retains an internal engine offset separate from the
visible Formant coordinate. This avoids applying Pitch twice when both knobs
move and preserves older linked-session sound. Automatic Quantize/Robot pitch
correction is not an additional visible knob gesture.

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
`−24…+24` semitones. With Link enabled, that offset is retained independently
of the visible Formant position; with Link disabled, the retained offset becomes
zero. The method defensively bounds the offset but is not a state-schema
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

The native MPC wrapper has 11 ordered parameters:

| Index | ID | Purpose |
| --- | --- | --- |
| 8 | `meter_left` | Read-only left output telemetry, normalized 0…1 |
| 9 | `meter_right` | Read-only right output telemetry, normalized 0…1 |
| 10 | `preset` | Non-automatable program selector, 0…6 |

Meter values below 1 represent the display's logarithmic output level. The
value 1 is reserved for an actual per-channel post-output sample with
`abs(sample) >= 1` since the previous publication. Values without a clip stop
at 0.999. Publication runs at about 30 Hz with a 250 ms envelope release.
Treat these fields as telemetry, not audio controls.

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

## Native MPC state

The bundled SDK saves an `MPCP` state envelope containing version, parameter
count, each stable string ID with its physical and normalized float32 values,
and plugin-specific extra bytes. Current saves use version 2; version 1 states
remain accepted by the SDK. Readers match IDs rather than assuming an arbitrary
foreign parameter layout.

VoxShift's current extra-state version is `2`: a version byte, selected-program
byte and a little-endian float32 linked-engine offset: six extra-state bytes
in total. The offset must be finite and within −24…+24 semitones. The visible
controls remain in the
ordinary parameter entries. Version `1` extra state is migrated from the old
linked Formant-offset representation: the visible Formant becomes the bounded
sum of Pitch and the old offset, while the original engine offset is retained.
This preserves legacy linked sound even when its effective shift exceeded the
visible control range. Legacy chunks without extra state use the same migration. Re-sending the
existing Link value does not discard a retained legacy offset; explicitly
unlinking returns to the visible Formant coordinate.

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
attribute `version=2`, program index `0`…`6`, plain-semitone attribute
`linkedOffset` (finite, −24…+24), and one
normalized attribute for each of the eight stable audio control IDs. Version `1`
states are migrated from the earlier linked-offset coordinates. Restore requires
finite in-range controls, a valid program index and the accepted offset schema.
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
