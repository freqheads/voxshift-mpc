# Agent092: native control continuity audit

Actual compiled candidate functional testing only, at 48,000 Hz. No reference automation equivalence, identity, promotion, or performance claim. No source/binary changes or new vendor captures. Existing plugin-specific native ABI adapter plus `loaded`/`process` in `mpc-skin/tests/test_concept_ui.py` used. The designated default was exercised only through that native ABI.

## Tested matrix

Five binaries: B082-v2, B084, B086, B088, designated original/default. Each: 65,536-frame deterministic stereo voiced signal at formant 0 and +3, with fixed processing blocks 32/128/512 and varying 32→128→512 repeated inside one uninterrupted instance. Static instances always announced host block512 to isolate processing partition size. Independent fresh instances provide fixed128 comparison; this is continuous same-instance variable processing, not state-reset equivalence. No state reset midstream.

Each binary also processed one 294,912-frame same-instance schedule per block32/128/512; host block configuration follows existing helper (minimum128). All events exact multiples of16,384 samples: initial defaults; formant+3; formant−3; formant0; pitch+4; pitch0; Link1/formant+3; mode1; mode2; Link0/mode0/formant0; silence; voiced recovery; Mix0; Mix50; Mix100; bypass1; bypass0; settle. Output/Pitch/Formant/Link/Mode/Drive/Mix/Bypass read back at every event. Drive0 and output0 throughout. Link tested with pitch0; no claim for nonzero-pitch linkage. Deterministic voiced input includes137Hz modulated harmonic series through harmonic18, slow amplitude variation, stereo scaling plus211Hz right component. Silence occupies frames163840–180223; abrupt silence/recovery input steps are explicitly logged.

## Findings

All outputs finite. Every requested control readback matched within2e-5 native units. All static and scheduled output comparisons against block128 were bit-exact (maximum difference0). The varying-block continuous stream also matched fixed128 exactly. Scheduled event records, input/output steps, windows, silence tail and recovery are in results.json.

| Binary | Reported latency | Peak | Max adjacent step | Silence last4096 RMS | Recovery last4096 RMS |
|---|---:|---:|---:|---:|---:|
| B082-v2 | 2417 | 0.248938 | 0.060724 | 0.000438785 | 0.080374 |
| B084 | 2417 | 0.253642 | 0.102435 | 0.000493093 | 0.080374 |
| B086 | 2417 | 0.248938 | 0.060724 | 0.000438785 | 0.080374 |
| B088 | 2417 | 0.253642 | 0.095357 | 0.000493093 | 0.080374 |
| default | 2048 | 0.261273 | 0.123835 | 0.000000000 | 0.112164 |

B candidates report2417 samples (50.354ms), default2048 (42.667ms): +369 samples/+7.688ms. No latency compensation was applied. Reported latency is metadata, not a measured impulse delay.

At formant−3→0 at frame49152, B084/B088 show maximum adjacent steps0.102435/0.095357 at frame49408 (+256 frames); same-frame input step0.001000. Their immediate event-boundary steps are only0.002239/0.002048, demonstrating why immediate-boundary-only checks miss the larger event-adjacent change. B082-v2/B086 maxima in that window are0.020570 at frame53175; default0.028756 at53153. This is a numeric continuity observation on one deterministic signal, not a listening result or a universal click threshold.

Silence starts with an input step0.123835 and recovery input step0.097068. Those contextual discontinuities must not be attributed automatically to parameter transitions. B outputs retain residual last4096-frame silence RMS~0.000439–0.000493 after this bounded0.341s silence; default is exactly0 there. All recover to nonzero finite voiced output. This audit does not assert identical neutral/default audio, tail behavior, or bypass delay; the default/native behavior is recorded independently.

## Provenance

- B082-v2: `f6692171621bd934221478e20761916c5901d460cd1a56ff3c2eed9993e5d146` — `/private/tmp/voxshift-f100-candidates/B082-v2/project/build/native/voxshift.dylib`
- B084: `22e7b58f9b7afac487e054910e48d43e2b48f3185b3469cc0521f28401861737` — `/private/tmp/voxshift-f100-candidates/B084/project/build/native/voxshift.dylib`
- B086: `89cd56490798b8b990c652a067c21057d7008a18f53cf538f2493410ab637d9f` — `/private/tmp/voxshift-f100-candidates/B086/project/build/native/voxshift.dylib`
- B088: `62289ecd24cfd0305e1af509e57edbec700e2afb92cf2eb63187cc267f21e6bf` — `/private/tmp/voxshift-f100-candidates/B088/project/build/native/voxshift.dylib`
- default: `eadb738914aed5615521c0cbed55b4fa37dde3699e3309a9470c5170f410d28e` — `/private/tmp/voxshift-formant-lab/.sdk-tools/formant-models/original.dylib`
- audit.py: `670bb3b5c2be94544721a32c65a3d2857ecd7960f6bb42f2de623f10d8fddf9c` — `/private/tmp/voxshift-f100-agent092/audit.py`
- test_concept_ui.py: `d60aed9787de16c239c60322821b6cc2a76aa6834724cc8885f5afbc7a1526a6` — `/private/tmp/voxshift-formant-100/mpc-skin/tests/test_concept_ui.py`
- candidate_host.py: `b639e40de64795f88c7ec93b3432dccd1492bf74d3890ea85263aebb91b83829` — `/private/tmp/voxshift-formant-100/comparison/candidate_host.py`

Full event-frame readbacks and per-window step context: results.json. Scope limited to these48kHz deterministic cases; no private fresh validation or protected implementation analysis.
