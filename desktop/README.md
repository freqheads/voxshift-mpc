# VoxShift VST3

The desktop VST3 provides the same pitch, formant, Link, mode, Drive, Mix, Output
and Bypass behavior as the MPC plugin, with seven factory programs, a resizable
desktop editor and stereo output meters. Insert it on a mono or stereo vocal
track in a VST3 host. Mono input uses the same shared stereo engine and returns
the left output. MIDI control is not supported.

The eight automation IDs are `output`, `pitch`, `formant`, `link`, `mode`,
`drive`, `mix` and `bypass`. The editor offers Transpose, Quantize and Robot,
Link and Bypass buttons, preset navigation and a linked-formant target readout.
Enabling Link leaves both knob positions unchanged. With Link on, moving either
Pitch or Formant moves the other by the same semitone amount, preserving their
relative offset. They stop together when either reaches its limit. Disabling
Link leaves both positions unchanged and restores independent movement.

Latency is 2,048 samples in every mode, including dry Mix and Bypass. Hosts can
compensate this when playing existing tracks; it can be noticeable during live
monitoring. Save edited controls in the DAW project or a host preset. Desktop
state and MPC project chunks are separate formats. New desktop state uses
version 2. Earlier desktop and MPC saved settings are migrated so their linked
sound is retained, including legacy targets outside the visible knob range.
Those legacy offsets persist through linked movements and clear when you
explicitly turn Link off. Historical linked automation curves can require
re-recording because the visible control interaction has changed.

## Build

From the repository root, first follow the [build guide](../docs/BUILD.md) to
install the pinned DSP Lab requirements, CMake and a C++17 compiler. Clone
JUCE 8.0.12 or use an existing checkout at commit
`29396c22c93392d6738e021b83196283d6e4d850`:

```sh
git clone https://github.com/juce-framework/JUCE.git /path/to/JUCE
git -C /path/to/JUCE checkout 29396c22c93392d6738e021b83196283d6e4d850
cmake -S desktop -B desktop/build \
  -DJUCE_DIR=/path/to/JUCE \
  -DPython3_EXECUTABLE="$PWD/.venv/bin/python" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build desktop/build --config Release --target VoxShift_VST3 VoxShiftAdapterTests --parallel 3
ctest --test-dir desktop/build -C Release --output-on-failure
```

A Python-free native header installation can supply `DSPLab_DIR` instead of
`Python3_EXECUTABLE`. No separately downloaded MPC SDK is needed: this adapter
reuses the repository's bundled SDK and canonical VoxShift wrapper directly.
Building the plugin does not install it or change the MPC package.

On macOS the resulting bundle is
`desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3`. The build adds a
local ad-hoc signature after generating the final metadata and notices. Verify
it before a local install:

```sh
codesign --verify --deep --strict desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3
```

To build a universal Mac bundle, configure with
`'-DCMAKE_OSX_ARCHITECTURES=arm64;x86_64'` and
`-DCMAKE_OSX_DEPLOYMENT_TARGET=11.0`. Source support and a successful cross-build
do not establish execution on both architectures. Current executed checks use
macOS Apple Silicon; Windows/Linux VST3 execution is not yet qualified.

If the Apple compiler cannot find its C++ standard headers, set
`CPLUS_INCLUDE_PATH` to the active SDK's `usr/include/c++/v1` directory before
configuring. `xcrun --show-sdk-path` identifies that SDK. The MPC build guide
covers its separate ARM32/ARM64 toolchain.

## Install

Copy the complete `VoxShift.vst3` bundle into your user VST3 folder, then rescan
plugins in the DAW. On macOS this is `~/Library/Audio/Plug-Ins/VST3/`. Save your
project and close plugin instances before replacing an installed version.
The complete [installation guide](../docs/INSTALL.md) covers paths, updates and
troubleshooting. Local ad-hoc signing is not notarized public distribution.

## Validation and development

The adapter test checks all factory programs and IDs, edited-state recall,
malformed-state rejection, exact audio against the canonical wrapper over five
rates, four block sizes and mono/stereo buses, nonfinite-input handling,
silence tails and latency. It also checks bidirectional visible Link movement,
joint limits, legacy state migration/overflow, absence of double formant shifting,
actual desktop button actions and temporary host bypass without a latched control. It exercises the compiled
adapter directly. Loading the actual VST3 bundle in a host is a separate format
check; see [validation](../docs/VALIDATION.md).

The canonical DSP and presets remain in `plugins/VoxShift/src/`. The canonical wrapper owns controls and linked motion; desktop parameters read
those accepted values directly. Coupled host/editor notifications are published
on the message thread at 30 Hz. Preset selection and valid state restore also
notify the host's Program controller there, preserving any subsequent edits.
Ordinary control delivery assumes one serialized
external writer. The audio callback takes one bounded accepted Link snapshot
and retains its previous coherent pair if a control commit overlaps acquisition;
it never waits for the writer. Resets requested by state/program recall apply
at the next audio block. Ordinary processing uses fixed DSP buffers and introduces no
worker threads, allocation, locks or file I/O. Control automation is delivered
at the block boundaries supplied by the host; sample-accurate queue behavior
must be verified in each host. Preserve normalized Float transport and the
existing compiler arithmetic policy when changing this adapter.

For a whole-setting update, use a factory program or saved state. Independent
VST3 parameter queues can coalesce repeated values within one processing block.
A programmatic unlink/set-both/relink sequence therefore needs delivery barriers:
process the Link-off change first, apply Pitch and Formant while unlinked, then
deliver Link-on. Sending off and on before one callback does not establish an
ordered transaction. Controller feedback for coupled values also needs the
host's normal message loop; a headless host can display stale controller values
while the component already uses the accepted pair.

For contribution rules and APIs, read the [developer guide](../docs/DEVELOPMENT.md),
[contributor guide](../CONTRIBUTING.md) and [API index](../docs/API.md).

## License

VoxShift and the bundled MPC SDK use MIT terms. This VST3 also uses separately
licensed JUCE modules under AGPLv3 or an applicable commercial JUCE license.
[Third-party notices](THIRD_PARTY_NOTICES.md) and copies of the relevant notices
are included under `Contents/Resources/Content` in the Mac VST3 bundle.
