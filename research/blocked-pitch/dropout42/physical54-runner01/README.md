# One-script physical phase pilot

This source-prepared adapter isolates physical 110 Hz phase/frequency
continuation on the original scripted 220 Hz input at 44.1 kHz / 128 frames. It does
not add a natural-vocal or production claim. The three roles are frozen51,
observation-only54 and physical54, each with TRACE0/1. Controls, input,
capture geometry and original scripted edge positions remain unchanged.

The original fixed causal anchors are edge-1 at 66166 and 132322. For each
channel, the observer reconstructs the actual blended complex 110 Hz partial
from captured coefficients and actual old/new target carriers. Continuation
must follow the anchored 110 Hz phase without a fitted gain, phase, delay or
polarity. Positive real-wave amplitude is `2*C/2048`; this common FFT scale is
independent of captured table size. Per-sample increment and anchored phase
errors must stay within 2e-8 cycles; the unfitted actual-reader/analytic-partial
check allows 0.1 percent of the known input peak. Every accepted birth inside
the critical spans must be qualified.

The protected 231 ordinary fields, all cached coefficient/geometry witnesses,
observation-only common243 and full PCM bridges must pass. All role TRACE
pairs must be exact. Raw steady/event projections and levels survive even
when a phase guard fails. A peak reduction alone is not the objective.

After root reviews the exact frozen plan, its bounded invocation is:

```python
from pathlib import Path
from dsp_lab.workspace import audio_workspace, run_case

repo = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
with audio_workspace():
    result = run_case([
        str(repo / '.sdk-tools/continuity50-env/bin/python'), '-I', '-B',
        str(repo / 'research/blocked-pitch/dropout42/physical54-runner01/pilot54.py'),
        'execute', '--plan',
        str(repo / 'evidence/blocked-pitch/dropout42/physical54-plan01/plan.json'),
        '--reviewed-plan-sha',
        '661264299afc26ca7d1fd5c32fdfab6f7d1fd9db79485e336d2dcf40b6ded95c',
        '--output',
        str(repo / 'evidence/blocked-pitch/dropout42/physical54-run01'),
    ], timeout=180, capture_output=True, text=True)
    result.check_returncode()
```

Each serial compiler/render child is bounded 30 seconds; the root outer process
is bounded 180 seconds. DSP Lab owns all temporary files. Core dumps are
disabled; full audio and dense traces are deleted after scalar evidence is
retained, including failed attempts. This pilot must stay separate from
oracle54, source projection54, admission54 and entry52/53 interventions. It
retains the original live-Hz Nyquist predicates and supports only this
low-tone ablation, with no high-band, CPU, device or listening acceptance.
