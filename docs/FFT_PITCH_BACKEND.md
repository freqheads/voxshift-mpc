# Experimental FFT pitch consumer integration

`VOXSHIFT_RESEARCH_PITCH_BACKEND=3` is an explicit prospective FFT YIN
composition for common rolling, runtime profile 3. Default selector 0 and the
existing 0/1/2 implementations remain unchanged. This selector is local to
VoxShift; its value 3 does not mean DSP Lab's `RollingYinBackend::neon4SoA`.
It adds no parameter, preset, state, Link mapping or UI choice.

Both requirements now select the published shared dev27 commit
`000e7576c145216fbe9337f85f4b565112726754`. A fresh noneditable Git installation
was verified against all 59 prepared source headers before consumer builds.
Shared-library validation includes 226 passing Python tests, three expected
skips, 63 CTest passes, installed-wheel example/header checks and Linux x86
compile-only checks. Those results establish no backend3 complete-consumer
listening or CPU admission. Native and actual MPC full-output quality checks
passed all 20 cases, all 60 preflights per target, and 12 independent pitch
checks per target. Hardware timing then failed after two completed cases:
three cold misses reached 8.285034 ms on the 110.5 Hz upshift. Eighteen cases
remain untimed; no default promotion follows. The
[prospective trial recipe](validation/fft-pitch-trial-policy.json) freezes the two changed flags and all inherited full26 render definitions.

The [complete trial report](../evidence/fft-pitch-runs/REPORT.md) retains the
actual source/artifact identities, both platforms' quality results and every
cold miss. The prospective policy JSON keeps its original pre-publication
status fields; final immutable-pin and build receipts are in that report.

## Shared boundary and setup owner

The consumer includes `<dsp_lab/runtime_fft_yin.hpp>` only for backend3 and
owns `runtime::experimental::FftYinTracker<8192,8192,4096,DoubleNeumaierSum>`
through a `unique_ptr`. `FftPitchSetupOwner::prepare` passes the existing
`RollingYinConfig` and explicit trial policy through
`configureFftYinOptions<8192,8192,4096>(config,basePolicy,out)`.
The shared helper derives window/lag/FFT/history geometry and query cadence
from that config and validates the complete policy/capacities transactionally.
The consumer does not copy a selector, curve mechanism, FFT, resolver or
accumulator implementation.

Preparation constructs a fresh heap owner and calls shared `prepare(config)`
before swapping it into use. Unsupported configuration or allocation failure
leaves this wrapper's previous owner intact. Allocate/prepare/reprepare only
outside processing at a serialized, suspended lifecycle boundary. Large FFT
storage stays outside the callback stack. `reset()` calls the existing owner's
reset; it never resets/deletes the pointer or allocates/frees storage.

The runtime facade proxies `prepared`, `ready`, `reset`, `push(double)`,
`result`, minimum/maximum lag, required history, and normalized-difference
queries. Before preparation it returns an unavailable default result, zero
lag/history bounds and NaN normalized queries. It has no fabricated Neumaier
backend/storage/startup traits and no current rolling `differenceAtLag` method.
Shared normalized queries describe the last query/publication, as specified by
the shared API; do not label them current per-sample lag sums.

For suspended validation, `suspendedFftTracker()` returns a borrowed const
pointer, null before preparation. It provides the actual shared `options()`,
`diagnostics()`, `rawObservation()`, `lastQueryDifference`,
`lastQueryFftDifference` and `lastQueryFlags` evidence. The pointer must not
outlive its owner, cross reprepare, or race processing. Capture detached
receipts while suspended; do not add callback logging or another audio-thread
reader. Engine observation structs do not automatically acquire these fields.

## Frozen prospective policy

The trial changes `PITCH_BACKEND` from 2 to 3 and
`BATCHED_PITCH_STARTUP` from 1 to 0. All other full26 render flags remain exact.
Backend3 requires common rolling (`STUDIO_RENDERER=0`,
`GUIDED_STEREO_RENDERER=0`), profile 3, paired real render FFT1, cached read
session1 and the already supported ordinary-cache0/Estrin-power2 composition.
Compile guards reject Neumaier batched startup 1 and legacy negative-difference
repair instead of claiming that FFT YIN implements those policies. Existing
unsupported research-path and floating-point guards remain in force.

| Shared option | Frozen caller policy |
| --- | --- |
| Analysis sample/history/RMS | Original double analysis; no narrowing or new filter |
| `inputMagnitudeBound` | 1024 |
| `centering` | `FftYinCentering::newestSample`, fixed for that source query |
| `pairedMagnitudeRatio` | `16777216` (`2^24`) |
| `pairDecline` | `independentTransforms`, at the same FFT length |
| `literalPolicy` | `suspiciousLags` |
| `literalPairBudget` | `ceil(16384 * W / 704)` pairs per query; exactly 16384 at W704 |
| `nearZeroAbsolute` | `1e-12` |
| `nearZeroRelativeEnergy` | `1e-12` |
| `uncertified` | `diagnosticOptIn` |

The literal work budget uses checked unsigned64 setup arithmetic, with a
pre-multiplication/addition overflow rejection. Scaling with the existing W
preserves the per-window allowance at other valid rates; the actual 44.1 kHz
target remains W704 and 16384 pairs/query. It changes no audio acceptance gate.
The two nearzero values are explicit diagnostic algorithm guards, not revised
waveform/spectral/pitch quality tolerances. Suspicious-lag repair preflights the
query work cap in shared code; no local partial-curve repair is added.

The original analysis search remains 65–1000 Hz. VoxShift still selects its
rate-dependent physical window and estimate cadence in the existing setup
code, including the one 65 Hz period window floor. Shared FFT padding is derived
from W plus the computed lag support; it is not a smaller audio-history window
or an audible cycle-table size change. The confirmed estimated 110 Hz rendering
gate, original 80 Hz / 10 kHz analysis filters, source capture, render topology,
control smoothing, stereo policy and zero audio queue remain their existing
consumer policies. Execution time, acquisition/model age and transformed delay
remain separate quantities.

## Status, error limits and remaining gates

This FFT curve is an alternate numerical algorithm, not an exact rolling
Neumaier identity. Its approximation error remains uncertified. Explicit
`diagnosticOptIn` permits the shared resolver to use a numerically available
uncertified curve; it does not turn that curve into a certified result or a
production-quality decision. Raw status and ambiguity must remain visible.
Unavailable/rejected queries must retain truthful publication and RMS state;
never replace them with a successful previous curve or clear their diagnostics.

Retain configured options and geometry/cadence/budget, input rejection and
query clocks, original/centered energy and RMS, centering value, imaginary
residual, raw-negative/suspicious/unresolved lag counts, work counters,
effective/raw differences, per-lag flags and resolver result. A finite curve,
literal repair or same-length transform fallback alone does not establish
accuracy or bound error in an un-repaired lag. Double normalization cannot
recover an already lost difference.

`tests/test_fft_pitch_backend.py` provides compile-only ordinary-alias and
backend3 guard checks. It respects the installed include path and `CXX`/
`CXXFLAGS`, with no hardcoded SDK headers. Backend3 checks explicitly require
the matching published API and skip when it is absent; a skip is not compile
qualification. All three methods passed locally against the fresh immutable
installation. Both SDK targets and the actual-engine functional fixture also
passed; those checks do not waive the hardware deadline failure.

Before any future admission, verify actual supported rate geometry, initial readiness,
cadence, reset/reprepare transactions, allocation-free push/reset, complete
raw statuses/curves, input/range/underflow/constant/cancellation behavior and
independent pitch controls. Then run unchanged complete-consumer scalar/local,
quiet-HF/harmonic, pitch/formant, automation/reset/tail/stereo gates. Retain all
failures. Only after quality qualification measure complete 44.1 kHz / fixed 128-frame
callbacks with all cold rows, p99/max/deadline/headroom and the original
prospective stop rule. Existing response, natural-vocal and listening limits
remain; no historical failure is waived by selecting this backend.

## Algorithm references

The shared [FFT-YIN API and arithmetic contract](https://github.com/freqheads/dsp-lab/blob/000e7576c145216fbe9337f85f4b565112726754/docs/api/fft-yin.md)
documents the causal mask, positive-lag padding, query clock and diagnostics.
Its background references are A. de Cheveigne and H. Kawahara, “YIN, a
fundamental frequency estimator for speech and music,” *JASA* 111(4),
1917–1930 (2002), [doi:10.1121/1.1458024](https://doi.org/10.1121/1.1458024),
and J. O. Smith III, *Mathematics of the Discrete Fourier Transform (DFT),
with Audio Applications*, second edition (2007),
[online text](https://ccrma.stanford.edu/~jos/mdft/). The latter explains the
correlation identity. These sources supply algorithm background; VoxShift's
quality and complete-callback measurements qualify this particular integration.
