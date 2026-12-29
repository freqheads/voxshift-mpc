# Fixed-frame source prediction check

This adapter is prepared for root review. It has not been compiled or executed.
The metadata-only `prepare` step reads source and retained scalar JSON, never
the vocal bytes. The existing SDK-bcf engine, full natural04 transport, original
accepted controls, 110 Hz render gate, 0.35 ms model-gain setting and arm0 are
fixed. All source51/capture50/oracle54/entry52/entry53/Physical54 corrections
remain disabled.

Two serial binaries are required: observation0/TRACE0 and observation1/TRACE1.
Both full PCM hashes must equal the retained SDK
`e8e46c1ec9aad01da05df9aa8f4334e1267dc9e5e9a7f7e71c738a077f6a23f4`.
The observed common243 hash must equal released53-run01's SDK
`da0221b68d342d51773ed08916ee2790cc039728466470be3cc51ea3ec48e63b`.
There is no processing correction or signal-quality pass implied by equality.

Only frames 17796, 17922 and 464889 produce sidecar records. Each holds the
fixed 32-field header, chronological stereo input128 and source predictions
for all 33 shifts (0, -1, +1, ..., -16, +16 input samples), 8,736 native doubles
in total. A valid record requires exact current dry/raw and source-cache/zero
shift values, available models/reads and raw table support newest age >16.
The selected Sinc reader is borrowed by const reference and its existing
float32Fma/neon4 arithmetic remains unchanged.

Per channel, each shift fits only one gain in 0..4 on the older 112 input samples;
the newest 16 are a holdout. All 33 training/held-out scores, conditioning, unit-gain
scores, zero-shift gain and the training-selected shift survive as scalars.
Invalid observations and zero/nonfinite fit energies remain failures. Exact
training ties follow the fixed shift order, never held-out results.

These are **frozen present-model retrospective predictions**. Historical
global carrier values are unknown in this SDK role. Improved held-out scores
would support a subsequent causal hypothesis; fitted scores neither change the
audio nor establish a release-quality source predictor.

After root reviews the exact plan, run through DSP Lab's outer workspace and
process bound. From the repository root, the root-owned invocation is:

```python
from pathlib import Path
from dsp_lab.workspace import audio_workspace, run_case

repo = Path('/Users/cnolet/Documents/ChatGPT/VoxShift Plugin')
with audio_workspace():
    result = run_case([
        str(repo / '.sdk-tools/continuity50-env/bin/python'), '-I', '-B',
        str(repo / 'research/blocked-pitch/dropout42/source-projection54-runner01/projection54.py'),
        'execute', '--plan',
        str(repo / 'evidence/blocked-pitch/dropout42/source-projection54-plan01/plan.json'),
        '--reviewed-plan-sha',
        'd2fd3e6ed0b77a67ab802947b027d836dea85de103048b20e3b51b98c8abfa95',
        '--output',
        str(repo / 'evidence/blocked-pitch/dropout42/source-projection54-run01'),
    ], timeout=90, capture_output=True, text=True)
    result.check_returncode()
```

The outer process limit is 90 seconds; each of two compiler and two render child
calls has a 30-second bound. Core dumps are disabled. DSP Lab owns all temporary
source copies, binaries, input/output arrays, dense trace and sidecar. The
`finally` path records cleanup on success or failure. Only source identities,
commands, metadata, complete hashes and scalar errors survive in evidence.
No browser, reference plugin, MPC action, listening, CPU timing, production
default or quality-promotion claim belongs to this check.
