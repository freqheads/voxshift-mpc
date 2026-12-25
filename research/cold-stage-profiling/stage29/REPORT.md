# Current29 core0 cold-stage result

All four fresh native children and all four fresh device children exited 0. Both per-case output/control/FP/ABI2/lifecycle gates passed in each phase; native validators passed 20 checks each and device validators 21. Each plain/instrumented pair returned byte-identical finite 131,072-byte output. All 128 device callback endpoints per child were 0/0, all records were valid, owner release was acknowledged before close, and local/remote cleanup completed. The native parent has an actual finalized `run_case` exit 0/argv receipt. Root separately observed device coordinator exit 0.

The plain core0 outer wall maxima were **4.210019 ms** (`rich-800-p-12`) and **5.809849 ms** (`rich-110.5-p+12`). These new fixed-core 128-callback prefixes do not replace or disprove the original unpinned miss, and grant no production CPU/deadline acceptance. No cross-window speedup or scheduling/core/frequency cause is claimed.

Inclusive instrumented thread CPU, mean ms across all 128 callbacks:

|Stage|800 Hz down|110.5 Hz up|
|---|---:|---:|
|Entire tick, nested stages included|4.357176|5.617156|
|Analysis/pitch observation|2.715109|2.344255|
|Cache push|0.308527|0.308082|
|Capture cycle|0.327024|1.979883|
|Tune target, nested when applicable|0.142447|0.857858|
|Source prefill, nested in capture|0.053496|0.328264|

Analysis/pitch is the largest recorded child scope in both cases. Capture is also substantial for 110.5 Hz upshift and includes tuning/prefill. The three per-sample stages each record 16,384 calls; capture/tune/prefill record 408 calls over 117 callbacks for 800 Hz and 342 over 117 callbacks for 110.5 Hz. All 128 callback rows/case and all 1,536 stage-delta rows remain in the evidence; no cold row is excluded.

Stage costs are inclusive/nested with clock/enqueue and drain/cache context. Thread CPU differs from outer process CPU. No stage sum, nested/overhead subtraction, corrected production CPU, repeated-trial inference or speedup interpretation was made. Prefix-only buffers and taskset change the context from the original unpinned full run. Natural material, automation/state, listening, installed-app underruns, physical monitoring delay and default promotion are outside this diagnostic.

Shared DSP Lab pin: `a565afbbbfeeaeebe193451c12f1a19dc6deb69a` (`1.2.0.dev29`), exact 59-header binding; source14 anchor `546ee62`, full 27 selector4/startup1 definitions. Both libraries/probes were rebuilt under checked current compiler/SDK/PATH identities because historical29 compiler-byte proof was incomplete. The initial unexecuted source-only freeze and all three corrected source-review findings remain indexed as metadata.

See [evidence/index.json](../../../evidence/cold-stage-profiling/stage29/index.json), [independent gates/costs](../../../evidence/cold-stage-profiling/stage29/independent-review/device-gates-and-costs.json), [all stage rows](../../../evidence/cold-stage-profiling/stage29/independent-review/stage-deltas-all-callbacks.csv) and [stage/API map](../../../evidence/cold-stage-profiling/stage29/independent-review/METADATA-MAP.md). Some large audit JSON is whitespace-compacted only; parsed objects are verified identical and original/archived hashes are indexed. Process/gate/capture JSON bytes are exact. No build, run, device, network, Git or temporary-workspace cleanup was performed for archival.
