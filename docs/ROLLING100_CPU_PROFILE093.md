# Common-tracker CPU hotspot profile

Worker093 sampled an actual SDK native common-tracker renderer on this Mac.
History resampling and rolling pitch tracking dominated the observed stacks.
This is qualitative attribution under host load, not a quiet CPU benchmark or
an estimate of MPC function percentages.

The renderer used the same frozen Mac `common-wrap.dylib` and callback probe
as the coordinator's common-tracker/dev13 study: DSP Lab commit
`4a96611a72a6c5970996d374b3ceb47dae5c351d`, SDK `-O2`, 48 kHz, 128-frame
callbacks, the frozen harmonic110 synthetic fixture, Pitch +7, Formant −3,
Drive 0%, Mix 100%, Output 0 dB, Link/Bypass off and Transpose mode. Original
fixture silence and fades remained. No recordings were read.

The probe ran with `timed=0`, so it never invoked callback benchmark clocks.
After 263 warmup callbacks it executed 8,192 additional callbacks. macOS
`sample` observed only the child process launched for this study, for five
seconds at a requested 1 ms interval. The successful report contains 3,840
observations of its sole main thread.

| Top-of-stack symbol | Observations | Share of main-thread observations |
| --- | ---: | ---: |
| `WindowedSincReader::readHistory` | 1,766 | 46.0% |
| `RollingYin::push` | 1,297 | 33.8% |
| `WindowedSincReader::readPeriodic` | 227 | 5.9% |
| `PreparedRadix2FFT::runPrefix` | 190 | 4.9% |
| `RollingYin::estimate` | 41 | 1.1% |
| All `__bzero` frames | 23 | 0.6% |

These are disjoint leaf observations from the platform's collapsed report;
inclusive parent frames must not be added to them. Symbols below the
platform's five-observation listing threshold remain unlisted. Inlining,
sampling bias, the synthetic workload and concurrent Mac work limit how the
figures can be generalized.

DSP Lab's `inspection.inspect_binary` supplied symbol/disassembly records and
binary provenance. Its existing API covers static inspection, so this one-off
owned-child sampling used the platform `sample` command directly; no reusable
plugin-local profiling framework was added. The corresponding disassembly
confirms that each history sinc tap still repeats floating delay conversion,
clamping, cursor wrapping, index conversion and fractional delay interpolation.
Sampled offsets 424 and 452 land inside that loop.

The next useful shared experiment is a checked integral-history/window read
that hoists redundant work while retaining the original arithmetic order,
contraction, nonfinite and signed-zero behavior. Replacing fractional reads
with a direct integer lookup is not automatically equivalent. The
[tracker loop candidate](ROLLING100_TRACKER_EFFICIENCY090.md) is a secondary
timing candidate. Clearing inactive scratch is lower priority in this sample;
its CPU benefit has not been measured.

The first sampling attempt failed to obtain its own child's task port inside
the sandbox and produced no stack report. Its 16,384-callback untimed renderer
completed successfully. A separately frozen, scoped unsandboxed retry sampled
only a newly launched child and succeeded, without `sudo` or other-process
access. Both attempts and commands remain local. Both renderers returned zero,
reported zero fixed delay, and produced only zero benchmark-clock rows. All
frozen source and shared header hashes remained unchanged.

[Scalar evidence](../evidence/rolling100/cpu-profile093.json) binds the source,
library, probe, plans, inspection and sample hashes. Full local artifacts are
at `/private/tmp/voxshift-rolling100-093`. No hardware, app, installation,
production default, DSP source or private audio changed. Actual MPC callback
deadlines remain a separate [hardware measurement](ROLLING100_MPC_CPU_SMOKE.md).
