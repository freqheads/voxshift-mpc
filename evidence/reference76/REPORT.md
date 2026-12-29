# Reference76: Studio Live on/off vocal comparison

All **24 captures completed once**, with no capture protocol failures or retries. The production Studio source and full DSP Lab pin were frozen before execution. This is a reference baseline, not a pulsing repair or a sonic-equivalence pass.

## Live policy observations

- All six shifted Live off/on pairs have **identical complete Float32 PCM**.
- Neutral Live off/on timelines differ as intended on both recordings.
- The reference reported **2,225 samples**; Studio Live off reported **2,048**. Studio Live on reported **0 only at neutral**, and **2,048 for every shifted condition**. These are host metadata, not independently measured monitoring delay.
- Accepted Live and latency policy were checked before the first audio callback and after rendering. This cohort does not exercise the separate rolling renderer.

## Differences retained

The table uses Live off; shifted Live on results are identical. Level difference is VoxShift minus reference over the complete unnormalized raw output. The final column summarizes absolute 50 ms body-level differences after dropping each reported-delay prefix, without fitting gain or timing.

| Vocal ID | Condition | Raw level difference (dB) | Median 50 ms level difference (dB) |
| --- | --- | ---: | ---: |
| splice-04 | neutral | +2.545 | 2.582 |
| splice-04 | pitch_down12 | -3.880 | 4.310 |
| splice-04 | formant_down12 | -1.617 | 2.750 |
| splice-04 | deep_house_output0 | -1.821 | 2.338 |
| splice-06 | neutral | +2.560 | 2.605 |
| splice-06 | pitch_down12 | -3.410 | 4.909 |
| splice-06 | formant_down12 | -3.807 | 4.209 |
| splice-06 | deep_house_output0 | -1.578 | 2.593 |

These differences remain unresolved. Pitch down also has a large shared whole-band spectral score (approximately 82–83 dB); that score includes high-frequency bins and does not establish a wrong fundamental. No gain correction was applied.

High-percentile level differences include quiet windows and the fixed analysis floor. They must not be interpreted as counts of chops or dropouts. The complete 10/50 ms per-channel trajectories, raw waveform statistics and band summaries remain in local scalar metric files. Natural articulation, spectral redistribution, phase and dry/wet mixing can all affect these observations.

The reference endpoint flag is true in six of eight conditions at only about 1.6e-6 FS (approximately −116 dBFS); its final 50 ms peak equals RMS in each tested channel. Both Deep House Output 0 reference endpoints fall below the predeclared 1e-6 threshold, and all VoxShift endpoints do. These retained flags do not establish an audible long decay.

## Scope and provenance

- Two full, already copied local vocals, native 44.1 kHz stereo, block 128 with declared final 68/33-frame callbacks, plus exactly 44,100 tail zeros. No crop, resampling, normalization, extra preroll or warmup exclusion.
- Neutral, Pitch −12, Formant −12 and Deep House sound controls with Output reset to 0. The last condition differs from the factory preset’s −3 dB Output; the reference has no invented trim control.
- Actual system compiler/SDK selection, production arithmetic, source/header and binary identities, physical readbacks, settings and all case manifests were retained.
- No hardware, CPU/deadline, concurrent-project, production-promotion or new listening acceptance claim. Synthetic calibration count is 0.
- Generated capture audio, native library, copied SDK/project and build scratch were removed successfully through the shared workspace. Original recordings, the fresh environment and source/scalar evidence remain local.

- Plan SHA256: `803a00471d2f6f06482cee68c87c75c492783fd354dc46d67ba3d24359ceb94e`.
- Run result SHA256: `92a1b987712687daf0a44142081f5f881142ff138aff871b204378410e0421ad`.
- DSP Lab full pin: `a78841f89c93baeea496ae19b5ce8a5354c995ee`.
- Reference build: `5.5.4.18982`.
- Native binary SHA256: `935923cd1bcc1671767f690a7fae160e033fec212bf8fc3113d23220e94552a8`.

The first source-only plan was superseded before any capture to clarify readback tolerances, compiler provenance and failure-manifest retention. A dependency setup timeout is retained separately; it was not a plugin/audio attempt. See [summary.json](summary.json) and [the maintained study recipe](../../research/reference76/README.md).

## Final cleanup and replay

All four ended plan01/plan02 project and SDK exports were verified against their original inventories and maintained source before removal: 104 files, 2,147,944 bytes. Their absence was independently checked. Plans, manifests, scalar measurements, original recordings, installed reference, dedicated environment and maintained source remain intact.

The old plans retain inventories and paths to those removed exports. They cannot directly replay the removed paths; prepare a fresh reviewed plan from the maintained source and full published dependency pin.

The executed metrics source was archived and hash-verified before removing one extra blank line at EOF. Its numerical body did not change; no new capture or test was needed for that formatting correction.

- Frozen-export cleanup receipt SHA256: `c5174fe497e654a309233ef6375cc3d04bcfdfe1f13866334138ea4b0aa69923`.
- Executed metrics source SHA256: `cca0a2c22122dddcdfd6af6aae31e2e96aa92e4f7ac7dd2c78fe60443cee5919`.
- EOF-formatted metrics source SHA256: `b00c3f9b62de5dcb687b8a6f014273e05ef136350b3c23f5d2e7e4aa7afac3c8`.
