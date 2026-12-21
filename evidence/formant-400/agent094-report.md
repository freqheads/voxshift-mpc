# Agent094 native levels, onsets, gaps and tails

Functional level/tail gate: **PASS** for exact S003, S007 and R067. The unchanged frozen gate ran once: 300/300 finite captures, 150 exact fresh-process repeat pairs and 2,400 checked original-control readbacks. The original/B088 comparator preflight retains 200 captures and 100 exact repeat pairs separately.

The three complete source maps, absolute binary paths and SHA-256 values match the frozen seal before and after the run. Inputs, prepared plan, gate script, adapter, manifests, binaries and sources remained unchanged. Raw byte hashes, frame counts, finite samples, replay counterparts, manifests, explicit controls and every planned output file were independently audited.

| Processor | Native captures | Repeat pairs | Max raw peak | Samples with abs > 1 | Silence startup peak | Silence final 4096 peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 100 | 50 | 0.8534134626 | 0 | 0 | 0 |
| B088 | 100 | 50 | 0.5937064886 | 0 | 0.006154760253 | 1.778360684e-06 |
| S003 | 100 | 50 | 0.5601205826 | 0 | 0.006154760253 | 1.778360684e-06 |
| S007 | 100 | 50 | 0.5601205826 | 0 | 0.006154760253 | 1.778360684e-06 |
| R067 | 100 | 50 | 0.5937064886 | 0 | 0.006154760253 | 1.778360684e-06 |

Peak and clip counts above cover one raw capture per recipe/formant; repetitions are exact. Original silence is exactly zero. B088 and each finalist preserve the raw inherited startup peak and low silence floor, which remain visible in the very low-level whole-run peaks. Full zero-input startup and stimulus windows are retained separately, including same-clock raw peak/RMS values. No recorded audio is subtracted or scaled.

The scalar JSON preserves every case, independent capture hash, onset/reacquisition window, tail observation and numeric-floor censoring. Full 10 ms envelopes and all unchanged audio remain in the local run summaries/capture directories. -60/-90/-120 dBFS tail-floor observations, peaks and clipping counts have no perceptual or release pass threshold.

All five entire silence streams for each finalist are byte-identical to their B088 counterparts. The -120 dBFS tail-floor observation is right-censored in all 45 input cases per finalist; the -60 and -90 dBFS observations are uncensored. The raw inherited silence floor remains visible, without assigning an input-driven or perceptual meaning to it.

Rate: 48,000 Hz. Block: 128. Formants: -12, -3, 0, +3, +12. Seven voiced-level recipes span -90 to -1 dB fixed multipliers. Voiced/noise burst-gap recipes use predeclared explicit seeds; the silence input is exactly zero. All eight controls use the unchanged own-plugin native adapter with normalized readback tolerance 1e-6. There is no normalization, fitting, latency compensation, warmup discard, hidden retry, replacement or exclusion.

Seal SHA-256: `f6745cb2e7023c8d3f8fc9e2a15a121a92b736c67445a70902330445d4b9404f`.
Frozen gate script SHA-256: `d6455c9f8c8f928d5719dd21d97a57e3887ced49a5ee70127465f233cc0df994`.
Final local summary: `/private/tmp/voxshift-f400-agent094/finalists-once/summary.json` (SHA-256 `2588f6a0f36f79c0b6843096d65c17a88347f25998908c9f0617c3e3034078a6`).
Comparator local summary: `/private/tmp/voxshift-f400-agent094/preflight-original-B088/summary.json` (SHA-256 `ee40c4324e3e8742e7d0687f9a93009729d7921dfdf271a24389d21036250f17`).

This is synthetic functional evidence only. It supplies no vendor-fidelity, listening, hardware, release, promotion or deployment verdict. No private F400 input/manifest/audio or vendor binary was accessed by this gate.
