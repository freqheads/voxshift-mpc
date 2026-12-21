# C006 native observation audit

C006 fails the intended separation of Pitch and Formant on these stationary
harmonic probes. Its private query is noninterfering on all 45 tested pairs,
and the clock, overlap and read-safety checks pass. Those engineering results
do not rescue the measured synthesis-family failures.

## Scope and provenance

Root approved prospective plan SHA256
`406615d0560e54f053e43f3128b863e0d0c080b5bb32c515c0e7e56c4983647d`
before any native load. The execution driver SHA256 is
`6363970f9e4d68ef6bdde831dc437ec6f96ebb4be1425c311eb37c5aaa27fb37`.
The original authorization and driver source are retained in the run directory.

The run contains five public deterministic H-envelope inputs at
65/125/250/500/1000 Hz, with Pitch and Formant independently -12/0/+12:
45 cases, each rendered once through the query-export build and once through
its export-off sibling. All use 48 kHz, block 128, Transpose, Link off,
Drive 0, Mix 100%, Output 0 dB, Bypass off and program zero. Each fresh instance
receives 250 ms silence, the unchanged two-second synthetic body, then one
second silence. No output normalization or fitted alignment was applied.

All 90 outputs, five inputs, settings, readbacks, manifests, raw counters and
features remain under
`/private/tmp/voxshift-p100-runs/agent016-c006-observer-grid-run001`.
There were no failed native captures, hidden retries or omitted matrix cases.
An analysis-only finalizer exceeded its initial ten-second command deadline;
repeating the retained-file analysis with an adequate deadline rendered no
additional audio.

The published-pin Python and DSP Lab commit
`63643e8aa908042e96864ad5cbc1815e4a34211c` were used throughout. All 3,478
runtime guard records were checked before and after capture. Source and binary
records were checked before each pair; cumulative storage and the 1 GiB free
reserve were enforced. At finalization all new runs together occupied
586,419,813 bytes, with 3,505,057,792 bytes free.

No reference plugin/binary, natural or held-out audio/manifest, licensing
mechanism or protected vendor code was accessed. No DSP source, installation,
commit or push was changed by this audit.

## Query and ABI result

The observer build SHA256 is
`55bb394a34143a44445b46e09bf8ede881430147a5d1688a7179f3e8b05fc102`;
the newly SDK-built export-off sibling SHA256 is
`084f4beca27b4bbfdb79452ca54cc90375d5be2e2cd26271c0dbe6aec2f633a7`.
All three source-file hashes and the plugin manifest agree between them.
Only the compile definition exporting the private query differs.

An independently compiled C++ `sizeof`/`alignof`/`offsetof` probe confirms the
exact generated header: observation v1 is 504 bytes aligned to eight; SDK
`AEffect` is 192 bytes, with `object` at offset 96 on this 64-bit process.
The SDK stores an `mpc::Plugin*` there, which the native export correctly
downcasts. Python never casts that object pointer. The observer adapter checks
every field offset/size and queries the native size, the eight-byte version/size
prefix and then the complete snapshot. Nine source-only ABI-double contract
checks also passed before native hosting.

The existing host stops and suspends each live instance before the callback,
detaches finite JSON and closes the instance afterwards. Every retained output
was independently reread from WAV and exactly matched the in-memory float32
samples. Every one of the 45 export-off/query pairs is byte-identical over the
complete recording, including startup and tails.

Export-off retains the same source counter/audio calculations. This establishes
export/query noninterference for these inputs; it does not establish behavior
of a fully instrumentation-free engine.

## Real synthesis-family failures

Pitch -12, Formant 0 should halve the pitch while keeping the envelope fixed.
Instead, voiced C006 output retains the input harmonic family:

| Input Hz | Expected pitch Hz | First YIN Hz | Odd expected-grid energy relative to even |
| --- | --- | --- | --- |
| 125 | 62.5 | 125.0004 | -107.53 dB |
| 250 | 125 | 250.0035 | -109.90 dB |
| 500 | 250 | 500.0272 | -108.67 dB |
| 1000 | 500 | 1000.2132 | -106.29 dB |

All alternative YIN periods are retained. The lower expected period can also
be a mathematically valid period of this output, but its odd harmonic lines
are over 106 dB below the even family. This is substantive spectral evidence
that the intended lower-pitch family was not synthesized, rather than merely
choosing the wrong YIN minimum. At the input-frequency grid, these Formant-zero
signals fit the unchanged input envelope with approximately zero dB shape
error. Supplementary analysis against input delayed by exactly 2,048 samples
also finds very small unfitted residuals: RMS 0.00000198, 0.001086, 0.002142 and
0.00000173, respectively. That supplementary diagnostic used existing outputs
and is explicitly separate from the prospective checks.

Pitch 0, Formant +12 should preserve pitch while moving the envelope upward.
Instead, the output doubles the harmonic family:

| Input/expected pitch Hz | First YIN Hz | Odd input-grid energy relative to even |
| --- | --- | --- |
| 125 | 250.0092 | -98.24 dB |
| 250 | 500.0741 | -98.24 dB |
| 500 | 1000.5869 | -90.81 dB |
| 1000 | 2001.6256 | -98.01 dB |

Pitch -12 with Formant +12 similarly produces roughly twice the input
frequency, about two octaves above its requested pitch. The latest native
P/F values are nevertheless the correct .5/1/2 ratios in every matrix case.

Formant -12, Pitch 0 gives descriptive expected-grid envelope-fit shifts of
-12, -11.95, -11.5 and -11.95 semitones at 125/250/500/1000 Hz, but fit RMS
errors are 0.87/11.37/13.86/0.46 dB. A plausible fitted shift does not erase the
large shape errors in the middle two cases. Raw harmonic levels, fit loss
curves and the explicitly profiled level offsets are retained. Sparse harmonic
grids and weak lines remain limits; there is no formant-fidelity pass.

## Grain use, clocks and safety

All nine 65 Hz cases remain completely unvoiced to C006's tracker: zero seeds,
zero grain contributions and zero qualified grain samples; all 156,000 retained
frames per channel use the original STFT fallback. Their plausible pitch and
envelope behavior does not qualify C006 TD-PSOLA at its lower boundary. The
latest analysis-Hz field remains its default 220, further illustrating why
that field alone cannot prove actual pitch tracking.

The other 36 cases have real grain output:

| Input Hz | Qualified samples/channel | Fallback samples/channel | Contributions/channel across P/F settings |
| --- | --- | --- | --- |
| 125 | 95,232 | 60,768 | 364,869–1,455,220 |
| 250 | 95,232 | 60,768 | 728,376–2,909,253 |
| 500 | 96,256 | 59,744 | 1,471,064–5,882,813 |
| 1000 | 97,280 | 58,720 | 2,970,646–11,879,640 |

The whole audit records 232,365,000 interpolated contributions across both
channels, 6,912,000 qualified samples and 7,128,000 fallback samples. A
contribution counter alone can include an attempted sum subsequently rejected;
nonzero qualified sample counts independently confirm credited grain output
here. Per-channel qualified plus fallback always equals 156,000. Head/tail
silence and all fallback remain in these totals.

Every case has exactly 156,000 source ticks, input clock 156,000 and source
clock 153,952, with zero cursor discontinuities. Static synthesis/analysis
crossing counts satisfy the declared P slope. For example, at Pitch -12,
Formant 0 the analysis/synthesis crossings are 248/124, 496/248, 1003/501 and
2026/1013. These correct clocks coexist with the wrong audible pitch family.

All stale/future/prehistory-read, capacity, anchor-age, division-guard,
low-weight and generation-mismatch counts are zero. Maximum queued grains is
147, below capacity 1,024. Maximum anchor age is 192.0104 samples, below the
739.4615-sample bound. Maximum kernel offset is 1,476.9229 samples, within its
global support. The qualified weight floor passes in every voiced case; the
unqualified 65 Hz cases retain their `1e30` sentinel rather than claiming a
weight measurement. No counter overflows or invalid-rate intervals occurred.

ABI v1 exposes aggregate counts/extrema, not per-grain q/u or birth snapshots.
The local source law `q=a+F_birth*(t-s)` was reviewed in source, and latest F and
actual envelope response were measured. This does not directly trace every
individual local read derivative.

## Timing, neutral reconstruction and level

Every instance reports 2,048 samples delay. The five P=F=1 steady windows
reconstruct input delayed by that fixed amount with maximum absolute errors
from 2.98e-8 to 3.58e-7 and RMS errors from 1.40e-8 to 1.74e-8, without gain or
delay fitting. The 65 Hz case achieves this through fallback.

The prospective 10 ms, -60 dBFS RMS endpoint diagnostic gives onset residuals
of -1,088/-608/-128 samples and end residuals of +352/+832/+1,312 samples after
subtracting the single declared delay. Threshold quantization, processing
smear and tails remain visible. This is not a qualification of fine transient
timing or source-duration preservation; no amplitude-coded marker suite was
rendered in this bounded grid.

All output is finite and duplicated stereo remains exactly equal. Maximum
output peak is 2.1981, and four cases exceed unit float full scale. The frozen
-18 dBFS RMS input recipe itself peaks at 1.2473 for 65 Hz because of its crest
factor; this was not normalized or excluded. The 125/250 Hz Formant +12 cases
also exceed unit full scale from inputs below it. Float full-scale exceedance
is a headroom observation, not proof of hard clipping inside the plugin.

## Interpretation and remaining work

The results support the source-level hypothesis that broad, commonly normalized
grains can erase the intended pitch pulse train. In the stationary P=.5/F=1
case, synthesis centers approximately coincide with every second analysis
epoch; `a≈s` makes each overlapping grain read `q≈t`. Dividing their sum by
their common weight sum then reconstructs the original periodic input even
though the synthesis clock has halved. With F=2, source-cycle resampling can
instead dominate the audible periodic family. This explains the observed
failure on these public probes without identifying any vendor algorithm.

C006 should remain an unqualified experiment. The next design needs actual
localized pulse-window and grain-level tests in addition to clock/coverage
checks. This audit does not qualify other rates/blocks, automation, reset
histories, stereo independence, unsupported modes, antialias behavior,
resources, MPC hardware, listening acceptance or Little AlterBoy fidelity.

The machine-readable full report is `agent016-observation-report.json`
(SHA256 `a0e72c40db00935859683261c77ebc8b1e4651295206db9d154cc88556ec3094`).
`agent016-findings.json` contains the compact bounded conclusions and marks
the supplementary retained-output analysis explicitly.
