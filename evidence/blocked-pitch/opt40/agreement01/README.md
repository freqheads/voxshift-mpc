# Agreement cents memo: focused exact-value gate

The opt-in consumer switch `VOXSHIFT_RESEARCH_AGREEMENT_CENTS_MEMO` defaults to
`0`. Initial enabled composition requires runtime profile 3 and blocked pitch
backend 6. It reuses the pinned DSP Lab `ExactUnaryCache<double>` for each
crossing-candidate slot; capacity follows the actual shared candidate array.
There is no local generic cache implementation or dependency change.

Only `fabs(1200. * log2(a / b))` is memoized, using the original rounded ratio
after the original positive guards. Candidate strength, sample clocks, expiry,
current cents threshold, evidence publication and stable-YIN comparisons retain
their original evaluation policy. Prepare/reset clear the entries. The enabled
object has extra cache storage; disabled builds retain the literal branch.

## Result and limits

`focused02` passed all four exact stream comparisons: default and disabled
contraction, each with native ARM flush-to-zero off/on. Each reference and
candidate emitted 185,290,240 matching bytes covering 27,655 serialized tracker
frames at 8/44.1/48 kHz, every explicit adaptive result field, all crossing
candidates and every normalized-curve lag after each tick. Each variant also
completed 1,464 literal cents/guard/threshold checks, 17,931 candidate-bearing
frames, 12,122 confirmed frames and three expiry events. Enabled variants
completed ten cache-lifecycle positive controls through prepare/reset and
invalid-input resets. Floating-point controls remained unchanged.

The compiler rejected macro value 2, the unsupported backend-5 composition,
fast-math and finite-only assumptions. The strict-FP rejection is already
required by `VoxShiftRuntimePolicy.h` for the supported nonzero backend.

This is finite result-value preservation within a stable RNE, denormal and
function context. Skipped libm calls do not replay `errno` or floating-point
exception flags. The caller must reset/prepare on context/environment changes;
the callback does not query or change the floating-point environment.

These checks do not establish whole-consumer audio preservation, throughput,
callback deadline admission, hardware execution or listening acceptance. Wider
consumer qualification belongs to the lifecycle/integration owners. No timing,
Git, policy/shared source, default, pin or device change was made in this task.

## Reproduction and retained failure

`commands.json` records the exact interpreter, compiler wrapper, arguments and
working directory. `focused02/result.json` records complete build commands,
compiler, pinned DSP Lab identity, runtime-header/source/binary/output hashes,
guard diagnostics and variant scalar metadata. The installed pin was
`3ef60db5648d3bdf6fcd728e77b0e7751f8469e3` (`1.2.0.dev36`). Snapshots alongside
each result preserve the tested header and focused probe/test.

`focused01` is retained as a setup failure: all four runtime comparisons failed
while compiling the reference, because the focused test omitted the required
paired-real-FFT and cached-read-session definitions. No runtime output was
compared in that attempt. The passing guard case was also exposed to that
composition error. `focused02` corrected those test-only flags, bound cache
capacity to the shared array, and added strict-FP rejection coverage.

The final header SHA-256 is
`a049ffc11f0df3211e02a2f65f31b8915202a0562f218420a95a7c8a8c1d49cf`.
The final probe SHA-256 is
`7de9e7b2863c8aa8caa27c79aab68e0353f05f856db922e1bc40316afc060a9b`.
The final Python test SHA-256 is
`3d70420b5dcb29d5df8a8a69910c371e6cff1a885a888fb8f3ea9e4059262155`.

`baseline-AdaptiveVoiceTracker.h` and `baseline-source.json` preserve the
pre-change header; `proposal.md` preserves the scoped proposal. `cleanup.json`
verifies that the generated comparison streams, binaries and guard workspaces
were removed by DSP Lab's workspace mechanisms. Only small source snapshots,
commands, errors and scalar/hash receipts are retained here.

## Suggested integration documentation

- The optional agreement-cents memo caches only repeated finite cents
  magnitudes per crossing-candidate slot; thresholds, age/strength checks and
  stable-YIN agreement remain live. It defaults off and initially supports only
  profile 3 with blocked pitch backend 6.
- Its focused same-platform tracker/curve value gate passes under both tested
  contraction policies and ARM FZ settings. Whole-consumer correctness and
  cold-inclusive callback deadlines remain separate admission gates; this
  result makes no speed or zero-miss claim.
