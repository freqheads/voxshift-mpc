# P100 native candidates and observation API

These are standalone native research plugins with VoxShift's existing eleven
parameters, stereo effect ABI and presets. They are separate from the default
STFT engine. Compilation does not install a plugin or qualify its audio. Shared
transport, provenance, audio readers and measurements come from pinned DSP Lab;
the existing MPC SDK Builder supplies compilation. Candidate-specific clocks,
support, mapping, state and qualification stay in VoxShift.

## Source generators and builds

| Module or frozen recipe | Candidate and purpose |
| --- | --- |
| `comparison/parameter100_native.py` | C006 independent analysis/synthesis/source clocks; fixed global support |
| `comparison/parameter100_support.py` | C007 adaptive neighbor support; see its [API guide](PARAMETER100_SUPPORT_API.md) |
| `comparison/parameter100_pulse.py` | Original C010 localized pulses with `S=T/F`, amplitude `F/P` and literal zero gaps |
| `comparison/parameter100_grain_domain.py` | C010-r2 with the C011 tracker/Robot corrections and an accepted estimate margin of 60–1100 Hz |
| `evidence/parameter-100/agent021_build_energy.py` | C010-r3 changes only pulse amplitude to `sqrt(F/P)` |
| `evidence/parameter-100/agent022_build_uncompensated.py` | C010-r4 changes only pulse amplitude to `1` |
| `evidence/parameter-100/agent060_build_modes_link.py` | C010-r5 adds independently tracked modes and qualified Link to r4 |

The four comparison modules expose `generate_project(output, *, ...) -> dict`
and `build_project(project, report_path=None) -> dict`. Paths accept strings or
`Path`. Generation returns source provenance and writes a complete new SDK
project. C006 building verifies its source, manifest, generator and template;
the derivative helpers add their recorded parent/helper-chain checks. Building
uses SDK Builder, retains compiler output and writes complete source/framework,
compiler-command and binary identities. Functions do not load the plugin or
advance an audio sample. The caller owns output directories, including partial
output after failure. Existing project/build destinations are rejected rather
than replaced. A custom `report_path` is caller-owned and DSP Lab's atomic JSON
writer can replace an existing file there; choose a new report path to preserve
evidence. Missing/changed parent records, source anchors or runtime pins
raise `ValueError` or the underlying filesystem error; compilation failure
raises an error and keeps its log.

`parameter100_native.generate_project(output, *, source_project=DEFAULT_SOURCE,
observer=True)` explicitly chooses its own-source parent and observer export.
Its default is current production source. That means a new run after a production
change is a new derivative, not reproduction of an older frozen C006 binary.
Historical records identify their actual parent. For an original-source parent,
use the pinned `evidence/formant-100/sources/released-parent` snapshot explicitly.

The pulse/support generators instead derive from exact source-attested parent
reports. `parameter100_pulse.generate_project(..., parent_report=...)` verifies
its fixed C006 lineage. The domain generator additionally accepts
`tracker_report=...`, verifies C011, and checks that the current production
header equals that source. They require the retained local parent projects and
records; they do not reconstruct missing evidence from an arbitrary live tree.

For a fresh native source experiment using the current parent:

```sh
python -B comparison/parameter100_native.py \
  --project /private/tmp/voxshift-new-C006/project --build \
  --report /private/tmp/voxshift-new-C006-build.json
```

Use the pinned environment in [DSP_LAB.md](DSP_LAB.md), and choose paths that do
not exist. `--without-observer` omits the private export. The three later numbered
recipes are immutable experiment recipes with fixed parent digests and output
paths, not general-purpose commands to rerun over their retained artifacts.
Their source, templates and complete build records document the exact r3/r4/r5
derivations. To build an independently copied frozen project, copy only its
verified source/manifest into a new directory and use the recorded SDK Builder
arguments. Preserve original artifacts and record the new source/compiler/binary
hashes before planning audio. No installed binary is a source fallback.

## r5 clocks, ratio and latency contract

`P` and `F` are dimensionless pitch/formant frequency ratios. A semitone control
uses `2^(s/12)`; `T` and pulse centers/support are in samples at the prepared
rate. Analysis advances from each channel's accepted tracker frequency.
Synthesis advances from that frequency times its mode's pitch ratio. The source
cursor advances one sample per input sample after delay, independently of `P`.
A birth snapshots its anchor, support `T/F`, ratios and amplitude; later control
changes do not rewrite an existing pulse. Source reading uses Catmull–Rom
interpolation at `a+F*(t-s)`, where `a` is the analysis anchor and `s` is the
synthesis center. Literal gaps in qualified pulse support remain zero.

Transpose uses nominal Pitch; Quantize rounds detected MIDI before adding
Pitch; Robot targets MIDI 60 plus Pitch. Link adds nominal smoothed Pitch to
Formant. Qualified effective `F` is 0.5–2. Effective `F` outside that range, unvoiced
tracking, acquisition or unsupported rates use the explicitly aligned legacy
engine. Combined linked ±24 controls therefore exercise fallback. The estimate
margin 60–1100 Hz is an engineering acceptance range, not a claim that all
physical source frequencies are detected correctly.

Prepared delay is `max(2048,ceil(2048*sample_rate/48000))` samples. It is 2048
at 48 kHz and 4096 at 96 kHz; the entry updates reported latency during prepare.
The dry path and fallback are aligned to this delay. This differs from the
production engine's fixed 2048 samples. Tail length is reported unknown rather
than pretending the fixed grain extent covers the DC filter. Reset clears
trackers, phases/caches, generations, history, pulses, controls and observations.
Buffers are fixed arrays owned by each engine; no audio-callback allocation,
file operation or logging is added. Concurrent processing/reset/query is unsupported.

The r5 analytic bounds cover prepared rates 8–192 kHz, retained history below
32768 samples, and persistent-generation grain capacity below 1024 per channel.
Arbitrarily rapid forced generation toggles remain outside that capacity proof.
These bounds do not replace native all-rate, automation, aliasing, CPU or MPC
qualification. [The results](PARAMETER100_RESULTS.md) distinguish real-grain
evidence from fallback and unresolved pitch families.

The source preserves active clock phases and existing births during qualified
Mode/Link changes. Leaving eligibility selects delayed grain/STFT output without
a crossfade; reacquisition seeds a new generation. Crossing an effective Formant
bound can therefore introduce a transition edge. Static captures do not qualify
seamless switching, event ordering across callback sizes or rapid reseeding.

## Private native observation

`voxshift_p100_observer(AEffect*, void* destination, size_t bytes) -> size_t`
returns the complete required native structure size and copies at most the
supplied capacity. Query only a live suspended instance after processing stops
and before close. The caller owns destination memory. Null destination/zero
capacity queries size. A null effect or null object returns zero; the export
otherwise assumes a valid own-plugin object and does not validate an arbitrary
effect pointer. The Python adapter checks the expected UID/magic before query.
The structure
is a native layout, not a portable saved-state format or public host parameter.

`parameter100_observer.validate_layout(layout)` validates the C006 observer
layout. `parameter100_pulse_observer.validate_layout(layout)` validates ABI 3,
800 bytes, with the complete retained field-offset/size manifest.
`make_observer_callback(build_record, layout_record)` binds checked records and
returns a callback for `candidate_host.render(..., observation_callback=...)`.
It checks the binary/layout, export presence, required size, version and bytes,
then returns detached finite JSON data. Size/layout/version mismatches raise
`ValueError`; missing exports/load errors propagate. It does not own or close
the plugin. `render` stops/suspends before the callback and closes the instance
on callback failure too. The callback must not resume processing.

Counts are per prepared instance since reset. Clock/delay/support/read/anchor
coordinates are samples; rate is Hz; pitch/formant ratios and gains are unitless.
Per-channel `qualifiedSamples`, `fallbackSamples` and `safetyZeroSamples` explain
which path produced output. Grain contributions and finalized grains prove the
pulse path was used; a finite all-fallback output does not. `pulseZeroSamples`
records intended unsupported pulse intervals within a qualified generation.
Stale/future reads, missing epochs, capacity/support/anchor/division failures and
source-time discontinuities stay visible. Empty minimum accumulators retain
`1e30`, maximum accumulators zero; those sentinels are not measured gain/support.

Query-on/off siblings have identical engine sources and differ in export
definition only. Actual audio equality must still be measured before treating
observer evidence as noninterfering. The retained r5 campaign verifies this for
14 static pairs; it does not assert universal platform or automation equality.
