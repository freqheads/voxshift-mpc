# F500 four-suite development API

`comparison/formant500.py` measures isolated-formant reference fidelity using
actual own-source native plugins at 48 kHz/block 128. It composes the existing
SDK Builder, `formant_study` archive/capture adapter and DSP Lab audio workspace,
finite float readers, hashing and metrics. Historical runners, reference capture,
framework, fixture recipes and strict fresh-validation rules remain unchanged.
The measurement does not establish sonic identity or listening/hardware acceptance.

## Public entry points

```sh
python comparison/formant500.py --candidate-id T005 \
  --manifest /absolute/generated/candidates.json --plan
python comparison/formant500.py --candidate-id T005 \
  --manifest /absolute/generated/candidates.json \
  --catalog /absolute/development-catalog.json --output /absolute/new-T005-run
python comparison/formant500.py --candidate-id S003-control \
  --manifest /absolute/generated/candidates.json --output /absolute/new-S003-replay
```

`run(args, *, model_loader=None)` requires `manifest`, `candidate_id`, `catalog`,
`output`, and `plan`. The optional loader returns `(models_module, manifest,
candidate)`; the default is `formant500_models.load_candidate`. The module owns
exact grid/control declarations and `validate_project(candidate, manifest)`,
which checks the declared source law, source/manifest/provenance hashes and
parent identity, returning a stable JSON-compatible source identity dictionary.
The candidate has `candidate_id`, `project_dir`, integer macro `definitions`
and `exact_anchor`. Only separate controls may have an exact anchor, `S003` or
`B088`. Controls are always ineligible for development selection.

`--plan` reads the model declaration and prints the complete matrix/storage
policy. It creates no output, opens no development catalog and performs no build
or audio capture. A real run requires a new output root. Source snapshots and
native build output belong to that root and remain available after completion.

## Development catalog and source identity

`load_catalog(path)` returns `(catalog, comparators, inputs, tracked)`.
`comparators[suite][name]` holds the complete historical study summary;
`inputs[suite]` holds the ordered prepared paths; `tracked` maps checked absolute
paths to SHA-256. The new schema is `voxshift-f500-development-catalog-v1`:

- `dsp_lab` is the exact executing `toolchain()` identity.
- `historical_catalog` is a path/SHA record for the unchanged F400 development
  catalog. Its original/B088 source/build/archive checks are reused.
- `frozen_source` identifies the final F400 seal with SHA
  `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`.
- `comparators` contains original/B088 records equal to that historical catalog,
  and S003's `binary` path/SHA plus that same `frozen_source` record. The S003
  source, plugin manifest, build, source/framework/SDK archives and compiler
  frontend/backend/SDK settings are checked against the final F400 seal.
- Each `suites` record declares `inputs`, `natural`, prepared `manifest` path/SHA,
  archived reference `archive` root, and original/B088/S003 `summaries` path/SHA.

| Suite | Inputs | Natural | Diagnostic | Cases |
|---|---:|---:|---:|---:|
| f100 | 6 | 4 | 2 | 42 |
| f200 | 8 | 6 | 2 | 56 |
| f300 | 8 | 6 | 2 | 56 |
| f400 | 8 | 6 | 2 | 56 |
| Total | 30 | 22 | 8 | 210 |

All old F100/F200/F300/F400 recordings, including their former reservations,
are DEVELOPMENT. Historical split strings have no fresh-validation meaning.
This runner has no API for opening new F500 reserved manifests or audio.

## Policy and scoring

`validate_matrix(summary, suite)` requires every ordered probe at seven formants
(-12,-6,-3,0,+3,+6,+12 semitones), 48 kHz/block 128, finite scalar evidence,
explicit isolated-formant controls and reference readbacks. Pitch/Drive/Output
are zero, Mix is 100%, Link and Bypass are off, and Mode is Transpose.

`aggregate(results, comparators)` requires all four suites and all three
comparators in suite-first orientation. It retains 210 namespaced rows and
`aggregate.{shifted,neutral,all}.{raw,fixed_delay}.vs_{original,B088,S003}`.
Natural, synthetic, suite, direction and per-input results retain both component
means/medians, individual worst regressions, regression/improvement counts and
mixed scores. No diagnostic, neutral or failed case is silently discarded.

The primary `score_db` is the mean across 22 equally weighted natural inputs,
each with six equally weighted nonzero formants (132 cases), of
`0.5*(residual RMS dBFS delta + spectral magnitude RMSE dB delta)` versus B088.
Lower improves; this mixed dB arithmetic has no perceptual-distance meaning.
`dR_db` and `dS_db` remain separate, even when one component regresses.
Development eligibility requires a non-control and `score_db < 0`.

The strict frozen fresh criteria remain separate: both natural shifted component
means must improve against both original and B088, with every such individual
component regression at or below +1 dB against each comparator. This development
runner does not apply those criteria to select or qualify reserved evidence.

## Audio ownership, independent readback and failures

Each model builds once and executes four complete studies inside one DSP Lab
`audio_workspace()`. Each study performs its established neutral impulse
calibration, fresh candidate process per case, raw timing, 250 ms preroll and
one-second tail. One neutral delay applies to all formants; raw and fixed-delay
metrics remain. No per-case gain, polarity or delay fitting occurs. No reference
plugin is hosted: references come from explicitly verified old archives.

`verify_capture(case, input_path, settings, binary)` independently rereads finite
stereo float32 input/candidate/reference audio, checks lengths, plugin/input/output
hashes, runtime, reset/timing, all explicit settings and physical candidate
readbacks (absolute tolerance `1e-4` physical units and `1e-6` normalized).
Reported candidate/reference latencies must reproduce calibration metadata and
remain consistent in every case. Reference archive/readback validation
uses the existing study/DSP Lab adapter. It returns scalar/hash evidence and the
two output arrays, owned by its caller.

`verify_studies(studies_root, results, binary, catalog, comparators,
exact_anchor=None)` independently rereads all 210 case pairs and four calibration
pairs. It recomputes every raw/fixed metric dictionary exactly, verifies calibration
peaks and manifests, and requires matching cross-suite offsets. An exact control
additionally compares all 210 candidate sample arrays byte-for-byte to its
historical comparator. A mismatch fails; it is never treated as a new gain.

`capture_development(root, binary, sources, definitions, catalog, comparators,
inputs, exact_anchor=None, finalize=None)` composes those steps. Its optional
finalizer executes while the entire audio workspace still exists, so late
source/runtime/build recheck failures preserve all audio too. There is one capture
pass and one independent readback pass, with no retry, resumption or partial score.
The caller owns the new retained output root; DSP Lab owns disposable scratch.

Successful runs retain source/model/manifest snapshots, `frozen.json`, `build.log`,
`build.json`, all study JSON records including exact candidate/reference capture
manifests, `readback.json`, `audio-retention.json`, optional `control-replay.json`,
and final `summary.json`. Every case retains input/candidate/reference hashes and
capture-manifest hashes. Source, runtime, compiler and binary identities are
checked again before cleanup. Calibration audio identities are retained too.

The predeclared retained audio subset is empty. Successful scratch audio is
explicitly disposable after complete verification and is unavailable for later
rehash or listening; retained hashes bind that now-disposed capture, not an
available audio archive. The permanent scalar record states this explicitly.
Historical comparator audio remains at its original location.

On any exception, interruption or graceful termination while the workspace is
owned, the entire scratch directory is moved to
`failed-audio-workspace` before DSP Lab cleanup. Partial captures, unknown files
and diagnostics remain intact. A failure record is non-rankable; a late partial
summary is retained as `failed-summary.json`. No partial `summary.json` is
published as successful. Missing files raise filesystem errors, inconsistent
source/hash/control/metric/timing evidence raises `ValueError`, SDK build failure
raises `RuntimeError`, and reused output raises `FileExistsError` before access
to the model loader. An uncatchable process/machine failure cannot execute Python
cleanup or preservation; DSP Lab's temporary directory is the surviving evidence.

The behavioral tests use synthetic scalar/audio fixtures and host doubles. They
exercise full 210-case replay accounting, final-case mismatch, exact independent
metric checks, early and late full-workspace failure retention, successful disposal
and relocated fixture paths. Actual source-exact S003/B088 control runs remain
separate native integration evidence and must precede worker evaluation.
