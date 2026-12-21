# Agent 089: bounded ABI/state compatibility audit

Conclusion: current registration preserves eleven parameter indices/IDs, and retained C011 evidence supports the tested valid preset/state routes. C010-r5 ABI3 observer-on/off pilots are reported PCM-exact. This is bounded functional compatibility, not blanket host/state compatibility or sonic acceptance.

Source inspection: indices 0–10 are output, pitch, formant, link, mode, drive, mix, bypass, meter_left, meter_right, preset. The first eight are sonic controls; two meters and the selector complete eleven. Factory indices 0–6 retain Neutral, Deep House, High Double, Dark Formant, Hard Tune, Robot C5, Linked Tape. Robot C5 is the preserved label; current target is MIDI60. MPCP writes version 2 with plain/normalized values; legacy version 1 plain values remain readable. Extra state is [1,presetIndex]. During restore the selector callback is suppressed; loadExtraState snapshots/restores eight edited controls around setProgram, preserving edits and identity.

Actual retained report evidence, without rereading PCM:
- 080: 14 outputs, seven factory/manual pairs, raw maximum difference 0 and differing samples 0 over 156000 stereo frames each. Eight normalized values match exactly; indices 1–6 differ only in expected selector/extra program identity.
- 082: four outputs, edited Deep House restore and legacy 0.1.0-fixture restore pairs. Both have exact raw audio, all eleven readbacks, full serialized chunks and program identity before/after processing.
- These use H125, 48kHz/128 frames and final suspend/prepare/resume reset. They do not establish arbitrary live restore continuity.
- 061: 14 C010-r5 query/export-off pairs, 28 outputs, all reported exact with engineering/readback checks passing. ABI3 is 800 bytes/alignment8; all field offsets match the resolved adapter layout. latestP remains nominal; dynamic Quantize target integral is unobservable.

Read-only verification: 43 recorded SHA256 reference checks passed (including repeated references): C011 and r5 query/off binaries, build source/framework/manifest files, 060 source/ABI/build links, 061 report link and 080/082 plan/runtime/binary links. The resolved ABI hash also matched and all version/size/alignment/field entries equal the original layout. No ABI executable was created/run or plugin loaded.

SHA256 anchors:
- 080 report: 511091d63c52799c8960bbda03656bd7fc886e7be6135c9db9831bba9fb11db8
- 082 report: e8aa20407d97674f91ef013c9b63228ba2944996714b34867fc0c0b613b5e904
- 060 ABI: c5a87006d116593844f37750670f8332ed8db2fe2575135f8f8a67b7270c4a79
- 061 report: f129a0c33b89002347382dccffb14cb4599ed378248681ec43ba962141316f09

Limits: NaN controls and partial invalid restore are preexisting framework findings (078/082), frozen and source-only; malformed native state was not exercised. No new runtime, ARM/MPC hardware, cross-host, automation-continuity or listening qualification; no patch or promotion.
