# Source-clock51 increment to capture-representation50

This isolated source-only derivative of capture50 engine `fd29e0e2...` tests one
remaining dependency: source-predictor tables rebuilt on capture50's effective
raw basis were still read on the smoothed shared input carrier. Source51 gives
each accepted generation an independent source carrier. It is not a complete
phase/mapping fix, a production change or target-clock49. No C++ preprocessing,
compilation, rendering, media access or device activity is part of this task.
Root must review a concrete runner before execution.

## Narrow configuration and baseline

`VOXSHIFT_TEST_SOURCE_CLOCK51` defaults to 0 and accepts only 0/1. Enabled code
requires capture-representation50=1, explicit realtime test access, runtime3,
backend6, no hybrid, ordinary periodic storage and ordinary generation reads.
Capture50's adaptive-analysis and two-phase-flags-false prepare gates remain
unchanged. The harness invokes ordinary serialized tick with null/default
external guidance and analysisOnly=false. There is no additional unsupported
mute, sticky state, termination or runtime error policy.

The baseline is already-enabled capture50, not frozen48 or the shipping plugin.
A new51 macro0 role must bridge exactly to that baseline. The original capture50
files, patches, stage protocol and source plan remain immutable.

## Carrier lifecycle

The macro1-only `Generation::sourcePhase51` is a raw pre-offset phase in cycles.
At final successful capture commit it is assigned the already-advanced global
`inputPhase_`. Capture50 representation, source-window start/grid, stored period,
sourceHz, N, envelopes, target construction and all acceptance work have already
completed. Failed tentative captures do not initialize this phase.

After unchanged global phase advancement and before ordinary capture decisions,
each valid storage slot advances once:

    sourcePhase51 = wrapPhase(sourcePhase51 + generation.sourceHz / rate_);

The array-slot loop prevents current/previous aliasing from advancing a slot
twice. A newborn is initialized later in that tick and first advances on the
following tick. The increment uses accepted captured sourceHz, not live smoothed
hz_, an output ratio, a retuned generation pitchRatio or an elapsed-time product.
Both valid old/new source clocks continue through gate release and inaudible
table-read periods. Reset clears the new phase alongside generation validity.
Target retuning never reanchors it.

Only the two ordinary source `tableSample` phase arguments change under macro1.
The existing reader adds the unchanged generation offset exactly once. The new
field is therefore a raw carrier, not an already-offset table coordinate.
No extra tableSample, interpolation or FFT call is introduced.

## Preserved and observed dependencies

Global input/output carriers, detector/effective publications, capture50
selection/fallback and geometry, history/cache/FFT/source/envelope/target
construction, output Nyquist, P/F laws, control smoothing, actual capture
opportunities and blend scheduling retain their existing expressions. Target
reads still use global outputPhase_. No target51/49 clock, attack smoothing,
confirmation hold, detector change or gain-law intervention is included. Raw
target reads and capture geometry/actual attempts must remain exact against
capture50-on in the controlled pilot.

Changing actual source reads changes inModel, correlation/reference, existing
model gain, innovation and dependent periodic/wet/output values. Those are
outcomes, not protected equality claims or a second gain intervention. A
read-only observer may append current/previous raw sourcePhase51 and a compile
availability flag. Original capture50 stage fields and expressions stay literal.
With macro0 the new per-generation phases are unavailable, not favorable zeros.

## Unresolved limits and first runtime gate

The new source clock preserves the existing coordinate at generation birth. It
does not repair a wrong capture anchor, nonstationary content, H1/H2 ambiguity or
target phase continuity. Targets still use the global output carrier and retain
capture50's documented live/captured frequency and formant-mapping coupling.
Prediction may improve without resolving pitch-onset timing or all target
artifacts. No general latency, sound-quality, CPU, hardware or zero-miss claim
follows from this source.

The first root-controlled test may reuse the single scripted sine case with
production arithmetic and unchanged input/controls/source clocks. Macro0 and
TRACE bridges stay exact. The runner must protect capture50 tracking, global
carriers, controls/gates, canonical opportunity and capture construction/actual
attempt fields, plus raw target reads. New phases, actual source reads and
dependent gain/audio are observed separately. Birth anchors and once-per-tick
lifecycle need runtime evidence; text checks alone do not establish them.
