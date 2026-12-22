# Formant 200 development evaluator

`comparison/formant200.py` evaluates exactly one predeclared generated candidate.
The generator and declarations are in `comparison/formant200_models.py`; the
manifest must contain its exact 84-row grid, IDs C004 through C087. Project
provenance, declarations and source hashes must agree before compilation.

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant200.py \
  --candidate-id C059 --manifest /private/tmp/voxshift-f200-models/candidates.json --plan
/private/tmp/voxshift-formant-env/bin/python comparison/formant200.py \
  --candidate-id C059 --manifest /private/tmp/voxshift-f200-models/candidates.json \
  --output /private/tmp/voxshift-f200-candidates/C059
```

`--candidate-id` and `--manifest` are required. `--output` is required except
with `--plan`, and must be a fresh directory. `--project-dir` optionally selects
a generated project; otherwise the candidate's declared `project_dir` is used.
Plan mode prints the declared matrix and policy without compiling, hosting,
creating an output directory, or capturing a reference.

The fixed development data are the six inputs from the OLD F100 input manifest
`/private/tmp/voxshift-f100-private-validation/manifest.json`, the reference
archive `/private/tmp/voxshift-f100-fresh-reference`, and stored prior candidate
`/private/tmp/voxshift-f100-validation/B088/summary.json`. All these data and the
original 42-case study are development; historical validation labels carry no
current validation status. The new private F200 validation data are not used.
No command can change these comparators or capture a new development reference.

The exact 42 cases are six inputs × seven formants −12, −6, −3, 0, 3, 6, 12
semitones, at 48000 samples/second and 128 frames/block. The first four inputs
are natural vocals, the last two synthetic diagnostics. Pitch=0 semitones,
Drive=0%, Mix=100%, Link=0, Mode=Transpose, Output=0 dB, Bypass=0. All controls
are explicit and readbacks checked by the existing adapters. DSP Lab and
`formant_study` own archive validation, rendering, float32 finite checks,
metrics and capture provenance. SDK `Builder.build_native` compiles an isolated
snapshot; no shared native host build is written.

Each candidate case runs in a fresh process/instance using the established SDK
double-open lifecycle, program zero and resume policy. The reference archive
retains its fresh-instance/reset=False policy. Inputs preserve stereo and
levels, 250 ms leading silence and one second trailing silence; no warmup is
discarded. One neutral impulse calibration measures candidate and archived
reference peak delays. Their difference, in frames, is fixed across all 42
cases. Positive offset means the candidate arrives later. Raw zero-offset and
fixed-delay results are both retained, without per-case alignment, gain,
polarity or level fitting.

Primary selection is `score_db`, also at
`aggregate.shifted.fixed_delay.vs_B088.natural_mixed_score_db`: equal four natural
inputs and equal six nonzero formants of
`0.5*(residual_rms_dbfs change + spectral_magnitude_rmse_db change)`. Changes are
candidate minus comparator; lower is better. Residual is dBFS, spectral RMSE is
dB; this mixed descriptive objective has no sonic-equivalence threshold.
`vs_original` uses the released original candidate measured on the same fresh
archive. Each view reports shifted, neutral and all-formant results, natural
and synthetic means, 50/50 class-balanced means, per-probe scores, worst
individual residual/spectral changes and regression counts.
`worst_shifted_metric_regression_vs_B088_db` is the maximum fixed-delay shifted
change across both metrics and all six probes. A positive value is a regression.

The output contains source and declaration snapshots, build diagnostics,
compiler path/version/hash, framework and builder hashes, adapter/generator and
DSP Lab pin hashes, historical comparator/input hashes, binary hash, and the
complete `study/` archive. Each report row includes input, candidate/reference
audio and capture-manifest hashes. Reports become rankable only after all 42
cases and finite checks succeed. `summary.json` is a complete development
measurement, not a listening or hardware verdict.

Existing output paths fail without modification. Build, archive verification,
render, calibration, nonfinite, matrix or source-integrity failures return a
nonzero exit and preserve `failure.json` plus any diagnostics/captures in the
fresh output. Partial captures never receive a rankable summary. Preflight
argument/declaration failures return nonzero before creating the output.
The caller owns preserved output cleanup; no automatic retry or deletion occurs.

## Frozen reserved-data assessment

`formant200_validation.py` contains the independent reserved-data policy. Its
`assess(candidate, comparators, labels)` API takes completed `formant_study`
summary dictionaries, `comparators={'original': ..., 'B088': ...}`, and an ordered
probe-to-class mapping with six `natural` and two `synthetic` probes. The exact
56-case matrix is required: eight probes at −12, −6, −3, 0, +3, +6 and +12
semitones, 48 kHz, block128, all isolated controls/readbacks matching.

It returns every absolute metric row and signed candidate-minus-comparator
residual RMS dBFS / spectral magnitude RMSE dB delta. Lower is better. Raw and
single-neutral-fixed-offset views retain separate natural/synthetic shifted,
neutral, positive, negative and per-probe groups, medians, worst cases and counts.
The primary mean uses only natural nonzero cases with equal voice/formant weights.
Neither diagnostics nor neutral contributes to that primary mean.

The predeclared engineering assessment requires both primary component means to
improve against BOTH comparators, with no natural shifted component regression
above +1.0 dB against either. These are research assessment criteria; passing is
not a listening or release verdict. `ValueError` rejects incomplete matrices,
wrong controls, missing comparators, changed rates/blocks and nonfinite metrics.
This pure policy API reads no audio, loads no plugins and changes no input data.

After the final source/binary freeze, execute a single reserved pass:

```sh
python comparison/formant200_validation.py --manifest /path/execution.json \
  --output-root /tmp/new-f200-validation --report /tmp/f200-report.json
```

The execution manifest contains `frozen_root: {path, sha256}`; the sealed root has
`status: frozen_before_fresh_validation`, `candidates`, `comparators`,
`validation_protocol: {path, sha256}`, `private_manifest_path`, and
`private_manifest_sha256`. Each root
candidate has `candidate_id`, `binary`, `binary_sha256`, absolute-path
`source_sha256` mapping and `definitions`. Root comparators each identify their
`binary_sha256`. Execution candidates contain `id`, `binary: {path, sha256}`,
`sources: [{path, sha256}, ...]`, and `defines`, exactly matching the seal. The
execution manifest also carries the matching `validation_protocol_sha256` and
`private_manifest_sha256`, `inputs: [{path, sha256}, ...]` in probe order,
`probes: [{id, class}, ...]` named user-00..user-07, `reference_path`, and
`comparators: {original: {path, sha256}, B088: {path, sha256}}` pointing to completed
fresh comparator summaries. Comparator input and binary hashes must match.

The driver makes no new reference captures. It reuses the fresh original archive
through `formant_study.run`, preserving normal host controls/reset, 250 ms preroll
and one-second tail, full raw output and one neutral calibration per binary.
Output root and report must be new. The driver verifies hashes before and after,
retains per-case audio/manifests locally, and writes partial reports until all
frozen candidates complete. Only then does it set `completed: true`.
Failures stop the run, preserve artifacts and write `failure.json` when the
output root exists. Do not rerun successful reserved cases or replace failed
models after seeing outputs. Callers own cleanup; no audio belongs in Git.

The seal additionally records `validation_adapter: {path, sha256}` pointing to the
executing module, and `validation_policy`, equal to `policy()`'s machine-readable
rate/block/formants/classes/metrics/guard declaration. The driver verifies these
against its actual code before rendering. Each execution probe also supplies
`prepared_id`, exactly matching the corresponding sealed private `inputs[].id`.
The driver binds all eight ordered paths, hashes and classes to that private
manifest's `prepared_path`, `prepared_sha256` and `kind`; `dry_vocal` maps to
`natural`, `synthetic_*` maps to `synthetic`. Duplicate or swapped probes, changed
source identities/classes, inconsistent case IDs and wrong reference physical
readbacks fail. Source-library identities need not be exported in public reports.

The execution manifest, seal, protocol, active adapter, private input manifest and
both comparator summaries are rehashed after each candidate. A pre-existing
output directory is never used for failure reporting. Partial report initialization
sets `completed: false` before rendering. On successful completion,
`descriptive_assessment_order` lists models meeting the predeclared engineering
criteria; ties within 1e-9 dB use smaller worst natural regression, then synthetic
shifted mean, then ID. If none meets the criteria, the research incumbent remains
B088. This ordering reports the frozen results and does not authorize changing
models, replacing finalists, deploying, or claiming listening equivalence.
