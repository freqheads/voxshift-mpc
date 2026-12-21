# F400 agent090 native ABI, state and invalid-control gate

Declared before any F400 finalist is supplied or executed. This is functional
compatibility and strict invalid-input safety evidence, separate from fidelity,
listening, host/device qualification and deployment. No source is modified.
Only our VoxShift VST2 binaries are opened. No F400 private manifest/audio,
vendor binary inspection or new reference capture is permitted.

The gate accepts a coordinator-supplied JSON manifest with `candidates` and
`comparators` (`original`, `B088`). Each entry has `candidate_id` (candidate
list only), `binary`, `binary_sha256`, and a `build_provenance` path/SHA-256
record. Complete source/binary/build identity is checked before native execution.
Entries may carry `source_sha256`, `source_archive`, `framework_archive`,
`sdk_archive` and `definitions`; those supplied identities must also match.
Comparator-only preflight uses the existing complete known-source F300 builds.
The final run must use a new output directory and the exact frozen finalists.

## Mechanisms and scope

Use the pinned DSP Lab provenance/writer, deterministic `normal_noise` and
`workspace.run_case` process/workspace mechanism. Reuse `candidate_host.py`
types and the existing own-plugin `loaded`, `process`, `chunk`, `restore`
helpers in `mpc-skin/tests/test_concept_ui.py`. Direct ctypes only requests
our native parameter strings/chunks through those existing types. Each case
is a new process and every invalid-control/state case is a fresh instance.
One attempt per case, no retries; child exits, timeouts, exceptions, stdout,
stderr and case reports survive. A missing report is a failure. JSON uses
finite numeric values or explicit null/type/float32-bit records for NaN/Inf.

48,000 Hz, 128-frame blocks; seed89 independent stereo Gaussian noise,
standard deviation0.1, 12,288 frames, and 4,096 zero tail frames. State tests
also use256 zero frames. Audio stays in memory; arrays retain raw hashes and
finite/nonfinite counts. No normalization, fitting, trimming, latency
compensation, warmup removal or startup-baseline subtraction. Neutral/latency,
stereo and resource qualification belong to separate gates.

## Predeclared acceptance

- Native ABI: magic `0x56737450`, UID `0x467A6852`, stereo2-in/2-out,
 11 parameters,7 programs; replacement/chunk flags present. Parameter names,
 order, units and automation flags match the explicit table in the script.
- First8 normalized control readbacks at0,0.12345,0.5,1: absolute error<=1e-6.
 Units/physical ranges follow the existing adapter; raw normalized readbacks
 for Bool/Choice intentionally need not be quantized. Both native preset
 routes visit all7 programs with first8 error<=1e-6.
- Edited program1 state: restore succeeds, all11 normalized readbacks and
 emitted bytes match exactly, program remains1; same result cross-instance.
 State restore resets DSP before the next block: contaminated-instance and
 fresh-instance restored output agree byte exactly. Legacy0.1.0 fixture and
 equivalent version1 chunk restore first8 values within1e-6.
- Strict malformed-state policy: bad magic, incomplete header/records,
 inconsistent counts, missing/truncated extra-state data and unknown version99
 must return0, leave saved state/readbacks unchanged, and keep audio finite.
 Valid unknown parameter IDs must be ignored with accepted unchanged state.
 NaN plain/normalized payloads for each first8 control must be rejected without
 mutation and with finite output. The latter are also reported separately.
- Invalid normalized controls: NaN,+Inf,-Inf,-1,2 on every11 indices
 (55 cases/binary). Strict pass requires finite readbacks before and after
 processing and finite unmodified output/tail. Finite out-of-range and Inf
 probes should clamp to0/1 for first10 controls; Preset follows its existing
 program selection path. Correction to program0 and a subsequent explicit
 state restore are diagnostic recovery stages, never substitutes for the
 original invalid-input result. All stages and propagation are retained.

## Expected inherited outcomes, not waivers

F300 actual-binary evidence predicts ABI/preset/state/finite readbacks pass,
NaN readbacks on indices0..9, and nonfinite audio for NaN Output/Drive/Mix.
SDK source additionally predicts partial state mutation after late truncation,
and acceptance of missing/truncated extra data and version99. These are
predeclared likely strict failures and remain failures even if every finalist
matches both comparators. No correction is made to frozen source/binaries.
The report compares exact invalid-control and malformed-state signatures to
both comparators, identifies added failures, and keeps compatibility pass,
strict malformed-state pass and strict invalid-control pass separate.

## Run

```sh
/private/tmp/voxshift-formant-env/bin/python /private/tmp/voxshift-f400-agent090/audit.py \
 --manifest /absolute/functional-candidates.json --output /absolute/new-output
```

Process completion with code2 means a preserved strict gate failure, not an
invitation to retry. Code1 means a failed case/identity/orchestration error.
Comparator preflight results cannot qualify future finalists. Finalist execution
waits for the coordinator's exact sealed manifest.

Preparation note: API discovery first queried nonexistent `dsp_lab.signals.noise`
and raised AttributeError before any native test. The declared implementation
uses the existing `normal_noise` API; no binary test or capture was retried.
