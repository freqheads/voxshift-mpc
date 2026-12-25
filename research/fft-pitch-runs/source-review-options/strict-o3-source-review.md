# Strict O3: source and prior-coverage review

**O3 was already measured on the MPC and was not selected.** No documented completed O3 run of the exact later full26/backend2/startup1 composition was found in the reviewed public records. The API supports that isolated candidate, but the earlier negligible ARM result gives no performance basis for repeating it now. Root has deferred a repeat. No driver or build was prepared.

## What was already tested

The maintained [compiler study](/private/tmp/voxshift-rolling-startup/evidence/latency-round2/compiler-o3.json) records shared pin `a9406cb434876ba8ab3d977e418b573e49b562d4`, different source14 hashes and two actual 44.1 kHz/128-frame MPC workloads with six pairs each:

| Earlier workload | Paired median CPU reduction, O3 vs O2 | O2 / O3 wall misses | O2 / O3 wall max |
| --- | ---: | ---: | ---: |
| Harmonic 65 Hz | 0.02745% | 38 / 88 | 3.571551 / 3.563384 ms |
| Harmonic 110 Hz | 0.07215% | 0 / 0 | 2.276225 / 2.080512 ms |

The record says `selected:false`: low65 still failed deadline/headroom. Its 250 paired finite quality cases had zero policy failures and exact full outputs, ten stems and serialized diagnostics under production/off contraction. These are retained report facts, not a fresh audit of its original raw files. Its two-workload timing cohort does not establish today's all20 cold callback contract. Mac speed differences in the same report do not predict MPC improvement.

The public latency [agent ledger](/private/tmp/voxshift-rolling-startup/evidence/latency-round2/agent-ledger.json) identifies the prior coverage review029 and independent timing audit036. Earlier [VST3 validation](/private/tmp/voxshift-rolling-startup/docs/ROLLING100_VST3_COMMON091.md) also used effective desktop O3 with `-fno-fast-math`; that format test is distinct from MPC CPU qualification.

The later full26 [recipe](/private/tmp/voxshift-rolling-startup/research/cache-span-runs/recipes/build_span26.py) never supplies `optimization`; its [actual compiler commands](/private/tmp/voxshift-rolling-startup/evidence/cache-span-runs/commands.json) retain O2 and `-mcpu=cortex_a55`. The proposed exact full26 O3 composition therefore remains unmeasured in these reviewed public records. This is a bounded coverage statement, not a claim about every private historical experiment.

## Source feasibility

`dsp_lab.cpp.run_mpc_build` already has `optimization="O3"` (`cpp.py:73–155`). Its loaded SDK subclass removes prior optimization-level tokens from release `common_flags()` and appends the selected level **after** SDK assembly. Debug mode is deliberately not overridden. A fresh SDK module is loaded for each call.

A future two-role recipe could keep the original reference call untouched (`optimization=None`, SDK release O2), and pass `optimization="O3"` only for the candidate. Do not put O3 in `extra_flags`: the SDK subsequently appends O2. Do not alter the SDK, probe optimization, CPU tuning, contraction flags or denormal scope. Target-specific flags are appended after the optimization adapter, so they must contain only the reviewed dependency flags and cannot silently override O3.

The bound dev27 and archived26 header maps were compared as JSON: all original55 header hashes match; dev27 adds four FFT headers. The prior full26 recipe contains exactly27 definitions, backend2/startup1. Preserve that exact ordered definition map and its frozen source14, or prove the complete current-source backend2 projection matches it. Backend3 must not enter through a changed default. Installed headers and actual compiler dependencies still need fresh verification for any future build.

## What an actual compiler receipt must prove

- Exact compiler executable/version, Zig version, SDK/framework/host/exports hashes, full ordered argv, environment/config inputs, source14 and all shared-header/dependency hashes. Candidate only changes release optimization from O2 to O3; the original17-source COMMON5 reference stays O2. Bind resulting binaries, successful return codes and target identities.
- ARM remains `aarch64-linux-gnu.2.31`, `-mcpu=cortex_a55`, with the same ISA, linker and library options. No A76 tune, native CPU detection, LTO, PGO, alternative libraries or changed SDK include policy enters this experiment.
- No fast/unsafe/finite-only/reassociation/reciprocal/approximate-function flags or hidden later optimization override. The shared API rejects literal `-Ofast`/`-ffast-math` in checked paths; it is not a complete validator of every unsafe individual flag. O3 alone is not fast-math, but its name alone does not certify the assembled recipe.
- Preserve the production contraction policy and existing local compensated-sum `contract(off)` boundaries. Do not equate “strict O3” with adding a blanket global contraction-off flag. Different inlining/vectorization/code layout can still affect numerical context, caches and cold behavior.
- Preserve SDK `ScopedDenormalsOff` around `internalProcess` (`framework/mpc_plugin.h:74–108,584`): AArch64 FZ is set in scope and caller FPCR restored. Keep RNE/masked-trap assumptions. Outside-callback snapshots alone do not observe internal FZ or prove all intermediate FP state.

Any future actual-engine functional fixture must compile its candidate with the actual O3 policy; an O2 standalone routing result does not qualify an O3 library. Retain original17-binary→fresh-O2-reference exact bridge, all60 preflights, unchanged20 unfitted scalar/local/band/quiet-HF/harmonic quality and12 pitch gates, OWN identities, every cold row, six alternating pairs, inclusive deadline, mean/p99 acceptance and original prospective stop. No inherited dev26 exact-candidate gate is required by this review; cross-candidate exactness can be reported separately.

Scope: public maintained reports/recipes and shared/SDK source reads only; no original historical worker roots070/094/060, private manifest/audio, builds, compiler execution, network, device, maintained edits or performance claim. Only this memo was added.

Source SHA256:

- `cpp.py`: `b6198920be05552f22b932e68b1836685548f5fcd81ff3390b90d52339356cf5`
- SDK `scripts/build.py`: `ba835f434a348e5438f9cea57622ce9b928617941dd93ff1fbbff4f98de32389`
- Public `compiler-o3.json`: `3cf78ca9a8082106af87f9f32471720bc548a26614e6c668de075f0811acc5f9`
- Archived26 source binding: `c8271cdbe6a41d115e0b2b3607bf640cbff68756a3860f042009a680359baa71`
