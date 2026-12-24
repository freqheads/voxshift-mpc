# Public runtime integration check

Run the bounded current-source check from a clean checkout after installing the
repository's full DSP Lab pin into the same interpreter:

```sh
python -m pip install -r requirements-dsp-lab.txt
python tests/throughput_runtime.py --output build/throughput-runtime-default
python tests/throughput_runtime.py --fp-contract off --output build/throughput-runtime-off
```

Choose a fresh output directory on each run. No historical checkout, private
recording, `/tmp` campaign tree, plugin host or device is needed. The runner
requires the pinned shared API that records the actual compiled binary hash.
It uses the installed package; it does not search sibling checkouts or replace
an archived environment.

Compiler policy definitions and capability checks come from the same
`plugins/VoxShift/scripts/runtime_build.py` adapter used by the build command.
Both requirements pins must match the installed full commit. Independent probe
assertions use the public policy table to verify the selected macro values.

The nine comparisons compile the actual selected engine from the public source:

| Composition | Exact witness |
| --- | --- |
| Default Studio | Omitted selectors equal explicit Studio/strict selectors. |
| Rolling strict | Default runtime profile equals explicit profile0. |
| Eager, deferred8, cached-double, cached-float | Each declared profile preserves its own reset/replay stream across the two tick partitions. |
| Paired double | Complete output and eight stems equal cached-double. |
| Paired session | Complete output and eight stems equal paired-double. |
| Paired periodic | Complete output and eight stems equal paired-session. |

The fixture derives from the existing `rolling100_040_legacy_probe.cpp` control
recipe and `rolling100_037_adaptive_probe.cpp` coherent stereo cases. It covers
44.1 and 48 kHz, equal/phase-offset/antiphase/one-sided channels, automated Pitch,
Formant, Link, Mode, Drive, Mix, Gain and Bypass, nonfinite input sanitation,
reset at75% of each stream, and the complete declared40ms zero-input tail. Each
case runs twice on the same prepared instance and compares every emitted float
bit against its first pass, including signed zero. Rolling runs require nonzero
model activity, finite output/telemetry, correct reset/sample clocks, zero
model/filter/history-read failures, and zero fixed queue. No fitting,
normalization or new sound tolerance is applied.

`summary.json` records the full installed commit, compiler and full argument
order, source/probe/policy hashes, each actual compiled binary SHA-256, complete
output hashes, actual selected macro values, and hashes of every file in the
compiler-emitted dependency closure. The `.d` files survive as scalar provenance;
the shared runner removes compiled probes and generated result streams. Build
diagnostics are retained, including the existing unused-variable warning for
cached profiles without ReadSession. Flags match the established integration
recipe (`-O2 -Wall -Wextra -pedantic`), with the selected contraction policy.

This is a bounded integration check. The tick partitions do not exercise an
SDK callback boundary. Full research diagnostics, actual optimized-route usage,
the complete250-case numerical/spectral/harmonic gates, actual native/VST3
state/lifecycle, hardware CPU and transformed response retain their separate
source-bound checks. A pass does not establish independent pitch/formant truth,
listening, physical monitoring latency or production admission. Zero queued
samples does not establish instantaneous source acquisition or transformed
response. Studio remains the default; the current65Hz callback deadline and
the retained response failures remain blockers.

The historical source extraction check remains:

```sh
python tests/runtime_reuse.py --output build/runtime-reuse.json
```

That command has its own frozen Git reference and purpose. This current-source
matrix complements it and does not rewrite its fixtures, metrics or reports.
