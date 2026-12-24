---
name: voxshift
description: Use and develop VoxShift for MPC and VST3, including builds, installation, parameter/state work, DSP Lab integration and audio or CPU qualification.
---

# VoxShift

Locate the actual VoxShift checkout before running commands. An installed skill
folder is not necessarily the source repository. Use the maintained
[documentation index](docs/README.md), [build guide](docs/BUILD.md) and
[installation guide](docs/INSTALL.md); built plugins need no Python or DSP Lab
on the audio device.

## Choose the relevant guide

- For controls, presets, Link and monitoring limits, read
  [the user guide](docs/USER_GUIDE.md).
- For source setup, native/ARM builds or VST3, read [build](docs/BUILD.md) and
  [DSP Lab setup](docs/DSP_LAB.md). Install the requirements into the interpreter
  used by the build and CMake. The two requirements files must select the same
  full published DSP Lab commit; verify `toolchain()['source_commit']`.
- For code, contribution and real-time rules, read
  [development](docs/DEVELOPMENT.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
- For control/state compatibility, native rendering and source APIs, read
  [the API index](docs/API.md). Use [renderer selection](docs/api/renderers.md)
  before changing a build's processing algorithm.
- For tested formats and remaining gates, read [validation](docs/VALIDATION.md).
  Historical studies keep their original source, policy, pin and failed cases.

## Keep reusable mechanisms in DSP Lab

Use DSP Lab for **any and all reusable infrastructure components**: signals,
host/process transport, file I/O, metrics, temporary audio, provenance,
scheduling, browser lifecycle, inspection wrappers, timing/statistics and
generic runtime DSP. Inspect the pinned APIs before adding plumbing. Extend
DSP Lab with explicit plugin-independent inputs when a mechanism is missing,
then integrate its published full commit and verify a fresh installation.
Do not vendor generic copies or add sibling-checkout fallbacks in VoxShift.

Keep vocal topology/tuning, parameter mappings, presets/state, firmware policy,
artwork/selectors, named fixtures and acceptance objectives in VoxShift. Keep
production precision, contraction/grouping, denormal/nonfinite behavior,
cadence, reset and latency semantics. A kernel equality result does not replace
the complete consumer, native/VST3 or hardware checks.

## Build and install deliberately

From a prepared checkout, `python BUILD_VOXSHIFT.py --native` builds the default
Studio verification library. The full build creates the MPC package;
`--desktop` adds MPC desktop. VST3 uses `desktop/CMakeLists.txt` and the pinned
JUCE version in the build guide. A native SDK library is not a VST3 bundle.

Studio remains the ordinary default. Explicit `--renderer rolling` selects one
phase-safe analysis feed with stereo audible output; `rolling-independent`
selects guided independent-note stereo. Neither adds a runtime quality control
or changes parameter IDs. Rolling has no fixed output queue, but current CPU,
transformed-response and listening gates do not qualify production promotion.
Read the current reports before changing that status.

Builds do not install plugins or restart applications. Follow the user's
existing authorization for an install; stage and verify the complete package
or VST3 bundle first. Preserve an installed version for rollback. Obtain a
fresh saved-project confirmation immediately before restarting the MPC app,
because edits may have changed since an earlier restart. Do not manufacture
another approval step for work already authorized.

## Define the comparison objective

Separate functional behavior, source preservation, reference similarity,
listening, UI behavior and device performance. A reference comparison need not
be bit-exact unless that is the declared objective. A behavior-preserving
refactor does require its established exact, unfitted same-platform cohort.

Freeze source/binary/shared-header/input identities, accepted controls, stereo
policy, rate/block pattern, lifecycle, preroll/tail, latency treatment and
thresholds before evaluating output. Keep raw levels and failures. Never fit
away gain, timing, phase or polarity, normalize one candidate, silently narrow
fixtures, or count inconclusive pitch windows as passes. Natural recordings do
not provide pitch/formant ground truth by themselves.

For common rolling, independent left/right notes are outside the one-voice
contract. Retain the original independent-note result as false when it fails;
use separately declared coherent-source stereo checks. Zero queued samples,
pitch acquisition, model age, transformed response, callback compute and
physical monitoring delay are different quantities. Measure actual callback
cost against `frames/sampleRate`, retain outliers and distinguish standalone
SDK/device probes from the installed MPC application's scheduler.

Private vocal inputs and renders in the current campaign stay on this Mac.
Copy SD-card source recordings locally before reading them. Respect development
and reserved-validation partitions; never transfer private audio to the MPC,
network or Git. Use generated synthetic inputs for device checks. Keep scalar,
privacy-filtered evidence in the repository and full audio locally.

## Preserve product contracts

Preserve all thirteen native parameter IDs/order, seven programs, native/VST3
identities and accepted saved-state formats. Link snaps Formant to Pitch and
mirrors the exact same accepted Float from either gesture. Keep legacy static
offset migration separate from interactive setters and bulk restores.

User-facing docs explain the plugin's purpose, supported formats, screenshot
and linked guides. Do not name the comparison effect in user-facing docs or
describe visible skin materials. Preserve the approved artwork/cache and verify
actual firmware controls separately from a browser preview.

Keep this skill with a stable source checkout or a complete instruction
snapshot, not a temporary experiment worktree. Update its linked guides when
maintained APIs or build choices change.
