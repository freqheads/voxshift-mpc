# Explicit rolling builds and research compatibility

VoxShift now has one canonical processor with build-time Studio or guided
rolling selection. Studio remains the ordinary build default. Rolling is an
explicit development option while CPU deadlines, current vocal quality and
listening acceptance remain unqualified. No installed plugin or UI changes
are made by selecting a renderer in source.

## Build options

| Entry point | Studio, the default | Explicit guided rolling |
| --- | --- | --- |
| Main build script | `python BUILD_VOXSHIFT.py --native` | `python BUILD_VOXSHIFT.py --native --renderer rolling` |
| Native SDK builder | Omit the renderer definition, or use `--define VOXSHIFT_STUDIO_RENDERER=1` | `--define VOXSHIFT_STUDIO_RENDERER=0` |
| VST3 CMake configuration | Omit the option, or use `-DVOXSHIFT_STUDIO_RENDERER=ON` | `-DVOXSHIFT_STUDIO_RENDERER=OFF` |

Use the existing [build guide](BUILD.md) for compiler, SDK and pinned DSP Lab
setup. These options select code at build time; they add no parameter, preset,
quality menu or saved-state field. An explicit processor-source override in
CMake continues to identify a research processor separately. The pre-existing
Studio formant research models require Studio; combining them with rolling is
rejected by the build script and header.

This integration checks actual native builds. It does not claim a new VST3
qualification or a deployable rolling MPC build. Do not infer a production
approval from successful compilation or from the renderer's declared delay.

## Canonical selection API

`plugins/VoxShift/src/VoxShiftRenderer.h` owns plugin-specific selection and
composition. Define `VOXSHIFT_STUDIO_RENDERER` as exactly `0` or `1` before
including it. Its absent-definition default is `1`; other values fail compile.

The `voxshift_detail` namespace exposes:

| Name | Meaning |
| --- | --- |
| `SelectedEngine` | `vox::Engine` for Studio; `vox::GuidedStereoRealtimeEngine` for rolling |
| `initialLatencySamples` | Initial declared samples: 2,048 Studio; 0 rolling |
| `declaredTailSamples` | Established Studio declaration; SDK unknown-tail value 0 for rolling |
| `prepareSelectedEngine(engine, sampleRate)` | Quiescent setup using the selected engine and sample rate in Hz |
| `rollingSettings()` | Rolling-only value returning the fixed natural-envelope profile for all three guided components |

The sample-rate argument and synchronization requirements remain those of the
underlying engine. Prepare may allocate its histories; it must run outside
active processing. The selector adds no storage, audio queue, allocation,
callback scheduling or DSP arithmetic. The selected engine owns its existing
state, reset, processing and error contracts. Rolling retains its full
reference and two rendering lanes. Its prepared `latencySamples()` is applied
to standard native latency reporting; the historical 0/2,048-only `VxLt`
policy extension and its notification worker are unavailable for rolling.

The canonical callback, parameter IDs, presets, state handling, Link and meter
control paths retain their implementation. The selector changes the concrete
engine type and preparation/latency declarations. See the source-bound
[validation evidence](../evidence/rolling100/selectable-build086.json) for
the precise tests and limitations.

## Frozen research generation

`comparison.realtime_native.research_wrapper_source(text)` accepts historical
wrapper text unchanged. For the known selected-wrapper revision it returns
the byte-identical historical Studio wrapper template before the generator
substitutes a concrete research engine. Every selector-specific anchor must
occur exactly once and the known engine references must be complete; an
unexpected selector revision raises `ValueError` rather than generating a
mixture of policies.

The helper accepts and returns Python `str`; it performs no file I/O or
native execution. It does not modify its input. `generate()` uses it only on
the freshly copied project wrapper. Existing projects, source freezes,
provenance and results remain untouched. Generated C++ can remain exact while
new parent-wrapper, generator and source-closure provenance hashes honestly
change. Reproducing an old freeze still requires its archived adapter and
dependencies.

The unchanged historical template is bound by SHA-256
`7222ff903a1333705e1768b510ccaa81c4fb032136b2ad279b282d20c1d09d05`.
The five checked configurations cover default and explicit-profile observer
v1/v2 plus explicit guided observer v3. The guided processor remains exact to
the final077 processor SHA-256
`45c580d0c5ad1311a5afe3ffcfb0279279ef84cde6a794afca7c6c07bdd2cc97`.

Run the lightweight compatibility checks without building audio plugins:

```sh
python -m unittest discover -s tests -p test_renderer_selection.py -v
python -m unittest discover -s tests -p test_realtime_native.py -v
python -m unittest discover -s tests -p test_guided_realtime_native.py -v
```

The explicit compiled guided API checks remain documented in
[the guided native guide](ROLLING100_GUIDED_NATIVE077.md). Declared zero
output buffering does not measure pitch acquisition, transformed response,
callback CPU cost or physical audio-device monitoring latency.
