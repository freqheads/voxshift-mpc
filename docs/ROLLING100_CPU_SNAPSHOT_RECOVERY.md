# Rolling100 SDK snapshot recovery075

The first MPC CPU smoke attempt stopped locally while importing the frozen
SDK. `freeze005/sdk/scripts/mpc_remote.py` imports `mpc_discover.py`, which
the CPU snapshot had omitted. The retained result has empty device,
preflight and comparison records and no remote failure directory. No SSH
connection, plugin load or callback occurred. This is preparation evidence,
not CPU, deadline, sound or physical monitoring evidence.

The original attempt remains at
`/tmp/voxshift-rolling100-mpc-cpu-smoke001/summary.json`; its log remains at
`/private/tmp/voxshift-rolling100-mpc-cpu-smoke001.log`. Sources, preparation
attempts, build manifests/binaries, plans, result and old authorization were
also copied under `/private/tmp/voxshift-rolling100-075/archive`, with an
exact file manifest at `archive-manifest.json`. Originals were not modified.
The old authorization is archived evidence only and must not be reused.

## Complete SDK import declaration

`rolling100_arm_functional.SDK_PYTHON_FILES` now declares the complete
SDK-local closure: `build.py`, `signing.py`, `presets.py`, `mpc_remote.py`,
and `mpc_discover.py`. The CPU adapter uses this same declaration when
freezing its SDK. SDK script bytes remain unchanged. The adapter rejects
missing files, links outside the snapshot, and cached SDK modules whose
origin belongs to another snapshot. It does not substitute a live SDK.

The CPU snapshot archives its exact `driver.py`, hashes all five SDK Python
files and an import-preflight report, and binds those identities through the
freeze, build and plan. Historical snapshots lacking these new fields are
accepted only as explicit parent-build provenance for binary reuse. They
cannot execute through the current driver's plan reader.

The preflight launches the pinned interpreter with `-I -B` and imports the
archived functional adapter, SDK builder and verified Remote class. It
records every SDK module's exact origin and digest. It never instantiates
Remote, loads a plugin, executes a probe or generates audio. An audit hook
rejects socket and child-process operations before they occur. Tests exercise
those guards, a missing dependency, a poisoned parent module cache and a
foreign `PYTHONPATH`. An isolated child cannot inherit the parent's live
Python module cache.

The new CPU device runner repeats this import-only preflight before
constructing Remote. Existing root authorization, host-key verification,
source/binary revalidation and per-process authorization checks remain.
Provenance hashing/report writes continue to use DSP Lab; transport remains
the SDK Remote. SDK file names, the closure and snapshot composition are
VoxShift adapter policy. No shared library, package pin or DSP was changed.

## Actual isolated verification

The archived005 CPU snapshot independently reproduces the original
`ModuleNotFoundError: No module named 'mpc_discover'` under `python -I`.
The new snapshot independently imports all five scripts from its own archive.
Both full raw import records are retained under the local075 root.

ARM064's earlier `freeze001` already contains **and manifest-hashes**
`mpc_discover.py`; the audit found no missing SDK dependency there. Its
archived adapter and SDK closure also pass a fresh isolated import audit.
This audit is retrospective. The original execution did not record Python
module origins, so this does not prove which cache entries that historical
process used. ARM064's original sources, device/native records, calibration
results and overall runtime failure at8kHz remain unchanged. No signals were
rerun and no historical result was upgraded.

Nine focused unit tests pass. Ten additional actual artifact/binding checks
pass, including rejection of the old authorization for the new plan,
deliberately expired authorization bound to the new plan, changed driver,
missing SDK dependency, changed binary digest and changed parent-driver
binding. All checks ran locally without plugin or device execution.

## Binary reuse and new plan

The new build copies all six original005 native/ARM64 artifacts after
verifying their hashes and proving byte-identical complete compilation and
protocol inputs. This includes generated projects and parents, the probe,
functional signal, SDK build/signing/presets scripts, framework, host sources,
export map, SDK version, all pinned DSP Lab headers and package identity.
Only the ARM Python import policy, newly archived driver/import report and
missing transport dependency differ. The new build records the exact parent
build/freeze/driver hashes, original compiler argv, unchanged toolchains and
each copied artifact's parent path/hash. Every later build check revalidates
that reuse proof and all six binary identities. No compiler ran for075.

The complete160-cell protocol is byte-identical to005, SHA-256
`845cc3f7c03e192239ca7dfbe815efdd5ea450e3ef1ac5a9be96ceaef263e355`.
Settings, sources, rates/blocks, cases, warmup, measured callbacks, AB/BA
order, output/state equality gates, percentiles, outliers, zero CPU readings,
timer overhead and acceptance policy were not relaxed.

The ready smoke plan is
`/private/tmp/voxshift-rolling100-075/smoke-plan001.json`, SHA-256
`c60723be2bed3066358e5bc5b620338052f933c910740b0dab45621dd0cc7e3c`.
It declares `48000-128-harmonic110`, two alternating pairs, Studio063 and
rolling063. The separate full plan retains160 cells and six pairs.
Full identities and test records are in
[cpu-snapshot-recovery075.json](../evidence/rolling100/cpu-snapshot-recovery075.json).

An import-only recheck is available without device authorization:

```sh
/private/tmp/voxshift-rolling100-spline-pin-env/bin/python \
  comparison/rolling100_cpu_deadline.py preflight \
  --freeze /private/tmp/voxshift-rolling100-075/freeze001/freeze.json \
  --output /private/tmp/NEW-IMPORT-REPORT.json
```

Root must review these final bindings and issue a fresh, finite authorization
for the exact new smoke-plan hash before any callback or device operation.
The intended window remains MPC-only: other device jobs paused, Mac-only
workers may continue, inherited scheduling/application state recorded without
changes. Only synthetic binaries/libraries and later algorithmically generated
synthetic inputs may enter the owned temporary device workspace. All source,
private recordings and private audio stay on the Mac. This remains a
descriptive standalone SDK callback study, with no installed MPC audio-host,
hardware monitoring, listening or production qualification claim.
