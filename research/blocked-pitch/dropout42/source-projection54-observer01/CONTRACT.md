# Fixed-frame source prediction54 observation

This source-only observer derivative retains all 243 ordinary fields and adds
no DSP state or processing policy. A default-off
`VOXSHIFT_OBSERVE_SOURCE_PROJECTION54` flag enables a separate temporary binary
sidecar only in TRACE1. TRACE0 creates no sidecar. Baseline/observation/TRACE
full PCM and ordinary trace equality must pass before using observations.

The sidecar contains native Float64 records of 8,736 doubles: the named
32-value header, two chronological 128-sample raw-input windows, then two
33×128 source-prediction matrices in channel/shift/time order. Shifts are
0,−1,+1,…,−16,+16 **input samples**. Named frame profiles are fixed in source:
controlled229376/arm3 at66166/66167/66233/132323; natural04/arm0 at17796/17922/
464889; natural06/arm0 at68575/274533/838119. Unknown profiles produce no record.

Inputs use DSP Lab's existing const rawIntegralWindow ages1..128, where age1 is
the just-written current sample. Predictions reuse its exact selected Sinc
periodic reader with the production float32Fma/neon4 arithmetic policy. No FFT,
linear-interpolation replacement, table mutation, history write or engine
failure-counter change is introduced. A failed observation is a retained status
record, never a favorable numerical result.

Each matrix is a **frozen present-model retrospective prediction**, not the
actual historical DSP output. Current old/new generations and their cached
current blend weight are held fixed. Captured sourceHz maps one common sample
offset into each generation's coordinate. Source51 uses each own raw carrier;
otherwise the current global carrier is extrapolated on the captured rate and
historical global phase is explicitly unknown. The zero-shift/current sample
must bit-match the actual cached inModel, and raw age1 must bit-match dry.

A predeclared exploration may fit positive gain (existing0..4 range) per shift
on the older112 samples and evaluate the newest16 as a strict holdout. It must
first require raw table support newest age>16, so held-out input was not used
in source-array construction. Keep zero-shift+gain and all33 shifts separately;
compare held-out raw errors and report fit/conditioning/noise/null failures.
Tie order favors zero then smallest absolute shift; no target/output gain,
normalization, limiter, attack or noise-removal policy is implied.

All128×33 matrices and raw input are audio-equivalent **owned temporary data**.
Only scalar errors, chosen offsets, input/source identities and failure status
may survive; delete the sidecar through the DSP Lab run workspace after scalar
analysis, including failed/interrupted attempts. No private dump enters Git,
network, the MPC or a persistent listening page. Current input oracle54 must be
off because its inModel deliberately is not the table predictor.

This preparation imports only the text generator and writes source/provenance.
There is no compiler, renderer, waveform generation, audio read, device or
production action. The runner and explicit bounds still require root review.
