# Exact future commands

Root executes these only after independent source review and GO. All paths are absolute. No command in this file has been run as part of this preparation. Use this interpreter and source root throughout:

```sh
TWOSUM29_PY=/private/tmp/voxshift-twosum29-published-env/bin/python
TWOSUM29_OUT=/private/tmp/voxshift-twosum29-qualification
```

Readiness, receipt reuse, matched native+ARM SDK build, unchanged native routing fixture and target probes:

```sh
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" readiness
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage guards
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage build
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage functional
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage probe-build
```

Fresh target-bound native plan, all60 untimed preflights and admission (root supplies its actual serial window identifier in place of `ROOT_NATIVE_WINDOW`):

```sh
"$TWOSUM29_PY" "$TWOSUM29_OUT/compare_twosum29.py" plan --target-identity native --baseline "$TWOSUM29_OUT/projects29/full/reference/build/native/voxshift.dylib" --candidate "$TWOSUM29_OUT/projects29/full/candidate/build/native/voxshift.dylib" --pin17-reference /private/tmp/voxshift-pitch-band-cpu/projects/reference/build/native/voxshift.dylib --probe "$TWOSUM29_OUT/probe29-native" --build-receipt "$TWOSUM29_OUT/build29-full.json" --quality-receipt "$TWOSUM29_OUT/source-functional29-full.json" --root /private/tmp/voxshift-rolling-twosum29 --output "$TWOSUM29_OUT/native-plan29.json"
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage native-preflights --plan "$TWOSUM29_OUT/native-plan29.json" --output "$TWOSUM29_OUT/native-preflights29" --quiet-window ROOT_NATIVE_WINDOW
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" admit --target native --output "$TWOSUM29_OUT/native-admission29.json"
```

Stop for root's native evidence review and distinct ARM GO. Only root creates the next authorization, after native admission. The following exact command records that root decision; it does not grant itself authority:

```sh
"$TWOSUM29_PY" - <<'PY'
from pathlib import Path
from dsp_lab.provenance import sha256,write_json
root=Path('/private/tmp/voxshift-twosum29-qualification')
output=root/'root-arm-authorization29.json'
if output.exists():raise FileExistsError(output)
def identity(path):return {'path':str(path),'sha256':sha256(path)}
write_json(output,{'schema':'voxshift-twosum29-root-arm-research-execution-v1','approved':True,'source_manifest':identity(root/'preparation-manifest29.json'),'native_admission':identity(root/'native-admission29.json'),'scope':'Root-reviewed exact-source research ARM witness and complete standalone SDK callback qualification only; no install/restart/deploy/default promotion.'})
PY
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage arm-witness-build --root-authorization "$TWOSUM29_OUT/root-arm-authorization29.json"
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage arm-witness --root-authorization "$TWOSUM29_OUT/root-arm-authorization29.json"
```

Root reviews the actual ARM witness and admits a serial timing window. Device plan/run/admission (replace `ROOT_DEVICE_WINDOW` with that actual window identifier):

```sh
"$TWOSUM29_PY" "$TWOSUM29_OUT/compare_twosum29.py" plan --target-identity device --baseline "$TWOSUM29_OUT/projects29/full/reference/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" --candidate "$TWOSUM29_OUT/projects29/full/candidate/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" --pin17-reference "/private/tmp/voxshift-pitch-band-cpu/projects/reference/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" --probe "$TWOSUM29_OUT/probe29-arm64" --build-receipt "$TWOSUM29_OUT/build29-full.json" --quality-receipt "$TWOSUM29_OUT/source-functional29-full.json" --root /private/tmp/voxshift-rolling-twosum29 --root-authorization "$TWOSUM29_OUT/root-arm-authorization29.json" --output "$TWOSUM29_OUT/device-plan29.json"
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" stage --stage device --root-authorization "$TWOSUM29_OUT/root-arm-authorization29.json" --plan "$TWOSUM29_OUT/device-plan29.json" --output "$TWOSUM29_OUT/device-callbacks29" --quiet-window ROOT_DEVICE_WINDOW
"$TWOSUM29_PY" "$TWOSUM29_OUT/admit_twosum29.py" admit --target device --output "$TWOSUM29_OUT/device-admission29.json"
```

A stopped or failed device cohort is retained and cannot receive admission. Do not retry it or run the final admission command as a substitute for reviewing its failure. The independent reviewer can reproduce the source audit with `python3 /private/tmp/voxshift-twosum29-qualification/source_review29.py`; this uses only stdlib AST/hash/JSON reads and writes its source-audit report, without importing campaign recipes.
