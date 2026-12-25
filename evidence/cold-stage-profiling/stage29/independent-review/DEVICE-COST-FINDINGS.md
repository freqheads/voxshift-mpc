# Current29 core0 cold-stage diagnostic

Both device partner gates pass. Inclusive cost reading is valid under root's bound admission; **no production CPU, deadline, speedup or causal admission follows**. This is a new fixed-core prefix diagnostic, and the original unpinned miss remains retained.

The plain core0 outer wall maxima are **4.210019 ms** for 800 Hz downshift and **5.809849 ms** for 110.5 Hz upshift. These are direct maxima of the 128 retained plain rows in each new diagnostic prefix, not a production gate or a comparison with the original unpinned run.

The independent review checks 75 bindings, all four actual child exits 0, both validator exits 0 and all 21 device checks/JSON passes, exact 131,072-byte paired output digests per case, all 512 outer callback rows with 0→0 endpoints, 128 stage snapshots per case, valid/monotone stage counts, explicit allocation 1/release 1/live 0 lifecycle and finalized cleanup. Actual `/usr/bin/taskset -c 0` argv, tool path/hash/version, allowed/online CPU evidence, source/build/probe identities and the finalized native prerequisite agree. Root separately observed overall coordinator exit 0; no separate device parent exit receipt was supplied to this reviewer.

All means below use **all 128 callbacks**, including callbacks with no call to an event-driven stage. Units are instrumented **thread CPU ms per callback**. Every row remains in [device-gates-and-costs.json](/private/tmp/voxshift-cold-stage29-independent-source-review/device-gates-and-costs.json) and [stage-deltas-all-callbacks.csv](/private/tmp/voxshift-cold-stage29-independent-source-review/stage-deltas-all-callbacks.csv).

| Inclusive stage | 800 Hz downshift mean | 110.5 Hz upshift mean |
|---|---:|---:|
| Entire tick, including nested stages | 4.357176 | 5.617156 |
| Analysis/pitch observation | 2.715109 | 2.344255 |
| Cache push | 0.308527 | 0.308082 |
| Capture cycle | 0.327024 | 1.979883 |
| Tune target, nested in capture when applicable | 0.142447 | 0.857858 |
| Source prefill, nested in capture | 0.053496 | 0.328264 |

Analysis/pitch observation is the largest recorded child scope in both cases: 347.534002 ms total thread CPU for 800 Hz downshift and 300.064587 ms for 110.5 Hz upshift. Capture is also substantial for the upshift case: 253.425076 ms, containing the 109.805784 ms tuning and 42.017794 ms prefill measurements where those scopes nest. These values must not be added as exclusive work. Cache push records about 39.5 ms total in each case.

The three per-sample stages each record 16,384 calls. Capture/tune/prefill record 408 calls over 117 callbacks for 800 Hz downshift, and 342 calls over 117 callbacks for 110.5 Hz upshift. Analysis's maximum per-callback thread CPU is 3.023412 ms at index 124 for 800 Hz, and 2.909954 ms at index 93 for 110.5 Hz. Capture peaks at index 11 in both new diagnostic cases: 0.438375 ms and 2.287250 ms respectively. The complete callback context is retained rather than selected away.

The report preserves **256 callback rows and 1,536 stage-delta rows**. Deltas are integer differences between successive cumulative snapshots; the terminal released snapshot is excluded as a timing row. Plain and instrumented outer callback clocks are retained without a performance comparison. Session thread CPU differs from outer process CPU. Instrumentation clocks/enqueue effects, inclusive nesting, post-callback drains, fixed-core launch and prefix-only process allocation all alter the context. No nested/overhead subtraction or outer-minus-stage attribution was made; an absent or changed event here cannot explain or disprove the old unpinned failure.

The audit and cost read performed no recipe/validator import, rerender, build, device/private/Git action or edit outside this review folder. Generated audio was already discarded by owned cleanup; output identity is supported by actual validator exit/gate/digest evidence. The two fixed prefixes and one pair per case provide no repeated-trial, installed-app, automation/state, listening, physical-delay or default-promotion acceptance.

Audit SHA256: `aeb930288853b65da06f06280801c06e0b940c110f439ca57c2b5eaca9b926ad`.
