# Natural51 full-clip diagnostic

This source-prepared pilot checks the existing complete local clips 04 and 06
with their original Drive 0 controls, one-second zero suffix and framing. It
adds no source recording, crop, reference capture, preview or target/gain change.
The natural bridge and hard-disabled 243-field observer are documented in
[bridge contract 02](../natural51-consumer-bridge01/CONTRACT02.md).

Frozen source inputs:

- Runner `natural51.py`: SHA-256
  `d07b8054d9da45fe7d9b594af5ae860ad658c9bc0a0ae611b36d293000d773cf`.
- [Plan 05](../../../../evidence/blocked-pitch/dropout42/natural51-plan05/plan.json):
  SHA-256 `1955cd157c8e811fcb6867e8dbea752df4ebfb60b81f3fe5e6de7433c2b458a3`.
- Natural observer: SHA-256
  `0086f1e60fcb612338c1ec18d1f1eea912ae234c35a400c1ea2170649a7c1e34`.

Preparation only reads source and retained metadata/provenance. It does not
read private recording bytes, preprocess or compile C++, generate waveforms,
calculate audio metrics, render, touch the MPC or alter the persistent audition.
Root must review the final runner, plan and independent audit before execution.
Plan 01 is retained unexecuted: its draft metadata key did not match the final
observer. Plan 02 corrects that key and requires the emitted false guidance
flag, whole-trace off/zero status/target/publication fields and exact natural
effective publication semantics. Plan 03 adds a nonempty accepted-birth
requirement; Plan 04 adds exact model/render/voiced coverage against SDK. Plan
05 retains the same guards and computes eligible-without-model exposures before
those guards, so a failed coverage comparison retains its diagnostic counts.
All earlier plans remain unexecuted. No source input or observer changed.

The five fixed roles are SDK old-global, capture50 disabled, capture50 enabled,
source51 disabled and source51 enabled. Every role has TRACE 0 and TRACE 1,
giving ten builds and twenty captures over the two clips. The SDK and disabled
capture50 outputs must equal the retained actual SDK complete PCM; SDK first 97
trace columns must equal the sealed natural50 stream. Disabled capture50 also
preserves common 196 fields and eight table energies. Enabled capture50 protects
109 tracker/global/gate fields against SDK and exact full-trace model validity,
render activity, voiced weight and cached voiced flags. Body/suffix eligible
without-model counts remain visible, including on a failed coverage guard. Disabled source51 preserves enabled
capture50 complete PCM, common 232 fields and all eight energies. Enabled
source51 protects 212 common fields, including targets/construction, and all
eight energies against enabled capture50. Accepted-birth coverage must be nonempty. All accepted phase births must equal
global input phase exactly; valid phases must remain finite in [0, 1).

The observer hard-disables request guidance, sets its inert target to zero and
requires arm zero. The runner checks request/synthetic/publication flags over
every frame, including status, target Hz/period/confidence and last synthetic
publication sample (whose declared initial value is zero). The observer exposes
no separate first/changed guidance fields; that gap is explicit in the plan. No `n50_output_gain` field or new curve observation is added.

Existing natural50 chronology runs with the 243-field index, then immediately
loses its large sparse dictionaries before any report write. Reports keep all
model-entry summaries, technical event counts, admission exposures and gain/
reference intervals. Same-frame contexts are frozen from every original
natural50 model entry and its post-entry peaks, including the existing boundary
offsets; no candidate-favorable selection occurs. Additional detector/gate/
calibration rows retain every full-range publication from reset through the
role's first model entry. Each role retains raw dry, periodic, innovation, wet
and output levels and peaks across the full body, suffix and transport. These
are descriptive levels, not an RMS artifact detector or natural pitch truth.

Source and numerical guards retain failures. At most one dense trace exists
at a time: full-trace hashes support cross-role equality, then compact summaries
are computed and the completed trace is closed and removed. DSP Lab owns the
outer binary/source workspace and a nested per-clip audio workspace; no audio,
dense trace, duplicate private probe or listening output survives this phase.

Root's bounded invocation is:

```python
from dsp_lab.workspace import run_case
command = [
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/.sdk-tools/continuity50-env/bin/python',
    '-I', '-B',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/research/blocked-pitch/dropout42/natural51-runner01/natural51.py',
    'execute', '--plan',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/natural51-plan05/plan.json',
    '--reviewed-plan-sha', '1955cd157c8e811fcb6867e8dbea752df4ebfb60b81f3fe5e6de7433c2b458a3',
    '--output',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/natural51-run01',
]
result = run_case(command, timeout=240, capture_output=True, text=True)
result.check_returncode()
```

The whole phase is serial with a 240-second outer bound, 30-second compiler and
renderer children and disabled core dumps. The larger outer bound covers ten
builds, twenty complete natural captures, exact trace hashes and compact scalar
analysis; it makes no callback performance claim. No listening, hardware,
zero-miss or production acceptance follows from this diagnostic alone.
