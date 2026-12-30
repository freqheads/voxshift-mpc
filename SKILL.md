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

## Clean up completed runs

Disk cleanup is part of completing every test, measurement and experiment.
Remove owned temporary artifacts as soon as the corresponding case or batch
finishes, including failed or interrupted attempts after saving their useful
failure evidence. Do not leave cleanup for another conversation or keep scratch
indefinitely for possible future reuse.

Before deleting scratch, save concise durable findings, including failures,
small scalar metrics/raw timing pairs needed to support claims, commands,
settings, seeds and source/input/artifact hashes. Preserve unique source changes
as maintained code or reproducible patches; reusable changes belong in DSP Lab.
Consolidate redundant logs and worker dumps instead of keeping entire scratch
trees. Reports must distinguish retained evidence from deleted temporary paths.

Use DSP Lab-owned workspaces and existing cleanup mechanisms; clean one case at
a time and use context managers or finally blocks so failures also release
files. Remove generated renders/audio, reference captures, sample arrays,
intermediates, disposable test hosts/binaries, object files, build/compiler
caches and experiment copies/worktrees once no active job needs them and unique
changes are saved. Recreate disposable artifacts from the retained recipe when
needed again. Do not add plugin-local generic cleanup infrastructure.

Delete only verified, owned scratch. Preserve Git stores, maintained source and
fixtures, user-provided originals, licensed/private source resources, active
work and explicitly retained release/rollback packages. Keep generated bulk data
only when the user requests retention or an established regression fixture
requires it; identify that reason and path. Never sweep shared temporary roots,
other agents' work, installed plugins or device files outside the existing
authorized scope. Verify cleanup actually completed and report any leftovers
and their reason instead of silently treating them as removed.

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

Normal builds contain fixed Studio and canonical common rolling engines.
The existing non-automatable Live control selects Studio when off, the default,
and adaptive rolling with zero fixed output buffering when on, including shifted
Pitch/Formant and Quantize/Robot. Prepare both outside audio for the same rate
and host channel layout; only the selected engine ticks. Consume a Live change
once per block, reset the incoming prepared engine and make the direct timeline
handoff. Do not add callback allocation, worker creation, hidden second-engine
processing or a delayed/current-audio crossfade. Switching during sound can
click or interrupt an attack; recommend choosing Live before playback.

Vendor API2 identifies this engine selection. Historical API1 `AdaptiveNeutral`
was neutral-only and is not evidence about shifted Live processing. Preserve
native Live index 13/VST3 index 8 and state shapes: existing v4 Live-on sessions
now select rolling; states without Live still restore off. This semantic
change is intentional. Keep accepted state/control and actual engine observations
alongside every new comparison.

Explicit `--renderer rolling` selects a rolling-only build with one phase-safe
analysis feed and stereo audible output; `rolling-independent` selects guided
independent-note stereo. These build choices do not reinterpret Live or add
parameter IDs. Preserve their historical qualification records. Rolling has no
fixed output queue, but current CPU, transformed-response and listening failures
remain unresolved. Runtime availability does not establish zero physical delay,
zero misses or universal sound quality.

The optional [blocked pitch tracker](docs/BLOCKED_PITCH_BACKEND.md) uses the
distinct DSP Lab `BlockedRollingYin8` class through consumer selector 6. It
deliberately changes accumulation order; do not invent old backend/replay ABI
traits or infer lower acquisition delay from grouped bookkeeping. Preserve
its numerical, complete-consumer and cold-inclusive callback gates.

For analysis-thread experiments, use DSP Lab's optional bounded-worker and
SPSC APIs. Keep audio rendering on the callback unless a separately measured
queue delay is acceptable. Worker setup/start/stop/join require suspended
callback roles; SDK prepare/reset may occur lazily inside processing and are
not safe places to create or join a thread. Transfer owned samples and detached
results with source indices and monotonic reset epochs, enforce result expiry,
and report drops, gaps, coverage, age and whole-process CPU alongside callback
cost. A shorter callback with unavailable pitch evidence is not a quality pass.
Record CPU IDs and scheduling exposure when comparing device timings; unequal
placement is a confound, not evidence of an algorithmic speedup. Preserve every
miss in the declared admission gate.

Qualify callback performance under the user's representative concurrent project
load, including other tracks, instruments, effects and multiple instances when
applicable. A standalone probe does not establish the installed project's
capacity or scheduler behavior. Keep callback cost, worker-ready deadlines,
missing/stale audio, whole-process CPU and competing-job delivery visible. A
short callback is not a pass when a worker misses its playout deadline. CPU
affinity constrains eligible execution; it does not reserve a core or add CPU
capacity. Avoid placing every instance on the same first eligible core, and do
not change a host-owned callback thread's placement as an incidental effect.

The [Opt40 study](docs/ROLLING_OPT40.md) retains exact native/ARM output and its
failed callback gates. Its agreement-value cache remains opt-in. The separate
[whole-block worker assessment](research/blocked-pitch/opt40/WHOLE_BLOCK_WORKER_ASSESSMENT.md)
proposes 128 queued frames (2.902494 ms at 44.1 kHz), not a production feature.
Any queued worker must report its actual fixed delay and retain every missing
output as a failure; do not hide misses through waits, rescue processing or an
undeclared deeper queue.

The optional [aggregate evidence cache](docs/ROLLING_EVIDENCE_CACHE.md) remains
default off. Preserve exact candidate-expiry boundaries, per-sample evidence
ages and the original public update predicate when caching this policy.
Its exact synthetic/natural output checks are separate from its mixed,
uncontrolled shared-host CPU observations; those ratios do not authorize
default promotion or establish MPC deadlines or a pulsing repair.

The maintained adaptive [upper-bound interpolation correction](docs/ROLLING_YIN_BOUNDARY.md)
extends only the already-selected first lag's lower displacement toward the
physical 1,000 Hz period. Preserve integer ranking, confidence and provider
curves; keep unavailable results visible. Its qualified endpoint accuracy is
separate from unresolved harmonic errors, listening and callback deadlines.

The optional [hybrid analysis experiment](docs/ROLLING_HYBRID37.md) keeps fast
crossings local and transfers every full-range estimate with source clocks.
Its same-sample test oracle matches complete output, but actual asynchronous
delivery currently fails signal-quality gates. Do not promote it from component
timings or exact own-run replay alone. Flush owned partial input at the real
callback end after resets; never pad or advance its source clock. Native worker
lifecycle diagnostics include a sticky lifetime violation count (`VxPw`, value3)
which must be zero on a fresh qualification instance, even when readiness later
recovers. Test-only synchronous oracle/replay paths are not asynchronous CPU
results.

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
privacy-filtered evidence in the repository; generated full audio is local
temporary scratch and is cleaned up after its run.

## Preserve product contracts

Preserve the thirteen original native parameter IDs/order and the appended
`live` parameter at index 13 (fourteen parameters total), seven programs,
native/VST3 identities and accepted saved-state formats. Link snaps Formant to Pitch and
mirrors the exact same accepted Float from either gesture. Keep legacy static
offset migration separate from interactive setters and bulk restores.

User-facing docs explain the plugin's purpose, supported formats, screenshot
and linked guides. Do not name the comparison effect in user-facing docs or
describe visible skin materials. Preserve the approved artwork/cache and verify
actual firmware controls separately from a browser preview.

VST3 mono/mono buses prepare one actual DSP lane; stereo/stereo buses retain
separate channels. Native MPC keeps its SDK two-input/two-output declaration.
Host layout is setup state, not a parameter or preset field; re-prepare on
layout changes and never infer mono from equal audio samples. Core preparation
accepts only channel counts 1 or 2, with 2 the compatibility default. Mono
consumes left and mirrors audible output/stems; it must skip the second heavy
processing lane. In guided mono, only the common engine runs and its diagnostics
are authoritative; inactive stereo lanes are not current observations. Prepare
and reset all three guided owners even in mono so their monotonic reset epochs
remain synchronized across later layout changes; inactive lanes do no per-frame
work.

The optional two-wide source cache can borrow the same mono history in both
SIMD slots using the shared duplicate-const-borrow contract. Do not mistake a
template's tap-count argument for a channel-count argument or silently replace
its arithmetic. Ordinary mono transforms and paired stereo transforms need
complete consumer checks with declared numerical limits; mono alone establishes
neither a 50% CPU gain nor an audible pulsing/deadline repair.

Keep this skill with a stable source checkout or a complete instruction
snapshot, not a temporary experiment worktree. Update its linked guides when
maintained APIs or build choices change.
