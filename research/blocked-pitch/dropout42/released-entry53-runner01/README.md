# Released-entry53 isolated natural check

This source-prepared runner is `released53.py`, SHA-256
`f71e5ac79885107ba028394768881ca0daba2319a737543d55064cb22c8c1672`.
[Plan 01](../../../../evidence/blocked-pitch/dropout42/released53-plan01/plan.json)
has SHA-256 `e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e`.
Preparation only reads source and retained scalar/provenance records. It does
not read recording bytes, preprocess/compile C++, run metrics or render, modify
a preview or touch the MPC. Root owns review and execution.

The [source contract](../released-entry53-consumer01/CONTRACT.md) changes only
the previous index at a successful fresh capture when the existing voicing
state is exactly zero. SDK old-global is the independent baseline. Capture50,
Source51 and Fresh52 macros are explicitly zero in every role; Released53 is
0/0/1 for baseline, disabled and enabled. No epsilon, new attack, gain law,
window-duration gate, selector or threshold is introduced. All Fresh52 failures
remain retained; the complete cohort is unchanged.

All original full clips 04/06, accepted Drive 0 controls, 44.1 kHz / block128 and
chronological zero suffix/framing stay fixed. Six builds and twelve captures
are serial, with a 180-second outer bound and 30-second compiler/render children.
The existing 193 protected fields and 50 declared previous/read/gain outcomes
are unchanged from Fresh52. Baseline actual-SDK PCM and original97/common196
bridges, disabled common243/PCM, all TRACE pairs, current/new-array observations,
raw new reads, capture clocks, detector, gate and coverage remain exact.

The runtime records existing current/previous indices and prior-frame voiced
weight at every original model entry. With this serialized tick and no reset
at those entries, prior-frame weight is the pre-capture predicate state. Every
entry must retain its same-frame capture. At exact zero, previous/current must
alias and both raw source/target read sides coincide. With any nonzero prior
weight, enabled must preserve the baseline previous-index choice. Both branches
must have nonempty coverage. No weight tolerance or time cutoff is used.

The unchanged explicit-input `fresh52.compact` helper supplies direct entry128
and raw-level observations without changing its globals. Only protected cached
baseline publication fields are reused after their full-trace projection
matches. No giant all-event chronology or 243-field sparse dump is recalculated.
Existing first128, fixed original entry/peak, full body/tail levels and all
failures remain visible. These are descriptive observations, not an artifact
threshold, quality pass or new listening preview.

Only one dense trace exists at a time and is closed/unlinked after guards and
compact observations. DSP Lab owns per-clip scratch and binary/source workspaces
with failure cleanup. The preserved user audition is untouched.

After independent source review, root can invoke:

```python
from dsp_lab.workspace import run_case
command = [
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/.sdk-tools/continuity50-env/bin/python',
    '-I', '-B',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/research/blocked-pitch/dropout42/released-entry53-runner01/released53.py',
    'execute', '--plan',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/released53-plan01/plan.json',
    '--reviewed-plan-sha', 'e59a5a031d2f07a7cc350e9f6210fa4d539e4ab76c68b7e79390ebab4660076e',
    '--output',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/released53-run01',
]
result = run_case(command, timeout=180, capture_output=True, text=True)
result.check_returncode()
```

The bound is wall time only. This is an endpoint-policy ablation, not an
acquisition, overall kick, callback deadline, monitoring latency, hardware,
listening or production acceptance claim. No default, pin, main, installation,
restart or device change is included.
