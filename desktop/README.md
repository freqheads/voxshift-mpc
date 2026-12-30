# VoxShift VST3

Use VoxShift in a VST3 host for low vocal doubles, bright octave layers,
chromatic hard-tune effects and robotic hooks. Shift Pitch and Formant
independently, add saturation with Drive, and blend the result with the original.
The VST3 uses the same processing and seven factory programs as MPC. It supports
mono or stereo vocal tracks; MIDI control is not supported.

Mono input/output layouts use one processing lane. Stereo layouts preserve
left and right through the effect, dry blend and Bypass. Choose the layout in
your host; a mono recording placed on a stereo bus still uses stereo processing.
Changing layouts requires host preparation and clears processing history.

The eight automation IDs are `output`, `pitch`, `formant`, `link`, `mode`,
`drive`, `mix` and `bypass`. Enabling Link keeps Pitch in place and snaps Formant
to it. Moving either linked knob sets both to the same value across −12…+12
semitones. Turning Link off leaves both positions unchanged.

The default **Live off** setting uses the fixed Studio engine and reports 2,048
samples in every mode, including dry Mix and Bypass. **Live on** selects the
adaptive rolling engine with zero fixed output buffering for all Pitch/Formant
settings and tuning modes. Pitch acquisition, host buffers and converters still
add separate response time. Choose Live before playback: a mode change resets
the incoming engine at a processing boundary and can click or interrupt an attack.
The switch is saved with the project; older projects without it open with Live
off. Existing version 4 projects saved with Live on now select adaptive rolling
instead of the earlier neutral-only immediate path. Hosts control when their
latency compensation updates.
Save edited controls in the DAW project or a host preset. Desktop state and MPC
project chunks are separate formats. Current desktop state is version 4.

Older linked states retain their saved static sound, with both knobs displaying
Pitch. The first changed linked knob gesture or real Link-off transition clears
the compatibility offset. Identical host echoes preserve it. A nonzero imported
offset is identified by the **Legacy Formant Target** readout. Historical linked
automation can require re-recording because the control interaction has changed.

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

## Experimental processor builds

Normal builds contain Studio and common adaptive rolling processing, selected
by Live. They start in Studio with Live off. The canonical wrapper also supports
these explicit rolling-only development selections:

| CMake options | Renderer |
| --- | --- |
| Defaults | Live off: Studio, 2,048 samples; Live on: common adaptive rolling, zero fixed queue |
| `-DVOXSHIFT_STUDIO_RENDERER=OFF` | Common rolling tracker with stereo audio output |
| `-DVOXSHIFT_STUDIO_RENDERER=OFF -DVOXSHIFT_GUIDED_STEREO_RENDERER=ON` | Guided independent-note stereo rolling |

Use a separate build directory and the same JUCE/Python arguments shown above.
The common tracker is for a stereo recording of one voice; it cannot claim
independent left/right-note tracking. Both rolling builds physically omit the
fixed output queue, but current MPC callback timing and sound qualification do
not support a production-default promotion. See
[renderer contracts](../docs/api/renderers.md) and
[current validation](../docs/VALIDATION.md#experimental-rolling-builds).

`VOXSHIFT_RUNTIME_POLICY` selects an explicit common-rolling development
composition: `strict` (default), `eager`, `deferred8`, `cached-double`,
`cached-float`, `paired-double`, `paired-session` or `paired-periodic`. Non-strict policies require
`VOXSHIFT_STUDIO_RENDERER=OFF` and guided stereo OFF. `paired-double` maps to
numeric profile3 plus the paired-double flag; `paired-session` adds its cache
session flag. Neither creates a new numeric profile or changes controls/state.
`paired-periodic` also enables certified stereo table reads. It preserves the
tested output but regresses measured MPC CPU and remains an experimental choice.
The float-cache policy saves cache storage but regressed CPU in its measured
cohort. Current 65Hz callbacks still fail admission for the paired/session builds.

The pinned DSP Lab package must provide the selected public APIs; an old pin
without ReadSession fails configuration. CMake passes the same definitions to
the plugin and adapter tests and writes a requested-only
`runtime-build-policy-<configuration>.json` outside the VST3 bundle. It does not
claim to inspect the compiled backend. See the [full build mapping](../docs/BUILD.md#explicit-rolling-runtime-profiles)
for native/MPC flags, metadata scope and remaining qualification gates.

`VOXSHIFT_PROCESSOR_SOURCE` is an optional CMake `FILEPATH`. Leave it empty for
the canonical selected processor (Studio with default options). An explicit path must name an existing
compatible VoxShift wrapper source; invalid paths fail configuration. Both the
adapter and its independent native test instance include that exact file.
There is no automatic source substitution. In a normal build, Live selects the
fixed Studio or adaptive rolling engine. Explicit rolling-only and frozen
processor builds retain their own declared capabilities.

For a frozen candidate generated by
[`comparison/realtime_native.py`](../comparison/realtime_native.py), use a
separate build directory and its generated wrapper:

```sh
cmake -S desktop -B desktop/build-realtime \
  -DJUCE_DIR=/path/to/JUCE \
  -DPython3_EXECUTABLE="$PWD/.venv/bin/python" \
  -DVOXSHIFT_PROCESSOR_SOURCE="$PWD/measurements/realtime-native-001/native/project/src/VoxShift.cpp" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build desktop/build-realtime --config Release \
  --target VoxShift_VST3 VoxShiftAdapterTests --parallel 2
ctest --test-dir desktop/build-realtime -C Release --output-on-failure
```

The adapter publishes the canonical processor's applied latency from its
message-thread timer. Normal builds report2,048 samples with Live off and0
with Live on; host compensation can update asynchronously. A frozen R4 wrapper
reports zero queued samples; this
does not establish zero transformed-audio response time. An unspecified native
tail retains the existing conservative 2,048-sample tail estimate. Hosts still
apply their own buffers and latency treatment.

Default builds retain the Studio-specific 2,048-sample and internal Studio
engine sound checks. Canonical rolling and explicit processor builds run exact selected-native versus
adapter comparisons, state, controls, automation and editor checks; their logs
separately identify the Studio-only internal-engine legacy sound oracles as
inapplicable. Loading the exported bundle and comparing it with the matching
actual native library is an additional format check. A build or adapter pass
does not establish the experimental renderer's sound quality, physical latency
or hardware performance. See the [renderer experiment](../docs/REALTIME_RENDERER.md).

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
equal endpoint values, legacy state migration/overflow, absence of double formant shifting,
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
