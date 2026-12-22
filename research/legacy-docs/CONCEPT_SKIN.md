# VoxShift concept skin

The MPC skin now uses the original concept as its panel artwork. The control
materials are sliced directly from that image. Static material is stored once
in the panel, pointers and the fader use native moving images, and shared small
patches reproduce the arc and meter states. The logo, brushed panel, chrome
border, labels, button faces and preset strip retain the source artwork.

The 1774 × 887 concept is fitted to the MPC's 1280 × 628 tab area. Static pixels
outside the live artwork footprints, cleared numeric regions and new meter-scale
label rectangles retain the fitted source.
Numeric readouts use the MPC's built-in Roboto font and actual plugin display
values. Pointer positions and bipolar arcs follow the real parameter ranges;
they do not reproduce the static illustration's inconsistent pointer/value poses.

## Live pieces

- Pitch, Formant, Drive and Mix: source-metal bodies and one original pointer
  bitmap per knob, rotated continuously by the native `RotatingImage` widget.
  Exact shared patches preserve all 65 violet/cyan arc states. Pitch/Formant
  arcs grow from their zero centre. All four knobs retain their original white
  scale ticks at every value; Drive and Mix use their measured source centres
  and radii, including Mix's full-scale ring alignment.
- Numeric displays: draggable live values with units; double-tap opens the MPC
  edit overlay. The factory presets and original eight audio controls keep
  their existing indices, IDs, ranges and defaults.
- Link and Bypass: source button faces, with on/off illumination.
- Transpose, Quantize and Robot: mutually exclusive buttons with the same filled
  purple selection treatment, recovered from the original Transpose artwork.
  Each complete button face and caption has a final, nearly transparent touch target
  that sets Mode directly, without taking hardware focus on the first press.
- Output: one original chrome cap moved continuously by the native
  `TrackAndThumb` widget over a static recovered rail, plus the live gain readout
  in dB. A gain of 0 dB leaves the signal level unchanged.
- Stereo output meters: independent post-mix/output levels, 30 Hz host
  notifications, 250 ms release, a -60..0 dBFS level range and held peak markers.
  The existing top horizontal ticks mark 0 dBFS, with new `0` and `dBFS` labels.
  Normal levels fill 21 whole cells below that line. The two cells above it
  turn red only when that channel has an actual output sample with absolute
  value at least 1. Silent audio releases both meters to zero.
- Preset strip: live name, previous/next arrows with wrap through all seven
  programs, and a menu on a single press of the name. The arrows have full-face
  touch targets. Preset edits survive project save/reload.

The same assets are packaged for standalone MPC hardware. Native overlays use
the MPC's standard editing UI, since the concept does not depict those overlays.
The installed `6c73689` skin exposed a firmware compatibility failure: the user
could change knob values, but the rings did not follow, and preset-arrow presses
did not change the preset name. Subsequent device trials fixed the rings,
preset arrows, mode selection, illumination and binary controls. The user
confirmed all lights and buttons work on the MPC after the final trial;
successful browser or desktop rendering alone does not establish that result.

## Build and preview

```sh
.venv/bin/python -m pip install -r requirements-build.txt -r requirements-dsp-lab.txt
.venv/bin/python BUILD_VOXSHIFT.py
.venv/bin/python mpc-skin/scripts/preview_concept.py
.venv/bin/python -m unittest discover -s tests -v
```

Install `requirements-build.txt` before building. It includes DSP Lab's image
extra at the same immutable revision as `requirements-dsp-lab.txt`; install the
latter too when running the audio/reference or browser harness. Regenerating
only the source skin uses `python mpc-skin/scripts/generate_skin.py` and renders
no audio. A normal `BUILD_VOXSHIFT.py` run also compiles and executes audio checks.

Installer: `plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`.
Interactive asset preview: `plugins/VoxShift/build/concept-preview/index.html`.
The README's versioned [installed-skin preview](../../mpc-skin/previews/voxshift-0.2.0-installed-mpc.png)
is rendered from `~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift/Plugin Skins`
with native Deep House readbacks. It is not an MPC application screenshot.
Native-state PNGs: the `neutral`, `deep-house`, `robot` and `bypass` subfolders
there. These PNGs use values read from the compiled native plugin after audio
processing, rendered through the generated TUI tree. The browser preview edits
visual state and can replay captured meter motion; it does not run plugin DSP.

[`concept_art.py`](../../mpc-skin/scripts/concept_art.py) owns source slicing,
measured geometry, original-material extraction and native image placement;
[`generate_skin.py`](../../mpc-skin/scripts/generate_skin.py) owns the native
bindings, frame-range gates, touch targets and Q-Link map.
The browser preview also opens the preset menu with one click; every choice
loads the complete factory control state. Its mode buttons expose their
selected state to keyboard and accessibility tools.

For a source worktree using an already compiled plugin and SDK host, pass
`--plugin /absolute/voxshift.dylib --host /absolute/host_sim` to
`mpc-skin/scripts/preview_concept.py`. Generate and assemble the skin first;
the default paths still use the local build.
For a cache-only preview, retained native snapshots can be reused:

```sh
.venv/bin/python mpc-skin/scripts/preview_concept.py \
  --plugin /absolute/voxshift.dylib --host /absolute/host_sim \
  --reuse-snapshots /absolute/native-snapshots.json \
  --snapshots-sha256 EXACT_REPORT_SHA256 \
  --out measurements/ui-preview-001
```

The two snapshot options must be supplied together. The tool checks the report's
exact digest, all four contexts (`neutral`, `deep-house`, `robot`, `bypass`), the
compiled plugin hash and each requested control vector. It still queries plugin
metadata through the SDK host; it performs no audio render on this path.
`preview-provenance.json` records the source report digest and `audio_rendered`.
Without these options, the preview captures four native audio/control snapshots.

The earlier generic `ui.json` and frozen `skin-params.json` are retired. The build
generates `skins/`, removes obsolete output skin files, and copies the new assets
into the package. No image service or downloaded assets are needed to rebuild.

## Image reuse and measured size

| Export | PNG file bytes | Decoded RGBA pixel bytes |
| --- | ---: | ---: |
| Previous filmstrip export | 20,544,872 | 52,678,084 |
| Accepted button-compatibility export | 1,670,599 | 5,252,996 |
| Current Mix/mode artwork correction | 1,685,683 | 5,228,392 |

The current export uses about 1.69 MB of PNG files and 4.99 MiB of RGBA pixels:
12.2× less file data and 10.08× less decoded pixel storage. The decoded figure
is the sum of `width × height × 4` for each unique PNG, rather than a measurement
of total MPC process RAM. Image objects, renderer/GPU copies and other runtime
allocations are outside that calculation. `skins/image-cache.json` records
every bitmap, both totals, source/generator hashes, dependency versions and the
10× reduction budgets. These measurements use Pillow 13.0.0 and NumPy 2.5.5.

The savings come from image use rather than a new compression or quality setting:

- Static chrome, unlit button faces, fader rail and arrows are baked into the
  existing panel. Pointer rotation and fader travel reuse their original small
  bitmaps instead of storing repeated backgrounds for every position.
- `dsp_lab.images.factor_opaque_frames` groups exact non-base pixel runs into
  cropped transparent patches with inclusive frame ranges. VoxShift selects
  the ranges and reuses identical bitmaps across controls. Arcs retain 65 states
  and meters retain 25 state bindings; source colors, alpha depth and native
  resolution remain. The requested meter alignment maps those states to whole
  cells below the 0 dBFS tick and reserves the two upper cells for clipping.
- Arc pixels hidden by a later opaque Link button are omitted from production
  layers. Their rectangles are recorded as `occlusions` in the layout. Visible
  arc pixels reconstruct exactly; the reference extraction still retains the
  complete original frames.
- Button illumination stores the ON/OFF difference, and each meter reuses one
  small peak marker at all 24 nonzero hold states. Full-size hold strips and
  duplicate arrow/button backgrounds are unnecessary.

The shared [image API](https://github.com/freqheads/dsp-lab/blob/76919894d8615ff39c78748efa365c09ef1eb96e/docs/api/images.md)
is pinned at `76919894d8615ff39c78748efa365c09ef1eb96e`. DSP Lab owns exact
factoring, reconstruction, pixel-budget checks and returned-image ownership.
VoxShift owns concept materials, layout, native widget semantics and selectors.
The reference `knob_frames`, `meter_frames` and `fader_frames` functions remain
available for validation; the production exporter creates no complete atlases.

## MPC firmware compatibility

The browser preview implements its own DOM controls and state changes. The
Pillow skin renderer also implements data resolution and visibility itself;
it is not the MPC firmware renderer. Native plugin tests can apply a button's
declared value directly through the plugin API, but that does not exercise a
physical MPC touch or the firmware's image hit-testing. Their earlier passes
did not cover the reported device failure.

After installing and reloading `f78751b` on the MPC XL, the user confirmed that
the knob rings follow the controls. Buttons still did not respond. That result
accepts the ring correction only; image coverage and local control tests did
not establish that firmware button presses reached the intended parameters.

The button compatibility candidate uses absolute `Parameter N` handles
inside each native Button's own data, without an entry-local `Data` alias.
Link, Mode, Bypass and Preset target parameters 3, 4, 7 and 10 respectively.
This trial was installed as `59e817c`: all 617 package file hashes matched, and
the MPC app reloaded successfully. The user confirmed preset arrows and mode
selection, but mode lamps did not respond and Link appeared unresponsive.
Bypass changes the sound, but its lamp also did not update.

The current trial uses `IndexedEnabling` for all five discrete button lamps,
matching their replacement-string choices. Link and Bypass each use two
mutually exclusive, state-gated fixed-choice targets. A press in state 0 sets
state 1; a press in state 1 sets state 0. This uses the same native selection
path as the working preset arrows, avoiding the single-button toggle path.
The `caa119b` UI is installed with all 617 file hashes verified, and the app
reloaded successfully. The user then confirmed that all lights and buttons
work. This is physical-device UI acceptance for the installed candidate;
the firmware's internal cause remains unconfirmed.

The compatibility candidate retains these local factory-schema contracts:

- All 643 `Regular` image layers use `showWhenDataModelInvalid: "Show"`.
  These model-free images have no own data handle; their
  `additionalInvalidatingHandles` still select the active states. Previously
  they used `Hide`, a policy the preview exempted for plain images.
- Arc gates name their complete `Parameter N` handle. Preset-arrow gates name
  `Parameter 10` directly. They no longer depend on the preview's automatic
  rewriting of a trailing `/Data` through a parent alias. All 723 generated
  conditional handles avoid that unresolved suffix.
- Interactive button targets use native-coverage RGBA images with alpha `3`
  instead of the fully transparent 1 × 1 image. There are five unique bitmaps:
  Link 74 × 96, Bypass 170 × 55, shared Mode 256 × 75, Previous 48 × 55 and
  Next 52 × 55. The three modes reuse the maximum-width/height image, clipped
  by their existing bounds. On/off states reuse the same touch bitmap; visible
  button faces and illumination remain separate.

The 21 final button entries cover four Link/Bypass state targets, three modes
and the 14 preset-state arrow targets. Gates select one target per binary
control and the arrow pair for the current preset.
Every final entry has full-target alpha-3 image coverage.

`concept-layout.json` records the target-image names in `touch_images`.
Their pixels are `(0, 0, 0, 3)`, providing nearly transparent image coverage
across each target. The alpha-zero `hit.png` remains only for noninteractive
backgrounds and legacy underlays beneath the final targets. Existing layout,
control routes, source artwork, ring/tick materials, DSP, parameters and saved
state remain. No PNG compression setting changes. The added touch bitmaps are
included in the cache totals above and both 10× limits still pass.

The final candidate has user confirmation from actual MPC presses. The
[compatibility record](../../evidence/mpc-skin-compatibility.json)
tracks local checks and physical acceptance status separately. Historical
browser, artwork and plugin records retain their acquisition-time results.

## Knob ring and tick correction

Drive's earlier extraction used the wrong centre and radius, leaving an
irregular violet shape in the unlit track. Its source geometry is now centre
`(1024, 424)`, radius `88`, with crop `(885, 279, 1160, 530)`. The wider crop
includes the right scale strokes. Drive's continuous neutral track is recovered
from its own unpainted right sector, with smooth boundaries outside the colored
core. The inner face/chrome within source radius 84 is outside that track
repair. Pitch and Formant retain their existing ring extraction and geometry.

Mix's previous centre `(1329, 423)` and radius `96` displaced and enlarged its
full-scale ring. The original chrome ridge fits a circle centred near
`(1319.10, 422.87)`. Mix now uses centre `(1319, 423)`, radius `88` and crop
`(1181, 279, 1458, 530)`, retaining the complete ring and left scale strokes.
Its own unpainted right sector supplies the neutral track. The old painted
endpoint is cleared through source angles 283–298°, with outer guard 126–140
source pixels. Neutral stroke restoration excludes the old violet bloom beside
the ticks. The original pointer is de-rotated 10° before fitting; its native
pivot is `(952, 300)`. Independent tests cover all 65 states, including 100%,
unbroken arcs, clear borders, a neutral zero and pointer direction within 1°.

All four knobs now restore their original white scale ticks after native-size
fitting. `KNOB_TICK_REGIONS` identifies 21 authored source strokes per knob;
bright neutral cores and an antialiasing guard preserve those strokes without
including bright glints in the animated arc. `knob_tick_materials(source, box)`
accepts a declared knob crop and returns two owned Pillow images at the crop's
native size: an `L` mask and an `RGBA` crop from the globally fitted source
panel. The caller closes both images; an unknown crop raises `ValueError`.
Using the global fit keeps strokes crossing the crop boundary joined to the
surrounding panel.

`knob_parts` restores those guarded source pixels into its fitted static body
and all 65 body/arc frames; `knob_frames` restores them after fitting its complete
reference composite. The guards operate before shared factoring, so unchanged
ticks live in the static panel and require no extra bitmap or runtime overlay.
The animated patches cannot erase them. Source artwork, resolution, frame
bindings, color depth and PNG encoding settings remain unchanged.

Reference preservation has an explicit scope: all 49 fader frames remain exact;
the 130 Pitch/Formant reference frames remain exact outside their protected
tick masks. Drive's and Mix's 65 reference frames are intentionally corrected. The older
claim that all 309 knob/fader frames matched the frozen rasters describes the
earlier export. Its acquisition records remain unchanged.
The [Drive before/after crop](../../mpc-skin/previews/drive-ring-correction.png)
shows the ring repair and restored scale ticks.

## Consistent mode selection artwork

Transpose's selected face already contains the concept's filled purple material.
The first retry matched interior saturation but retained different bevels; the
user rejected that trial. Quantize and Robot now copy the complete native
252 × 75 Transpose face, bevel and glow without scaling. Wider existing touch
bounds receive edge padding. `_selected_mode_image` removes the template
caption using clean horizontal material rows, then overlays the destination's
original fitted caption foreground and shadow. It returns an owned native RGBA
image, which the caller closes and must not fit again. All inactive faces,
selected Transpose and destination caption cores retain original pixels. Five
focused checks cover exact whole-face matching outside captions, preservation,
caption ghosts and repair seams.
The [mode-state render](../../mpc-skin/previews/mode-selection-materials.png) shows
each selected face. The [full-scale Mix render](../../mpc-skin/previews/voxshift-mix-full-mpc.png)
uses the actual generated TUI with Mix at 100% and Quantize selected. Current
[artwork evidence](../../evidence/mix-mode-artwork.json) records 37 passing local
checks, nine real-Chrome checks and 245 unchanged cached frames across Pitch,
Formant, Drive and both meters. Existing button bindings and audio sources are
unchanged. The `0f407d8` UI is installed with all 617 package hashes verified,
and the MPC app reloaded successfully. The user accepted Mix alignment but
rejected the first selected-mode treatment. The complete-face retry `80664ed`
is installed and reloaded, again with all 617 hashes verified. The user confirms
the selected Quantize/Robot faces now match Transpose; both visual fixes have
physical-device acceptance.

## Meter artwork correction

The earlier exporter darkened a color/glow mask to make unlit cells. Its
irregular mask left near-black negative contours around yellow and white cells.
The current OFF material repeats an original unlit gray cell and its gutter
across each complete meter footprint, including the bevel and the surrounding
painted halo. This removes fixed yellow, red and cyan casts at empty cells and
bezel corners. Rounded end caps retain their original shading with neutral
color. Wider live footprints preserve the original colored bevel and halo only
where cells are on; the painted cell spacing remains. The fixed white concept
cell uses neighboring cyan material, leaving the separate live hold marker as
the white peak indication.

The existing bright top ticks occupy native panel rows 235..236. Their lower
edge is the meter's 0 dBFS boundary: `METER_ZERO_Y = 237`. Normal levels light
only the 21 complete cells below this boundary. At the highest ordinary level,
four yellow cells and 17 cyan cells reuse original lit material; the two cells
above the tick remain OFF. Actual clipping lights those two reserved cells red, with the
bottom of the red region meeting the existing tick. Neither normal resampling
glow nor the red overlay crosses this measured boundary.

Two `dBFS` captions above the bars and a small `0` beside each original top tick
are baked into the existing panel. These four label rectangles are recorded in
`meter_scale.labels`; they add no bitmap. `meter_scale` also records `zero_y`,
`clip_cells = 2` and `normal_cells = 21`. These are signal-level markings.
The central output fader/readout controls gain from -24 to +12 dB; its 0 dB
position does not define the clipping threshold.

`METER_FOOTPRINTS` records the expanded source rectangles.
`meter_materials(source, logical_box)` accepts the original `METERS` rectangle
and returns full-footprint source-size OFF/ON RGBA images;
`meter_frames(source, logical_box)` yields 25 fitted full-footprint frames.
For integer `step` in `0..24`, `meter_lit_count(step)` is
`(step * 21 + 12) // 24`, rounding the level to a whole-cell count. Three pairs
of nonzero states share a count. Every ordinary frame keeps all native rows
above 237 exactly equal to its OFF base. Generated `meter_footprints` bounds
describe the layers; logical `meters` bounds retain their existing geometry.
DSP Lab factors these complete frames and bakes the neutral OFF shell into the
static panel. VoxShift owns the whole-cell mapping and zero-line policy.

`meter_hold_geometry(name)` returns a native marker width and 24 indexed
placement rectangles in panel pixels. They use the same `meter_lit_count`
mapping, so each marker is centered inside the highest lit normal cell below
0 dBFS. The 24 nonzero hold states share 21 physical rows, with three repeated
positions. No hold marker enters the two clip-only cells. Each channel still
reuses one three-pixel-high RGBA bitmap.

`meter_clip_image(source, name)` returns a cropped native RGBA difference image
and `[x, y, width, height]` bounds relative to the fitted footprint. Its two red
cells are independent of the 25 ordinary level states. Each channel latches
any actual post-output `|sample| >= 1` event until the next existing 30 Hz
notification. That publication uses meter
value `1`; non-clipping levels are capped at `.999`, reserving about 0.06 dB of
display headroom. The native overlay gate is frame `1000..1000` of `1001`, so the
ordinary last level bin cannot turn the reserved cells red early. The latch
clears after publication, the following publication clears red if no new event
occurred, and reset discards pending events. Normal meter release and peak hold continue.
An active red clip indication hides that channel's white peak marker. Both
native rendering and the browser use the complementary `0..999` of `1001`
gate for the peak marker. This prevents it showing through the red overlay's
transparent difference pixels as isolated white speckles. The marker returns
inside its held cell when the clip indication clears.
The earlier [before/after crop](../../mpc-skin/previews/meter-peak-correction.png)
records the preceding peak-overlay correction. The subsequent zero alignment
changes only artwork, frame/hold placement and scale labels. Its C++ clip
threshold, telemetry mapping, release and publication timing are unchanged.

This requested correction intentionally changes the two old meter strips'
50 reference states. The separate knob correction has the reference scope
described above; fader raster generation is retained.
The change reuses the existing 11 parameters and saved-state layout and leaves
audio samples unchanged; only meter artwork and clip reporting change.

Top Q-Link row: Pitch, Formant, Drive, Mix. Next row: Output, Link, Mode, Bypass.
The next bank includes Preset. The concept is a freeform panel; Q-Link bank
outlines follow the panel border rather than cutting through its artwork.

## Plugin and state compatibility

Three parameters are appended: Output Meter L (8), Output Meter R (9), Preset
(10). They are not advertised for automation. The meters are display-only in
the skin; the preset selector deliberately writes the preset parameter. The
original eight audio parameters retain their indices and saved-state IDs.

The SDK extension supplies a host-program-change hook and a scoped state-restore
flag. The selector follows host program changes, and restoring an edited preset
does not replace the saved edits with factory defaults. A two-byte extra-state
record preserves the selected program. The tests load an actual 0.1.0 chunk and
verify edited preset chunks round-trip byte-for-byte.

The image-reuse change uses the existing audio controls and saved-state layout.
The separate P100 work corrected Robot's target and the 65 Hz tracker boundary;
its signal evidence is described in [PARAMETER100_RESULTS.md](PARAMETER100_RESULTS.md).

## Verification and historical evidence

The preceding button-compatibility trial ran 31 local skin tests: 30 passed and one
historical-binary comparison skips. This includes 17 artifact checks and 13
passing actual-native concept checks. The raw TUI checks cover all 643 regular
images, 723 conditional handles and 21 final native-coverage button entries.
These verify local contracts. The user accepted the ring correction on the
MPC, followed by preset arrows and mode selection in the next trial. After the
final `caa119b` UI reload, the user confirmed all lights and buttons work.
The UI-only package reuses the verified ARM binaries without a C++ rebuild.

The preceding knob-ring/tick cohort ran 30 local skin tests: 29 passed and one
historical-binary check skipped. All 16 artifact checks within that suite passed.
Nine real-Chrome checks passed, including the rendered red overlay's lower edge matching
`meter_scale.zero_y` within 0.25 pixels and independent per-channel clip/hold
visibility. A native both-clipping context has actual post-output peaks of
about 1.25 and 1.10, with both meter parameters reporting `1`.

The compatibility candidate keeps the C++ wrapper and compiled binary unchanged.
The preceding plugin cohort passed 164 of 169 main-suite tests, with five
optional research-model skips, plus 20 native host checks and 25 functional
audio checks. Those results retain their original source/runtime records.

Current image checks cover source materials, neutral unlit bevels and halos,
cached-frame reconstruction, native component bindings, budgets and the
full-scale meter endpoint, plus tick invariance across all four knobs' 65 states
and Drive's corrected geometry/unlit track. All 84 authored tick groups are
checked across 65 actual cached states: 5,460 comparisons. Drive retains 65
distinct states, a connected growing arc and clear crop borders. Clip checks
cover per-channel threshold events,
publication and reset behavior, post-output gain/bypass, the independent native
overlay gate and unchanged audio. The
[compatibility record](../../evidence/mpc-skin-compatibility.json) covers the current
image visibility, explicit handles, native-coverage button targets, cache totals
and local checks. User interaction confirms the final candidate's lights and
buttons on this MPC; earlier preview passes alone did not cover that behavior.
The preceding [knob-ring/tick record](../../evidence/knob-ring-ticks.json) covers the
Drive repair, protected tick pixels, reference scope, cache totals and visual
checks. The preceding
[zero-alignment record](../../evidence/meter-zero-alignment.json) retains the
whole-cell meter mapping, tick/clip boundary, hold placements, scale labels and
its acquisition-time cache totals. The earlier
[peak-overlay record](../../evidence/meter-peak-overlay.json) retains its clipped
and near-clipped paint-order composites, marker geometry and browser behavior.
The earlier
[meter bevel and clip record](../../evidence/meter-bevel-clip.json) retains its
source/runtime cohort. The earlier
[image-cache record](../../evidence/ui-image-cache.json) remains evidence for its
preceding export. These checks do not establish total MPC RAM usage, hardware
appearance or touch behavior. Earlier verification hashes describe their older
export.

The initial 0.2.0 integration recorded 20 native host checks, 25 functional audio
checks, 14 integration/asset tests and seven preview checks. Four own-native
comparisons with the earlier binary were byte-identical in that cohort. These
are historical measurements, rather than results from rebuilding the current
image representation.

The P100 button update added full-face mode and preset-arrow touch targets and
the single-press preset menu described above. Its retained
[button verification](../../evidence/parameter-100/ui-button-verification.json)
records eight real-Chrome checks and nine passing native/asset checks; the
previous-binary audio comparison was skipped because that older binary was not
available in the isolated worktree. These checks cover exclusive mode selection,
all seven preset choices and complete native program control state. They do not
establish actual MPC touch behavior or sonic parity. The
[independent source review](../../evidence/parameter-100/agent081-ui-review.json)
binds that update's source, generated skin, native binary and browser preview
to its acquisition-time hashes. The image-reuse export is a subsequent change.

The earlier dependency upgrade reproduced all 70 archived 48 kHz baseline comparisons
exactly from the retained WAVs, including raw and fixed-delay metrics. A fresh
48 kHz/128-frame smoke run against the installed Little AlterBoy covers neutral,
dry and Robot with the frozen tone probe. These checks establish integration
and preserved measurement behavior; hardware and listening acceptance remain
unverified. Historical 0.1.0 evidence retains its original revision and hashes.

[The 0.2.0 evidence record](../../evidence/concept-skin-0.2.0.json) includes artifact
hashes and the historical validator advisories, including short secondary hit
areas and two large filmstrips. The large-filmstrip advisories belong to that
older representation. Current image sizes come from `image-cache.json`; actual
MPC touch and memory behavior remain separate hardware checks.
