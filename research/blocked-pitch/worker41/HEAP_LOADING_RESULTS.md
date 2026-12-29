# Heap-staged setup: completed native evidence

The reviewed consumer repair remains default-off. It adds 31 lines to
`LowLatencyVoiceEngine.h`; selecting `VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP=1`
uses the published DSP Lab heap-staged setup APIs from
`58b0d3df78611089b80d910fad3a3295360c69d2`. All original reset, tick and control
code remains unchanged. This experiment made no installation, restart,
production-default, requirement-pin or Git change.

The full native preservation run passed:

- Six actual SDK libraries and twelve isolated observer probes, under
  production contraction and contraction-off recipes.
- Six positive and nineteen specific negative compiler guards.
- All 17 original lifecycle/noise and all 20 original static-control cases for
  each of frozen b27/a788, patched/default0/new pin and patched/heap1/new pin.
- 222 native captures, 148 complete exact PCM/control/caller-FP comparisons,
  four unchanged observer calibrations and 80 unchanged original20 quality
  edge reports.
- 15,743,616 frames per role per FP recipe: **94,461,696 total rendered source
  frames**, with no delay/gain fitting or omitted warmup/cold rows.

The two independently checked edges are frozen→default0 and default0→heap1.
The source and include inventories, actual compiler argv and dependency files
bind every role to its selected source/ABI/shared-header closure. The observer
copies change only their absolute host include to the byte-identical exported
SDK support; historical probe and fixture files remain unchanged.

Evidence: [native preservation result](../../../evidence/blocked-pitch/worker41/loading-bridge-native03/result.json)
and [independent audit](../../../evidence/blocked-pitch/worker41/loading-bridge-native03/audit.json).
The result SHA-256 is
`f341b211889fff59dc2fb1d873aebea333c329516a51282208cc38f04868cc59`.

The unchanged whole-SDK Worker41 probe then completed all ten original native
functional oracles using that qualified heap1 SDK library. It delivered 8,622
main audio jobs and compared 1,103,616 source frames exactly, including all
thirteen source-aligned readbacks, separate/in-place SDK buffers, the original
ordered replay episodes, explicit final drain and all negative controls.
Ownership and teardown checks passed. The generated workspace, audio and probe
binary were removed.

Evidence: [native02 result](../../../evidence/blocked-pitch/worker41/native02/result.json)
and [audit](../../../evidence/blocked-pitch/worker41/native02/audit.json).
The result SHA-256 is
`5f94b115ef0ea6c402d6b4aa79a9fc77b7e74f3ca298c4024f0cbc753ee9d674`.

These are functional oracles with synchronization outside the simulated
callback. They do **not** measure callback misses, worker publication/slack or
loaded-project capacity. The worker experiment explicitly prefixes and drains
128 frames; its 128-frame queue is 2.902494 ms at 44.1 kHz. It is not an installed
or default renderer. SDK-owned alias coverage does not establish every host's
buffer-alias behavior.

Earlier failures remain retained:

- The original [native01](../../../evidence/blocked-pitch/worker41/native01/crash-summary.json)
  worker guard fault occurred during the old stack-based sinc preparation.
  Its stack evidence is preserved; the original MPC loading incident's cause
  is not established by these native runs.
- [Loading bridge native01](../../../evidence/blocked-pitch/worker41/loading-bridge-native01/diagnosis.json)
  failed because the hybrid syntax fixture lacked the exported framework
  include before reaching its intended diagnostic. Only that fixture support
  path changed; no consumer guard was relaxed.
- [Loading bridge native02](../../../evidence/blocked-pitch/worker41/loading-bridge-native02/diagnosis.json)
  built all three initial SDK roles, then failed original observer calibration
  because its isolated tools snapshot lacked SciPy. No audio case ran.
- The two environment-checker-only failures, followed by their corrections,
  remain under `loading-environment01/history01-preflight-shape` and
  `history02-base-prefix`. No numerical policy changed.

The successful analysis environment is a new explicitly inventoried **offline
snapshot**, not a fresh Git installation. It contains unchanged a788/NumPy2.5.5
bytes from the earlier Worker41 environment and SciPy1.18.1 from one declared
host38 environment. All 2,475 copied files/92,018,050 bytes matched their source
and target inventories after qualification. Actual resolution checked 685
package modules and 98 native objects/dependencies inside that environment or
the system, and the original unchanged observer calibration passed. Historical
environments were not modified. See the
[environment receipt](../../../evidence/blocked-pitch/worker41/loading-environment01/environment.json)
and [resolution](../../../evidence/blocked-pitch/worker41/loading-environment01/resolution.json).

All preservation workspaces and generated audio/binaries were cleaned. The
153,936-byte qualified SDK library was retained only as an explicit active
dependency for the subsequent Worker41/loading41 consumers; root owns its
removal after both consumers finish. No bulk audio was retained.

Consumer allocation-failure behavior, other automation/state contracts,
controlled-stack loading, actual MPC loading, listening and representative
concurrent-project deadlines require their respective evidence. A successful
native oracle does not establish zero real-time misses or explain every prior
device crash.
