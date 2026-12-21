# One frozen F400 candidate per worker

The coordinator supplies the exact manifest, generator, adapter and catalog
SHA identities after model/native/control preflight. Do not start from draft
generated projects. An assigned R005–R084 row maps to that actual agent number;
the three named source controls are outside the grid.

Read `PROTOCOL.md` and the assigned manifest row. Verify the supplied file hashes
and declaration before execution. Use the existing research interpreter:

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant400.py \
  --candidate-id R005 --manifest /absolute/FROZEN/candidates.json --plan
/private/tmp/voxshift-formant-env/bin/python comparison/formant400.py \
  --candidate-id R005 --manifest /absolute/FROZEN/candidates.json \
  --output /private/tmp/voxshift-f400-candidates/R005
```

Replace R005 with the assigned ID. Working directory is
`/private/tmp/voxshift-formant-400`. The output must be new. Use a sufficient
command timeout (normally200000ms); an outer tool yield is not a process timeout.
Do not rerun an existing output or silently retry a failed capture. Preserve
failure/log/capture records and report the exact failure path to the coordinator.
The adapter already builds the actual declared plugin through SDK Builder and
performs all154 cases against the three shared archived reference suites using
DSP Lab. No additional reference rendering or separate Python DSP model is needed.

Do not edit the generator, adapter, catalog, framework, SDK or other candidates.
Do not access the new F400 private manifest/audio, inspect protected vendor code,
alter licensing/protection, install plugins, tune parameters, normalize output,
fit per-case delay/gain/phase/polarity, drop cases or alter thresholds. All old
F100/F200/F300 recordings are development; new reserved material is withheld.
Keep audio and vendor binaries local. Only scalar reports/source/docs belong in Git.

After execution independently check154 exact unique rows,96 natural shifted
primary cases, finite metrics/audio evidence, physical controls/readbacks,
matching cross-suite neutral offsets and output binary/source hashes. Report
the summary path/hash, actual candidate binary SHA, primary mixed/dR/dS,
worst shifted component regression and whether any failure/retry occurred.
Negative mixed change is development eligibility only, not fresh qualification
or a sonic-identity verdict. Preserve improvements and regressions alike.

If the coordinator supplies an already completed smoke output for this exact
candidate, independently audit it rather than rendering duplicate evidence,
and clearly record that role. Completing a follow-up/resume does not count as
a new distinct agent.

## Frozen campaign inputs

Verify every path/hash in `development-seal.json` before starting. The exact
manifest is `/private/tmp/voxshift-f400-models-v2/candidates.json`.
Use it for both CLI commands above. The source-exact B088 control already
passed all154 byte replays; no candidate worker should rerender that control.

## Existing schema details

`frozen.selection_score` is descriptive prose; final `summary.selection_score`
is the documented aggregate path, so those strings are intentionally different.
Candidate capture readbacks are dictionaries with a numeric `units` member.
Use the documented schemas when checking them. Keep independent checks bounded
to the required policy/source/audio properties; no extra generic audit framework
or duplicate audio rendering is needed.

Calibration delay is relative to the input impulse position. An absolute output
peak frame (including preroll) is not a delay: subtract the input peak frame
before comparing with `*_peak_frames`/reported-delay values.

Within `OUTPUT/studies/SUITE/CASE/`, candidate files are `candidate.wav`
and `candidate-manifest.json`; reference files are `reference/output.wav` and
`reference/manifest.json`. A plain `CASE/manifest.json` is not the reference
manifest. Use existing `dsp_lab.audio.read_float32_stereo` for audio checks;
optional `soundfile` is not installed and no dependency installation is needed.

Human “diagnostic” inputs use the schema class label `synthetic`; the two valid
`actual_input_class` values are `natural` and `synthetic`.
