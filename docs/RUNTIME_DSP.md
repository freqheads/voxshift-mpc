# VoxShift and shared runtime DSP

VoxShift composes the header-only [DSP Lab runtime API](https://github.com/freqheads/dsp-lab/blob/e7ed8b6bdfff04e5ea280a23a2f020f4bece1d47/docs/RUNTIME_DSP.md).
This extraction shares processing mechanisms while retaining this plugin's sound-specific design, parameter/state contracts and signal-chain timing.

| Usage | Shared configuration | Local behavior retained |
| --- | --- | --- |
| STFT FFT | `Radix2FFT<2048,float>` fixed-size shared plan | The plan retains the original table/permutation/transform/normalization boundary. Windows, hop cadence and overlap/add stay local. |
| Controls | Float delta smoothing at the existing sample/hop rates | Keep local coefficient design; sample/hop scheduling is part of the sound. |
| Drive | `rationalDrive<float>(x, amount, .12f, 24.f, 2.f)` | Same biased transfer; do not substitute tanh/soft clipping. Input sanitation stays local. |
| DC rejection and dry alignment | `dcBlock` with local 10 Hz pole; `exchangeDelay` with existing ring/cursor | Preserve conditional drive mix and 2048-sample dry delay; all formant profiles remain opt-in as before. |

## Build dependency

Install `requirements-dsp-lab.txt` with the Python used by the build before compiling. The pin selects immutable shared source; no sibling-checkout include fallback or copied shared headers are used. Native binaries embed the code and need no Python/DSP Lab installation on a DAW or MPC. Rebuild after upgrading the pin. Retain the existing floating-point flags and denormal behavior.

For CMake consumers, `DSPLab::runtime` works through the installed Python package or an explicit native `DSPLab_DIR`. SDK build entry points obtain the same include directory from DSP Lab. Direct compiler invocations must add `-I` followed by the directory from `dsp_lab.cpp.get_include()`. Virion Make users may instead set `DSP_LAB_INCLUDE` for a Python-free native header installation.

## Regression objective

The objective is unchanged output from the pre-extraction version on the same platform and compiler recipe. It is not a new match claim against a commercial reference plugin. The frozen source commit, settings and procedural signal recipe are in `tests/runtime_reuse.py` and `tests/runtime_reuse_probe.cpp`.

```sh
python tests/runtime_reuse.py --output build/runtime-reuse.json
```

The adapter calls DSP Lab's generic immutable-source comparison API. It exports only tracked source from the specified locally available Git commit, compiles the same probe against baseline and working headers, compares the unmodified result stream byte for byte, retains hashes/commands/compiler identity and removes temporary audio/binaries. It never normalizes, aligns or fits gain. A mismatch fails the command. Keep the baseline commit available locally (fetch it explicitly when using a shallow checkout).

The declared cohort includes 8/44.1/48/96/192 kHz, automation, reset and tails. VoxShift covers all three original/experimental formant compile profiles; the sample engine has no callback-size argument. Focus additionally checks spectrum-analyzer levels and the archived limiter. This cohort does not establish universal cross-compiler/ARM output equivalence or replace real host/device and listening validation.

## Extending this integration

Prefer the same block with explicit numeric arguments or compile-time policies when a new usage shares its mechanism. Keep distinct filter topologies, transfer laws and sound-specific coefficient design distinct. Document any new selection here and in DSP Lab's runtime API, add relevant behavior checks, and rerun this oracle plus the existing plugin/wrapper tests. Preserve state IDs, reset/warmup, precision/FMA/grouping, update clocks, approximation functions, stereo linking and latency.

## Historical experiment sources

The F100/F200/F300 generators now default to the immutable pre-extraction
source snapshot at `evidence/formant-100/sources/released-parent`. Its
`SOURCE.json` records the full commit and original file hashes. This keeps
existing B086/B088 source/hash anchors reproducible as the live engine evolves;
no historical declaration or acceptance threshold was changed. The snapshot is
archival input, not a second maintained runtime. Explicit `frozen_project`
arguments remain supported, with the same strict anchor checks.

The default probe recipe uses the plugin's contraction setting: explicit off
for FATSTACK/Focus, compiler default for Virion/VoxShift. Use
`--fp-contract off` and `--fp-contract on` to check both modes. Delta smoothing
retains the original single expression so compiler-permitted fusion remains
possible; explicitly fused decay and separately rounded gain/filter kernels
retain their distinct policies.

Recorded local results and scope: [runtime-reuse.json](validation/runtime-reuse.json).

## Compiler context and FFT granularity

GCC whole-engine probes detected a difference after extracting permutation and
butterflies into separate helpers, although the standalone FFT probe matched.
Forcing those helpers inline made the whole-engine probe match but changed the
standalone probe. The final integration uses a shared fixed-size FFT plan whose
combined method retains the original numerical boundary; both probes and all
three formant profiles pass on Linux and macOS. This is a preservation fix,
not a relaxed tolerance. The optional `tests/runtime_reuse_bisect.py` diagnostic
restores one archived block at a time only in temporary test folders; no legacy
DSP implementation is selected in the product.
