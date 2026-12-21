# F500 selected history/phase diagnostic, version 3

`phase_board_v3.py` is a VoxShift-specific policy adapter. The prepared v1/v2
adapters and tests remain preserved without candidate captures. Version 2 adds
the full existing 3449-file frozen dependency inventory, compiler/backend/SDK
and framework checks before capture and after the campaign, plus exact
candidate-development linkage. Version 3 separately enforces the exact
historical declaration and summary selection-score descriptions, whose text
differs legitimately, while requiring equality of all other frozen fields.
This was checked against retained real T045 identity without a render. It reuses frozen
DSP Lab `ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634` archive validation,
float32 audio readers, harmonic projections, waveform metrics, native renderer
transport, provenance and owned audio workspaces, together with the unchanged
`comparison/candidate_host.py` native ABI/control adapter. It neither builds a
candidate nor hosts a reference plugin. Existing licensed F500001 reference
archives and existing synthetic board inputs are read and verified. The new
F500 private reservation is outside its inputs.

The objective is a bounded mechanism comparison within the declared subset,
with zero primary score weight. The score is the equal-weight **mean absolute
wrapped** candidate-versus-reference error of condition-minus-baseline H2/H3
phase contrasts. Five conditions (1111/2765/4983-frame gaps and 125/500 Hz
conditioning), Formant -3/+3, and H2/H3 give exactly 20 mandatory contrasts.
Baseline plus five conditions at both signs require exactly 12 own native
captures per selected candidate. H1..H8 are projected coherently at 250 Hz in
raw frames 144000..240000, channel zero; a phase is reliable only at least
-80 dBFS and within 60 dB of the strongest measured harmonic. Missing,
nonfinite or unreliable members make the whole candidate phase result
unrankable. Raw values remain recorded. RMSE and maximum error are descriptive.
No gain, phase, delay, polarity, alignment or normalization fitting is used.

Every capture uses 48 kHz, blocks of 128, the existing 288000-frame stereo
float32 board, fresh process/instance and SDK double-open lifecycle, program
zero, controls before mains-on, raw timing and no latency compensation.
Pitch 0, Formant +/-3, Drive 0, Mix 100%, Link off, Transpose, Output 0 and
bypass off are explicit and read back. The input includes 12000 silence frames,
240000 active frames and 36000 tail frames. The existing 384-frame endpoint
ramps, change at frame 108000 and 4800-frame history crossfade are preserved.
Existing exact candidate neutral calibration/readback identities are retained;
there is no new calibration render or projection offset.

Commands run with `/private/tmp/voxshift-formant-env/bin/python`:

```text
test_phase_board_v3.py
phase_board_v3.py preflight --output NEW_LOCAL_PREFLIGHT.json
phase_board_v3.py freeze --plan COMPLETED_091_PLAN.json --output NEW_LOCAL_FREEZE.json
phase_board_v3.py render --freeze FROZEN.json --authorization ROOT_AUTHORIZATION.json --output NEW_LOCAL_AUDIO_DIRECTORY --public-output NEW_PUBLIC_DIAGNOSTICS.json
```

Before a capture, the freeze binds the complete 80-outcome selector plan,
deduplicated subset of at most 16, exact binary/build/source/summary/readback,
all existing input/reference identities, calibration, executing adapter/tests,
native host and runtime. Root authorization must identify the exact plan and
freeze SHA-256 values with status `root_authorized_diagnostic_subset`.

New destinations are mandatory. Success and catchable failure both move the
entire DSP Lab workspace, including unknown files, into permanent local case
storage before shared cleanup. There is no success/error repeat, overwrite or
retry. All selected audio remains available locally for audit/listening. Every
successful capture undergoes an independent second file read of raw harmonic
components, waveform metrics, input/reference/output hashes, manifests,
physical control readback and array shapes before phase scoring. Uncatchable
process or machine failure cannot run Python preservation.

The local execution report contains complete retained capture records. Public
evidence contains anonymous scalar results and own-code/binary/runtime
provenance, all 20 phase rows and their descriptive regressions against the
existing B088 board; no audio, reference binary, new private source identity,
listening key or blind map is published. B088 is read from existing evidence,
never rerendered. The mechanistic additional finalist still requires both
development mean components below zero versus B088 and distinction from the
primary and worst-component finalists; agent091/coordinator apply that gate.

The synthetic policy suite exercises all-20 completeness, wrapping, mean
absolute versus RMS semantics, constant processor phase cancellation,
unreliable/missing/nonfinite members, absolute/relative reliability floors,
duplicate/extra cases, incomplete/oversized/duplicate declarations, exact
authorization, no-repeat, retained success and independent reread tampering,
whole-workspace preservation for ordinary and base exceptions, and rejection
of changed or additional frozen runtime dependencies. These are
host doubles, not new native/reference captures or a fidelity verdict.

One v2 synthetic test fixture initially used an unresolved `/var` temporary
directory alias while the actual inventory uses resolved paths. The failed
fixture and log are preserved; resolving the fixture fixed it. The actual
3449-file inventory preflight passed without changing the adapter.
