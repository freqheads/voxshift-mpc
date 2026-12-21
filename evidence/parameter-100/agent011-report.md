# C010 qualification stopped at the 65 Hz boundary

The authorized continuation stopped after its first pair, index 0 `H65-P-12-F-12`. One new export-off/query pair was retained, with identical PCM. Both channels recorded zero qualified samples, zero grain contributions, zero epochs, and 156,000 fallback samples. The original three pilot pairs and their six WAVs are unchanged. Forty-one declared cases remain unrun; there were no retries.

The named failures were `grain_contributions_and_qualification_present` and `fixed_gain_bound` on both channels. The gain failure comes from unused accumulator sentinels (`minimum=1e30`, `maximum=0`), not an observed excessive pulse gain. All recorded pulse safety counters are zero, but that is vacuous for this unused pulse path. The output's supported 32.499968 Hz primitive family and approximately −11.95 semitone envelope fit describe fallback.

## Concrete tracker cause

The exact built C010 `LegacyEngine.h` was included unchanged in a small Tracker-only executable. It reproduced zero voiced samples for the retained H65 input. At 48 kHz the tracker decimates by four and sets `hi=floor(48000/(4*65))=184`. Its threshold scan checks lags 12–183. The true 65 Hz decimated period is 184.615 samples.

At a steady snapshot ending at frame 40,960, CMND is 0.215121 at lag 183, 0.033721 at lag 184, and 0.013370 at lag 185. The threshold is 0.15: the first crossing is excluded from the search. Snapshot energy is 0.508216, well above the silence floor. Native counters record `unvoicedSamples=156000`, `unsupportedFrequencySamples=0`, and stored analysis frequency 220 Hz, its reset value. The failure is tracker rejection before engine frequency qualification.

## Proposed tracker change, measured separately

Root authorized component-only comparison of the original header with a fresh derivative changing only `hi` to `min(250,ceil(sr/(decimation*65))+1)`. No production source, template, plugin binary, or prior output was changed. Sixty component runs covered 8/44.1/48/96/192 kHz × 65/66/125/1000 Hz harmonic inputs, seeded noise, and silence, each under both versions. The 48 kHz harmonic recipes match retained input PCM where available.

The modified tracker was voiced throughout the fixed steady window for every H65 input; the original was unvoiced throughout. The engine's unchanged strict `[65,1000]` check is a separate problem:

| Rate | Modified H65 steady estimate range (Hz) | Modified tracker voiced | Strict engine-eligible steady samples |
| --- | --- | --- | --- |
| 8 kHz | 64.996475–65.011818 | 100% | 9,744 / 10,000 (97.44%) |
| 44.1 kHz | 64.987381–65.008614 | 100% | 1,024 / 55,125 (1.86%) |
| 48 kHz | 64.989586–65.007454 | 100% | 1,024 / 60,000 (1.71%) |
| 96 kHz | 64.989578–65.007622 | 100% | 2,048 / 120,000 (1.71%) |
| 192 kHz | 64.989571–65.007690 | 100% | 4,096 / 240,000 (1.71%) |

At all five rates, H66 and H125 were voiced and engine-eligible for the entire steady window. H1000 was voiced but entirely engine-ineligible: steady estimates span roughly 1003–1007 Hz. Original and modified full component traces are byte-identical for every non-H65 case. Both versions remained unvoiced for every sample of the tested noise and silence clips. One seeded noise clip per rate does not establish general false-positive performance.

The search change repairs this tracker search defect, while the engine cutoff still needs its own explicit policy and qualification. No native engine using the proposed tracker change was rendered. For a separately authorized limited native campaign, the existing public 125/250/500 Hz fixtures are safer next cases. This supports neither a continuous frequency range nor the nominal 65–1000 Hz endpoints.

## What the preserved H250 pilots demonstrate

Independent primitive-family interpretation uses all retained YIN candidates and fixed harmonic/spectral floors; intended pitch never selects the observed family. Lower YIN alternatives are nonprimitive submultiple grids in all three pilots.

| Case | Supported primitive frequency | Expected-grid envelope shift | Raw peak | Samples ≥1 per channel |
| --- | --- | --- | --- | --- |
| H250 P−12 F0 | 125.000530 Hz | +0.05 st, 0.888 dB fit RMS | 1.256663 | 729 |
| H250 P0 F0 | 250.003312 Hz | 0.00 st, 0.0000021 dB fit RMS | 0.634486 | 0 |
| H250 P0 F+12 | 250.027468 Hz | +11.75 st, 2.241 dB fit RMS | 1.256687 | 746 |

Each pilot records 95,232 qualified and 60,768 fallback samples per 156,000-frame clip. Grain contributions are real, all named engineering invariants pass, and all recorded safety failures are zero. None exercises `pulseZeroSamples>0`; the intended zero-support region remains unqualified. Neutral reconstruction against the fixed 2,048-frame delayed input has maximum error 5.48e−6 and RMS error 2.57e−7, without a gain or delay fit. Shifted peaks exceed unity and remain unmodified.

All 3,478 runtime inventory files passed checks before and after capture and both analysis stages. Storage remained below the 3 GiB cumulative limit with more than 1 GiB free. All output WAVs were independently reread; PCM hashes, finite values, lengths, raw levels, and invariant recomputation match the retained records. No reference, natural, or held-out material was accessed; C006 measurements were not pooled. These are own-source engineering findings, without listening, reference-fidelity, or hardware acceptance.

Compact records: `agent011-report.json`, `agent011-tracker-boundary.json`, and `agent011-tracker-variants.json`. Full curves, component traces, variant headers/binaries, and raw audio stay local under the declared C010 run. Reproduction drivers are `agent011_execute.py`, `agent011_analyze.py`, and `agent011_tracker_variants.py`; their reports bind exact hashes. The continuation driver is once-only and must not be rerun.
