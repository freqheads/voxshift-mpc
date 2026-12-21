# P100 Drive balance and phase API

`comparison/parameter100_harmonic_balance.py` is plugin-owned interpretation of
the adopted P100 D220 policy. DSP Lab owns signal/projection/host mechanisms.
It performs no hosting, file reads, capture verification or normalization.
The caller must verify input, controls/readback, binary/runtime identities and
retention through the approved P100 framework before treating data as evidence.

## Existing magnitude records

`interpret_d220_balance(measurements, policy)` consumes the detached core
`parameter100_features.measure_audio` result, as agent030's level-response
interpreter does. The fixed 48 kHz D220 result must contain three windows,
H1..H8 channel-zero peak dBFS, stereo RMS and existing band observations.
The return value includes the existing level response plus per-window:

- H2-minus-H3 dB, preserving a weak-harmonic status.
- Even H2/H4/H6/H8 and odd H3/H5/H7 mean-square sums, excluding H1 and DC.
- Even-minus-odd dB and the roster of prominent harmonics in each group.

For an amplitude `a`, projected sinusoidal mean square is `a*a/2`.
The core -240 dBFS projection floor is retained in raw sums. Near silence,
unequal even/odd group cardinality gives unequal floor sums; an inconclusive
status prevents interpreting this as physical asymmetry. Neither grouped energy
nor H2/H3 balance establishes total distortion or identifies a vendor algorithm.
No files or references to mutable input records are retained. Missing fields
raise `KeyError`; malformed/nonfinite core features raise `ValueError` through
the existing interpreters.

## Additional phase observations

`measure_d220_relative_phase(audio, policy, *, neutral_delay=0)` accepts a
complete finite NumPy stereo `float32` array of shape `(204000, 2)`, sampled
at 48 kHz. Delay is one independently measured nonnegative integer sample
count. The helper adds it once to all three declared source-time windows:
40800..60000, 88800..108000 and 136800..156000. Each is 400 ms/88 cycles.
Wrong shape/dtype/rate, invalid delay or bounds raises `ValueError`.

It calls DSP Lab `harmonic_components` for exact 220/440/660 Hz projections on
channel zero. Complex peak amplitudes are stored as real/imaginary scalars.
Phase is in degrees relative to recording frame zero; relative Hn phase is
`wrap(arg(Hn) - n*arg(H1))`, in `[-180, 180)`. Zero complex components produce
`None`. No delay, gain, polarity, frequency or phase is fitted. Audio is neither
changed nor retained by reference. The caller owns readback/hashes, whole WAV
retention and the independently measured delay.

This rectangular projection is intentionally distinct from existing Hann
magnitude levels. Its amplitudes do not replace the core levels and need not
agree for noisy or nonstationary outputs. Raw phase is unqualified until paired
with the core magnitude record. A known delay cancels in harmonic-relative
phase, while its absolute phase and explicit window bounds remain visible.

## Matched-setting comparison

```python
from parameter100_harmonic_balance import (
    compare_d220_balance, measure_d220_relative_phase,
)

# Framework-verified full retained arrays and existing core records; no fit.
reference_phase = measure_d220_relative_phase(
    reference_audio, policy, neutral_delay=reference_neutral_delay)
candidate_phase = measure_d220_relative_phase(
    candidate_audio, policy, neutral_delay=candidate_neutral_delay)
report = compare_d220_balance(
    reference_core, candidate_core, policy,
    reference_phase=reference_phase, candidate_phase=candidate_phase)
```

`compare_d220_balance` reuses agent030's magnitude comparison, including
union prominence masks and unilateral energy, and adds balance deltas.
All signed deltas are candidate minus reference. Both phase records or neither
must be supplied; incompatible source/observed windows, schema/rate/channel,
or malformed phase records raise `ValueError`.

Qualified phase deltas require both processors' H1 to reach -80 dBFS and Hn
to reach both -80 dBFS and -40 dBc, using existing core levels. A weak harmonic
retains its raw complex/phase observation and magnitude error while its
qualified delta is `None`. Raw circular differences wrap into `[-180,180)`.
There is no universal phase-error or sonic-identity gate. Each input level is
retained separately. Returned records are detached from caller data.

Run the focused mathematical checks with the pinned DSP Lab interpreter:

```sh
python -B tests/test_parameter100_harmonic_balance.py
python -B evidence/parameter-100/agent031_reproduce.py
```

These checks use generated mathematics and neither plugin. Native function,
reference similarity and listening acceptance require separate evidence.
