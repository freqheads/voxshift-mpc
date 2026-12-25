# Actual FFT-pitch setup-owner lifecycle check

First attempt passed46checks with0failures under both compiler-default and
off contraction on native ARM64. No compiler diagnostics or corrections were
needed. The result is `attempt001/result.json`, SHA256
`bb27bc9003838ffb344f23a09158c43de2acc40aa4f580c22ef707d7af9bbb03`.

The probe includes the actual current consumer `VoxShiftRuntimePolicy.h` and
uses the full27 macro recipe plus noneditable published DSP Lab27 commit
`000e7576c145216fbe9337f85f4b565112726754`. All59 installed header hashes and
bound source/recipe files matched before and after. Compiler argv/version,
dependency manifests, source/header/binary hashes and complete stdout are in
the retained result. No generic type/setup policy was copied into the probe.

Checks cover unprepared access/push/reset; actual44.1k W704/cadence29 geometry
and policy; two nonconstant query publications at1383/1412; zero new/delete
during tested push/reset/continuation operations; unsupported reprepare and
injected next-new failure preserving pointer/public state/complete curve;
continued original query clock; reset retaining its allocation;48k and96k
capacity, caller-scaled literal budgets, queries/reset; setup replacement,
destruction and allocation/deletion positive controls.48k/96k query inputs are
constant; the44.1k input exercises actual FFT-curve queries.

Setup44 observed one new/no delete; setup48 and setup96 each observed one
new/one delete. The injected failure observed exactly one new attempt, one
injection and no delete. Every tested hot phase observed zero new/delete.
Unsupported setup's exception storage observed one new/one delete outside the
hot path; the prepared owner itself remained intact. Destruction freed the
retained allocation outside processing. Regular/aligned C++ new/delete hooks
are instrumented; this is not a general malloc/syscall allocator audit.

DSP Lab removed the compilation workspace and disposable binaries. Only source
and concise evidence remain. No local jobs remain. This check has no CPU timing,
audio render, sound/consumer admission, device, network, Git or maintained-code
claim or changes.
