# Fresh02 commands — not executed during source preparation

Root must review the source/audit and bind a fresh coordinated window first. The build/probe recipes use only the new02 root and published27; no01 binary, plan or successful capture is substituted.

```sh
PY=/private/tmp/voxshift-fft-published27-env/bin/python
ROOT=/private/tmp/voxshift-cold-stage02
"$PY" "$ROOT/build_cold_stage02.py"
"$PY" "$ROOT/build_probe_cold_stage02.py"
"$PY" "$ROOT/execute_cold_stage02.py" plan --target native \
  --quiet-window cold-stage02-native-root-reviewed --output "$ROOT/plan-native02.json"
"$PY" "$ROOT/execute_cold_stage02.py" run --plan "$ROOT/plan-native02.json" \
  --quiet-window cold-stage02-native-root-reviewed --output "$ROOT/native-run02"
"$PY" "$ROOT/execute_cold_stage02.py" plan --target device \
  --native-summary "$ROOT/native-run02/summary.json" \
  --quiet-window cold-stage02-device-root-reviewed --output "$ROOT/plan-device02.json"
"$PY" "$ROOT/execute_cold_stage02.py" run --plan "$ROOT/plan-device02.json" \
  --quiet-window cold-stage02-device-root-reviewed --output "$ROOT/device-run02"
```

The example window strings authorize nothing; root supplies real fresh names. Device requires the fresh02 native four-process exit/identity result plus both zero-exit validator command receipts and JSON gates. Plans freeze all recipes, compiled source maps, probes, binaries and command templates before capture. Capture outputs stay in owned DSP Lab scratch through equality validation, then cleanup. Existing verified SDK remote cleanup removes only exact owned temporary paths. No install, restart, affinity, priority, governor, service or project change is part of this diagnostic.

Both compositions still run once each in plain/instrumented form on the fixed original synthetic128-callback prefix. Record exit failures even when stdout/metadata is complete. Do not interpret a failed process's stage data, retry a favorable01 process, combine versions' timing rows or treat diagnostic clocks/overlap as production headroom evidence.
