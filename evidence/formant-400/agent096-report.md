# F400 agent 096 independent frozen-finalist validation

No frozen finalist qualifies under the unchanged predeclared engineering criteria. S003, S007 and R067 each completed all 56 cases in one validator attempt. No retries, tuning, replacement, reselection, source/protocol edits or installation occurred.

The primary endpoint is the fixed-neutral-offset view on 36 natural shifted cases per finalist. Both component means must be strictly below zero against both original and B088; every natural shifted component change must also be at most +1 dB against each comparator. The two diagnostics and neutral cases have zero primary weight. Lower changes improve.

| Finalist | Comparator | Mean residual Δ dB | Mean spectral Δ dB | Worst residual Δ dB | Worst spectral Δ dB | Means pass | Case guard passes |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| S003 | original | -4.691516 | -1.446098 | +1.951489 | +2.375993 | yes | no |
| S003 | B088 | -1.375641 | -0.024859 | +3.671026 | +0.428598 | yes | no |
| S007 | original | -3.372891 | -1.402394 | +7.243888 | +2.450798 | yes | no |
| S007 | B088 | -0.057016 | +0.018846 | +0.506461 | +0.444744 | no | yes |
| R067 | original | -4.242299 | -1.434030 | +1.488034 | +2.203798 | yes | no |
| R067 | B088 | -0.926424 | -0.012791 | +3.193883 | +0.779062 | yes | no |

S003 and R067 improve both primary component means against both comparators but fail the individual-case guard against both. S007 fails the original-comparator case guard; its B088 spectral mean increases by 0.018846 dB. There are no qualifying finalists to rank. B088 remains the research incumbent and the released original/default remains in production.

The independent audit passed: 3,622 file identities, 280 matrix rows, 285 native/reference capture pairs including calibrations, 560 recomputed absolute metric views and 1,344 component deltas. It checked all scalar groups and guards, raw/fixed measurements, physical controls/readbacks, finite stereo lengths, reported latency, independently measured neutral-impulse offsets, unchanged reference bytes, source/build/runtime identities, and final/core report equality. Finalists reused the completed single reference campaign.

The public scalar evidence retains every raw/fixed absolute metric component, delta, aggregate, neutral/diagnostic result, per-input/direction group and qualification failure. Source identities, individual input hashes, audio, private execution metadata and absolute paths remain local.

| Retained local artifact | SHA-256 |
| --- | --- |
| Full validator report | `cd3a85a17005d1c7fd70c0620f76b1915312fa4a58e948079a828444aaa36b42` |
| Core report | `e94a7b41ffe491d385195c1fcffd4ee09e6bf3f7a1d21de2d7d8e50d593f1749` |
| Independent audit | `b5de41e928ab98709113160567f01911392777a9c0d2226a6677fd020b362676` |

Public scalar evidence SHA-256: `e91b80420e23e3c5b8688ce5bb023167baf7dd068525dbd955c73b0b949ed502`.

These measurements provide no listening, sonic-identity, perceptual-equivalence, MPC, deployment or release verdict. The +1 dB engineering guard is not an audibility threshold.
