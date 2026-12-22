# F400 tracker/history development API

`comparison/formant400.py` is a VoxShift-specific policy adapter. Existing SDK
Builder compiles the actual native plugin; `formant_study` and DSP Lab own
hosting, archive verification, finite float transport, audio metrics, source
hashing, JSON and disposable audio support. No reference DSP is reimplemented.
The production plugin source and installed MPC processor remain unchanged.

The target is isolated formant reference fidelity at 48 kHz/block 128, with Pitch 0,
Drive 0, Mix 100%, Link off, Transpose, Output 0 dB and bypass off. See
[`PROTOCOL.md`](../../evidence/formant-400/PROTOCOL.md). Metrics are measurements;
there is no sonic-identity, listening or hardware verdict implied by a score.

## CLI

```sh
python comparison/formant400.py --candidate-id R005 \
  --manifest /absolute/generated/candidates.json --plan
python comparison/formant400.py --candidate-id R005 \
  --manifest /absolute/generated/candidates.json \
  --output /absolute/new-R005-run
python comparison/formant400.py --candidate-id B088-control \
  --manifest /absolute/generated/candidates.json \
  --output /absolute/new-source-exact-control-run
```

`--manifest` and `--candidate-id` are required. The generator's manifest must
declare all 80 exact R005–R084 variants and its three separate controls, with
unchanged generator SHA and declarations. `--catalog` overrides the explicit
default `evidence/formant-400/development-catalog.json`. `--plan` prints the
policy/declaration without compiling, rendering, opening private F400 material
or creating output. Otherwise `--output` is required and must not exist.

Separate controls are `B088-control`, `P001-control` and
`P001-availability-control`. They can use the same CLI but are always marked
`separate_control: true` and `development_eligible: false`. Exact B088/P001
controls must reproduce all 154 comparator sample arrays byte-for-byte; a
`control-replay.json` records every check. A mismatch fails the run. The
availability control intentionally changes source safety and is not asserted
to preserve shifted audio or to be a new grid improvement.

## Catalog and inputs

`load_catalog(path)` returns `(catalog, comparators, inputs, tracked)`, where
`comparators[suite][name]` contains complete study summaries and `inputs[suite]`
is the ordered prepared input path list. The last value maps every verified
artifact path to its SHA. This orientation is checked explicitly; a name-first
mapping cannot silently enter aggregation.

The catalog requires three suites and original/B088/P001 comparators:

| Suite | Inputs | Natural | Diagnostics | Cases |
|---|---:|---:|---:|---:|
| f100 | 6 | 4 | 2 | 42 |
| f200 | 8 | 6 | 2 | 56 |
| f300 | 8 | 6 | 2 | 56 |
| Total | 22 | 16 | 6 | 154 |

ALL F100/F200/F300 inputs and outputs—including their historical reservations—
are now development data. Their old split labels confer no validation status.
New F400 reservation contents/audio are never opened by this adapter.

Each suite record specifies input/natural counts, archived reference root,
prepared-manifest path/SHA, and three completed summary path/SHA records.
Original/B088 comparator entries provide binary and complete build-provenance
records. P001 provides binary and `frozen_source`, pointing to its full F300
source/archive/build seal. The adapter checks comparator binaries, declared
source/manifest files, stored build records and framework/SDK source archives,
the scoped 196-case agreement, all 154 ordered cases and input hashes,
controls/readbacks and actual DSP Lab runtime. Each new development build
separately records and rechecks its compiler front end. Fresh validation
additionally requires live compiler backend and SDKSettings attestation through
the unchanged frozen wrapper. No binary or missing-source
fallback occurs. Existing sample agreement has only its original fixture scope;
it does not prove retroactive historical source linkage.

## Model generator

```sh
python comparison/formant400_models.py --output /absolute/new-models
```

`grid()` returns 80 ordered R005–R084 declaration dictionaries; `controls()`
returns three separate, noneligible control declarations. `generate(output,
source=SOURCE)` requires the exact frozen P001 parent source and a new output
directory. It creates complete projects, model provenance, source hashes and
`candidates.json`, without hosting audio. Time constants and holds are in
milliseconds; tracker hops are decimated samples, and stored periods/read
coordinates are full-rate samples. Equations, first-seed/reset behavior and
support/stencil bounds are in `MODEL_DECLARATION.md` and each provenance record.
Missing sources raise filesystem errors; changed source/declarations raise
`ValueError`; an existing destination raises `FileExistsError`. The caller owns
generated sources and later builds. Exact controls never count as new gains.
The declaration field `qualified_sample_rate: 48000` denotes the intended
comparison-rate scope; it does not mean a model has passed fidelity criteria.

## Aggregation

`validate_matrix(summary, suite)` checks 48 kHz/block 128, each exact input and
seven physical formants (-12,-6,-3,0,+3,+6,+12), finite scalar evidence and
all explicit candidate/reference controls. It returns an ID-to-row mapping.

`aggregate(results, comparators)` accepts completed summaries for all three
suites. It returns 154 namespaced rows such as `f300/user-00/formant-m12` and
`aggregate.{shifted,neutral,all}.{raw,fixed_delay}.vs_{original,B088,P001}`.
Groups retain natural/diagnostic/all means, medians, worst individual component
and mixed regressions, component improvement/regression counts, per-input mixed
means, suite means and sign groups. Empty sign groups within the neutral subset
are explicitly JSON `null`; no cases are imputed or dropped. Each row retains
absolute candidate metrics, absolute comparator components and all deltas.

The primary `score_db` equals the mean over 16 equally weighted natural inputs,
each at six equally weighted NONZERO formants (96 cases), of
`0.5*(residual RMS dBFS change + spectral magnitude RMSE dB change)` vs B088.
Lower improves; the arithmetic mixed dB value has no perceptual-distance meaning.
`dR_db` and `dS_db` remain separate. Natural neutral and six diagnostic inputs
have zero primary weight; their failures/regressions remain visible.

Development eligibility is a non-control candidate with `score_db < 0`.
Fresh qualification is separate and remains the stricter frozen protocol:
both natural shifted component means improve against BOTH original and B088,
and every natural shifted component regression stays at or below +1 dB against
each. An average development gain cannot override a fresh case-guard failure.

## Execution, provenance and errors

`run(args, *, model_loader=None)` accepts the parser's `manifest`, `candidate_id`, `catalog`,
`output` and `plan` attributes. It snapshots the declared source, verifies the
actual transformation against the generator/parent source, compiles once using
SDK Builder, then calls the existing `formant_study.run` three times with archive
reuse. All three independently calibrated candidate neutral offsets must agree.
One offset applies to every case in each suite; raw results are also preserved.
There is no gain/polarity/phase/per-case-delay fit or output normalization.

Output includes source/model/manifest snapshots, `frozen.json`, `build.log`,
`build.json`, complete `studies/{f100,f200,f300}` captures and a final
`summary.json`. The frozen record covers declared source, SDK/framework/runtime
dependency files via the existing attestation inventory, catalog/inputs/archives,
generator, DSP Lab pin, compiler identity and source transformation. All tracked
identities and the compiled source/binary are checked again after rendering.
Per-row audio and capture-manifest hashes bind scalar evidence to local files.
The caller owns retained output and later cleanup; audio/vendor binaries must
remain outside Git.

Missing files raise filesystem errors; hash/declaration/matrix/readback/nonfinite
or calibration inconsistencies raise `ValueError`; build failure raises
`RuntimeError`. Existing output roots raise `FileExistsError` without alteration.
Any failure after this run creates its output writes `failure.json` with
`rankable: false` and preserves partial logs/captures. No partial aggregate
summary is published, and no retry occurs automatically.

Fresh F400 validation reuses the unchanged `formant300_validation.py`
source/runtime attestation wrapper and `formant200_validation.py` 56-case policy
with explicit F400 sealed paths. Their historical names are not round limits.
Neither this development runner nor a blind preparation page substitutes for
that independently frozen evaluation or a listening/hardware acceptance test.

## Explicit adaptive S development family

After all 80 R models and their worker reviews completed, two predeclared
amendments added a bounded activation/read-advance family and six initial-phase
controls. See [AMENDMENT_ACTIVATION.md](../../evidence/formant-400/AMENDMENT_ACTIVATION.md)
and [AMENDMENT_INITIAL_PHASE.md](../../evidence/formant-400/AMENDMENT_INITIAL_PHASE.md).
The original R generator and all R recordings remain unchanged; the original
development driver is preserved as `formant400-development-v1.py` in evidence.

`comparison/formant400_adaptive_models.py` declares 30 configurations S000–S029:
four deterministically selected parents (R009, R008, R049, R069), each with read
advance 0/8.75/17.5 full-rate samples and conservative/zero-extension activation,
plus six reset-zero variants of R049 at those same advances/activation policies.
`declarations()` returns all 30 in ID order; `grid()` returns 26 new variants;
`controls()` returns four exact-parent reuse controls. Selected source parents
are independently linked to completed R source/build/binary/summary identities.

Zero extension changes only the availability decisions for grain activation and
blending. Every individual `historySample` four-point causal/stale stencil guard
is byte-identical to its R parent; unavailable reads contribute zero. The global
excursion/retention gate remains, with
`E=abs(r-1)*(1+1/r)*(sr/65)+abs(advance)` covering up to 17.5 samples. This is an
explicit signal-processing policy, not unchecked buffer access or output fitting.
The inherited formant-magnitude ramp and all other parent settings remain fixed.

Reset-zero variants initialize phase to zero and period to `sr/220` on engine
reset. They integrate `1/period` from the first processed sample, including
preroll and inactive gaps. There is no first-peak seed branch or later phase
reseed. Marks emit only on effectively voiced fractional crossings; stale mark
pruning is independent of phase. First acquisition/reacquisition retain the
parent's tracker, smoothing and held-period semantics. This bounded initial
condition comparison does not establish vendor internals or an optimal phase.

```sh
python comparison/formant400_adaptive_models.py --output /absolute/new-S-models
python comparison/formant400_adaptive.py --candidate-id S000 \
  --manifest /absolute/new-S-models/candidates.json --plan
python comparison/formant400_adaptive.py --candidate-id S000 \
  --manifest /absolute/new-S-models/candidates.json --output /absolute/new-S000-run
python comparison/formant400_adaptive.py --candidate-id S002 \
  --manifest /absolute/new-S-models/candidates.json --output /absolute/new-control-reuse
```

Generation requires complete retained R parent runs at the explicit
`--parent-root` (default `/private/tmp/voxshift-f400-candidates`) and a new
destination. It verifies the frozen R generator, source/definitions, actual
binary and build record before creating source projects/provenance. All source
generation, native synthetic preflight and source/driver seals precede any new
154-case S evaluation. This adapter never opens new F400 reservation contents.

The optional `model_loader` callable returns `(models_module, manifest,
candidate)`. The module supplies its actual `__file__`, exact `SOURCE` parent,
and `patch_model(parent_source, candidate)` transformation. The common runner
then performs the existing source snapshot, SDK build, three archived studies,
154-case validation, 96-case natural weighting and before/after dependency
checks. No host, transport, metric, build or aggregate implementation is copied
or globally replaced. Omitting the hook preserves the original R loading path.
The S loader additionally validates all 30 declarations, both amendments and
all four completed parent identities. A reuse-only control is refused by the
rendering driver before output creation; it must use the explicit reuse path.

S002, S008, S014 and S020 are source/definition-exact R009/R008/R049/R069
controls. The thin S CLI routes them to `reuse_control(args)`, which performs
zero native builds and zero audio renders. It verifies retained R binaries,
sources, original driver snapshot, all three study summaries, every candidate
and reference capture/manifest hash, finite arrays and matrix/input identities.
It recomputes the unchanged aggregate and requires every row and primary score
to equal its retained parent. Output has `status: reused_exact_parent_control`,
`separate_control: true`, `development_eligible: false` and explicit
`parent_reuse`/`retained_case_root`/`study_roots` linkage. Local audio stays in
the original R run; no renamed copies masquerade as independent experiments.
`control-reuse.json` records all 154 checks and zero-render/build counts.

Existing destinations are refused before alteration. Failed identity, source,
control-reuse or native execution checks preserve a `failure.json` and any
owned partial output; no retry or fallback render occurs automatically. A
negative reused control score is its parent's previous score, not a new gain.
New S variants share the unchanged development eligibility and strict fresh
qualification rules. All unsuccessful R/S results remain visible; no selection,
threshold change or retuning follows private-result access.

Fresh capture remains a separate sealed operation, documented in
[FORMANT400_CAPTURE_API.md](FORMANT400_CAPTURE_API.md).
