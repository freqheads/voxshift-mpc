# Cold-stage01 execution adapter — source delivery only

`execute_cold_stage01.py` is prepared for root review. It has not been imported or run by the preparer. No plans, generated input arrays, captures or device actions were created by this source task. Root owns the ongoing builds and must review this new script before capture. The earlier fixture manifest and independent source-review receipt remain unchanged.

`plan` requires the completed four-partner build and both completed diagnostic probes, plus existing probe27. It freezes all eight native/ARM partner binary hashes, all four probe hashes, recipes/receipts, compiled source14 maps, control/input policy and exact command templates before plugin output. The source helper generates and verifies the original complete selected source before selecting its fixed 16384-frame prefix; it does not read any recording or shorten algorithm history. Only the existing synthetic prefix enters transport.

`run` rechecks that closure before every partner process. It captures full26 plain/instrumented, then FFT27 plain/instrumented, once each. The existing probe27 serves plain libraries; the new post-callback POD probe serves instrumented libraries. Native uses `dsp_lab.hosts.render_float32`; device uses the existing SDK `VerifiedRemote` adapter and exact-owned temporary uploads. It changes no priority, affinity, governor, service, project, application or installed plugin.

Each composition's complete outputs live in a DSP Lab `audio_workspace` only through the existing partner identity validator. Scalar output identities, full synthetic callback/POD metadata and validator commands/results remain. A failed identity gate still retains both prospective composition captures, without interpreting any stage costs or retrying a favorable process. Fatal capture/transport failures are retained and stop the run. Finally closes local scratch and removes only exact registered remote binaries/metadata and the empty owned directory. No raw output audio is intentionally retained.

A separate device plan requires a matching successful **four-partner native summary**, both passing identity receipts and a fresh root-owned quiet-window name. It binds that prerequisite by hash. Native is mandatory, not a device qualification surrogate. Both plans fix 44100Hz,128 frames,128 cold callbacks, the original110.5-up case/control identities and the four-partner order. They perform no stage interpretation or deadline/headroom acceptance. Queue/clock/output gates remain mandatory before root interprets costs; nested overlap and instrumentation overhead remain as documented in the fixture README.

Future commands, only after root review and the appropriate coordinated window:

```sh
PY=/private/tmp/voxshift-fft-published27-env/bin/python
ROOT=/private/tmp/voxshift-cold-stage-diagnostic
"$PY" "$ROOT/execute_cold_stage01.py" plan --target native \
  --quiet-window cold-stage01-native-root-reviewed \
  --output "$ROOT/plan-native01.json"
"$PY" "$ROOT/execute_cold_stage01.py" run --plan "$ROOT/plan-native01.json" \
  --quiet-window cold-stage01-native-root-reviewed --output "$ROOT/native-run01"
"$PY" "$ROOT/execute_cold_stage01.py" plan --target device \
  --native-summary "$ROOT/native-run01/summary.json" \
  --quiet-window cold-stage01-device-root-reviewed \
  --output "$ROOT/plan-device01.json"
"$PY" "$ROOT/execute_cold_stage01.py" run --plan "$ROOT/plan-device01.json" \
  --quiet-window cold-stage01-device-root-reviewed --output "$ROOT/device-run01"
```

Root supplies the real fresh window names; the strings above do not authorize a run. All output paths must be new. The sole configured remote is the existing user-authorized MPC host192.168.1.20 with strict known-host verification. Inputs are generated synthetic material only; no private manifests/audio or acquisition paths are used. CPU endpoints are retained observations, not a causal explanation.
