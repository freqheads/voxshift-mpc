# Short RMS windows and stationary harmonic shape

The retained 10 ms RMS-ratio changes are **not by themselves evidence of
amplitude modulation**. A stationary, constant-coefficient mathematical control
nearly reproduces the 220 Hz/H20/quarter-phase observation. This establishes a
measurement confound, not actual renderer stationarity or listening acceptance.
No audio, dense trace, private input/reference rows, plugin or device was used.

Define two infinite, constant-amplitude harmonic series at 44,100 Hz:

```text
x[n] = sum(k=1..20) sin(2*pi*k*(220*n/44100 + 0.25))
y[n] = sum(k=1..20) sin(2*pi*k*(110*n/44100 + 0.25)).
```

Their coefficients never change. Both have constant long-term energy. Their
rectangular-window RMS values vary because each window contains a different
fraction of the concentrated harmonic waveform. For a window starting at
`j*N`, define `L[j]=10*log10(E_y[j]/E_x[j])`, where `E` is mean square. This is
the RMS ratio expressed in dB; the reported adjacent change is
`abs(L[j+1]-L[j])`.

| Observation/control | 10 ms, N=441 | 50 ms, N=2205 |
|---|---:|---:|
| Stationary H20 quarter-time-shift, fixed frame-zero window starts, maximum adjacent change | 4.153167986 dB | 0.772875052 dB |
| Retained candidate wet/source, maximum | 4.153649616 dB | 0.798943767 dB |
| Retained candidate final/source, maximum | 4.129800817 dB | 0.795230543 dB |
| Retained candidate wet/source, median | 0.164394306 dB | 0.772910737 dB |
| Stationary single-sine shift, same frame-zero windows, maximum | 0.797028413 dB | 0 dB |
| Retained steady220 final/source, maximum | 0.793427904 dB | 0.122793817 dB |

The theoretical H20 series changes about 4.15 dB without AM, very close to the
candidate wet result. The pure-sine control also explains why about 0.8 dB
can appear in 10 ms windows without a varying amplitude. These are independent
controls, not a fit to captured PCM. Actual renderer harmonics, phases,
innovation, drive, onset/tail, model rebuilds and pitch error remain unmeasured
by this calculation. The retained short finite witness has too little stable
support to attribute every maximum to stationary shape. The 50 ms excess over
this specific mathematical control remains an unresolved measurement.

## Exact discrete window equation

For `z[n]=sum(c[k]*exp(i*k*omega*n))`, with real-signal conjugate symmetry, let
`d[m]=sum(c[k]*c[m-k])`; then `z[n]^2=sum(d[m]*exp(i*m*omega*n))`.
The exact mean square of `N` samples, starting at `a`, is

```text
E_N(a) = d[0] + 2*Re sum(m=1..2H) d[m]
         * exp(i*m*omega*(a+(N-1)/2))
         * sin(N*m*omega/2)/(N*sin(m*omega/2)).
```

The sine quotient is the discrete rectangular-window response. Cross terms
between harmonics remain when the window is not coherent with the waveform;
it is incorrect to replace every such window's energy with `sum(A[k]^2)/2`.
Here 10 ms spans only **1.1 target cycles and 2.2 source cycles**. At 50 ms the
source spans 11 whole cycles but the target spans 5.5.

A continuous-time shape-independent check follows from positivity. If a
nonnegative periodic squared waveform has period `P`, mean `mu`, and a window
length `(m+r)*P`, its average lies between `m*mu/(m+r)` and
`(m+1)*mu/(m+r)` for `0<r<1`. Its full phase-dependent RMS range is therefore
at most `10*log10((m+1)/m)`. At 10 ms, adding independent source and target
ranges gives a conservative 4.771212547 dB bound. At 50 ms the corresponding
continuous bound is 0.791812460 dB. These continuous bounds are explanatory;
the discrete equation above is the appropriate sampled-signal calculation.

The fixed analytical script also scans 4,096 phases. For the H20 quarter-time-
shift control, the adjacent 10 ms change reaches 4.189099010 dB; a derivative-
bounded grid remainder gives an upper bound of 4.189889611 dB. Other partial-
phase conventions give different numbers; common phase added to every partial
must not be confused with a time shift multiplied by harmonic number.

The script checks the discrete equation against 24 independently accumulated
scalar trigonometric sums; maximum absolute mean-square error is
`4.263256414560601e-14`. At **4,410 frames (100 ms)**, the source has 22 cycles
and target 11. All stationary controls have zero adjacent RMS-ratio change to
the declared numerical tolerance. This is an offline analysis window, not
additional plugin buffering or latency.

## Falsifiable next renderer diagnostic

Use long, stationary synthetic witnesses before interpreting short natural
windows. Keep the known 220→110 Hz equal-H20 witnesses at phases 0 and .25,
the existing pure-sine shift and identity controls, and add a known-AM positive
control. Give each a flat stable body of several seconds; keep attack, history
acquisition, gain/table settling and zero tails as separate named partitions.
Report their actual frame bounds and the original full-run unfitted metrics;
do not remove inconvenient boundary observations or infer settling from the
candidate's favorable output.

On declared stable supports, retain 10/50 ms observations but add common
4,410-frame (100 ms) coherent windows. Use the existing shared
[`harmonic_components`](https://github.com/freqheads/dsp-lab/blob/a84c476555ed2df72550e0854739cd9e94780cb2/docs/api/harmonics.md)
with recording-frame-zero phase, or `harmonic_trajectory_projection` with the
explicit known nominal trajectory and rectangular windows. Inspect its Gram/
image-leakage diagnostics. The known-basis projection is not independent F0
evidence and must not feed expected pitch into the renderer.

Retain complex coefficients, not just magnitudes. Stable magnitudes with phase
drift suggest frequency/phase error; coherent coefficient-magnitude changes
suggest changing harmonic amplitude or shape. For exactly coherent fixed
harmonics, DC plus harmonic powers form an orthogonal energy decomposition;
otherwise do not sum projected powers as though they were independent. Report
unmodeled residual energy and include enough harmonics to represent the source
and intended output. Do not normalize, align, fit gain, or retune the expected
basis to erase the original errors. Any exploratory fitted decomposition must
remain separately labelled.

Add a long-support sideband observation and a periodicity null. Compare complete
waveforms separated by 4,410 frames as one stationary repetition check, but do
not use that alone: 10 Hz AM also repeats every 100 ms. Several-second supports
and known-frequency/known-AM controls must show whether low-rate sidebands or
complex-amplitude variation persist. A fixed harmonic waveform may have strong
within-cycle peaks without a changing envelope; modulation exactly on a harmonic
cannot be distinguished from waveform shape by short-window RMS alone.

Predeclare the null tolerances from deterministic numerical controls and the
existing stable renderer baseline; inject an explicit small AM depth/rate as
a positive control and require its recovery. Test wet-before-drive, final,
periodic and innovation stems separately with model/table/gate counters on the
same supports. Persistent stable-body cycle-energy or sideband changes beyond
the controls falsify the pure-window-phase explanation. Passing this test
still supplies no listening, CPU deadline, hardware or natural-audio pass.

Reproduce the mathematics with `python3 -B analytic_window_phase47.py`.
`analytic-result.json` retains all control conventions, small scalar observations,
source hashes and grid bounds. No disposable media or native artifacts exist.
