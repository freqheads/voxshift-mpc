# Native observer-v2 vocal preparation

The v3 vocal policy adds full native diagnostics and actual copied setup
readback to the existing [partitioned vocal study](ROLLING100_VOCAL_PARTITIONS.md).
It does not change the production plugin, install anything, authorize playback
of recordings on another machine or qualify sound quality.

Use the published current DSP Lab pin and generate an actual native research
library with `comparison/realtime_native.py --observer-version 2 --settings
PROFILE.json --output NEW_BUILD`. The settings object must include every setup
field, including source-origin phase policy, natural envelope selection and
stable-YIN preference. The library, renderer source and compiled dependency
identities must match its build metadata.

The [v3 development policy](../tests/fixtures/rolling100-native-v3-vocal-policy.json)
keeps all original nine Pitch/Formant states, transport, input and signal
criteria. Development includes splice-01 through splice-06 and the two existing
recordings: eight complete clips, 72 cases. Splice-07/08 remain reserved for
prospective validation of new tuning; every clip has prior R4 baseline exposure.
All recordings must already be copied locally. No input is cropped, resampled,
mixed or normalized.

```sh
python comparison/realtime_vocals.py prepare \
  --manifest /absolute/local/clip-manifest.json \
  --build /absolute/NEW_BUILD/build.json \
  --policy tests/fixtures/rolling100-native-v3-vocal-policy.json \
  --partition development --latency-samples 0 \
  --output /absolute/NEW_FREEZE
```

Preparation reads the acquisition manifest's metadata and validates the actual
library's bytes and build metadata. It does not decode or render recordings.
It binds the complete settings object and its canonical JSON SHA256, source
hash, dependency identity, binary, policies, adapters and ordered cohort into
`freeze.json`. It requires an actual observer-v2 build with the declared setup.

The coordinator must subsequently write a separate ready file. Besides
`ready: true`, it requires these exact values from the prepared freeze:
`engine_source_sha256`, `partition`, `cohort_ids`, `profile_sha256` and integer
`native_observer_version: 2`, plus the SHA256 of the complete `freeze.json` as
`freeze_sha256`. A flag with a different profile, cohort, source, observer or
freeze is rejected. Preparing the freeze does not create this flag.

Only after that gate, run:

```sh
python comparison/realtime_vocals.py capture \
  --freeze /absolute/NEW_FREEZE/freeze.json \
  --ready-flag /absolute/COORDINATOR_READY.json \
  --output /absolute/NEW_RUN
```

Capture revalidates all identities before each case, selects the declared
partition before accessing audio paths and starts a fresh native host process
for each state. Complete source audio stays at its native rate and level, with
100 ms preroll and one second of zero tail. Audio is disposable through DSP Lab
unless the explicit local `--retain-audio` option is used. Neither recordings
nor rendered audio may be sent to the MPC, network or Git.

`worker_configuration(..., observer_version=2)` explicitly selects the private
v2 observer at the suspended boundary. The existing worker's generic transport
is unchanged. `candidate_host.observer_from_configuration` rejects invalid
versions before reading its input stream. Omitting the field keeps the original
v1 callback and worker configuration; v1/v2 vocal policies keep their original
schemas and fields.

The full nested observer payload remains in each local report. Existing scalar
host checks inspect its `observation` object; v3 additionally checks the actual
copied settings and the declared new failure counters. Crossing conflicts,
ambiguity flags and `pitchConflictOverrides` remain visible and are not counted
as processing failures merely for being present. Their presence does not prove
the selected pitch is correct. Wrong schema or runtime setup is a structural
host error; ordinary signal/failure-counter flags are retained across the
cohort. Zero output queue, finite output and passing host checks remain distinct
from pitch/formant accuracy, transformed response, listening and hardware
qualification.

Agent065 prepared the development freeze for the source-origin natural-envelope
candidate with stable-YIN conflict preference. Twenty-three protocol tests pass,
including the original seventeen boundaries. Eight actual native synthetic
cases at 44.1/48 kHz pass copied-settings, control, zero-queue and independent
pitch checks; both neutral cases retain exact unfitted SDK-gain output. A final
actual subprocess run matches the in-process native output exactly. These are
synthetic preparation checks: no canonical recording was decoded or captured
by this work, and no coordinator ready flag was issued. See
[preparation evidence](../evidence/rolling100/native-vocal-preparation065.json).
