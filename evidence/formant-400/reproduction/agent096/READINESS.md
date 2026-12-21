# F400 agent 096 independent validation checkpoint

Status: preparation only. No F400 private manifest, prepared audio, source
identities, reserved output, execution manifest or capture report has been
opened. No plugin hosting, source editing, installation, merge or validation
attempt has occurred.

Read-only preparation covers F400 public protocols/metadata/API, unchanged F300
wrapper/F200 core and their relevant public capture/metric dependency source.
The wrapper/core have no local tracked changes. The standalone audit script is
outside the worktree and is not a replacement for either validator.

## Required root release signal

Do not execute the validator or auditor until root explicitly confirms BOTH:

1. The full at-most-three-finalist source/binary/build/compiler/SDK/runtime,
   comparator/reference/protocol and private-manifest-identity freeze is sealed.
2. The SAME agent 095 completed the original/B088 campaign successfully, with
   one fresh reference campaign and a new accepted F400 execution manifest.

Record the root signal and supplied seal/execution/capture-report paths. There
is no automatic permission based on elapsed time or the existence of a file.

## One final validation attempt

Use `/private/tmp/voxshift-formant-env/bin/python`, working directory
`/private/tmp/voxshift-formant-400`, and the unchanged entry point
`comparison/formant300_validation.py`. Supply the authorized F400 execution
JSON and new output/report destinations under this agent's scratch directory.
Run once with process `timeout_ms: 900000`; use outer functions yield 1000 ms
and subsequent waits as needed. Preserve complete stdout/stderr, tool exit
status, partial trees, core/final reports and failure records. Never tune,
reselect, replace a finalist, retry, discard cases or weaken criteria.

The exact command shape is:

```
/private/tmp/voxshift-formant-env/bin/python comparison/formant300_validation.py \
  --manifest AUTHORIZED_EXECUTION_JSON \
  --output-root /private/tmp/voxshift-f400-agent096/finalist-validation \
  --report /private/tmp/voxshift-f400-agent096/finalist-report.json
```

## Read-only output audit after that attempt

Run `verify_f400.py` only after the same release signal and the one validator
attempt. Use `--manifest`, `--capture-report`, `--report` and a fresh `--out`.
If the attempt fails or is partial, preserve it and report the block rather
than running it again. A failed audit is likewise retained and investigated
without another render or a criteria change.

The audit independently checks:

- Exactly eight ordered inputs, six natural and two diagnostic, seven physical
  formants, 56 finite cases per processor, and all absolute components.
- The exact common fresh-reference bytes for original, B088 and each finalist;
  sealed source/binary/build/runtime/protocol identities and before/after hashes.
- Prepared input equality with explicit zero preroll/tail, float32 stereo
  48 kHz audio, native/reference file hashes, shapes, physical controls/readbacks,
  fixed reported latency and single neutral-impulse calibration per processor.
- Recomputed raw/fixed-offset absolute measurements using unchanged sealed DSP
  Lab metrics; no fitted gain, polarity, normalization or per-case delay.
- Every report row against archived comparison JSON, every component delta
  against both comparators, all means/medians/worst/counts/direction/input groups,
  and exact wrapper/core consistency and core/wrapper hashes.
- Independent strict negative primary means for BOTH metrics against BOTH
  comparators on exactly 36 natural shifted cases, with EACH natural shifted
  component regression at most +1 dB against EACH comparator. Diagnostics and
  neutral cases have no primary weight. Missing/nonfinite/error cases block.
- Predeclared qualifying ranking and comparator-specific descriptive ordering,
  preserving all failures. No listener, sonic-identity or hardware conclusion.

Preparation verification is syntax compilation plus a scalar-only fixture test
of strict means and the inclusive +1 dB case guard. It accesses no F400 data.
