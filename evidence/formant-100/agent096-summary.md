# Frozen fresh validation

All three frozen candidates completed 42 cases each: six exact prepared inputs × seven formants at 48 kHz / 128 frames. No fitting, tuning, selection, model edits, new vendor captures or vendor binary inspection occurred. Existing formant_study.run/rerender and DSP Lab performed rendering, archive validation and metrics.

The actual classes are four natural vocal probes and two synthetic probes. Natural and synthetic receive 50% each, with equal probes within each class and equal formants within each probe. All rows explicitly use fresh_validation; historical development/heldout labels have no inferential meaning here. The natural probes come from one commercial library; independent singer diversity is not established.

The declared mixed-dB score is 0.5 × (residual RMS dBFS delta + spectral magnitude RMSE dB delta), each relative to the fresh original baseline. Negative values improve that declared descriptive score.

| Frozen candidate | Raw all | Fixed all | Raw nonzero | Fixed nonzero |
| --- | ---: | ---: | ---: | ---: |
| B088 | -6.819915 | -6.145825 | -4.118245 | -4.264957 |
| B086 | -6.117318 | -5.443227 | -3.298548 | -3.445260 |
| B087 | -6.322331 | -5.648240 | -4.025696 | -4.172408 |

| Frozen candidate | Fixed nonzero mean SNR delta dB | Worst SNR delta dB | Worst spectral RMSE delta dB |
| --- | ---: | ---: | ---: |
| B088 | +3.991494 | -0.631994 | +0.863125 |
| B086 | +3.916880 | -0.767298 | +0.935789 |
| B087 | +3.992905 | -0.636973 | +0.853341 |

All candidates retain individual regressions. These means do not establish sonic identity or listening equivalence. No finalist was selected after examining these validation results.

Each candidate uses its own single measured neutral impulse offset, fixed across all cases: finalist offsets are zero samples; the original baseline offset is −371 samples. Raw results are retained separately. No per-case delay, gain, polarity or level fitting was used.

Full baseline/candidate rows, class means, aggregate means, all/nonzero worst regressions, input identities and frozen root-manifest linkage are in fresh_validation.json. Audio lives only in /private/tmp/voxshift-f100-validation/{B088,B086,B087}.

An initial 1-second launcher timeout occurred before any candidate render. Only run.json and generated inputs/impulse.wav existed; no candidate render configuration/audio, calibration or measured case existed. Those files were preserved in interrupted-before-render-B088; pre-render-interruption.json records the incident. The identical frozen configuration then ran persistently once, with no rendered case repeated.
