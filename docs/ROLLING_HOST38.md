# Installed MPC callback observation

**USER-REPORTED LOAD CRASH — UNSAFE AND UNQUALIFIED.** The user reports two MPC
crashes while loading the Host38 candidate. The cause is not established. The
primary trial is on hold; no hardware, deadline, zero-miss, listening or
production pass is supported. The original package has been restored: all 535
file hashes/sizes match, and the supported restart, doctor/list and active/running
service checks succeeded. Candidate code, package and logs remain preserved.
See the [recovery summary](../evidence/blocked-pitch/host38/incident01/recovery-summary.json)
and the
[incident record](../evidence/blocked-pitch/host38/incident01/incident-template.json).

The retained kernel audit confirms two MPC application SIGSEGVs. The available
uptime evidence does not indicate a device reboot. No crash instruction or
actual MPC worker-stack bound was obtained, and no raw core or process-memory
dump was collected.

The offline correction moves the service's 132,736-byte scheduling-snapshot
array from automatic storage to worker-owned heap storage. Allocation remains
inside the existing startup exception boundary, before publishing a session or
readiness. Audio processing, shared DSP Lab code, scheduling policy and ordinary
build defaults are unchanged. Full-wrapper ARM64 link/disassembly checks with
the same target and 28 DSP definitions reduce the service frame from 138,592 to
5,984 bytes. This is compiler evidence, not ARM execution.

An explicit-stack, zero-audio macOS arm64 fixture faults with the frozen source
at 128 KiB and passes at 512 KiB; the corrected source passes both. This uses the
exact service body through a private-access fixture, not MPC's actual loader or
Linux thread implementation. Eleven native/selection tests pass, including
exact complete-output preservation and injected startup-allocation failure for
Studio and rolling. Native, ARM32 and ARM64 SDK builds also pass. These are
offline results, not hardware loading or deadline acceptance. The corrected
build has not been installed. See the
[offline validation receipt](../evidence/blocked-pitch/host38/incident01/native-validation/result.json).
The separate [stack audit](../evidence/blocked-pitch/host38/incident01/stack-audit/README.md)
retains frozen/fixed source identities, the small-stack contrast, full-wrapper
ARM code generation and failed setup attempts. Close-overlap/join lifecycle
weaknesses identified during review are separate unresolved observations; this
storage correction does not establish their safety.

Host38 observes the thread that actually enters the installed native VoxShift
callback. It records callback-thread CPU time, wall time, entry/exit CPU IDs and
the observed Linux thread's scheduling policy, priority and allowed CPUs at
**44.1 kHz / 128 frames**. It does not change scheduling, affinity or the DSP
composition. Studio remains the ordinary default.

This is an opt-in diagnostic, not a deadline or sound qualification. No Host38
primary installed-app observation is reported here. The separately authorized
535-file diagnostic installation and app restart are verified in the
[deployment summary](../evidence/blocked-pitch/host38/deployment01/summary.json).
That deployment does not establish the proposed single-instance trial. The
[observation method](../research/blocked-pitch/host38/plan.json) was frozen at
2026-12-26 04:42:51 UTC before any Host38 profile capture. An immutable execution
manifest must bind the actual package, shared headers, compiler, inputs and
operator sequence before that execution.
An exact profiling-disabled versus profiling-enabled complete-output check is
required before preparing a diagnostic installation.

## Why observe the installed callback

Prepared37's complete synchronous SDK probe preserves all twenty own/cross-role
output, control and FP checks, but both device roles fail the unchanged callback
gate. Across 64,777 cold-inclusive callbacks per role, reference37 has 218 wall
cost misses and a 6.420928 ms maximum; prepared37 has 530 misses and a
6.239799 ms maximum. Whole-process CPU exceeds the period in 215 and 503 of
those wall-miss rows respectively. These results remain failed.

All observed cost misses begin on recorded CPUs 0–3, while many have equal
entry/exit CPU IDs. That grouping cannot establish interior residency, identify
the installed MPC callback or justify excluding any CPU. Unequal low-core
exposure also prevents a causal speedup claim between the two roles. Named
audio tasks and a scheduling snapshot of an unrelated thread do not identify
the thread executing this plugin.

The separate [Hybrid37](ROLLING_HYBRID37.md) asynchronous-analysis experiment
still fails its complete-output quality gate. Host38 cannot clear that failure,
change the accepted model age or repair audio already emitted before a late
analysis response. No audio worker or output queue is added for profiling.

## Diagnostic composition and ownership

The proposed native-only controls are:

| Compile definition | Diagnostic meaning |
| --- | --- |
| `VOXSHIFT_HOST_PROFILE=1` | Enable the opt-in adapter. Ordinary builds use 0. |
| `VOXSHIFT_HOST_PROFILE_DIRECTORY` | Explicit output directory; proposed default `/tmp/voxshift-host-profile38`. |
| `VOXSHIFT_HOST_PROFILE_TAG` | Filename/build label; proposed default `voxshift-host38`. |

The root-owned implementation and immutable execution manifest determine the
actual accepted definitions. The diagnostic is incompatible with the optional
hybrid analysis worker and is not a JUCE/VST3 profiling path. It adds no native
parameter, program or saved-state field and must preserve all 13 parameters,
seven programs, native identity and DSP arithmetic/FP policy.

Reusable clocks, bounded records, aggregation, JSON output and actual-thread
queries belong in DSP Lab. The proposed adapter uses
`Session<9,8,2048,ThreadClock>`: eight entry-CPU contexts plus an explicit unknown
context, eight normalized control observations and a bounded SPSC record queue.
The eight settings are a diagnostic subset, not a full automation transcript or
a replacement for all 13 parameter/state checks.

The first implementation uses `Session<9,11,2048,ThreadClock>`: the eight
normalized values described above plus left/right input peaks and an invalid
input-sample count. These three additional scalar observations contain no
waveform data. This is an explicit implementation binding of the proposed
eight-setting method; the original frozen method JSON is retained unchanged.
The execution manifest must identify the actual eleven-setting binary.
The separate [frozen implementation amendment](../research/blocked-pitch/host38/implementation-amendment.json)
binds its source and exact measurement exclusions while preserving the original
method. The [expected-manifest template](../research/blocked-pitch/host38/execution-template.json)
and [receipt template](../research/blocked-pitch/host38/execution-receipt-template.json)
keep predeclared expectations and later observations in distinct records.

The single callback producer only collects bounded diagnostic records. A
separate service thread owns configuration, draining, statistics, scheduling
queries and file output. Start/configure and stop/final-drain/join require
serialized suspended lifecycle boundaries. Lazy SDK preparation and reset can
be reached from processing and must not start, join, wait for or service a
profiler thread. Profile failure must leave the ordinary audio path unchanged,
publish a sticky failure and mark the observation incomplete. It cannot silently
disable the diagnostic and then claim every callback was measured.

## Measurement boundaries and limits

The intended `AudioScope` begins before the entry TID/CPU query and ends after
the exit query and fixed metadata/settings work. It encloses the full
`mpc::detail::processReplacing` trampoline, including lazy preparation and reset,
rather than only `engine.tick`. The execution receipt must bind these boundaries
to the actual compiled source. Identity queries may enter the kernel; they are
diagnostic instrumentation rather than a hard real-time primitive.

DSP Lab `AudioScope` samples its end clocks before enqueueing its record. The
final clock read's return tail, record publication and subsequent callback
return work are excluded. Reports explicitly carry
`self_reporting_tail_excluded:true`. Four clock reads are used for a
callback-only scope; an additional DSP-core scope would bring that to eight.
The chosen configuration must be bound in the manifest. Empty-scope calibration
is reported without subtracting or fitting it from observed costs.

Consequently even zero observed overruns cannot establish zero misses for the
complete wrapper. A measured interval exceeding a deadline does establish a
failure for that interval. Session summaries provide count, mean, maximum and
overrun counters, not raw per-callback quantiles or a complete controls history.
Do not manufacture p95/p99/p99.9 from aggregate summaries. Process CPU sampled
by the service thread describes the entire MPC application over that interval;
it is neither callback-thread CPU nor VoxShift-exclusive CPU.

At 44.1 kHz / 128 frames the period is **2.902494331 ms**. The unchanged campaign
requires cost **strictly below** the period and maximum cost no greater than
**2.321995465 ms** for 20% headroom. Current Session overrun counters count
`cost > period`, while the campaign treats `cost >= period` as a miss. Inspect
the maximum as well as the counter, retain this comparator difference, and do
not infer a campaign pass from a zero counter. Neither callback execution time
nor thread CPU is added signal delay, pitch-acquisition time, model age or
physical monitoring latency.

## Thread identity and scheduling provenance

`observe_current_thread()` must run on the actual callback. On Linux it obtains
the real TID and CPU ID, retaining independent validity and errno-valued errors.
Unsupported or failed queries are invalid, not zero-valued successful readings.
The helper preserves caller `errno`. macOS can supply a real thread ID but the
current helper does not supply a CPU ID; that local limitation cannot be
reported as installed Linux CPU evidence.

The service calls `observe_linux_thread_schedule(observed_tid)` with that exact
TID. Never substitute the profiler service, process leader, a task selected by
name or a presumed host audio thread. Retain policy, priority and full allowed
CPU list with their independent validity/error fields. The queries are separate
OS snapshots, not an atomic scheduling history. Thread exit, TID reuse and
policy/affinity changes between snapshots remain limitations.

A new callback TID must make provenance visibly incomplete until the actual new
TID has a successful worker snapshot. The proposed adapter retains sixteen
distinct actual callback TIDs in fixed, non-evicting slots; overflow is a sticky
incomplete condition. Preserve pending queries and every query error even if a
later query succeeds. No unrecorded intermediate TID can be reconstructed from
latest metadata. Any callback with unknown/invalid CPU identity stays in the
unknown context and in the overall totals.

Per-CPU contexts describe **observed entry CPU**, not exclusive CPU residency.
Different entry/exit IDs show an endpoint migration; equal IDs cannot exclude
interior migrations. Retain every CPU, migration and unknown context. There is
no affinity setter, priority setter, hardcoded fast-core mask, scheduler change
or CPU-conditioned alternative pass in this experiment.

## Finite observation and completeness

Before capture, the controller freezes a separate execution manifest with the
exact synthetic fixture(s), controls, order, intended duration, instance count,
startup/load/play/stop sequence and maximum observation window. Only the
predeclared finite sequence may be run. No favorable retry or added case is
implied by this method plan. A later sequence is a separately identified
execution with its own manifest and retained failed attempts.

Include every callback from invocation zero, including processing before
playback, first lazy preparation, silence, state/reset and shutdown. Reconcile
the lifetime invocation count with recorded, dropped, invalid and unmeasured
counts. Require zero lost/unmeasured callbacks, valid wall and thread clocks,
exact 44,100 Hz / 128-frame minima and maxima, complete actual-TID scheduling
provenance, zero queue/report failures and a final drained receipt before
calling the observation complete. A configuration change is a visible failed or
separate session, never an exclusion from this primary observation.

Use generated synthetic source only on the MPC. User/private vocal originals,
renders and reference recordings remain on the Mac. No device audio recording,
private transfer, new loopback or external music acquisition is authorized by
this plan. The operator log binds the manual control sequence because
`settings_last_seen` cannot reconstruct it.

## Package, export and rollback

Build and verify a complete separately retained diagnostic package before any
installation. The normal package is
`plugins/VoxShift/dist/voxshift-0.2.0-mpc.zip`; its complete folder is
`FreqHeads - VST - VoxShift`. Keep `plugin.json`, `version.xml`, `VST` and
`Plugin Skins` together. The actual drive and installed folder must be selected
from a fresh authorized inventory, not assumed from another plugin's drive.

Preserve the installed package's exact identities, sizes and hashes, then export
the whole previous folder to a retained rollback ZIP outside every plugin scan
folder. The supported SDK command form is:

```sh
python scripts/mpc_remote.py HOST --drive DRIVE export \
  "FreqHeads - VST - VoxShift" --out LOCAL_ROLLBACK_DIRECTORY
```

SDK `export` reads complete installed plugin folders and creates local ZIPs. It
does not export `/tmp/voxshift-host-profile38`, and the current CLI has no
`logs` command. The controller must use the existing SDK `Remote.run`/`text`
transport for an explicitly reviewed read-only inventory and export of the
exact session files. Bind those files' device sizes/hashes, local hashes,
session ID and build tag. Do not treat a copied plugin ZIP as a profile-log
receipt or invent an unsupported transport command. A live non-final summary
is a partial snapshot, not proof that the callback queue was fully drained.

Only the root coordinator manages device owners, installation and restart.
Follow existing user authorization and obtain the fresh saved-project
confirmation required by [the skill](../SKILL.md) immediately before a restart;
earlier confirmation cannot cover later project edits. Build success alone
authorizes no restart. Verify the installed full package and supported doctor
readback after any authorized update. Roll back by restoring the exact complete
previous package and using the supported rescan/restart sequence with the same
saved-project rule; retain both package receipts.

Retain the frozen plan and execution manifest, source/header/compiler/binary and
installed-package identities, scalar session/metadata files, operator log,
failure receipts and cleanup receipt. Once their useful evidence is durable,
remove only this execution's verified owned synthetic copies, temporary build
and profile scratch. Preserve active captures, other owners' paths and retained
release/rollback packages. No device cleanup is implied outside the root's
explicitly authorized exact-owned paths.

## Offline diagnostic package recipe

The following recipe describes the failed preincident build. It binds the
original source hashes and deliberately rejects the corrected header. Keep it
as a historical reproduction recipe; do not use its output for installation.
The incident's separate offline validation recipe builds no installer and does
not alter those frozen identities.

[`build38.py`](../research/blocked-pitch/host38/build38.py) prepares a separate
package without changing the normal build output or installed plugin. It
requires the matching published DSP Lab pin in both consumer requirements and
the active interpreter; a source checkout or editable package is rejected.
The recipe snapshots the plugin and SDK sources, binds the established 28
synchronous rolling definitions, and builds profiling-disabled native plus
profiling-enabled native, ARM32 and ARM64 artifacts. It keeps the hybrid worker
disabled and uses the ordinary published blocked kernel rather than either
unpublished Prepared37 kernel variant.

The seventeen declared synthetic native cases compare every output sample,
accepted controls and caller FP controls against the prior SDK34 library.
They include startup, continuous sound, processed silence, transport, suspended
and idle lifecycles, and two noise cases. Native idle waits are skipped, as in
the inherited output oracle; this is neither elapsed-idle testing nor CPU
timing evidence. Focused native tests separately check both existing callback
entries, safe lifecycle ownership, allocation behavior and storage failures.

The first complete build passed all seventeen output cases and compiled native,
ARM32 and ARM64 artifacts. Its strict SDK package check returned **zero errors
and three UI advisories**, so that strict result remains failed. Independent
validation of the existing ordinary package gives the exact same three
advisories. Every one of the 613 current generated skin files is byte-identical
between the diagnostic, canonical skins and ordinary built package.

[`package38.py`](../research/blocked-pitch/host38/package38.py) records a separate
post-build, pre-capture packaging decision: zero SDK errors, exactly the same
existing advisories and exact current skin preservation. It retains the failed
strict receipt and every audio/FP gate rather than labeling strict validation
successful. This packaging decision changes no deadline, quality or callback
completeness threshold.

The generated skin is Git-ignored. Independently regenerating the frozen
`bdb7539` generator produces 531 files and seven skin advisories, so stronger
equality to a fresh HEAD regeneration is **false**. That source/output drift
predates the diagnostic and is retained as a separate failed comparison. The
diagnostic copies the current generated UI; its complete retained package is
the reproduction source for those exact skin bytes. It does not regenerate or
silently refresh the UI.

Complete package file hashes and any installed-skin differences still require
review before an installation. Native-only profile reports use a separately bound local directory;
ARM artifacts use `/tmp/voxshift-host-profile38`. Generated native observations
cannot establish installed Linux callback scheduling or hardware deadlines.

The read-only MPC preparation subsequently verified a complete 535-file
installed package against its local rollback ZIP by size and SHA-256. Its skin
differs from the cached 613-file local skin. The actual trial package therefore
uses [`compose_installed38.py`](../research/blocked-pitch/host38/compose_installed38.py)
to copy every installed non-binary byte and replace only the two already
qualified ARM libraries. This 535-file composition passes SDK error checks
and retains exactly the installed baseline's seven UI advisories. Its strict
warning check remains failed. The earlier 617-file preparation is retained as
an uninstalled intermediate; it is not the candidate for the MPC trial.

The generated [fixture recipe](../research/blocked-pitch/host38/fixture38.py)
creates a two-second, 110.5 Hz coherent-stereo PCM24 loop using DSP Lab signal
and PCM APIs. The [operator sequence](../research/blocked-pitch/host38/OPERATOR.md)
uses one instance in a saved, blank test project. No Host38 installation,
restart or installed-app observation is established by these preparation
records alone; the separate deployment record below establishes only its
explicit installation and restart facts.

## Historical installation verification; load crashes reported

The user-reported load crashes occurred after the verification described below.
The candidate is unsafe and unqualified. These earlier file-transfer and restart
facts are preserved as historical evidence; they do not establish runtime
safety. The original package has since been restored and verified, while
forensics continue. No further primary trial is qualified by the deployment
record.

The diagnostic package was installed and all 535 remote file sizes and SHA-256
hashes matched the frozen candidate. An independent supported SDK export also
matched every plugin file. Only the two qualified ARM libraries differ from
the retained rollback; all 533 nonbinary files are preserved exactly. The
supported application restart, doctor and list commands returned zero, and the
application service reported active. The
[sanitized deployment receipt](../evidence/blocked-pitch/host38/deployment01/summary.json)
retains package, rollback and ARM identities without private operational data.

The generated synthetic loop was staged and hash-verified outside plugin
folders. The user authorized installation and restart but did not attest a
blank project. No primary single-instance 20-second Play / 60-second Stop /
20-second Return observation, complete callback timing dataset, zero-miss or
headroom result is established by this deployment. Startup files or a successful
restart cannot supply that qualification. The actual candidate, rollback and
source fixture remain retained; only the verified duplicate local post-install
export ZIP was removed, as recorded in the
[local cleanup summary](../evidence/blocked-pitch/host38/deployment01/cleanup.json).

The separate [recovery receipt](../evidence/blocked-pitch/host38/incident01/recovery-summary.json)
records all 535 original files and both ARM libraries restored exactly by
SHA-256/size. After fresh saved-project confirmation, the supported application
restart succeeded; doctor/list returned zero. The service was active/running
with zero recorded service restarts at the health snapshot. The Host38
diagnostic was not reinstalled and remains unsafe and unqualified. These
recovery checks do not establish the load-crash cause, a blank single-instance
test project, long-term runtime stability or any primary timing/headroom result.

## Read-only native diagnostic status

Enabled builds accept `effVendorSpecific` with
`index=MPC_FOURCC('V','x','H','p')` and the following `value` selector. Ordinary
builds expose none of this diagnostic extension. Counts saturate at `INT_MAX`
for the native return value; the metadata file retains the full counters.

| Selector | Returned value |
| --- | --- |
| 0 | API version, currently 1 |
| 1 | Whether a profile session is active |
| 2–7 | Total, unmeasured, recorded, dropped, invalid callbacks, then report errors |
| 8–11 | Provenance-incomplete events, TID transitions, endpoint CPU migrations, then session count |
| 12–13 | Legacy-entry and replacing-entry invocation counts |
| 14–15 | Callback thread-CPU and wall-clock failure counts |
| 16–17 | Session-start failures and lifecycle collisions |
| 18 | Startup-readiness timeout events; added by the offline lifecycle revision |

Unknown selectors return zero. These reads form a diagnostic snapshot rather
than an atomic snapshot of the entire object. Metadata retains both historical
pending/failure events and the current session's schedule-lookup completion.
Closing or destroying the plugin still requires the host to stop callbacks;
this extension does not make concurrent callback/destruction safe.

The lifecycle revision claims the existing control role before reading or
changing its `std::thread` handle. A competing control call is rejected and
counted. The callback still uses bounded atomic admission and never joins or
waits for the worker.
The collision counter also includes join errors and cannot alone establish
that the host overlapped lifecycle calls.

The two-second readiness deadline bounds only the readiness polling. Expiry
records both a start-failure event and a timeout event, requests worker stop,
and joins before returning failure. An active setup/reporting operation can
delay that join; this is not a two-second bound on loading or shutdown. No
worker is detached. Failure events may count both a readiness expiry and a
separate worker exception in the same attempted start. Existing prepublication
allocation/configuration failures remain start failures without timeout events.

Metadata adds `start_timeout_events_lifetime` without changing its schema or
any native parameter/state field. Selector 18 is additive under diagnostic API
version 1; identify support by the exact source/binary revision because an older
binary returns zero for unknown selectors too. Historical Host38 recipes and
source identities remain frozen.

The [offline lifecycle qualification](../research/blocked-pitch/lifecycle39/README.md)
retains eight controlled cases per revision, 128 actual native SDK load/close
cycles, exact-output tests and successful native/ARM builds. It retains the
unsupported destruction failure and does not establish actual MPC loading,
deadline admission, OS unmapping or the cause of the original crash. No revised
diagnostic has been installed.
