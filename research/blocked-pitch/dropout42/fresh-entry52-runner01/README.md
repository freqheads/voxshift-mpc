# Fresh-entry52 isolated natural check

The source-prepared runner is `fresh52.py`, SHA-256
`c7ca09fb68958db8aea5c19b32875b38a1a061b5e53895c43bdeb62d7304a464`.
[Plan 01](../../../../evidence/blocked-pitch/dropout42/fresh52-plan01/plan.json)
is SHA-256 `e4138dd3da720ba974e86060bc126616ab7aac9a5d20e47fe2b3dfefe37746cc`.
Preparation reads source and retained scalar/provenance files only. It does not
read recording bytes, preprocess or compile C++, render, run audio metrics,
modify the audition or touch the MPC. Root owns review and any execution.

This tests only the SDK old-global baseline plus the default-off fresh-entry52
previous-index ablation. Capture50 and Source51 are zero in all three roles;
their source changes are not compiled into the experiment. The existing 243
observer columns are reused with one compile-role metadata field. See the
[consumer contract](../fresh-entry52-consumer01/CONTRACT.md).

The three roles are unchanged SDK, fresh52 disabled and fresh52 enabled, each
with TRACE 0 and TRACE 1. Both original complete clips 04/06, Drive 0 controls,
44.1 kHz / 128 frames and their established chronological zero suffix/framing
stay fixed. The six builds and twelve captures are serial, bounded to 180
seconds overall and 30 seconds per compiler/render child. This bound covers
processing and scalar work and makes no callback CPU claim.

SDK and disabled complete PCM must match the retained actual SDK, SDK first 97
trace fields must match sealed natural50, and SDK common 196 fields must match
the sealed natural51 SDK observation. Disabled common 243 must exactly equal
SDK. Every TRACE pair must be exact. Enabled protects 193 fields and permits
50 fields that follow previous-generation selection, blended reads, old-side
support ages, correlation/reference, gain or dependent audio. Tracker/global/
gate/current/capture clocks, model/render/voiced coverage, current geometry,
new source/target extrema and mean-squares, and new raw source/target reads are
protected. Unchanged array-write expressions are established by source review;
existing scalar observations are not a new full-array byte hash.

Every nonempty fixed original model-entry set must remain exact and have a
same-frame successful current-generation capture. Enabled previous/current
indices and old/new source/target reads must coincide at those entries. Existing
model/filter/future/stale safety counters stay zero. The SDK-only source has no
tentative-attempt seam: unavailable attempts are explicitly labelled, while the
actual accepted-current-capture mask is compared over the complete transport.

Whole-trace guidance/status/target/publication fields remain zero, and natural
effective estimates retain their original bits and confirmation flags. A
protected full-trace publication projection proves reuse of the prior baseline
publication rows; changed gain/reference fields are excluded from that cached
projection. No expensive all-event chronology or full 243-field sparse dump is
recomputed. Reports retain first-128-frame levels/gain ranges at every original
entry, fixed original entry/peak same-frame contexts, complete body/tail levels
and each role's own whole-transport peak contexts. These are descriptive stage
observations, not artifact thresholds or natural pitch ground truth.

Only one dense role trace exists at a time. After full guards and compact
observations it is closed and unlinked. DSP Lab owns nested per-clip scratch and
the binary/source workspace, including failure cleanup. No audio, dense trace,
duplicate source probe or preview survives the run.

After independent source review, root can invoke:

```python
from dsp_lab.workspace import run_case
command = [
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/.sdk-tools/continuity50-env/bin/python',
    '-I', '-B',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/research/blocked-pitch/dropout42/fresh-entry52-runner01/fresh52.py',
    'execute', '--plan',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/fresh52-plan01/plan.json',
    '--reviewed-plan-sha', 'e4138dd3da720ba974e86060bc126616ab7aac9a5d20e47fe2b3dfefe37746cc',
    '--output',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/fresh52-run01',
]
result = run_case(command, timeout=180, capture_output=True, text=True)
result.check_returncode()
```

Both natural cases remain listening failures. This ablation cannot explain the
earlier admission gap and does not establish later-peak, CPU, hardware, latency
or production acceptance. No gain law, gate, attack, selector, default, pin,
installed package or device change is included.
