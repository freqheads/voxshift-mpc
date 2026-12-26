# Qualification 34 source recipes

These are the plugin-specific recipes that produced the completed
[evidence bundle](../../../evidence/blocked-pitch/qualification34/). They
compose DSP Lab's published APIs; no shared DSP implementation or framework
header body is vendored here. `composition.json` remains the separately owned
28-definition candidate composition.

- `sdk/`, `member/` and `capture/` preserve the exact original build, member,
  admission and synthetic-cohort recipes and their recorded source histories.
- `format/` preserves the format recipes, prebinding histories and first
  sandbox-abort source lineage. The structured failed process and unchanged
  desktop recovery are retained with the evidence.
- `local-consumer/` and `independent-review/` retain the named consumer and
  metadata-review sources.
- `quality-policy/` retains the unchanged numerical threshold policy.
- `publication-map.json` explicitly maps the completed source/metadata inputs.
  `retain_completed34.py` is the one-study retention recipe; it uses DSP Lab
  `sha256`/`write_json` and an owned `audio_workspace` for export staging.

The retention command used the published dev32 interpreter:

```sh
/private/tmp/voxshift-blocked34-published-env/bin/python -B \
  research/blocked-pitch/qualification34/retain_completed34.py
```

It performs text/metadata retention only. It never runs a plugin, compiler,
test, render, network, Git or device operation. It requires fresh publication
destinations and the recorded local sources; it refuses to overwrite an
existing bundle. The exact first export was inspected and its derived layout
made smaller before review; that adjustment is explicit in the retention
index. Originals were rehashed and were neither changed nor cleaned up.

Absolute `/private/tmp` and local SDK paths in the historical recipes identify
the completed runs. Copying the recipes does not recover generated binaries,
private fixtures, installed packages, licensed frameworks or retired source
artifacts. These recipes are an archive, not a portable replay promise.

For current development, use the maintained
[tracker](../../../plugins/VoxShift/src/AdaptiveVoiceTracker.h),
[runtime policy](../../../plugins/VoxShift/src/VoxShiftRuntimePolicy.h),
[backend guide](../../../docs/BLOCKED_PITCH_BACKEND.md),
[DSP Lab guide](../../../docs/DSP_LAB.md) and
[build/install guide](../../../docs/BUILD.md). Shared runtime mechanisms
remain in DSP Lab at the recorded immutable pin. Selection, composition,
signals, units, thresholds and acceptance policy remain plugin-specific.

This archive includes no unfinished CPU/device or response results and grants
no listening, natural pitch/formant-ground-truth, physical-latency or default
promotion acceptance. The three public voice reports are aggregate-only; all
recordings and private per-case provenance remain local.
