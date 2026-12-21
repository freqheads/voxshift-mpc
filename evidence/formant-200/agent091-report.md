# Exact selected model functional control audit

Objective: 48 kHz native ABI control scheduling, frame accounting, finite output, bit-exact block invariance, and descriptive transition/silence/recovery measurements. No listening/perceptual threshold is defined, and these tests make no reference automation equivalence claim.

All five binary hashes match the frozen functional-candidates manifest before and after testing. Each binary used fresh instances for three static Formant settings (-3, 0, +3), one 31-segment schedule, and fresh silence, each at actual processing blocks 32, 128, 512 and variable 32/128/512. Every instance announced a maximum block of 512. Variable calls clip to segment endpoints; recorded sizes/call-count hashes preserve actual calls. Every control event was applied at its expected processed frame, with pre/post segment physical readbacks validated (absolute tolerance 2e-5).

Each schedule segment is 16,384 frames; total 507,904 frames. All eight physical controls were explicit initially. Formant and Pitch changes cover both signs and return directions; Link, Mode, Drive, Output, Mix and Bypass cover increasing/decreasing or on/off transitions. Input is the prior deterministic synthetic vocal-like stereo diagnostic; silence is frames 425984–475135 (49,152 frames), followed by 32,768 recovery frames. No warmup is discarded and no timing/gain fitting or latency compensation is applied.

| Binary | Static/scheduled bit equality across blocks | Readbacks / frame accounting / finite | Reported latency | Scheduled peak |
|---|---|---|---:|---:|
| C069 | True | True | 2417 | 0.324229538 |
| C057 | True | True | 2417 | 0.324229538 |
| C053 | True | True | 2417 | 0.324229538 |
| B088 | True | True | 2417 | 0.324229538 |
| original | True | True | 2048 | 0.306421667 |

The Formant -3 → 0 event occurs at frame 49,152. The input boundary step is 0.00119497627, the input step at +256 is 0.00100010633, and its later-window maximum is 0.0337893888. The output later-window bounds are [49,408, 53,248); each step is measured against its immediately preceding frame, so the +256 boundary is included.

| Binary | Output event-boundary step | Output +256 step | Later-window max | Max frame |
|---|---:|---:|---:|---:|
| C069 | 0.00148308277 | 0.123010993 | 0.123010993 | 49408 |
| C057 | 0.00223435462 | 0.100668252 | 0.100668252 | 49408 |
| C053 | 0.00181943923 | 0.0960398167 | 0.0960398167 | 49408 |
| B088 | 0.00204801559 | 0.0953567326 | 0.0953567326 | 49408 |
| original | 0.00192351372 | 0.00128182769 | 0.028755581 | 53153 |

The delayed Formant -3 → 0 step is present in all three selected models and B088. It is larger than B088 for C069/C057/C053 in this fixture (about +29.0%, +5.57%, +0.716% respectively). This is a measured transition characteristic, with no asserted perceptual pass/fail threshold. The original binary has a different reported latency and behavior; identical physical controls do not establish automation equivalence.

All other event contexts, input boundary and later-window steps, readbacks and actual frame accounts are preserved in report.json. Formant-direction later-window maxima are listed here:

| Transition | C069 | C057 | C053 | B088 | original |
|---|---:|---:|---:|---:|---:|
| formant 0 to +3 | 0.0368402228 | 0.029406935 | 0.0281457603 | 0.0321973562 | 0.0417644009 |
| formant +3 to -3 | 0.0704931766 | 0.0637014508 | 0.0494550243 | 0.057281293 | 0.0396783762 |
| formant -3 to 0 | 0.123010993 | 0.100668252 | 0.0960398167 | 0.0953567326 | 0.028755581 |
| formant 0 to -3 | 0.0181901678 | 0.0193989798 | 0.0186570324 | 0.0177894235 | 0.0288037099 |
| formant -3 to +3 | 0.0781334862 | 0.0605269819 | 0.037455678 | 0.0607702658 | 0.0400422439 |
| formant +3 to 0 | 0.0244346336 | 0.0254303738 | 0.0254484452 | 0.0250393264 | 0.0381100774 |

| Binary | Fresh-silence peak | Fresh-silence RMS (65,536 frames) | Scheduled silence last 4,096 peak | Scheduled silence last 4,096 RMS | Recovery last 4,096 RMS |
|---|---:|---:|---:|---:|---:|
| C069 | 0.00615476025 | 0.00165797118 | 1.07377118e-05 | 7.78650397e-06 | 0.0789513753 |
| C057 | 0.00615476025 | 0.00165797118 | 1.07377118e-05 | 7.78650397e-06 | 0.0789513753 |
| C053 | 0.00615476025 | 0.00165797118 | 1.07377118e-05 | 7.78650397e-06 | 0.0789513753 |
| B088 | 0.00615476025 | 0.00165797118 | 1.07377118e-05 | 7.78650397e-06 | 0.0789513753 |
| original | 0 | 0 | 0 | 0 | 0.109733319 |

Fresh silence produces a nonzero startup output in the selected models and B088; the original is exactly zero in this capture. Scheduled silence decays to the small nonzero tail reported above for the selected models/B088, while the original reaches exact zero. These values are descriptive, with no silence-tail tolerance asserted. Recovery remains finite and nonzero.

DSP Lab: {'package': 'freqheads-dsp-lab', 'version': '1.2.0.dev0', 'source_commit': 'ca4c8fa5f8d2f7013cf8dde0d0cea7b80fafd634'}. Source revision: `6f6a95aec55118c6c723a499c2202626fcb8fe8f`. Exact manifest, helper, fixture script, input and binary hashes are recorded in report.json. The plugin-owned prior fixture/control functions and native helper are reused; DSP Lab supplies RMS/provenance/report writing. No protected vendor analysis, new private data, source/model edits, tuning or commits were performed.
