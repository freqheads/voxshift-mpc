# MPC skin development

Skin generators and previews live in `scripts/`, bundled fonts in `fonts/`, and source artwork in `artwork-input/` and `assets/`. The original font licences accompany the font files.

From the repository root, run `python mpc-skin/scripts/generate_skin.py` to regenerate the VoxShift skin. `python BUILD_VOXSHIFT.py --native` builds and verifies it without installation. General SDK build, validation and packaging commands are under the repository’s `scripts/` directory. SDK-required project inputs and generated `skins/` / `Plugin Skins/` outputs retain their package layout.
