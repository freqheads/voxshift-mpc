# CPU efficiency campaign

The reference is the user-accepted VoxShift source at
`a91ca84f73a22747ee849946343e2537c8bb863f`. The objective is lower CPU cost with
unchanged audio behavior, parameter/state contracts, automation, reset/tails,
stereo handling, nonfinite/denormal policy and 2048-sample latency. No feature,
window, hop size, quality setting or production floating-point flag is reduced.

Twenty specialist tasks run in waves of at most three workers. Root performs
timing sequentially, with no competing campaign builds/renders on the measured
MPC. Mac correctness builds use a different physical CPU. Scalar reports retain every raw timing pair,
source/library hashes and explicit input identities, compiler flags, hardware, callback/rate, warmup,
iteration count and run order. No fitted cost, gain, delay or excluded outlier
is used to improve a result.

Reusable timing, paired statistics and optional DSP kernels belong in DSP Lab.
The VoxShift adapter reuses the existing SDK host/loader/lifecycle, defines this
plugin's workload and controls, and loads the actual production-format library.
DSP Lab's `benchmark.hpp` measures batches of real callbacks. Output export is
a separate untimed run, and finite final-block checks are not a replacement for
complete source/native output preservation tests.

The first promotion gate is exact unfitted same-platform output under production
and alternate contraction settings, including control transitions, reset,
silence/tails, all modes, rates and relevant block sizes. Experimental numerical
backends may be investigated separately but do not replace the default on a
speed result alone. A new numerical policy requires independent functional,
spectral and listening acceptance; the existing exact oracle stays unchanged.

Timing uses alternating A/B and B/A pairs on identical callback workloads.
Mac host timings are exploratory; MPC ARM64 timings qualify the MPC claim.
Batch averages do not establish worst-case callback deadlines. Startup cost,
memory, callback tails, library builds, interoperability and listening evidence
remain separate claims. The installed user-accepted plugin is preserved until
the candidate passes the applicable gates.

## Selected changes and measured results

The delivered candidate combines local neutral-frame scratch/synthesis work
elimination with DSP Lab's fixed-plan FFT stride indexing. The first keeps
tracking, phase/frequency history, forward/inverse FFTs and overlap/add active,
so later automation starts from the same live state. The second keeps the
floating-point butterfly order, roots and inverse normalization unchanged.
The measured Clang build uses stage-invariant indexing; other compilers retain
the original combined loop to preserve their established numerical context.

The shared implementation is published in
[DSP Lab draft PR #11](https://github.com/freqheads/dsp-lab/pull/11), pinned at
`182cac4bebd4c2fe28714a711bcf00e8f22f0a88`. Generic raw batch clocks, balanced
run ordering and unfiltered descriptive summaries are documented in its
[benchmark API](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/api/benchmark.md).
The plugin adapters reuse the SDK Builder, host lifecycle and Remote transport.

The primary held-out cohort uses SDK noise at 48 kHz, 128-frame callbacks,
256 warmup callbacks and 900 measured callbacks per run. Six pairs alternate
AB/BA, using actual temporary VST2 libraries on the MPC XL ARM64, core 7 affinity
and ordinary scheduler priority. Median process-CPU reductions are:

| Setting | CPU reduction |
| --- | ---: |
| Neutral | 21.85% |
| Pitch +7 st, Formant −3 st, Drive 25%, Mix 65% | 4.27% |
| Formant −12 st | 4.08% |
| Formant +12 st | 4.25% |

Held-out drums/pluck cohorts at 48 kHz/block 1, 44.1 kHz/block 37 and 96 kHz/block 511
use at least 32,768 warmup samples and 115,200 timed samples, again six balanced
pairs. Neutral medians range 21.93–23.62%; explicit pitch/formant shifts range
3.50–4.07%. Quantize/Robot savings depend on voicing: an unvoiced input can
select the neutral synthesis path. These are batch callback process-CPU
reductions, not readings of the MPC app's overall CPU meter or worst-case
callback deadlines. The [timing record](../../evidence/cpu20/timing.json) retains
every pair, wall times, min/median/max/MAD, workload, hashes and declared scope.
No isolated gains were added to predict a combined gain.

All 20 specialists completed their assignments; the
[ledger](../../evidence/cpu20/agents.json) records each outcome. Ring spans,
partial synthesis clearing, gain caching, phase tables, paired trigonometry and
shared-plan memory variants remain prototypes after limited or negligible
benefit in their screens. Several tracker rewrites failed exactness. The real
CMSIS Neon probe failed its predeclared numerical gate, and its API/backend is
excluded from the delivered shared package. None of these screens changes the
accepted quality threshold or the default algorithm.

## Preservation and build evidence

The [quality record](../../evidence/cpu20/quality.json) contains 255 exact checks:
180 actual-native static rate/block/settings comparisons; 18 source FFT,
full-engine and neutral/active-transition comparisons across three profiles
and two contraction policies; six actual-native wrapper streams covering
parameter automation, meter events, programs/chunks, reset, clipping,
nonfinite input, in-place and absent-I/O paths; 12 paired source comparisons
executed on the actual Cortex-A55; 21 actual ARM64 library smoke comparisons;
and 18 local natural-vocal comparisons. Full source probes cover 8/44.1/48/96/
192 kHz, stereo, automation/reset and tails. Static actual-library checks cover
blocks 1/37/128/511. Smoke export includes at least 4,096 warmup samples plus
16,384 subsequent samples, including for one-sample callbacks.

Natural inputs are the two previously prepared 48 kHz float32 stereo vocal
fixtures. They stay on the Mac per the user's instruction; no MPC vocal CPU
claim is made. The fixed first two seconds are used without normalization or
resampling, then looped by the callback adapter. This is separate from the
chronological reset/tail source probes. No new listening verdict is inferred
from the byte-preservation checks.

The unchanged `tests/runtime_reuse.py` also passes its original frozen source
oracle for standalone FFT, complete audio and contraction-off audio. Shared
validation passes 100 tests, generated API freshness and wheel/sdist content
checks. Consumer native, ARM32 and ARM64 builds plus SDK host/audio verification
pass. ARM32 compile/ABI compatibility is established; ARM32 execution and CPU
savings are unmeasured. The installed MPC app/plugin has not been changed by
this campaign.

## Reproduce and use the adapters

Install `requirements-build.txt` and `requirements-dsp-lab.txt` in the interpreter
that runs these commands. The published full shared pin is required; an editable
install can lack the immutable `source_commit` metadata expected by archived
capture tests. Keep historical campaign environments unchanged.

`comparison/cpu20.py build` exports plugin source from immutable `a91ca84` and
uses the current shared headers unless explicitly overridden. To recreate the
original baseline, install the preceding shared pin in a separate environment
and pass its include directory. It is only a build input; the native probe uses
the new benchmark header and loads either library opaquely. Fetch the reference
commit first if working from a shallow checkout.

```sh
git fetch origin a91ca84f73a22747ee849946343e2537c8bb863f
python3 -m venv .venv-cpu-before
.venv-cpu-before/bin/python -m pip install 'freqheads-dsp-lab @ git+https://github.com/freqheads/dsp-lab.git@76919894d8615ff39c78748efa365c09ef1eb96e'
# Use the include path printed here as BEFORE_INCLUDE below.
.venv-cpu-before/bin/python -m dsp_lab cpp --include-dir

python comparison/cpu20.py build --name before --fft-include "BEFORE_INCLUDE" --arm64 --zig python
python comparison/cpu20.py build --name after --engine plugins/VoxShift/src/VoiceEngine.h --arm64 --zig python
python comparison/cpu20.py runner --arm64 --zig python
python comparison/cpu20.py quality \
  --reference measurements/cpu20/builds/before/build.json \
  --candidate measurements/cpu20/builds/after/build.json \
  --out measurements/cpu20/new-native-quality.json
python tests/runtime_reuse.py --output measurements/cpu20/new-source-quality.json
```

`--name` creates a new build directory and refuses an existing name. `--engine`,
`--wrapper`, `--fft-include` and repeated `--include-dir` are explicit experimental
inputs; override headers precede pinned headers and their hashes are recorded.
The SDK owns production compilation; no compiler or FP setting is weakened.
`runner` builds the SDK-host-based probe, which requires VoxShift UID, stereo,
11 parameters, all physical control readbacks and 2048-sample latency.

`quality` compares complete unfitted float32 native output and terminal state
at five rates, four block sizes and all nine static cases. It fails on mismatched
bytes/state, nonzero child exit or malformed output, retaining partial reports,
diagnostics and failure audio. `measure` runs local paired native batches;
its result is a host-specific baseline, with no MPC claim. Output validation
occurs separately from timing. The probe loops two seconds rounded down to
whole callbacks; it does not insert a chronological silent tail.

For an explicitly selected MPC, temporary files only:

```sh
python comparison/cpu20_mpc.py --host MPC_ADDRESS \
  --reference measurements/cpu20/builds/before/build.json \
  --candidate measurements/cpu20/builds/after/build.json \
  --out measurements/cpu20/new-mpc-check --pairs 6 --iterations 900 \
  --cases neutral,pitch,formant-down
```

The adapter verifies transferred binary hashes, exact untimed raw-output hashes
and terminal state before measuring each case. It records every run's stdout,
stderr and exit status, preserves failures/remote outputs and refuses an
existing result directory. Device/core/rate/block/warmup/iteration and case
selection are explicit. Use `--help` for all options. Very small callbacks need
sample-based warmup/timing counts; the block 1 held-out cohort used
`--warmup 32768 --iterations 115200`. No plugin install, service restart, governor
change or scheduling-priority increase occurs. Remote folders are identified in
private manifests for later owned cleanup; no unrelated temporary data is removed.
Large audio/private device records stay in ignored `measurements/`; the published
records contain scalar values and hashes.

The final shared pin adds a compiler-preservation guard after hosted GCC
regression testing. A rebuilt ARM64 candidate is byte-identical to the measured
library, so its timing and output evidence carry forward without estimating a
new gain. Measured and integration shared revisions are recorded separately
in the evidence; the Clang processing instructions are unchanged.

Final package, immutable installation and test counts are recorded in
[verification.json](../../evidence/cpu20/verification.json). When upgrading between
same-version development pins, force reinstall the selected package and verify
`dsp_lab.provenance.toolchain()["source_commit"]`; ordinary pip installation may
retain an older development build. Fresh environments avoid that ambiguity.

The experimental minimum-phase profile also retains its complete original
frame method on non-Clang compilers after Linux GCC detected a preservation
difference. The default production profile stays optimized. All Clang frame
bodies and production native/ARM64 binaries remain byte-identical across this
guard, preserving the measured result. No floating-point flag or exactness
threshold changes. Hosted consumer parity checks qualify the GCC path.
