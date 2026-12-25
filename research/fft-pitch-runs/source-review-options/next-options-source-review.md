# Source-only options if full-rate FFT-YIN misses

Try **integer mirror-index strength reduction** first, provided actual production ARM code still computes remainder. If it is already optimized away, the next bounded lead is **fused paired-spectrum recovery/conjugate product**, preserving transactional fallback. Neither has a measured or guaranteed benefit.

Basis: root reports published DSP Lab **000e7576c145216fbe9337f85f4b565112726754** (dev27) and native 60 preflights, 20 quality and 12 pitch gates passing. This memo independently establishes no execution result and assumes no hardware outcome. Keep all geometry, history, cadence, centering, precision, guards, repair budget, resolver and quality policy unchanged.

## Concrete hot loops

At 44.1 kHz the maintained config derives W = 704, lastLag = 679 including interpolation, history = 1383, N = 2048 and cadence = 29 samples: four or five queries per 128-frame callback after readiness. These are source counts, not costs or added audio-delay claims.

| Source | Query work / constraint |
| --- | --- |
| `runtime_fft_yin_curve.hpp:201–212` | Reverse ring gather 1383; prepare two complex real inputs; two compensated 704-square energy sums; zero through 2048. Preserve chronological accumulation and rounded binary64 squares. |
| `:229–249` | Already-paired forward, two-independent-forward fallback, 2048 conjugate products and a full complex inverse. Same N, ratio 2^24, fallback, signs and scaling. |
| `runtime_paired_real_fft.hpp:32–52,116–126` | Validate/pack; recover both spectra for validation, then recover again for publication. Repeated mirror indexing `(n-k)%n`. False preserves original arrays for fallback. |
| `runtime_prepared_fft.hpp:73–89` | Bit reversal, 11 radix2 stages, inverse scaling. Twiddles/reversal are already prepared: no callback sin/cos to eliminate. |
| `runtime_fft_yin_curve.hpp:251–286` | Compensated lag-energy walk, flags, literal repair. Each literal lag costs 704 rounded delta-squares; budget 16,384 permits 23 whole lags, otherwise the query declines. Never reduce checks/repairs to improve timing. |

Normal transform work is 22,528 complex radix2 butterflies/query (packed forward plus inverse); paired decline uses 33,792. Neither that count nor this source review identifies the dominant complete-callback cost. Existing `query.work`/flags can distinguish transforms versus fallback/repair in a future authorized diagnostic capture; current generic telemetry does not expose them.

## Smallest measured-eligible next step

Inside existing `PairedRealFFT::leftBin/rightBin`, replace only `(n-k)%n` with `k == 0 ? 0 : n-k` for their established0<=k<n domain. The addressed bin is identical. Keep complex expressions, call boundaries, validation/publication passes, zero-channel behavior, workspace and production compiler/contraction/denormal policy unchanged. Four source-level mirror expressions occur per index across the two passes: 8,192 at N = 2048. Inlining/CSE may already remove expensive operations; inspect actual production ARM code before committing a new hardware cohort.

Future validation should require paired bins, failure nonmutation, zero channels, ratio boundaries, fallback, raw curves/flags/status and query clocks to match dev27. An additional exact dev27 comparison is suitable for this future integer-only refactor; it does not impose exact candidate-to-original17 equality on the alternate FFT algorithm. Then retain old17 → new-reference bridge, all 60 preflights, 20 unchanged quality and 12 pitch gates and the complete 44.1 kHz/128-frame six-pair callback cohort with every cold row and original stop. A fast kernel cannot admit the plugin.

## Larger candidates and risks

- **Fuse recovery→product:** the curve only needs `conj(recentFFT)*completeFFT`; avoid recovering/storing/reading two complete spectra twice. Use a reusable shared primitive with explicit staging, or an explicitly destructive scratch contract plus reconstruction from the unchanged snapshot before fallback. Writing outputs while validating corrupts fallback on a later failure. Additional workspace can increase cache pressure. Preserve arithmetic grouping, finite/zero behavior, imaginary residual and truthful work counters. This offers broader scope than mirror indexing but needs a separately frozen candidate.
- **Real inverse/half-spectrum:** plausible arithmetic reduction, but forcing Hermitian symmetry or zero imaginary output changes roundoff and the reported imaginary residual; near-zero flags, literal repair demand and pitch decisions can change. Treat as a new numerical path under the same quality gates, not an exact cleanup. Keep precision/provider changes separate.
- **Gather/packing layout:** reversed contiguous spans/alignment/fewer stores could reduce bandwidth. Preserve `age(j)` ordering and compensated updates. Benefit is uncertain beside FFT/repair work; generic span traversal already failed cold qualification in dev26.
- **Distribute work across samples:** newest-sample centering and a window ending at the publication sample prevent completing that query early. Deferring work changes estimate clocks/readiness. Move only proven input-independent work while preserving completion/reset/rejection clocks and accounting for all callbacks. A pipelined/incremental FFT is not a small refactor.

Prepared tables and paired forwards already exist. Shorter history, lower cadence/precision, skipped guards/repairs or decimation change this experiment and are not neutral throughput fixes.

## Retained failures

The public [research review](/private/tmp/voxshift-rolling-startup/docs/THROUGHPUT100_RESEARCH.md) retains Kahan/uncompensated cancellation failures. Keep Neumaier and rounded squares. [Decimation096](/private/tmp/voxshift-rolling-startup/docs/ROLLING100_ANALYSIS_DECIMATION096.md) failed 44.1 kHz filter response (4.933 dB ripple / 31.124 dB stopband) and one 800 Hz downshift output by an octave; it had no CPU timing. Resampling needs a new filter/support/clock/detector-quality study.

Public [startup24](/private/tmp/voxshift-rolling-startup/evidence/rolling-startup/REPORT.md), [magnitude25](/private/tmp/voxshift-rolling-startup/evidence/bounded-magnitude/REPORT.md) and [span26](/private/tmp/voxshift-rolling-startup/evidence/cache-span-runs/REPORT.md) all failed cold admission after passing preflights. In26 a 4.296645 ms cold wall row remained despite zero measured-cohort misses; eight cases were untimed. Do not exclude cold rows, pool windows or infer a scheduling cause from CPU endpoints. Preserve inclusive 2.902494331 ms misses, mean ≤ 2 ms / p99 ≤ 2.4 ms acceptance and the original prospective stop. The prepared FFT also explicitly warns that splitting permutation/butterfly/scaling boundaries can change complex lowering/contraction; retain those boundaries.

Scope: maintained/public source/report reads plus this memo only. No implementation, build, code generation, benchmark, device/network/Git, audio/private manifest or historical070/094/060 access; no maintained edits or throughput/quality/admission claim.

Reviewed shared source SHA256:

- `runtime_fft_yin_curve.hpp`: `a4dd576abb3e0f05aa8259a51853652b939ec38e855a87d649b533a2661a0b45`
- `runtime_paired_real_fft.hpp`: `13a117e5b7719828f826c1f6b54cf68e6c727c2f78c2e83ba04160009f5f78f0`
- `runtime_prepared_fft.hpp`: `4d4972cd5ce374cc274ab95bc16696d8dd2246394240dbd05d44f9b8c0d64d42`
- `runtime_fft_yin.hpp`: `d68268b820b204ea0bb7190a4fdc9fdb86f9b867af3e3340de225a8bf0ec999d`
