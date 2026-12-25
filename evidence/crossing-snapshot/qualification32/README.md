# Crossing snapshot: retained qualification

This records the native and static-code checks for the opt-in
[crossing-result snapshot](../../../docs/CROSSING_RESULT_SNAPSHOT.md).
The tested `AdaptiveVoiceTracker.h` SHA256 is
`477d71f6583f80dc83e3689e32accc0454686e9e6d937bb30eb3030d35a8781f`.
Compiled shared headers come from DSP Lab
`8a2b8359943843c3a99485769f4d340724faedc1`.

- [Tracker and A55 report](REPORT32.md): five native comparisons and actual
  full-consumer object inspection. Static copy reduction is not a CPU result.
- [Complete-engine and lifecycle report](whole-engine32-001/REPORT.md): exact
  output/eight-stem comparisons and six lifecycle cohorts, with 48 checks.
- [Retention index](retention.json): original and retained paths, sizes and
  hashes. Generated streams, audio, executables, objects and caches are absent.
- [Source recipes](../../../research/crossing-snapshot/qualification32): original
  plugin-specific fixtures and commands, preserved without rewriting their
  identities or historical paths.

Reports describe their own completed stages. Later SDK compilation does not
retroactively change a report's original scope. Fresh SDK/member/signal,
callback, wrapper/state and production-default admission are separate checks;
these native results alone do not grant them.

The previous replay study and its failed deadline observation remain in
[qualification30](../../interleaved-pitch/qualification30/README.md).
