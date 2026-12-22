# P100 Output gain checks

Output is a VoxShift-only control: Little AlterBoy exposes no corresponding
trim. Its functional law is amplitude gain `10 ** (dB / 20)` from −24 to +12 dB.
The native engine applies it after Drive and dry/wet blending. The Bypass
crossfade follows gain; full Bypass returns delayed dry audio without trim.
These checks concern static, Bypass-off captures, matching the adopted P100
audible context. Automation/ramp and Bypass precedence need separate checks.

`comparison/parameter100_output.py` uses the pinned DSP Lab `rms` and `db`
primitives. It does not open files, load plugins or own temporary audio.

`output_gain(output_db)` returns the ideal amplitude multiplier. It rejects
nonfinite, boolean and out-of-range values with `ValueError`; it is not an exact
native float32 `powf` oracle.

`interpret_output_measurements(zero_trim, trimmed, output_db, policy)` consumes
two existing `measure_audio` views, each containing `full` and `windows`. Match
the same view and source/observed windows in both records. It returns per-channel
full/window RMS gain, signed dB error, and the adopted 0.05 dB RMS-only screen.
Zero baseline RMS is inconclusive, and zero output from nonzero baseline is
explicitly flagged. Records are detached and unchanged. Missing fields raise
`KeyError`; malformed, nonfinite or mismatched values raise `ValueError`.

`measure_output_gain(zero_trim_audio, trimmed_audio, output_db, policy,
observed_frames=None)` accepts finite same-length stereo float32 recordings.
Bounds, when supplied, are the same integer `[start, stop)` recording frames in
both arrays. Default is the complete recording, including startup and tail.
Expected audio is the zero-trim output times the declared ideal gain, computed
in float64. The report preserves known-law residual RMS/peak, raw RMS/peak and
counts above unit amplitude. It never estimates or fits delay, gain or polarity.
Undefined relative residual dB is `None`; exact-zero residual also has an explicit
boolean. Audio is unchanged and no buffers are retained after return.

The caller must verify the same input, source/build, physical controls/readbacks,
program and timing, differing only in Output, with zero-trim Output=0 and Bypass=0.
Use retained baseline artifacts and DSP Lab's validated float32 reader; do not
make a new host or silently rerender successful captures. For example, after
verifying two existing core measurement JSON records:

```python
from parameter100_output import interpret_output_measurements

result = interpret_output_measurements(
    zero_measurement['fixed_neutral_time'],
    minus12_measurement['fixed_neutral_time'], -12, policy)
```

RMS gain can agree despite polarity inversion or latency error; inspect the
known-law residual separately. Counts above 1 describe floating headroom, not
proof of clipping. No overall or reference-fidelity verdict is generated.
