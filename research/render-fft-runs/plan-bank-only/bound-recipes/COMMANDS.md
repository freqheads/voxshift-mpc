# Future root execution commands

Source preparation only: none of these commands was run here. Root must first finish shared publication and its separate default/off compatibility gate. Use the existing coherent SDK compiler/PATH setup. Guard-test stage derives the platform C++ include directory from xcrun and records its CXX/CXXFLAGS policy. Preserve all failures; do not repeat a successful or failed capture under the same recipe/output identity.

One-time final binding for both studies, after a fresh noneditable published installation. Replace the pin placeholder with the actual reviewed40-hex commit:

```sh
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/bind_published28.py --pin <actual-published40hex-pin>
```

Then execute this study independently. The other candidate uses its own tree; do not overlap CPU-heavy stages or device windows.

```sh
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py readiness
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage build
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage functional
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage probe-build
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage guard-tests
```

Create the target-bound native plan with the matching original17 native binary:

```sh
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/compare_render_fft28.py plan \
  --target-identity native \
  --baseline "/private/tmp/voxshift-finite-render28/studies/plan-bank-only/projects28/full/reference/build/native/voxshift.dylib" \
  --candidate "/private/tmp/voxshift-finite-render28/studies/plan-bank-only/projects28/full/candidate/build/native/voxshift.dylib" \
  --pin17-reference "/private/tmp/voxshift-pitch-band-cpu/projects/reference/build/native/voxshift.dylib" \
  --probe /private/tmp/voxshift-finite-render28/studies/plan-bank-only/probe28-native \
  --build-receipt /private/tmp/voxshift-finite-render28/studies/plan-bank-only/build28-full.json \
  --quality-receipt /private/tmp/voxshift-finite-render28/studies/plan-bank-only/source-functional28-full.json \
  --root /private/tmp/voxshift-rolling-startup \
  --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/native-plan28.json
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage native-preflights \
  --plan /private/tmp/voxshift-finite-render28/studies/plan-bank-only/native-plan28.json \
  --quiet-window root-owned-study28-plan-bank-only-native \
  --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/native-preflights28
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py admit --target native --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/native-admission28.json
```

The native admission is explicitly full60 preflight quality only, with no timing/CPU claim. Root reviews it before creating the independent ARM plan:

```sh
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/compare_render_fft28.py plan \
  --target-identity device \
  --baseline "/private/tmp/voxshift-finite-render28/studies/plan-bank-only/projects28/full/reference/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" \
  --candidate "/private/tmp/voxshift-finite-render28/studies/plan-bank-only/projects28/full/candidate/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" \
  --pin17-reference "/private/tmp/voxshift-pitch-band-cpu/projects/reference/build/FreqHeads - VST - VoxShift/VST/voxshift-arm64.so" \
  --probe /private/tmp/voxshift-finite-render28/studies/plan-bank-only/probe28-arm64 \
  --build-receipt /private/tmp/voxshift-finite-render28/studies/plan-bank-only/build28-full.json \
  --quality-receipt /private/tmp/voxshift-finite-render28/studies/plan-bank-only/source-functional28-full.json \
  --root /private/tmp/voxshift-rolling-startup \
  --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/device-plan28.json
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py stage --stage device \
  --plan /private/tmp/voxshift-finite-render28/studies/plan-bank-only/device-plan28.json \
  --quiet-window root-owned-study28-plan-bank-only-ARM \
  --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/device28
/private/tmp/voxshift-render28-published-env/bin/python /private/tmp/voxshift-finite-render28/studies/plan-bank-only/admit_render_fft28.py admit --target device --output /private/tmp/voxshift-finite-render28/studies/plan-bank-only/device-admission28.json
```

The window names identify root-owned serial quiet windows; these commands do not coordinate or create a quiet window. Full device preflights precede timing. Any prospective stop, failed quality gate, missing raw row, failed process, changed input/control/source, wrong target, own-output drift or incomplete cohort blocks device admission. Keep the resulting failure evidence; no successful callback result is claimed by this preparation.
