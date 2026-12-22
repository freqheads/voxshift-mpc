# F500 sealed capture and validation API

`comparison/formant500_capture.py` prepares one new normally licensed Little
AlterBoy reference campaign, the exact known-source original/default and B088
comparators, and secondary S003. `comparison/formant500_validation.py` then calls
the unchanged F300 source-attestation wrapper and unchanged F200 primary
validator, adding S003 measurements in separate `secondary_comparators` fields.
This is isolated reference-fidelity research. It supplies no listening, sonic
identity, deployment, release or MPC acceptance decision.

```sh
python comparison/formant500_capture.py \
  --frozen-root /absolute/finalists-frozen.json \
  --output-root /absolute/new-f500-comparators \
  --execution-manifest /absolute/new-f500-execution.json \
  --report /absolute/new-f500-capture-report.json --plan

# Only after the complete source/binary/runtime/protocol freeze and reserved
# access authorization: run the same command without --plan, then:
python comparison/formant500_validation.py \
  --manifest /absolute/new-f500-execution.json \
  --output-root /absolute/new-f500-finalists \
  --report /absolute/new-f500-validation-report.json
```

All displayed paths are required command arguments; use the exact sealed Python
runtime. The capture root, execution manifest and report must be new, separate
paths outside one another. Existing files/directories and dangling symlinks fail
before any seal read. Validation similarly guards its root, final report and the
sibling `*-primary.json` / `*-primary-core.json` reports before reading the
execution manifest. No command automatically retries, resumes, replaces a failed
attempt or chooses finalists. These entry points do not build or install plugins.

`--plan` fully attests the public seal and prints the matrix. It creates no
files, reads/hashes no F500 private manifest or audio, and loads no audio plugin.
There is no authorization implied by preparing the adapter or running unit tests.

## Complete seal and access order

The frozen root must have `status: frozen_before_fresh_validation`, one to three
unique candidate IDs and distinct exact binary hashes, and every artifact
required by unchanged `formant300_validation.attest`. `comparators` remains
**exactly original and B088**; `validation_adapter` is the unchanged F200 module,
`attestation_adapter` the unchanged F300 module and `validation_policy` the exact
unchanged `formant200_validation.policy()` dictionary. The complete runtime
inventory, SDK/compiler/backend/SDK-settings identities, scoped 196-case
historical byte check, full DSP Lab pin and reference-bundle identity are checked
before any private F500 read and again after the campaign. Historical byte checks
prove only the declared development fixtures, never unknown old binary sources.

Additional required records, all shaped `{path, sha256}`, are:

| Field | Artifact |
|---|---|
| `capture_adapter` | Executing `comparison/formant500_capture.py` |
| `secondary_validation_adapter` | Executing `comparison/formant500_validation.py` |
| `reserved_metadata` | This checkout's F500 `reserved-metadata.json` |
| `reserved_manifest_schema` | This checkout's F500 `reserved-manifest-schema.json` |
| `validation_protocol` | This checkout's F500 `validation-protocol.md` |

The public metadata must link to those exact schema/protocol records. The
F500 private manifest identity is fixed at
`867cdf7ef9ab7372c7f9b6642132e8f2faf1ab85676139330e2c700cbe982467`.
The private path is compared as a public string during attestation; it is not
resolved, opened or hashed until all public checks pass. Optional
`development_amendments` are an explicit list of path/hash records, also checked
before and after capture.

Each candidate needs `candidate_id`, `binary`, `binary_sha256`, `definitions`,
`source_sha256`, `build_provenance`, `source_archive`, `framework_archive` and
`sdk_archive`. IDs must be basenames. `definitions` is a nonempty list of unique
literal compiler macro strings. `source_sha256` covers the **entire** generated
project's `plugin.json` and recursively all `src` files, with absolute path keys.
The TD-PSOLA architecture may add source files; no historical fixed file count is
used. The SDK Builder `build.json` must link the exact binary, definitions,
project, native/system build arguments and compiler command/path/hash. All
source/build/framework/SDK archives must exist and match their frozen hashes.

`secondary_comparators` must contain exactly `S003`, with the same complete
source/binary/build/archive fields and an additional `frozen_source` path/hash
record for the final F400 seal:
`f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`.
All S003 fields must equal that seal's S003 candidate. Its full source tree,
compiler/backend/SDK-settings identities, exact build and all three archives are
checked. S003 does not enter the unchanged primary comparator dictionary.

After successful attestation, capture owns its new retained root and started
report. Only then does it verify/read the private manifest and prepared audio.
It reuses unchanged F200 ordered identity/class binding and F400 finite float32
readback, additionally enforcing public IDs `reserved-01` through `reserved-08`,
six ordered two-second dry naturals and two four-second synthetic diagnostics.
The eight paths/hashes and source identities remain local.

## Capture, verification and controls

Capture runs in fixed order: original, B088, S003. Original hosts the only new
56-case reference matrix plus one neutral-impulse calibration. B088 and S003 each
render their 56 cases and own calibration against **the same original reference
archive**, including calibration. Every reused reference WAV and manifest must
retain the exact original bytes. Finalists later use that same archive.

All runs use 48000 Hz / block 128, Formant -12,-6,-3,0,+3,+6,+12 semitones,
Pitch 0 semitones, Drive 0%, Mix 100%, Link off, Transpose mode, Output 0 dB,
and Bypass off. `formant_study` and DSP Lab retain all hosting, native ABI
transport, source preparation, archive validation and metric mechanisms. Each
native render uses a fresh process/instance, initial program zero, explicit
controls before mains-on, 250 ms silence preroll, one-second tail and no discarded
warmup. Physical readbacks allow `1e-4` physical units and `1e-6` normalized units;
reference readbacks retain the established 0.05-unit tolerance.

Every case and calibration gets independent finite stereo float32/hash/length,
control, native-manifest, reference-archive, reset/timing and latency checks.
Captured inputs must equal the exact prepared samples with the declared silence
padding. Neutral impulse peaks are independently remeasured and raw/fixed metric
dictionaries recomputed exactly using shared DSP Lab `compare`. Each processor
uses its own one neutral offset across all settings; there is no gain, polarity,
per-case delay, phase or output-level fitting. Summary and case JSON must equal
their retained on-disk versions. All three complete capture trees are checked
again after rendering; seal, runtime, private manifest and prepared hashes are
rechecked before the execution manifest is published.

The execution manifest retains `comparators: {original, B088}` and separate
`secondary_comparators: {S003}` summary records. It binds both new adapters,
protocol/private hashes, ordered inputs/classes, exact finalists and reference.

## Unchanged primary endpoint and separate S003 results

Validation first performs the same complete public preflight. It then verifies
private/execution bindings and all comparator archives, invokes unchanged
`formant300_validation.execute`, and independently verifies all finalist audio,
calibrations, controls and metrics. Full comparator checks and source/runtime
attestation repeat after validation.

The primary set remains **36 natural nonzero cases**, with both component means
strictly below zero against **both original and B088**, and every individual
natural shifted component regression at most +1.0 dB against **each** comparator.
Missing, nonfinite and failed cases prevent completion. Neutral and diagnostic
cases have zero primary weight. Qualification, the B088 mixed-score ranking and
all tie rules come directly from unchanged F200 policy.

S003 reports all 56 absolute candidate/comparator component pairs, raw/fixed
deltas, natural/synthetic shifted/neutral/negative/positive and per-input groups,
means/medians, worst cases and improvement/regression counts. Its 36-case mean
and +1 dB guards are descriptive. `primary_weight: 0` and
`affects_qualification_or_ties: false` are explicit. A failing S003 comparison
cannot veto a primary qualification; an improving S003 comparison cannot supply
one. The wrapper checks that adding S003 evidence leaves primary ordering exact.
The independent functional two-knob/native safety matrix remains a separate gate.

## Python API, retention and errors

Capture exposes `execute(args)` for the five parser fields and returns a plan or
capture report. `attest(frozen)` is public-only. `attest_public(frozen, public)`
is the explicit public-binding helper used by portable synthetic fixtures; the
production attestor supplies this checkout's fixed public directory.
`compiled_project(entry, compiler, name)` returns complete source/build records;
`secondary_linkage(entry, old)` checks S003 against an already-checked F400 seal.
`reserved_inputs(frozen)` is private and must follow attestation.
`verify_run(output, summary, entry, frozen, identities, labels, reuse=None)`
performs all 57 capture readbacks without hosting and returns scalar/hash evidence.
`reuse` is the original archive root for B088/S003/finalists, otherwise `None`.

Validation exposes `execute(args)` for its three parser fields and returns the
final report. `secondary_assess(candidate, secondary, labels)` consumes completed
study dictionaries and exact eight-probe labels, returning only secondary
measurement evidence. It does no hosting, fitting, qualification or ranking.

The caller owns **all retained local audio**, prepared copies, archives, native
and reference manifests, case comparisons, summaries, calibration, partial logs,
unexpected files and reports. No success or failure cleanup deletes them. On a
catchable error/interruption, a failed report and failure record remain. A late
capture publication failure moves the attempt-owned execution manifest to
`failed-execution-manifest.json` inside the retained root so no usable execution
manifest survives that failed attempt. Primary validation reports remain intact
if later secondary or final attestation fails; the final F500 report is failed
and incomplete. Hard termination can leave a started report, but already-written
files remain; uncatchable process/machine failures cannot execute status updates.

Missing artifacts raise filesystem errors; identity/schema/control/matrix/metric,
source/build/runtime/reference discrepancies raise `ValueError`; existing
outputs raise `FileExistsError` before manifest access; host and write failures
propagate. There is no partial score substitution or automatic retry. Keep all
private identities/audio/execution files, vendor binaries and blind keys local.
Only reviewed identity-safe scalar evidence and public code/docs belong in Git.

Tests use self-contained public synthetic metadata/audio and host doubles,
including relocated paths. They supply no licensed-reference, fresh-input,
listening or actual native integration result.
