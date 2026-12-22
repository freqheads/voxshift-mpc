# Little AlterBoy comparison harness

The harness loads the installed, normally licensed Little AlterBoy VST3 and the
actual compiled VoxShift VST2 library. It does not compare a Python DSP model.
DSP Lab supplies reusable signal primitives, the loader, float32 I/O and
subprocess transport, hashing, JSON reports, temporary workspaces and waveform
measurements. VoxShift owns the probe recipes, control mappings, experiment
settings, acceptance criteria, and every plugin-specific test.

The library now also supplies the shared browser checker. Run the generated
concept preview through VoxShift's local assertions with:

```sh
.venv/bin/python mpc-skin/scripts/preview_concept.py
.venv/bin/python -m dsp_lab browser-check plugins/VoxShift/build/concept-preview/index.html \
  --checks comparison/check_skin_preview.mjs --output measurements/ui-check-001
```

This requires Node.js 22+ and installed Chrome/Chromium. The suite keeps VoxShift
selectors and expected presets here; launch, DevTools transport, drag/click,
screenshots, timeouts and cleanup come from DSP Lab. Its browser guide and API
reference are bundled with the shared skill. The frozen `focus-v1` fixture policy
is now in `comparison/probe_recipes.py`, preserved byte-for-byte when upgrading
the shared package. DSP Lab owns generic primitives rather than named plugin
profiles. Historical comparison evidence retains its original DSP Lab version.

## Agent skill and shared APIs

Use the maintained [DSP Lab skill](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/SKILL.md)
for both experiments and infrastructure development. It requires every reusable
infrastructure component to live in DSP Lab, with plugin-specific adapters,
fixtures, selectors and comparison objectives here. Its linked guides cover
package builds, installation, API contracts and comparison policy. The local
instruction snapshot is installed at `~/.codex/skills/dsp-lab`; invoke `$dsp-lab`.
Installing that skill does not install the Python package.

The [browser API reference](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/api/browser.md)
documents Python and JavaScript calls, errors, cleanup, provenance and examples.
The current pin is published on [DSP Lab draft PR #11](https://github.com/freqheads/dsp-lab/pull/11).
It is an immutable development commit rather than a tagged release. Older
browser integrations retain their earlier acquisition pins and reports.

Earlier isolated-formant studies pinned an exact development commit for
[archived capture validation](https://github.com/freqheads/dsp-lab/blob/ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634/docs/api/archive.md)
and [blind listening preparation](https://github.com/freqheads/dsp-lab/blob/ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634/docs/LISTENING.md).
Those reusable mechanisms are reviewed in [DSP Lab PR #2](https://github.com/freqheads/dsp-lab/pull/2).
VoxShift keeps the isolated-formant control matrix, case selection and conclusions
in [FORMANT_STUDY.md](FORMANT_STUDY.md). Reference archives retain their original
pin; validation does not rewrite them or imply sonic equivalence.

The current development pin is published commit
[`182cac4bebd4c2fe28714a711bcf00e8f22f0a88`](https://github.com/freqheads/dsp-lab/commit/182cac4bebd4c2fe28714a711bcf00e8f22f0a88).
It includes the target-independent
[`dsp_lab.pitch.yin_f0` API](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/api/pitch.md),
including all alternative periods and explicit octave-ambiguity limits.
The [publication and integration record](PUBLICATION_INTEGRATION.md) explains
the fresh-install verification and the distinction from the unchanged historical
F500 runtime, which used a locally bound unpublished patch before publication.

P100 is an archival experiment cohort pinned to
`63643e8aa908042e96864ad5cbc1815e4a34211c`, with its own recorded Python,
dependency inventory and build/source hashes. Its exact capture and generator
guards require that recorded environment. Installing the current image/browser
pin does not redefine those reports or qualify rerunning P100 under a new
runtime. Keep the frozen P100 environment separate; see
[PARAMETER100_API.md](PARAMETER100_API.md) and the experiment's attestation.

## Shared image-frame reuse

Build-time image factoring comes from
[`dsp_lab.images`](https://github.com/freqheads/dsp-lab/blob/182cac4bebd4c2fe28714a711bcf00e8f22f0a88/docs/api/images.md)
at the current immutable pin. `requirements-build.txt` installs its `images`
extra; `requirements-dsp-lab.txt` includes `analysis,host,images` for development.
Released MPC plugins require no DSP Lab or Python runtime installation.

`factor_opaque_frames(frames, *, max_output_pixels, base=None)` accepts equal-size
opaque 8-bit RGBA Pillow frames and returns owned `FrameLayers`: a detached base,
deduplicated patch images and inclusive frame-range placements. Active patches
source-over the base reconstruct each supplied frame exactly. The API does no
file I/O, resizing, compression or quantization. Callers must close the result
(or use its context manager), and close each separately reconstructed frame.
The explicit positive pixel budget includes the base and unique patch bounding
boxes; it is separate from input/working memory. The shared API guide documents
types, errors, ownership and reconstruction examples.

VoxShift supplies concept extraction, occlusion policy, image naming/cross-control
aliases, native component bindings and acceptance limits. Its static panel,
native continuous pointers/fader, 65-state arcs and 25-state meters reduce PNG
data from 20,544,872 to 1,685,683 bytes, and unique decoded RGBA pixels from
52,678,084 to 5,228,392 bytes. Both retain more than a 10× reduction. The latter
is a computed bitmap sum, not a total MPC RAM measurement. Wider live meter
footprints replace fixed yellow/red/cyan halos, including bevel corners, with
an OFF shell recovered from original neutral gray material. Original lit bevels
and halos appear only with their active cells. This artwork policy, the expanded
footprint metadata and logical hold geometry belong to VoxShift; DSP Lab's
factorer continues to reconstruct the supplied frames exactly.

Drive's geometry and unlit-track repair also belong to VoxShift. Its corrected
source centre/radius are `(1024, 424)` and `88`, with the right crop edge at
`1160`; neutral material comes from Drive's own unpainted sector. All four
knobs protect 21 authored white scale strokes after fitting.
`knob_tick_materials(source, box)` returns an owned native `L` mask and `RGBA`
crop of the globally fitted source. Restoring those pixels into every fitted
body/arc/reference frame before factoring leaves ticks in the static panel,
without another bitmap or PNG setting change. The 49 fader reference frames
remain exact; 130 Pitch/Formant reference frames remain exact outside tick
masks; Drive's and Mix's 65 frames are intentionally corrected. These source-art policies
do not alter the shared factoring API or archived experiment records.
The [Drive crop comparison](../../mpc-skin/previews/drive-ring-correction.png) shows
the correction. All 84 authored tick groups are verified across the 65 actual
cached states, for 5,460 comparisons. That preceding source cohort had 29 passes
and one historical-binary skip across 30 skin tests, including 16 passing
artifact checks, plus nine real-Chrome passes. Those local checks did not prove
firmware visibility or physical touch behavior.

Mix's corrected source centre/radius are `(1319, 423)` and `88`, with crop
`(1181, 279, 1458, 530)` and a native pointer pivot at `(952, 300)`. Its own
unpainted sector supplies the neutral track; source-pointer de-rotation restores
alignment at 100%. Quantize and Robot reuse the complete native Transpose ON face, bevel and glow
while retaining their own fitted caption pixels. Matching illumination alone
left different bevels and did not pass the first device trial.
These source-art policies stay in VoxShift; DSP Lab's exact frame factorer and
immutable dependency pin are unchanged. Current material checks pass 37 local
tests and nine real-Chrome checks, including all 84 ticks across 65 states and
245 byte-identical unaffected cached frames. See
[the artwork record](../../evidence/mix-mode-artwork.json) for scope and provenance.

An actual MPC installation of `6c73689` let the user change knob values, but
rings did not follow and preset arrows did not change the displayed name.
The compatibility candidate uses `Show` for the 643 model-free `Regular` image
layers and keeps conditional visibility in `additionalInvalidatingHandles`.
Arc and preset gates contain complete `Parameter N` handles instead of relying
on the preview's trailing-`/Data` alias rewriting; all 723 conditional handles
avoid that suffix. Five nearly transparent
native-coverage button images (alpha `3`) supply Link, Bypass, shared Mode and
both arrow targets; the alpha-zero `hit.png` remains a noninteractive background
or legacy underlay. `touch_images` records those local target names. Art/layout,
DSP, all 11 parameters and saved state remain, with no PNG compression change.
These firmware-schema and hit-area choices belong to VoxShift, not DSP Lab's
exact frame factorer.

Browser/Pillow previews implement their own state, rendering and hit-testing.
Tests that write values through the native plugin API do not exercise the
MPC's UI event path. Current local compatibility checks and physical acceptance
are separated in [mpc-skin-compatibility.json](../../evidence/mpc-skin-compatibility.json).
The candidate's 31 local skin tests have 30 passes and one historical-binary
skip: 17 artifact checks and 13 passing actual-native concept checks. All 21
final button entries have full-target alpha-3 image coverage. The UI-only
package reuses verified ARM binaries; C++ DSP, clip and state code are unchanged.
After installing and reloading `f78751b`, the user confirmed that knob rings
work on the MPC XL; buttons still did not respond. The next candidate uses an
absolute `Parameter N` handle in every Button's data with no entry-local `Data`
remap (Link 3, Mode 4, Bypass 7, Preset 10). This is a binding compatibility
trial, not a confirmed firmware diagnosis. Ring behavior has user confirmation;
the `59e817c` button trial was installed and reloaded with all 617 file hashes
verified. The user confirmed preset arrows and mode selection, but mode lamps
did not respond and Link appeared unresponsive. Bypass changes the sound,
but its lamp did not update. The current trial uses indexed
choice gates for all five lamps and two opposite-state fixed-choice targets
for each Link/Bypass control. These firmware-specific policies stay in VoxShift;
the `caa119b` UI is installed and reloaded with all 617 file hashes verified.
After this reload, the user confirmed all lights and buttons work on the MPC.
This is device UI acceptance; the local tests remain separate evidence.

The meter's original top horizontal tick is labeled `0` and its bars `dBFS`.
Normal levels use 21 whole cells below native panel row 237; the two cells above
that zero line are reserved for red clipping. `meter_lit_count(step)` maps the
25 level bindings with `(step * 21 + 12) // 24`; peak markers use the same count
and stay in the highest lit normal cell. `meter_scale` records the boundary,
cell counts and four label rectangles baked into the existing panel. This
mapping and artwork policy stay local to VoxShift. The output fader/readout's
0 dB means unity gain, independently of the meter's 0 dBFS clipping boundary.

VoxShift also owns clip reporting: each channel latches actual post-output
`|sample| >= 1` events until the existing 30 Hz publication. Meter value `1`
selects the separate two-cell red overlay through native gate `1000..1000/1001`;
non-clipping values stop at `.999` (about 0.06 dB of display headroom). The next
publication clears red without a new event, and reset clears pending events.
The 25 level states, release and hold remain, with no new parameter, saved-state
field or audio change. Details and current validation are in
[CONCEPT_SKIN.md](CONCEPT_SKIN.md) and
[the MPC compatibility record](../../evidence/mpc-skin-compatibility.json).
Zero alignment changes no C++ threshold, telemetry mapping or timing. The
[knob ring/tick record](../../evidence/knob-ring-ticks.json),
[meter zero-alignment record](../../evidence/meter-zero-alignment.json),
[meter bevel and clip record](../../evidence/meter-bevel-clip.json) and earlier
[image-cache record](../../evidence/ui-image-cache.json) retain their historical
export and hashes.

For UI-only work, `preview_concept.py --reuse-snapshots REPORT
--snapshots-sha256 SHA256` reuses all four retained native contexts. Both options
are required together; report digest, compiled plugin digest and control vectors
are checked before reuse. This path queries metadata but renders no new audio;
its `preview-provenance.json` records that distinction. Omitting the options
performs the normal four-context native capture. See the concept guide for the
complete command and required assembled skin/metadata.

## Setup and run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt -r requirements-dsp-lab.txt
.venv/bin/python BUILD_VOXSHIFT.py
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python comparison/run.py --output measurements/baseline-48000-128
```

DSP Lab is pinned to a published full commit. Audio-host licensing services must
be accessible to the process. On a sandboxed agent, Little AlterBoy may need an
approved process outside the sandbox to contact its normal iLok background
service. No licensing changes or workaround are part of the harness.

The default reference is
`/Library/Audio/Plug-Ins/VST3/Soundtoys/LittleAlterBoy.vst3`.
Override `--reference` or `--candidate` to use another installation/build.
The candidate adapter accepts only VoxShift's expected UID, channel count,
parameter order and readbacks. Every capture runs in a fresh process.

Use a new output directory for every run. Failures preserve diagnostics and
return a nonzero exit code; the harness never replaces an earlier capture.
An HTML listening page, `summary.json`, individual manifests, raw float32 WAVs
and per-case measurements are written under that directory. `measurements/` is
ignored by Git. A listening page can be opened locally in a browser.

## Experiment controls

The default matrix has 14 settings across five probes (70 pairs). Settings cover
neutral, octave up/down, formant ±3, linked -5, Quantize, Robot, Drive 25/50/100,
50% octave doubling, dry and bypass. Output remains 0 dB because Little AlterBoy
does not expose an output-trim parameter. This is a physical-control comparison,
not a claim that the two implementations use the same transfer function.

| VoxShift | Little AlterBoy host control | Mapping |
| --- | --- | --- |
| Pitch | `pitch_semitones` | semitones unchanged |
| Formant | `formant_semitones` | semitones unchanged |
| Drive | `drive` | percent / 10 (25% → 2.5 on its 0–10 scale) |
| Mix | `mix` | percent unchanged |
| Mode | `shiftmode` | Transpose / Quantize / Robot |
| Link | `formantlink` | boolean |
| Bypass | `bypass` | boolean |

All seven reference controls and all eight candidate controls are set explicitly.
Readback is checked after setting the controls. The reference adapter converts
Pedalboard's boolean/enum `WeakTypeWrapper` objects to plain JSON values; this is
why it uses DSP Lab's loader and I/O instead of the pinned `capture-effect`
function, which cannot serialize those readbacks.

The five default probes are:

- `focus-v1-tone_250_-12`, `focus-v1-burst`, `focus-v1-stereo`: VoxShift's locally frozen
  48 kHz recipes in `comparison/probe_recipes.py`, composed from DSP Lab primitives, explicitly polyphase-resampled for runs at another sample rate.
- `voxshift-v1-vowel-glide`: deterministic three-second harmonic vocal-like
  excitation with pitch movement. It is a synthetic diagnostic, not speech.
- `voxshift-v1-silence`: one second of silence to check unintended output.

Both plugins receive the same float32 samples, 250 ms of leading silence, and a
one-second trailing silence. No warmup audio is discarded, and the tail remains
in the measurements. The reference uses a fresh instance with `reset=False` so
Pedalboard leaves timing uncompensated. The candidate follows the SDK's
double-open lifecycle, sets program zero and all controls, then resumes once.

## Timing and interpretation

At each rate/block size a neutral impulse measures each plugin's peak delay.
The harness saves both this delay and each host's reported latency. Reports show
raw metrics and a second comparison using the neutral calibration's single fixed
offset across all settings. Positive offset means VoxShift arrives later.
No per-case cross-correlation, gain, polarity or level fitting is applied.

The fixed offset isolates gross latency, but cannot align every frequency or
model mode-dependent phase differences. For example, at 48 kHz the initial
calibration measured Little AlterBoy at 2,419 samples while it reported 2,417;
VoxShift measured and reported 2,048. A dry/bypassed reference can use a different
internal path, so inspect raw captures too. Neither report establishes universal
sonic equivalence, and no fidelity pass threshold is asserted.

Provenance includes the exact source-file hashes, Git revision, DSP Lab revision,
reference bundle hashes, candidate binary hash, input/output hashes, settings and
readback, rate, block size, reset and timing policy. The integration tests
include comparison of the candidate adapter with the SDK host's output, allowing
only its 16-bit export rounding, and a latency/impulse check on the real plugin.

## Other rates, blocks and vocals

```sh
.venv/bin/python comparison/run.py --output measurements/check-44100-32 \
  --rate 44100 --block 32 --cases neutral,dry,robot --probes voxshift-v1-vowel-glide
.venv/bin/python comparison/run.py --output measurements/check-48000-512 \
  --block 512 --cases neutral,dry,robot --probes voxshift-v1-vowel-glide
.venv/bin/python comparison/run.py --output measurements/my-vocal \
  --input /absolute/path/dry-vocal-48000-float32.wav --probes user-00
```

Additional `--input` arguments become `user-01`, `user-02`, and so on. Inputs must
already be finite stereo float32 WAVs at the selected rate. Prepare excerpts,
channel conversion and resampling explicitly, retaining the original input hash
and conversion settings. The harness does not silently normalize or resample
user recordings. Keep recordings and commercial-plugin binaries out of Git.

The legacy `plugins/VoxShift/scripts/compare_reference.py` remains available for
manual 16-bit exports. It performs fitted alignment/gain and uses different
metrics; its results are not interchangeable with DSP Lab's unfitted metrics.

Use `comparison/summarize.py --help` to export scalar-only evidence and optional
same-rate repeat checks from complete local runs. The initial results and their
scope are described in [the baseline report](COMPARISON_BASELINE.md).

## Shared tool documentation

- [DSP Lab build/install](https://github.com/freqheads/dsp-lab/blob/main/docs/BUILD_INSTALL.md)
- [Generic usage](https://github.com/freqheads/dsp-lab/blob/main/docs/USAGE.md)
- [Developer guide](https://github.com/freqheads/dsp-lab/blob/main/docs/DEVELOPING.md)
- [Agent skill](https://github.com/freqheads/dsp-lab/blob/main/SKILL.md)

Use the pinned `requirements-dsp-lab.txt` with the same interpreter used for
experiments. Shared infrastructure improvements belong in DSP Lab; VoxShift
DSP, named fixture choices, policies and regression tests remain here.

## Repository script paths

Developer commands and helper sources live in `scripts/` (formerly `tools/`).
Use the updated paths in the current build, tests and guides. Historical
experiment reports and frozen source snapshots retain their acquisition-time
paths; reproduce those snapshots at their recorded revision. External SDK
checkouts keep their own directory layout.

Skin generators, preview support, editable artwork and bundled fonts are grouped
under [`mpc-skin/`](../../mpc-skin/README.md). SDK-required project inputs and
generated package skin folders retain their native layout.

Run the skin-specific Python checks with
`python -m unittest discover -s mpc-skin/tests -v` alongside the main test suite.

## Reusable runtime DSP

See [runtime integration](RUNTIME_DSP.md) for shared blocks, per-plugin settings, build dependencies and the exact-output regression command. Prefer parameterized shared mechanisms before adding local copies. Sound-specific design and acceptance remain in this plugin.

## CPU efficiency measurements

The [CPU campaign guide](CPU_EFFICIENCY20.md) documents the actual VST2 callback
adapter, raw process-CPU/wall units, balanced AB/BA scheduling, source and binary
identities, exact-output gates and target limits. Generic clocks/statistics and
the fixed-plan FFT optimization live in DSP Lab at the current immutable pin;
VoxShift owns its controls, fixtures and MPC affinity/workload policy.
