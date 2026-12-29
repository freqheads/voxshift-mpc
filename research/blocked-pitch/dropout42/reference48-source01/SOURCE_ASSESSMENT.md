# Reference capture source assessment

The existing shared capture API and an already installed host environment can
support the proposed comparison. **Nothing was loaded or rendered in this
assessment.** The source plan remains subject to root review and binding of its
small calibration recipe before execution.

Installed reference bundles exist as VST3, VST2 and AU, all with plist version
`5.5.4.18982`. Use the existing VST3 path
`/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3`.
Its Info.plist hash matches the retained normally licensed capture metadata.
That establishes metadata continuity, not current license/host readiness. No
plugin binary, licensing mechanism or protection implementation was inspected.

## Existing mechanisms and environment

`comparison/run.py` supplies the current plugin-specific reference parameter
mapping and an existing `reference_worker`. `comparison/formant_study.py`
documents full archive-validation semantics and fixed neutral-impulse offsets.
Its historical isolated-formant settings differ from this proposed joint
pitch/formant comparison and must not be silently reused.

Prefer the maintained shared
[`dsp_lab.capture.capture_effect`](https://github.com/freqheads/dsp-lab/blob/8a2b8359943843c3a99485769f4d340724faedc1/src/dsp_lab/capture.py),
with `sample_rate=44100`, `block=128`, `reset=False`, and the explicit seven
reference controls. Its `apply_controls` already converts host wrappers to
JSON-safe physical readbacks, sets all controls before validating them, and
checks a caller-selected tolerance. No new generic host or I/O wrapper is needed.

An existing noneditable interpreter is available at
`/private/tmp/voxshift-interleave30-published-env/bin/python`, with DSP Lab
`8a2b8359943843c3a99485769f4d340724faedc1` and Pedalboard `0.9.26`.
The native host extension exists. Retained pin-install and six actual VST3
host-method receipts qualify that environment's earlier host integration.
The `capture_effect`, `load_plugin`, `apply_controls` and Float32 reader function
bodies are identical to current a788. This is an explicitly separate tools pin;
no consumer runtime pin or historical environment is changed. Current normal
reference-plugin loading remains a future gate.

The current a788 loading-tools environment has no Pedalboard installed, so it
must not be assumed to host the reference. The guarded read-only metadata audit
also records incomplete historical package directories and leaves them intact.

## Exact comparison conditions

Keep both full original sources, Splice-04 and Splice-06, at 44.1 kHz stereo.
Their original frame counts are 672,000 and 1,282,909; frozen original-byte and
decoded-Float32 hashes remain in the machine plan. Reuse the exact existing
`native47.source_audio` development-original decode path and its warning-count
guard; no audio was opened here.

Both Drive conditions retain Pitch −12, Formant −3, Transpose, Link off, Mix 100,
Bypass off and nominal VoxShift Output −3 dB:

| VoxShift physical Drive | Reference physical Drive | Interpretation |
|---:|---:|---|
| 0% | 0.0 on its 0–10 scale | Clean resynthesis context |
| 15% | 1.5 on its 0–10 scale | Existing coordinate mapping; no matched nonlinear-transfer claim |

The reference exposes **no output-trim parameter**. Existing
`reference_controls` correctly rejects nonzero VoxShift Output. Preserve the
reference's complete raw output at its native output setting. A separate fixed
trim view may multiply it in Float32 by **0.707945704460144**, little-endian
Float32 bits `ee3b353f`. This exact accepted SDK gain is recorded for both sources
and both ranker roles; it is not a fitted gain or a recomputed nominal dB value.
It does not assert identical parameter-startup smoothing. Keep raw and fixed
trim metrics separate.

The reference physical map is `formantlink=False`, `bypass=False`,
`shiftmode='Transpose'`, `pitch_semitones=-12`, `formant_semitones=-3`,
`drive=0` or `1.5`, `mix=100`. Validate accepted physical readbacks with the
existing default `1e-6` numeric tolerance. A refusal is a retained failure, not
permission to substitute defaults or relax tolerance.

## Prospective bounded capture

The [machine plan](PROSPECTIVE_PLAN.json) proposes eight serial fresh-instance
captures: four synthetic calibration conditions (neutral, shifted Drive0,
shifted Drive15, bypass) and the two originals crossed with both Drive settings.
The whole phase is bounded to 240 seconds, each child to 20 seconds, without
retries or implicit extensions. Failures stop new launches and preserve concise
evidence before owned scratch cleanup. This is not CPU timing.

Use the complete original body with no added leading preroll, then one second
of chronological zeros and explicit final framing zeros to a 128-frame boundary.
Freeze prepared-input and Float32-roundtrip hashes first. This preserves the
original onset/history condition while making a tail available. It is a new
declared extended input, so existing no-tail native47 captures cannot establish
complete-output equality for it. A source-preserving SDK rerender must reproduce
its old transport-prefix hash; paired output analysis needs a separately bound
candidate processing this same complete extended input.

`reset=False` requests raw host timing without Pedalboard's end compensation.
Record the actual prepared reported latency after 44.1 kHz/128 processing and
independently measured impulse/onset observations with explicit supports. The
retained unprepared 2,225-sample metadata field is not a prepared-rate result;
the older 2,226-sample 44.1 kHz neutral impulse peak is only historical context.
Do not subtract reported latency automatically.

Always retain the raw offset-zero metrics and complete output summaries. A
separate single fixed offset may use independently measured candidate-neutral
minus reference-neutral impulse delay at this rate, consistently for all cases.
Report overlap and lost edge frames; never fit per case. Feed the complete zero
tail and inspect endpoint energy. If it remains active, label tail censoring
rather than silently trimming, resetting, draining or extending the run. Exact
calibration expressions, onset-detection policy and candidate bindings must be
frozen in the executable recipe during root review.

## Reuse and limits

A metadata-only audit inspected 256 accessible commercial-reference manifests
and configs under repository measurements and the named F100/P100 canonical
roots. It found no exact source/settings reuse proof. The two temporary
canonical roots currently provide no capture metadata. Absence of an original
hash alone cannot exclude a historical padded/transformed input; reuse still
requires complete source, settings/readback, rate/block, reset/compensation,
bundle and output identity validation.

This comparison is a diagnostic/reference-fidelity context, not a bit-exact
objective or a production-default promotion. Drive mappings differ. A reference
does not make tracker choices true F0, short-window RMS changes do not by
themselves establish audible pulsing, and a waveform metric supplies no listening
verdict. No private audio/reference rows, plugin host, network, device, installer
or restart was used in this source assessment. The current private listening
session/key, committed helper worktrees and all historical environments remain
untouched.

Metadata and hashes are retained in
`evidence/blocked-pitch/dropout42/reference48-source01/`.
