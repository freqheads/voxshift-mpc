# Checked integral-history prototype

Worker094 prepared a private shared DSP Lab candidate that removes repeated
fractional-delay setup from integral sinc-history taps. It keeps the existing
interpolation arithmetic, coefficient/accumulation order and finite rejection.
The maintained repositories, plugin defaults and dependency pin are unchanged.

The proposed checked `DelayLine::IntegralWindow` borrows prepared storage. It
validates the full integer-age window and exact capacity representability once,
then advances integer ring positions. It retains `a + fraction*(b-a)` rather
than reading the raw sample directly: zero times nonfinite arithmetic and
signed zero are observable legacy behavior. Cursor failures/exhaustion are
transactional. Callers keep history and the floating-point environment stable
until consumption ends. The sinc reader only selects this path when declared
and actual capacities agree; other cases keep the old path.

Production, disabled-contraction and fast-contraction policies each pass
312,816 ordinary reads, 173,044,920 cursor reads and 1,517,568 complete sinc
comparisons exactly for float/double. Complete sinc comparisons include result
booleans and untouched sentinel output on rejection, phase modes, signed zero,
subnormals, finite extremes, NaN/Inf and capacity mismatches. An additional
positive control verifies why raw-sample substitution would be incorrect.
Existing resampling/noallocation contracts and capacity-representation rejection
checks pass.

Seventy complete synthetic consumer cases match the archived worker085
baselines exactly, including all output samples, ten stems, full aggregate/
reference/two-lane observations, guidance/capture schedules and object size.
Five rates and two compiler policies are covered. No baseline was rendered
again. No private or reserved vocal was read.

ARM32 and Linux ARM64 compilation succeeds. ARM64 assembly shows the fast tap
branch using integer indexing plus the retained interpolation operations,
while age conversions/clamping remain only in the fallback. This is structural
compiler evidence. CPU savings, actual ARM execution, native/VST3 formats,
new vocal behavior and production readiness are not established by this study.

[Scalar evidence and complete patch](../evidence/rolling100/integral-history094.json)
records the source identities. Private source, protocol, commands and results
are in `/private/tmp/voxshift-rolling100-094`; `API.md` there documents the
proposed API, lifetime, units, bounds and runnable example. Root review,
maintained shared API/tests/docs, package/published-pin verification and actual
callback measurements are still required before promotion.

A small maintainable CI proposal is supplied separately as
`focused-regression.patch` in the private artifact root. It extends the existing
resampling contract program and its allocation hooks, without adding the large
archived read-count cohort to routine CI. The proposal passes production,
disabled-contraction and fast-contraction builds locally.
