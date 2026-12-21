# Exact finalist ABI and state gate

P001 and P002 pass the actual native parameter ABI, preset routes, edited-state byte roundtrip, cross-instance state, legacy-state restore and finite-control readback checks. Both comparator builds pass these same checks. The two finalist binaries and both comparators retained their expected hashes before and after testing.

Strict invalid-control safety **fails for all four binaries**. Each has 10 nonfinite readbacks when NaN is supplied; NaN Output, Drive and Mix each produce nonfinite audio. The finalists have exactly the same failure signatures as B088 and original. Infinity and finite out-of-range probes remain recorded. Existing failures were preserved; no model or plugin source was changed.

Test scope: 48 kHz, block 128; fresh instance for every invalid-control case; 55 invalid-control cases per binary (220 total), 32 finite-control reads and 14 preset routes per binary. Input is deterministic seed-89 stereo noise, plus zeros and impulse. No reserved inputs or vendor code were accessed; audio remained in memory.

Delay-compensated dry and bypass errors are below 1e-6, but are not bit exact. State is byte exact. This is a functional compatibility/safety assessment, with no fidelity, listening, hardware or deployment approval.
