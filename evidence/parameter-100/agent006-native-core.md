# C006 clean native core: design and prospective qualification

C006 is an **unqualified, opt-in native experiment**, built from VoxShift's own
source. It is neither a Little AlterBoy algorithm identification nor a sonic
match. It has not been loaded into a host and no audio has been rendered. The
production plugin and installed artifacts are unchanged.

## Source and build

The generator is `comparison/parameter100_native.py`. Its dedicated template is
`comparison/native_templates/Parameter100Engine.h`. The generator copies the
original own-source `VoiceEngine.h` to `LegacyEngine.h`, changes only its class
name, and compiles it with `VOXSHIFT_EXPERIMENTAL_FORMANT=0`. No historical
ReferenceWet header or startup/noise model is used. The original STFT remains
an explicitly declared fallback, rather than evidence that grains ran.

The entry source preserves all eleven parameters in their existing order, the
UID, seven presets, meters, Drive/Mix/Output/Bypass control semantics, and
original state-restore behavior. It changes the engine include, reports the
prepared delay through the SDK `setLatency` API, declares the tail unknown
(`tailSamples=0`, which is the SDK's documented meaning), and adds a private
observation query. Dry and fallback alignment occur before the original
Drive/DC blocker, Mix, gain and Bypass arithmetic. The fallback engine receives
Drive=0, Mix=1, gain=1 and Bypass=false so those stages run exactly once.

`generate_project(output, source_project=DEFAULT_SOURCE, observer=True)` creates
a new SDK project. `output` must not exist. `build_project(project, report_path)`
uses the existing `scripts/build.py` SDK `Builder`, with the native system C++
compiler. It does not call SDK host verification or any reference interface.
DSP Lab provides hashing, toolchain and JSON provenance. Build records contain
every source/header recursively, framework headers, exact definitions, SDK
arguments, the actual compiler command, manifest, generator/template parents
and native binary hash. The build report is
`evidence/parameter-100/agent006-build.json`.

The initial generated project `/private/tmp/voxshift-p100-models/C006/project`
had a compile-only namespace error in the query declaration. Its failed log is
retained. The corrected project `/private/tmp/voxshift-p100-models/C006-r1/project`
built, but its hashing/provenance interpreter had an older DSP Lab pin. That
report is preserved as `agent006-build-r1-old-runtime.json` and is ineligible
for the current experiment. The generator now rejects that runtime before
writing any project. The current fresh project is
`/private/tmp/voxshift-p100-models/C006-r2/project`, built through the attested
published-pin interpreter `/private/tmp/voxshift-main-pin-verify-env/bin/python`.
These were source/provenance corrections, not audio retries or candidate
selection. The current SDK native build succeeded with DSP Lab commit
`63643e8aa908042e96864ad5cbc1815e4a34211c`.

## Clock, support and history contract

The qualified engineering domain is Transpose, Link off, rates 8--192 kHz,
accepted observer frequency 65--1000 Hz, P and F independently in [0.5,2].
P=2^(Pitch/12) and F=2^(Formant/12), so Formant -12/0/+12 has ratios .5/1/2.
Link, Quantize, Robot, invalid rates and out-of-domain effective ratios are
declared original-STFT intervals and counted. Link can require F in [.25,4],
Robot P can exceed 2, and Quantize's note correction may exceed nominal bounds;
C006 makes no TD-PSOLA claim for them.

Every tick writes sample n before reading history, and the source cursor is
the integer t=n-D, incrementing by exactly one independently of both controls.
Analysis phase advances by f/sr; synthesis phase by P*f/sr. Both phases persist
through supported voiced intervals. Fractional crossings are represented by
integer-plus-fraction timestamps; only small timestamp differences are formed
as doubles. A fresh voiced generation seeds both clocks together. At unity
since reset, every synthesis crossing shares its analysis anchor. Returning to
unity retains phase; it does not claim automatic phase relock.

Each grain snapshots center, confirmed source anchor, period, P, F, support and
generation. The source read is q=a+F*(t-s), with no arbitrary period offset.
Hann-weighted actual source samples are divided by the common instantaneous
weight sum. The global half-support S=2*sr/65 meets the static source-period
and synthesis-spacing requirements from the agent005 contract, including
arbitrary within-domain frequency/control changes. It deliberately trades CPU
and potential long-window coloration for a simple first coverage proof. The
unmodified per-channel own-source Tracker supplies frequency/voicing; the
tracker's correctness and octave ambiguities still require audio tests.

Scheduling has at most one input-sample lag because a fractional crossing is
finalized at that tick. Consecutive analysis crossings are separated by at most
Tmax+1 samples, giving anchor age bound Amax=sr/65+1. D is fixed at prepare:

    D=max(2048,ceil(2048*sr/48000))
    S=Emax=2*sr/65
    D >= max(S+1+4,Emax+4)
    H >= ceil(D+(sr/65+1)+Emax+4)+1

At 192 kHz this conditional bound needs about 17,060 history samples. History
is 32,768 samples per channel, rather than assuming 16,384 universally fits.
At 8 kHz the fixed 2048 delay retains the most scheduled centers: fewer than
580 under the full synthesis-density bound. Capacity is 1024 per channel.
Epoch capacity is 512; only the latest confirmed epoch at or before the
synthesis crossing is selected. A full grain queue never evicts a needed
grain: it records a capacity failure and omits the new grain. Completed grains
are pruned by their actual finalized support before new births.

Catmull-Rom requests exactly floor(q)-1 through floor(q)+2. Every actual stencil
is checked against [n-H+1,n] before ring access. Negative prehistory is the
explicit zero initial condition; future or nonnegative overwritten requests
are counted failures and cannot read the ring. Integer-counter overflow has an
explicit complete reset policy before signed overflow (over 1.5 million years
at 192 kHz). Read-stencil failures, capacity failures or insufficient weights
are not credited as qualified grain samples.

Dry is delayed by D, and the original 2048-sample STFT output receives D-2048
additional delay. All grain/fallback/dry contributions therefore use the same
declared delay. The observer tracks the fixed source ticks as well as actual
kernel reads and contributions; a clock counter alone cannot establish content
timing. Input-sample generation tags prevent older voiced material from being
faded back in after a gap or unsupported interval. Incomplete acquisition/edge
trains use fallback. Grain mix fades in using the existing 10 ms coefficient;
loss of qualification switches immediately to aligned fallback, which is a
disclosed transition-quality risk awaiting measurements.

Catmull-Rom is the interpolation policy, **not an antialias qualification**.
At F>1 source energy above sr/(2F) can alias. No extra antialias filter,
oversampling or hidden high-band exclusion has been added. These observations
must remain visible in spectral/quality evaluation. Resource measurements have
not been made. Engine state is deliberately large and global support can have
roughly 126 simultaneous nonzero grains; MPC feasibility is unproven.

## Private observation ABI

The observer build exports:

```cpp
std::size_t voxshift_p100_observer(AEffect* effect, void* destination,
                                 std::size_t destination_bytes);
```

Call only for a live C006 instance while processing is suspended. This function
does not own caller storage, perform allocations, change DSP state, or lock the
audio thread. A null instance returns zero. Otherwise it returns the full
`sizeof(vox::P100Observation)` and copies at most `destination_bytes` if a
destination exists. The first two uint32 fields are version=1 and struct byte
size. The private struct layout is declared in the generated header; consumers
must use that exact architecture/layout and reject unknown versions. This is
not a stable released plugin ABI.

Counters reset with the engine. They include actual analysis/synthesis
crossings, seeds, source ticks/discontinuities, actual interpolated grain
contributions, qualified/fallback/acquisition/unvoiced/unsupported samples,
stencil failures/negative prehistory, queue failures, anchor failures, grain
occupancy, summed-weight extrema, extrema of requested source samples and
actual q-t excursion. Per-sample input eligibility counters describe the input
clock; qualified/fallback counters describe the delayed output clock. They
must not be subtracted as if they shared an origin. Generation-mismatch counts
are skipped candidate grains, not samples of stale audio output.

`observer=False` omits only the exported symbol. It retains the exact same
counter/audio calculations. Nevertheless observer and ordinary binaries must
be rendered against identical own-source inputs before observer results are
trusted; byte-identical own-build audio is the observation audit, unrelated to
bit-for-bit reference matching. The main harness currently does not query this
private export.

## Prospective tests, requiring root preflight approval before rendering

Only public synthetic recipes are proposed here. No natural or held-out audio,
manifest or reference binary was accessed by this implementation task.

1. Preflight source inventory/hash checks and ABI readback, then own-build
   ordinary/observer equivalence on a deterministic harmonic signal, impulse,
   zero, and hard P/F event sequence. Any mismatch blocks counter-based claims.
2. Zero/dirty-reset/rate-change tests: exact silent reset output with no added
   voiced/noise startup, full state reset, finite output, no old generations.
3. Grid at f=65,125,250,500,1000 Hz and P/F=.5,.70710678,1,1.41421356,2,
   48 kHz first. Save actual ratios, weights, contributions, epochs, queue/read
   limits and all fallback intervals. Check expected pitch and independently
   moved harmonic envelope on harmonic vowel-like probes. Single sine probes
   alone cannot prove formant behavior.
4. Unity-since-reset reconstruction against input delayed by D; independently
   test return-to-unity after a pitch excursion. Retain raw level/error and
   phase continuity. Do not fit gain, phase or delay to improve this check.
5. Abrupt and ramped P/F endpoints, frequency changes, and the agent005
   within-cycle fast-endpoint/slow-interior counterexample using an explicit
   injected engineering clock fixture. Coverage floor W>=1-1e-5 applies only
   after acquisition and before gap-edge incomplete trains; do not discard the
   counted edge failures or infer normal-observer performance from injection.
6. Repeated ring wraps and all Catmull-Rom stencil corners at 8,44.1,48,96,
   192 kHz, checking no stale/future reads, anchor violations, source cursor
   discontinuities or capacity failures. Verify delay and full-train coverage
   against the actual exported observations, not just the geometry script.
7. Impulse timing for wet/fallback, dry, Bypass and mixtures at every rate;
   measure actual peak delay separately from the host report. Neutral impulse
   is expected to remain fallback because it is not sustained voiced material.
8. Amplitude-coded pulses/bursts on a harmonic carrier: preserve marker spacing
   and duration after a single D. Use left-only, unequal left/right frequencies,
   silence gaps, voiced-to-noise-to-voiced, and long quiet sections; report
   per-channel qualification and switching discontinuities.
9. Blocks 1,32,127,128,511 with the same explicit sample-boundary controls;
   distinguish host parameter snapshots from internal smoothing and grain
   birth snapshots. Confirm unsupported Link/Robot/Quantize remain counted.
10. Sweep high-band/off-grid content and levels, retaining alias energy,
    harmonics, absolute gain/DC/peak, latency/tail and CPU/memory. No excluded
    high-band bins or fitted level. Profile the conservative support before
    proposing embedded installation or claiming real-time performance.

Functional correctness, reference feature closeness, listening acceptance and
MPC hardware performance remain separate, presently unproven claims.
