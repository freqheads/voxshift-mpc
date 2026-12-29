# Callback-context observation: source-only feasibility

This assessment performs no device query, attachment, target execution, restart,
kernel change or plugin modification. Inventory41 is explanatory metadata:
it does not identify an actual VoxShift callback TID or callback `nFrames`.
No conclusion about whether a worker is needed follows from its task groups.

## Existing shared and SDK capabilities

The inspected published DSP Lab is a78841f89c93baeea496ae19b5ce8a5354c995ee.
`dsp_lab/inspection.py:8` provides
`inspect_binary(path, mode='symbols', tool=None)`, accepting `symbols` or
`disassemble`. It runs a local nm/objdump-compatible executable, returns its
exact command, target digest and text, and leaves architecture interpretation
to the consumer. It is static file inspection. `docs/USAGE.md:112-131` documents
that interface and generic workspace-wrapped commands, explicitly saying DSP
Lab does not attach automatically to processes or prescribe target addresses.

`runtime_thread_observation.hpp:136` provides in-process
`dsp_lab::profile::observe_current_thread()`. Line 144 provides
`observe_linux_thread_schedule(observed_tid)` for a worker to query the policy,
priority and affinity of a TID already observed at an actual callback boundary.
These are read-only OS queries with diagnostic overhead and non-atomic fields;
they cannot add instrumentation to an already installed ELF without new code.

Frozen SDK `mpc_remote.py:525/545` provides `Remote.run/close` transport, not a
perf/uprobe attachment or probe-cleanup lifecycle. The consumer's existing
`comparison/rolling100_arm_functional.py:335` VerifiedRemote subclass supplies
the reviewed SSH policy and remains the transport to reuse. No live perf,
uprobe or attached-probe ownership API was found in the inspected installed
package, setup-stack shared source/docs or frozen SDK. Generic command execution
is not a substitute for bounded probe ownership and verified cleanup.

## Owned installed535 rollback: static candidate sites

The local rollback ZIP and both ELF members match the historical recovery
receipt. They were inspected in memory without extracting a target binary or
running it. Both ELFs are stripped, without `.symtab`; `VSTPluginMain` is exported
but the process callback is not. The audit traced the callback-pointer store in
the `VSTPluginMain` construction path, rather than guessing a symbol address.

| Member | SHA-256 | Bytes | Callback VA | File offset |
| --- | --- | ---: | ---: | ---: |
| `VST/voxshift-arm64.so` | `313b9c11dc3b8ffca0bdb04682019ad24d0138f19afceccf30461c88c8db571a` | 416904 | `0x2ff20` | `0x1ff20` |
| `VST/voxshift-arm32.so` | `53dbacde069a813c442a263fe382015d3faa8d67fa3cfb00299f8939888b8b50` | 223168 | `0x1be20` | `0xbe20` |

Frozen `mpc_plugin.h:1075` defines
`processReplacing(AEffect*, float**, float**, VstInt32 frames)` and the ABI
header defines the fourth frame-count argument as signed 32-bit. At the located
entry ARM64 first compares `w3` with 1 and ARM32 compares `r3` with 1, before the
object load and internal-process branch. These are static candidate observation
sites, not evidence that either image is currently mapped or called. ASLR
virtual addresses are not uprobe file offsets. Actual process architecture,
mapped object/inode and the exact loaded ELF digest must be established in a
separately reviewed step; `uname aarch64` alone does not identify a process ABI.

The ZIP is
`measurements/blocked-pitch/host38/rollback-preparation01/rollback/FreqHeads - VST - VoxShift 0.2.0.zip`,
SHA-256 `906b1372c6c0edc6c568aa572ecbc5eefd7768595a41c50289ba81d0207733ab`,
2104026 bytes. The recovery receipt is
`evidence/blocked-pitch/host38/incident01/recovery-summary.json`; it names original
incident receipt SHA-256
`4e83eed6b5baa10fce18f01487fd1923970b8b3a9b7ee2da5860c98ed9d08443`.
The adjacent source-binding JSON records current local identities and full ZIP
member names.

## Conditional diagnostic route and limits

A kernel-supported uprobe at the verified, already mapped callback entry could
observe only scalar signed frame count, PID/TID and current CPU, without reading
input/output buffers, pointers, process memory, stacks, cores or audio, and
without reloading the plugin. This remains conditional on available kernel/tool
support, privileges and exact object mapping. Attachment changes kernel probe
state and adds callback overhead; it requires separate authorization, fresh
device coordination and a shared DSP Lab bounded ownership/cleanup mechanism.
No attachment command or live probe has been created here.

A future plan must filter the verified service episode/PID and exact image,
retain overflow/lost/missing-event failures, limit event count and elapsed time,
and remove only its own registration on every exit path. It must not disturb
other owners' probes. A common image can serve multiple plugin instances or
callback TIDs; an entry observation must not silently be assigned to one instance.
Zero observations would not prove the plugin is absent or idle. These events
would be callback-context diagnostics, never an uninstrumented CPU/deadline or
loaded-project acceptance result.

After an actual callback TID is observed, the existing allowlisted numeric task
metadata can be read with matching process/thread starttimes before and after
the query. This gives its mask, numeric policy and priority at snapshot time.
Those independent reads cannot prove the instantaneous mask/policy of an earlier
event if state changed. No task name, RT priority group, ALSA state, period or
buffer size is a substitute for observing the callback.

## Required next availability-only query

This is a proposal for a separately released read-only query, not permission to
contact the device now. The query should be bounded and report only:

- Kernel release, numeric effective UID, and tool locations for `perf`,
  `bpftrace`, `trace-cmd`, `readelf`, `llvm-readelf` and `sha256sum`.
- Present numeric values of
  `/proc/sys/kernel/{perf_event_paranoid,kptr_restrict,unprivileged_bpf_disabled}`.
- Existence and read/write accessibility tests only for existing
  `/sys/kernel/tracing` and `/sys/kernel/debug/tracing` roots and their
  `uprobe_events`, `dynamic_events`, `events/uprobes` and `trace_pipe` paths.
  Do not read trace output or list other owners' probe definitions. Absence of
  `events/uprobes` before registration alone does not mean uprobes are unsupported.
- Availability/readability of `/proc/config.gz` or the exact kernel's config;
  if available, emit only `CONFIG_PERF_EVENTS`, `CONFIG_UPROBES`,
  `CONFIG_UPROBE_EVENTS`, `CONFIG_BPF`, `CONFIG_BPF_SYSCALL` and `CONFIG_BPF_EVENTS`.

This query must not mount filesystems, load modules, install packages, alter
sysctls/settings, register or enable probes, invoke `perf record/probe`, execute
bpftrace, open trace streams, read process maps or raw memory/audio, or restart
anything. It establishes availability only. Exact-object mapping verification
and any attachment plan are later decisions after those facts are known.
