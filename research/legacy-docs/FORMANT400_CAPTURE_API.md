# F400 frozen fresh-reference capture API

`comparison/formant400_capture.py` is the plugin-specific entry point for one
new licensed Little AlterBoy reference campaign and the exact known-source
original and B088 comparator binaries. It does not select, build or capture
finalists. `formant_study.run` and DSP Lab continue to own audio transport,
hosting, archives, impulse calibration and unchanged raw/fixed-offset metrics.
The production processor and installed plugins remain unchanged.

```sh
python comparison/formant400_capture.py \
  --frozen-root /absolute/finalists-frozen.json \
  --output-root /absolute/new-f400-comparator-captures \
  --execution-manifest /absolute/new-f400-execution.json \
  --report /absolute/new-f400-capture-report.json --plan
```

Remove `--plan` only after the complete F400 finalist freeze and authorization
for reserved access. Use the sealed interpreter/runtime. Normal licensed iLok
service access must be available to the reference worker. This entry point
performs no licensing modification, installation, vendor-code inspection or
automatic retry.

All four path arguments are required. The output directory, execution-manifest
file and report file must be new, distinct and outside one another. Existing
destinations, including dangling symlinks, fail before the seal is read. The
caller owns retained outputs and cleanup. `--plan` verifies the public freeze
and prints the fixed matrix without opening or hashing the private manifest,
opening prepared audio, loading either plugin or creating files.

## Seal contract and access order

The root record must have `status: frozen_before_fresh_validation` and the
complete fields consumed by unchanged `formant300_validation.attest` and
`formant200_validation`: source-built original/B088 records, scoped 196-case
development byte agreement, one to three unique exact candidates, compiler and
backend/SDK attestation, every executed runtime dependency, full DSP Lab pin,
reference bundle identity, private manifest identity, validation adapter,
attestation adapter, validation policy and F400 validation protocol.

Optional `development_amendments: [{path, sha256}, ...]` seals the activation and
initial-phase amendment documents. Every declared amendment is verified before
private access and again after capture; these records do not alter the unchanged
wrapper's exact runtime dependency inventory.

Four additional records use the usual `{path, sha256}` shape:

| Field | Required artifact |
| --- | --- |
| `capture_adapter` | Executing `comparison/formant400_capture.py` itself |
| `reserved_metadata` | F400 `reserved-metadata.json` |
| `reserved_manifest_schema` | F400 `reserved-manifest-schema.json` |
| `experiment_protocol` | F400 `PROTOCOL.md` |

Each finalist requires `candidate_id`, `binary`, `binary_sha256`,
`source_sha256`, `definitions`, `source_archive`, `build_provenance`,
`framework_archive` and `sdk_archive`. `source_sha256` must cover the complete
compiled project's `plugin.json` and `src` tree using absolute paths.
`build_provenance` is the unchanged F400 SDK Builder `build.json`: its binary,
definitions, exact `build_argv`, compiler command/path/hash must agree with the
candidate and compiler seal. Archives must exist and match their sealed hashes.
Finalist IDs and binary hashes must be distinct; IDs must be basenames.

Before private access, `attest(frozen)` checks the status, self identity, local
public F400 protocol/schema/metadata identities, the public reservation SHA,
the unchanged validator policy, **all** unchanged F300 attestation checks,
complete finalist source/build identities, actual DSP Lab runtime and reference
bundle. It never opens or hashes the private manifest. A missing mandatory
artifact blocks execution. The schema/protocol identities must match the
published metadata; the private manifest SHA is fixed at
`f6e871466514f919e6168cc15daf94c8c67f318880926c716b8b6776825b949f`.

After this succeeds, the attempt owns a fresh output root and started report.
Only then does `reserved_inputs` verify/read the private manifest, reuse
`formant200_validation.execution_labels`, verify every prepared file hash and
finite stereo float32 48 kHz format, and check declared frame counts. The eight
ordered inputs bind to `user-00` through `user-07`: six `dry_vocal` natural
inputs followed by two distinct `synthetic_` diagnostics. Paths, IDs and hashes
remain local.

## Capture and verification

The adapter calls the unchanged study runner twice, in fixed order:

1. `original/`: one new 56-case licensed-reference campaign and exact original
   comparator, plus its independent neutral-impulse calibration.
2. `B088/`: exact B088 comparator against the same archived references, including
   reuse of the reference calibration. No second reference campaign is hosted.

Both runs use 48 kHz/block 128 and Formant -12,-6,-3,0,+3,+6,+12 semitones;
Pitch 0, Drive 0, Mix 100%, Link off, Transpose, Output 0 dB and bypass off.
The existing study runner preserves fresh native processes/reference instances,
250 ms silence preroll, one-second tail and no discarded warmup. Each processor
uses its own single measured neutral offset across all cases. Raw values remain
available; there is no fitted gain, polarity, phase or per-case delay.

`verify_run` reuses the common exact 56-case matrix validator and existing
reference archive validator, then checks every native manifest, physical control
readback, identity, file hash, finite output, input/output length, latency and
capture policy, including calibration. Every reused reference file must have
the original archive bytes. The summary retains all metrics and adds scalar
capture evidence hashes. Both complete capture trees are verified again after
rendering. All frozen/runtime/reference/amendment artifacts are attested
again after both runs, and the seal/private/prepared hashes are rechecked.

Only a complete successful attempt writes the execution manifest accepted by:

```sh
python comparison/formant300_validation.py \
  --manifest /absolute/new-f400-execution.json \
  --output-root /absolute/new-f400-finalist-validation \
  --report /absolute/new-f400-finalist-report.json
```

That unchanged wrapper calls unchanged `formant200_validation.py` with the
same F400 frozen root, validation protocol SHA and private manifest SHA. The
historical module names do not limit the round. Running that separate command
hosts finalists and is outside this capture entry point's work.

## Results, failures and limits

`execute(args)` accepts the five parser attributes and returns a plan or capture
report dictionary. Success records the exact summary/execution identities,
calibration, verified counts and unchanged before/after attestation counts.
Missing files raise ordinary filesystem errors; seal/schema/hash/control,
matrix/runtime/reference mismatches raise `ValueError`; shared host failures
propagate. Any failure after the attempt owns its root preserves partial audio,
logs, summaries, a failed report and `failure.json`. No valid execution manifest is
published for an incomplete capture; an interrupted or failed attempt must not
be silently replaced or retried.

Keep audio, vendor binaries, private manifest/execution metadata and blind keys
local. Only reviewed identity-safe scalar evidence, code and documentation may
be committed. These measurements supply no listening, sonic-identity, MPC,
deployment or release verdict. The predeclared qualification criteria remain in
the [F400 validation protocol](../../evidence/formant-400/validation-protocol.md).
