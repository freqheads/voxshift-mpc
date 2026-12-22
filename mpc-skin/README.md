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
one native fader cap, reused arc/meter patches and small illumination/hold images.
All 65 states per arc and 25 meter states retain their resolution and color
depth. Production output contains no whole animation atlases; complete rasters
remain available as reference functions.

PNG payload totals **1,685,683 bytes**, compared with **20,544,872 bytes** before
reuse. Unique decoded RGBA totals **5,228,392 bytes**, compared with
**52,678,084 bytes**: reductions of 12.2× and 10.08× respectively, with the PNG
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

Normal levels fill 21 cells below the labelled 0 dBFS line, at native panel row
237. The 25 bindings use `meter_lit_count(step) = (step * 21 + 12) // 24`.
Peak markers stay inside the highest lit normal cell and yield to their
channel's active red clip indicator. Neutral original material supplies the
OFF bezel; colored bevels and halos appear only with lit cells.

The two upper cells turn red only for a per-channel post-output
`abs(sample) >= 1` event since the preceding publication. Meter value `1` is
reserved for clipping; other levels cap at `.999`. The red image uses native
gate `1000..1000/1001`, ending at the zero tick. Publication runs near 30 Hz;
reset clears pending events. The Output fader's 0 dB setting is unity gain,
separate from the signal's 0 dBFS clip threshold. See the
[parameter API](../docs/api/parameters.md) for telemetry semantics.

## Native interaction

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
