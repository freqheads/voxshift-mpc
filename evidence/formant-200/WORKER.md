# One-candidate worker instructions

Each numbered NEW agent is one actual distinct launch in the user-requested
second 100-agent VoxShift investigation. Work in
`/private/tmp/voxshift-formant-200`. Your parent assigns exactly one candidate.

Read `docs/FORMANT200_API.md` and the DSP Lab instructions at
`/Users/cnolet/.codex/skills/dsp-lab/SKILL.md`.

Evaluate only your assigned frozen candidate, replacing `Cxxx` below:

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant200.py --candidate-id Cxxx --manifest /private/tmp/voxshift-f200-models/candidates.json --output /private/tmp/voxshift-f200-candidates/Cxxx
```

Use a 200000 ms command timeout. Preserve all output. An operational transient
allows one exact-configuration retry at a new `Cxxx-retry1` output. Report every
attempt; never delete or overwrite one. If the assigned output is already
complete, audit its hashes and completeness instead of rerendering. Agent059
specifically audits the existing exact B088 anchor C059.

No code, model, adapter, source, protocol, or installed plugin edits. No new
reference captures, commit, push, or child agent spawning. Never access the NEW
private F200 validation inputs or outputs. All OLD F100 data, including its
previous validation, are development data and are the adapter's fixed inputs.

Return candidate ID, complete/failed status, absolute summary path, primary
`score_db`, worst shifted individual metric regression against B088, and source
and binary hashes. Lower score is better; a positive score is a regression.
There is no perceptual equivalence claim. The two exact historical anchors are
controls and cannot be presented as new improvements.
