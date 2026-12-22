# MPC skin development

Skin generators and previews live in `scripts/`, fonts and their licences in
`fonts/`, and the original artwork in `artwork-input/`. The UI kit has its own
[guide](ui-kit/README.md). Source artwork and historical evidence are preserved
when generated skin output is replaced.

From the repository root:

```sh
python -m pip install -r requirements-build.txt
python mpc-skin/scripts/generate_skin.py
```

The build requirement installs DSP Lab's `images` extra at immutable commit
`76919894d8615ff39c78748efa365c09ef1eb96e`. Shared exact frame factoring belongs
in DSP Lab; the concept's extraction, layout, native widget mappings, frame-range
gates and visual acceptance belong here. The
[image API](https://github.com/freqheads/dsp-lab/blob/76919894d8615ff39c78748efa365c09ef1eb96e/docs/api/images.md)
documents opaque RGBA inputs, pixel budgets, owned outputs and reconstruction.

The current skin uses one static panel, four native rotating pointer images,
one native fader cap, reused arc/meter patches and small illumination/hold images.
All 65 arc states and 25 meter state bindings remain at the same resolution and
color depth. The negative meter-mask artifact and fixed colored bevel/halo ghosts
are corrected with original gray, yellow and cyan cell material. Expanded live meter
footprints include the bezel corners: neutral original material supplies the
OFF shell, while original colored bevels and halos appear only with lit cells.
Logical meter bounds retain their geometry; peak markers sit inside the highest
lit normal cell and yield to their channel's active red clip indicator. Complete
rasters remain callable as reference functions;
production output contains no whole animation atlases.

Drive uses source centre `(1024, 424)`, radius `88` and crop
`(885, 279, 1160, 530)`. Its continuous unlit track comes from its own neutral
right sector. All four knobs restore 21 authored white tick strokes after
native fitting, preventing animated arcs from erasing them.
`knob_tick_materials(source, box)` returns an owned native `L` mask and `RGBA`
globally fitted source crop; callers close both. `knob_parts` and `knob_frames`
apply those pixels before shared factoring, so the ticks live once in the
panel with no new bitmap. The 49 fader reference frames remain exact; 195
Pitch/Formant reference frames remain exact outside tick masks; all 65 Drive
and Mix reference frames intentionally incorporate their corrections. Older frozen-frame
evidence retains its original scope and hashes.
The [Drive before/after crop](previews/drive-ring-correction.png) shows the repair.

Mix uses measured source centre `(1319, 423)`, radius `88` and crop
`(1181, 279, 1458, 530)`, with the native pointer pivot at `(952, 300)`.
Its 100% arc follows the recovered track, and all 65 states retain the ticks.
Quantize and Robot now use Transpose's filled purple selection material while
preserving their own captions. The [current render](previews/voxshift-mix-full-mpc.png)
shows both corrections; [mode-state renders](previews/mode-selection-materials.png)
show all three selections. The current [artwork record](../evidence/mix-mode-artwork.json)
contains 37 passing local checks, nine real-Chrome passes and 245 exact unaffected
cached frames. The `0f407d8` UI is installed and reloaded with all 617 package
hashes verified. The user accepted Mix alignment but rejected the first
selected-mode treatment. The complete shared-face retry `80664ed` is now
installed and reloaded with all 617 hashes verified. The user confirms matching
selected mode faces; both visual fixes have device acceptance.

Candidate PNG files shrink from **20,544,872 to 1,685,683 bytes**. Unique decoded
RGBA pixels shrink from **52,678,084 to 5,228,392 bytes**. These are 12.2× and 10.08×
reductions from image reuse, with the PNG encoding policy unchanged. The decoded
sum counts `width × height × 4` once per PNG and does not measure total MPC RAM.
Generated `plugins/VoxShift/skins/image-cache.json` inventories every bitmap,
the budgets, hashes and measured dependency versions.

The existing top horizontal ticks now have `0` labels, with `dBFS` captions
above both bars. Normal levels fill 21 whole cells below that line (native panel
row 237). The 25 bindings use
`meter_lit_count(step) = (step * 21 + 12) // 24`; hold markers follow the same
highest lit cell, with three repeated positions across 24 nonzero states.
Ordinary frames keep the two upper cells fully OFF, including resampling glow.
Generated `meter_scale` records the zero boundary, cell counts and four label
rectangles; the labels live in the existing panel and require no new bitmap.

The two upper cells turn red only for an actual per-channel post-output
`|sample| >= 1` event, latched since the preceding 30 Hz publication. Meter value
`1` is reserved for that event; ordinary levels cap at `.999` (about 0.06 dB of
display headroom). A separate small red image uses native gate
`1000..1000/1001`, so the last of the 25 level states cannot show red early.
The red region ends at the original zero tick. The next publication clears red
without a new event; reset clears pending events. The central output fader's
0 dB setting means unity gain and does not set the signal's 0 dBFS threshold.
Zero alignment changes no C++ threshold or telemetry. Release, hold behavior,
all 11 parameters, saved state and audio remain unchanged.
Current checks are recorded in
[mpc-skin-compatibility.json](../evidence/mpc-skin-compatibility.json); preceding
[knob ring/tick](../evidence/knob-ring-ticks.json),
[meter zero-alignment](../evidence/meter-zero-alignment.json), meter and
image-cache records keep their original exports and hashes.
The preceding knob-ring/tick cohort passed 29 of 30 skin tests, with one
unavailable historical-binary check skipped; its 16 artifact checks and nine
real-Chrome checks passed. All 84 authored tick groups were checked across
65 cached states (5,460 comparisons). Browser checks included the red region's
bottom meeting the zero line within 0.25 pixels. These were local checks, not
physical MPC acceptance.

On the actual MPC, the `6c73689` skin allowed knob values to change while rings
did not follow, and preset-arrow presses did not change the preset name. The
candidate uses `showWhenDataModelInvalid: "Show"` for all 643 `Regular` image
layers, whose separate invalidating handles still gate their state. Arc gates
use full `Parameter N` handles and preset gates use `Parameter 10`; they avoid
preview-specific `/Data` suffix rewriting across all 723 conditional handles.

Five native-coverage touch bitmaps use RGBA `(0, 0, 0, 3)`: Link 74 × 96,
Bypass 170 × 55, shared Mode 256 × 75, Previous 48 × 55 and Next 52 × 55.
All three modes reuse the largest mode target, clipped by existing bounds;
on/off states reuse the same touch image. `touch_images` in the layout records
the names. Fully transparent `hit.png` is retained for noninteractive backgrounds
and legacy underlays beneath the final targets. Art/layout, DSP, parameter and
state contracts remain unchanged; the added images still fit both 10× budgets.
All 21 final button entries have full-target alpha-3 coverage: four Link/Bypass
states, three modes and 14 preset-state arrow targets, of which one pair is visible.

After installation and reload of `f78751b`, the user confirmed that the rings
work on the MPC XL, but buttons still do not respond. The next candidate gives
every native Button an absolute `Parameter N` handle in its own data, instead
of an entry-local `Data` remap: Link 3, Mode 4, Bypass 7 and Preset 10. This is a
binding compatibility trial. On `59e817c`, the user confirmed preset arrows and
mode selection, while mode lamps did not respond and Link appeared unresponsive.
Bypass changes the sound, but its lamp also did not update.
The current trial uses indexed gates for the five discrete lamps and opposite-state
fixed-choice targets for Link and Bypass, matching the working preset input path.

The preceding button-compatibility trial ran 31 local skin tests: 30 passed and one historical-binary check
skips. Its 17 artifact checks and 13 actual-native concept checks pass. The
UI-only package reuses the verified ARM binaries without a C++ rebuild.

The browser has its own controls, and the Pillow renderer has its own data and
visibility rules. Native plugin tests that apply a target value directly also
do not exercise firmware hit-testing. The candidate follows local factory-schema
contracts. Rings, preset arrows and mode selection have user confirmation on
the device. The `caa119b` UI is installed and reloaded with all 617 package file
hashes verified. The user confirmed that all lights and buttons work after
this reload, including the mode feedback and Link/Bypass toggles.

`python BUILD_VOXSHIFT.py --native` compiles and runs audio checks without
installation. SDK build, validation and packaging commands live in the root
`scripts/` directory. Generated `skins/` and package `Plugin Skins/` retain the
SDK layout. For cache-only work on an existing build, regenerate the source skin
and refresh its generated package through the existing SDK helper:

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

This refresh replaces the generated package skin, including obsolete images;
it uses existing metadata and performs no DSP compilation or audio render.
The browser/native-state preview can reuse a retained `native-snapshots.json`
through paired `--reuse-snapshots` and `--snapshots-sha256` options. Exact report,
plugin and control-context checks prevent reusing another build's observations.
See [the concept-skin guide](../docs/CONCEPT_SKIN.md) for the complete command,
verification and native hardware limits. Archived P100 experiments retain their
separate recorded DSP Lab `63643e8` environment.
