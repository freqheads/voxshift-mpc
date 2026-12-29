# Source-clock51 single controlled case

The source-only runner is `source51.py`. Its frozen metadata-only preparation is
[plan01](../../../../evidence/blocked-pitch/dropout42/source-clock51-plan01/plan.json),
SHA-256 `90c8e0ff1bd95a360f1cb105236b726f065ea6d6dff1e84836100ea53955c946`.
Preparation performs source/provenance reads only: no C++ preprocessing,
compilation, waveform generation, metrics, media reading or device action.

This reuses the unchanged capture50 binding, source generation, dependency and
observation helpers without changing their globals. DSP Lab owns subprocess
transport, temporary workspaces, provenance and spectral primitives. The only
case is the original five-second `script-sine-phase0` at 44.1 kHz / block 128, with
its original 229,320 frames, 56 padding zeros, controls, script edges and supports.
No natural voice, new grid, target49 clock, gain-law or production change is
included. Retained source/gain/audio outcomes are descriptive, not acceptance.

The baseline is capture50 enabled, with complete PCM SHA-256
`505afc50091e6e682ba7ec6a2e915260271730bc63ad88718a8e87ddbb119c32`.
The three roles are capture50-on, source51-disabled and source51-enabled, each
with TRACE0/1. All use capture50 = 1; only the last uses source51 = 1. Baseline and
disabled PCM must equal actual50; all role TRACE pairs must be exact. Disabled
common 232 fields equal baseline. Enabled protects 212 common fields exactly:
all except six source/inModel reads, four correlation/reference, two model gains
and eight dependent audio fields. Target reads, globals, captured geometry,
actual attempt observations, tracker/controls/gates and extrema stay exact.

The observer keeps the first 232 field expressions literal and has 243 fields in total after appending:
three raw source-phase fields and eight table mean-squares. Mean-squares use
double sum(value * value) / actual N within the existing accepted-table extrema scans;
no second scan, table reader, FFT, sqrt or DSP write. All eight energy columns
must exactly equal baseline over the full trace, retaining unavailable NaNs.
At every accepted capture, birth/accepted/table-observed masks must agree and
enabled new source phase must exactly equal already-advanced global input_phase.
Both valid generations' phases must be finite in [0, 1). Recurrence is source
reviewed; this pilot does not claim a fitted/tolerant runtime recurrence oracle.

The existing forced-window model/read/voiced coverage must remain 1, safety
failure maxima 0, and eighteen fixed wet 110 Hz magnitudes must remain within 0.1%
of same-run capture50-on. All existing fixed events, raw projections, selected
capture/peak contexts and complete attempt/accepted/fallback lists are retained.
No phase/gain fitting, callback timing or sonic/default/MPC promotion follows.

Root must first review the exact plan and source, then execute once inside the
maintained shared outer bound (120 seconds; compiler/render children 30 seconds):

```python
from dsp_lab.workspace import run_case
command = [
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/.sdk-tools/continuity50-env/bin/python',
    '-I', '-B',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/research/blocked-pitch/dropout42/source-clock51-runner01/source51.py',
    'execute', '--plan',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/source-clock51-plan01/plan.json',
    '--reviewed-plan-sha', '90c8e0ff1bd95a360f1cb105236b726f065ea6d6dff1e84836100ea53955c946',
    '--output',
    '/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/evidence/blocked-pitch/dropout42/source-clock51-run01',
]
result = run_case(command, timeout=120, capture_output=True, text=True)
result.check_returncode()
```

The phase is serial with core dumps disabled. Its DSP Lab workspace removes
owned audio, dense traces, binaries and copied closures on exit; result JSON and
actual dependency receipts survive. Failure retains the result and blocks
interpretation. No execution has been performed by the runner author.
