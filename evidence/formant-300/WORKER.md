# One frozen F300 candidate

You are one NEW distinct agent in the third100-agent investigation. Work in
/private/tmp/voxshift-formant-300 and read docs/FORMANT300_API.md and the DSP Lab
instructions /Users/cnolet/.codex/skills/dsp-lab/SKILL.md.

Run only your assigned Dxxx:

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant300.py --candidate-id Dxxx --manifest /private/tmp/voxshift-f300-models/candidates.json --output /private/tmp/voxshift-f300-candidates/Dxxx
```

Use exec_command timeout_ms200000; short timeouts kill commands. In functions.exec,
outer yield1000 is fine, then functions.wait on the returned running cell.
Never overwrite existing outputs. One exact-configuration transient operational
retry may use fresh Dxxx-retry1; preserve/report both attempts. No tuning/retries
for mathematical failure. Existing complete outputs are audited, not rerendered.
NEW005 specifically audits the existing D005 smoke result (98cases), hashes and
aggregate reconstruction without rerendering it.

80declarations D005..084,98cases each across f100/f200 namespaces. Primary score
uses60naturalnonzero cases equal10inputs×6formants; lower candidate-minus-B088
mixed dB improves. Return actual score_db/components, worst shifted component
regression, finite/complete status, summary path and binary hash; full source
hashes remain in summary. No sonic or listening-equivalence claim follows.

No source/model/generator/adapter/protocol/installed-plugin edits, commits, pushes
or child spawning. NO NEWprivateF300manifest/audio/output access. Old F100/F200
inputs are development and the fixed harness inputs; no new reference capture.
Never inspect protected vendor code, licensing/DRM, decrypt/unpack/debugdump/patch.
Generic infrastructure belongs in DSP Lab; do not create another harness.
