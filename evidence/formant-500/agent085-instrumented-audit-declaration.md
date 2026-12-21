# Agent085 native private-state audit, v2 sources

Declared before this agent's first SDK audit build or candidate render. Root
authorized own-source test-only instrumentation, existing SDK Builder/host and
DSP Lab transport. No vendor binary or F500 private input is used. The exact
models-v1 source/build artifacts remain preserved; this audit targets models-v2
after the explicit two-timestamp phase-history correction.

Targets: T005,T006,T011,T012,T037,T038,T043,T044,T045,T046,T051,T052,T077,T078,
T083,T084: observer, kappa/tau endpoint and inactive-policy Cartesian extremes.
Copy their generated source projects to a fresh agent085 scratch root. Add only
test counters/hooks and exported accessors. Existing DSP statements and actual
historySample/grainSample expressions remain intact. Hash source, generated
instrumentation, SDK/framework, compiler and binaries. Build through SDK Builder.

Native static/gap cases use each target at 48 kHz, Pitch=0, Formant=+6, 250 Hz
harmonic-rich periodic input interrupted by 257 ms of silence, with 250 ms
leading/1 s trailing silence. Compare each observational output byte-for-byte
against its uninstrumented v2 binary under the same existing native host. No
equivalence claim is made for explicitly injected fixture modes.

Native transition cases use each target at 8/48/192 kHz: source frequency
65->1000 Hz, a 257 ms silent gap, then 125 Hz; test-only controls change Pitch
-12->+12->-12->+12 at declared sample timestamps, Formant=-12. Record phase seed,
source/synthesis marks, both interpolation stencils at each innovation, exact
common P1 events where applicable, retained maxima, legal timestamps/periods,
live-ring overwrite attempts, individual read eligibility and high-rate fallback.
These test-only schedule inputs run through the existing Engine tick with a
local copy of Controls, preserving ordinary mode-zero behavior.

Mapping fixture: T005/T084, fresh reset for Pitch {-12,0,+12} by Formant
{-12,-6,0,+6,+12}, 48 kHz, explicit Link off/Transpose/Drive0/Mix100/Output0/Bypass
off. A test-only copied stable grain is admitted for two adjacent actual ticks,
including the neutral case whose normal grain gate is disabled. It has
s=0.5*sr, a=s-Ta/3, Ta=sr/250 and Pj equal to the physical Pitch ratio. Record the
ratio entering the actual grainSample and each actual historySample argument;
verify same-grain q[n+1]-q[n] equals that ratio. Endpoints -12=.5,0=1,+12=2
must be exact float values; +/-6 have tolerance 2e-7. Slope tolerance is 1e-8
sample/sample. Compare across Pitch to detect inverse/double scaling. The
fixture is a compiled internal mapping check, not normal audio or fidelity.

Require finite equal-length float32 stereo output and independent parameter
readback for every capture. Check: no repeated seed without reset, phase outside
[0,1), future crossing, illegal period/source age, common-event P1 disagreement,
unretained accepted interpolation, supported mark overwrite or invalid accepted
audio read. Ring capacities 512/1024 must not be approached; retain measured
maxima and rate-specific analytic bounds. At 48 kHz nonzero Pitch/Formant=0
receives a separate ordinary voiced capture to prove the live pitch-only gate.

No output delay/gain/polarity fit or result-dependent exclusion. Preserve every
failed capture and all attempted source/build/config/scalar manifests. A change
after an implementation defect receives a new version/root; no hidden retry.
Success audio is disposable under DSP Lab ownership after exact equivalence and
scalar checks. This audit is native functional evidence, not fidelity, listening,
hardware or a release claim. The primary 210-case grid remains separately gated.
