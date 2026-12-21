# Asymmetric stereo tracking

Read-only source/report review; no execution, PCM, binary, private-manifest or heldout access; no existing files changed.

Production (`VoiceEngine.h:56,243,333`) has one Tracker fed by `m=(L+R)/2`; its estimate h controls both channels' mode correction and envelope radius. Voiced Robot uses common ratio `P*261.625565/h`, Quantize `P*Q(h)/h`, with nominal Pitch ratio P and the existing shift clamp.

- Exact R=-L from reset gives zero tracker energy and unvoiced state. Both channels skip Quantize/Robot correction; ordinary Pitch remains active. Transpose's Pitch law remains, but envelope radius uses180Hz default. Prior voiced history prevents an immediate-unvoiced claim on a later cancellation event.
- Tracker energy floor is filtered/decimated RMS<1e-4. Left-only input loses6.0206dB versus duplicated mono. If `R=-(1-e)*L`, tracker RMS=`abs(e)*A/2` for filtered left RMS A. At A=.1, mismatch<.002 falls below that floor. Algebra only; filtering/periodicity matter.
- Dissimilar resolved stationary F0s share one ratio, so Robot cannot send both independently to MIDI60. Quantize cannot generally supply two different required corrections. Summed-period alternatives remain unresolved.

C006/C010/r5 instead have separate trackers and phases. r5 (`agent060-modes-link-template.h:150,165,298`) sets channel i ratio to `P*Q(h_i)/h_i` or `P*261.625565/h_i`, giving corresponding nominal synthesis clocks. Pulse trackers avoid cancellation; stereo phase/image and eligibility remain unqualified. Seeds/generations/eligibility are independent. Aligned LegacyEngine fallback retains shared-mono tracking. r5 internal estimate acceptance60..1100Hz is not measured true-input coverage.

Existing scope:

- Production functional: one L220/R330Hz sine case, Pitch+12/Link on, dominant lines440.000002/660.000005Hz. This supports Transpose routing only; its narrow dominant-line test does not establish independent mode tracking.
- C006:45 pairs/90 outputs,48k/block128/static Transpose/Link off, mono-duplicated harmonics. Clock/read checks passed; independent Pitch/Formant behavior failed qualification.
- Original C010:4 pairs/8 outputs, mono-duplicated. Three H250 pulse pilots each have95,232 qualified samples/channel; H65 has0 qualified/156,000 fallback and41 cases unrun. Recorded supported families125.000530/250.003312/250.027468Hz are retained without new adjudication.
- Latest r5 is agent061:14 pairs/28 outputs,48k/block128; all query/off pairs equal and engineering checks pass. Twelve pitched pairs use mono-duplicated bodies; zero and an unequal opposite-sign impulse complete the pilot. Impulse fallback delay2048/channel does not test sustained anti-phase tracking. Asymmetric sustained-F0/anti-phase voiced cases:0. agent060's zero-render status describes historical preparation only.
- r5 fixed windows:22 supported,0 supported failures,1 unresolved. Linked+24 fallback stays `unresolved_missing_fundamental`;500.022362Hz is an alternative grid, not adjudicated F0. Quantize dynamic target/count integral stays unresolved. No new family adjudication.

Action: retain production's demonstrated Transpose scope; do not label mode tracking independently stereo. Keep r5 unpromoted. Future separately authorized checks should use existing infrastructure for exact/near anti-phase, left-only, dissimilar non-octave F0s, unequal levels and one-channel gaps, retaining per-channel families/eligibility and raw stereo relations.

Identity:20 referenced report/source records matched declared SHA-256; production header equals C011's recorded source. Binaries/PCM/manifests were not reverified. Hashes below identify reviewed evidence.

| File | SHA-256 |
| --- | --- |
| `VoiceEngine.h`  |  `0360b2663e9927ced5c9b96cb18a91e69342c14c859cdbf4fb72e3eb40f20ad6` |
| `Parameter100Engine.h`  |  `e877f88575e6a4e9a44aa47a09c377524e0bdc3184cddc876bad73b8791b4ec0` |
| `Parameter100PulseEngine.h`  |  `2149aa44017b53146a95977f4df094b99e6e403fbc2ccd95536f0d39cfdad5b6` |
| `agent060-modes-link-template.h`  |  `e161f1b9046295fbd1cb769be3dcafada333b024075f0dfbcfa125ab63e7fb29` |
| `agent006-build.json`  |  `877d26772c1e4c31554f080b7f50325a575cee72329db2c322ae896752878784` |
| `agent016-observation-report.json`  |  `a0e72c40db00935859683261c77ebc8b1e4651295206db9d154cc88556ec3094` |
| `agent010-report.json`  |  `5faea0ad662dd574d691fe57ea3e6ccd9709698834fffb4a1910629833b0b78a` |
| `agent011-report.json`  |  `c004d6e7bc3ed353b45f574002e11827af5f5422fcee089042834f43a8a61ff0` |
| `agent011-production-functional.json`  |  `7beb657786b444c7deccc8a39ab2d1591183f93344cd3c49a1cb918fd89d4504` |
| `agent060-report.json`  |  `cbcdff3257c2c64bb45e164d418f69924925f7cc401a37783a422cd4f8bd4b43` |
| `agent061-report.json`  |  `f129a0c33b89002347382dccffb14cb4599ed378248681ec43ba962141316f09` |
| `agent061-final-verification.json`  |  `889443920e596db5e8992652d9a80db59b9762f224c24990a5aa26906122a161` |
