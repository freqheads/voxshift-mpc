# VoxShift 0.2.0 concept skin

The MPC skin now uses the original concept as its panel artwork. The control
materials are sliced directly from that image, with live atlases replacing the
painted pointer, arc, fader and meter states. The logo, brushed panel, chrome
border, labels, button faces and preset strip retain the source artwork.

The 1774 × 887 concept is fitted to the MPC's 1280 × 628 tab area. Static pixels
outside the cleared numeric fields match that fitted source image exactly.
Numeric readouts use the MPC's built-in Roboto font and actual plugin display
values. Pointer positions and bipolar arcs follow the real parameter ranges;
they do not reproduce the static illustration's inconsistent pointer/value poses.

## Live pieces

- Pitch, Formant, Drive and Mix: source-metal knobs, illuminated pointers and
  65-frame violet/cyan arcs. Pitch/Formant arcs grow from their zero centre.
- Numeric displays: draggable live values with units; double-tap opens the MPC
  edit overlay. The factory presets and original eight audio controls keep
  their existing indices, IDs, ranges and defaults.
- Link and Bypass: source button faces, with on/off illumination.
- Transpose, Quantize and Robot: mutually exclusive buttons with active glow.
  Each complete button face and caption has a final, transparent touch target
  that sets Mode directly, without taking hardware focus on the first press.
- Output: a 49-frame source-chrome fader and live dB readout.
- Stereo output meters: independent post-mix/output levels, 30 Hz host
  notifications, 250 ms release, -60..0 dB display range and held peak markers.
  Silent audio releases both meters to zero.
- Preset strip: live name, previous/next arrows with wrap through all seven
  programs, and a menu on a single press of the name. The arrows have full-face
  touch targets. Preset edits survive project save/reload.

The same assets are used on standalone MPC hardware. Native overlays use the
MPC's standard editing UI, since the concept does not depict those overlays.
Hardware appearance, font rendering, texture handling and touch interaction
still need verification on an actual MPC.

## Build and preview

```sh
.venv/bin/python BUILD_VOXSHIFT.py
.venv/bin/python -m pip install -r requirements-dsp-lab.txt
.venv/bin/python mpc-skin/scripts/preview_concept.py
.venv/bin/python -m unittest discover -s tests -v
```

Installer: `plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`.
Interactive asset preview: `plugins/VoxShift/build/concept-preview/index.html`.
The README's versioned [installed-skin preview](../mpc-skin/previews/voxshift-0.2.0-installed-mpc.png)
is rendered from `~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift/Plugin Skins`
with native Deep House readbacks. It is not an MPC application screenshot.
Native-state PNGs: the `neutral`, `deep-house`, `robot` and `bypass` subfolders
there. These PNGs use values read from the compiled native plugin after audio
processing, rendered through the generated TUI tree. The browser preview edits
visual state and can replay captured meter motion; it does not run plugin DSP.

`scripts/concept_art.py` owns the source slicing, atlas frames and measured
geometry; `scripts/generate_skin.py` owns the native bindings and Q-Link map.
The browser preview also opens the preset menu with one click; every choice
loads the complete factory control state. Its mode buttons expose their
selected state to keyboard and accessibility tools.

For a source worktree using an already compiled plugin and SDK host, pass
`--plugin /absolute/voxshift.dylib --host /absolute/host_sim` to
`mpc-skin/scripts/preview_concept.py`. Generate and assemble the skin first;
the default paths still use the local build.
The earlier generic `ui.json` and frozen `skin-params.json` are retired. The build
generates `skins/`, removes obsolete output skin files, and copies the new assets
into the package. No image service or downloaded assets are needed to rebuild.
Atlases remain below 16,384 pixels high; the seven main atlases decode to under
64 MiB in total. These bounds are engineering checks, not hardware qualification.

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

No DSP algorithm changed. Four actual-native comparisons with the previous
binary (neutral, shifted/formant/drive/mix, Robot and Bypass) are byte-identical.
The existing 25 functional audio checks also pass. This preserves those tested
outputs; it does not claim sonic equivalence with Little AlterBoy.

## Verification

The 0.2.0 build passes 20 native host checks, 25 functional audio checks and 14
integration/asset tests. DSP Lab's shared browser driver passes all seven
VoxShift preview checks using the published dependency pin. Its own suite passes
26 Python tests, including six JavaScript protocol tests, and its built wheel
was exercised with real Chrome outside the source checkout.

The P100 button update adds full-face mode and preset-arrow touch targets and
the single-press preset menu described above. Its retained
[button verification](../evidence/parameter-100/ui-button-verification.json)
records eight real-Chrome checks and nine passing native/asset checks; the
previous-binary audio comparison was skipped because that older binary was not
available in the isolated worktree. These checks cover exclusive mode selection,
all seven preset choices and complete native program control state. They do not
establish actual MPC touch behavior or sonic parity. The
[independent source review](../evidence/parameter-100/agent081-ui-review.json)
confirms that the reviewed sources, generated skin, native binary and browser
preview still match the retained verification hashes, without repeating audio
captures or already-passed tests.

The dependency upgrade reproduces all 70 archived 48 kHz baseline comparisons
exactly from the retained WAVs, including raw and fixed-delay metrics. A fresh
48 kHz/128-frame smoke run against the installed Little AlterBoy covers neutral,
dry and Robot with the frozen tone probe. These checks establish integration
and preserved measurement behavior; hardware and listening acceptance remain
unverified. Historical 0.1.0 evidence retains its original revision and hashes.

[The 0.2.0 evidence record](../evidence/concept-skin-0.2.0.json) includes artifact
hashes and the validator's advisory warnings: six secondary numeric/preset hit
areas are shorter than 48 pixels and two decoded knob atlases exceed the 12 MB
per-image recommendation. The large primary knobs remain touch targets; atlas
memory and small secondary targets still require hardware evaluation.
