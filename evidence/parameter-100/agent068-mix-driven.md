# Agent068: driven-wet Mix audit

Finding 1: keep linear Mix; driven wet balance remains separately unqualified. VoiceEngine.h:301-304,365-367 applies the rational shaper, DC blocker and Drive blend only to wet, before `effect=(dry+(wet-dry)*mix_)*gain_`. Settled Bypass-off output is G[(1-m)d+m W_a(w)]. Drive changes W_a, its spectrum and correlation with dry, leaving Mix coefficients fixed. Wet/dry component RMS ratio is m*RMS(W_a)/((1-m)*RMS(d)); total energy includes their cross term. At Drive25%, the two Drive blends give a small-signal gain about 1.212424 (1.673dB), ignoring DC-blocker frequency response: analytic local slope, not measured loudness or general compensation.

Actual065 is analytic calibration only. Actual066 measured Drive0/Pitch+7: all312 global/channel fits rank2; maximum native coefficient error2.57e-8, reference0.0015712. Own-endpoint fitted residuals about -146..-152dB establish blend consistency, never cross-plugin wet waveform fidelity. Preserve deficient-rank=inconclusive; no driven endpoint rank was measured here. Fixed-neutral wet RMS native-reference spans -0.846..-12.083dB across cases/channels, so correct coefficients cannot establish equal perceived balance.

Fresh178 production descriptors retain six Bypass-off Drive25/Mix60/Pitch+7/Formant-3 rows (H125,BURST,D001..D004): channel level deltas span -4.928972..-0.819087dB. D002 remains included. These combination descriptors lack matched driven Mix0/100 triplets; attributing gaps to Mix or claiming driven-law qualification overstates evidence. Grain178 descriptors also compare shape/level rather than fresh endpoint fits. Preserve raw levels, single neutral timing and linear Mix; no compensating remap is supported.

Verification: hashes below bind current source and public reports; all8 agent066 source/method links match. Baseline and both178 report hashes match final1255 catalog and descriptor report bindings. Agent065 engine hash describes historical source. No audio/private manifest/heldout reads, renders, host, builds, tests or source changes.

SHA-256 bindings:
- `VoiceEngine.h` `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
- `agent065-mix-preparation.json` `b85ee62700b6de081eea9bba36b753d3a5335db7c0d7c822a2af42a9a6060284`
- `agent066-mix-baseline.json` `b68d823c60ff0bfb28ca918d4b2308b88416694930473bc35317c3abc2109e21`
- `production-full-matrix-descriptors.json` `330a4340e3e976e5c7492c2410318df628e5e4f0b7dccc32dc4e36772b7c23cf`
- `grain-full-matrix-descriptors.json` `224e4af9f155f83fbdfad3b95954fed0a9a309258c92fb2939b88c2921d363b1`
- `capture-catalog-final.json` `5a0c44672fd027bac115747639b617a069ad1c0d78279b6e9a76a0d67c7b7ba0`
