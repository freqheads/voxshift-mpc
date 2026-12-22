# P100 C033 Drive bias experiment

`comparison/parameter100_drive_bias.py` creates an isolated native project from
the source-attested original P100 baseline. It does not use the current
production header or C006/C007. It changes two lines: `bias=-0.12*amount` and the
matching zero reference `bias/(1+abs(bias))`. The exact real transfer identity is
`S_minus(x,a)=-S_plus(-x,a)`; Drive0 and zero-input output remain unchanged.

`source_transfer(samples, drive_percent, bias_sign=-1)` accepts finite real
scalar/array linear amplitudes and physical Drive percent 0..100. It returns a
detached float64 array with the same shape. Sign is the discrete candidate -1 or
baseline +1. Invalid/nonfinite arguments or arithmetic raise `ValueError`. It
has no state, STFT, smoothing, host or audio I/O and does not predict complete
native output.

`analytic_calibration(phase_points=32768)` returns own-source checks and all
seven Drive values at each of the three fixed D220 input levels. Periodic
quadrature supplies H1..H8 static coefficients; the exact 10 Hz high-pass
frequency response and outer Drive blend supply settled-sine spectral
predictions at 220 Hz/48 kHz. This is analytic evidence only. The DC response to
a constant input is `(1-amount)*input`, as in the baseline. The sign change
preserves same-sine harmonic magnitudes and odd-harmonic phase and reverses even
harmonics; it cannot resolve the measured magnitude/compression gaps.
Spectral magnitudes use a -240 dBFS display floor. Weak coefficient differences
below that scale do not establish an audible or reference-fidelity difference;
the raw complex symmetry residuals remain in every analytic row.

`generate_project(output)` requires a new destination and verifies the exact
frozen baseline build, source, binary, framework, SDK Builder, completed baseline
report and measured rationale before copying. It retains the entry and manifest
byte-for-byte and writes the complete derivation to `model-provenance.json`.
`build_project(project, report_path=None)` verifies this chain before/after and
delegates compilation to `parameter100_native.build_project`. A new build
directory is required. It records compiler arguments and exact binary hashes.
Neither API loads, renders or installs a plugin, and the caller owns the new
output project. Native capture requires separate coordinator authorization.

Run the source checks and build with the pinned interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent033_calibration.py
/private/tmp/voxshift-main-pin-verify-env/bin/python -B comparison/parameter100_drive_bias.py \
  --project /private/tmp/voxshift-p100-c033-project --build \
  --report evidence/parameter-100/agent033-build.json \
  --calibration-report evidence/parameter-100/agent033-source-calibration.json
```
