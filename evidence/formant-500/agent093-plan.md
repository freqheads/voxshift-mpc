# F500 final native functional preparation, revision2

Status: implemented and tested with doubles; zero093 native plugin builds or
captures, zero reference loads, zero reserved-input access. Exact final IDs,
public source/build/compiler seal and the completed separate runtime freeze are
still required. Initial15-test preparation is preserved in agent093-plan-initial.md
and agent093-report-initial.json. No original090 or frozen comparison/SDK/DSP
source was modified.

The user chose **leave changes staged**. No commit, publication, signing or
consumer-pin attempt is needed. Local experiments may use the explicitly
unpublished packaged YIN extension with its exact base/archive/patch/wheel and
installed dependency inventory. The historical capture environment stays frozen.
An authorized exact pedalboard0.9.26 installation into the separate functional
environment is being handled by094; use its completed immutable replacement
freeze, preserving the prior missing-dependency failure.

## Static audio gate

`reproduction/agent093/native75.py` preserves085's exact75 rows and090's
synthetic fixture bytes,20-cent pitch error,10-cent cross-Formant pitch range,
1-st envelope displacement/range and all confidence limits. There is one new
neutral calibration, so76 ordinary captures/finalist. Broad30–2200Hz shared YIN
receives no expected pitch. Every alternative and full difference curve remains
reported. Ideal+12 envelope width1.07st remains ambiguous under the unchanged1st
limit. No gain/polarity/delay fit, output normalization or target-guided choice.

Public preflight reuses `formant500_capture.compiled_project` to bind complete
plugin.json/src inventory, definitions, SDK argv, compiler, binary and archives.
Every control/readback, binary, runtime, rate/block/frames/program/lifecycle and
latency-compensation/normalization field is checked. Independently reread finite
WAVs, full before/after artifact hashes, complete case retention and failure
tracebacks precede any terminal result. A failure retains the partial DSP Lab
workspace and never retries. Existing output is rejected. Duration4.25s is
measured separately from the clock/source-cursor observations below.

## Finalist-only inherited engineering adapter

`reproduction/agent093/engineering.py` implements six existing gate families.
It creates only finalist rosters, exact historical baseline bindings, source
transformation proof and commands. DSP Lab `run_case` owns process workspaces
and execution; the inherited scripts own their original native recipes.

Only three named source transformations are made in new derived drivers:
ABI reuses historical original/B088 plugin/source records instead of rendering
them; rate/resource roster guards accept the selected finalists alone; neutral
comparison reads the old B088 scalar fingerprints/calibration instead of
recapturing B088. Every original fixture/worker/measurement function outside
these explicit roster/baseline/report methods is AST-identical, as tested.
All original numeric criteria and failure signatures remain. Stereo, reset and
levels entrypoints already accept finalist-only metadata and run unchanged.
The original drivers, plans, helpers and binaries are never edited.

| Family | New actual captures/finalist | Preserved properties |
| --- | ---: | --- |
| Neutral/dry/bypass |37 | Neutral exact bytes; dry/bypass1e-6 bound and fixed2417-sample source reconstruction, wet measured2419/reported2417, blocks/repeats |
| ABI/state/invalid |80 | One functional case,55 invalid controls,23 malformed states and one unknown-ID compatibility case; inherited strict failures remain failures |
| Stereo/routing |50 | Fixed five-Formant ×ten-probe matrix, whole-output1e-6-FS routing/independence criteria and raw silence/startup |
| Transitions/reset |32 | Existing transitions, history, mains/chunk/fresh reset equalities, finite output and readback; boundaries descriptive |
| Rates/blocks/resources |160 | Five rates ×five blocks ×three Formants ×two fresh repeats plus two impulses/rate; finite length, exact repeats/chunking and reported latency consistency; CPU/wall/RSS descriptive |
| Levels/onsets/tails |100 |50 exact repeat pairs with frozen seeded signals/levels/gaps/noise; finite/readback/replay gates; peaks/floors/overs/DC/censoring descriptive |

Baseline identity mismatches or missing files fail explicitly. No successful
prior comparator capture is repeated. Two historical data limits stay visible:

- Old **F400 engineering089** disposed the waveforms for its distinct synthetic
  recipe. Its full scalar/input/output hashes and manifests survive. An identical
  new raw output hash proves exact samples and the original error bound. An
  unequal hash produces `missing_historical_audio_for_unequal_output_bound` with
  `max_abs_error=null`; it cannot establish a waveform tolerance or an observed
  DSP error. The new finalist waveform and both hashes are retained. This is
  separate from NEW F500 disposed control audio and retained historical fidelity
  WAVs. Fixed-source dry/bypass residuals remain directly measurable.
- The original F400092 reset baseline stopped after2/32 acquisitions. B088's
  distinct32-case preflight completed. The adapter retains original's incomplete
  baseline explicitly, without recapture or an inferred pass. Current finalists
  still receive all32 native acquisitions. Historical ABI strict failures are
  preserved even if every new finalist behaves identically.

A prepared engineering plan hashes all source/metadata/runtime dependencies,
its baseline reports, comparator identities and derived drivers. Each family
can be attempted once; its execution record retains exit status/stdout/stderr
and post-run hashes. Exit2 for inherited strict failure is not success.

## Observational builds and mandatory diagnostics

`reproduction/agent093/telemetry.py` reuses the exact reviewed085 reproducer.
It copies each selected own-source project to a fresh directory and adds only
observational hooks/accessors. **All085 injected fixture and scheduled control
calls are removed.** Original DSP statements/expressions survive exactly, as
checked by the source test. Frozen parent sources/binaries remain unchanged.
SDK Builder compiles each fresh observational project, requiring the sealed
compiler command. Source/build/compiler/log/binary hashes are checked before
and after execution. The final transformed C++17 header passed a syntax-only
check with explicit installed SDK headers; no object/library was emitted or
plugin loaded for that check. Actual observational SDK builds remain pending.

Every observational build must first render the75 static inputs once and match
**retained ordinary outputs** sample-for-sample. It does not rerender ordinary
binaries. An absent/changed baseline or first mismatch aborts, retains current
observational audio, and prevents diagnostic claims. The primary audio remains
ordinary. Host-double tests exercise this full75-before-diagnostics path and
its failure retention, without loading a plugin.

After all75 match,49 named diagnostic rows yield47 new captures; the two48k,
block128 static corners reuse those exact retained static rows:

- Pitch isolation, Formant isolation and simultaneous opposite corners use
  body-relative events0/.75/1.5/2.25s. Dirty reset replays the complete automated
  corner history, resets natively, then renders the identical event history.
- 65→1000Hz uses two fixed one-second bodies, Pitch−12→+12 at their exact
  transition, Formant−12 throughout.
- Silence/voice/noise/voice/silence uses085's .5/1/.5/1/.5s durations and three
  required control corners. The newly explicit deterministic stereo noise is
  seed500093, sigma10^(-18/20), without output normalization.
- Five history gaps0/.017/.043/.101/.257s use distinct125/500Hz half-second
  histories and identical250Hz three-second suffix bytes, Formant+6. Fixed10ms
  input fades and cosine-envelope formula compose shared signal primitives.
- Independent125/500Hz channels, swapped, one-sided silence, one-sided noise
  and mirrors cover all three required corners. Noise uses seed500094 at the
  same fixed level. These are synthetic diagnostics, not natural speech.
- The two extreme static corners use blocks1/32/127/128/511; block128 is reused.
  Neutral and both opposite corners are rendered at96kHz with the same explicit
  cosine-envelope/gain formula computed at that rate, without resampling.

Per-channel observations include actual grain return-value energy/counts before
wet coloration/blend, source-bound eligibility, readiness, observed/effective
voicing, holds, blend, mark counts, overlap extrema, unsupported calls, accepted
and zero-extension reads, clock increments, A/S phase/velocity ranges and raw
relation error.085's unused `phase_bad_accepted` and `read_bad_accepted` are
excluded from safety checks. Actual ticks/cursor increments, nonunused bad
counters, ring capacities and exact common-P1 phase equality receive scoped
checks. Valid voiced static nonneutral rows separately require nonzero actual
grain contribution; fallback audio cannot satisfy that property.

Full ordinary audio F0/envelope results remain primary. Automated segments also
receive broad YIN and an independent actual-harmonic envelope search under the
existing20-cent/1-st limits. Stationary-region F0 on changing-input diagnostics
is explicitly descriptive. Raw per-channel H1/H2/H3 history phases, unfitted
wrapped contrasts and(h−1)-pattern residuals are retained, including weak
components. Phase reliability reuses the existing−80dBFS/60dB rule; no numerical
phase/history tolerance is invented. Clock relation errors remain raw pending
adjudication. A global native-functional pass therefore stays false.

Expected-harmonic/off-grid diagnostics compose shared `band_energy_db`:
static frames48000..144000, nperseg96000, noverlap0, power floor1e-30; split
0..Nyquist into half-open bands at expected harmonics±1Hz, sum every returned
STFT time frame, and report line/complement powers plus every raw band value.
Leakage and boundary padding remain explicit; these are descriptive energies,
not an audibility or new quality threshold. No generic metric was copied.

## Commands and exact local runtime

Use the separately packaged interpreter and094's completed runtime freeze.
The ordinary runtime requires full `dependency_files`, wheel hash and
`functional_policy_sha256` equal to agent093/native75.py. For the approved
unpublished experiment use `source_kind=unpublished_patch`,
`source_commit=null`, `published=false`, exact base
`ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634`, frozen `source_archive`,
`source_patch` and `package_report` records. The report must bind the same wheel
and all38 original resources unchanged. Keep that base separate from new patch
identities. Installed wheel origin, noneditable status and complete dependency
inventory are verified; publication is neither asserted nor required locally.

The public seal needs frozen status, one to three distinct exact T005–T084
IDs/binaries, full source/build/definitions/archive entries,
`compiler_attestation`, and exact `comparators.original/B088`. These adapters
never resolve private or vendor paths from a broader seal.

```
PYTHON reproduction/agent093/native75.py --seal SEAL --seal-sha SHA \
  --runtime-record RUNTIME --output NEW_ORDINARY_ROOT
PYTHON reproduction/agent093/engineering.py prepare --seal SEAL --seal-sha SHA \
  --runtime-record RUNTIME --output NEW_ENGINEERING_PLAN_ROOT
PYTHON reproduction/agent093/engineering.py run-family \
  --plan NEW_ENGINEERING_PLAN_ROOT/engineering-plan.json --family FAMILY
PYTHON reproduction/agent093/telemetry.py prepare --seal SEAL --seal-sha SHA \
  --runtime-record RUNTIME --output NEW_OBSERVATIONAL_ROOT
PYTHON reproduction/agent093/telemetry.py build \
  --plan NEW_OBSERVATIONAL_ROOT/telemetry-plan.json
PYTHON reproduction/agent093/telemetry.py run \
  --builds NEW_OBSERVATIONAL_ROOT/telemetry-builds.json \
  --ordinary-root NEW_ORDINARY_ROOT --output NEW_TELEMETRY_RESULTS
```

Paths above are relative to evidence/formant-500; actual invocations use absolute
paths. Each output must be new. All generated source/declarations, public
adapter/runtime identities and prepared observational build artifacts must be
frozen before private fresh access. Do not silently modify this declaration
after results, retry successful cases or adjust an acceptance threshold.

## Verification and residual limits

The29-test complete suite passed; the8 affected telemetry tests passed again
after final compiler/binary attestation additions. It covers full76-capture
ordinary and122-capture telemetry lifecycle doubles, child/truncation/nonfinite
failures, exact events/reset through an ABI double, retained-WAV verification,
post-capture mutation, source/metadata linkage, baseline failures, source
preservation, actual shared YIN/envelope/energy behavior and conservative
ambiguity. Lifecycle measurement mocks are explicit; they are not native DSP
results. Tests write only owned scratch audio and remove it after assertions.

Still unobserved: all exact-finalist native results, actual observational build
success/audio equivalence, listening/hardware behavior and any reference
fidelity qualification. Strict inherited failures, missing historical data,
phase/octave ambiguity and any actual failing static/engineering/telemetry
checks prevent a global pass. No metadata readback or finite output alone is
presented as two-knob independence or TD-PSOLA proof.
