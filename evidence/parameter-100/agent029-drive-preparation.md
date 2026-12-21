# Drive small-signal law and measurement preparation

The current **own-source** Drive path contains two amount blends. This is a
description of VoxShift source, not a measured native response, a defect claim,
or an identification of Little AlterBoy's implementation. No plugin was hosted
or rendered for this preparation. The next step is actual input/output evidence
through the approved comparison framework.

For settled physical Drive percent `d`, let `a=d/100`, `k=1+24a`, `b=.12a`,
`c=1+2a`, and `g(v)=v/(1+abs(v))`. The static shaper returns

```text
R_a(x) = [g(k*x+b)-g(b)]/c
S_a(x) = (1-a)*x + a*R_a(x)
```

The processing loop then computes a 10 Hz DC-blocked version of `S_a`, but its
final blend uses the original wet sample `x`:

```text
H(z) = (1-z^-1)/(1-r*z^-1), r=exp(-2*pi*10/sample_rate)
y = (1-a)*x + a*H[S_a(x)]
```

Thus the unity-high-pass limit is `(1-a*a)*x + a*a*R_a(x)`: the nonlinear
contribution's effective amount is squared. This may represent an intentional
knob taper; removing one blend before measuring the reference would be an
unsupported source change. Bias subtraction makes the shaper's zero-input
value zero. It does not remove the finite-signal mean caused by asymmetry;
the high-pass removes that generated mean after its transient.

The infinitesimal complex gain is

```text
A1 = k/[c*(1+b)^2]
G_a(f) = (1-a) + a*H(f)*[(1-a)+a*A1]
```

At DC, the settled output mean is `(1-a)` times the input mean, because the
outer blend still retains the original wet sample. At 100% Drive it rejects
settled DC; at 0% it is identity. The high-pass time constant is approximately
15.915 ms. Drive smoothing is a separate 10 ms samplewise one-pole. These predictions
assume settled controls, the neutral upstream wet path and real arithmetic;
they do not simulate native float rounding, acquisition, automation or reference
processing.

| Drive percent | Predicted infinitesimal gain at 220 Hz / 48 kHz | Gain phase |
| ---: | ---: | ---: |
| 0 | 0.000000 dB | 0.000000° |
| 5 | +0.020557 dB | +0.136050° |
| 10 | +0.150805 dB | +0.300724° |
| 25 | +1.669725 dB | +0.992278° |
| 50 | +6.829504 dB | +2.009833° |
| 75 | +12.114742 dB | +2.441160° |
| 100 | +16.444375 dB | +2.602382° |

Finite-amplitude levels can give substantially lower gain. While
`abs(x) < b/k`, the biased branch remains positive and its first coefficients
are `A1`, `A2=-k*k/[c*(1+b)^3]`, and `A3=k^3/[c*(1+b)^4]`. This predicts leading
H2 and H3 peak magnitudes proportional to `a*a*abs(H(2f)*A2)*A^2/2` and
`a*a*abs(H(3f)*A3)*A^3/4` for an input sinusoid of peak `A`. These are local
Taylor limits, not full finite-amplitude distortion models. Larger inputs can
cross the absolute-value branch; no continuation of those local coefficients
is claimed there.

## Prospective low-level supplement

Root approved [P100-SS220-v1](agent029-small-signal-plan.md) before its target
audio: one 220 Hz sine with four one-second peak plateaus at -72/-60/-48/-36 dBFS,
5 ms forward level ramps,250 ms preroll and a one-second tail. The seven declared
Drive values require 14 physical native/reference outputs, all retained. The
final 400 ms of each plateau is 88 coherent cycles. No source was selected from
reference outcomes; this is a separate diagnostic, leaving core D220 unchanged.

The two lowest levels provide a convergence observation rather than an assumed
small-signal label. Record their input-referred H1 gains and difference, while
keeping absolute RMS/DC/peaks and all harmonics. Below the adopted -80 dBFS
harmonic floor, H1 gain and harmonic-ratio interpretation are inconclusive.
H2..H8 projections are a THD proxy, not total THD+N or an aliasing verdict.
The protocol's fixed band measurements preserve additional spectral energy.
No output is normalized, fitted or silently gain-corrected.

## Focused diagnostic API

[`comparison/parameter100_drive.py`](../../comparison/parameter100_drive.py)
provides these plugin-owned operations:

- `source_small_signal(drive_percent, sample_rate=48000, frequency_hz=220)`:
  detached real-arithmetic source prediction. Percent is 0..100, rate 8000..192000 Hz
  and frequency DC..Nyquist; invalid settings raise `ValueError`.
- `supplement_spec()` and `supplement_fixture()`: detached fixed policy and
  only the approved synthetic input, finite stereo `float32 (252000,2)`.
  No files, hosts or plugin output are generated.
- `measure_supplement(retained_output, policy, neutral_delay=measured_delay)`:
  uses DSP Lab RMS, harmonic and band primitives on the four fixed windows.
  Delay is one externally measured neutral integer delay, never a per-case fit.
- `interpret_core_d220(existing_measurements, policy)`: consumes agent004's
  existing three-window D220 feature records, adding input-referred gains and
  H2..H8 ratios without reading or remeasuring baseline audio. Core harmonics
  are explicitly channel 0; raw RMS remains available for both channels.

The caller owns all audio, files, processes and retention. The module owns none
and never mutates input or changes the core capture loop. Invalid audio shape,
dtype, finite values, bounds, levels or SS220 rate raise `ValueError`; missing
required policy/core-record fields can raise `KeyError`.

An input-only calibration example, **not a plugin test**:

```python
import json
from pathlib import Path
from parameter100_drive import supplement_fixture, measure_supplement

policy = json.loads(Path('evidence/parameter-100/protocol-v2.json').read_text())
source = supplement_fixture()
identity_calibration = measure_supplement(source, policy)
```

Run the eight focused tests with the published-package interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B -m unittest discover \
  -s tests -p test_parameter100_drive.py -v
```

All eight pass on known linear/polynomial signals, gain/channel ownership,
DC/harmonic identities, declared windows/levels, silence, explicit delay,
existing core-record interpretation and malformed inputs. The
[test log](agent029-tests.log) and [scalar/provenance record](agent029-drive-preparation.json)
preserve their scope. There is no native/reference measurement or listening
claim yet, and no DSP source, runtime package, plugin installation, historical
report or reserved input was modified.
