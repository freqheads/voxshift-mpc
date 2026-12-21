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
All 65 arc states and 25 meter states remain at the same resolution and color
depth. The negative meter-mask artifact and fixed colored bevel/halo ghosts are
corrected with original gray, yellow and cyan cell material. Expanded live meter
footprints include the bezel corners: neutral original material supplies the
OFF shell, while original colored bevels and halos appear only with lit cells.
Logical meter bounds retain their geometry; peak markers sit inside measured
cell faces and yield to their channel's active red clip indicator. Complete
rasters remain callable as reference functions;
production output contains no whole animation atlases.

PNG files shrink from **20,544,872 to 1,690,247 bytes**. Unique decoded RGBA
pixels shrink from **52,678,084 to 5,112,604 bytes**. These are 12.2× and 10.3×
reductions from image reuse, with the PNG encoding policy unchanged. The decoded
sum counts `width × height × 4` once per PNG and does not measure total MPC RAM.
Generated `plugins/VoxShift/skins/image-cache.json` inventories every bitmap,
the budgets, hashes and measured dependency versions.

The top meter cell turns red only for an actual per-channel post-output
`|sample| >= 1` event, latched since the preceding 30 Hz publication. Meter value
`1` is reserved for that event; ordinary levels cap at `.999` (about 0.06 dB of
display headroom). A separate small red image uses native gate
`1000..1000/1001`, so the last of the 25 level states cannot show red early.
The next publication clears red without a new event; reset clears pending
events. Release, hold, all 11 parameters, saved state and audio remain unchanged.
Current checks are recorded in
[meter-bevel-clip.json](../evidence/meter-bevel-clip.json); earlier image-cache
evidence keeps its original export and hashes.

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
