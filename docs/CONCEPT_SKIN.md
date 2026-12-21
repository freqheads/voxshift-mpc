# VoxShift concept skin

The MPC skin now uses the original concept as its panel artwork. The control
materials are sliced directly from that image. Static material is stored once
in the panel, pointers and the fader use native moving images, and shared small
patches reproduce the arc and meter states. The logo, brushed panel, chrome
border, labels, button faces and preset strip retain the source artwork.

The 1774 × 887 concept is fitted to the MPC's 1280 × 628 tab area. Static pixels
outside the live artwork footprints and cleared numeric regions retain the fitted source.
Numeric readouts use the MPC's built-in Roboto font and actual plugin display
values. Pointer positions and bipolar arcs follow the real parameter ranges;
they do not reproduce the static illustration's inconsistent pointer/value poses.

## Live pieces

- Pitch, Formant, Drive and Mix: source-metal bodies and one original pointer
  bitmap per knob, rotated continuously by the native `RotatingImage` widget.
  Exact shared patches preserve all 65 violet/cyan arc states. Pitch/Formant
  arcs grow from their zero centre.
- Numeric displays: draggable live values with units; double-tap opens the MPC
  edit overlay. The factory presets and original eight audio controls keep
  their existing indices, IDs, ranges and defaults.
- Link and Bypass: source button faces, with on/off illumination.
- Transpose, Quantize and Robot: mutually exclusive buttons with active glow.
  Each complete button face and caption has a final, transparent touch target
  that sets Mode directly, without taking hardware focus on the first press.
- Output: one original chrome cap moved continuously by the native
  `TrackAndThumb` widget over a static recovered rail, plus the live dB readout.
- Stereo output meters: independent post-mix/output levels, 30 Hz host
  notifications, 250 ms release, -60..0 dB display range and held peak markers.
  Silent audio releases both meters to zero. The top cell turns red only when
  that channel has an actual post-output sample with absolute value at least 1.
- Preset strip: live name, previous/next arrows with wrap through all seven
  programs, and a menu on a single press of the name. The arrows have full-face
  touch targets. Preset edits survive project save/reload.

The same assets are used on standalone MPC hardware. Native overlays use the
MPC's standard editing UI, since the concept does not depict those overlays.
Hardware appearance, font rendering, texture handling and touch interaction
still need verification on an actual MPC.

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
The README's versioned [installed-skin preview](../mpc-skin/previews/voxshift-0.2.0-installed-mpc.png)
is rendered from `~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift/Plugin Skins`
with native Deep House readbacks. It is not an MPC application screenshot.
Native-state PNGs: the `neutral`, `deep-house`, `robot` and `bypass` subfolders
there. These PNGs use values read from the compiled native plugin after audio
processing, rendered through the generated TUI tree. The browser preview edits
visual state and can replay captured meter motion; it does not run plugin DSP.

[`concept_art.py`](../mpc-skin/scripts/concept_art.py) owns source slicing,
measured geometry, original-material extraction and native image placement;
[`generate_skin.py`](../mpc-skin/scripts/generate_skin.py) owns the native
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
| Current reuse export | 1,690,247 | 5,112,604 |

The current export uses about 1.69 MB of PNG files and 4.88 MiB of RGBA pixels:
12.2× less file data and 10.3× less decoded pixel storage. The decoded figure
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
  and meters retain 25; source colors, alpha depth and native resolution remain.
- Arc pixels hidden by a later opaque Link button are omitted from production
  layers. Their rectangles are recorded as `occlusions` in the layout. Visible
  arc pixels reconstruct exactly; the reference extraction still retains the
  complete original frames.
- Button illumination stores the ON/OFF difference, and each meter reuses one
  small peak marker at all 24 nonzero positions. Full-size hold strips and
  duplicate arrow/button backgrounds are unnecessary.

The shared [image API](https://github.com/freqheads/dsp-lab/blob/76919894d8615ff39c78748efa365c09ef1eb96e/docs/api/images.md)
is pinned at `76919894d8615ff39c78748efa365c09ef1eb96e`. DSP Lab owns exact
factoring, reconstruction, pixel-budget checks and returned-image ownership.
VoxShift owns concept materials, layout, native widget semantics and selectors.
The reference `knob_frames`, `meter_frames` and `fader_frames` functions remain
available for validation; the production exporter creates no complete atlases.

## Meter artwork correction

The earlier exporter darkened a color/glow mask to make unlit cells. Its
irregular mask left near-black negative contours around yellow and white cells.
The current OFF material repeats an original unlit gray cell and its gutter
across each complete meter footprint, including the bevel and the surrounding
painted halo. This removes fixed yellow, red and cyan casts at empty cells and
bezel corners. Rounded end caps retain their original shading with neutral
color. Wider live footprints preserve the original colored bevel and halo only
where cells are on; the painted cell spacing and 24-step level geometry remain.
At full scale, the four originally gray upper cells reuse the original yellow
material alongside the two existing yellow cells. The fixed white concept cell
uses neighboring cyan material, leaving the separate live hold marker as the
white peak indication.

`METER_FOOTPRINTS` records the expanded source rectangles.
`meter_materials(source, logical_box)` accepts the original `METERS` rectangle
and returns full-footprint source-size OFF/ON RGBA images;
`meter_frames(source, logical_box)` yields 25 fitted full-footprint frames with
the original source-height cutoffs. Generated `meter_footprints` layout bounds
describe those layers. The logical `meters` bounds retain their existing
geometry. DSP Lab factors these complete frames and bakes the
neutral OFF shell into the static panel.

`meter_hold_geometry(name)` returns a native marker width and 24 indexed
placement rectangles in panel pixels. Markers are centered inside the measured
painted cell faces, including the highest position, rather than on the bezel.
The 24 nonzero hold states share 23 physical rows; states 12 and 13 occupy the
same middle row. Each channel still reuses one three-pixel-high RGBA bitmap.

Clipping uses a separate small red overlay on the top cell, not the last of the
25 level states. Each channel latches any actual post-output `|sample| >= 1`
event until the next existing 30 Hz notification. That publication uses meter
value `1`; non-clipping levels are capped at `.999`, reserving about 0.06 dB of
display headroom. The native overlay gate is frame `1000..1000` of `1001`, so the
ordinary last level bin cannot turn the cell red early. The latch clears after
publication, the following publication clears red if no new event occurred,
and reset discards pending events. Normal meter release and peak hold continue.
An active red clip indication hides that channel's white peak marker. Both
native rendering and the browser use the complementary `0..999` of `1001`
gate for the peak marker. This prevents it showing through the red overlay's
transparent difference pixels as isolated white speckles. The marker returns
inside its held cell when the clip indication clears.
The [before/after crop](../mpc-skin/previews/meter-peak-correction.png) shows the
correction in a native-state skin preview.

This requested correction intentionally changes the two old meter strips'
50 reference states. Knob and fader reference raster generation is retained.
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

The local skin suite runs 27 tests: 26 pass and one historical-binary check
skips. The main suite runs 169: 164 pass and five optional research-model checks
skip. Nine real-Chrome checks, 20 native host checks and 25 functional audio
checks pass.

Current image checks cover source materials, neutral unlit bevels and halos,
cached-frame reconstruction, native component bindings, budgets and the
full-scale meter endpoint. Clip checks cover per-channel threshold events,
publication and reset behavior, post-output gain/bypass, the independent native
overlay gate and unchanged audio. The
[peak-overlay record](../evidence/meter-peak-overlay.json) covers the final
paint-order composites for clipped and near-clipped levels, corrected marker
geometry and browser behavior. The preceding
[meter bevel and clip record](../evidence/meter-bevel-clip.json) retains its
source/runtime cohort. The earlier
[image-cache record](../evidence/ui-image-cache.json) remains evidence for its
preceding export. These checks do not establish total MPC RAM usage, hardware
appearance or touch behavior. Earlier verification hashes describe their older
export.

The initial 0.2.0 integration recorded 20 native host checks, 25 functional audio
checks, 14 integration/asset tests and seven preview checks. Four own-native
comparisons with the earlier binary were byte-identical in that cohort. These
are historical measurements, rather than results from rebuilding the current
image representation.

The P100 button update adds full-face mode and preset-arrow touch targets and
the single-press preset menu described above. Its retained
[button verification](../evidence/parameter-100/ui-button-verification.json)
records eight real-Chrome checks and nine passing native/asset checks; the
previous-binary audio comparison was skipped because that older binary was not
available in the isolated worktree. These checks cover exclusive mode selection,
all seven preset choices and complete native program control state. They do not
establish actual MPC touch behavior or sonic parity. The
[independent source review](../evidence/parameter-100/agent081-ui-review.json)
binds that update's source, generated skin, native binary and browser preview
to its acquisition-time hashes. The image-reuse export is a subsequent change.

The earlier dependency upgrade reproduced all 70 archived 48 kHz baseline comparisons
exactly from the retained WAVs, including raw and fixed-delay metrics. A fresh
48 kHz/128-frame smoke run against the installed Little AlterBoy covers neutral,
dry and Robot with the frozen tone probe. These checks establish integration
and preserved measurement behavior; hardware and listening acceptance remain
unverified. Historical 0.1.0 evidence retains its original revision and hashes.

[The 0.2.0 evidence record](../evidence/concept-skin-0.2.0.json) includes artifact
hashes and the historical validator advisories, including short secondary hit
areas and two large filmstrips. The large-filmstrip advisories belong to that
older representation. Current image sizes come from `image-cache.json`; actual
MPC touch and memory behavior remain separate hardware checks.
