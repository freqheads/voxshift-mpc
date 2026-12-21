# F500 finalist functional protocol and prepared static adapter

Status: prepared before any agent090 native candidate capture. No new reserved
F500 input, vendor implementation, reference plugin, installation or promotion
is used. Root will name at most three exact finalists after development
selection. The production and currently executing capture runtime stay frozen.

The objective is actual native functional behavior, separate from reference
fidelity, listening and MPC qualification. The governing criteria remain
[`PROTOCOL.md`](PROTOCOL.md) and the earlier
[`agent085-native-matrix-predeclaration.md`](agent085-native-matrix-predeclaration.md).
No threshold is relaxed here. Every failed, ambiguous, unavailable and unattempted
property stays visible; there is no global functional pass by averaging gates.

## Runtime and ownership

DSP Lab owns signal primitives, full-rate F0 measurement, harmonic measurements,
finite float32 readers, subprocess transport, workspaces, hashing and reports.
VoxShift retains fixture formulas, physical controls, ABI semantics, bounds,
acceptance and interpretation. The prepared adapter is
[`reproduction/agent090/native75.py`](reproduction/agent090/native75.py), outside
the already frozen `comparison`, SDK, framework and source directories.

The historical pin and environment remain unchanged:

```text
ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634
/private/tmp/voxshift-formant-env/bin/python
```

That pin has no target-independent F0 API. A separate DSP Lab checkout at
`/private/tmp/dsp-lab-yin-f500`, branch `codex/broad-yin-f0`, adds
`dsp_lab.pitch.yin_f0`. Its development environment is
`/private/tmp/dsp-lab-yin-f500-env`. A finalized functional run must consume the
built package in a separate noneditable environment and seal its exact source
commit, wheel/hash and executing dependency inventory before any capture.
Publishing/signing/pinning remains with root; no plugin dependency pin changes
as part of this preparation. Unpublished source or an editable install does not
satisfy the adapter's final runtime gate.

The added F0 method searches the whole 30–2200 Hz range at full rate. Every lag
uses the same comparison length, cumulative mean normalization includes all
positive lags, the first descending minimum below 0.15 is selected, and period
interpolation is bounded to ±0.5 sample. RMS floor is 1e-6. It takes no expected
pitch; all below-threshold alternative periods and the complete difference
curves remain in reports. Numerical evaluation subtracts the first selected
sample **only inside the constant-offset-invariant difference calculation** to
avoid cancellation from DC. Raw input RMS and audio remain unchanged. The
shared API documentation records shapes, units, voicing, errors, ownership and
octave-error limits.

## Static 75-row matrix

The 75 rows are **five Pitch values × five Formant values × three input
fundamentals**, all at 48 kHz/block128. They are not three sample rates.

| Property | Frozen policy |
| --- | --- |
| Pitch/Formant | Each −12, −6, 0, +6, +12 semitones |
| Input fundamental | 125, 250, 500 Hz |
| Other controls | Output0 dB, Linkoff, Transpose, Drive0, Mix100%, Bypassoff |
| Input | Exact agent085 envelope/cosine formula; identical stereo; −18 dBFS RMS before fixed 10 ms fades |
| Duration | 250 ms silence + 3 s body + 1 s tail = 204000 frames |
| Analysis | Frames48000..144000, corresponding to body0.75..2.75 s; startup/tail retained |
| Pitch | Broad YIN selected frequency versus `f0*2^(Pitch/12)`, absolute error≤20 cents |
| Formant-to-pitch independence | Complete five-Formant range≤10 cents at each Pitch/input fundamental |
| Envelope | 125/250 Hz inputs only; all actual output harmonic magnitudes200–8000 Hz; −100 dBFS analysis floor |
| Envelope search | −18..+18 semitones in0.01-st steps; adjacent-harmonic dB-difference loss, no fitted gain |
| Confidence | ≥12 harmonics, shape RMS≤6 dB, loss≤minimum+0.25 dB² span≤1 st |
| Desired displacement | Within1 st of Formant; complete five-Pitch displacement range≤1 st |

One fresh neutral impulse per finalist records reported latency and independently
measured L/R peak delays; no compensation is applied. Capture every ordinary
native row once, with all controls explicitly set/read back before mains-on.
Independently reread each saved float32 output and hash its exact input, output
and capture manifest before moving the complete case out of DSP Lab scratch.
Retain every static/calibration audio file locally; do not add audio to Git.
Recheck source, binary, build, runtime, inputs and retained cases after the run.
On an exception, retain the entire partial workspace before cleanup and publish
failure, never a successful partial report. Reused destinations are rejected.

An exact synthetic envelope at +12 st on125 Hz harmonics has the correct minimum
but a1.07-st near-optimal span under the already declared criterion. The prepared
policy test retains this **ambiguous/inconclusive envelope measurement**. It is
not proof of a DSP error and the1-st bound is unchanged.

YIN confidence is periodicity, not octave certainty. A weak fundamental can
produce a strong second-harmonic selected estimate, and that known-fixture
pitch error fails the selected-estimate gate. All alternative minima remain
available. The earlier instruction that an octave-ambiguous estimate fails has
no fully specified alternate-minimum adjudication rule; this adapter explicitly
does not claim that selected-estimate success independently resolves every
alternative. That property must be declared/adjudicated before any all-properties
F0 verdict; it cannot be silently inferred from confidence or corrected toward
the expected target.

## Native telemetry and named diagnostics remain separate

The ordinary native host has no source cursor, clock, anchor, overlap or read
stencil export. Thus static audio success cannot pass those properties. The
agent085 preflight demonstrates meaningful mappings on two extreme models and
state/ring behavior on16 extremes; it is not blanket exact-finalist telemetry.
Its two unused counters remain excluded from accepted-read safety evidence.

Before telemetry-based finalist claims, declare an observational transformation,
bind each instrumented source/build to the exact selected source, and compare
its audio byte-for-byte to the ordinary binary on the static matrix. Keep the
ordinary output as primary audio. Never substitute a Python DSP simulation.

The exact agent085 mandatory families still apply: Pitch-only and Formant-only
steps; simultaneous opposite corners;65→1000 Hz/ring stress; silence/noise/voiced
acquisition; five gap/history durations; independent L/R125/500 Hz and one-sided
silence/noise; reset and blocks1/32/127/128/511; unsupported96 kHz disclosure.
Use their original event timestamps and fixed recipes. Phase/history pass
tolerances must be tied to numerical repeatability and declared before their
first finalist capture; no tolerance has been silently invented here. Missing
telemetry or unbound phase tolerance is reported as blocked, not passed.

The measured support-hole corner `Pitch=-12,Formant=+12` remains mandatory.
Report TD-PSOLA readiness/contribution, window overlap extrema, unsupported
fraction, zero reads, expected-harmonic/off-grid energy and both clock velocities
with actual source bounds. The static adapter currently reports audio F0,
envelope curves and raw full/startup/tail levels; those additional telemetry and
energy properties remain explicit uncovered work. At192 kHz the preflight source
bound disables grains: finite fallback is not full-range TD-PSOLA support.

## Inherited functional gates

Reuse the F400 gate recipes and numeric criteria unchanged, applying only a
declared public-seal/metadata adapter to exact current binaries. Historical
passes are context, not new-finalist evidence. Metadata amendments must precede
captures; preserve failed attempts. No gate may reinterpret inherited failures
as success merely because original/B088 also fail.

| Family | Existing implementation | Unchanged acceptance and retained failures |
| --- | --- | --- |
| Neutral/dry/bypass/latency | `evidence/formant-400/reproduction/agent089/functional_gates.py` | Neutral byte-equal to known-source B088; dry/bypass reconstruction error≤1e-6 at explicit2417-sample delay; neutral measured2419/reported2417; fresh repeats and blocks preserved. Colored neutral/startup is reported, not called transparent. |
| ABI/state/invalid controls | `/private/tmp/voxshift-f400-agent090/audit.py` and its PLAN/metadata amendment | Own VST UID, stereo channels,11 parameters,32 finite readbacks,14 preset routes, exact state roundtrip/legacy/unknown-ID routes. Preserve55 invalid-control and23 malformed-state cases per binary. Prior10 invalid-control/16 malformed-state strict failures remain failures when reproduced. |
| Stereo/routing | `evidence/formant-400/reproduction/agent091/stereo_gates.py` | Whole-output1e-6 FS routing/independence bound with raw silence separate. Prior shifted independent-channel failures and startup remain visible even when swapping/isolation routing passes. |
| Transitions/reset/history | `evidence/formant-400/reproduction/agent092/gate.py` | Complete32 acquisitions per binary; finite/readback and exact fresh/mains/chunk reset equalities. Boundary steps, long-gap release/reacquisition and restore-versus-continuation remain descriptive. Agent088's new combined-knob dirty reset is additional scoped preflight. |
| Rate/block/resources | `/private/tmp/voxshift-f400-agent093/audit.py` plus `native_worker.py` |32/44.1/48/88.2/96 kHz ×blocks1/37/128/512/1024 ×Formants−12/0/+12 ×two repeats, plus two neutral calibrations/rate =160 renders/binary. Finite length, exact repeats/chunking; latency reported/measured separately. CPU/wall/RSS descriptive, no plugin-only or MPC budget claim. |
| Levels/onsets/gaps/tails | `/private/tmp/voxshift-f400-agent094/levels_tails.py` and PREDECLARATION |100 captures/binary,50 exact repeat pairs, exact fixed synthetic level/gap/noise recipes and readbacks. Finite output is bounded gate; startup/tail floors, peaks, overs, DC and censoring remain descriptive with no new audibility threshold. |

## Prepared adapter API and validation

`policy()` is pure JSON; `profile(f0)` returns the full float32 stereo fixture;
`shape_measure(frequencies, levels_db)` returns raw/clamped harmonics, every shift
loss and confidence; `measure_audio(output,f0,pitch,formant)` composes shared
unconstrained YIN/harmonic measurements; `aggregate(rows)` requires every75 cell
and never imputes missing groups. Their docstrings record units and failure
behavior. Four synthetic-only tests cover exact duration/level/channel policy,
known signed envelope displacement and conservative ambiguity, a wrong actual
pitch that is not corrected toward expectation, and missing/malformed data.

```sh
/private/tmp/dsp-lab-yin-f500-env/bin/python \
  evidence/formant-500/reproduction/agent090/native75.py --plan
/private/tmp/dsp-lab-yin-f500-env/bin/python -m unittest discover \
  -s evidence/formant-500/reproduction/agent090 -p test_native75.py -v
```

After root freezes finalists and a separately packaged functional runtime:

```sh
FUNCTIONAL_PYTHON evidence/formant-500/reproduction/agent090/native75.py \
  --seal ABSOLUTE_PUBLIC_FINALIST_SEAL --seal-sha EXACT_SHA256 \
  --runtime-record ABSOLUTE_FROZEN_FUNCTIONAL_RUNTIME_JSON \
  --output ABSOLUTE_NEW_NATIVE75_OUTPUT
```

The runtime JSON contains `dsp_lab` equal to `toolchain()`, full40-character
`source_commit`, the built `wheel:{path,sha256}`, `functional_policy_sha256`
equal to the exact adapter, and complete `dependency_files:[{path,sha256}]`
from the existing `formant300_validation.dependency_paths()` under the separate
functional interpreter. Root must bind wheel bytes to the reviewed source
commit and installed module inventory in that public freeze. The historical
capture environment is never upgraded in place. Existing output raises
`FileExistsError`; bad seal/runtime/source/settings/readbacks raise `ValueError`;
native process failures propagate with preserved diagnostics.

The adapter deliberately returns `all_requested_functional_properties_pass=false`
until uncovered telemetry/ambiguity/diagnostic and inherited gates are accounted
for. Preparing this code performs zero native/plugin captures and supplies no
fidelity, listening, hardware or release acceptance.
