# Agent089: independent retained control attestation

Both new native source controls pass this read-only attestation. There is no
blocking source, build, manifest, scalar, replay-accounting or eligibility defect.
This review does not render audio or open any F500 reserved material.

| Control | Cases | Calibration cases | Historical sample replay records | Fixed natural shifted mixed score versus B088 |
| --- | ---: | ---: | ---: | ---: |
| S003-control | 210 | 4 | 210/210 exact | -0.4806809546024965 dB |
| B088-control | 210 | 4 | 210/210 exact | 0 dB |

Each control has all four suites, 30 inputs and seven Formant settings. All 132
primary natural shifted cases, neutral rows and diagnostic rows remain present.
Both controls are explicitly ineligible for development selection, including
S003 despite its negative descriptive score.

## What was independently checked

- Recomputed every aggregate, absolute scalar, delta, group and final row with
  the existing `formant500.aggregate` against the validated historical catalog.
  Every field matched exactly. Every per-suite raw/fixed scalar dictionary also
  equals the corresponding historical exact anchor.
- Checked all 420 retained replay rows and their identical copies in
  `readback.json` and `summary.json`, plus all eight calibration records. All
  428 candidate/reference manifest pairs were rehashed, linked to their retained
  readback hashes and checked for explicit controls/readbacks, 48 kHz/block 128,
  frame counts, reset policy, no normalization, no latency compensation, output
  hashes and latency metadata. Reference reuse manifests match their original
  archived reference manifest hashes.
- Rehashed all 420 still-retained historical exact-anchor WAVs. Their digests
  equal both the historical and newly captured WAV digests recorded by each
  replay. The original independent native readback reports all 420 sample
  arrays byte-identical. This attestation does not repeat that sample readback.
- Checked exact v3 generator/manifest/project provenance and retained source
  snapshots, plugin manifests and native binary/build identities. Complete
  source trees directly equal the original frozen S003/B088 anchor hashes.
- Rechecked the precontrol seal, all 3,449 runtime/source dependency files,
  historical catalog artifacts, compiler frontend/backend and SDK settings.
  Runtime remains DSP Lab `1.2.0.dev0`, commit
  `ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634`.
- Reviewed the existing root test log without rerunning unchanged tests:
  **95 discovered, 87 passed, eight explicitly skipped**, 17.451 seconds. Those
  skipped host/native integration tests are not treated as passing evidence.

The complete checked-file inventory, exact report records, source/binary
identities and scalar results are in [the JSON report](agent089-controls-report.json).
The [reproducer](reproduction/agent089/audit.py) uses the existing plugin adapter
and DSP Lab hashing/report APIs; it adds no hosting or measurement harness.

## Limits and audit history

Successful new input/candidate/reference audio was explicitly disposed after the
original complete independent readback. Both scratch roots are absent and the
retained control roots contain no WAVs. Saved hashes bind those disposed
captures; they are not available audio and cannot now be directly rehashed or
heard. The still-retained old comparator WAVs were rehashed separately.

The first read-only audit invocation assumed an archive manifest at
`case/manifest.json`; the existing layout is `case/reference/manifest.json`.
That audit-driver assumption was corrected. Its failure log and the subsequent
successful audit log are retained under `reproduction/agent089/`. A final
successful invocation added the direct full-source frozen-anchor comparisons.
No capture, comparator, measurement, source DSP, threshold or runtime changed,
and no audio was rendered or silently retried.

The two control replays support the development adapter gate. They do not
establish TD-PSOLA reset behavior, fresh reference fidelity, sonic identity,
listening acceptance or MPC/release qualification; those remain separate gates.
