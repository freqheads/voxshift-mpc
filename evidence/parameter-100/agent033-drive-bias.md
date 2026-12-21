# Agent033: compiled C033 Drive bias orientation candidate

C033 is ready for a separately authorized native capture. It is derived from
the frozen baseline project, not the production header containing the later
Robot fix. Its only source changes are:

```cpp
float bias=-0.12f*amount,v=x*(1+amount*24)+bias;
float clipped=(v/(1+std::fabs(v))-bias/(1+std::fabs(bias)))/(1+amount*2);
```

The absolute value in the zero-reference denominator is necessary. Merely
changing the bias sign while leaving `bias/(1+bias)` introduces an erroneous
nonzero static output at zero input. With the correction, the exact real law
is `S_minus(x,a)=-S_plus(-x,a)`, `S(0,a)=0`, and `S(x,0)=x`. The existing 10 Hz
high-pass and outer Drive blend remain unchanged: a constant input settles to
`(1-a)*input` as before. Drive100 therefore rejects settled DC; the candidate
does not replace the baseline's partial DC blend with a different filter.

The H2 phase evidence motivating this discrete own-source change is the
hash-verified agent031 baseline: five jointly prominent H2 differences span
160.7..177.8 degrees, while H3 differences are approximately -1.1..-5.8 degrees.
On a settled sine, the candidate reverses even harmonics and preserves odd
harmonics and all harmonic magnitudes. This is a source-law hypothesis, not
identification of reference internals, output phase fitting or proof that the
complete native processor improves.

Eight own-source tests pass. They check the exact sign identity across the
rational branch crossings, all-Drive zero-reference behavior, exact Drive0,
finite outputs, analytical small-signal derivatives, input immutability,
invalid arguments, retention of existing output projects, and all 21 declared
Drive/level periodic-sine predictions. The full 32768-point calibration has
zero transfer-grid symmetry error. Its largest complex coefficient errors are
8.33e-17 for even reversal and 2.26e-16 for odd preservation. These are analytic
float64 calculations; they do not claim native float32 or complete STFT output
agreement. No streaming DSP or host framework was added.

The complete isolated native plugin compiled through the unchanged
`parameter100_native.build_project` SDK Builder integration, with no warnings.
The entry and plugin manifest are byte-identical to the baseline. All eleven
parameters, presets, meter/state code, latency, tail, smoothing, pre-gain,
compensation and blends are preserved. `P100_OBSERVER_EXPORT=0` adds no export,
and `VOXSHIFT_EXPERIMENTAL_FORMANT=0` explicitly repeats the baseline default.

| Artifact | Location / SHA256 |
| --- | --- |
| Compiled candidate | `/private/tmp/voxshift-p100-c033-project/build/native/voxshift.dylib` |
| Binary hash | `43c768cec8877c506e0ca7e337810ac322cf9dc0b4a3fe1aa0e0ef919d35882d` |
| Candidate VoiceEngine hash | `ceaf7275ae2004a8aed45a1dec88d9be171867528c93f622cd20c82cb5fbfb17` |
| Build proof | `agent033-build.json` |
| Build proof hash | `cdfb96815aae2019b6826f50019cb0d86ea7d294cb880620962eee675e175785` |
| Source derivation | `/private/tmp/voxshift-p100-c033-project/model-provenance.json` |
| Derivation hash | `53009d00d26c9f01ffe9dd63c27a450c3b58d913aee9d953ee5f81d5d098364d` |
| Analytic calibration | `agent033-source-calibration.json` |
| Calibration hash | `5da3252b99bcf7a7e02e8a05f9c17eb479c671e5861db8848b500dc6706351bc` |
| Full handoff | `agent033-summary.json` |
| Handoff hash | `35008e171a68c16f315467e3d788cc71fd4a4e1b4688f178048f6637a88a9784` |

The measured Drive magnitude and compression gaps remain open. The handoff
retains agent031's existing results for all seven Drive settings, all three
D220 levels, H125 and all four anonymous natural anchors. It labels them prior
baseline measurements, not C033 capture. For example:

| Drive100 input peak | Baseline reference H1 gain | Baseline native H1 gain | Baseline native minus reference RMS |
| ---: | ---: | ---: | ---: |
| -30 dBFS | +12.573 dB | +13.933 dB | +1.364 dB |
| -18 dBFS | +2.404 dB | +7.373 dB | +4.643 dB |
| -6 dBFS | -9.651 dB | -2.409 dB | +7.244 dB |

At Drive100 the measured high-level H1 output/input slope remains -0.005 for
reference versus 0.185 for native. High-input H2 remains about -22.2 dBc versus
-41.3 dBc, and Drive50 low-input H3 remains about -88.8 dBc versus -29.9 dBc.
Bias inversion alone cannot resolve these discrepancies. The approximately
2.7 dB neutral wet gain discrepancy is also unchanged and remains separate.

Next, the coordinator can approve this exact binary for the existing framework:
D220/H125 at Drive0/5/10/25/50/75/100 and all D001..D004 anchors at Drive0/50/100,
using the adopted physical controls, timing/reset/latency policy and union
harmonic masks. Retain each D220 level and every natural anchor. There is no
candidate-specific gain, delay, polarity, window or control fit. This work has
performed no plugin loads, audio renders/reads, reference binary access,
installation, production DSP changes, commits or listening evaluation.

Reproduction and API: `docs/PARAMETER100_DRIVE_BIAS_API.md`; source checks:
`agent033_calibration.py`; retained logs: `agent033-tests.log` and
`agent033-build.log`.
