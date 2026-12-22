# P100 isolated-control measurement API

`comparison/parameter100.py` owns VoxShift's case matrix, control order,
fixture profiles, source/runtime bindings and retention decisions. It composes
DSP Lab's signal primitives, normal host transport, finite float32 reader,
archive validator, hashing/JSON and owned workspaces. It does not implement a
second host or identify a proprietary reference algorithm.

The objective is intended control behavior and close reference features. Raw
waveform identity to Little AlterBoy is not a qualification condition. The
root-adopted `evidence/parameter-100/protocol-v2.json` supplies the exact values,
fixed contexts, windows, bands and prospective screening budgets. Output trim
has no reference parameter. The two meters and Preset have separate functional
drivers; this sonic loop never claims to execute those auxiliary cases.

## Planning and preflight

Use the exact packaged interpreter and DSP Lab commit recorded in the runtime
attestation. A full execution plan contains private local input identities and
belongs outside Git:

```sh
PYTHON=/private/tmp/voxshift-main-pin-verify-env/bin/python
"$PYTHON" -B comparison/parameter100.py plan \
  --protocol evidence/parameter-100/protocol-v2.json \
  --development /absolute/development/manifest.json \
  --build evidence/parameter-100/baseline-build.json \
  --runtime evidence/parameter-100/runtime-attestation.json \
  --reference /Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3 \
  --storage-root /absolute/new-capture-storage \
  --output /absolute/new-local-plan.json
```

`make_plan(protocol_path, development_manifest, build_path, runtime_path,
reference_path, storage_root=None)` returns a detached local dictionary. It
reads only the explicitly supplied development manifest, never searches for a
held-out manifest, checks every complete eight-control vector and deduplicates
exact profile/control/rate/block/order keys. Every logical tag remains an alias
to one canonical physical capture. Nonzero Output values map to the unchanged
unity-output reference endpoint and have zero reference-parameter weight.

The v2 matrix has 173 native and 155 reference sonic outputs, plus four impulse
contexts and one silence output per processor: 338 outputs in this driver.
The 22 auxiliary outputs remain a separate planned budget. Four development
sources have equal input status, including sparse/quiet material. Dynamic
natural IDs use the declared two-second natural template without normalization.
Planning regenerates and hashes exact input samples but loads no plugin.

Build records use the structure in `baseline-build.json`: complete recursive
`source_files`, manifest, framework files, exact native compiler command/output
and binary record. Missing source entries or different hashes fail before a
run root is created. The runtime record supplies `dsp_lab`, the exact `python`
path and explicit `guard_records`; it does not wildcard future plugin modules.

`preflight(plan_path, plan_sha, output, authorization, mode)` requires an absolute
new output path and root authorization with status
`authorized_parameter100_signal_capture`, the exact `plan_sha256`, and mode
`baseline` or `candidate`. It rechecks source/build/runtime/input/reference
identities and storage reserve. The optional shared storage root provides
cumulative new-capture budget accounting across jobs. No old file is deleted.

## Baseline and candidate execution

```sh
"$PYTHON" -B comparison/parameter100.py baseline \
  --plan /absolute/new-local-plan.json --plan-sha PLAN_SHA \
  --authorization /absolute/root-authorization.json \
  --output /absolute/new-capture-storage/baseline
```

`capture_baseline(...)` executes each canonical case once. Each processor gets
four impulse contexts first, then silence and its sonic matrix. Native program0
is explicit. The reference uses a fresh normal backend instance/default
program with all seven exposed sonic controls explicit; no fictional output
trim or unavailable backend program selector is sent.

Input/output WAVs, configs, raw host manifests, normalized archive manifests,
per-case measurements and progress/failure records remain local. Every normal
output receives a finite/stereo reread and separate second read with exact
feature recomputation. Shared archive validation checks original reference
identity before wrapper enrichment, preventing a changed host manifest from
being relabeled as current. One measured left-channel neutral impulse offset
per processor supplies the fixed feature-time view. Both channel impulse peaks
and reported delays remain observations; no per-case alignment is fitted.

```sh
"$PYTHON" -B comparison/parameter100.py candidate \
  --plan /absolute/new-local-plan.json --plan-sha PLAN_SHA \
  --baseline /absolute/new-capture-storage/baseline --baseline-sha REPORT_SHA \
  --build /absolute/candidate-build.json --build-sha BUILD_SHA \
  --authorization /absolute/candidate-authorization.json \
  --families Drive --output /absolute/new-capture-storage/C029
```

`evaluate_candidate(...)` validates retained baseline references without hosting
them again. Family selection is based on tags/controls, never observed scores.
`candidate_case_ids(plan, families)` adds shared neutral cases, fixed named
cross-control sentinels and zero-trim counterparts. Omit families for a complete
integrated matrix. Authorization additionally binds `candidate_build_sha256`,
`baseline_report_sha256`, exact `selected_native_ids` and boolean `retain_audio`.

Broad successful audio is disposable only after independent WAV reread,
feature recomputation and archive/identity checks. Permanent case JSON, exact
config/host/archive/measurement copies and all scalar observations are written
before DSP Lab cleans its owned workspace. Use `--retain-audio` for finalists
and selected diagnostics; baseline audio is always retained. A disposed output's
hash is provenance, not retained audio or a reusable capture archive.

Existing paths raise `FileExistsError`; source, control, archive, length or
finite-data mismatches raise `ValueError`; disk reserve/budget failures raise
`OSError`; child failures propagate. Every failure is unrankable and records its
active case without retry. Accessible partial stdout from a nonzero child and
all existing files are preserved. In broad mode the workspace is moved by a
same-filesystem rename on failure. A preservation failure is explicitly recorded.
Current shared transport does not expose zero-exit rejected malformed stdout or
in-process crash buffers; those bytes cannot be claimed retained. Hard process
or machine termination can prevent Python cleanup/preservation.

## Control order and signal descriptors

The optional `candidate_host.render(..., control_order=...)` applies the declared
Link-off-first/Link-last sequence and checks all final readbacks before audio.
The default remains the legacy order for existing callers. CLI configs may also
specify program and telemetry. The reference worker accepts the same native
order and maps only supported controls. A coupled unavailable state gets a
complete `control_state_unavailable` record without restoring/clobbering controls
or rendering audio. It remains inconclusive and is never counted as a captured
WAV. Normal unavailable states and infrastructure failures are distinct outcomes.

For own-source instrumentation, imported `render` also accepts an optional
`observation_callback(library, effect)`. After successful processing it stops and
suspends the instance, calls the observer before close, and detaches its finite
JSON-compatible return into `manifest.native_observation`. The caller owns the
specific observer ABI/units. An invalid observer result still closes the
instance. Default `None` adds no calls or audio changes; CLI transport does not
load arbitrary observer code from configuration.

`parameter100_features.fixture` builds named input profiles through shared
signal primitives. H profiles have cosine phase0 and fixed analytic input gain;
CSTEP integrates previous-sample frequency from phase0, uses a harmonic count
bounded by its highest note and one gain from the first plateau. BURST applies
only each burst's fade. Natural prepared samples are unchanged except common
silence padding. Full profiles are versioned by code, policy and sample hashes.

`measure_audio(audio, profile_id, policy, neutral_delay=0)` accepts the complete
finite stereo float32 recording. It retains full peak/RMS/DC/headroom/startup/
tail observations, fixed log-band power, all unconstrained YIN period candidates
and broad spectral partials. Natural spectral features cover the full declared
two-second body; the separate 4096-frame/960-hop pitch schedule retains voiced
and missing coverage. Raw and neutral-delay feature views remain separate.
The first YIN minimum or largest partial is not adjudicated as the fundamental.

`shape_fit` profiles one common dB offset only within the analytic envelope
diagnostic. It retains that offset, raw levels, all shift losses and descriptive
near-minimum width; it does not modify audio or invent a confidence pass.
`mix_diagnostics` is an explicitly declared two-endpoint system-identification
diagnostic, reporting rank/conditioning/coefficients/residual. A deficient basis
is inconclusive. Coefficients are not applied to stored audio.

`compare_features` retains raw absolute band differences and a separately
labeled shape-only common-level offset. Its active mask is the union of both
outputs, so candidate-only energy remains visible. Natural first-period deltas
retain every frame and missing coverage; ambiguity is not target-corrected.
No pooled waveform score, perceived-pitch verdict or sonic-equivalence verdict
is generated. Domain-specific interpretation and prospective family budgets
remain the consuming protocol's responsibility.

`public_summary` and `public_candidate_summary` export anonymous numeric
whitelists without individual input identities/paths/hashes. Full plans,
configs, audio and provenance remain local. Host-double tests exercise the
actual loop and failure paths but do not establish native or reference behavior.

## Full-matrix descriptor export

`evidence/parameter-100/summarize_full_matrices.py` is a P100-specific analysis
adapter for completed same-plan, full 178-output native development matrices.
Its `--baseline`, `--candidate`, `--protocol` and new `--output` paths are explicit.
It checks each candidate result and persistent acquisition metadata record,
keeps all 196 logical sonic rows, and exports existing absolute/shape/level
descriptors plus descriptive family distributions. Output-only rows stay marked
`analytic_output_only`, with no invented reference comparison. First-YIN pitch
deltas are omitted because they require independent harmonic-family adjudication.

The command renders no audio. Acquisition-time double reads and feature
recomputation are recorded separately from analysis-time metadata checks;
disposed broad audio cannot be reread or used for listening. An existing output
raises `FileExistsError`; incomplete/mismatched plans, matrices or metadata raise
`ValueError` or the existing hash-check error. No input or old report is modified.
See [PARAMETER100_RESULTS.md](PARAMETER100_RESULTS.md) for the command and scope.

Historical Track B/F200/F300 generation now defaults to the immutable original
parent in `evidence/formant-100/sources/released-parent`, with revision and hashes
in `SOURCE.json`. Explicit `--frozen-project` overrides retain their existing
semantics. Existing B086/B088 source checks continue to enforce exact historical
bytes; the production Robot/tracker corrections do not redefine those experiments.
