# F500 single-configuration worker

Use `/private/tmp/voxshift-formant-500` and
`/private/tmp/voxshift-formant-env/bin/python`. Read the DSP Lab skill at
`/Users/cnolet/.codex/skills/dsp-lab/SKILL.md` and `PROTOCOL.md` here.
Root assigns one `TNNN` configuration and matching agent number NNN.

The sealed development gate passed: native 544 cases, independent 140 cases,
dirty reset 40 cases and both 210-case exact source controls. Verify
`development-seal.json` SHA-256
`76613acf7e56dcb2c2b85bbe7ae636ecbd79b6d386659fa250822ebbb850f5d4`
and its path/hash records before execution. The v3 manifest SHA-256 is
`5a60643cd553a380b33dfa714ea8036db8bcef98fee3543cabbacb11e6c69165`.

Run exactly once, substituting the assigned identifier:

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant500.py \
  --candidate-id TNNN \
  --manifest /private/tmp/voxshift-f500-models-v3/candidates.json \
  --output /private/tmp/voxshift-f500-runs/TNNN \
  > /private/tmp/voxshift-f500-TNNN.log 2>&1
```

Use a 900000 ms command deadline and outer tool yield of 1000 ms. Verify the
output and log do not exist beforehand. Never repeat a failed or successful
capture, overwrite output or impute missing cases. Preserve/report a failure.
The existing runner builds through SDK Builder, uses DSP Lab transport/workspace
and metrics, independently rereads all 210 cases and four calibrations, retains
source/build/scalars/provenance, then disposes successful broad-search audio.
Disposed audio is unavailable for later listening/rehashing.

Do not edit comparison, scripts, framework, requirements, generated projects or
historical reports. Do not spawn children, change thresholds, fit gain/delay,
host a new reference, or access any new F500 reserved manifests/inputs/outputs.
No protected vendor code or cryptographic protection inspection is authorized.

After success, run the local report selector (substitute the assigned ID):

```sh
/private/tmp/voxshift-formant-env/bin/python \
  evidence/formant-500/reproduction/write_worker_report.py TNNN
```

It writes your new `evidence/formant-500/agentNNN-report.json` with summary/build
hashes, completeness, score, both natural shifted views and every component
regression group. It requires complete independent verification and rejects an
existing report. On capture failure write a failure report instead; preserve all
partial output. Finish promptly with the score, worst regression, report path
and success/failure so the next queued worker can start. These are development
measurements with no identity, listening or promotion verdict.
