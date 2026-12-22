# F500 native functional and build companion

This guide documents the frozen finalist adapters under
`evidence/formant-500/reproduction/agent093/`. They measure own-native functional
behavior separately from [fresh reference fidelity](FORMANT500_RESULTS.md).
Current strict ABI/state and stereo-independence failures, unresolved YIN
alternatives, envelope confidence failures, historical gaps and raw-retention
deviations keep the full functional verdict false.

The original [development](FORMANT500_API.md), [models](FORMANT500_MODELS.md)
and [capture/validation](FORMANT500_CAPTURE_API.md) contracts remain historical
freeze records. Use this companion for the final functional V3 runtime and
actual retention limits. These commands do not install a plugin.

## Ownership and runtime

DSP Lab owns shared host/subprocess transport, finite audio I/O, workspaces,
signals, hashes/JSON/provenance, metrics, YIN and blind-listening mechanisms.
VoxShift owns its C++ DSP, controls/native ABI, fixture recipes, row ordering,
source instrumentation, historical evidence binding, thresholds and verdicts.
The adapters compose those APIs; they do not supply a separate generic host or
measurement framework.

The original capture/development interpreter is
`/private/tmp/voxshift-formant-env/bin/python`, frozen at DSP Lab
`ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634` with 3,449 dependency records.
It does not contain the new YIN API and was not modified.

Functional V3 uses `/private/tmp/dsp-lab-yin-f500-env-v3/bin/python` and the exact
`/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json`
record (SHA-256 `b05943ba108fc2235f0756a2838634f3987bcc01d8fee6f607715620a53ad331`).
Its 3,448 dependency records bind the noneditable local wheel, installed tree,
source archive/patch, package report and exact dependency payloads. V3 adds
Pillow 13.0.0 to close an inherited helper import; it preserves the prior
DSP Lab/NumPy/SciPy payload bytes. Earlier V1/V2 preparation records remain
historical and must not replace the final V3 binding.

New shared source is staged in `/private/tmp/dsp-lab-yin-f500`. Its provenance is
`source_kind="unpublished_patch"`, `source_commit=null`, `published=false`,
with the exact ca4c8fa5 base plus archive, patch and wheel identities. The 38 old
package modules/resources are byte-identical; `dsp_lab.pitch` is the addition.
The [local YIN API reference](/private/tmp/dsp-lab-yin-f500/docs/api/pitch.md),
[usage](/private/tmp/dsp-lab-yin-f500/docs/USAGE.md) and
[build guide](/private/tmp/dsp-lab-yin-f500/docs/BUILD_INSTALL.md) describe it.
Do not cite the old published base as if it already includes this API.
Nothing has been committed, published or repinned; the user requested staged
changes in both worktrees. Local runtime freeze evidence authorizes these local
experiments without inventing a published source revision.

## Generate and build the actual experimental native engine

From this checkout, use a fresh, absolute destination:

```sh
/private/tmp/voxshift-formant-env/bin/python comparison/formant500_models.py \
  --output /absolute/new-f500-models
```

The manifest declares 80 projects T005–T084 plus separate exact S003/B088
controls. Each generated project, not the default production project, contains
its model-specific TD-PSOLA C++ and `model-provenance.json`. The five macros are
common to the family; choosing another ID selects a different generated source
tree. Generate alone performs no build or audio capture. Existing destinations
are rejected.

The SDK Builder command for a generated project is:

```sh
/private/tmp/voxshift-formant-env/bin/python scripts/build.py \
  /absolute/new-f500-models/T045 \
  --target native --toolchain gcc --native-toolchain system \
  --define F100_EPOCH=0 --define F100_INTERPOLATION=1 \
  --define F100_SUPPORT=0 --define F100_TAPER=2 \
  --define VOXSHIFT_EXPERIMENTAL_FORMANT=2
```

The recorded study uses `scripts/build.py`'s `Builder(parse_args(argv),
project, load_manifest(project)).build_native(binary)` with that same argv.
Its binary is `project/build/native/voxshift.dylib` on this macOS acquisition
machine (`.so` on Linux). A portable build is a new artifact, not automatically
the sealed binary. Preserve its exact source inventory, manifest/generator,
macros, build argv/log, compiler frontend/backend/SDK identities and binary hash.
The [development runner](FORMANT500_API.md) performs this snapshot/build binding
and then the complete 210-case study; its `--plan` inspects without capture.
The actual frozen finalist sources and native binaries are linked by
`finalists-frozen-execution.json`; their built C++ path is not a Python DSP model.

The engine's voiced Transpose/Link-off path separates analysis and synthesis
clocks, uses `P=2^(Pitch/12)` for synthesis spacing and `F=2^(Formant/12)` for
within-grain source resampling, and advances source time at `n-2048` independently
of Pitch. Formant -12/0/+12 maps to 0.5×/1×/2×. Quantize, Robot and Link-on retain
STFT behavior. Acquisition/unvoiced fallback, zero extension, `F>2P` support
holes and high-rate grain guards remain declared limits. Default production
builds and the installed plugin remain unchanged.
The internal source offset does not replace the measured or reported end-to-end
delay; preserve both capture latency fields and the separate neutral calibration.

## Common public preflight and command inputs

For examples below, `FUNCTIONAL_PY` means the exact V3 interpreter above,
`ADAPTERS` means this checkout's `evidence/formant-500/reproduction/agent093`,
`SEAL` means its `evidence/formant-500/finalists-frozen-execution.json`, and
`RUNTIME` means the exact V3 runtime record. From the checkout root, define:

```sh
FUNCTIONAL_PY=/private/tmp/dsp-lab-yin-f500-env-v3/bin/python
ADAPTERS="$PWD/evidence/formant-500/reproduction/agent093"
SEAL="$PWD/evidence/formant-500/finalists-frozen-execution.json"
RUNTIME=/private/tmp/voxshift-f500-functional-freeze-v3/functional-runtime-freeze.json
SEAL_SHA=a9a2f473541627b2ae20ce91abf1acd9a41d72be2fd9fa67c95e86b3b7ddcbe1
```

Pass absolute paths and use new destinations in the examples. Do not reuse the
completed acquisition directories. This seal binds the original acquisition's
absolute artifact paths; relocation requires a new explicit provenance binding.

`native75.preflight(args)` accepts `seal`, `seal_sha`, `runtime_record`, `output`
as `Path`/string parser fields and returns `(seal, runtime, checked_records)`.
It checks only public artifacts before any output directory or native process:
one to three distinct exact T005–T084 binaries, complete generated sources/build
and compiler linkage, packaged runtime and wheel origin, full dependencies,
policy hash and explicit unpublished-source declarations. It neither opens a
private input nor invokes fresh-reference attestation. The final experiment's
independent full-seal attestation and root execution authorization are separate
recorded prerequisites; an adapter's preparation is not that authorization.

`FileExistsError` rejects reused output roots; missing files propagate filesystem
errors; changed hashes, malformed policies/rosters/readbacks and editable or
mismatched runtimes raise `ValueError`. SDK build failures raise `RuntimeError`.
Run each attempt once. Failed/partial rows remain evidence and cannot be treated
as a completed pass or silently replaced.

## Ordinary 75-row native API

```sh
"$FUNCTIONAL_PY" -B "$ADAPTERS/native75.py" --plan
"$FUNCTIONAL_PY" -B "$ADAPTERS/native75.py" \
  --seal "$SEAL" --seal-sha "$SEAL_SHA" \
  --runtime-record "$RUNTIME" --output /absolute/new-ordinary75
```

`--plan` prints the detached plugin policy without requiring other arguments,
files, hosting or builds. Real `execute(args)` runs all 75 cells and a neutral
calibration per finalist. Rows are input F0 125/250/500 Hz × Pitch and Formant
-12/-6/0/+6/+12 semitones, at 48 kHz/block 128. Output 0 dB, Link off, Transpose,
Drive 0%, Mix 100% and Bypass off are explicit. Each call uses a fresh process
and instance, program zero and all controls before mains-on; no warmup is
discarded. Readback tolerances are 1e-4 physical units and 1e-6 normalized.

`profile(f0)` returns finite stereo float32 `(204000, 2)` samples: 250 ms silence,
three seconds of the fixed harmonic-envelope source at -18 dBFS RMS before
10 ms linear edge fades, and a one-second tail. Channels are identical. F0
outside the three declared values raises `ValueError`. Calibration is 48,000
frames with amplitudes `[0.25, -0.125]` at frame 12,000. Both reported latency
and impulse peak delay are retained; audio is not delay-compensated.

`measure_audio(output, f0, pitch, formant)` requires the complete finite
`float32 (204000, 2)` output. It reports full length/peak/RMS/DC, startup/tail
peaks, channel difference and steady-region measurements on frames
48000..144000, channel 0. Duration agreement does not prove source-clock
progression. It calls shared target-free `yin_f0` over 30..2200 Hz with threshold
0.15 and linear RMS floor 1e-6; expected F0 is used only afterwards for the
20-cent selected-estimate gate. Every alternative minimum and complete curve
remain available. Confidence measures periodicity, not octave certainty.

`shape_measure(frequencies, levels_db)` consumes matching finite 1-D increasing
Hz and dBFS arrays. It retains raw/clamped levels and all losses for the frozen
-18..+18 semitone, 0.01-semitone envelope search on 200..8000 Hz harmonics.
The -100 dBFS floor, adjacent-harmonic-difference loss, at least 12 harmonics,
6 dB shape RMS, 0.25 dB² near-optimal margin, one-semitone confidence width and
one-semitone desired-shift limit are unchanged. Malformed arrays raise
`ValueError`; sparse/ambiguous measurements return failed confidence. This is
an explicitly declared descriptor estimate, without fitting output audio or gain.

`aggregate(rows)` requires the exact 75-cell matrix and retains every row.
Cross-Formant pitch spread must be ≤10 cents in all 15 groups; cross-Pitch
envelope spread must be ≤1 semitone in all ten 125/250 Hz groups with confidence.
Unresolved octave alternatives and other properties prevent an all-properties
pass. No missing or ambiguous row is excluded to manufacture a pass.

Ordinary capture retains all inputs, outputs, configs/manifests, scalar reports
and checked-file records locally, with independent finite WAV reread and final
rehash. The caller owns that retained output. On catchable failure, the entire
remaining DSP Lab scratch workspace moves to `failed-audio-workspace`, with
failure/traceback and partial report; any preservation failure is explicit.
Hard process/machine termination cannot guarantee Python cleanup.

## Inherited engineering adapters

```sh
"$FUNCTIONAL_PY" -B "$ADAPTERS/engineering.py" prepare \
  --seal "$SEAL" --seal-sha "$SEAL_SHA" \
  --runtime-record "$RUNTIME" --output /absolute/new-engineering
"$FUNCTIONAL_PY" -B "$ADAPTERS/engineering.py" run-family \
  --plan /absolute/new-engineering/engineering-plan.json --family stereo
```

Families are `neutral`, `abi`, `stereo`, `reset`, `rates`, `levels`.
`prepare(args)` performs public preflight, binds exact historical original/B088
sources/binaries/reports, and writes finalist-only manifests/commands. Only
named roster/baseline/report clauses in three inherited drivers are derived;
fixture/measurement functions and thresholds remain unchanged. It does no
native capture and does not rerender baseline processors. Per finalist the
recipes schedule 37 neutral, 80 ABI, 50 stereo, 32 reset, 160 rate and 100 level
captures. Historical gaps and strict failures remain in the result.

`run_family(plan_path, family)` checks every tracked file, rejects an existing
output or prior family execution record, then delegates to DSP Lab `run_case`.
It records stdout/stderr/return code and rechecks frozen inputs afterwards.
`completed_with_gate_result` means the process produced its gate result;
nonzero strict-gate return codes remain failures. It does not imply a pass.

**Actual retention differs by inherited family.** Stereo retains 150 output
and ten input WAVs; levels retains 300 output and ten input raw F32 files.
Neutral, ABI, reset and rates retain configs, hashes and scalar/equality
observations only: zero raw audio. Their frozen runners cannot supply later
independent waveform remeasurement. See the
[retention deviation](../../evidence/formant-500/agent093-retention-deviation.json).
Missing old neutral waveforms make three unequal-hash bounds unavailable;
unequal hashes do not imply a waveform error magnitude. The old original reset
baseline remains 2/32 complete even though each new finalist's 32 cases pass.

## Observational telemetry API

```sh
"$FUNCTIONAL_PY" -B "$ADAPTERS/telemetry.py" prepare \
  --seal "$SEAL" --seal-sha "$SEAL_SHA" \
  --runtime-record "$RUNTIME" --output /absolute/new-observational
"$FUNCTIONAL_PY" -B "$ADAPTERS/telemetry.py" build \
  --plan /absolute/new-observational/telemetry-plan.json
"$FUNCTIONAL_PY" -B "$ADAPTERS/telemetry.py" run \
  --builds /absolute/new-observational/telemetry-builds.json \
  --ordinary-root /absolute/new-ordinary75 --output /absolute/new-telemetry
```

`prepare(args)` copies exact own finalist source into separate projects and adds
reviewed observational counters/exporters from the frozen agent085 adapter.
It disables injected fixtures/schedules, records parent/instrumented sources,
macros, diagnostics and metric/trace schemas, and does not change the originals.
`build(plan_path)` calls the same SDK Builder with the sealed compiler/macros,
rejects attempted binary destinations and records exact build/source identities.
These are separate observational binaries, not replacements for the finalists.

`execute(builds_path, ordinary_root, output)` first rehashes the completed
ordinary report and entire retained inventory. For each finalist it renders
75 observational static rows and requires sample-byte equality to every
retained ordinary output before accepting diagnostic telemetry. It does not
recapture ordinary audio. A mismatch aborts and remains a failure.

The plan contains 49 named diagnostic rows per model: 47 new captures and two
block-128 corners reused from static output. Frozen recipes cover isolated and
simultaneous automation, dirty reset, slow/fast ring transitions, unvoiced/noise
fallback, two conditioning histories over five gaps, asymmetric stereo/noise,
blocks 1/32/127/128/511 and guarded 96 kHz examples. Frame-indexed control events
split processing at their exact boundary; all other timing/reset policy is
explicit in configs/manifests. Source/input/config/manifest/output and partial
failure artifacts remain local, with final source/runtime/audio rechecks.

`query(library)` returns detached own-source counters, per-channel metrics,
trace fields, actual pre-coloration grain-contribution observations and a
zero-extension fraction. Trace records clock/frame, channel, analysis/synthesis
phase in cycles, frequency values in Hz, local period/hold in frames, flags,
ring occupancy, observation counts and smoothed controls. Static trace stride
is zero; diagnostics use 128 frames. The ABI is internal to these observational
builds. Two unused inherited counters (`phase_bad_accepted`, `read_bad_accepted`)
are explicitly excluded from safety evidence.

`observation_checks(...)` reports exact tick/cursor count, nonunused bad counters,
ring-capacity limits, common-P1 phase equality and actual nonzero grain
contribution for requested voiced nonneutral static rows. Numerical clock-ratio
error and history phase contrasts remain observations without invented
tolerances. One-sided/silent/high-rate fixtures do not require both channels to
contribute grains. `comparisons(...)` retains exact reset/block equality and
unfitted history H1/H2/H3 contrasts; phase adjudication remains unresolved.

`energy_report(audio, expected, rate)` uses shared `band_energy_db` over complete
frames 48000..144000 at 48 kHz, `nperseg=96000`, `noverlap=0`, floor 1e-30, and
all bands split at expected harmonics ±1 Hz through Nyquist. Expected-line and
complement energy are descriptive; leakage, STFT boundary padding and all time
frames remain. There is no off-grid audibility/quality threshold.

Neither counter success nor observational audio equality resolves physical
octave alternatives, all history/phase properties, full source-read safety,
reference fidelity, listening, resource budgets or hardware qualification.
The API deliberately keeps `all_requested_functional_properties_pass=false`.

The [terminal native report](../../evidence/formant-500/agent093-native-functional-results.json)
records all 366 observational captures complete, all 225 static outputs
byte-exact, and per model 75 scoped counter rows and 72 actual nonneutral grain
contributions passing. Dirty reset and eight non-128 block comparisons are
byte-exact; ten history contrasts are reliable without a phase verdict. It also
records approximately 51.9–53.3% unsupported active grain calls and zero minimum
overlap at Pitch -12/Formant +12, with zero guarded zero-extension read fraction.
At 96 kHz, each tested extreme per model records 816,000 source-bound-false
channel ticks and zero actual grain calls despite voiced/ready periods; this
is fallback-only operation. These observations limit support claims even when
finite output and scoped counter gates pass.

## Evidence and verification scope

The source/preparation tests exercise policy, malformed inputs, synthetic YIN
and envelope measurements, host-double subprocess lifecycle, failure retention,
runtime/build/source checks, event/reset handling and observational equality
failure paths. They do not establish native or licensed-reference behavior.
Actual native results are separate public reports linked from
[FORMANT500_RESULTS.md](FORMANT500_RESULTS.md). All new public docs/scalars
remain staged. Vendor binaries, private source identities, audio and blind keys
remain local. Reproduction uses new output directories and a new explicitly
declared campaign; completed acquisition directories must not be replayed.
