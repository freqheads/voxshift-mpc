# Innovation-formant U5 raw-support eligibility

U5 eliminates the witnessed ring-only model failures while preserving U4's
active-source output exactly. It passes the original standalone runtime and
qualified-noise center gates under both compiler arithmetic policies. It is
**not production qualified**: the source's voiced channel remains unqualified,
F2 abrupt-cutoff overshoot remains, and this component has not been integrated
or accepted in the complete rolling renderer.

The [U5 policy](../tests/fixtures/innovation-u5-policy.json) was frozen before
building or rendering one candidate. All U1–U4 policies, reports and gates remain
unchanged; their full output hashes, raw peaks, metrics and terminal counters
are reproduced exactly. `functional_passed` deliberately retains its aggregate
all-profile meaning and stays false because failed historical controls remain.
The additive candidate result scopes the passing observation to U5.

## Behavior and API

`VOXSHIFT_INNOVATION_RAW_ACTIVITY_GATE` defaults to `0`, preserving the original
header layout and arithmetic path when disabled. The U5 study compiles it as
`1` together with `VOXSHIFT_INNOVATION_BURG_ANALYSIS=1`. No plugin controls,
state format, production defaults or requirements pins change.

At each eligible analysis attempt, the component first retains the existing
windowed/filtered analysis-energy measurement. The optional gate then measures
the **unwindowed full-band raw mean square over the same window ending at the
current sample**. It rejects fitting when this value is nonfinite or strictly
below the existing `minimumAnalysisEnergy` (here `1e-12`). Equality is accepted.
No additional threshold or fitted normalization is introduced. The independent
filtered/windowed energy eligibility check remains in place.

A raw-quiet rejection increments `rejectedModels`, `quietModels` and the new
`rawQuietModels`. It does not invoke Burg or replay, publish a new generation,
reset the held model, or suppress its audible tail. It is an identification
eligibility rule, not an audible noise gate. Current raw audio still enters the
same inverse/synthesis/filter blend, and neutral Float routing remains exact.
The new observation `rawWindowEnergy` is the last attempted raw-window mean
square (input amplitude squared). A detached observation owns its scalar copy;
`reset()` clears it and the new count. No C++ processing allocation or output
queue is added. Preparing histories still owns the existing allocation.

The raw activity check belongs to VoxShift's model selection policy. Burg,
history, inverse/synthesis and warped filtering continue to use published shared
DSP Lab kernels; none are duplicated here. All final study binaries use the
fresh noneditable published commit
`08e6f0a53e0aeff956e5cfc98a2dee27fa943d75` (`1.2.0.dev10`). The 27 historical
runtime headers remain byte-identical. A separate actual default-macro compile
against the historical e6 package also passes readback and lifecycle checks.

## Unchanged-fixture results

The stereo Float input SHA256 stays
`1b8969e5292d418afe9e81fddd2d5080f1633365f22d5387d0acad529399b3ab`:
96000 original source frames plus 48000 zero frames at 48 kHz. Every one of the
first 96000 output frames matches U4 exactly under the same arithmetic policy.
Only the later tail differs; neutral output remains exactly the original input
throughout. There is no new gain/delay alignment, output limiter or output
normalization.

| Ratio | Raw noise / voiced-channel peak, either arithmetic policy | Replay / audio failures, both channels |
|---:|---|---|
| 0.5 | 0.160794 / 0.026856 | 0 / 0 |
| 1 | 0.176194 / 0.026889 | 0 / 0; exact neutral |
| 2 | 1.094794 / 4.123796 | 0 / 0 |

Each channel and ratio accepts 1500 models and rejects 743 raw-quiet attempts.
Nonneutral startup retains 511 raw fallback samples; these are not successful
formant transformations. All final 2048-frame output tails are zero. The
original qualified-noise literal and independently selected warp center gates
remain passed; because the spectral observation ends at frame 96000, they are
identical to U4. The original voiced source is still unqualified and supports
no voiced formant-quality claim.

Both sample-adapter safety builds now pass at 8/44.1/48/96/192 kHz, retaining
caller partitions 1/37/128/511, neutral automation, independent opposite-channel
zero, reset, finite tails, sanitation and zero processing C++ allocations. Both
lifecycle builds pass, including actual injected-fault recovery and allocation
positive controls. All held known-source oracle checks retain the original
`1e-6` absolute gate. These checks are standalone component evidence, not
complete-engine or actual native/VST3/hardware acceptance.

## Independent trace and remaining cutoff case

A separately compiled trace repeats all six U5 output captures and matches both
the ordinary binary and original study hashes and terminal counters exactly.
It records first replay/audio failure, first output magnitude above one, and
first raw-quiet rejection separately. Output above one is descriptive, not a
new acceptance threshold; the original magnitude-64 rejection is unchanged.

Every first raw-quiet rejection occurs at one-based frame **96512**, with raw
W512 mean square zero but filtered analysis energy approximately
`1.59e-7` / `1.65e-7` for noise/voice. The accepted generation stays at capture
96448 rather than fitting the analysis filter's own ring-down. No ordinary
replay or audio failure occurs in any traced U5 row.

F2 still first exceeds unity at **96004**, using a model captured at 96000,
while raw-window energy remains nonzero. Its full peaks remain approximately
1.095 / 4.124. U5 is byte-identical to U4 until 96512 in nonneutral rows; the
raw-quiet gate therefore neither conceals nor fixes this earlier abrupt-cutoff
response. It requires independent investigation before any production claim.

Direct compiled eligibility checks, in both arithmetic policies, verify zero
and below-threshold rejection, exact threshold equality acceptance,
above-threshold fitting, held-generation/model preservation during a nonquiet
filtered window, and reset. They isolate eligibility using injected retained
history rather than inferring the gate from successful output alone.

## Reproduction and evidence

[Compact evidence](../evidence/rolling100/innovation-u5.json) records candidate
rows, readbacks, runtime results, original-control preservation, independent
first-event traces and test outcomes. The
[prospective freeze](../evidence/rolling100/innovation-u5-freeze.json) records
actual source/policy hashes and the unchanged input qualification.

```sh
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  comparison/innovation_formant_study.py prepare \
  --policy tests/fixtures/innovation-u5-policy.json --output /private/tmp/NEW-U5-FREEZE
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  comparison/innovation_formant_study.py run \
  --freeze /private/tmp/NEW-U5-FREEZE/freeze.json --output /private/tmp/NEW-U5-RUN
```

The maintained original strict aggregate test deliberately remains nonzero
because U3/U4 failed controls remain. The separate U5 evidence check can run
against the archived actual component and independent verification:

```sh
/private/tmp/voxshift-rolling100-burg-pin-env/bin/python \
  tests/test_innovation_u5.py \
  --report /private/tmp/voxshift-rolling100-045/run-complete/summary.json \
  --verification /private/tmp/voxshift-rolling100-045/verification.json -v
```

Full raw records and exact pre/post sources are in
`/private/tmp/voxshift-rolling100-045`. The first attempted run hit a one-second
tool timeout before any report/build/capture; its empty output directory is
preserved. A subsequent fresh run completed unchanged. An initial supplemental
Python assertion accessed an omitted optional toolchain key directly; its
KeyError log remains, the assertion now follows the adapter's existing optional
metadata convention, and all five supplemental tests pass. Neither event
changed candidate DSP or acceptance policy.

No private/natural audio was decoded or transferred, no CPU timing, listening,
latency/acquisition qualification, engine integration, install/restart or
production-default promotion occurred.
