# Worker41 whole-SDK worker component

Experimental and default off. No production adapter, pin or default changes.

The first approved native functional attempt, `native01`, built the actual
Opt40 SDK and probe successfully, with exact qualified 16-file production,
64-header shared and SDK-support dependency closure and 13-parameter/seven-
program metadata. Its **first capture failed with SIGBUS during worker SDK
preparation**. No functional capture completed; the ten-case grid did not pass.

The OS report places the fault in `___chkstk_darwin`, called from
`FloatStoredSincReader<double,64,1024,256>::prepare` on the bounded worker.
The reported address is in a stack guard immediately below a 496 KiB writable
worker stack. The separate [assembly audit](../../../evidence/blocked-pitch/worker41/stack-audit01/README.md)
measures a 1,049,808-byte FloatStored reader preparation frame and a
530,192-byte Chebyshev reference-preparation frame. A shared, explicitly
opt-in heap-staged setup repair has since passed the separate qualification
described below. It retains the ordinary preparation APIs and processing
arithmetic. The original failed attempt and probe remain unchanged.
The source orders serial close before worker creation, but this attempt did
not emit independent precrash stage-completion receipts.

- [Prospective plan](PROSPECTIVE_PLAN.md): fixed 128 queued frames, one credit,
  complete output/control checks and explicit functional-oracle scope.
- [Probe](whole_worker41_probe.cpp): existing SDK host plus shared bounded worker;
  source remains the version retained by the failed attempt.
- [Recipe](component41.py): immutable SDK export, shared build/provenance/native
  transport/workspace APIs, frozen controls/cases and ten prospective captures.
- [Failed attempt](../../../evidence/blocked-pitch/worker41/native01/result.json):
  full source/build identities, dependency proofs and failed child argv.
- [Crash summary](../../../evidence/blocked-pitch/worker41/native01/crash-summary.json):
  relevant OS fault/backtraces/stack bounds and original report hash; no core or
  raw memory was read.
- [Environment provenance](../../../evidence/blocked-pitch/worker41/environment01/environment.json)
  and [resolution](../../../evidence/blocked-pitch/worker41/environment01/resolution.json):
  a new offline byte snapshot of published a788 plus exact NumPy 2.5.5, preserving
  original source DirectURL and all package/native-library/header identities.
  This is not a fresh Git installation; historical environments were unchanged.
- [Setup-stack hazard limits](../../../evidence/blocked-pitch/worker41/stack-audit01/LOADING_HAZARD_SUPPLEMENT.md):
  the native failure motivates safer optional setup, but does not establish
  the cause of the earlier MPC loading crashes.
- [Placement publication](../../../evidence/blocked-pitch/worker41/placement-publication01/result.json):
  separately published DSP Lab pool discovery/restriction at
  `a9277c1d4c81fc82f339a5fa2758dcaf3e33e3a0`, in draft
  [DSP Lab PR31](https://github.com/freqheads/dsp-lab/pull/31). The APIs
  constrain eligible CPUs, reserve no capacity and have not been integrated
  into this component or tested under the loaded MPC project.
- [Read-only MPC inventory](../../../evidence/blocked-pitch/worker41/inventory01/README.md):
  actual 44.1 kHz / 128-frame ALSA periods and A55/A76 CPU topology. The plugin's
  callback partition/TID and project playback remain unverified.
- [Concurrent-project plan](PROJECT_LOAD_PLAN.md) and
  [callback observation assessment](CALLBACK_CONTEXT41_SOURCE_ASSESSMENT.md):
  the selected acceptance target is the user's currently loaded project.
  No live-probe attachment has occurred; conditional kernel tracing would
  require a separately reviewed lifecycle and adds observation overhead.

The failed attempt's generated audio, SDK export, libraries, probe binary,
objects and compiler caches were removed by the shared workspace. The new
isolated environment is temporarily retained as an active dependency for the
separate stack audit and any reviewed follow-up. No owned heavy job remains.

Publication time/slack remain unknown. The component has no paced mode and
provides no CPU, deadline, zero-miss, listening or currently loaded MPC
project acceptance result. The SDK-job alias check does not cover producer-host
alias copying; failure paths may throw/allocate and establish no all-path
callback allocation contract.

## Qualified setup repair and MPC trial

The separate [heap-loading results](HEAP_LOADING_RESULTS.md) bind published
DSP Lab `58b0d3df78611089b80d910fad3a3295360c69d2` and the default-off
`VOXSHIFT_RESEARCH_HEAP_STAGED_SETUP` consumer selection. Both complete native
preservation edges passed all 37 original cases under both FP recipes:
222 captures, 148 exact comparisons and 94,461,696 frames. The unchanged
whole-SDK worker probe then passed ten functional oracles in `native02`.

The [loading-only probe](loading41_probe.cpp) and
[recipe](loading41.py) additionally passed eight fresh native children covering
1/2/4/8 simultaneous live instances, alias/separate buffers, resets, repeated
preparation and survivor processing after closing another instance. These
functional tests use no deadline scoring and do not measure the actual MPC
loading thread's stack size.

Both ARM builds passed. Their derived compiler reports reduce the largest
individual setup frame to 20,624/20,656 bytes; that is not a whole-call-stack
bound. See the [build and stack report](../../../evidence/blocked-pitch/worker41/loading-arm02/BUILD_AND_STACK.md).

The [MPC trial package](../../../evidence/blocked-pitch/worker41/loading-package01/voxshift-0.2.0-mpc.zip)
replaces only the two ARM libraries in the protected 535-file payload. The other
533 payload files are byte-identical. Following the user's fresh saved-project
confirmation, installation, full 535-file SHA-256/size readback, supported app
restart, doctor and list completed successfully; see the
[installation receipt](../../../evidence/blocked-pitch/worker41/loading-install01/result.json).
Actual user loading/listening acceptance remains pending. The earlier loading
crash's fault location remains unconfirmed.

The installed trial runs the synchronous rolling renderer. It **does not
install the queued whole-block worker**, change CPU placement, add its 128-frame
queue or establish a zero-miss/concurrent-project performance result.
