# One-candidate F100 evaluation

`comparison/formant100.py` is the VoxShift-specific adapter for the declared
72-member grain grid in `evidence/formant-100/candidates.json`. It evaluates
one assigned candidate per invocation. All existing recordings, including
historical heldout cases, are development data. It makes no new reference
captures and does not perform fresh validation or establish sonic identity.

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant100.py \
  --candidate-id A009 --plan
/private/tmp/voxshift-formant-env/bin/python comparison/formant100.py \
  --candidate-id A009 --output /private/tmp/f100-A009-first
```

`--candidate-id` accepts `A009`, `009`, or `9`. `--candidates` optionally selects
another manifest with the same schema. `--project-dir` optionally selects the
source plugin project, containing `src/` and `plugin.json`; it defaults to this
checkout's `plugins/VoxShift`. This option does not select a different SDK or
measurement harness. `--output` must be a fresh directory and is required except
with `--plan`. Plan mode only reads the candidate manifest and package identity;
it does not build, load plugins, check archive audio, or create an output path.
Use the frozen Agent007 source before starting production evaluations.

The manifest's `candidates` list must uniquely identify `agent_number`,
`candidate_id`, and `definitions`. Definitions must contain exactly
`VOXSHIFT_EXPERIMENTAL_FORMANT=2`, `F100_EPOCH=0..3`, `F100_TAPER=0..2`,
`F100_SUPPORT=0..2`, and `F100_INTERPOLATION=0..1`. They are passed as actual SDK
compiler definitions and also recorded in measurement provenance.

The adapter copies source files and manifest into `OUTPUT/project`, freezes their
SHA-256 hashes and the candidate manifest, SDK builder, framework, input and
baseline-summary hashes before compilation, and uses `scripts/build.py`'s
`Builder.build_native` with the system native compiler. It verifies the snapshot,
framework and builder are unchanged after compilation and records the resulting
binary hash. Scratch paths are unique because the output directory cannot be
reused. Source projects and the installed MPC plugin are not modified. Scratch
artifacts and audio remain available for review; the caller owns their cleanup.
SDK `ensure_host_sim` has a shared `.sdk-tools/host_sim` output and a dependency
mtime rebuild check without a concurrency lock. This adapter never invokes it:
the existing ctypes ABI renderer requires no host_sim. Concurrent candidate
builds therefore write only their separate output projects. Outer campaign
management chooses candidate concurrency; the existing study executes its cases
sequentially via the shared DSP Lab scheduling interface with one worker.

The adapter calls `formant_study.run` with `split=all`, the actual copied source
paths, actual definitions, and the fixed archive
`/private/tmp/voxshift-formant-lab/measurements/formant-baseline-48000-128`.
The original matching-rate stereo float32 inputs are
`/Users/cnolet/Documents/ChatGPT/VoxShift Plugin/measurements/vocal-inputs/vocal-0.wav`
and `vocal-1.wav`. No normalization, resampling, per-case alignment or gain fit is
introduced. DSP Lab supplies subprocess audio transport, archived reference
validation, finite audio checks, waveform metrics, hashes, scheduling and atomic
finite JSON reports through the existing study. The installed reference bundle
must still exist for archived bundle-hash validation; it is not hosted for a new
capture.

There are 42 measured pairs: tone, burst, vowel glide, stereo, user-00 and user-01
at Formant −12, −6, −3, 0, +3, +6 and +12 semitones. Rate is 48000 Hz and block
size is 128 frames. Pitch=0 semitones, Drive=0%, Mix=100%, Link=off,
Mode=Transpose, Output=0 dB, Bypass=off. Each candidate uses a fresh process and
instance. Existing 250 ms preroll and one-second tail remain in the measurements.
An additional neutral impulse calibrates one candidate/reference offset in
frames, fixed across all 42 pairs. Both unfitted raw and fixed-delay metrics are
retained, including neutral cases.

For each view and case, signed changes are candidate minus the original baseline:
`residual_rms_dbfs` and `spectral_magnitude_rmse_db`. The case score in dB is half
their sum; **lower is better** and zero means unchanged for this objective.
The selection score is `aggregate.fixed_delay.weighted_score_db`. Each user case
has weight 1/28 and each diagnostic case weight 1/56, giving 50% to natural voices
and 50% to diagnostics, with equal probe/formant weights inside each class.
Both views include their weighted score, weighted metric changes, per-probe
means, worst case and unweighted NumPy linear-interpolated 90th percentile across
all 42 cases. Metric-specific worst/p90 changes are also retained. Positive worst
changes expose regressions even when a weighted mean improves. This mixed dB
objective is a declared development ranking rule, not a perceptual distance or
an equivalence threshold.

`OUTPUT/summary.json` retains all baseline and candidate raw/fixed metrics and
changes per case, development labels, aggregate scores and hard finite flags.
`all_audio_finite` relies on DSP Lab's render/read rejection of nonfinite samples;
all scalar row values are separately checked. `OUTPUT/study` keeps the original
study's per-case manifests, references, candidate WAVs, calibration, listening
page, and summary. Historical split labels in that provenance are retained but
confer no validation status; the new outer summary labels every case development.
`frozen.json`, `candidates.json`, `build.json` and `build.log` identify the frozen
configuration and native build. No elapsed time is a CPU performance measurement.

Missing inputs/archive/plugin bundle, unknown candidate IDs, unsupported macros,
existing output directories, source mutation, compiler errors, reference hash or
control mismatches, wrong matrix membership and nonfinite results fail with a
nonzero exit code. Failures after fresh output creation write `failure.json` with
`rankable=false`; errors before directory creation leave no output. Incomplete
runs cannot produce a measured ranking summary. The study also preserves its
own failure details where applicable. Failures must not be silently omitted from
campaign results, and a failed directory must not be reused for a retry.

The adapter also accepts `--baseline DIR` and `--input-root DIR` to locate the
archived development study and its two original vocal inputs. The latter defaults
to this checkout's `measurements/vocal-inputs`. Historical default archive paths
are convenience defaults; a clean checkout must supply its own matching archive.
Plan mode prints the resolved choices without reading the audio.

`comparison/formant100_wet.py` generates the eight opt-in Track B projects:

```sh
python comparison/formant100_wet.py --output /tmp/voxshift-wet --best-parent 22
```

`--output` is required. `--frozen-project`, `--color-fit`, and `--startup-fit`
select source and scalar coefficient inputs. The shipped defaults contain the
frozen research coefficients; generation performs no fitting or audio capture.
`--evaluate-b081` additionally evaluates the first generated project against the
original development archive. Generated projects remain outside the released
source. `generate(best_parent=None, *, output, frozen_project=None,
color_path=COLOR, fit_path=FIT, fit_source=FIT_SOURCE)` returns eight declaration
dictionaries and writes the manifest, source snapshots and hash provenance.
Parent 9 is fixed for B081–B084; `best_parent` in 9..80 selects B085–B088.
An omitted parent leaves those four pending. Reusing a directory with a different
declaration raises `ValueError`; callers own generated artifacts and cleanup.
Unknown source patch anchors fail instead of silently producing a partial patch.

Track B is an empirical 48 kHz model of wet coloration/startup. Its actual ABI
reports 2,417 samples, its neutral wet impulse peak is 2,419, and dry delay is
2,417. Other sample rates are unqualified. It is not installed on MPC. These
numbers and the ranking objective are not sonic-equivalence criteria.
The portable generator was checked to reproduce all eight evaluated v2 source
trees byte for byte. Original evaluation adapter/generator hashes remain in
historical evidence; portability edits do not rewrite those evaluations.

The frozen validation policy adapter is retained as
`evidence/formant-100/validate_frozen.py`. It reuses the same study/archive APIs:

```sh
python evidence/formant-100/validate_frozen.py \
  --comparison-dir comparison --manifest /path/execution-manifest.json \
  --baseline-summary /path/fresh-reference/summary.json \
  --output-root /tmp/new-validation --report /tmp/new-report.json
```

`validation-manifest-schema.json` shows its explicit path/hash records. It
requires one to three distinct frozen candidates, six distinct matching-rate
inputs with `natural`/`synthetic` classes, both classes present, and the exact
42-case baseline. `sources` lists hash-verified source files; `defines` lists the
actual build definitions. Outputs must be new. Each output study retains audio,
per-case manifests and raw/fixed metrics; the report retains class-balanced means,
nonzero-only means, all case deltas and worst-regression counts. Missing files,
hash mismatches, invalid matrices, existing outputs or hosting failures stop the
run. Callers own disk cleanup. A complete report sets `completed: true` only after
all candidates finish. The retained round's inputs are now consumed validation
data; use newly reserved inputs for a future validation claim.
