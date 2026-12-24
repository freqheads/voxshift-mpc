# Install VoxShift

Choose the package for your host. The MPC package and VST3 bundle are separate
formats. If you are starting from source, follow the [build guide](BUILD.md)
first. Python and DSP Lab are build/development tools; ordinary plugin use does
not require them.

## MPC standalone

Requires **MPC OS 3.10.1 or later** and External Plugin Support. ARM32 and ARM64
binaries are included in an MPC build. Hardware verification currently covers
MPC XL; other hardware needs its own check. See [platform status](VALIDATION.md).

1. Extract the MPC package, such as `voxshift-0.2.0-mpc.zip`.
2. Copy the complete **FreqHeads - VST - VoxShift** folder into **VST2 Plugins**
   at the root of an MPC drive. Create that parent folder if needed.
3. Keep `plugin.json`, `version.xml`, `VST` and `Plugin Skins` together. The path
   should include `VST2 Plugins/FreqHeads - VST - VoxShift/plugin.json`.
4. In **Preferences → Enhancements (Beta)**, enable **Enable Enhancements** and
   **External Plugin Support**. Labels can vary by MPC OS version.
5. Save your project, then rescan or restart the MPC app if necessary.
6. Add **VoxShift** from **External Plugins** to an insert effect slot.

Select Neutral and test a vocal at a modest output level. Check all controls,
presets, meters and project save/reload before relying on a new build.

## VST3

The initial VST3 source build targets **macOS**. Use a DAW that supports VST3
and the architecture of your build. The [build guide](BUILD.md#build-vst3) describes
JUCE, compiler setup and the generated bundle. Other operating systems and
architectures require separate qualification.

1. Close the DAW before replacing an existing VoxShift bundle.
2. Copy the whole **VoxShift.vst3** bundle into
   `~/Library/Audio/Plug-Ins/VST3/`. Create the folder if needed.
3. Open the DAW and rescan VST3 plugins if it does not scan automatically.
4. Add **VoxShift** by **FreqHeads** as an audio insert.

For the default source-build location, run from the repository root:

```sh
mkdir -p "$HOME/Library/Audio/Plug-Ins/VST3"
ditto "desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3"   "$HOME/Library/Audio/Plug-Ins/VST3/VoxShift.vst3"
```

A local build uses an ad-hoc signature. A package distributed by someone else
can need a trusted signature and notarization; use the appropriate release
package rather than disabling security checks. Building alone does not copy
anything into your plugin folders.

The VST3 has the same sound controls and factory programs as MPC.
Host automation and project state belong to that format;
MPC project chunks and VST3 saved states are not interchangeable.

## MPC desktop

Requires **MPC desktop 3.10.2 or later** with External Plugin Support. This is
the MPC-specific external plugin build, separate from VST3.

Build this computer's MPC desktop variant with:

```sh
python BUILD_VOXSHIFT.py --desktop
python scripts/mpc_local.py install plugins/VoxShift
```

Use the development environment from the [build guide](BUILD.md). The installer
copies the full package to
`~/Documents/MPC 3/VST2 Plugins/FreqHeads - VST - VoxShift` on macOS. Then save
any project edits and choose **Tools → Rescan 'External' Plugins** or restart.
The complete package is needed for the MPC artwork and bindings.

## Update or roll back

Save and close projects before replacing a plugin that the host has loaded.
Keep a copy of the previous complete MPC folder or VST3 bundle outside the
host's scan folders. Replace the full package, rescan, and test a saved project.
Restore the previous copy to roll back.

Keep the plugin's original folder and bundle names. Source updates preserve
native parameter identities, but saved-state interchange between MPC and VST3
is not supported.

This update makes Link snap Formant to Pitch and keep both at the same value.
Older saved linked settings retain their sound until the first changed linked
knob movement or an explicit Link toggle. Older linked automation used different
gesture meanings and may need to be re-recorded. Keep the previous build
available when checking an automated project.

## Remove

With the host closed, remove **FreqHeads - VST - VoxShift** from the MPC's
**VST2 Plugins** folder, or remove **VoxShift.vst3** from your DAW's VST3 scan
folder. Rescan or restart the host. This does not remove your audio or projects.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| MPC does not list VoxShift | OS version, both external-plugin switches, drive mount and the exact complete folder path. |
| VST3 does not appear | Confirm a VST3-compatible host, the correct binary architecture, the whole bundle and a host rescan. |
| A source ZIP will not load | Build the source first; it is not an MPC installer or VST3 bundle. |
| Knobs work but artwork or buttons look stale | Check that the matching binary and complete `Plugin Skins` folder were updated together, then reload after saving your project. |
| Link does not match the knobs | Enabling Link keeps Pitch in place and snaps Formant to it. Moving either knob then sets both to the same value. Disable Link to adjust them independently. Check that the current binary and skin were installed together and reloaded. |
| Quantize or Robot follows poorly | Use a clean monophonic vocal and put reverb/delay after VoxShift. |
| Live monitoring feels late | With the default Studio build on MPC, choose Neutral in Transpose for no added plugin delay. Studio shifting and tuning use 2,048 samples; returning to the immediate path requires quiet audio and tails. Default Studio VST3 uses 2,048 samples. Experimental rolling builds have no fixed output queue and remain unqualified for production; see the [renderer guide](api/renderers.md) and [monitoring limits](USER_GUIDE.md#latency-and-input-limits). |
| Output clips | Lower Output, Drive or the input level; VoxShift has no output limiter. |
| Audio glitches under load | Increase the host buffer where available, reduce other processing or use fewer instances. CPU headroom depends on the whole project. |

For a bug report, include the format, plugin build, MPC OS or DAW version,
computer/device, sample rate, buffer size and a short reproduction. See
[contributing](../CONTRIBUTING.md).
