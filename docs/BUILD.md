# Build VoxShift from source

Use this guide to build the MPC plugin, a native verification library, or the
VST3 desktop plugin. For an existing package, start with [installation](INSTALL.md).
Building does not install a plugin or restart your audio application.
Ordinary builds contain fixed Studio and adaptive rolling engines. Live off
selects Studio; Live on selects rolling with zero fixed output buffering.
Rolling-only development builds require an explicit build choice.

## Set up the source and tools

You need Git, Python 3.9 or later, and a C++ compiler. On macOS, install Xcode
Command Line Tools with `xcode-select --install`. VST3 builds also need CMake
3.22 or later and a JUCE 8.0.12 source checkout.

```sh
git clone https://github.com/freqheads/voxshift-mpc.git
cd voxshift-mpc
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-build.txt -r requirements-dsp-lab.txt
```

On Windows, use `py -m venv .venv` and activate with
`.venv\Scripts\Activate.ps1`. The MPC build requirements provide Zig 0.13.0 for
ARM cross-compilation. The required MPC SDK snapshot is already included under
`framework/` and `scripts/`; a second SDK checkout is unnecessary.

The plugin version is in [`plugins/VoxShift/plugin.json`](../plugins/VoxShift/plugin.json).
The root `VERSION` describes the bundled SDK, not the VoxShift product version.
[`SDK_REVISION.txt`](../SDK_REVISION.txt) records the SDK source and local extensions.

## Build the MPC package

From the repository root, with the environment active:

```sh
python BUILD_VOXSHIFT.py
```

This generates the skin, compiles native and ARM32/ARM64 libraries, validates
the package, runs host and signal checks, and creates a preview and installable
ZIP. The package is:

```text
plugins/VoxShift/dist/voxshift-0.2.1-mpc.zip
```

Keep the complete `FreqHeads - VST - VoxShift` folder together when installing.
Follow the [MPC installation guide](INSTALL.md#mpc-standalone) or `INSTALL.txt`
inside the generated ZIP. The source ZIP is not an installable plugin package.

## Run native checks without ARM packaging

```sh
python BUILD_VOXSHIFT.py --native
```

This uses the local GCC/Clang-style compiler and produces a host-test library:

| Computer | Library |
| --- | --- |
| macOS | `plugins/VoxShift/build/native/voxshift.dylib` |
| Linux | `plugins/VoxShift/build/native/voxshift.so` |
| Windows | `plugins/VoxShift/build/native/voxshift.dll` |

The native library is a development input for the SDK host. It is not a VST3
bundle. On Windows, use the full Zig build if a compatible local compiler is
unavailable.

## Experimental rolling builds

Use a separate checkout or preserve separately named artifacts when comparing
renderers: the build script replaces the native test library at its normal
output path. These are development previews, not a production-default change.

| Build choice | Pitch analysis and stereo policy |
| --- | --- |
| `studio` (default) | Runtime Live switch: fixed Studio when off, common adaptive rolling when on. |
| `rolling` | One phase-safe mono analysis feed for a stereo recording of the same voice; both audible channels remain stereo. |
| `rolling-independent` | Guided composition with local trackers for different left/right notes; higher compute and storage costs. |

```sh
python BUILD_VOXSHIFT.py --native --renderer rolling
python BUILD_VOXSHIFT.py --native --renderer rolling-independent
```

Both rolling builds have zero fixed output buffering. Pitch acquisition, past
model history, transformed-feature response and host/device latency remain
separate quantities. Current MPC callback measurements miss their deadline;
these records do not establish zero misses or universal sound quality for Live
processing. Studio remains selected by default. The common
tracker also cannot claim independent left/right-note tracking. Its original
independent-note criterion remains recorded as false, outside the declared
common-source contract.

For an experimental common-tracker VST3, use the VST3 command below with a
separate build directory and add `-DVOXSHIFT_STUDIO_RENDERER=OFF`. Add
`-DVOXSHIFT_GUIDED_STEREO_RENDERER=ON` as well for independent guided stereo.
Do not reuse a CMake cache containing a different renderer selection.
The [renderer API](api/renderers.md) documents definitions, lifecycle and
qualification; the [desktop guide](../desktop/README.md) covers exported-host
checks. Studio-only formant research models require `--renderer studio`.

### Explicit rolling runtime profiles

The native/MPC script accepts `--runtime-profile` for these development
compositions. Non-strict choices require the explicit common `--renderer rolling`.
They add no audio parameter, preset or runtime quality menu.

| Choice | Numeric profile | Additional composition |
| --- | ---: | --- |
| `strict` | 0 | Original selected-renderer arithmetic |
| `eager` | 1 | Public eager Neumaier tracker and certified float history |
| `deferred8` | 2 | Public deferred8 tracker and certified float history |
| `cached-double` | 3 | Double FIR basis cache |
| `cached-float` | 4 | Float FIR basis cache; a memory tradeoff with measured CPU regression |
| `paired-double` | 3 | Double cache plus paired double FFT |
| `paired-session` | 3 | Paired double FFT plus transactional cache read session |
| `paired-periodic` | 3 | Certified stereo periodic reads; measured CPU regression |

```sh
python BUILD_VOXSHIFT.py --native --renderer rolling --runtime-profile paired-session
python BUILD_VOXSHIFT.py --native --renderer rolling --runtime-profile paired-session --print-build-policy
```

`--print-build-policy` only prints the request; it performs no skin generation,
build or audio processing. Actual explicit-profile builds first require the
same installed full DSP Lab pin in both requirements files and the required
public headers/API. An older pin without ReadSession fails before generation
or compilation. There is no source-checkout or older-policy fallback.

Explicit native/MPC builds write `plugins/VoxShift/build/runtime-build-policy.json`
with requested definitions, the always-built native verification artifact hash and installed shared-header/pin
provenance. Pre-existing ARM/MPC desktop files are not included. It is labeled **requested settings, not compiled-policy verification**.
Use actual compiler macro, dependency and class/IR receipts when verifying the
compiled backend or floating-point recipe. The selector adds no contraction or
fast-math override. Ordinary builds without this option retain Studio/profile0
and the original compiler definitions for both runtime-selectable engines.
All these additional rolling profiles remain opt-in:
current 65Hz device workloads still fail the fixed44100Hz/128-frame deadline,
and queue length does not establish acquisition, transformed-response or
physical monitoring latency.

For VST3 the corresponding cache string is `-DVOXSHIFT_RUNTIME_POLICY=paired-session`,
together with `-DVOXSHIFT_STUDIO_RENDERER=OFF` in a fresh build directory. Both
the plugin and adapter test receive the same definitions. CMake writes
`runtime-build-policy-<configuration>.json` as a requested-settings receipt
outside the bundle. Non-strict policies reject an explicit replacement processor,
guided stereo or Studio, rather than compiling an ineffective combination.

For the exact source and compiler selections used by the latest installed
MPC rolling trial, see [latest rolling build](LATEST_ROLLING_BUILD.md). It
includes the optional heap-staged loading repair; it is distinct from the
ordinary Studio build and the unqualified pitch-selector experiments.

## Build for MPC desktop

```sh
python BUILD_VOXSHIFT.py --desktop
```

This adds this computer's MPC desktop binary to the ARM build. MPC desktop
3.10.2 or later is required. On macOS, local builds receive an ad-hoc signature;
public distribution has separate signing requirements. See
[installation](INSTALL.md#mpc-desktop) for the destination and rescan procedure.
The MPC desktop format and VST3 are separate builds.

## Build VST3

Obtain the tested JUCE source version next to this checkout:

```sh
git clone --branch 8.0.12 --depth 1 https://github.com/juce-framework/JUCE.git ../JUCE
cmake -S desktop -B desktop/build \
  -DJUCE_DIR="$PWD/../JUCE" \
  -DPython3_EXECUTABLE="$PWD/.venv/bin/python" \
  -DCMAKE_BUILD_TYPE=Release
cmake --build desktop/build --config Release --target VoxShift_VST3 VoxShiftAdapterTests --parallel 2
ctest --test-dir desktop/build -C Release --output-on-failure
```

Use an absolute `JUCE_DIR` if JUCE is elsewhere. On Windows, give
`Python3_EXECUTABLE` the full path to `.venv\Scripts\python.exe`.
CMake uses that interpreter to find the pinned DSP Lab C++ headers.

The adapter test compares the wrapped processor with the canonical native
processor and checks controls, programs and state. A successful adapter test is
separate from loading the exported VST3 bundle in a host. To check that exported
bundle against the actual native library after building both formats, run:

```sh
python -m unittest discover -s tests -p test_vst3_host.py -v
```

This check explicitly skips when either artifact or the host dependency is
unavailable; a skip is not VST3 acceptance. Its bounded controller-feedback case
opens and automatically closes one plugin editor window, so run it in a GUI
session. The actual audio renders remain offline.

The resulting bundle is:

```text
desktop/build/VoxShift_artefacts/Release/VST3/VoxShift.vst3
```

The initial qualified source-build path is macOS. Other operating systems and
CPU architectures need their own build and host validation; availability of a
CMake generator is not evidence that a distributed binary exists. See the
[desktop guide](../desktop/README.md) for the current build options and
[VST3 installation](INSTALL.md#vst3) for copying the bundle into your host's
plugin location. The build does not copy it there automatically.

VoxShift source is MIT licensed. JUCE is separately licensed; review its
licensing terms for your intended use and distribution. An ad-hoc local macOS
signature is not a notarized public distribution signature.

## Check a change

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s mpc-skin/tests -v
python -m dsp_lab check-no-audio --repo .
```

Some archived checks need explicitly retained historical binaries or prepared
research models. A skipped historical-binary check does not establish format
or device acceptance. Use the relevant native/VST3 checks for an adapter change
and an actual MPC trial for device behavior. The [developer guide](DEVELOPMENT.md)
explains the validation layers and optional research-model builds.

## Troubleshooting

- **DSP Lab cannot be imported:** activate the environment used by the build and
  install both requirements files there. See [DSP Lab setup](DSP_LAB.md).
- **A compiler or Zig is missing:** install the prerequisites above. Keep the
  pinned Zig version for reproducible ARM builds; the SDK also accepts an
  explicit compiler through `scripts/build.py --help`.
- **CMake cannot find JUCE:** `JUCE_DIR` must name the JUCE source checkout,
  containing its own `CMakeLists.txt`, not an installed plugin folder.
- **The host does not list the plugin:** first check that you built the intended
  format, copied the whole package or bundle, and rescanned the appropriate host.
  Follow [installation troubleshooting](INSTALL.md#troubleshooting).

Return to [all documentation](README.md).
