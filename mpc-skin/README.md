# MPC skin development

The MPC skin preserves the concept artwork while using native controls for
knobs, meters, modes, Link, Bypass and presets. Use the [user guide](../docs/USER_GUIDE.md)
for operation and the [build guide](../docs/BUILD.md) to produce an installable
package. The VST3 editor has its own desktop layout.

## Generate and check

From the repository root in the development environment:

```sh
python -m pip install -r requirements-build.txt
python mpc-skin/scripts/generate_skin.py
python -m unittest discover -s mpc-skin/tests -v
```

Generators and previews live in `scripts/`, fonts and their licences in `fonts/`,
and source artwork in `artwork-input/`. The [UI kit](ui-kit/README.md) describes
artwork extraction. Generated `plugins/VoxShift/skins/` is build output; edit
source assets or generators instead.

The build requirement installs DSP Lab's `images` extra at immutable commit
`182cac4bebd4c2fe28714a711bcf00e8f22f0a88`. Shared exact frame factoring belongs
in DSP Lab; VoxShift owns extraction, layout, native bindings and visual
acceptance. The [image API](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/api/images.md)
documents opaque RGBA inputs, pixel budgets, owned outputs and reconstruction.

## Reuse artwork without changing its encoding

The current skin uses one static panel, four native rotating pointer images,
one native fader cap, reused arc patches, two normal-meter crops and small
button/clip illumination images. All 65 states per arc retain their resolution
and color depth. Meter fill uses native continuous image reveal; the 25
whole-cell meter rasters remain reference functions. Production output contains
no whole animation atlases or separate peak-marker PNGs.

The **527 PNGs** total **1,653,150 bytes**, compared with **20,544,872 bytes** before
reuse. Unique decoded RGBA totals **5,178,472 bytes**, compared with
**52,678,084 bytes**: reductions of 12.43× and 10.17× respectively, with the PNG
encoding policy unchanged. The decoded total counts `width × height × 4` once
per PNG; it does not measure total MPC memory. Generated
`plugins/VoxShift/skins/image-cache.json` inventories bitmaps, budgets, hashes
and dependency versions.

## Knobs and selected modes

All four knobs restore 21 authored white tick strokes after native fitting.
`knob_tick_materials(source, box)` returns an owned native `L` mask and `RGBA`
fitted source crop; callers close both. `knob_parts` and `knob_frames` restore
those pixels before shared factoring, so ticks live once in the panel.

Drive uses source centre `(1024, 424)`, radius `88` and crop
`(885, 279, 1160, 530)`. Its neutral right sector supplies the continuous unlit
track. Mix uses source centre `(1319, 423)`, radius `88` and crop
`(1181, 279, 1458, 530)`, with native pointer pivot `(952, 300)`.

The 49 fader reference frames remain exact; 130 Pitch/Formant reference frames
remain exact outside tick masks. All 65 frames each for Drive and Mix include
their deliberate ring corrections. Quantize and Robot reuse Transpose's whole
selected purple face, bevel and glow while preserving their own captions.
The [current render](previews/voxshift-mix-full-mpc.png) and
[mode-state renders](previews/mode-selection-materials.png) show the result.
Mix alignment and matching selected mode faces have MPC XL user acceptance;
the [artwork record](../evidence/mix-mode-artwork.json) retains that study's scope.

## Meters

Normal levels reveal the original 21-cell material below the labelled 0 dBFS
line at native panel row 237. Each channel reuses one opaque full-normal crop
through a vertical `Slider / TrackAndThumb`, version 4. Left reveal bounds are
`[1077,237,41,262]`; right bounds are `[1206,237,43,262]`. The neutral OFF panel
and all non-meter PNGs remain unchanged. Native reveal is continuous and may
show a partially lit cell at its boundary.

A native `Meter`, version 3, draws each channel's held peak continuously inside
the normal cell faces. Its original marker color is `e6dcfffa` (RGBA
`220,255,250,230`), with a thickness of three native pixels. Peak timing and
position follow the firmware's `Hold/Parameter 8` or `Hold/Parameter 9` model.

The two upper cells turn red only for a per-channel post-output
`abs(sample) >= 1` event since the preceding publication. Appended boolean
outputs `clip_left` (11) and `clip_right` (12) drive independent native image
reveals. A true flag first reveals the normal crop over any white peak cap,
then the channel's red clip crop, ending exactly at the zero tick. These reveals
use no conditional-visibility handles. Existing meter values 8/9 retain `1`
for clipping and `.999` as the nonclipping maximum. Publication runs near 30 Hz;
reset clears pending events. The Output fader's 0 dB setting is unity gain,
separate from the signal's 0 dBFS clip threshold. See the
[parameter API](../docs/api/parameters.md) for telemetry semantics.

### Artwork APIs

These functions in `scripts/concept_art.py` use the original 1774×887 source
image in memory. Meter names are `meter-left` and `meter-right`; native bounds
are `[x,y,width,height]` in the 1280×628 panel. Callers close every returned image.

| Function | Result |
| --- | --- |
| `meter_frames(source, box)` | Iterator of 25 owned RGBA whole-cell reference images for an original `METERS` box |
| `meter_reveal_image(source, name)` | Owned opaque normal-ON RGBA crop and absolute native bounds, starting at row 237 |
| `meter_hold_geometry(name)` | Marker width and 24 original whole-cell reference positions |
| `meter_hold_image(name)` | Owned original marker RGBA raster for reference checks; production uses a native cap |

These helpers perform no file I/O. `meter_reveal_image` rejects an unknown name
with `ValueError`; the existing hold helpers use `KeyError`. `build()` owns file
generation and removes obsolete generated assets before writing the new cache.
Knob temporal patches live in `layout['layers']`; native meter crops live in
`layout['meter_reveals']`. `layout['holds']` retains marker size, color and
reference positions without an exported image. The reference cell count remains
`meter_lit_count(step) = (step * 21 + 12) // 24`; production fill and peak position
do not quantize to those 25 reference states.

## Native interaction

The two meter tracks are the last entries at the tab root, after the control
surface. Each track paints its level Slider, native peak cap, clip cover and red
clip Slider in that order. Its last child is an empty transparent component
with `ignoreMousePresses: false`, no actions and no hardware focus. This touch
shield covers the complete meter footprint; focus settings alone do not stop
native Slider editing. The level reveal path moved in an MPC hardware trial;
final peak, clip and touch-shield qualification is tracked in
[platform status](../docs/VALIDATION.md).

Link and Bypass use native boolean Button indicators and permanent full-face
boolean touch targets. Their parameters are absolute handles `Parameter 3` and
`Parameter 7`. Modes select parameter 4; preset targets select parameter 10.
Do not substitute conditional opposite-state targets for the boolean controls.

Touch images use RGBA `(0, 0, 0, 3)` to retain firmware hit coverage. Fully
transparent `hit.png` supplies noninteractive backgrounds and OFF indicators.
Native conditional image layers use `showWhenDataModelInvalid: "Show"` with
separate invalidating handles. Preserve full parameter handles, Q-Link direction,
caption/tick geometry and whole selected faces when changing the layout.

Browser and Pillow previews have their own data/visibility rules. Native ABI
tests verify control values, notifications, state and audio; they do not exercise
firmware hit-testing. See [current platform status](../docs/VALIDATION.md) for
which behavior has actually been tried on hardware.

## Refresh a built package

A normal build regenerates and packages the skin. For artwork-only work on an
existing build, use the SDK helper:

```sh
python - <<'PY'
import sys
sys.path.insert(0, 'scripts')
from build import make_skins
assert make_skins('plugins/VoxShift',
                  'plugins/VoxShift/build/FreqHeads - VST - VoxShift',
                  'plugins/VoxShift/build/params.json', no_ui=True)
PY
```

This replaces generated package artwork, including obsolete files, without DSP
compilation. Repackage before installation and update binary/skin together when
control behavior also changes. Historical commands and evidence are retained in
the [archived concept-skin guide](../research/legacy-docs/CONCEPT_SKIN.md).
