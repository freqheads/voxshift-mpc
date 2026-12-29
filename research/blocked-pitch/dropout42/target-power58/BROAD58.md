# Controlled target-power58 study

This adapter evaluates the optional target-level policy on generated material.
It does not establish a pulse repair, perceptual equivalence, monitoring delay
or callback performance. The separate unit stage must pass first.

The original 108 stationary and 168 moving recipes remain an exact prefix.
Four separately labelled noise/silence controls follow them. Each recipe runs
at 44.1 and 48 kHz in literal-clean, candidate-OFF and candidate-ON roles.
There are four independently bounded stages: adaptive packed and ordinary
fixed-2048, each under production and disabled FP contraction. Both retain the
same 32 supported rolling definitions, including backend6 and paired FFT1.
The ordinary stage selects the existing fixed transform through setup; it is
not a production adaptive-path qualification.

DSP Lab tools316 own stereo Float32 process transport, signals, independent
YIN, spectral projections, levels, provenance, process bounds and temporary
workspaces. Runtime headers remain the separately declared58 revision. The
VoxShift adapter supplies controls, fixture equations, source/dependency
composition, analysis supports and acceptance policy.

## Prepare and run

Preparation generates synthetic arrays only in memory, freezes input/ideal
hashes, and never invokes a renderer. Use a fresh output directory:

```sh
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/target-power58/broad58.py prepare \
  --accepted-unit-result evidence/blocked-pitch/dropout42/target-power58-unit-run02/result.json \
  --output evidence/blocked-pitch/dropout42/NEW-broad-plan
```

After the exact plan and sources have been reviewed, run each declared stage
once with its own new destination. For example:

```sh
.sdk-tools/continuity50-env/bin/python -I -B \
  research/blocked-pitch/dropout42/target-power58/broad58.py execute \
  --plan evidence/blocked-pitch/dropout42/NEW-broad-plan/plan.json \
  --reviewed-plan-sha FULL_REVIEWED_SHA256 \
  --stage adaptive-packed-production \
  --output evidence/blocked-pitch/dropout42/NEW-broad-adaptive-production
```

The other stage IDs are `adaptive-packed-off`,
`ordinary-fixed2048-production` and `ordinary-fixed2048-off`. Each has a
600-second outer bound, 30-second compilation bound and 15-second complete
capture bound. A 48-second guard stops before starting a new three-role case
near the outer deadline. A separately bounded continuation may use
`--start-index` only for the first never-attempted fixed ordinal. Preserve
completed observations and every failure; do not repeat favorable cases.

## Evidence and interpretation

Each case retains raw output levels, absolute pitch/formant/leakage outcomes
for all roles, new failures versus the literal source, alpha/reason events,
exact protected-state/source-table hashes and cleanup status. OFF must preserve
complete output and observer bytes. ON must preserve source, tracker, gain,
voicing, innovation and clocks exactly; proportional controls preserve output.
Actual target-table energy is checked independently where the policy reports
a qualified match. Fallback energy remains unqualified.

Independent output YIN is separate from supplied-basis harmonic projections.
Ideal controls must identify the requested pitch, formant location or limited
odd-grid leakage before the corresponding candidate metric can pass. Coarse
or missing harmonic support remains explicitly unidentifiable and blocks a
complete numerical qualification. Formant peak location is not full-envelope
parity. Projection power proxies are not an additive physical decomposition.

AM sidebands, sample steps and source-aligned 20 ms event observations have no
validated sound-quality threshold in this study. They remain descriptive.
Lower peaks, a smaller correction, zero queued samples or broad completion
alone cannot demonstrate fewer audible artifacts or prompt transformed onset.

Per-frame traces, source-table streams, generated audio, binaries and source
copies stay in DSP Lab-owned scratch and are removed after scalar extraction
or on failure. No private recording, reference host, device, installation,
restart or comparative CPU timing is used.
