# Drive input-level response preparation

Agent 030 prepared a record-only comparison of the adopted D220 ladder before
target signal capture. [The prospective policy](agent030-compression-plan.md)
has SHA-256 `37d36f3dab8c1b0c76191ba7d877cab77aecd85fa67f205d36913abafea5618d`.
No native or reference plugin has been hosted by this work, no baseline audio
has been read or remeasured, and no DSP source has changed.

The analysis keeps input-referred H1 gain, both-channel overall RMS growth and
H2..H8 tonal changes separate. It reports adjacent 12 dB intervals and the full
24 dB input span. Output/input slope and gain reduction are numeric observations;
this work does not add a compression tolerance or sonic-identity pass.

The current own-source Drive path uses a biased rational shaper and two amount
blends, so its unity-high-pass nonlinear weight is `amount**2`. The rational
branch's decreasing finite-amplitude slope means the infinitesimal gain need
not survive at higher levels. Bias permits even harmonics. These statements
describe source, not measured native behavior or Little AlterBoy's internals.
Three steady amplitudes cannot identify a unique vendor transfer function,
oversampling law, attack, release or hysteresis. Agent 029's SS220 work handles
the separate low-level gain question.

## API

[`comparison/parameter100_compression.py`](../../comparison/parameter100_compression.py)
adds two plugin-specific operations and reuses
`parameter100_drive.interpret_core_d220`:

- `interpret_d220_level_response(measurements, policy)` consumes an existing
  `parameter100_features.measure_audio` dictionary. It returns detached
  per-window raw H1..H8/bands/RMS, input-referred gains, H2..H8 dBc, prominence
  masks and three interval slopes/gain reductions. The expected rate is 48 kHz;
  input levels are peak dBFS, RMS levels are RMS dBFS, ratios are dBc, slopes
  are dB output change per dB input change, and time bounds are sample frames.
- `compare_d220_level_response(reference, candidate, policy)` consumes two
  such records at the same input and physical Drive setting. Signed errors are
  candidate minus reference. It keeps level errors, compression errors,
  absolute harmonic errors and dBc errors distinct. The prominence mask is the
  adopted union, including harmonics present in only one processor.

Both functions own no files, processes, plugin instances or audio. They do not
fit or normalize anything and do not mutate input. The caller must verify the
capture/runtime/input/binary/control provenance and retain the original records.
Missing fields raise `KeyError`; malformed, nonfinite, wrong-rate, mismatched
window/band or nonincreasing-level data raise `ValueError`. Zero RMS returns
`None` for logarithmic observations. H1-dependent interpretation below the
adopted -80 dBFS fundamental floor is explicitly inconclusive; raw ratios remain
visible. H2..H8 prominence additionally requires the adopted -40 dBc floor.
The core harmonic record covers channel 0, while RMS remains per channel.

After the approved framework supplies verified core `measurements.json`
records, choose the same declared view for both processors, for example:

```python
from parameter100_compression import compare_d220_level_response

# These are already verified detached feature dictionaries, not audio arrays.
result = compare_d220_level_response(reference_features, candidate_features, policy)
for interval in result['intervals']:
    print(interval['input_peak_levels_dbfs'], interval['channel0_h1_slope_delta'])
```

No wrapper in this module searches private inputs or arbitrarily selects a
latency view. Root supplies the approved view and verified records. The full
response includes original band observations, without recomputing those bands.

## Validation and remaining work

All [12 focused checks](agent030-tests.log) passed on exact proportional,
compressive, expansive and decreasing-output identities, both-channel RMS,
input peak/RMS units, level-dependent ratios, union-only harmonics, exact floors,
silence, malformed records and ownership. A generated mathematical signal
`sign(x)*sqrt(abs(x))`, measured with the existing DSP Lab-backed descriptors,
recovers the expected 0.5 H1 and RMS slopes. That is a descriptor/interpretation
calibration, not a native/reference plugin result. No audio is persisted.

Run the checks with the immutable published-package interpreter:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent030_compression_test.py
```

Reproduce the synthetic scalar/provenance report with:

```sh
/private/tmp/voxshift-main-pin-verify-env/bin/python -B evidence/parameter-100/agent030_reproduce.py
```

[The scalar report](agent030-compression-preparation.json) binds the prospective
policy, adopted protocol, helper/descriptor/source/test bytes and runtime
attestation. Its source hashes describe this preparation's acquisition time.
Actual comparison remains pending verified completed baseline records for all
seven Drive settings. No fidelity or listening claim follows from preparation.
