# Agent 090: resource qualification

Result: existing evidence supports bounded development qualification, not an all-rate or real-time acceptance claim. Keep this distinction as a promotion gate.

* Production C011 passed 25 actual legacy SDK16-bit-WAV checks. Neutral/dry checks execute at 44.1/48/96 kHz; neutral uses 32-frame blocks, most renders 128. The static Pitch=5/Formant=-3 vowel comparison is only 44.1 kHz, 32 versus 512 frames, maximum difference zero. This does not qualify automation or every block/rate combination.
* Each production/grain full matrix executes 178 physical outputs at 48 kHz/128 frames (173 sonic, four impulses, silence), not 178 rates or independent combinations. The final ledger's 1255 outputs includes other campaigns and auxiliaries; its count excludes legacy functional exports and cannot extend rate coverage.
* C010-r5 geometry is analytic over continuous 8–192 kHz, accepted estimates 60–1100 Hz, effective F=.5–2. Required history <=14598<32768; causal margin >=443 samples; persistent-generation grains <=660<1024/channel. These are conditional bounds, not observed all-rate operation. Arbitrarily rapid forced eligibility/voicing toggles retain old grains and add seeds: capacity can exceed 1024. This workload remains explicitly unqualified.
* Production latency is fixed 2048 samples; neutral alignment is exercised at all three legacy rates. Grain prepare/report contract is max(2048,ceil(2048*r/48000)); measured grain neutral delay is 2048/channel at 48 kHz. Its 4096@96k and 8192@192k are source-derived prepared/report values, not measured here. Dry/fallback receive matching extra delay. Tail is unknown due to the DC filter.
* Fixed arrays/no added callback allocation do not establish CPU headroom, worst-case toggle load, underrun behavior or hardware acceptance. None is measured here. All-rate execution, block/event ordering and toggle-capacity stress need separate source-frozen qualification before promotion; CPU and MPC/ARM evidence remain separate.

No capture, audio/PCM/private-manifest access, host, build or test was performed. Runtime/base pins were not changed.

SHA256 links (files read, relative to this directory):

* [functional](agent011-production-functional.json): `7beb657786b444c7deccc8a39ab2d1591183f93344cd3c49a1cb918fd89d4504`
* [geometry](agent060-geometry.json): `f14e453014b12f4af61df36c5c7b04acf214e5324ab7b398c6365e3e8527c118`
* [grain measurements](agent061-report.json): `f129a0c33b89002347382dccffb14cb4599ed378248681ec43ba962141316f09`
* [ledger](capture-catalog-final.json): `5a0c44672fd027bac115747639b617a069ad1c0d78279b6e9a76a0d67c7b7ba0`
* [source](agent060-modes-link-template.h): `e161f1b9046295fbd1cb769be3dcafada333b024075f0dfbcfa125ab63e7fb29`
* [production source](../../plugins/VoxShift/src/VoiceEngine.h): `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6`
