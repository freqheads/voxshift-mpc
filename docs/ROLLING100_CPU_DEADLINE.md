# Rolling renderer CPU and callback deadline protocol

Worker070 prepares a prospective comparison of actual native SDK
`processReplacing` callbacks. No CPU or deadline result is claimed until a
separate, source/binary/case-bound quiet window executes the plan. Main,
production defaults, installed plugins and the DSP Lab pin remain unchanged.

The initial variants are Studio with confirmed FixedStudio routing and
Agent063's natural-envelope rolling profile. Both use the exact archived063
source tree, including rolling core SHA-256
`39a30e2285d9ccdb1139c0a2e1738f6843b549a0cecd024c3895222e5a91f5a9`.
An independently frozen stereo revision can enter a fresh plan as another
explicit rolling variant. Timings do not qualify its sound or stereo behavior.

## Existing mechanisms and boundary

The harness first inspected DSP Lab's `benchmark.hpp`, `benchmark.py`,
`provenance`, `capture`, `hosts`, and `workspace`; VoxShift's `cpu20`,
`pitch_guard_cpu`, `realtime_native` and ARM064 adapters; and the SDK host,
Builder and Remote. The installed immutable package is
`c9708385e89e8054c9dfe0c6010d3214826f5036` (`1.2.0.dev12`).

Each callback uses the existing shared
`dsp_lab::benchmark::measure_batch(callback,0,1)`. DSP Lab also supplies AB/BA
ordering, paired batch summaries, hashing, atomic report writes and disposable
local audio storage. NumPy supplies percentile calculation. The SDK supplies
native loading/lifecycle, compilation and SSH. The frozen064 plugin-specific
synthetic fixture supplies the harmonic source. No parallel timer, host,
generic signal generator, transport or percentile implementation is added.

The new adapter owns VoxShift settings, fixture composition, controls, source
selection and acceptance/reporting policy. Research libraries expose the
existing suspended-only v2 observer alongside `VSTPluginMain`; this change is
limited to their copied linker export map. SDK release arithmetic and `-O2`
remain recorded and unchanged. No shared mechanism or consumer pin is changed.

## Declared cohort and measurements

The complete matrix contains 160 cells:

| Dimension | Values |
| --- | --- |
| Rate, Hz | 44,100; 48,000; 96,000; 192,000 |
| Actual callback, frames | 32; 64; 128; 512 |
| Source/workload | Harmonic65/110/220/800Hz; silence; Drive100% at110Hz; AM110Hz;110→220Hz note event; callback-quarter control events; independent110/220Hz stereo |
| Warmup | One0.7s synthetic source cycle, rounded upward to callbacks |
| Measured callbacks | At least1,024 and at least1.4s of simulated input |
| Paired runs | Six alternating AB/BA pairs by default; explicit even count≥2 in a frozen plan |

The SDK prepares a capacity of `max(128, callback)`. The32/64-frame rows
therefore measure actual variable-size callbacks with128-frame prepared
capacity. They do not establish that the MPC offers32/64-frame hardware
buffer settings. The callback deadline uses the actual size: `block/Fs`.

Input/output/timing storage is preallocated and initialized before warmup.
Output pointers address the final planar output arrays directly. The measured
interval contains one actual plugin callback plus shared timer/fence/call
overhead. Setup, fixture generation, allocation by the adapter, event setters,
CPU-core lookup, output checks, hashes, JSON, disk and network I/O occur outside
that interval. Plugin-internal allocation freedom is a separate audit.

The raw record retains every callback's wall seconds, process-CPU seconds,
and executing Linux CPU ID before/after. Summaries use NumPy's explicit
`method="linear"` p50/p95/p99/max, retain zero CPU-clock readings and all
outliers, and report observed wall-budget exceedances and maximum
`wall/(block/Fs)`. Process-CPU readings include the surrounding wall-clock
calls. No timer overhead is subtracted. Process scheduling, preemption and
core migration remain observable rather than being filtered away.

Each variant first performs an untimed, fresh-instance execution of the same
warmup and complete measured sequence. Every subsequent timed run must
reproduce its own complete input/output hashes, normalized controls, suspended
observer, peak, energy and latency exactly. Studio and rolling outputs need
not match each other: this is a timing-comparability check, not sound parity.
Raw levels, silence, startup, events and tails remain present; no gain, delay,
phase, polarity or normalization is fitted.

Only synthetic voice-like material enters this protocol. It does not provide
actual vocal quality or private-vocal CPU evidence. No synthetic result
establishes listening acceptance, a universal transformed response below5ms,
physical monitoring latency, or the MPC application's scheduling behavior.

## Freeze and build

Use the immutable interpreter and fresh directories. Preparation does not
load or time a plugin. Supply a JSON array of variants, with one Studio and
one or more rolling snapshots. Every rolling settings JSON must explicitly
contain the complete native-adapter whitelist:

```json
[
  {"id":"studio063","kind":"studio","source":"/absolute/frozen063/source"},
  {"id":"rolling063","kind":"rolling","source":"/absolute/frozen063/source",
   "settings":"/absolute/complete-settings063.json"}
]
```

```sh
PYTHON=/private/tmp/voxshift-rolling100-spline-pin-env/bin/python
"$PYTHON" comparison/rolling100_cpu_deadline.py prepare \
  --variants /absolute/variants.json \
  --functional-signal /private/tmp/voxshift-rolling100-064/freeze001/signal.cpp \
  --output /private/tmp/NEW-CPU-FREEZE
"$PYTHON" comparison/rolling100_cpu_deadline.py build \
  --freeze /private/tmp/NEW-CPU-FREEZE/freeze.json \
  --zig /absolute/python-containing-ziglang0.13.0 \
  --output /private/tmp/NEW-CPU-BUILD
"$PYTHON" comparison/rolling100_cpu_deadline.py plan \
  --build /private/tmp/NEW-CPU-BUILD/build.json \
  --output /private/tmp/NEW-CPU-PLAN.json
```

Builds run serially after coordination with other local workers. Native and
ARM64 test libraries and a native/ARM64 SDK-host executable are produced; no
plugin is installed or activated. `--targets native` prepares only the Mac
artifacts. Preparation archives source/settings/SDK/host/adapters and hashes
all shared headers before compilation. Build manifests retain compiler argv,
return codes and binary SHA-256 identities. Every phase revalidates its inputs.

An explicitly smaller prospective plan can select cells with repeated
`--case-id`, for example `--case-id 48000-128-harmonic110`. This declares a
subset before timing and does not qualify omitted cells. Existing plans and
raw measurements must remain immutable when adding a later stereo profile.

## Authorized execution

The root coordinator can authorize the already requested measurement without
another user permission round. It must first arrange a serial quiet window
and write a separate JSON record binding the exact final plan:

```json
{
  "schema":"voxshift-rolling100-cpu-deadline-authorization-v1",
  "approved":true,
  "plan_sha256":"EXACT_FINAL_PLAN_FILE_SHA256",
  "target":"device",
  "host":"192.168.1.20",
  "quiet_window":"Root coordinated; other builds/renders stopped",
  "expires_unix":0
}
```

Set a finite future expiry; the example's0 intentionally authorizes nothing.
For a Mac-only run, set `target` to`native` and `host` to`null`. Expired,
wrong-plan, wrong-host and wrong-target approvals fail before timing; the
authorization is rechecked before every process. No command automatically
acquires permission or starts a benchmark after preparing a plan.

```sh
"$PYTHON" comparison/rolling100_cpu_deadline.py run \
  --plan /private/tmp/NEW-CPU-PLAN.json \
  --authorization /absolute/root-authorization.json \
  --target device --host 192.168.1.20 \
  --output /private/tmp/NEW-MPC-CPU-RESULT
```

The device uses the SDK Remote with strict verification against the user's
existing known host key. Only synthetic test executables/libraries enter an
owned remote temporary directory. Synthetic inputs are generated there;
synthetic input/output hashes are calculated there. Only scalar JSON, timing
arrays and metadata return over SSH: no audio travels over the network.
Successful execution removes only its exact test binaries/payloads and the
empty owned directory. On failure it records and retains that directory.

The process inherits normal scheduling. No priority, affinity, governor,
service, application, project or audio-device setting is changed. Read-only
metadata records architecture, CPU parts, load, app activity and CPU policies;
the known MPC has Cortex-A55 CPUs0–3 and Cortex-A76 CPUs4–7. A scheduling
migration stays in its raw result. This executes actual native SDK callbacks
inside a temporary standalone host, not inside the MPC audio application.

Compact preparation status is recorded in
[cpu-deadline070.json](../evidence/rolling100/cpu-deadline070.json). The local
artifact root is `/private/tmp/voxshift-rolling100-070`. No timed results have
been authorized or produced by worker070's preparation task.
